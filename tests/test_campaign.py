# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Campaign wide tests: every shipped level must be solvable."""

import unittest
from pathlib import Path

from lmf.core import light, solver
from lmf.core.levels import load_levels, validate_level

ROOT = Path(__file__).resolve().parent.parent
MAP_FILE = ROOT / "maps" / "Part0" / "map0.txt"

SOLUTIONS = {
    1: (light.Direction.RIGHT, []),
    2: (light.Direction.RIGHT, []),
    3: (light.Direction.RIGHT, []),
    4: (light.Direction.RIGHT, []),
    5: (light.Direction.RIGHT, []),
    6: (light.Direction.RIGHT, [(1, 13, "\\")]),
    7: (light.Direction.RIGHT, [(1, 12, "\\"), (3, 12, "\\")]),
    8: (light.Direction.RIGHT, [(3, 8, "/")]),
    9: (light.Direction.RIGHT, [(1, 6, "\\"), (4, 6, "\\")]),
}


class CampaignTest(unittest.TestCase):
    """The shipped campaign is complete and solvable."""

    @classmethod
    def setUpClass(cls):
        cls.report = load_levels(MAP_FILE)
        cls.by_number = {
            level.number: level for level in cls.report.levels
        }

    def test_no_parser_warnings(self):
        self.assertEqual(self.report.warnings, [])

    def test_nine_levels(self):
        self.assertEqual(len(self.report.levels), 9)
        self.assertEqual(
            [level.number for level in self.report.levels],
            list(range(1, 10)),
        )

    def test_all_levels_are_structurally_valid(self):
        for level in self.report.levels:
            self.assertEqual(validate_level(level), [], level.name)

    def test_all_levels_have_authored_solution(self):
        for number, (direction, placements) in SOLUTIONS.items():
            level = self.by_number[number]
            solution = solver.Solution(direction, placements)
            path = solver.replay(level, solution)
            self.assertIs(
                path.outcome,
                light.Outcome.WIN,
                "level {} ({}) is not solved by its authored solution"
                .format(number, level.name),
            )

    def test_par_matches_placement_count(self):
        for number, (_, placements) in SOLUTIONS.items():
            level = self.by_number[number]
            self.assertEqual(
                level.par,
                len(placements),
                "level {} par mismatch".format(number),
            )

    def test_late_levels_need_placements(self):
        for number in (6, 7, 8, 9):
            level = self.by_number[number]
            for direction in solver.directions():
                path = light.simulate(level, direction)
                self.assertIsNot(
                    path.outcome,
                    light.Outcome.WIN,
                    "level {} should need a placement".format(number),
                )

    def test_no_duplicate_level_names(self):
        names = [level.name for level in self.report.levels]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
