# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Main menu scene."""

import math

import pygame

from lmf import __game_name__, __studio__, __version__
from lmf.scenes.base import Scene
from lmf.ui import theme
from lmf.ui.widgets import Button, IconButton

SHOWCASE_PATH = (
    (0.5, 1.5),
    (4.5, 1.5),
    (4.5, 3.5),
    (7.5, 3.5),
    (7.5, 1.5),
    (9.5, 1.5),
)


class MainMenuScene(Scene):
    """Title screen with play, help, about and account entries."""

    def __init__(self, app):
        super().__init__(app)
        self.showcase_t = 0.0
        self.pulse = 0.0
        self._build_widgets()

    def _menu_entries(self):
        entries = [("Play", self._play)]
        if any(
            self.app.records.get(level.number).completed
            for level in self.app.levels
        ):
            entries.append(("Continue", self._continue))
        entries.extend(
            [
                ("Help", self.app.open_help),
                ("About", self.app.open_about),
                (
                    "Logout" if self.app.user else "Login / Register",
                    self._account,
                ),
                ("Quit", self.app.quit),
            ]
        )
        return entries

    def _build_widgets(self):
        self.account_button = None
        entries = self._menu_entries()
        x = 64
        y = 286
        width = 268
        height = 42
        spacing = 6
        for index, (label, callback) in enumerate(entries):
            style = "primary" if index == 0 else "secondary"
            button = self.add_widget(
                Button(
                    self.app,
                    (x, y + index * (height + spacing), width, height),
                    label,
                    callback,
                    style=style,
                    font_size=19,
                ),
                focus=index == 0,
            )
            if label in ("Logout", "Login / Register"):
                self.account_button = button
        self.add_widget(
            IconButton(
                self.app,
                (884, 20, 44, 44),
                "gear",
                self.app.open_settings,
                accent=theme.COLORS["muted"],
            )
        )

    def _play(self):
        self.app.start_game(0)

    def _continue(self):
        self.app.start_game(self.app.first_incomplete_level())

    def _account(self):
        if self.app.user:
            self.app.logout()
            self.app.audio.play_sfx("sounds/drum.ogg", 0.6)
            self.app.toast("Logged out")
            self.app.go_menu()
        else:
            self.app.open_login()

    def on_enter(self):
        if self.app.settings.music_enabled:
            self.app.audio.play_music("sounds/bg_sound.ogg")

    def on_update(self, dt):
        self.showcase_t += dt
        self.pulse += dt
        if self.showcase_t > 3.2:
            self.showcase_t = 0.0
        if self.account_button is not None:
            wanted = "Logout" if self.app.user else "Login / Register"
            if self.account_button.text != wanted:
                self.account_button.text = wanted

    def on_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.app.quit()
                return True
            if event.key == pygame.K_RETURN:
                self._play()
                return True
        return super().on_event(event)

    def on_draw(self, surface):
        surface.blit(self.app.background, (0, 0))
        self._draw_rays(surface)
        self._draw_brand(surface)
        self._draw_showcase(surface)
        self._draw_footer(surface)

    def _draw_rays(self, surface):
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        origin = (surface.get_width() + 40, -60)
        for index in range(6):
            angle = math.radians(196 + index * 8)
            end = (
                origin[0] + int(math.cos(angle) * 1200),
                origin[1] + int(math.sin(angle) * 1200),
            )
            points = [origin, end, (end[0] + 70, end[1])]
            pygame.draw.polygon(
                overlay,
                (96, 206, 255, 8 + index * 2),
                points,
            )
        surface.blit(overlay, (0, 0))

    def _draw_brand(self, surface):
        icon = self.app.images.load("鲸落工作室(图标).png")
        icon_width = 72
        icon_height = max(
            1, int(icon.get_height() * icon_width / icon.get_width())
        )
        icon = self.app.images.load(
            "鲸落工作室(图标).png", (icon_width, icon_height)
        )
        surface.blit(
            icon,
            (64, 56 + (72 - icon_height) // 2),
        )
        title_font = self.app.fonts.get(31, bold=True)
        theme.draw_text(
            surface,
            __game_name__.upper(),
            (152, 62),
            title_font,
            theme.COLORS["text"],
        )
        small = self.app.fonts.get(theme.SIZES["small"])
        theme.draw_text(
            surface,
            "{}  ·  v{}".format(__studio__, __version__),
            (154, 102),
            small,
            theme.COLORS["muted"],
        )

        glow_alpha = 0.65 + 0.35 * math.sin(self.pulse * 1.5)
        accent = theme.lerp_color(
            theme.COLORS["accent_dark"],
            theme.COLORS["accent"],
            glow_alpha,
        )
        big = self.app.fonts.get(34, bold=True)
        theme.draw_text(
            surface,
            "GUIDE THE LIGHT",
            (62, 172),
            big,
            accent,
            shadow=True,
        )
        tagline = self.app.fonts.get(16)
        theme.draw_text(
            surface,
            "Bend the light. Reach the star.",
            (64, 218),
            tagline,
            theme.COLORS["muted"],
        )
        if self.app.user:
            badge = self.app.fonts.get(theme.SIZES["small"])
            theme.draw_text(
                surface,
                "Signed in as {}".format(self.app.user),
                (64, 254),
                badge,
                theme.COLORS["green"],
            )
        else:
            badge = self.app.fonts.get(theme.SIZES["small"])
            theme.draw_text(
                surface,
                "Playing as guest",
                (64, 254),
                badge,
                theme.COLORS["dim"],
            )

    def _draw_showcase(self, surface):
        panel = pygame.Rect(392, 148, 504, 330)
        theme.draw_shadow(surface, panel, radius=18, alpha=90)
        theme.fill_round_rect_border(
            surface,
            theme.COLORS["panel_dark"],
            theme.COLORS["border"],
            panel,
            radius=18,
            width=2,
        )
        inner = panel.inflate(-24, -24)
        cell = min(inner.width // 11, inner.height // 7)
        origin = (
            inner.centerx - cell * 5,
            inner.centery - cell * 3,
        )
        for row in range(6):
            for col in range(10):
                rect = pygame.Rect(
                    origin[0] + col * cell,
                    origin[1] + row * cell,
                    cell,
                    cell,
                )
                color = (
                    theme.COLORS["floor_a"]
                    if (row + col) % 2 == 0
                    else theme.COLORS["floor_b"]
                )
                pygame.draw.rect(surface, color, rect)
                pygame.draw.rect(surface, theme.COLORS["grid"], rect, 1)
        points = [
            (
                origin[0] + int(x * cell),
                origin[1] + int(y * cell),
            )
            for x, y in SHOWCASE_PATH
        ]
        for index in range(0, len(points) - 1, 2):
            corner = points[index + 1]
            pygame.draw.rect(
                surface,
                theme.COLORS["mirror"],
                (corner[0] - 8, corner[1] - 8, 16, 16),
                2,
            )
            pygame.draw.line(
                surface,
                theme.COLORS["mirror"],
                (corner[0] - 6, corner[1] + 6),
                (corner[0] + 6, corner[1] - 6),
                2,
            )
        goal = points[-1]
        radius = cell // 2
        glow = theme.glow_surface(radius * 2, theme.COLORS["gold"])
        surface.blit(
            glow,
            (goal[0] - glow.get_width() // 2,
             goal[1] - glow.get_height() // 2),
        )
        pygame.draw.circle(
            surface, theme.COLORS["goal"], goal, max(6, radius - 6)
        )

        total = 0.0
        lengths = []
        for index in range(len(points) - 1):
            delta = (
                points[index + 1][0] - points[index][0],
                points[index + 1][1] - points[index][1],
            )
            length = math.hypot(delta[0], delta[1])
            lengths.append(length)
            total += length
        distance = (self.showcase_t / 3.2) * total
        head = points[0]
        trail = [points[0]]
        for index, length in enumerate(lengths):
            if distance <= length:
                ratio = distance / max(1.0, length)
                head = (
                    int(points[index][0] + (
                        points[index + 1][0] - points[index][0]
                    ) * ratio),
                    int(points[index][1] + (
                        points[index + 1][1] - points[index][1]
                    ) * ratio),
                )
                trail.append(head)
                break
            distance -= length
            trail.append(points[index + 1])
            head = points[index + 1]
        if len(trail) >= 2:
            overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            pygame.draw.lines(
                overlay, (96, 206, 255, 70), False, trail, 10
            )
            pygame.draw.lines(
                overlay, (96, 206, 255, 150), False, trail, 4
            )
            pygame.draw.lines(
                overlay, (255, 244, 168, 230), False, trail, 2
            )
            surface.blit(overlay, (0, 0))
        glow = theme.glow_surface(cell, theme.COLORS["light"])
        surface.blit(
            glow,
            (head[0] - glow.get_width() // 2,
             head[1] - glow.get_height() // 2),
        )
        pygame.draw.circle(surface, theme.COLORS["light"], head, 5)

    def _draw_footer(self, surface):
        font = self.app.fonts.get(theme.SIZES["tiny"])
        theme.draw_text(
            surface,
            "(c) 2026 {}  ·  Mulan PSL v2".format(__studio__),
            (64, surface.get_height() - 32),
            font,
            theme.COLORS["dim"],
        )
        theme.draw_text(
            surface,
            "WASD camera  ·  Arrows aim  ·  Tab place",
            (surface.get_width() - 64, surface.get_height() - 32),
            font,
            theme.COLORS["dim"],
            align="right",
        )
