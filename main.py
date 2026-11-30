# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""L.M.F. launcher: menu, game and help in one application.

The old v2.1 build launched ``play.py`` and ``help.py`` as separate
processes while the menu kept its own mixer open.  This build keeps a
single process for the UI and one dedicated audio process instead.
"""

from lmf.cli import main as cli_main


def main(argv=None):
    """Run the main menu."""
    cli_main("menu", argv)


if __name__ == "__main__":
    main()
