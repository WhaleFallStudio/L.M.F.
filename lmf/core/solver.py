# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Helpers for validating and replaying authored level solutions.

Tests use this module to prove that every shipped level is solvable.
A solution is a start direction plus an optional list of mirror
placements; replaying it must end with :attr:`Outcome.WIN`.
"""

from dataclasses import dataclass, field

from lmf.core import tiles as t
from lmf.core.light import Direction, LightPath, Outcome


@dataclass
class Solution:
    """One authored solution."""

    direction: Direction
    placements: list = field(default_factory=list)
    note: str = ""

    def placement_map(self):
        """Return the solution placements as a coordinate dictionary."""
        return {(row, col): tile for row, col, tile in self.placements}


def check_placement(level, row, col, tile):
    """Return ``True`` when ``tile`` may be built at ``(row, col)``."""
    if not level.is_inside(row, col):
        return False
    if not t.is_placeable(level.tile(row, col)):
        return False
    return t.is_mirror(tile) or tile == t.PLACEHOLDER


def replay(level, solution, max_steps=5000):
    """Replay ``solution`` and return the finished :class:`LightPath`."""
    placements = solution.placement_map()
    for (row, col), tile in placements.items():
        if not check_placement(level, row, col, tile):
            raise ValueError(
                "cannot place {!r} at ({}, {}) in level {}".format(
                    tile, row, col, level.number
                )
            )
    path = LightPath(
        level,
        solution.direction,
        overrides=placements,
        max_steps=max_steps,
    )
    return path.run()


def solves(level, solution, max_steps=5000):
    """Return ``True`` when ``solution`` wins ``level``."""
    try:
        path = replay(level, solution, max_steps=max_steps)
    except ValueError:
        return False
    return path.outcome is Outcome.WIN


def directions():
    """Return all four directions (stable order for tests)."""
    return (
        Direction.UP,
        Direction.RIGHT,
        Direction.DOWN,
        Direction.LEFT,
    )
