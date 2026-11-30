# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Tests for best records and run logs."""

import json
import tempfile
import unittest
from pathlib import Path

from lmf.core.records import (
    RecordBook,
    RunLog,
    format_duration,
    format_moves,
)


class RecordBookTest(unittest.TestCase):
    """Submitting attempts and keeping best results."""

    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.root = Path(self._temp.name)
        self.path = self.root / "records.json"

    def tearDown(self):
        self._temp.cleanup()

    def test_first_completion_sets_best(self):
        book = RecordBook(self.path)
        update = book.submit(1, 12.5, 3, True)
        self.assertTrue(update.new_best_time)
        self.assertTrue(update.new_best_moves)
        self.assertEqual(update.record.best_time, 12.5)
        self.assertEqual(update.record.best_moves, 3)
        self.assertEqual(update.record.completions, 1)

    def test_only_better_results_replace_best(self):
        book = RecordBook(self.path)
        book.submit(1, 12.5, 3, True)
        faster = book.submit(1, 9.0, 5, True)
        self.assertTrue(faster.new_best_time)
        self.assertFalse(faster.new_best_moves)
        shorter = book.submit(1, 11.0, 2, True)
        self.assertFalse(shorter.new_best_time)
        self.assertTrue(shorter.new_best_moves)
        equal = book.submit(1, 11.0, 2, True)
        self.assertFalse(equal.new_best_time)
        self.assertFalse(equal.new_best_moves)
        self.assertEqual(equal.record.best_time, 9.0)
        self.assertEqual(equal.record.best_moves, 2)

    def test_failed_attempt_only_counts(self):
        book = RecordBook(self.path)
        update = book.submit(1, 0.0, 0, False)
        self.assertFalse(update.is_new_best)
        self.assertEqual(update.record.attempts, 1)
        self.assertEqual(update.record.completions, 0)

    def test_persistence(self):
        book = RecordBook(self.path)
        book.submit(2, 4.0, 1, True)
        loaded = RecordBook(self.path)
        record = loaded.get(2)
        self.assertEqual(record.best_time, 4.0)
        self.assertEqual(record.best_moves, 1)
        self.assertTrue(record.completed)

    def test_corrupt_file_starts_empty(self):
        self.path.write_text("not json", encoding="utf-8")
        book = RecordBook(self.path)
        self.assertEqual(book.all(), [])

    def test_import_legacy_files(self):
        legacy_dir = self.root / "use_time"
        legacy_dir.mkdir()
        payload = {
            "level": 3,
            "time_seconds": 8,
            "moves": 2,
            "completed": True,
        }
        (legacy_dir / "level_3.json").write_text(
            json.dumps(payload), encoding="utf-8"
        )
        book = RecordBook(self.path)
        imported = book.import_legacy(legacy_dir)
        self.assertEqual(imported, 1)
        record = book.get(3)
        self.assertEqual(record.best_time, 8.0)
        self.assertEqual(record.best_moves, 2)
        self.assertTrue(record.completed)

    def test_submit_is_persisted_as_json(self):
        book = RecordBook(self.path)
        book.submit(1, 1.0, 1, True)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertIn("1", data["levels"])


class FormattingTest(unittest.TestCase):
    """HUD formatting helpers."""

    def test_duration(self):
        self.assertEqual(format_duration(0), "0.0s")
        self.assertEqual(format_duration(12.34), "12.3s")
        self.assertEqual(format_duration(65.4), "1:05.4")
        self.assertEqual(format_duration(-3), "0.0s")
        self.assertEqual(format_duration("bad"), "0.0s")

    def test_moves(self):
        self.assertEqual(format_moves(3), "3")
        self.assertEqual(format_moves("bad"), "0")


class RunLogTest(unittest.TestCase):
    """Daily append only log."""

    def test_writes_timestamped_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            log = RunLog(directory)
            log.log("info", "hello")
            log.log("error", "oops")
            files = list(Path(directory).glob("*.txt"))
            self.assertEqual(len(files), 1)
            lines = files[0].read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            self.assertIn("[info] hello", lines[0])
            self.assertIn("[error] oops", lines[1])


if __name__ == "__main__":
    unittest.main()
