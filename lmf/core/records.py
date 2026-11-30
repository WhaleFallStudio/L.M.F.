# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Run logs and per level best records."""

import glob
import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from lmf.core import persistence


def format_duration(seconds):
    """Format a duration as ``m:ss.s`` (or ``ss.s`` below one minute)."""
    try:
        value = max(0.0, float(seconds))
    except (TypeError, ValueError):
        value = 0.0
    minutes, remainder = divmod(value, 60.0)
    if minutes >= 1:
        return "{:d}:{:04.1f}".format(int(minutes), remainder)
    return "{:.1f}s".format(remainder)


def format_moves(moves):
    """Format a move count for the HUD."""
    try:
        return "{:d}".format(int(moves))
    except (TypeError, ValueError):
        return "0"


class RunLog:
    """Append only daily text log."""

    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.last_error = ""

    def log(self, subject, message=""):
        """Append one timestamped line to today's log file."""
        now = datetime.now()
        path = self.directory / "{:04d}-{:02d}-{:02d}.txt".format(
            now.year, now.month, now.day
        )
        line = "[{:02d}:{:02d}:{:02d}][{}] {}".format(
            now.hour, now.minute, now.second, subject, message
        ).rstrip()
        try:
            with path.open("a", encoding="utf-8") as stream:
                stream.write(line + "\n")
        except OSError as exc:
            self.last_error = str(exc)
        return line


@dataclass
class LevelRecord:
    """Best known result for one level."""

    level: int
    best_time: float = 0.0
    best_moves: int = 0
    attempts: int = 0
    completions: int = 0
    last_played: str = ""

    @property
    def completed(self):
        return self.completions > 0

    def to_dict(self):
        return {
            "best_time": self.best_time,
            "best_moves": self.best_moves,
            "attempts": self.attempts,
            "completions": self.completions,
            "last_played": self.last_played,
        }


@dataclass
class RecordUpdate:
    """Result of submitting one finished or failed attempt."""

    record: LevelRecord
    new_best_time: bool = False
    new_best_moves: bool = False

    @property
    def is_new_best(self):
        return self.new_best_time or self.new_best_moves


class RecordBook:
    """Persistent collection of :class:`LevelRecord` objects."""

    def __init__(self, path):
        self.path = Path(path)
        self._records = {}
        self._load()

    def _load(self):
        data = persistence.read_json(self.path, default=None)
        levels = {}
        if isinstance(data, dict):
            levels = data.get("levels", {})
        if not isinstance(levels, dict):
            levels = {}
        for key, value in levels.items():
            try:
                number = int(key)
            except (TypeError, ValueError):
                continue
            if not isinstance(value, dict):
                continue
            self._records[number] = LevelRecord(
                level=number,
                best_time=_safe_float(value.get("best_time")),
                best_moves=_safe_int(value.get("best_moves")),
                attempts=_safe_int(value.get("attempts")),
                completions=_safe_int(value.get("completions")),
                last_played=str(value.get("last_played", "")),
            )

    def _save(self):
        payload = {
            "version": 2,
            "levels": {
                str(number): record.to_dict()
                for number, record in sorted(self._records.items())
            },
        }
        persistence.write_json(self.path, payload)

    def get(self, level):
        """Return the record for ``level`` (creating it if needed)."""
        return self._records.get(level, LevelRecord(level=level))

    def all(self):
        """Return every record sorted by level number."""
        return [
            self._records[number]
            for number in sorted(self._records)
        ]

    def submit(self, level, seconds, moves, completed):
        """Record one attempt and report whether it set a new best."""
        record = self._records.get(level, LevelRecord(level=level))
        previous_time = record.best_time
        previous_moves = record.best_moves
        record.attempts += 1
        record.last_played = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_best_time = False
        new_best_moves = False
        if completed:
            record.completions += 1
            seconds = _safe_float(seconds)
            moves = _safe_int(moves)
            if previous_time <= 0 or seconds < previous_time:
                record.best_time = seconds
                new_best_time = True
            if previous_moves <= 0 or moves < previous_moves:
                record.best_moves = moves
                new_best_moves = True
        self._records[level] = record
        self._save()
        return RecordUpdate(
            record=record,
            new_best_time=new_best_time,
            new_best_moves=new_best_moves,
        )

    def import_legacy(self, directory):
        """Import ``data/use_time/.../level_N.json`` files once."""
        imported = 0
        for path in glob.glob(os.path.join(str(directory), "level_*.json")):
            data = persistence.read_json(path, default=None)
            if not isinstance(data, dict):
                continue
            if not data.get("completed"):
                continue
            try:
                number = int(data.get("level"))
            except (TypeError, ValueError):
                continue
            seconds = _safe_float(data.get("time_seconds"))
            moves = _safe_int(data.get("moves"))
            record = self._records.get(number, LevelRecord(level=number))
            if record.best_time <= 0 or 0 < seconds < record.best_time:
                record.best_time = seconds
            if record.best_moves <= 0 or 0 < moves < record.best_moves:
                record.best_moves = moves
            record.completions = max(record.completions, 1)
            record.attempts = max(record.attempts, 1)
            self._records[number] = record
            imported += 1
        if imported:
            self._save()
        return imported


def _safe_float(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    if number != number:
        return 0.0
    return max(0.0, number)


def _safe_int(value):
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0


def load_legacy_records(directory):
    """Return legacy records without touching the record book."""
    found = []
    for path in glob.glob(os.path.join(str(directory), "level_*.json")):
        try:
            with open(path, "r", encoding="utf-8") as stream:
                data = json.load(stream)
        except (OSError, ValueError):
            continue
        found.append(data)
    return found
