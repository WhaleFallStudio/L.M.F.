# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Convert an L.M.F. ``.lmf`` document to Godot BBCode.

The pygame build renders the document itself; the Godot build only
needs RichTextLabel BBCode, so the two versions share one source file.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lmf.core import help_markup  # noqa: E402

IMAGE_MAP = {
    "studio/鲸落工作室(图标).png": "res://icon.png",
    "studio/鲸落工作室(宣传).jpeg": "res://assets/data/studio/studio_promo.jpeg",
    "about_members/member_BerryFox_head_portrait.jpeg": (
        "res://assets/data/studio/berryfox_portrait.png"
    ),
    "about_members/about_BerryFox.jpg": (
        "res://assets/data/studio/berryfox_photo.jpg"
    ),
}


def escape(text):
    """Escape BBCode square brackets in plain text."""
    return text.replace("[", "[lb]").replace("]", "[rb]")


def color_hex(color):
    """Return a ``#rrggbb`` string for an RGB tuple."""
    return "#{:02x}{:02x}{:02x}".format(*color[:3])


def run_bbcode(run):
    """Convert one styled run to BBCode."""
    text = escape(run.text).replace("\n", "\n")
    tags = []
    if run.style.link:
        tags.append("[url={}]".format(run.style.link))
    tags.append("[font_size={}]".format(run.style.size))
    tags.append("[color={}]".format(color_hex(run.style.color)))
    if run.style.bold:
        tags.append("[b]")
    if run.style.italic:
        tags.append("[i]")
    if run.style.underline:
        tags.append("[u]")
    closing = []
    if run.style.underline:
        closing.append("[/u]")
    if run.style.italic:
        closing.append("[/i]")
    if run.style.bold:
        closing.append("[/b]")
    closing.append("[/color]")
    closing.append("[/font_size]")
    if run.style.link:
        closing.append("[/url]")
    return "".join(tags) + text + "".join(closing)


def document_bbcode(document):
    """Convert a parsed document to a BBCode string."""
    parts = []
    for block in document.blocks:
        if isinstance(block, help_markup.Paragraph):
            if not block.runs:
                continue
            text = "".join(run_bbcode(run) for run in block.runs)
            text = text.strip()
            if text:
                parts.append(text)
        elif isinstance(block, help_markup.ImageBlock):
            source = IMAGE_MAP.get(block.src)
            if source is None:
                source = "res://assets/data/" + block.src
            if block.width and block.height:
                parts.append(
                    "[img={}x{}]{}[/img]".format(
                        block.width, block.height, source
                    )
                )
            elif block.width:
                parts.append(
                    "[img={}x{}]{}[/img]".format(
                        block.width, block.width, source
                    )
                )
            else:
                parts.append("[img]{}[/img]".format(source))
    return "\n\n".join(parts) + "\n"


def main(argv=None):
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("target")
    args = parser.parse_args(argv)
    document = help_markup.parse_file(args.source)
    if document.warnings:
        for warning in document.warnings:
            print(warning)
    text = document_bbcode(document)
    target = Path(args.target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print("wrote {} ({} bytes)".format(target, len(text.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
