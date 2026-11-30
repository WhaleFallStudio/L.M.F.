# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Local user accounts.

Passwords are never stored in clear text.  New accounts use
PBKDF2-HMAC-SHA256 with a random 16 byte salt.  The v2.1 ``.acc``
format (plain ``sha256(password)``) is imported automatically and
upgraded the next time the player logs in.
"""

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from lmf.core import persistence

USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{3,20}$")
MIN_PASSWORD_LENGTH = 4
MAX_PASSWORD_LENGTH = 64
PBKDF2_ITERATIONS = 120_000
SALT_BYTES = 16


@dataclass
class AuthResult:
    """Outcome of a login or registration attempt."""

    ok: bool
    message: str
    username: str = ""

    def __bool__(self):
        return self.ok


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _pbkdf2(password, salt, iterations):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        iterations,
    ).hex()


class AccountStore:
    """JSON backed account database with legacy ``.acc`` migration."""

    def __init__(self, path, legacy_path=None, iterations=PBKDF2_ITERATIONS):
        self.path = Path(path)
        self.legacy_path = Path(legacy_path) if legacy_path else None
        self.iterations = int(iterations)
        self._users = {}
        self._load()

    def _load(self):
        data = persistence.read_json(self.path, default=None)
        if isinstance(data, dict) and isinstance(data.get("users"), dict):
            self._users = {
                name: dict(record)
                for name, record in data["users"].items()
                if isinstance(record, dict)
            }
        elif self.path.exists():
            self._quarantine_corrupt_file()
        self._import_legacy()

    def _quarantine_corrupt_file(self):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = self.path.with_name(
            "{}.{}.corrupt".format(self.path.name, stamp)
        )
        try:
            self.path.replace(backup)
        except OSError:
            pass

    def _import_legacy(self):
        if not self.legacy_path or not self.legacy_path.exists():
            return
        try:
            content = self.legacy_path.read_text(
                encoding="utf-8", errors="replace"
            )
        except OSError:
            return
        changed = False
        for part in content.split(";"):
            part = part.strip()
            if "/" not in part:
                continue
            name, digest = part.split("/", 1)
            name = name.strip()
            digest = digest.strip().lower()
            if not name or not re.fullmatch(r"[0-9a-f]{64}", digest):
                continue
            if name in self._users:
                continue
            self._users[name] = {
                "hash": digest,
                "salt": "",
                "algo": "legacy_sha256",
                "iterations": 0,
                "created": _now(),
                "last_seen": "",
            }
            changed = True
        if changed:
            self._save()

    def _save(self):
        persistence.write_json(
            self.path,
            {"version": 2, "users": self._users},
        )

    def users(self):
        """Return a sorted list of user names."""
        return sorted(self._users)

    def exists(self, username):
        """Return whether ``username`` is registered."""
        return (username or "").strip() in self._users

    def register(self, username, password, confirm=None):
        """Create a new account."""
        username = (username or "").strip()
        password = password or ""
        if confirm is not None and password != confirm:
            return AuthResult(False, "Passwords do not match.")
        problem = self._validate(username, password)
        if problem:
            return AuthResult(False, problem)
        if username in self._users:
            return AuthResult(False, "Username already exists.")
        salt = secrets.token_hex(SALT_BYTES)
        self._users[username] = {
            "hash": _pbkdf2(password, salt, self.iterations),
            "salt": salt,
            "algo": "pbkdf2_sha256",
            "iterations": self.iterations,
            "created": _now(),
            "last_seen": "",
        }
        self._save()
        return AuthResult(True, "Registration successful.", username)

    def login(self, username, password):
        """Verify credentials and update ``last_seen`` on success."""
        username = (username or "").strip()
        password = password or ""
        record = self._users.get(username)
        if record is None:
            return AuthResult(False, "User not found.")
        if not password:
            return AuthResult(False, "Please enter your password.")
        if record.get("algo") == "legacy_sha256":
            if not hmac.compare_digest(_sha256(password), record["hash"]):
                return AuthResult(False, "Wrong password.")
            salt = secrets.token_hex(SALT_BYTES)
            record.update(
                {
                    "hash": _pbkdf2(password, salt, self.iterations),
                    "salt": salt,
                    "algo": "pbkdf2_sha256",
                    "iterations": self.iterations,
                }
            )
        else:
            salt = record.get("salt", "")
            iterations = int(record.get("iterations", 0)) or 0
            if not salt or iterations <= 0:
                return AuthResult(False, "Account record is damaged.")
            candidate = _pbkdf2(password, salt, iterations)
            if not hmac.compare_digest(candidate, record.get("hash", "")):
                return AuthResult(False, "Wrong password.")
        record["last_seen"] = _now()
        self._save()
        return AuthResult(True, "Welcome back, {}.".format(username), username)

    def change_password(self, username, old_password, new_password):
        """Change a password after verifying the old one."""
        username = (username or "").strip()
        if username not in self._users:
            return AuthResult(False, "User not found.")
        check = self.login(username, old_password)
        if not check:
            return check
        if not MIN_PASSWORD_LENGTH <= len(new_password or "") <= (
            MAX_PASSWORD_LENGTH
        ):
            return AuthResult(
                False,
                "Password must be {} to {} characters.".format(
                    MIN_PASSWORD_LENGTH, MAX_PASSWORD_LENGTH
                ),
            )
        salt = secrets.token_hex(SALT_BYTES)
        self._users[username].update(
            {
                "hash": _pbkdf2(new_password, salt, self.iterations),
                "salt": salt,
                "algo": "pbkdf2_sha256",
                "iterations": self.iterations,
            }
        )
        self._save()
        return AuthResult(True, "Password updated.", username)

    @staticmethod
    def _validate(username, password):
        if not USERNAME_RE.match(username or ""):
            return (
                "Username must be 3-20 letters, digits, '_' or '-'."
            )
        if not (
            MIN_PASSWORD_LENGTH
            <= len(password or "")
            <= MAX_PASSWORD_LENGTH
        ):
            return "Password must be {} to {} characters.".format(
                MIN_PASSWORD_LENGTH, MAX_PASSWORD_LENGTH
            )
        return ""
