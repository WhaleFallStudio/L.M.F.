# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Tests for the .lmf markup parser."""

import tempfile
import unittest
from pathlib import Path

from lmf.core import help_markup

SAMPLE = (
    "<h1>Title</h1>\n"
    "<p>Hello <b>bold</b> and <color=#ffcc00>gold</color>.</p>\n"
    '<img src="pic.png" width="120" height="80">\n'
    "<size=24>Big</size>\n"
    "line<br>break\n"
    '<link href="https://example.com">site</link>\n'
)


class MarkupTest(unittest.TestCase):
    """Parsing tags, styles and blocks."""

    def test_heading(self):
        document = help_markup.parse_markup(SAMPLE)
        heading = document.blocks[0]
        self.assertIsInstance(heading, help_markup.Paragraph)
        self.assertEqual(heading.runs[0].style.heading, 1)
        self.assertEqual(heading.runs[0].style.size, 34)
        self.assertTrue(heading.runs[0].style.bold)

    def test_bold_and_color(self):
        document = help_markup.parse_markup(SAMPLE)
        paragraph = document.blocks[1]
        bold = [run for run in paragraph.runs if run.style.bold]
        self.assertTrue(bold)
        self.assertEqual(bold[0].text, "bold")
        gold = [run for run in paragraph.runs if run.style.color == (
            255, 204, 0
        )]
        self.assertTrue(gold)

    def test_image_block(self):
        document = help_markup.parse_markup(SAMPLE)
        images = [
            block
            for block in document.blocks
            if isinstance(block, help_markup.ImageBlock)
        ]
        self.assertEqual(len(images), 1)
        self.assertEqual(images[0].src, "pic.png")
        self.assertEqual(images[0].width, 120)
        self.assertEqual(images[0].height, 80)

    def test_size_tag(self):
        document = help_markup.parse_markup(SAMPLE)
        sizes = [
            run.style.size
            for block in document.blocks
            if isinstance(block, help_markup.Paragraph)
            for run in block.runs
        ]
        self.assertIn(24, sizes)

    def test_hard_line_break(self):
        document = help_markup.parse_markup(SAMPLE)
        text = document.plain_text()
        self.assertIn("line\nbreak", text)

    def test_link_style(self):
        document = help_markup.parse_markup(SAMPLE)
        links = [
            run
            for block in document.blocks
            if isinstance(block, help_markup.Paragraph)
            for run in block.runs
            if run.style.link
        ]
        self.assertTrue(links)
        self.assertEqual(links[0].style.link, "https://example.com")
        self.assertTrue(links[0].style.underline)

    def test_unknown_tag_warns_but_does_not_crash(self):
        document = help_markup.parse_markup("<h1>x</h1><nope>y</nope>")
        self.assertTrue(document.warnings)
        self.assertIn("x", document.plain_text())

    def test_bad_size_and_color_are_reported(self):
        document = help_markup.parse_markup(
            "<size=oops>x</size><color=nope>y</color>"
        )
        self.assertEqual(len(document.warnings), 2)

    def test_paragraph_split_on_blank_line(self):
        document = help_markup.parse_markup("first\n\nsecond\n")
        paragraphs = [
            block
            for block in document.blocks
            if isinstance(block, help_markup.Paragraph)
        ]
        self.assertEqual(len(paragraphs), 2)
        self.assertEqual(paragraphs[0].text.strip(), "first")
        self.assertEqual(paragraphs[1].text.strip(), "second")

    def test_plain_text_strips_markup(self):
        document = help_markup.parse_markup("<b>hi</b> there")
        self.assertEqual(document.plain_text().strip(), "hi there")

    def test_empty_markup(self):
        document = help_markup.parse_markup("")
        self.assertEqual(document.blocks, [])

    def test_parse_file_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "help.lmf"
            path.write_text(SAMPLE, encoding="utf-8")
            document = help_markup.parse_file(path)
            self.assertTrue(document.blocks)

    def test_parse_missing_file(self):
        document = help_markup.parse_file("does-not-exist.lmf")
        self.assertEqual(document.blocks, [])
        self.assertTrue(document.warnings)

    def test_tokenize_keeps_cjk_whole(self):
        tokens = help_markup.tokenize("Hi \u4f60\u597d world")
        self.assertIn("Hi", tokens)
        self.assertIn("\u4f60", tokens)
        self.assertIn("\u597d", tokens)


if __name__ == "__main__":
    unittest.main()
