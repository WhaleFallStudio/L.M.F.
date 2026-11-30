# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""About pages: the game, the studio and the team."""

import pygame

from lmf import __studio__, __version__
from lmf.scenes.base import Scene
from lmf.ui import theme
from lmf.ui.widgets import Button, IconButton

PAGES = (
    {
        "title": "About L.M.F.",
        "subtitle": "A light path puzzle",
        "body": "studio/About_LMF.txt",
        "image": "studio/鲸落工作室(宣传).jpeg",
    },
    {
        "title": "Whale Fall Studio",
        "subtitle": "One whale fall, all things born",
        "body": "studio/About_our_studio.txt",
        "image": "studio/鲸落工作室(图标).png",
    },
    {
        "title": "BerryFox",
        "subtitle": "Developer and level designer",
        "body": "about_members/About_members_BerryFox.txt",
        "image": "about_members/member_BerryFox_head_portrait.jpeg",
    },
    {
        "title": "Thank You",
        "subtitle": "For playing",
        "body": "",
        "image": "",
    },
)

THANKS = (
    "Thanks to Carbon and Andy for the original idea and the levels.\n\n"
    "Thanks to every player who reported a bug or suggested a mirror.\n\n"
    "Thanks to the Godot and pygame communities for their tools.\n\n"
    "This build is part of the v2.2 rewrite: the pygame version and a "
    "Godot 4 version live side by side in the same repository.\n\n"
    "L.M.F. is released under the Mulan PSL v2 license."
)


class AboutScene(Scene):
    """Four page about screen with keyboard navigation."""

    def __init__(self, app):
        super().__init__(app)
        self.panel = pygame.Rect(60, 36, 840, 528)
        self.page = 0
        self._body_cache = {}
        self._image_cache = {}
        self.prev_button = Button(
            app,
            (self.panel.x + 28, self.panel.bottom - 58, 116, 38),
            "Previous",
            lambda: self.set_page(self.page - 1),
            style="secondary",
            font_size=16,
        )
        self.next_button = Button(
            app,
            (self.panel.right - 144, self.panel.bottom - 58, 116, 38),
            "Next",
            lambda: self.set_page(self.page + 1),
            style="primary",
            font_size=16,
        )
        self.add_widget(self.prev_button)
        self.add_widget(self.next_button)
        self.add_widget(
            Button(
                app,
                (self.panel.centerx - 60, self.panel.bottom - 58, 120, 38),
                "Main Menu",
                app.go_menu,
                style="ghost",
                font_size=16,
            )
        )
        self.add_widget(
            IconButton(
                app,
                (self.panel.right - 52, self.panel.y + 14, 34, 34),
                "close",
                app.go_menu,
            )
        )
        self.set_page(0)

    def set_page(self, index):
        """Show a page and update the navigation buttons."""
        index = max(0, min(len(PAGES) - 1, index))
        if index == self.page and hasattr(self, "prev_button"):
            self._update_buttons()
            return
        self.page = index
        self._update_buttons()

    def _update_buttons(self):
        self.prev_button.set_enabled(self.page > 0)
        self.next_button.set_enabled(self.page < len(PAGES) - 1)

    def _read_body(self, page):
        if page["body"]:
            if page["body"] not in self._body_cache:
                path = self.app.paths.user(page["body"])
                try:
                    self._body_cache[page["body"]] = path.read_text(
                        encoding="utf-8"
                    )
                except OSError:
                    self._body_cache[page["body"]] = ""
            return self._body_cache[page["body"]]
        return THANKS

    def _image(self, page):
        source = page.get("image")
        if not source:
            return None
        if source in self._image_cache:
            return self._image_cache[source]
        image = self.app.images.load(source)
        width, height = image.get_size()
        ratio = min(300.0 / max(1, width), 360.0 / max(1, height))
        size = (
            max(1, int(width * ratio)),
            max(1, int(height * ratio)),
        )
        scaled = self.app.images.load(source, size)
        self._image_cache[source] = scaled
        return scaled

    def on_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self.set_page(self.page - 1)
                return True
            if event.key in (pygame.K_RIGHT, pygame.K_d):
                self.set_page(self.page + 1)
                return True
            if event.key == pygame.K_ESCAPE:
                self.app.go_menu()
                return True
        return super().on_event(event)

    def on_draw(self, surface):
        surface.blit(self.app.background, (0, 0))
        glow = theme.glow_surface(280, theme.COLORS["accent_dark"])
        surface.blit(glow, (surface.get_width() - 380, -120))
        page = PAGES[self.page]
        self.draw_panel(
            surface,
            self.panel,
            page["title"],
            page["subtitle"],
        )
        image = self._image(page)
        if image is not None:
            image_rect = image.get_rect()
            image_rect.topleft = (
                self.panel.x + 30,
                self.panel.y + 92,
            )
            theme.draw_shadow(surface, image_rect, radius=10, alpha=80)
            surface.blit(image, image_rect)
            text_x = image_rect.right + 26
            text_width = self.panel.right - 28 - text_x
        else:
            text_x = self.panel.x + 36
            text_width = self.panel.width - 72
        body = self._read_body(page)
        font = self.app.fonts.get(14)
        lines = self.app.fonts.wrapped(body, 14, text_width)
        y = self.panel.y + 92
        clip = pygame.Rect(
            text_x,
            y,
            text_width,
            self.panel.bottom - 74 - y,
        )
        previous = surface.get_clip()
        surface.set_clip(clip)
        for line in lines:
            if y > clip.bottom:
                break
            theme.draw_text(
                surface, line, (text_x, y), font, theme.COLORS["text"]
            )
            y += 22
        surface.set_clip(previous)
        self._draw_page_dots(surface)
        theme.draw_text(
            surface,
            "{}  ·  v{}".format(__studio__, __version__),
            (self.panel.x + 28, self.panel.bottom - 92),
            self.app.fonts.get(theme.SIZES["tiny"]),
            theme.COLORS["dim"],
        )

    def _draw_page_dots(self, surface):
        total = len(PAGES)
        gap = 16
        start = self.panel.right - 28 - (total - 1) * gap
        y = self.panel.y + 32
        for index in range(total):
            color = (
                theme.COLORS["accent"]
                if index == self.page
                else theme.COLORS["border"]
            )
            pygame.draw.circle(
                surface, color, (start + index * gap, y), 4
            )
