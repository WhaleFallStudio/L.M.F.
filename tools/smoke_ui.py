# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Headless UI smoke test using tests/stub/pygame.

Run from the project root::

    python tools/smoke_ui.py

It creates the real App, walks through the menu, plays level 1, enters
build mode, places and undoes a mirror, opens every overlay and quits.
"""

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests" / "stub"))
sys.path.insert(0, str(ROOT))

os.environ["LMF_DATA_DIR"] = tempfile.mkdtemp(prefix="lmf-smoke-")
os.environ["LMF_DISABLE_AUDIO"] = "1"

import pygame  # noqa: E402

from lmf.app import App  # noqa: E402

KEY = pygame.KEYDOWN
MOUSE = pygame.MOUSEBUTTONDOWN


def key_event(key, mod=0, unicode=""):
    return pygame.event.Event(
        KEY, {"key": key, "mod": mod, "unicode": unicode}
    )


def click(position, button=1):
    return [
        pygame.event.Event(
            MOUSE, {"button": button, "pos": position}
        ),
        pygame.event.Event(
            pygame.MOUSEBUTTONUP, {"button": button, "pos": position}
        ),
    ]


def tick(app, frames=1):
    for _ in range(frames):
        app._handle_events()
        if app.scene is not None:
            app.scene.update(1.0 / 60.0)
        app._draw()
        app.time += 1.0 / 60.0


def push(app, events):
    for event in events:
        pygame.event.push(event)


def main():
    app = App()
    tick(app, 4)
    assert app.scene.__class__.__name__ == "MainMenuScene"

    push(app, [key_event(pygame.K_RETURN)])
    tick(app, 3)
    assert app.scene.__class__.__name__ == "GameScene", app.scene
    game = app.scene
    assert game.state.name == "AIMING"

    push(app, [key_event(pygame.K_RIGHT)])
    tick(app, 120)
    assert game.state.name == "WIN", game.state
    tick(app, 2)

    push(app, [key_event(pygame.K_RETURN)])
    tick(app, 2)
    assert game.state.name == "AIMING", game.state

    push(app, [key_event(pygame.K_TAB)])
    tick(app, 2)
    assert game.state.name == "PLACEMENT", game.state
    cell = game._first_placeable()
    assert cell is not None
    position = game.board.screen_rect(
        cell[0], cell[1], game.camera
    ).center
    push(app, click(position))
    tick(app, 2)
    assert len(game.placements) == 1, game.placements

    push(app, [key_event(pygame.K_z)])
    tick(app, 2)
    assert len(game.placements) == 0, game.placements

    push(app, [key_event(pygame.K_ESCAPE)])
    tick(app, 2)
    assert game.state.name == "AIMING", game.state

    push(app, [key_event(pygame.K_p)])
    tick(app, 2)
    assert game.state.name == "PAUSED", game.state
    push(app, [key_event(pygame.K_p)])
    tick(app, 2)
    assert game.state.name == "AIMING", game.state

    app.open_settings()
    tick(app, 3)
    assert app.scene.__class__.__name__ == "SettingsOverlay"
    app.scene.close()
    tick(app, 2)
    assert app.scene is game

    app.open_help()
    tick(app, 3)
    assert app.scene.__class__.__name__ == "HelpScene"
    push(app, [key_event(pygame.K_DOWN)])
    tick(app, 2)
    push(app, [key_event(pygame.K_ESCAPE)])
    tick(app, 2)
    assert app.scene is game

    app.open_about()
    tick(app, 3)
    assert app.scene.__class__.__name__ == "AboutScene"
    push(app, [key_event(pygame.K_RIGHT)])
    tick(app, 2)
    push(app, [key_event(pygame.K_ESCAPE)])
    tick(app, 2)
    assert app.scene.__class__.__name__ == "MainMenuScene"

    app.open_login()
    tick(app, 3)
    assert app.scene.__class__.__name__ == "LoginScene"
    login = app.scene
    login.mode = "register"
    login._update_mode()
    login.username_input.text = "smoke_user"
    login.password_input.text = "secret"
    login.confirm_input.text = "secret"
    login._submit()
    tick(app, 3)
    assert app.scene is login
    login.password_input.text = "secret"
    login._submit()
    tick(app, 3)
    assert app.user == "smoke_user", app.user
    assert app.scene.__class__.__name__ == "MainMenuScene"
    assert app.records is not None

    tick(app, 4)
    app.quit()
    print("smoke ok: menu, game, build, overlays, login")


if __name__ == "__main__":
    main()
