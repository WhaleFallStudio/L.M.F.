# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Level model and map file parser.

Map files are plain text.  A level is a rectangular block of map
characters, separated from the next level by one or more blank lines.
Lines whose first non-space character is ``;`` are comments and may
carry metadata::

    ; name: First Light
    ; author: BerryFox
    ; par: 1
    #######
    #@   $#
    #######

The parser is deliberately strict: unknown tiles make the level get
skipped with a warning instead of producing a half broken board.
"""

import re
from dataclasses import dataclass, replace
from pathlib import Path

from lmf.core import tiles as t

_META_RE = re.compile(
    r"^;\s*(name|author|par)\s*[:=]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_TAB_RE = re.compile(r"\t")


@dataclass(frozen=True)
class Level:
    """One immutable puzzle board."""

    number: int
    name: str
    rows: tuple
    start: tuple
    source: str = ""
    author: str = ""
    par: int = 0

    @property
    def height(self):
        return len(self.rows)

    @property
    def width(self):
        return len(self.rows[0]) if self.rows else 0

    def tile(self, row, col):
        """Return the tile at ``(row, col)``; outside maps are walls."""
        if 0 <= row < self.height and 0 <= col < self.width:
            return self.rows[row][col]
        return t.WALL

    def is_inside(self, row, col):
        """Return whether the coordinate is on the board."""
        return 0 <= row < self.height and 0 <= col < self.width

    def positions_of(self, tile):
        """Return every position carrying ``tile``."""
        found = []
        for row, line in enumerate(self.rows):
            for col, char in enumerate(line):
                if char == tile:
                    found.append((row, col))
        return found

    @property
    def walls(self):
        return [p for p in self._all_positions() if t.is_wall(p[2])]

    @property
    def mirrors(self):
        return [p for p in self._all_positions() if t.is_mirror(p[2])]

    @property
    def goals(self):
        return [p for p in self._all_positions() if t.is_goal(p[2])]

    @property
    def placeholders(self):
        return self._all_positions(t.PLACEHOLDER)

    def _all_positions(self, only=None):
        found = []
        for row, line in enumerate(self.rows):
            for col, char in enumerate(line):
                if only is None or char == only:
                    found.append((row, col, char))
        return found

    def with_tiles(self, changes):
        """Return a copy where ``changes`` maps coordinates to tiles."""
        if not changes:
            return self
        rows = [list(line) for line in self.rows]
        for (row, col), tile in changes.items():
            if not self.is_inside(row, col):
                raise ValueError("tile outside the board")
            rows[row][col] = tile
        new_rows = tuple("".join(line) for line in rows)
        return replace(self, rows=new_rows)

    def to_text(self):
        """Render the level as plain map text (useful in tests)."""
        return "\n".join(self.rows)


@dataclass
class ParseReport:
    """Result of parsing one or more map files."""

    levels: list
    warnings: list

    def __bool__(self):
        return bool(self.levels)


def parse_levels(text, source=""):
    """Parse ``text`` and return a :class:`ParseReport`."""
    levels = []
    warnings = []
    block = []
    meta = {}
    block_line = 0

    def flush():
        nonlocal block, meta, block_line
        if not block:
            meta = {}
            return
        level = _build_level(
            block, meta, len(levels) + 1, source, block_line, warnings
        )
        if level is not None:
            levels.append(level)
        block = []
        meta = {}
        block_line = 0

    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for index, raw in enumerate(lines, start=1):
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            flush()
            continue
        if _TAB_RE.search(line):
            warnings.append(
                "{}:{}: tab character ignored".format(source, index)
            )
            line = line.replace("\t", t.FLOOR)
        if stripped.startswith(";"):
            match = _META_RE.match(stripped)
            if match:
                key = match.group(1).lower()
                value = match.group(2).strip()
                if key == "par":
                    try:
                        meta["par"] = max(0, int(value))
                    except ValueError:
                        warnings.append(
                            "{}:{}: invalid par value {!r}".format(
                                source, index, value
                            )
                        )
                else:
                    meta[key] = value
            continue
        if not block:
            block_line = index
        block.append(line)

    flush()
    if not levels:
        warnings.append("{}: no valid levels found".format(source))
    return ParseReport(levels=levels, warnings=warnings)


def _build_level(block, meta, number, source, first_line, warnings):
    width = max(len(line) for line in block)
    rows = [line.ljust(width, t.FLOOR) for line in block]
    where = "{}:{}".format(source, first_line) if source else "level block"

    bad = []
    for row, line in enumerate(rows):
        for col, char in enumerate(line):
            if char not in t.ALL_TILES:
                bad.append((row, col, char))
    if bad:
        row, col, char = bad[0]
        warnings.append(
            "{}: skipping level (unknown tile {!r} at row {}, col {}; "
            "{} bad tiles)".format(where, char, row, col, len(bad))
        )
        return None

    starts = [
        (row, col)
        for row, line in enumerate(rows)
        for col, char in enumerate(line)
        if char == t.START
    ]
    if not starts:
        warnings.append("{}: skipping level (no '@' start)".format(where))
        return None
    if len(starts) > 1:
        warnings.append(
            "{}: multiple '@' starts, using the first one".format(where)
        )
        first = starts[0]
        rows = [
            "".join(
                t.FLOOR
                if char == t.START and (row, col) != first
                else char
                for col, char in enumerate(line)
            )
            for row, line in enumerate(rows)
        ]

    if not any(t.is_goal(char) for line in rows for char in line):
        warnings.append("{}: skipping level (no goal tile)".format(where))
        return None

    name = meta.get("name") or "Level {}".format(number)
    author = meta.get("author", "")
    par = int(meta.get("par", 0))
    return Level(
        number=number,
        name=name,
        rows=tuple(rows),
        start=starts[0],
        source=source,
        author=author,
        par=par,
    )


def load_levels(path):
    """Read a map file and parse every level in it."""
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return ParseReport([], ["cannot read {}: {}".format(path, exc)])

    text = None
    for encoding in ("utf-8-sig", "gbk"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        return ParseReport(
            [], ["{}: file is neither UTF-8 nor GBK".format(path)]
        )
    return parse_levels(text, source=str(path))


def load_campaign(directory, pattern="map*.txt"):
    """Load and concatenate every map file matching ``pattern``."""
    directory = Path(directory)
    levels = []
    warnings = []
    if not directory.is_dir():
        return ParseReport(
            [], ["map directory not found: {}".format(directory)]
        )
    for path in sorted(directory.glob(pattern)):
        report = load_levels(path)
        warnings.extend(report.warnings)
        for level in report.levels:
            levels.append(
                replace(level, number=len(levels) + 1)
            )
    if not levels:
        warnings.append("no levels loaded from {}".format(directory))
    return ParseReport(levels=levels, warnings=warnings)


def validate_level(level):
    """Return a list of structural problems for one level."""
    issues = []
    if not level.rows:
        return ["empty level"]
    if level.width < 3 or level.height < 3:
        issues.append("level is smaller than 3x3")
    if not level.is_inside(*level.start):
        issues.append("start position is outside the board")
    if not level.goals:
        issues.append("level has no goal")
    return issues
