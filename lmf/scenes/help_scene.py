# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Scrollable help overlay backed by ``data/help.lmf``."""

import pygame

from lmf.core import help_markup
from lmf.scenes.base import Scene
from lmf.ui.markup_view import MarkupView
from lmf.ui.widgets import Button

FALLBACK_HELP = """
<h1>Help</h1>
<p>The help document could not be loaded.</p>
<p>Controls: arrows aim, Tab opens build mode, WASD moves the camera.</p>
"""


class HelpScene(Scene):
    """Show the L.M.F. manual with mouse and keyboard scrolling."""

    def __init__(self, app, overlay=True):
        super().__init__(app, overlay=overlay)
        self.panel = pygame.Rect(60, 36, 840, 528)
        self.scroll = 0
        self.document = self._load_document()
        self.view = MarkupView(
            app, self.document, self.panel.width - 64
        )
        self.viewport = pygame.Rect(
            self.panel.x + 32,
            self.panel.y + 78,
            self.panel.width - 64,
            self.panel.height - 136,
        )
        self.add_widget(
            Button(
                app,
                (self.panel.right - 152, self.panel.bottom - 52, 120, 36),
                "Back",
                self.close,
                style="secondary",
                font_size=17,
            )
        )

    def _load_document(self):
        path = self.app.paths.user("help.lmf")
        if not path.exists():
            path = self.app.paths.asset("data", "help.lmf")
        document = help_markup.parse_file(path)
        if not document.blocks:
            document = help_markup.parse_markup(FALLBACK_HELP)
            for warning in document.warnings:
                self.app.log.log("help", warning)
        return document

    @property
    def max_scroll(self):
        return max(0, self.view.height - self.viewport.height)

    def _scroll_by(self, amount):
        self.scroll = max(
            0, min(self.max_scroll, self.scroll + int(amount))
        )

    def on_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self._scroll_by(36)
                return True
            if event.key in (pygame.K_UP, pygame.K_w):
                self._scroll_by(-36)
                return True
            if event.key == pygame.K_PAGEDOWN:
                self._scroll_by(self.viewport.height - 40)
                return True
            if event.key == pygame.K_PAGEUP:
                self._scroll_by(-self.viewport.height + 40)
                return True
            if event.key == pygame.K_HOME:
                self.scroll = 0
                return True
            if event.key == pygame.K_END:
                self.scroll = self.max_scroll
                return True
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 4:
                self._scroll_by(-48)
                return True
            if event.button == 5:
                self._scroll_by(48)
                return True
        return super().on_event(event)

    def on_draw(self, surface):
        self.draw_panel(
            surface,
            self.panel,
            "Help",
            "L.M.F. manual  ·  scroll with the wheel or arrow keys",
        )
        self.view.draw(
            surface,
            (self.viewport.x, self.viewport.y),
            self.viewport,
            self.scroll,
        )
        self.view.draw_scrollbar(surface, self.viewport, self.scroll)
