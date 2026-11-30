# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Filesystem helpers.

All writable data lives below ``<project>/data``.  Read-only game
assets live in the project tree when running from source and in the
PyInstaller bundle directory when frozen.
"""

import os
import sys
from pathlib import Path

DATA_DIRS = (
    "running_records",
    "use_time",
    "users_data",
    "logs",
)


class Paths:
    """Resolve bundled assets and writable user data."""

    def __init__(self, root=None):
        if root is not None:
            self.root = Path(root).resolve()
            self.bundle = self.root
        elif getattr(sys, "frozen", False):
            self.root = Path(sys.executable).resolve().parent
            self.bundle = Path(getattr(sys, "_MEIPASS", self.root))
        else:
            self.root = Path(__file__).resolve().parent.parent
            self.bundle = self.root
        override = os.environ.get("LMF_DATA_DIR")
        self.data = Path(override) if override else self.root / "data"

    def asset(self, *parts):
        """Return a path inside the read-only asset tree."""
        return self.bundle.joinpath(*parts)

    def user(self, *parts):
        """Return a path inside the writable ``data`` directory."""
        return self.data.joinpath(*parts)

    def ensure_data_dirs(self):
        """Create every directory the game writes to."""
        self.data.mkdir(parents=True, exist_ok=True)
        for name in DATA_DIRS:
            self.data.joinpath(name).mkdir(parents=True, exist_ok=True)

    def relative(self, path):
        """Return a display friendly path relative to the project."""
        try:
            return str(Path(path).resolve().relative_to(self.root))
        except ValueError:
            return str(path)
