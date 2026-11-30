# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Tests for account storage and legacy migration."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from lmf.core.accounts import AccountStore


def legacy_digest(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class AccountStoreTest(unittest.TestCase):
    """Registration, login and migration."""

    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.root = Path(self._temp.name)
        self.path = self.root / "accounts.json"
        self.legacy = self.root / "accounts.acc"

    def tearDown(self):
        self._temp.cleanup()

    def store(self):
        return AccountStore(self.path, self.legacy)

    def test_register_and_login(self):
        store = self.store()
        result = store.register("alice", "secret", "secret")
        self.assertTrue(result)
        self.assertTrue(self.path.exists())
        self.assertTrue(store.login("alice", "secret"))
        self.assertFalse(store.login("alice", "wrong"))
        self.assertFalse(store.login("nobody", "secret"))

    def test_duplicate_and_validation(self):
        store = self.store()
        self.assertTrue(store.register("alice", "secret", "secret"))
        self.assertFalse(store.register("alice", "other", "other"))
        self.assertFalse(store.register("a", "secret", "secret"))
        self.assertFalse(store.register("bob", "1", "1"))
        self.assertFalse(store.register("bob", "secret", "mismatch"))

    def test_password_not_stored_in_clear(self):
        store = self.store()
        store.register("alice", "supersecret", "supersecret")
        text = self.path.read_text(encoding="utf-8")
        self.assertNotIn("supersecret", text)
        data = json.loads(text)
        record = data["users"]["alice"]
        self.assertEqual(record["algo"], "pbkdf2_sha256")
        self.assertTrue(record["salt"])

    def test_persistence_between_instances(self):
        first = self.store()
        first.register("alice", "secret", "secret")
        second = self.store()
        self.assertTrue(second.login("alice", "secret"))

    def test_legacy_account_is_migrated(self):
        self.legacy.write_text(
            "alice/{};".format(legacy_digest("secret")),
            encoding="utf-8",
        )
        store = self.store()
        self.assertTrue(store.exists("alice"))
        result = store.login("alice", "secret")
        self.assertTrue(result)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(
            data["users"]["alice"]["algo"],
            "pbkdf2_sha256",
        )
        self.assertTrue(self.store().login("alice", "secret"))

    def test_legacy_wrong_password_fails(self):
        self.legacy.write_text(
            "alice/{};".format(legacy_digest("secret")),
            encoding="utf-8",
        )
        store = self.store()
        self.assertFalse(store.login("alice", "wrong"))

    def test_corrupt_json_is_quarantined(self):
        self.path.write_text("{broken", encoding="utf-8")
        store = self.store()
        self.assertEqual(store.users(), [])
        backups = list(self.root.glob("accounts.json.*.corrupt"))
        self.assertTrue(backups)

    def test_change_password(self):
        store = self.store()
        store.register("alice", "secret", "secret")
        self.assertTrue(store.change_password("alice", "secret", "newpass"))
        self.assertFalse(store.login("alice", "secret"))
        self.assertTrue(store.login("alice", "newpass"))

    def test_change_password_requires_old_password(self):
        store = self.store()
        store.register("alice", "secret", "secret")
        self.assertFalse(store.change_password("alice", "bad", "newpass"))

    def test_usernames_with_path_characters_rejected(self):
        store = self.store()
        self.assertFalse(store.register("../evil", "secret", "secret"))
        self.assertFalse(store.register("a/b", "secret", "secret"))


if __name__ == "__main__":
    unittest.main()
