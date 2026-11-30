# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Tests for the light beam rules."""

import unittest

from lmf.core import light
from lmf.core.levels import parse_levels

D = light.Direction
O = light.Outcome


def make_level(text):
    return parse_levels(text).levels[0]


class ReflectionTest(unittest.TestCase):
    """Mirror tables."""

    def test_slash_reflections(self):
        self.assertEqual(light.reflect(D.RIGHT, "/"), D.UP)
        self.assertEqual(light.reflect(D.UP, "/"), D.RIGHT)
        self.assertEqual(light.reflect(D.LEFT, "/"), D.DOWN)
        self.assertEqual(light.reflect(D.DOWN, "/"), D.LEFT)

    def test_backslash_reflections(self):
        self.assertEqual(light.reflect(D.RIGHT, "\\"), D.DOWN)
        self.assertEqual(light.reflect(D.DOWN, "\\"), D.RIGHT)
        self.assertEqual(light.reflect(D.LEFT, "\\"), D.UP)
        self.assertEqual(light.reflect(D.UP, "\\"), D.LEFT)

    def test_double_mirror_reflections(self):
        self.assertEqual(light.reflect(D.RIGHT, "X"), D.DOWN)
        self.assertEqual(light.reflect(D.DOWN, "X"), D.LEFT)
        self.assertEqual(light.reflect(D.LEFT, "X"), D.UP)
        self.assertEqual(light.reflect(D.UP, "X"), D.RIGHT)
        self.assertEqual(light.reflect(D.RIGHT, "x"), D.DOWN)

    def test_opposite(self):
        self.assertEqual(light.opposite(D.UP), D.DOWN)
        self.assertEqual(light.opposite(D.LEFT), D.RIGHT)


class LightPathTest(unittest.TestCase):
    """Beam movement and termination."""

    def test_straight_line_wins(self):
        level = make_level("######\n#@  $#\n######\n")
        path = light.simulate(level, D.RIGHT)
        self.assertIs(path.outcome, O.WIN)
        self.assertEqual(path.position, (1, 4))
        self.assertEqual(path.steps, 3)
        self.assertEqual(
            path.trail,
            [(1, 1), (1, 2), (1, 3), (1, 4)],
        )

    def test_opaque_wall_blocks(self):
        level = make_level("#####\n#@#$#\n#####\n")
        path = light.simulate(level, D.RIGHT)
        self.assertIs(path.outcome, O.BLOCKED)
        self.assertEqual(path.position, (1, 1))
        self.assertTrue(path.last_result.blocked)
        self.assertEqual(path.steps, 0)

    def test_transparent_wall_passes(self):
        level = make_level("######\n#@* $#\n######\n")
        path = light.simulate(level, D.RIGHT)
        self.assertIs(path.outcome, O.WIN)
        self.assertEqual(path.position, (1, 4))

    def test_slash_mirror_turns_up(self):
        level = make_level("#####\n#@ /#\n#  $#\n#####\n")
        path = light.LightPath(level, D.RIGHT)
        path.step()
        self.assertEqual(path.direction, D.RIGHT)
        path.step()
        self.assertEqual(path.direction, D.UP)
        self.assertEqual(path.position, (1, 3))
        self.assertTrue(path.last_result.reflected)
        path.step()
        self.assertIs(path.outcome, O.BLOCKED)

    def test_backslash_mirror_turns_down(self):
        level = make_level("#####\n#@ \\#\n#  $#\n#####\n")
        path = light.LightPath(level, D.RIGHT)
        path.step()
        path.step()
        self.assertEqual(path.direction, D.DOWN)
        self.assertEqual(path.position, (1, 3))

    def test_double_mirror_turns_down_when_hit_right(self):
        level = make_level("#######\n#@ X $#\n#######\n")
        path = light.LightPath(level, D.RIGHT)
        path.step()
        path.step()
        self.assertEqual(path.direction, D.DOWN)
        self.assertEqual(path.position, (1, 3))

    def test_double_mirror_turns_right_when_hit_up(self):
        level = make_level(
            "#####\n#  $#\n# X #\n# @ #\n#####\n"
        )
        path = light.LightPath(level, D.UP)
        path.step()
        self.assertEqual(path.direction, D.RIGHT)
        self.assertEqual(path.position, (2, 2))

    def test_ghost_goal_counts_as_win(self):
        level = make_level("#####\n#@ \u00a5#\n#####\n")
        path = light.simulate(level, D.RIGHT)
        self.assertIs(path.outcome, O.WIN)

    def test_wrap_and_loop_detection(self):
        level = make_level("#######\n @     \n#  $  #\n#######\n")
        path = light.LightPath(level, D.RIGHT, max_steps=100)
        for _ in range(20):
            path.step()
            if path.finished:
                break
        self.assertIs(path.outcome, O.LOOP)
        self.assertGreater(path.wraps, 0)
        self.assertLessEqual(len(path.trail), 8)

    def test_max_steps_stops_long_runs(self):
        level = make_level("#######\n @     \n#  $  #\n#######\n")
        path = light.LightPath(level, D.RIGHT, max_steps=2)
        path.run()
        self.assertIn(path.outcome, (O.MAX_STEPS, O.LOOP))

    def test_player_placement_changes_path(self):
        level = make_level(
            "######\n#@   #\n#  $ #\n######\n"
        )
        path = light.simulate(level, D.RIGHT)
        self.assertIsNot(path.outcome, O.WIN)
        path = light.simulate(
            level,
            D.RIGHT,
            placements={(1, 3): "\\"},
        )
        self.assertIs(path.outcome, O.WIN)

    def test_missing_mirror_can_still_block(self):
        level = make_level("#####\n#@  #\n#  $#\n#####\n")
        path = light.simulate(level, D.LEFT)
        self.assertIs(path.outcome, O.BLOCKED)

    def test_segments_are_adjacent(self):
        level = make_level("######\n#@  $#\n######\n")
        path = light.simulate(level, D.RIGHT)
        for start, end in path.segments:
            self.assertEqual(
                abs(start[0] - end[0]) + abs(start[1] - end[1]),
                1,
            )

    def test_step_after_finish_returns_none(self):
        level = make_level("#####\n#@ $#\n#####\n")
        path = light.simulate(level, D.RIGHT)
        self.assertIsNone(path.step())

    def test_invalid_direction_rejected(self):
        level = make_level("#####\n#@ $#\n#####\n")
        with self.assertRaises(TypeError):
            light.LightPath(level, "right")


if __name__ == "__main__":
    unittest.main()
