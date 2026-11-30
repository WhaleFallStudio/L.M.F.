# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Player profile files (``data/users_data``)."""

from datetime import datetime
from pathlib import Path

from lmf.core import persistence

DEFAULT_PROFILE = {
    "created": "",
    "last_see": "",
    "version": "",
    "login_count": 0,
    "play_seconds": 0.0,
    "cost": 0,
}


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


class ProfileStore:
    """One small JSON file per registered player."""

    def __init__(self, directory, version):
        self.directory = Path(directory)
        self.version = version
        self.directory.mkdir(parents=True, exist_ok=True)

    def path_for(self, username):
        """Return the profile path for a validated user name."""
        safe = "".join(
            char
            for char in username
            if char.isalnum() or char in ("_", "-")
        )
        return self.directory / "{}_data.json".format(safe or "player")

    def load(self, username):
        """Load a profile, filling in missing fields with defaults."""
        data = persistence.read_json(self.path_for(username), default={})
        profile = dict(DEFAULT_PROFILE)
        if isinstance(data, dict):
            profile.update(data)
        return profile

    def save(self, username, profile):
        """Write a profile atomically."""
        merged = dict(DEFAULT_PROFILE)
        merged.update(profile or {})
        persistence.write_json(self.path_for(username), merged)
        return merged

    def touch(self, username):
        """Record a successful login."""
        profile = self.load(username)
        if not profile.get("created"):
            profile["created"] = _now()
        profile["last_see"] = _now()
        profile["version"] = self.version
        try:
            profile["login_count"] = int(profile.get("login_count", 0)) + 1
        except (TypeError, ValueError):
            profile["login_count"] = 1
        return self.save(username, profile)

    def add_play_time(self, username, seconds):
        """Add play time to a profile (ignored when not logged in)."""
        if not username:
            return None
        profile = self.load(username)
        try:
            current = float(profile.get("play_seconds", 0.0))
        except (TypeError, ValueError):
            current = 0.0
        profile["play_seconds"] = round(current + max(0.0, seconds), 1)
        return self.save(username, profile)
