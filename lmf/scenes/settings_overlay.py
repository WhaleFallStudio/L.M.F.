# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Settings overlay: volumes, toggles and display options."""

import pygame

from lmf.scenes.base import Scene
from lmf.ui import theme
from lmf.ui.widgets import Button, Checkbox, IconButton, Slider


class SettingsOverlay(Scene):
    """Modal settings panel."""

    overlay = True

    def __init__(self, app):
        super().__init__(app)
        self.panel = pygame.Rect(240, 85, 480, 430)
        width = 360
        x = self.panel.centerx - width // 2
        self.music_slider = Slider(
            app,
            (x, self.panel.y + 112, width, 24),
            value=app.settings.music_volume,
            on_change=self._music_changed,
            label="Music volume",
        )
        self.sfx_slider = Slider(
            app,
            (x, self.panel.y + 182, width, 24),
            value=app.settings.sfx_volume,
            on_change=self._sfx_changed,
            label="Sound effect volume",
        )
        self.music_check = Checkbox(
            app,
            (x, self.panel.y + 230),
            "Music enabled",
            app.settings.music_enabled,
            self._music_toggled,
        )
        self.sfx_check = Checkbox(
            app,
            (x, self.panel.y + 262),
            "Sound enabled",
            app.settings.sfx_enabled,
            self._sfx_toggled,
        )
        self.fullscreen_check = Checkbox(
            app,
            (x, self.panel.y + 294),
            "Fullscreen",
            app.settings.fullscreen,
            self._fullscreen_toggled,
        )
        self.fps_check = Checkbox(
            app,
            (x, self.panel.y + 326),
            "Show FPS",
            app.settings.show_fps,
            self._fps_toggled,
        )
        self.close_button = Button(
            app,
            (self.panel.centerx - 90, self.panel.y + 362, 180, 44),
            "Done",
            self.close,
            style="primary",
            font_size=18,
        )
        self.close_icon = IconButton(
            app,
            (self.panel.right - 52, self.panel.y + 14, 34, 34),
            "close",
            self.close,
        )
        self.add_widget(self.music_slider, focus=True)
        self.add_widget(self.sfx_slider)
        self.add_widget(self.music_check)
        self.add_widget(self.sfx_check)
        self.add_widget(self.fullscreen_check)
        self.add_widget(self.fps_check)
        self.add_widget(self.close_button)
        self.add_widget(self.close_icon)

    def _music_changed(self, value):
        self.app.settings.music_volume = value
        self.app.audio.set_music_volume(self.app.settings.music_gain())

    def _sfx_changed(self, value):
        self.app.settings.sfx_volume = value
        self.app.audio.set_sfx_volume(self.app.settings.sfx_gain())

    def _music_toggled(self, checked):
        self.app.settings.music_enabled = bool(checked)
        self.app.audio.set_music_volume(self.app.settings.music_gain())
        if checked:
            self.app.audio.play_music("sounds/bg_sound.ogg")

    def _sfx_toggled(self, checked):
        self.app.settings.sfx_enabled = bool(checked)
        self.app.audio.set_sfx_volume(self.app.settings.sfx_gain())

    def _fullscreen_toggled(self, checked):
        self.app.toggle_fullscreen()
        self.fullscreen_check.checked = self.app.settings.fullscreen

    def _fps_toggled(self, checked):
        self.app.settings.show_fps = bool(checked)

    def close(self):
        self.app.save_settings()
        super().close()

    def on_draw(self, surface):
        self.draw_panel(
            surface,
            self.panel,
            "Settings",
            "Changes apply immediately",
        )
        value_font = self.app.fonts.get(theme.SIZES["small"])
        theme.draw_text(
            surface,
            "{}%".format(int(self.music_slider.value * 100)),
            (self.music_slider.rect.right, self.music_slider.rect.y - 22),
            value_font,
            theme.COLORS["accent"],
            align="right",
        )
        theme.draw_text(
            surface,
            "{}%".format(int(self.sfx_slider.value * 100)),
            (self.sfx_slider.rect.right, self.sfx_slider.rect.y - 22),
            value_font,
            theme.COLORS["accent"],
            align="right",
        )
        hint_font = self.app.fonts.get(theme.SIZES["tiny"])
        theme.draw_text(
            surface,
            "ESC closes this panel  ·  Tab moves focus",
            (self.panel.centerx, self.panel.bottom - 22),
            hint_font,
            theme.COLORS["dim"],
            align="center",
        )
