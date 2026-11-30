# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Parser for the L.M.F. rich text markup (``.lmf`` files).

The syntax is a deliberately small HTML subset::

    <h1>Title</h1>
    <p>Plain text with <b>bold</b> and <color=#ffcc00>colour</color>.
    Use <br> for a hard line break.</p>
    <img src="studio/icon.png" width="160">
    <link href="https://example.com">Website</link>

Unknown tags are ignored and reported in :attr:`Document.warnings`
instead of crashing the help screen.
"""

import re
from dataclasses import dataclass, field

DEFAULT_SIZE = 18
DEFAULT_COLOR = (220, 220, 220)
HEADING_SIZES = {1: 34, 2: 27, 3: 22}
HEADING_COLOR = (255, 214, 92)
NAMED_COLORS = {
    "white": (255, 255, 255),
    "black": (0, 0, 0),
    "gray": (170, 170, 170),
    "grey": (170, 170, 170),
    "gold": (255, 214, 92),
    "yellow": (255, 232, 90),
    "orange": (255, 156, 74),
    "red": (255, 96, 96),
    "green": (110, 230, 140),
    "cyan": (110, 220, 240),
    "blue": (110, 170, 255),
    "purple": (200, 140, 255),
    "pink": (255, 150, 210),
    "accent": (110, 220, 240),
    "muted": (150, 158, 180),
}
_TAG_RE = re.compile(r"<([^<>]*)>")
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_ATTR_RE = re.compile(
    r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s]+)"
)
_CJK = re.compile(
    "[\u1100-\u11ff\u2e80-\u9fff\ua960-\ua97f"
    "\uac00-\ud7ff\uf900-\ufaff\uff00-\uffef]"
)


@dataclass(frozen=True)
class Style:
    """Resolved character style for one text run."""

    size: int = DEFAULT_SIZE
    color: tuple = DEFAULT_COLOR
    bold: bool = False
    italic: bool = False
    underline: bool = False
    heading: int = 0
    link: str = ""

    def replace(self, **changes):
        """Return a copy with the given fields replaced."""
        values = {
            "size": self.size,
            "color": self.color,
            "bold": self.bold,
            "italic": self.italic,
            "underline": self.underline,
            "heading": self.heading,
            "link": self.link,
        }
        values.update(changes)
        return Style(**values)


@dataclass(frozen=True)
class Run:
    """A piece of text sharing one style."""

    text: str
    style: Style = Style()


@dataclass
class Paragraph:
    """A group of styled runs; ``\\n`` in a run forces a line break."""

    runs: list = field(default_factory=list)

    def append(self, run):
        if not run.text:
            return
        if self.runs and self.runs[-1].style == run.style:
            previous = self.runs[-1]
            self.runs[-1] = Run(previous.text + run.text, run.style)
        else:
            self.runs.append(run)

    @property
    def text(self):
        return "".join(run.text for run in self.runs)


@dataclass(frozen=True)
class ImageBlock:
    """A block level image."""

    src: str
    width: int = 0
    height: int = 0


@dataclass(frozen=True)
class Spacer:
    """Vertical whitespace."""

    height: int = 12


@dataclass
class Document:
    """Parsed markup."""

    blocks: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    def plain_text(self):
        """Return the document without styling (used by tests)."""
        parts = []
        for block in self.blocks:
            if isinstance(block, Paragraph):
                parts.append(block.text)
            elif isinstance(block, ImageBlock):
                parts.append("[image {}]".format(block.src))
        return "\n".join(parts)


def parse_file(path):
    """Parse a UTF-8 ``.lmf`` file."""
    try:
        with open(path, "r", encoding="utf-8-sig") as stream:
            text = stream.read()
    except OSError as exc:
        return Document([], ["cannot read {}: {}".format(path, exc)])
    return parse_markup(text)


def parse_markup(text):
    """Parse L.M.F. markup into a :class:`Document`."""
    document = Document()
    base = Style()
    stack = [("base", base)]
    paragraph = Paragraph()
    text = _COMMENT_RE.sub("", text or "")

    def current_style():
        return stack[-1][1]

    def flush_paragraph():
        nonlocal paragraph
        if paragraph.runs:
            document.blocks.append(paragraph)
            paragraph = Paragraph()

    def push(kind, style):
        stack.append((kind, style))

    def pop(kind):
        for index in range(len(stack) - 1, 0, -1):
            if stack[index][0] == kind:
                del stack[index]
                return True
        return False

    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            flush_paragraph()
            if (
                document.blocks
                and not isinstance(document.blocks[-1], Spacer)
            ):
                document.blocks.append(Spacer(10))
            continue
        position = 0
        while position < len(line):
            match = _TAG_RE.search(line, position)
            if match is None:
                paragraph.append(
                    Run(_unescape(line[position:]), current_style())
                )
                break
            if match.start() > position:
                paragraph.append(
                    Run(
                        _unescape(line[position:match.start()]),
                        current_style(),
                    )
                )
            tag = match.group(1).strip()
            position = match.end()
            if not tag:
                continue
            if tag.startswith("/"):
                _close_tag(tag[1:], pop)
                if tag[1:].lower() in ("h1", "h2", "h3", "p"):
                    flush_paragraph()
                continue
            name, attrs = _parse_tag(tag)
            if name in ("h1", "h2", "h3"):
                flush_paragraph()
                level = int(name[1])
                push(name, current_style().replace(
                    size=HEADING_SIZES[level],
                    color=HEADING_COLOR,
                    bold=True,
                    heading=level,
                ))
            elif name == "p":
                flush_paragraph()
            elif name == "size":
                size = _parse_size(attrs.get("size", ""))
                if size is None:
                    document.warnings.append(
                        "line {}: bad size {!r}".format(
                            line_number, attrs.get("size", "")
                        )
                    )
                else:
                    push("size", current_style().replace(size=size))
            elif name == "color":
                color = _parse_color(attrs.get("color", ""))
                if color is None:
                    document.warnings.append(
                        "line {}: bad color {!r}".format(
                            line_number, attrs.get("color", "")
                        )
                    )
                else:
                    push("color", current_style().replace(color=color))
            elif name == "b":
                push("b", current_style().replace(bold=True))
            elif name == "i":
                push("i", current_style().replace(italic=True))
            elif name == "u":
                push("u", current_style().replace(underline=True))
            elif name == "link":
                href = attrs.get("href", "")
                push("link", current_style().replace(
                    link=href,
                    color=(120, 190, 255),
                    underline=True,
                ))
            elif name == "br":
                paragraph.append(Run("\n", current_style()))
            elif name == "img":
                flush_paragraph()
                document.blocks.append(
                    ImageBlock(
                        src=_unescape(attrs.get("src", "")),
                        width=_parse_int(attrs.get("width", "0")),
                        height=_parse_int(attrs.get("height", "0")),
                    )
                )
            elif name == "hr":
                flush_paragraph()
                document.blocks.append(Spacer(16))
            else:
                document.warnings.append(
                    "line {}: unknown tag <{}>".format(line_number, name)
                )
        # A source line break behaves like HTML whitespace.
        if paragraph.runs and not (
            line.rstrip().lower().endswith("<br>")
        ):
            paragraph.append(Run(" ", current_style()))
    flush_paragraph()
    while document.blocks and isinstance(document.blocks[-1], Spacer):
        document.blocks.pop()
    return document


def _close_tag(raw, pop):
    raw = raw.strip()
    if not raw:
        return
    match = re.match(r"[A-Za-z0-9]+", raw)
    if match:
        pop(match.group(0).lower())


def _parse_tag(raw):
    raw = raw.strip()
    parts = raw.split(None, 1)
    if not parts:
        return "", {}
    head = parts[0]
    rest = parts[1] if len(parts) > 1 else ""
    if "=" in head:
        name, value = head.split("=", 1)
        name = name.lower()
        attrs = {name: value.strip("\"'")}
        if name == "link":
            attrs["href"] = value.strip("\"'")
        attrs.update(_parse_attrs(rest))
        return name, attrs
    return head.lower(), _parse_attrs(rest)


def _parse_attrs(raw):
    attrs = {}
    for match in _ATTR_RE.finditer(raw or ""):
        key = match.group(1).lower()
        value = match.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        attrs[key] = value
    return attrs


def _parse_size(raw):
    try:
        return max(8, min(72, int(float(raw))))
    except (TypeError, ValueError):
        return None


def _parse_int(raw):
    try:
        return max(0, int(float(raw)))
    except (TypeError, ValueError):
        return 0


def _parse_color(raw):
    raw = (raw or "").strip()
    if not raw:
        return None
    if raw.startswith("#"):
        value = raw[1:]
        if len(value) == 3:
            value = "".join(char * 2 for char in value)
        if len(value) != 6:
            return None
        try:
            return (
                int(value[0:2], 16),
                int(value[2:4], 16),
                int(value[4:6], 16),
            )
        except ValueError:
            return None
    if raw.startswith("(") and raw.endswith(")"):
        parts = [part.strip() for part in raw[1:-1].split(",")]
        if len(parts) == 3:
            try:
                values = [max(0, min(255, int(float(p)))) for p in parts]
            except ValueError:
                return None
            return tuple(values)
    return NAMED_COLORS.get(raw.lower())


def _unescape(text):
    return (
        text.replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&amp;", "&")
    )


def tokenize(text):
    """Split text into words, keeping spaces and breaking CJK per char."""
    tokens = []
    buffer = []
    for char in text:
        if char == "\n":
            if buffer:
                tokens.append("".join(buffer))
                buffer = []
            tokens.append("\n")
        elif char.isspace():
            if buffer:
                tokens.append("".join(buffer))
                buffer = []
            tokens.append(char)
        elif _CJK.match(char):
            if buffer:
                tokens.append("".join(buffer))
                buffer = []
            tokens.append(char)
        else:
            buffer.append(char)
    if buffer:
        tokens.append("".join(buffer))
    return tokens
