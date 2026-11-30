# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Login and registration overlay."""

import pygame

from lmf.scenes.base import Scene
from lmf.ui import theme
from lmf.ui.widgets import Button, IconButton, TextInput


class LoginScene(Scene):
    """Small local account dialog."""

    overlay = True

    def __init__(self, app):
        super().__init__(app)
        self.panel = pygame.Rect(240, 78, 480, 444)
        self.mode = "login"
        self.message = ""
        self.message_color = theme.COLORS["red"]
        width = 360
        x = self.panel.centerx - width // 2
        self.username_input = TextInput(
            app,
            (x, self.panel.y + 116, width, 44),
            placeholder="Username",
            max_length=20,
        )
        self.password_input = TextInput(
            app,
            (x, self.panel.y + 188, width, 44),
            placeholder="Password",
            password=True,
            max_length=64,
            on_submit=lambda _text: self._submit(),
        )
        self.confirm_input = TextInput(
            app,
            (x, self.panel.y + 260, width, 44),
            placeholder="Confirm password",
            password=True,
            max_length=64,
            on_submit=lambda _text: self._submit(),
        )
        self.submit_button = Button(
            app,
            (self.panel.centerx - 150, self.panel.y + 322, 142, 44),
            "Sign In",
            self._submit,
            style="primary",
            font_size=18,
        )
        self.switch_button = Button(
            app,
            (self.panel.centerx + 8, self.panel.y + 322, 142, 44),
            "Register",
            self._switch_mode,
            style="secondary",
            font_size=16,
        )
        self.close_button = IconButton(
            app,
            (self.panel.right - 52, self.panel.y + 14, 34, 34),
            "close",
            self.close,
        )
        self.add_widget(self.username_input, focus=True)
        self.add_widget(self.password_input)
        self.add_widget(self.confirm_input)
        self.add_widget(self.submit_button)
        self.add_widget(self.switch_button)
        self.add_widget(self.close_button)
        self._update_mode()

    def _update_mode(self):
        if self.mode == "login":
            self.submit_button.text = "Sign In"
            self.switch_button.text = "Register"
            self.confirm_input.visible = False
            self.confirm_input.set_active(False)
            self.message = ""
        else:
            self.submit_button.text = "Create Account"
            self.switch_button.text = "Back to Sign In"
            self.confirm_input.visible = True
            self.message = ""
        self.set_focus(self.username_input)
        self.username_input.set_active(True)

    def _switch_mode(self):
        self.mode = "register" if self.mode == "login" else "login"
        self.password_input.clear()
        self.confirm_input.clear()
        self._update_mode()

    def _show_message(self, text, color=None):
        self.message = text
        self.message_color = color or theme.COLORS["red"]

    def _submit(self):
        username = self.username_input.text
        password = self.password_input.text
        if self.mode == "login":
            result = self.app.accounts.login(username, password)
            if result.ok:
                self.app.set_user(result.username)
                self.app.audio.play_sfx("sounds/drum.ogg", 0.7)
                self.app.toast(
                    "Welcome, {}!".format(result.username),
                    theme.COLORS["green"],
                )
                self.close()
            else:
                self._show_message(result.message)
            return
        result = self.app.accounts.register(
            username,
            password,
            self.confirm_input.text,
        )
        if result.ok:
            self.app.audio.play_sfx("sounds/drum.ogg", 0.7)
            self.mode = "login"
            self._update_mode()
            self.username_input.text = username
            self.username_input.cursor = len(username)
            self.password_input.clear()
            self.confirm_input.clear()
            self._show_message(
                "Account created. Please sign in.",
                theme.COLORS["green"],
            )
        else:
            self._show_message(result.message)

    def on_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self._submit()
                return True
        return super().on_event(event)

    def on_draw(self, surface):
        self.draw_panel(
            surface,
            self.panel,
            "Sign In" if self.mode == "login" else "Create Account",
            "Local account - only stored on this computer",
        )
        label_font = self.app.fonts.get(theme.SIZES["small"])
        for text_input, label in (
            (self.username_input, "Username"),
            (self.password_input, "Password"),
        ):
            theme.draw_text(
                surface,
                label,
                (text_input.rect.x, text_input.rect.y - 20),
                label_font,
                theme.COLORS["muted"],
            )
        if self.mode == "register":
            theme.draw_text(
                surface,
                "Confirm password",
                (self.confirm_input.rect.x, self.confirm_input.rect.y - 20),
                label_font,
                theme.COLORS["muted"],
            )
        if self.message:
            message_font = self.app.fonts.get(theme.SIZES["small"])
            theme.draw_text(
                surface,
                self.message,
                (self.panel.centerx, self.panel.bottom - 62),
                message_font,
                self.message_color,
                align="center",
            )
        hint = self.app.fonts.get(theme.SIZES["tiny"])
        theme.draw_text(
            surface,
            "Tab switches fields  ·  Enter submits  ·  ESC closes",
            (self.panel.centerx, self.panel.bottom - 32),
            hint,
            theme.COLORS["dim"],
            align="center",
        )
