# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Tests for the map parser."""

import unittest
from pathlib import Path

from lmf.core import levels
from lmf.core import tiles as t

ROOT = Path(__file__).resolve().parent.parent

SAMPLE = r"""
; name: First Light
; author: Tester
; par: 2
######
#@  $#
# /\ #
######

; name: Second
#####
#@$ #
#####
"""


class ParseLevelsTest(unittest.TestCase):
    """Parser behaviour."""

    def test_parses_metadata_and_geometry(self):
        report = levels.parse_levels(SAMPLE, source="sample.txt")
        self.assertEqual(len(report.levels), 2)
        first = report.levels[0]
        self.assertEqual(first.number, 1)
        self.assertEqual(first.name, "First Light")
        self.assertEqual(first.author, "Tester")
        self.assertEqual(first.par, 2)
        self.assertEqual(first.start, (1, 1))
        self.assertEqual(first.width, 6)
        self.assertEqual(first.height, 4)
        self.assertEqual(first.tile(2, 2), "/")
        self.assertEqual(first.tile(2, 3), "\\")
        self.assertEqual(len(first.goals), 1)
        self.assertEqual(first.goals[0][:2], (1, 4))

    def test_numbers_are_sequential(self):
        report = levels.parse_levels(SAMPLE)
        self.assertEqual(
            [level.number for level in report.levels],
            [1, 2],
        )

    def test_rows_are_padded_to_same_width(self):
        text = "#####\n#@$#\n#####\n"
        report = levels.parse_levels(text)
        level = report.levels[0]
        self.assertTrue(all(len(row) == level.width for row in level.rows))

    def test_unknown_tile_skips_level(self):
        text = "#####\n#@?$#\n#####\n"
        report = levels.parse_levels(text)
        self.assertEqual(report.levels, [])
        self.assertTrue(
            any("unknown tile" in item for item in report.warnings)
        )

    def test_missing_start_skips_level(self):
        text = "#####\n#  $#\n#####\n"
        report = levels.parse_levels(text)
        self.assertEqual(report.levels, [])
        self.assertTrue(any("no '@'" in item for item in report.warnings))

    def test_missing_goal_skips_level(self):
        text = "#####\n#@  #\n#####\n"
        report = levels.parse_levels(text)
        self.assertEqual(report.levels, [])
        self.assertTrue(any("no goal" in item for item in report.warnings))

    def test_multiple_starts_keeps_first(self):
        text = "######\n#@ @$#\n######\n"
        report = levels.parse_levels(text)
        level = report.levels[0]
        self.assertEqual(level.start, (1, 1))
        self.assertEqual(level.tile(1, 3), t.FLOOR)

    def test_crlf_and_bom_are_supported(self):
        raw = "\ufeff#####\r\n#@$ #\r\n#####\r\n".encode("utf-8")
        report = levels.parse_levels(raw.decode("utf-8-sig"))
        self.assertEqual(len(report.levels), 1)

    def test_with_tiles_returns_new_level(self):
        report = levels.parse_levels("#####\n#@  #\n#  $#\n#####\n")
        level = report.levels[0]
        changed = level.with_tiles({(1, 2): "/"})
        self.assertEqual(level.tile(1, 2), t.FLOOR)
        self.assertEqual(changed.tile(1, 2), "/")
        self.assertEqual(level.tile(99, 99), t.WALL)

    def test_campaign_file_parses(self):
        path = ROOT / "maps" / "Part0" / "map0.txt"
        report = levels.load_levels(path)
        self.assertTrue(report.levels)
        for level in report.levels:
            self.assertEqual(levels.validate_level(level), [])

    def test_validate_reports_broken_level(self):
        report = levels.parse_levels("#####\n#@  #\n#####\n")
        self.assertEqual(report.levels, [])


if __name__ == "__main__":
    unittest.main()
