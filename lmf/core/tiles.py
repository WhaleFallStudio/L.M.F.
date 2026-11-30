# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Tile constants shared by the parser, renderer and solver."""

FLOOR = " "
WALL = "#"
GLASS = "*"
MIRROR_SLASH = "/"
MIRROR_BACKSLASH = "\\"
DOUBLE_MIRROR = "X"
DOUBLE_MIRROR_LOWER = "x"
GOAL = "$"
GHOST_GOAL = "\u00a5"
START = "@"
PLACEHOLDER = "+"

MIRROR_TILES = frozenset(
    {
        MIRROR_SLASH,
        MIRROR_BACKSLASH,
        DOUBLE_MIRROR,
        DOUBLE_MIRROR_LOWER,
    }
)

WALL_TILES = frozenset({WALL, GLASS})
GOAL_TILES = frozenset({GOAL, GHOST_GOAL})
START_TILES = frozenset({START})
PLACEHOLDER_TILES = frozenset({PLACEHOLDER})

ALL_TILES = frozenset(
    {
        FLOOR,
        WALL,
        GLASS,
        MIRROR_SLASH,
        MIRROR_BACKSLASH,
        DOUBLE_MIRROR,
        DOUBLE_MIRROR_LOWER,
        GOAL,
        GHOST_GOAL,
        START,
        PLACEHOLDER,
    }
)

PLACEABLE_TILES = frozenset({FLOOR, PLACEHOLDER})

TILE_LEGEND = (
    ("#", "Opaque wall"),
    ("*", "Transparent wall"),
    ("/", "Mirror (slash)"),
    ("\\", "Mirror (backslash)"),
    ("X", "Double mirror"),
    ("$", "Goal"),
    ("\u00a5", "Ghost goal"),
    ("@", "Light start"),
    ("+", "Placeholder"),
    (" ", "Floor"),
)


def is_mirror(tile):
    """Return ``True`` for every mirror tile."""
    return tile in MIRROR_TILES


def is_wall(tile):
    """Return ``True`` for opaque and transparent walls."""
    return tile in WALL_TILES


def is_goal(tile):
    """Return ``True`` for every goal tile."""
    return tile in GOAL_TILES


def is_placeable(tile):
    """Return ``True`` when the player may build on the tile."""
    return tile in PLACEABLE_TILES


def display_name(tile):
    """Return a human readable name for a map tile."""
    names = {
        FLOOR: "Floor",
        WALL: "Opaque wall",
        GLASS: "Transparent wall",
        MIRROR_SLASH: "Mirror /",
        MIRROR_BACKSLASH: "Mirror \\",
        DOUBLE_MIRROR: "Double mirror X",
        DOUBLE_MIRROR_LOWER: "Double mirror x",
        GOAL: "Goal",
        GHOST_GOAL: "Ghost goal",
        START: "Start",
        PLACEHOLDER: "Placeholder",
    }
    return names.get(tile, "Unknown")
