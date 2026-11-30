# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Shared command line entry points for the pygame build."""

import argparse
import multiprocessing
import sys
import traceback
from pathlib import Path


def build_parser():
    """Create the command line parser used by every launcher."""
    parser = argparse.ArgumentParser(
        prog="lmf",
        description="L.M.F. - Light Mirror Flag",
    )
    parser.add_argument(
        "--level",
        type=int,
        default=1,
        help="start at this level number (1 based)",
    )
    parser.add_argument(
        "--windowed",
        action="store_true",
        help="force windowed mode for this run",
    )
    return parser


def _write_crash_log():
    root = Path(__file__).resolve().parent.parent
    log_dir = root / "data" / "logs"
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "crash.log").write_text(
            traceback.format_exc(),
            encoding="utf-8",
        )
    except OSError:
        pass


def run(mode="menu", argv=None):
    """Start the game in ``menu``, ``play`` or ``help`` mode."""
    args = build_parser().parse_args(argv)
    from lmf.app import App

    app = App()
    if args.windowed:
        app.settings.fullscreen = False
    if mode == "play":
        app.start_game(max(0, args.level - 1))
    elif mode == "help":
        from lmf.scenes.help_scene import HelpScene

        app.set_scene(HelpScene(app, overlay=False))
    app.run()


def main(mode="menu", argv=None):
    """Multiprocessing safe launcher with crash logging."""
    multiprocessing.freeze_support()
    try:
        run(mode, argv)
    except SystemExit:
        raise
    except BaseException:
        _write_crash_log()
        traceback.print_exc()
        print(
            "L.M.F. stopped with an error. See data/logs/crash.log.",
            file=sys.stderr,
        )
        raise
