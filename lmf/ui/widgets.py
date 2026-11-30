# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Reusable pygame widgets.

Every widget handles both mouse and keyboard input so the game is
playable without a mouse.  Drawing sticks to pygame 1.9.6 compatible
APIs (no ``border_radius`` argument).
"""

import math

import pygame

from lmf.ui import theme

BUTTON_STYLES = {
    "primary": (theme.COLORS["accent"], theme.COLORS["bg_deep"]),
    "secondary": (theme.COLORS["panel_light"], theme.COLORS["text"]),
    "ghost": (theme.COLORS["panel"], theme.COLORS["muted"]),
    "danger": (theme.COLORS["red"], theme.COLORS["bg_deep"]),
    "success": (theme.COLORS["green"], theme.COLORS["bg_deep"]),
    "gold": (theme.COLORS["gold"], theme.COLORS["bg_deep"]),
}


class Widget:
    """Base class for interactive controls."""

    focusable = False

    def __init__(self, app, rect):
        self.app = app
        self.rect = pygame.Rect(rect)
        self.visible = True
        self.enabled = True
        self.hovered = False
        self.focused = False
        self.pressed = False

    def handle_event(self, event):
        """Return ``True`` when the event was consumed."""
        return False

    def update(self, dt):
        """Advance animations."""

    def draw(self, surface):
        """Draw the widget."""

    def set_focused(self, focused):
        """Update the keyboard focus flag."""
        self.focused = bool(focused) and self.focusable and self.enabled

    def set_enabled(self, enabled):
        """Enable or disable the widget."""
        self.enabled = bool(enabled)
        if not self.enabled:
            self.focused = False
            self.hovered = False
            self.pressed = False


class Button(Widget):
    """Text button with hover, press and keyboard activation."""

    focusable = True

    def __init__(
        self,
        app,
        rect,
        text,
        callback=None,
        style="primary",
        font_size=None,
        tooltip="",
    ):
        super().__init__(app, rect)
        self.text = text
        self.callback = callback
        self.style = style
        self.font_size = font_size or theme.SIZES["button"]
        self.tooltip = tooltip

    def activate(self):
        """Run the click callback."""
        if not self.enabled:
            return
        self.app.play_click()
        if self.callback is not None:
            self.callback()

    def handle_event(self, event):
        if not self.visible or not self.enabled:
            return False
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.pressed = True
                return True
            return False
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_pressed = self.pressed
            self.pressed = False
            if was_pressed and self.rect.collidepoint(event.pos):
                self.activate()
                return True
            return was_pressed
        if event.type == pygame.KEYDOWN and self.focused:
            if event.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
                pygame.K_SPACE,
            ):
                self.activate()
                return True
        return False

    def draw(self, surface):
        if not self.visible:
            return
        fill, text_color = BUTTON_STYLES.get(
            self.style, BUTTON_STYLES["primary"]
        )
        rect = self.rect.copy()
        if self.pressed:
            rect.y += 1
        if not self.enabled:
            fill = theme.COLORS["panel_dark"]
            text_color = theme.COLORS["dim"]
        elif self.hovered:
            fill = theme.lighten(fill, 0.08)
        theme.draw_shadow(surface, rect, radius=10, alpha=70)
        theme.fill_round_rect_border(
            surface,
            fill,
            theme.lighten(fill, 0.2),
            rect,
            radius=10,
            width=2,
        )
        if self.focused:
            theme.draw_round_rect(
                surface,
                theme.COLORS["white"],
                rect.inflate(6, 6),
                radius=12,
                width=2,
            )
        font = self.app.fonts.get(self.font_size, bold=True)
        label = theme.truncate(font, self.text, rect.width - 20)
        theme.draw_text(
            surface,
            label,
            rect.center,
            font,
            text_color,
            shadow=True,
            align="center",
        )


class IconButton(Widget):
    """Small square button with a vector icon."""

    focusable = True

    def __init__(
        self,
        app,
        rect,
        icon,
        callback=None,
        tooltip="",
        accent=None,
    ):
        super().__init__(app, rect)
        self.icon = icon
        self.callback = callback
        self.tooltip = tooltip
        self.accent = accent or theme.COLORS["muted"]

    def activate(self):
        """Run the click callback."""
        if not self.enabled:
            return
        self.app.play_click()
        if self.callback is not None:
            self.callback()

    def handle_event(self, event):
        if not self.visible or not self.enabled:
            return False
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.pressed = True
                return True
            return False
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_pressed = self.pressed
            self.pressed = False
            if was_pressed and self.rect.collidepoint(event.pos):
                self.activate()
                return True
            return was_pressed
        if event.type == pygame.KEYDOWN and self.focused:
            if event.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
                pygame.K_SPACE,
            ):
                self.activate()
                return True
        return False

    def draw(self, surface):
        if not self.visible:
            return
        color = theme.COLORS["panel_light"]
        if self.hovered:
            color = theme.lighten(color, 0.1)
        if self.pressed:
            color = theme.COLORS["panel"]
        if not self.enabled:
            color = theme.COLORS["panel_dark"]
        theme.fill_round_rect_border(
            surface,
            color,
            theme.COLORS["border"],
            self.rect,
            radius=8,
            width=1,
        )
        if self.focused:
            theme.draw_round_rect(
                surface,
                theme.COLORS["white"],
                self.rect.inflate(5, 5),
                radius=10,
                width=2,
            )
        self._draw_icon(surface, self.rect.center, self.rect.width // 2)

    def _draw_icon(self, surface, center, radius):
        color = self.accent if self.enabled else theme.COLORS["dim"]
        cx, cy = center
        size = max(8, radius - 7)
        if self.icon == "gear":
            for index in range(8):
                angle = index * math.pi / 4
                x = cx + int((size + 3) * math.cos(angle))
                y = cy + int((size + 3) * math.sin(angle))
                pygame.draw.circle(surface, color, (x, y), 3)
            pygame.draw.circle(surface, color, center, size, 2)
            pygame.draw.circle(surface, color, center, max(2, size // 3))
        elif self.icon == "close":
            pygame.draw.line(
                surface, color, (cx - size, cy - size),
                (cx + size, cy + size), 3,
            )
            pygame.draw.line(
                surface, color, (cx - size, cy + size),
                (cx + size, cy - size), 3,
            )
        elif self.icon == "pause":
            pygame.draw.rect(
                surface, color,
                (cx - size // 2, cy - size, 4, size * 2),
            )
            pygame.draw.rect(
                surface, color,
                (cx + size // 2 - 4, cy - size, 4, size * 2),
            )
        elif self.icon == "play":
            pygame.draw.polygon(
                surface,
                color,
                [
                    (cx - size + 2, cy - size),
                    (cx + size, cy),
                    (cx - size + 2, cy + size),
                ],
            )
        elif self.icon == "restart":
            pygame.draw.arc(
                surface,
                color,
                (cx - size, cy - size, size * 2, size * 2),
                math.pi * 0.25,
                math.pi * 1.9,
                3,
            )
            pygame.draw.polygon(
                surface,
                color,
                [
                    (cx + size - 2, cy - size),
                    (cx + size + 7, cy - size),
                    (cx + size + 2, cy - size + 9),
                ],
            )
        elif self.icon == "menu":
            for offset in (-6, 0, 6):
                pygame.draw.line(
                    surface, color,
                    (cx - size, cy + offset),
                    (cx + size, cy + offset), 3,
                )
        elif self.icon == "help":
            font = self.app.fonts.get(size * 2, bold=True)
            theme.draw_text(
                surface, "?", center, font, color, align="center"
            )
        elif self.icon in ("left", "right"):
            direction = -1 if self.icon == "left" else 1
            pygame.draw.polygon(
                surface,
                color,
                [
                    (cx - 4 * direction, cy),
                    (cx + 5 * direction, cy - size),
                    (cx + 5 * direction, cy + size),
                ],
            )
        else:
            pygame.draw.circle(
                surface, color, center, max(3, size // 2), 2
            )


class Label(Widget):
    """Static text label."""

    def __init__(
        self,
        app,
        pos,
        text,
        size=None,
        color=None,
        align="left",
        bold=False,
        wrap_width=0,
    ):
        super().__init__(app, (pos[0], pos[1], 1, 1))
        self.text = text
        self.size = size or theme.SIZES["body"]
        self.color = color or theme.COLORS["text"]
        self.align = align
        self.bold = bold
        self.wrap_width = wrap_width

    def draw(self, surface):
        if not self.visible:
            return
        font = self.app.fonts.get(self.size, bold=self.bold)
        if self.wrap_width:
            lines = self.app.fonts.wrapped(
                self.text, self.size, self.wrap_width, bold=self.bold
            )
            y = self.rect.y
            for line in lines:
                theme.draw_text(
                    surface,
                    line,
                    (self.rect.x, y),
                    font,
                    self.color,
                )
                y += font.get_linesize()
        else:
            theme.draw_text(
                surface,
                self.text,
                self.rect.topleft,
                font,
                self.color,
                align=self.align,
            )


class Slider(Widget):
    """Horizontal value slider."""

    focusable = True

    def __init__(
        self,
        app,
        rect,
        value=0.5,
        on_change=None,
        label="",
        minimum=0.0,
        maximum=1.0,
    ):
        super().__init__(app, rect)
        self.minimum = float(minimum)
        self.maximum = float(maximum)
        self.value = theme.clamp(float(value), self.minimum, self.maximum)
        self.on_change = on_change
        self.label = label
        self.dragging = False

    def set_value(self, value, notify=True):
        """Set the slider value and optionally fire the callback."""
        value = theme.clamp(float(value), self.minimum, self.maximum)
        changed = abs(value - self.value) > 0.0001
        self.value = value
        if changed and notify and self.on_change is not None:
            self.on_change(self.value)
        return changed

    def _value_at(self, x):
        span = max(1, self.rect.width)
        ratio = (x - self.rect.x) / span
        ratio = theme.clamp(ratio, 0.0, 1.0)
        return self.minimum + ratio * (self.maximum - self.minimum)

    def handle_event(self, event):
        if not self.visible or not self.enabled:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.inflate(0, 16).collidepoint(event.pos):
                self.dragging = True
                self.set_value(self._value_at(event.pos[0]))
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging:
                self.dragging = False
                return True
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self.set_value(self._value_at(event.pos[0]))
            return True
        elif event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.inflate(0, 12).collidepoint(event.pos)
        if event.type == pygame.KEYDOWN and self.focused:
            step = (self.maximum - self.minimum) / 20.0
            if event.key == pygame.K_LEFT:
                self.set_value(self.value - step)
                return True
            if event.key == pygame.K_RIGHT:
                self.set_value(self.value + step)
                return True
            if event.key == pygame.K_HOME:
                self.set_value(self.minimum)
                return True
            if event.key == pygame.K_END:
                self.set_value(self.maximum)
                return True
        return False

    def draw(self, surface):
        if not self.visible:
            return
        if self.label:
            font = self.app.fonts.get(theme.SIZES["small"])
            theme.draw_text(
                surface,
                self.label,
                (self.rect.x, self.rect.y - 22),
                font,
                theme.COLORS["muted"],
            )
        track = pygame.Rect(
            self.rect.x, self.rect.centery - 4, self.rect.width, 8
        )
        theme.fill_round_rect(
            surface, theme.COLORS["panel_dark"], track, 4
        )
        ratio = (self.value - self.minimum) / max(
            0.0001, self.maximum - self.minimum
        )
        filled = pygame.Rect(
            track.x, track.y, int(track.width * ratio), track.height
        )
        if filled.width > 0:
            theme.fill_round_rect(
                surface, theme.COLORS["accent"], filled, 4
            )
        knob_x = track.x + int(track.width * ratio)
        knob = (knob_x, track.centery)
        pygame.draw.circle(surface, theme.COLORS["panel"], knob, 11)
        pygame.draw.circle(
            surface,
            theme.COLORS["accent"] if self.hovered else theme.COLORS["text"],
            knob,
            11,
            2,
        )
        pygame.draw.circle(surface, theme.COLORS["text"], knob, 4)
        if self.focused:
            theme.draw_round_rect(
                surface,
                theme.COLORS["white"],
                self.rect.inflate(8, 18),
                radius=10,
                width=1,
            )


class Checkbox(Widget):
    """Label with a checkbox."""

    focusable = True

    def __init__(self, app, pos, label, checked=False, on_change=None):
        super().__init__(app, (pos[0], pos[1], 220, 28))
        self.label = label
        self.checked = bool(checked)
        self.on_change = on_change

    def toggle(self):
        """Flip the checkbox and fire the callback."""
        self.checked = not self.checked
        if self.on_change is not None:
            self.on_change(self.checked)

    def handle_event(self, event):
        if not self.visible or not self.enabled:
            return False
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.toggle()
                return True
        elif event.type == pygame.KEYDOWN and self.focused:
            if event.key == pygame.K_SPACE:
                self.toggle()
                return True
        return False

    def draw(self, surface):
        if not self.visible:
            return
        box = pygame.Rect(self.rect.x, self.rect.y + 2, 22, 22)
        fill = (
            theme.COLORS["accent"] if self.checked
            else theme.COLORS["panel_dark"]
        )
        theme.fill_round_rect_border(
            surface,
            fill,
            theme.COLORS["border_light"],
            box,
            radius=5,
            width=1,
        )
        if self.checked:
            pygame.draw.lines(
                surface,
                theme.COLORS["bg_deep"],
                False,
                [
                    (box.x + 5, box.centery),
                    (box.x + 10, box.bottom - 6),
                    (box.right - 5, box.y + 6),
                ],
                3,
            )
        font = self.app.fonts.get(theme.SIZES["body"])
        theme.draw_text(
            surface,
            self.label,
            (box.right + 12, self.rect.y + 3),
            font,
            theme.COLORS["text"]
            if self.enabled
            else theme.COLORS["dim"],
        )
        if self.focused:
            theme.draw_round_rect(
                surface,
                theme.COLORS["white"],
                self.rect.inflate(6, 4),
                radius=8,
                width=1,
            )


class TextInput(Widget):
    """Single line text field with a visible cursor."""

    focusable = True

    def __init__(
        self,
        app,
        rect,
        value="",
        placeholder="",
        password=False,
        max_length=32,
        on_submit=None,
    ):
        super().__init__(app, rect)
        self.text = value
        self.placeholder = placeholder
        self.password = bool(password)
        self.max_length = int(max_length)
        self.on_submit = on_submit
        self.cursor = len(value)
        self.active = False
        self.scroll = 0
        self._blink = 0.0

    def set_active(self, active):
        """Focus or blur the field."""
        self.active = bool(active)
        self.focused = self.active
        self._blink = 0.0
        if self.active:
            self.cursor = len(self.text)
            self.scroll = 0

    def clear(self):
        """Remove all text."""
        self.text = ""
        self.cursor = 0
        self.scroll = 0

    def _masked(self):
        if not self.password:
            return self.text
        return "*" * len(self.text)

    def _insert(self, character):
        if len(self.text) >= self.max_length:
            return
        self.text = (
            self.text[:self.cursor] + character + self.text[self.cursor:]
        )
        self.cursor += len(character)

    def handle_event(self, event):
        if not self.visible or not self.enabled:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.set_active(True)
                self.cursor = len(self.text)
                return True
            if self.active:
                self.set_active(False)
            return False
        if not self.active:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                if self.cursor > 0:
                    self.text = (
                        self.text[:self.cursor - 1] + self.text[self.cursor:]
                    )
                    self.cursor -= 1
                return True
            if event.key == pygame.K_DELETE:
                if self.cursor < len(self.text):
                    self.text = (
                        self.text[:self.cursor] + self.text[self.cursor + 1:]
                    )
                return True
            if event.key == pygame.K_LEFT:
                self.cursor = max(0, self.cursor - 1)
                return True
            if event.key == pygame.K_RIGHT:
                self.cursor = min(len(self.text), self.cursor + 1)
                return True
            if event.key == pygame.K_HOME:
                self.cursor = 0
                return True
            if event.key == pygame.K_END:
                self.cursor = len(self.text)
                return True
            if event.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
            ):
                if self.on_submit is not None:
                    self.on_submit(self.text)
                return True
            if event.key == pygame.K_ESCAPE:
                self.set_active(False)
                return True
            character = event.unicode
            if character and character.isprintable() and len(character) == 1:
                self._insert(character)
                return True
        return False

    def update(self, dt):
        self._blink = (self._blink + dt) % 1.0

    def draw(self, surface):
        if not self.visible:
            return
        border = theme.COLORS["border"]
        if self.active:
            border = theme.COLORS["accent"]
        elif self.hovered:
            border = theme.COLORS["border_light"]
        theme.fill_round_rect_border(
            surface,
            theme.COLORS["panel_dark"],
            border,
            self.rect,
            radius=8,
            width=2,
        )
        font = self.app.fonts.get(theme.SIZES["body"])
        mask = self._masked()
        padding = 12
        available = self.rect.width - padding * 2
        cursor_width = font.size(mask[:self.cursor])[0]
        if cursor_width - self.scroll > available:
            self.scroll = cursor_width - available
        if self.scroll < 0:
            self.scroll = 0
        surface.set_clip(self.rect.inflate(-4, -2))
        display = mask if mask else self.placeholder
        color = (
            theme.COLORS["text"] if mask else theme.COLORS["dim"]
        )
        theme.draw_text(
            surface,
            display,
            (self.rect.x + padding - self.scroll, self.rect.centery),
            font,
            color,
            align="left",
        )
        if self.active and self._blink < 0.55:
            cursor_x = self.rect.x + padding + cursor_width - self.scroll
            if self.rect.x + 6 < cursor_x < self.rect.right - 4:
                pygame.draw.line(
                    surface,
                    theme.COLORS["accent"],
                    (cursor_x, self.rect.y + 8),
                    (cursor_x, self.rect.bottom - 8),
                    2,
                )
        surface.set_clip(None)
        if self.focused:
            theme.draw_round_rect(
                surface,
                theme.COLORS["white"],
                self.rect.inflate(6, 6),
                radius=10,
                width=1,
            )


def draw_tooltip(surface, app, text, pos):
    """Draw a small tooltip near ``pos``."""
    if not text:
        return
    font = app.fonts.get(theme.SIZES["small"])
    width = font.size(text)[0] + 16
    height = font.get_linesize() + 8
    x = min(pos[0] + 14, surface.get_width() - width - 6)
    y = min(pos[1] + 18, surface.get_height() - height - 6)
    rect = pygame.Rect(x, y, width, height)
    theme.fill_round_rect_border(
        surface,
        theme.COLORS["panel_dark"],
        theme.COLORS["border_light"],
        rect,
        radius=6,
        width=1,
    )
    theme.draw_text(
        surface,
        text,
        (rect.x + 8, rect.y + 4),
        font,
        theme.COLORS["text"],
    )
