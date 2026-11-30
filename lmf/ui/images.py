# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Image loading with a small cache and graceful fallbacks."""

import pygame

from lmf.ui import theme


class ImageCache:
    """Load images once and cache scaled variants."""

    def __init__(self, paths):
        self.paths = paths
        self._cache = {}

    def load(self, relative, size=None):
        """Load ``relative`` (data/ first, then assets) and scale it."""
        key = (str(relative), size)
        if key in self._cache:
            return self._cache[key]
        surface = self._load_uncached(relative)
        if surface is None:
            surface = self._placeholder(size)
        elif size is not None:
            surface = pygame.transform.smoothscale(surface, size)
        self._cache[key] = surface
        return surface

    def _load_uncached(self, relative):
        candidates = []
        if relative:
            candidates.append(self.paths.user(relative))
            candidates.append(self.paths.asset(relative))
        for path in candidates:
            try:
                image = pygame.image.load(str(path))
                return image.convert_alpha()
            except (pygame.error, OSError):
                continue
        return None

    def _placeholder(self, size):
        width, height = size or (160, 100)
        surface = pygame.Surface((width, height), pygame.SRCALPHA)
        surface.fill((40, 44, 62, 255))
        pygame.draw.rect(
            surface,
            theme.COLORS["border"],
            (0, 0, width, height),
            2,
        )
        pygame.draw.line(
            surface,
            theme.COLORS["border"],
            (0, 0),
            (width, height),
            1,
        )
        pygame.draw.line(
            surface,
            theme.COLORS["border"],
            (width, 0),
            (0, height),
            1,
        )
        return surface

    def clear(self):
        """Drop every cached image."""
        self._cache.clear()
