# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Small, dependency free persistence helpers."""

import json
import os
import tempfile
from pathlib import Path


def atomic_write_text(path, text, encoding="utf-8"):
    """Write ``text`` to ``path`` without ever leaving a partial file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp",
        dir=str(path.parent),
    )
    try:
        with os.fdopen(handle, "w", encoding=encoding, newline="\n") as stream:
            stream.write(text)
        os.replace(temp_name, str(path))
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def read_json(path, default=None):
    """Read JSON from ``path``; return ``default`` on any failure."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        return json.loads(text)
    except (OSError, ValueError):
        return default


def write_json(path, data, indent=2):
    """Serialize ``data`` as UTF-8 JSON and write it atomically."""
    payload = json.dumps(
        data,
        indent=indent,
        ensure_ascii=False,
        sort_keys=True,
    )
    atomic_write_text(path, payload + "\n")
