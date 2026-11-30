# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Colours, fonts and small drawing helpers for the pygame front end.

Only pygame 1.9.6 APIs are used.  In particular the rounded rectangle
helpers do not rely on ``border_radius`` (added in pygame 2.0).
"""

import math

import pygame

from lmf.core import help_markup

LOGICAL_SIZE = (960, 600)

COLORS = {
    "bg_top": (10, 14, 28),
    "bg_bottom": (20, 30, 56),
    "bg_deep": (7, 10, 20),
    "panel": (26, 32, 54),
    "panel_light": (34, 42, 68),
    "panel_dark": (18, 23, 40),
    "border": (58, 70, 108),
    "border_light": (92, 110, 158),
    "text": (232, 238, 248),
    "muted": (148, 160, 184),
    "dim": (98, 108, 132),
    "accent": (96, 206, 255),
    "accent_dark": (46, 128, 176),
    "gold": (255, 210, 96),
    "green": (108, 226, 148),
    "red": (255, 108, 118),
    "purple": (196, 138, 255),
    "floor_a": (30, 38, 58),
    "floor_b": (36, 45, 68),
    "grid": (52, 64, 94),
    "wall": (68, 78, 104),
    "wall_dark": (46, 54, 74),
    "wall_light": (96, 108, 138),
    "glass": (96, 200, 224),
    "mirror": (214, 234, 255),
    "mirror_glow": (120, 190, 255),
    "goal": (255, 208, 92),
    "goal_dark": (188, 138, 36),
    "start": (108, 226, 148),
    "light": (255, 244, 168),
    "white": (255, 255, 255),
    "black": (0, 0, 0),
}

SIZES = {
    "title": 46,
    "h1": 32,
    "h2": 24,
    "body": 18,
    "small": 15,
    "tiny": 13,
    "button": 20,
    "hud": 17,
}

FONT_CANDIDATES = (
    "Microsoft YaHei UI",
    "Microsoft YaHei",
    "Microsoft JhengHei",
    "SimHei",
    "SimSun",
    "Noto Sans CJK SC",
    "Noto Sans SC",
    "Source Han Sans SC",
    "Segoe UI",
    "Arial",
    "DejaVu Sans",
)


def clamp(value, low, high):
    """Clamp ``value`` between ``low`` and ``high``."""
    return max(low, min(high, value))


def lerp(start, end, amount):
    """Linear interpolation between two floats."""
    return start + (end - start) * amount


def lerp_color(first, second, amount):
    """Blend two RGB colours."""
    amount = clamp(amount, 0.0, 1.0)
    return tuple(
        int(lerp(first[index], second[index], amount))
        for index in range(3)
    )


def lighten(color, amount=0.15):
    """Return a lighter version of ``color``."""
    return tuple(
        int(clamp(channel + 255 * amount, 0, 255))
        for channel in color[:3]
    )


def darken(color, amount=0.15):
    """Return a darker version of ``color``."""
    return tuple(
        int(clamp(channel - 255 * amount, 0, 255))
        for channel in color[:3]
    )


def find_font_path():
    """Return the first available system font that covers CJK text."""
    for name in FONT_CANDIDATES:
        for candidate in (name, name.replace(" ", "")):
            try:
                path = pygame.font.match_font(candidate)
            except Exception:
                path = None
            if path:
                return path
    return None


class FontBook:
    """Cache pygame fonts by size and style."""

    def __init__(self):
        self.path = find_font_path()
        self._cache = {}

    def get(self, size, bold=False, italic=False):
        """Return a cached font object."""
        key = (int(size), bool(bold), bool(italic))
        font = self._cache.get(key)
        if font is not None:
            return font
        if self.path:
            font = pygame.font.Font(self.path, int(size))
        else:
            font = pygame.font.Font(None, int(size))
        font.set_bold(bool(bold))
        font.set_italic(bool(italic))
        self._cache[key] = font
        return font

    def measure(self, text, size, bold=False):
        """Return ``(width, height)`` for a string."""
        return self.get(size, bold).size(text)

    def wrapped(self, text, size, max_width, bold=False):
        """Wrap ``text`` to ``max_width`` pixels."""
        font = self.get(size, bold)
        lines = []
        for paragraph in text.split("\n"):
            current = ""
            for token in help_markup.tokenize(paragraph):
                if token == "\n":
                    lines.append(current.rstrip())
                    current = ""
                    continue
                candidate = current + token
                if font.size(candidate)[0] <= max_width or not current:
                    current = candidate
                else:
                    lines.append(current.rstrip())
                    current = token if not token.isspace() else ""
            lines.append(current.rstrip())
        return lines


def fill_round_rect(surface, color, rect, radius):
    """Fill a rounded rectangle without pygame 2 ``border_radius``."""
    rect = pygame.Rect(rect)
    if rect.width <= 0 or rect.height <= 0:
        return
    radius = int(max(0, min(radius, rect.width // 2, rect.height // 2)))
    if radius == 0:
        pygame.draw.rect(surface, color, rect)
        return
    pygame.draw.rect(
        surface,
        color,
        (rect.x + radius, rect.y, rect.width - radius * 2, rect.height),
    )
    pygame.draw.rect(
        surface,
        color,
        (rect.x, rect.y + radius, rect.width, rect.height - radius * 2),
    )
    pygame.draw.circle(
        surface, color, (rect.x + radius, rect.y + radius), radius
    )
    pygame.draw.circle(
        surface,
        color,
        (rect.right - radius - 1, rect.y + radius),
        radius,
    )
    pygame.draw.circle(
        surface,
        color,
        (rect.x + radius, rect.bottom - radius - 1),
        radius,
    )
    pygame.draw.circle(
        surface,
        color,
        (rect.right - radius - 1, rect.bottom - radius - 1),
        radius,
    )


def fill_round_rect_border(surface, fill, border, rect, radius, width=2):
    """Draw a filled rounded rectangle with a one colour border."""
    rect = pygame.Rect(rect)
    fill_round_rect(surface, border, rect, radius)
    inner = rect.inflate(-width * 2, -width * 2)
    if inner.width > 0 and inner.height > 0:
        fill_round_rect(surface, fill, inner, max(0, radius - width))


def draw_round_rect(surface, color, rect, radius, width=2):
    """Draw only the outline of a rounded rectangle."""
    rect = pygame.Rect(rect)
    radius = int(max(0, min(radius, rect.width // 2, rect.height // 2)))
    if radius == 0:
        pygame.draw.rect(surface, color, rect, width)
        return
    pygame.draw.line(
        surface, color, (rect.x + radius, rect.y),
        (rect.right - radius - 1, rect.y), width,
    )
    pygame.draw.line(
        surface, color, (rect.x + radius, rect.bottom - 1),
        (rect.right - radius - 1, rect.bottom - 1), width,
    )
    pygame.draw.line(
        surface, color, (rect.x, rect.y + radius),
        (rect.x, rect.bottom - radius - 1), width,
    )
    pygame.draw.line(
        surface, color, (rect.right - 1, rect.y + radius),
        (rect.right - 1, rect.bottom - radius - 1), width,
    )
    for center, start in (
        ((rect.x + radius, rect.y + radius), math.pi),
        ((rect.right - radius - 1, rect.y + radius), math.pi * 1.5),
        ((rect.right - radius - 1, rect.bottom - radius - 1), 0.0),
        ((rect.x + radius, rect.bottom - radius - 1), math.pi * 0.5),
    ):
        corner = pygame.Rect(
            center[0] - radius,
            center[1] - radius,
            radius * 2,
            radius * 2,
        )
        pygame.draw.arc(
            surface, color, corner, start, start + math.pi / 2, width
        )


def draw_shadow(surface, rect, radius=12, offset=(0, 5), alpha=80):
    """Blit a soft drop shadow below ``rect``."""
    rect = pygame.Rect(rect)
    shadow = pygame.Surface(
        (rect.width + abs(offset[0]) + 8,
         rect.height + abs(offset[1]) + 8),
        pygame.SRCALPHA,
    )
    target = pygame.Rect(4, 4, rect.width, rect.height)
    target.move_ip(offset)
    fill_round_rect(shadow, (0, 0, 0, alpha), target, radius)
    surface.blit(
        shadow,
        (rect.x - 4, rect.y - 4),
    )


def draw_text(
    surface,
    text,
    pos,
    font,
    color,
    shadow=False,
    align="left",
):
    """Draw a single line of text and return its rect."""
    image = font.render(text, True, color)
    rect = image.get_rect()
    if align == "center":
        rect.center = pos
    elif align == "right":
        rect.topright = pos
    else:
        rect.topleft = pos
    if shadow:
        shadow_image = font.render(text, True, (0, 0, 0))
        surface.blit(shadow_image, (rect.x + 1, rect.y + 2))
    surface.blit(image, rect)
    return rect


def truncate(font, text, max_width):
    """Shorten ``text`` with an ellipsis until it fits."""
    if font.size(text)[0] <= max_width:
        return text
    ellipsis = "..."
    while text and font.size(text + ellipsis)[0] > max_width:
        text = text[:-1]
    return text + ellipsis


def vertical_gradient(size, top, bottom):
    """Create a vertical gradient surface."""
    width, height = size
    surface = pygame.Surface((width, height))
    for y in range(height):
        amount = y / max(1, height - 1)
        color = lerp_color(top, bottom, amount)
        pygame.draw.line(surface, color, (0, y), (width, y))
    return surface


_GLOW_CACHE = {}


def glow_surface(radius, color):
    """Return a cached radial glow sprite."""
    key = (int(radius), tuple(color[:3]))
    cached = _GLOW_CACHE.get(key)
    if cached is not None:
        return cached
    size = max(4, int(radius) * 2)
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    steps = max(6, int(radius) // 2)
    center = (size // 2, size // 2)
    for step in range(steps, 0, -1):
        current = max(2, size * step // (steps * 2))
        alpha = int(140 * (1.0 - step / float(steps)) ** 1.7) + 10
        ring = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(
            ring,
            (color[0], color[1], color[2], alpha),
            center,
            current,
        )
        surface.blit(ring, (0, 0), special_flags=pygame.BLEND_RGBA_MAX)
    _GLOW_CACHE[key] = surface
    return surface


def checker_background(surface, rect, color_a, color_b, cell=32):
    """Fill ``rect`` with a checkerboard pattern."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(surface, color_a, rect)
    for row in range(rect.height // cell + 1):
        for col in range(rect.width // cell + 1):
            if (row + col) % 2:
                continue
            pygame.draw.rect(
                surface,
                color_b,
                (
                    rect.x + col * cell,
                    rect.y + row * cell,
                    cell,
                    cell,
                ),
            )
