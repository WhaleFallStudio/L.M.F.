# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Find minimal mirror placements for a level.

Usage::

    python tools/solve_level.py maps/Part0/map0.txt 3 --depth 2

The search is exhaustive up to ``--depth`` placements, which is fine
for hand made levels but not for very large boards.
"""

import argparse
import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lmf.core import light, solver, tiles as t  # noqa: E402
from lmf.core.levels import load_levels  # noqa: E402

MIRRORS = ("/", "\\", "X")
DIRECTIONS = (
    light.Direction.UP,
    light.Direction.RIGHT,
    light.Direction.DOWN,
    light.Direction.LEFT,
)


def placeable_cells(level):
    cells = []
    for row in range(level.height):
        for col in range(level.width):
            if t.is_placeable(level.tile(row, col)):
                cells.append((row, col))
    return cells


def find_solutions(level, depth, limit=1):
    solutions = []
    for placements_needed in range(0, depth + 1):
        cells = placeable_cells(level)
        if placements_needed == 0:
            for direction in DIRECTIONS:
                path = light.simulate(level, direction)
                if path.outcome is light.Outcome.WIN:
                    solutions.append(solver.Solution(direction))
                    if len(solutions) >= limit:
                        return solutions
            continue
        for combo in itertools.combinations(cells, placements_needed):
            for tiles in itertools.product(MIRRORS, repeat=placements_needed):
                placements = list(zip(combo, tiles))
                placement_map = {
                    cell: tile for cell, tile in placements
                }
                for direction in DIRECTIONS:
                    path = light.LightPath(
                        level, direction, overrides=placement_map
                    ).run()
                    if path.outcome is light.Outcome.WIN:
                        solutions.append(
                            solver.Solution(
                                direction,
                                [
                                    (cell[0], cell[1], tile)
                                    for cell, tile in placements
                                ],
                            )
                        )
                        if len(solutions) >= limit:
                            return solutions
    return solutions


def describe(solution):
    return "{} {}".format(
        solution.direction.value,
        ", ".join(
            "({},{})={}".format(row, col, tile)
            for row, col, tile in solution.placements
        )
        or "no placements",
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map_file")
    parser.add_argument("level", type=int)
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args(argv)

    report = load_levels(args.map_file)
    for warning in report.warnings:
        print("warning:", warning)
    selected = [
        level for level in report.levels if level.number == args.level
    ]
    if not selected:
        print("level not found")
        return 2
    level = selected[0]
    print("level {}: {} ({}x{})".format(
        level.number, level.name, level.width, level.height
    ))
    solutions = find_solutions(level, args.depth, limit=args.limit)
    if not solutions:
        print("no solution found up to {} placements".format(args.depth))
        return 1
    for index, solution in enumerate(solutions, start=1):
        print("solution {}: {}".format(index, describe(solution)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
