# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Start L.M.F. directly in the puzzle scene."""

from lmf.cli import main as cli_main


def main(argv=None):
    """Run the game scene (kept for v2.1 command line compatibility)."""
    cli_main("play", argv)


if __name__ == "__main__":
    main()
