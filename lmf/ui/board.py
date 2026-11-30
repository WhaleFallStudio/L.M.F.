# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Vector tile renderer for the puzzle board.

The static part of the map is drawn once into a world surface and then
blitted with a camera offset.  Only the beam, the hover marker and the
minimap are redrawn every frame.
"""

import math

import pygame

from lmf.core import tiles as t
from lmf.ui import theme

BASE_TILE = 64
PADDING = 6


def _star_points(center, radius, inner=0.46):
    points = []
    for index in range(10):
        angle = -math.pi / 2 + index * math.pi / 5
        current = radius if index % 2 == 0 else radius * inner
        points.append(
            (
                int(center[0] + math.cos(angle) * current),
                int(center[1] + math.sin(angle) * current),
            )
        )
    return points


class BoardRenderer:
    """Draw a level and its player placements."""

    def __init__(self, app, level, placements=None, zoom=1.0):
        self.app = app
        self.level = level
        self.placements = dict(placements or {})
        self.zoom = zoom
        self.tile = max(24, int(BASE_TILE * zoom))
        self.world = None
        self.rebuild()

    def tile_rect(self, row, col):
        """Return the tile rectangle in world coordinates."""
        return pygame.Rect(
            PADDING + col * self.tile,
            PADDING + row * self.tile,
            self.tile,
            self.tile,
        )

    def screen_rect(self, row, col, camera):
        """Return the tile rectangle in screen coordinates."""
        rect = self.tile_rect(row, col)
        return rect.move(-int(camera[0]), -int(camera[1]))

    def world_size(self):
        return (
            self.level.width * self.tile + PADDING * 2,
            self.level.height * self.tile + PADDING * 2,
        )

    def cell_at(self, position, camera):
        """Convert a screen point to a board coordinate (or ``None``)."""
        x = position[0] + camera[0] - PADDING
        y = position[1] + camera[1] - PADDING
        if x < 0 or y < 0:
            return None
        col = int(x // self.tile)
        row = int(y // self.tile)
        if not self.level.is_inside(row, col):
            return None
        return (row, col)

    def rebuild(self, placements=None):
        """Re-render the static world surface."""
        if placements is not None:
            self.placements = dict(placements)
        width, height = self.world_size()
        self.world = pygame.Surface((width, height), pygame.SRCALPHA)
        self.world.fill(theme.COLORS["bg_deep"])
        for row in range(self.level.height):
            for col in range(self.level.width):
                self._draw_tile(self.world, row, col)

    def _tile(self, row, col):
        override = self.placements.get((row, col))
        if override is not None:
            return override
        return self.level.tile(row, col)

    def _draw_tile(self, surface, row, col):
        rect = self.tile_rect(row, col)
        tile = self._tile(row, col)
        floor = (
            theme.COLORS["floor_a"]
            if (row + col) % 2 == 0
            else theme.COLORS["floor_b"]
        )
        pygame.draw.rect(surface, floor, rect)
        pygame.draw.rect(surface, theme.COLORS["grid"], rect, 1)
        if tile == t.WALL:
            self._draw_wall(surface, rect)
        elif tile == t.GLASS:
            self._draw_glass(surface, rect)
        elif tile in t.GOAL_TILES:
            self._draw_goal(surface, rect, tile)
        elif tile == t.START:
            self._draw_start(surface, rect)
        elif t.is_mirror(tile):
            self._draw_mirror(surface, rect, tile)
        elif tile == t.PLACEHOLDER:
            self._draw_placeholder(surface, rect)

    def _draw_wall(self, surface, rect):
        color = theme.COLORS["wall"]
        if (rect.x // max(1, self.tile) + rect.y // max(1, self.tile)) % 2:
            color = theme.lighten(color, 0.03)
        pygame.draw.rect(surface, color, rect)
        pygame.draw.rect(
            surface, theme.COLORS["wall_light"],
            (rect.x, rect.y, rect.width, 3),
        )
        pygame.draw.rect(
            surface, theme.COLORS["wall_light"],
            (rect.x, rect.y, 3, rect.height),
        )
        pygame.draw.rect(
            surface, theme.COLORS["wall_dark"],
            (rect.x, rect.bottom - 4, rect.width, 4),
        )
        pygame.draw.rect(
            surface, theme.COLORS["wall_dark"],
            (rect.right - 4, rect.y, 4, rect.height),
        )
        inset = max(6, self.tile // 6)
        inner = rect.inflate(-inset * 2, -inset * 2)
        pygame.draw.rect(
            surface, theme.darken(color, 0.06), inner, 2
        )

    def _draw_glass(self, surface, rect):
        pygame.draw.rect(surface, (42, 78, 92), rect)
        pygame.draw.rect(surface, theme.COLORS["glass"], rect, 2)
        step = max(12, self.tile // 4)
        for offset in range(step, rect.width, step):
            pygame.draw.line(
                surface,
                (70, 132, 150),
                (rect.x + offset, rect.y + 4),
                (rect.x + offset, rect.bottom - 4),
                1,
            )
        for offset in range(step, rect.height, step):
            pygame.draw.line(
                surface,
                (70, 132, 150),
                (rect.x + 4, rect.y + offset),
                (rect.right - 4, rect.y + offset),
                1,
            )
        pygame.draw.line(
            surface,
            theme.lighten(theme.COLORS["glass"], 0.25),
            (rect.x + 8, rect.bottom - 8),
            (rect.right - 8, rect.y + 8),
            2,
        )

    def _draw_goal(self, surface, rect, tile):
        color = (
            theme.COLORS["goal"]
            if tile == t.GOAL
            else theme.COLORS["purple"]
        )
        center = rect.center
        radius = int(self.tile * 0.34)
        glow = theme.glow_surface(radius * 2, color)
        surface.blit(
            glow,
            (center[0] - glow.get_width() // 2,
             center[1] - glow.get_height() // 2),
        )
        pygame.draw.circle(surface, theme.darken(color, 0.35), center, radius)
        pygame.draw.circle(surface, color, center, radius - 3)
        pygame.draw.polygon(
            surface,
            theme.COLORS["bg_deep"],
            _star_points(center, int(radius * 0.78)),
        )
        pygame.draw.circle(
            surface, theme.lighten(color, 0.3), center, 3
        )

    def _draw_start(self, surface, rect):
        center = rect.center
        color = theme.COLORS["start"]
        pygame.draw.circle(
            surface, theme.darken(color, 0.3), center, int(self.tile * 0.3)
        )
        pygame.draw.circle(
            surface, color, center, int(self.tile * 0.3), 3
        )
        pygame.draw.circle(surface, color, center, int(self.tile * 0.1))
        for angle in (0, 90, 180, 270):
            radians = math.radians(angle)
            start = (
                center[0] + int(math.cos(radians) * self.tile * 0.36),
                center[1] + int(math.sin(radians) * self.tile * 0.36),
            )
            end = (
                center[0] + int(math.cos(radians) * self.tile * 0.44),
                center[1] + int(math.sin(radians) * self.tile * 0.44),
            )
            pygame.draw.line(surface, color, start, end, 2)

    def _draw_mirror(self, surface, rect, tile):
        inset = max(7, self.tile // 7)
        panel = rect.inflate(-inset * 2, -inset * 2)
        theme.fill_round_rect(
            surface, (38, 56, 86), panel, max(4, self.tile // 10)
        )
        theme.draw_round_rect(
            surface,
            theme.COLORS["mirror_glow"],
            panel,
            max(4, self.tile // 10),
            2,
        )
        padding = max(8, self.tile // 6)
        left = panel.x + padding
        right = panel.right - padding
        top = panel.y + padding
        bottom = panel.bottom - padding
        if tile in (t.MIRROR_SLASH, t.DOUBLE_MIRROR, t.DOUBLE_MIRROR_LOWER):
            pygame.draw.line(
                surface,
                theme.COLORS["mirror"],
                (left, bottom),
                (right, top),
                max(3, self.tile // 15),
            )
        if tile in (
            t.MIRROR_BACKSLASH,
            t.DOUBLE_MIRROR,
            t.DOUBLE_MIRROR_LOWER,
        ):
            pygame.draw.line(
                surface,
                theme.COLORS["mirror"],
                (left, top),
                (right, bottom),
                max(3, self.tile // 15),
            )
        if tile in (t.DOUBLE_MIRROR, t.DOUBLE_MIRROR_LOWER):
            pygame.draw.circle(
                surface,
                theme.COLORS["mirror_glow"],
                panel.center,
                max(3, self.tile // 14),
            )

    def _draw_placeholder(self, surface, rect):
        inset = max(8, self.tile // 6)
        box = rect.inflate(-inset * 2, -inset * 2)
        color = (110, 118, 148)
        dash = max(5, self.tile // 9)
        for start in range(box.x, box.right, dash * 2):
            end = min(start + dash, box.right)
            pygame.draw.line(
                surface, color, (start, box.y), (end, box.y), 2
            )
            pygame.draw.line(
                surface, color, (start, box.bottom - 1),
                (end, box.bottom - 1), 2,
            )
        for start in range(box.y, box.bottom, dash * 2):
            end = min(start + dash, box.bottom)
            pygame.draw.line(
                surface, color, (box.x, start), (box.x, end), 2
            )
            pygame.draw.line(
                surface, color, (box.right - 1, start),
                (box.right - 1, end), 2,
            )
        font = self.app.fonts.get(max(12, self.tile // 3), bold=True)
        theme.draw_text(
            surface, "?", box.center, font, color, align="center"
        )

    def draw(self, surface, camera, viewport):
        """Blit the visible part of the world surface."""
        viewport = pygame.Rect(viewport)
        surface.fill(theme.COLORS["bg_deep"], viewport)
        if self.world is None:
            return
        world_width, world_height = self.world.get_size()
        offset_x = max(0, -int(camera[0]))
        offset_y = max(0, -int(camera[1]))
        source_x = max(0, int(camera[0]))
        source_y = max(0, int(camera[1]))
        if source_x >= world_width or source_y >= world_height:
            return
        width = min(viewport.width - offset_x, world_width - source_x)
        height = min(viewport.height - offset_y, world_height - source_y)
        if width <= 0 or height <= 0:
            return
        source = pygame.Rect(source_x, source_y, width, height)
        surface.blit(
            self.world,
            (viewport.x + offset_x, viewport.y + offset_y),
            source,
        )

    def draw_hover(self, surface, camera, position, tile, valid=True):
        """Draw a ghost placement under the mouse."""
        if not position:
            return
        row, col = position
        if not self.level.is_inside(row, col):
            return
        rect = self.screen_rect(row, col, camera)
        if not t.is_placeable(self.level.tile(row, col)):
            color = theme.COLORS["red"]
            pygame.draw.rect(surface, color, rect, 2)
            return
        if not valid:
            color = theme.COLORS["red"]
            pygame.draw.rect(surface, color, rect, 2)
            return
        overlay = pygame.Surface(
            (rect.width, rect.height), pygame.SRCALPHA
        )
        overlay.fill((96, 206, 255, 34))
        surface.blit(overlay, rect)
        pygame.draw.rect(surface, theme.COLORS["accent"], rect, 2)
        if t.is_mirror(tile):
            self._draw_mirror(surface, rect, tile)
        elif tile == t.PLACEHOLDER:
            self._draw_placeholder(surface, rect)

    def draw_selected(self, surface, camera, position):
        """Highlight a selected board cell."""
        if not position:
            return
        row, col = position
        rect = self.screen_rect(row, col, camera)
        pygame.draw.rect(surface, theme.COLORS["gold"], rect, 2)
