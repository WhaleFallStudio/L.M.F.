# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Word wrapped renderer for parsed ``.lmf`` documents."""

import pygame

from lmf.core import help_markup
from lmf.ui import theme


class MarkupView:
    """Layout and draw a :class:`help_markup.Document`."""

    def __init__(self, app, document, max_width):
        self.app = app
        self.document = document
        self.max_width = max(120, int(max_width))
        self.lines = []
        self.images = []
        self.height = 0
        self.layout()

    def layout(self):
        """Recompute wrapped lines and image positions."""
        self.lines = []
        self.images = []
        y = 0
        for block in self.document.blocks:
            if isinstance(block, help_markup.Paragraph):
                y = self._layout_paragraph(block, y)
            elif isinstance(block, help_markup.ImageBlock):
                y = self._layout_image(block, y)
            elif isinstance(block, help_markup.Spacer):
                y += block.height
        self.height = max(0, y)

    def _layout_paragraph(self, paragraph, top):
        y = top
        line = []
        line_width = 0
        line_height = 0

        def flush():
            nonlocal y, line, line_width, line_height
            if line:
                self.lines.append(
                    {
                        "y": y,
                        "height": line_height,
                        "runs": list(line),
                    }
                )
                y += line_height + 4
            line = []
            line_width = 0
            line_height = 0

        for run in paragraph.runs:
            font = self.app.fonts.get(
                run.style.size,
                bold=run.style.bold,
                italic=run.style.italic,
            )
            color = run.style.color
            underline = run.style.underline
            for token in help_markup.tokenize(run.text):
                if token == "\n":
                    flush()
                    continue
                width = font.size(token)[0]
                if token.isspace():
                    if line:
                        line.append(
                            (line_width, token, font, color, underline)
                        )
                        line_width += width
                    continue
                if line_width + width > self.max_width and line:
                    flush()
                if width > self.max_width:
                    for character in token:
                        char_width = font.size(character)[0]
                        if (
                            line_width + char_width > self.max_width
                            and line
                        ):
                            flush()
                        line.append(
                            (
                                line_width,
                                character,
                                font,
                                color,
                                underline,
                            )
                        )
                        line_width += char_width
                        line_height = max(
                            line_height, font.get_linesize()
                        )
                    continue
                line.append((line_width, token, font, color, underline))
                line_width += width
                line_height = max(line_height, font.get_linesize())
        flush()
        if top != y:
            y += 6
        return y

    def _layout_image(self, block, top):
        source = block.src
        if not source:
            return top
        image = self.app.images.load(source)
        width = block.width or image.get_width()
        height = block.height or image.get_height()
        width = min(max(24, width), self.max_width)
        if block.width and block.height:
            size = (block.width, block.height)
        elif block.width:
            ratio = block.width / max(1, image.get_width())
            size = (block.width, max(1, int(image.get_height() * ratio)))
        elif block.height:
            ratio = block.height / max(1, image.get_height())
            size = (max(1, int(image.get_width() * ratio)), block.height)
        else:
            size = (image.get_width(), image.get_height())
        if size[0] > self.max_width:
            ratio = self.max_width / max(1, size[0])
            size = (self.max_width, max(1, int(size[1] * ratio)))
        scaled = self.app.images.load(source, size)
        self.images.append(
            {
                "y": top,
                "surface": scaled,
                "rect": pygame.Rect(0, top, size[0], size[1]),
            }
        )
        return top + size[1] + 12

    def draw(self, surface, origin, clip_rect, scroll=0):
        """Draw the visible portion of the document."""
        origin_x, origin_y = origin
        clip = pygame.Rect(clip_rect)
        previous_clip = surface.get_clip()
        surface.set_clip(clip)
        for line in self.lines:
            y = origin_y + line["y"] - scroll
            if y + line["height"] < clip.top:
                continue
            if y > clip.bottom:
                break
            for offset, text, font, color, underline in line["runs"]:
                x = origin_x + offset
                image = font.render(text, True, color)
                surface.blit(image, (x, y))
                if underline:
                    width = font.size(text)[0]
                    pygame.draw.line(
                        surface,
                        color,
                        (x, y + font.get_height() - 2),
                        (x + width, y + font.get_height() - 2),
                        1,
                    )
        for item in self.images:
            rect = item["rect"].move(origin_x, origin_y - scroll)
            if rect.bottom < clip.top or rect.top > clip.bottom:
                continue
            surface.blit(item["surface"], rect)
        surface.set_clip(previous_clip)

    def draw_scrollbar(self, surface, rect, scroll):
        """Draw a slim scrollbar when the document is taller than the view."""
        if self.height <= rect.height:
            return
        track = pygame.Rect(
            rect.right - 8, rect.y + 4, 5, rect.height - 8
        )
        theme.fill_round_rect(
            surface, theme.COLORS["panel_dark"], track, 3
        )
        ratio = rect.height / float(self.height)
        handle_height = max(30, int(track.height * ratio))
        maximum = max(1, self.height - rect.height)
        position = int(
            (track.height - handle_height) * (scroll / maximum)
        )
        handle = pygame.Rect(
            track.x, track.y + position, track.width, handle_height
        )
        theme.fill_round_rect(
            surface, theme.COLORS["accent_dark"], handle, 3
        )
