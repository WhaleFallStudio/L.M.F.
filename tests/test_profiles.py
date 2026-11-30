# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Tests for the profile store."""

import tempfile
import unittest
from pathlib import Path

from lmf.core.profiles import ProfileStore


class ProfileStoreTest(unittest.TestCase):
    """Profile defaults and updates."""

    def test_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(directory, "v2.2")
            profile = store.load("alice")
            self.assertEqual(profile["login_count"], 0)
            self.assertEqual(profile["play_seconds"], 0.0)

    def test_touch_updates_login_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(directory, "v2.2")
            profile = store.touch("alice")
            self.assertEqual(profile["login_count"], 1)
            self.assertEqual(profile["version"], "v2.2")
            self.assertTrue(profile["created"])
            again = store.touch("alice")
            self.assertEqual(again["login_count"], 2)

    def test_add_play_time(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(directory, "v2.2")
            store.touch("alice")
            profile = store.add_play_time("alice", 12.5)
            self.assertEqual(profile["play_seconds"], 12.5)
            profile = store.add_play_time("alice", 2.5)
            self.assertEqual(profile["play_seconds"], 15.0)

    def test_path_is_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(directory, "v2.2")
            path = store.path_for("../evil")
            self.assertEqual(path.parent, Path(directory))

    def test_unknown_user_returns_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(directory, "v2.2")
            self.assertEqual(store.add_play_time("", 5), None)


if __name__ == "__main__":
    unittest.main()
