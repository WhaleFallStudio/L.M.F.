# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""L.M.F. (Light Mirror Flag) package.

The package is split into two layers:

* :mod:`lmf.core` contains pure Python game logic.  It never imports
  pygame, so it can be unit tested on any machine.
* :mod:`lmf.ui` and :mod:`lmf.scenes` contain the pygame front end.
"""

__version__ = "2.2.0"
__game_name__ = "Light Mirror Flag"
__studio__ = "Whale Fall Studio"
