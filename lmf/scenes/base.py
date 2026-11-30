# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Scene base class and shared widget plumbing."""

import pygame

from lmf.ui import theme


class Scene:
    """One screen or modal overlay."""

    overlay = False

    def __init__(self, app, overlay=None):
        self.app = app
        self.widgets = []
        self.focus_index = -1
        self.tab_focus = True
        if overlay is not None:
            self.overlay = bool(overlay)

    # -- lifecycle ---------------------------------------------------

    def on_enter(self):
        """Called when the scene becomes active."""

    def on_exit(self):
        """Called when the scene is removed."""

    # -- widgets -----------------------------------------------------

    def add_widget(self, widget, focus=False):
        """Register a widget and optionally focus it."""
        self.widgets.append(widget)
        if focus or self.focus_index < 0:
            if widget.focusable:
                self.set_focus(widget)
        return widget

    def focusables(self):
        """Return every visible, enabled, focusable widget."""
        return [
            widget
            for widget in self.widgets
            if widget.focusable and widget.visible and widget.enabled
        ]

    def set_focus(self, widget):
        """Move keyboard focus to ``widget`` (or clear it)."""
        for item in self.widgets:
            item.set_focused(False)
        self.focus_index = -1
        if widget is None:
            return
        if widget in self.widgets:
            self.focus_index = self.widgets.index(widget)
            widget.set_focused(True)

    def focus_next(self, step=1):
        """Cycle focus through the focusable widgets."""
        candidates = self.focusables()
        if not candidates:
            return
        if self.focus_index < 0 or self.widgets[self.focus_index] not in (
            candidates
        ):
            self.set_focus(candidates[0])
            return
        current = self.widgets[self.focus_index]
        index = candidates.index(current) if current in candidates else -1
        self.set_focus(candidates[(index + step) % len(candidates)])

    def handle_event(self, event):
        """Dispatch an event to widgets and then to the scene itself."""
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_TAB
            and self.tab_focus
        ):
            shift = bool(event.mod & pygame.KMOD_SHIFT)
            self.focus_next(-1 if shift else 1)
            return True
        if event.type == pygame.MOUSEMOTION:
            for widget in self.widgets:
                widget.handle_event(event)
            return self.on_event(event)
        if event.type == pygame.MOUSEBUTTONDOWN:
            for widget in reversed(self.widgets):
                if not (widget.visible and widget.enabled):
                    continue
                if widget.rect.inflate(0, 8).collidepoint(event.pos):
                    if widget.focusable:
                        self.set_focus(widget)
                    break
        if event.type == pygame.KEYDOWN and self.focus_index >= 0:
            focused = self.widgets[self.focus_index]
            if focused.handle_event(event):
                return True
        for widget in reversed(self.widgets):
            if widget.handle_event(event):
                return True
        return self.on_event(event)

    def on_event(self, event):
        """Handle keys and clicks the widgets did not consume."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.overlay:
                self.close()
                return True
        return False

    def update(self, dt):
        """Advance widget state and scene animation."""
        for widget in self.widgets:
            widget.update(dt)
        self.on_update(dt)

    def on_update(self, dt):
        """Scene specific update hook."""

    def draw(self, surface):
        """Draw the scene and its widgets."""
        if self.overlay:
            self.draw_dim(surface)
        self.on_draw(surface)
        for widget in self.widgets:
            if widget.visible:
                widget.draw(surface)

    def on_draw(self, surface):
        """Scene specific drawing hook."""

    def close(self):
        """Close this scene (overlays only)."""
        self.app.pop_scene()

    # -- helpers -----------------------------------------------------

    def draw_dim(self, surface, alpha=180):
        """Dim the scene below a modal overlay."""
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((4, 6, 12, alpha))
        surface.blit(overlay, (0, 0))

    def draw_panel(self, surface, rect, title="", subtitle=""):
        """Draw a modal panel background."""
        rect = pygame.Rect(rect)
        theme.draw_shadow(surface, rect, radius=16, alpha=110)
        theme.fill_round_rect_border(
            surface,
            theme.COLORS["panel"],
            theme.COLORS["border"],
            rect,
            radius=16,
            width=2,
        )
        if title:
            font = self.app.fonts.get(theme.SIZES["h1"], bold=True)
            theme.draw_text(
                surface,
                title,
                (rect.x + 28, rect.y + 22),
                font,
                theme.COLORS["text"],
            )
        if subtitle:
            font = self.app.fonts.get(theme.SIZES["small"])
            theme.draw_text(
                surface,
                subtitle,
                (rect.x + 28, rect.y + 62),
                font,
                theme.COLORS["muted"],
            )

    def draw_footer(self, surface, text="ESC to close"):
        """Draw a small footer hint."""
        font = self.app.fonts.get(theme.SIZES["tiny"])
        theme.draw_text(
            surface,
            text,
            (28, surface.get_height() - 24),
            font,
            theme.COLORS["dim"],
        )
