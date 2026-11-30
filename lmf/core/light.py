# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Deterministic light beam simulation.

The beam always moves one grid cell per :meth:`LightPath.step`.  It
wraps around the map edges, passes through transparent walls, is
blocked by opaque walls, is reflected by mirrors and stops on a goal.
A repeated ``(row, column, direction)`` state proves the beam is
cycling forever; the simulation stops with :attr:`Outcome.LOOP`
instead of hanging the game (the v2.1 code could spin forever).
"""

from dataclasses import dataclass
from enum import Enum

from lmf.core import tiles as t


class Direction(Enum):
    """The four beam directions."""

    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class Outcome(Enum):
    """How a beam run ended (or that it is still moving)."""

    MOVING = "moving"
    WIN = "win"
    BLOCKED = "blocked"
    LOOP = "loop"
    MAX_STEPS = "max_steps"


VECTORS = {
    Direction.UP: (-1, 0),
    Direction.DOWN: (1, 0),
    Direction.LEFT: (0, -1),
    Direction.RIGHT: (0, 1),
}

_OPPOSITE = {
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
    Direction.LEFT: Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
}

# A slash mirror turns right into up and left into down.
_SLASH = {
    Direction.RIGHT: Direction.UP,
    Direction.UP: Direction.RIGHT,
    Direction.LEFT: Direction.DOWN,
    Direction.DOWN: Direction.LEFT,
}

# A backslash mirror turns right into down and left into up.
_BACKSLASH = {
    Direction.RIGHT: Direction.DOWN,
    Direction.DOWN: Direction.RIGHT,
    Direction.LEFT: Direction.UP,
    Direction.UP: Direction.LEFT,
}

# A double mirror behaves like "\\" for horizontal beams and like "/"
# for vertical beams.  This matches the v2.1 behaviour and makes the
# tile useful as a corner reflector.
_DOUBLE = {
    Direction.RIGHT: Direction.DOWN,
    Direction.DOWN: Direction.LEFT,
    Direction.LEFT: Direction.UP,
    Direction.UP: Direction.RIGHT,
}

REFLECTIONS = {
    t.MIRROR_SLASH: _SLASH,
    t.MIRROR_BACKSLASH: _BACKSLASH,
    t.DOUBLE_MIRROR: _DOUBLE,
    t.DOUBLE_MIRROR_LOWER: _DOUBLE,
}

DIRECTION_NAMES = {
    Direction.UP: "Up",
    Direction.DOWN: "Down",
    Direction.LEFT: "Left",
    Direction.RIGHT: "Right",
}


def reflect(direction, tile):
    """Return the direction after hitting ``tile``."""
    table = REFLECTIONS.get(tile)
    if table is None:
        return direction
    return table[direction]


def opposite(direction):
    """Return the direction facing the other way."""
    return _OPPOSITE[direction]


@dataclass(frozen=True)
class StepResult:
    """One simulation tick."""

    previous: tuple
    row: int
    col: int
    direction: Direction
    tile: str
    outcome: Outcome
    wrapped: bool = False
    reflected: bool = False
    blocked: bool = False

    @property
    def position(self):
        return (self.row, self.col)


class LightPath:
    """Mutable state of one beam run."""

    def __init__(self, level, direction, overrides=None, max_steps=5000):
        if not isinstance(direction, Direction):
            raise TypeError("direction must be a Direction")
        self.level = level
        self.overrides = dict(overrides or {})
        self.max_steps = max(1, int(max_steps))
        self.row, self.col = level.start
        self.direction = direction
        self.outcome = Outcome.MOVING
        self.steps = 0
        self.trail = [(self.row, self.col)]
        self.results = []
        self.visited = {(self.row, self.col, self.direction)}
        self.last_result = None
        self.wraps = 0
        self.reflections = 0

    @property
    def position(self):
        return (self.row, self.col)

    @property
    def finished(self):
        return self.outcome is not Outcome.MOVING

    def tile_at(self, row, col):
        """Return the effective tile, including player placements."""
        override = self.overrides.get((row, col))
        if override is not None:
            return override
        return self.level.tile(row, col)

    def step(self):
        """Advance the beam once and return the tick result."""
        if self.finished:
            return None
        start = (self.row, self.col)
        delta_row, delta_col = VECTORS[self.direction]
        next_row = self.row + delta_row
        next_col = self.col + delta_col
        wrapped = False

        if next_row < 0:
            next_row = self.level.height - 1
            wrapped = True
        elif next_row >= self.level.height:
            next_row = 0
            wrapped = True
        if next_col < 0:
            next_col = self.level.width - 1
            wrapped = True
        elif next_col >= self.level.width:
            next_col = 0
            wrapped = True

        tile = self.tile_at(next_row, next_col)
        if wrapped:
            self.wraps += 1

        if tile == t.WALL:
            self.outcome = Outcome.BLOCKED
            result = StepResult(
                previous=start,
                row=self.row,
                col=self.col,
                direction=self.direction,
                tile=tile,
                outcome=self.outcome,
                wrapped=wrapped,
                blocked=True,
            )
            self.last_result = result
            self.results.append(result)
            return result

        reflected = t.is_mirror(tile)
        if reflected:
            self.direction = reflect(self.direction, tile)
            self.reflections += 1

        self.row, self.col = next_row, next_col
        self.steps += 1
        self.trail.append((self.row, self.col))

        outcome = Outcome.MOVING
        if t.is_goal(tile):
            outcome = Outcome.WIN
        else:
            state = (self.row, self.col, self.direction)
            if state in self.visited:
                outcome = Outcome.LOOP
            elif self.steps >= self.max_steps:
                outcome = Outcome.MAX_STEPS
            else:
                self.visited.add(state)
        self.outcome = outcome
        result = StepResult(
            previous=start,
            row=self.row,
            col=self.col,
            direction=self.direction,
            tile=tile,
            outcome=outcome,
            wrapped=wrapped,
            reflected=reflected,
        )
        self.last_result = result
        self.results.append(result)
        return result

    def run(self, limit=None):
        """Advance until the beam stops or ``limit`` ticks elapse."""
        budget = self.max_steps if limit is None else max(0, int(limit))
        while not self.finished and budget > 0:
            self.step()
            budget -= 1
        return self

    def simulate(self, direction=None):
        """Reset to the start and run to completion."""
        if direction is not None:
            self.__init__(
                self.level,
                direction,
                overrides=self.overrides,
                max_steps=self.max_steps,
            )
        return self.run()

    @property
    def segments(self):
        """Return consecutive trail pairs for drawing."""
        return list(zip(self.trail, self.trail[1:]))


def simulate(level, direction, placements=None, max_steps=5000):
    """Convenience wrapper: run one beam and return its :class:`LightPath`."""
    path = LightPath(
        level,
        direction,
        overrides=placements,
        max_steps=max_steps,
    )
    return path.run()
