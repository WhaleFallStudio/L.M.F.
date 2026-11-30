# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Tests for persistent settings."""

import tempfile
import unittest
from pathlib import Path

from lmf.core.settings import Settings


class SettingsTest(unittest.TestCase):
    """Defaults, clamping and persistence."""

    def test_defaults(self):
        settings = Settings()
        self.assertGreaterEqual(settings.width, 640)
        self.assertEqual(settings.screen_size(), (960, 600))
        self.assertTrue(settings.music_enabled)

    def test_from_dict_clamps_bad_values(self):
        settings = Settings.from_dict(
            {
                "width": 10,
                "height": 99999,
                "music_volume": 4.2,
                "sfx_volume": "oops",
            }
        )
        self.assertEqual(settings.width, 640)
        self.assertEqual(settings.height, 2160)
        self.assertEqual(settings.music_volume, 1.0)
        self.assertEqual(settings.sfx_volume, 0.8)

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            settings = Settings(
                width=1280,
                height=720,
                music_volume=0.25,
                show_fps=True,
            )
            settings.save(path)
            loaded = Settings.load(path)
            self.assertEqual(loaded.width, 1280)
            self.assertEqual(loaded.height, 720)
            self.assertEqual(loaded.music_volume, 0.25)
            self.assertTrue(loaded.show_fps)

    def test_broken_file_uses_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text("{not json", encoding="utf-8")
            loaded = Settings.load(path)
            self.assertEqual(loaded.screen_size(), (960, 600))

    def test_gain_obeys_mute_flags(self):
        settings = Settings(music_volume=0.5, sfx_volume=0.5)
        self.assertEqual(settings.music_gain(), 0.5)
        self.assertEqual(settings.sfx_gain(), 0.5)
        settings.music_enabled = False
        settings.sfx_enabled = False
        self.assertEqual(settings.music_gain(), 0.0)
        self.assertEqual(settings.sfx_gain(), 0.0)


if __name__ == "__main__":
    unittest.main()
