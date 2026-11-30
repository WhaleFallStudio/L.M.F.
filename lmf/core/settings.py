# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Persistent user settings.

Settings are stored as JSON so both the Python build and external
tools can read them.  Loading never raises: a broken or missing file
simply yields the defaults, which keeps the game startable.
"""

import json
import os
import tempfile
from dataclasses import asdict, dataclass, fields
from pathlib import Path

MIN_WINDOW_WIDTH = 640
MIN_WINDOW_HEIGHT = 400
MAX_WINDOW_WIDTH = 3840
MAX_WINDOW_HEIGHT = 2160


def _clamp(value, low, high):
    return max(low, min(high, value))


def _as_float(value, default, low=0.0, high=1.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if number != number:  # NaN
        return default
    return _clamp(number, low, high)


def _as_int(value, default, low, high):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return _clamp(number, low, high)


@dataclass
class Settings:
    """Player preferences."""

    width: int = 960
    height: int = 600
    fullscreen: bool = False
    music_volume: float = 0.55
    sfx_volume: float = 0.8
    music_enabled: bool = True
    sfx_enabled: bool = True
    show_fps: bool = False
    vsync: bool = True
    last_user: str = ""

    def screen_size(self):
        """Return the configured window size."""
        return (self.width, self.height)

    def to_dict(self):
        """Return a JSON friendly dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        """Build settings from a dictionary, ignoring bad values."""
        defaults = cls()
        if not isinstance(data, dict):
            return defaults
        values = {}
        for field in fields(cls):
            if field.name not in data:
                continue
            values[field.name] = data[field.name]
        settings = cls()
        settings.width = _as_int(
            values.get("width", defaults.width),
            defaults.width,
            MIN_WINDOW_WIDTH,
            MAX_WINDOW_WIDTH,
        )
        settings.height = _as_int(
            values.get("height", defaults.height),
            defaults.height,
            MIN_WINDOW_HEIGHT,
            MAX_WINDOW_HEIGHT,
        )
        settings.fullscreen = bool(
            values.get("fullscreen", defaults.fullscreen)
        )
        settings.music_volume = _as_float(
            values.get("music_volume", defaults.music_volume),
            defaults.music_volume,
        )
        settings.sfx_volume = _as_float(
            values.get("sfx_volume", defaults.sfx_volume),
            defaults.sfx_volume,
        )
        settings.music_enabled = bool(
            values.get("music_enabled", defaults.music_enabled)
        )
        settings.sfx_enabled = bool(
            values.get("sfx_enabled", defaults.sfx_enabled)
        )
        settings.show_fps = bool(
            values.get("show_fps", defaults.show_fps)
        )
        settings.vsync = bool(values.get("vsync", defaults.vsync))
        user = values.get("last_user", defaults.last_user)
        settings.last_user = str(user)[:32] if user else ""
        return settings

    @classmethod
    def load(cls, path):
        """Load settings from ``path``, falling back to defaults."""
        try:
            text = Path(path).read_text(encoding="utf-8")
            data = json.loads(text)
        except (OSError, ValueError):
            return cls()
        return cls.from_dict(data)

    def save(self, path):
        """Atomically write the settings to ``path``."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(
            self.to_dict(), indent=2, ensure_ascii=False, sort_keys=True
        )
        handle, temp_name = tempfile.mkstemp(
            prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
        )
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(payload)
                stream.write("\n")
            os.replace(temp_name, str(path))
        except Exception:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise

    def music_gain(self):
        """Return the effective music volume (0.0 - 1.0)."""
        if not self.music_enabled:
            return 0.0
        return _clamp(self.music_volume, 0.0, 1.0)

    def sfx_gain(self):
        """Return the effective sound effect volume (0.0 - 1.0)."""
        if not self.sfx_enabled:
            return 0.0
        return _clamp(self.sfx_volume, 0.0, 1.0)
