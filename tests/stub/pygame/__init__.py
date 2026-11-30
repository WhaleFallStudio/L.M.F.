# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""A tiny pygame stand-in used for headless UI smoke tests.

It implements only the API surface the game touches.  Rendering is a
no-op, but every call still validates arguments, which catches typos
and pygame 2 only APIs without a display or an audio device.
"""

QUIT = 256
KEYDOWN = 768
KEYUP = 769
MOUSEMOTION = 1024
MOUSEBUTTONDOWN = 1025
MOUSEBUTTONUP = 1026
VIDEORESIZE = 32768
USEREVENT = 32866

SRCALPHA = 65536
RESIZABLE = 32
FULLSCREEN = 1 << 31
BLEND_RGBA_MAX = 7
BLEND_RGBA_ADD = 8
BLEND_ADD = 9
KMOD_SHIFT = 1

_KEYS = {
    "K_ESCAPE": 27,
    "K_RETURN": 13,
    "K_KP_ENTER": 1073741912,
    "K_BACKSPACE": 8,
    "K_DELETE": 127,
    "K_TAB": 9,
    "K_SPACE": 32,
    "K_LEFT": 1073741904,
    "K_RIGHT": 1073741903,
    "K_UP": 1073741906,
    "K_DOWN": 1073741905,
    "K_HOME": 1073741898,
    "K_END": 1073741901,
    "K_PAGEUP": 1073741899,
    "K_PAGEDOWN": 1073741902,
    "K_F1": 1073741882,
    "K_F11": 1073741892,
    "K_a": 97,
    "K_b": 98,
    "K_c": 99,
    "K_d": 100,
    "K_h": 104,
    "K_n": 110,
    "K_p": 112,
    "K_q": 113,
    "K_r": 114,
    "K_s": 115,
    "K_w": 119,
    "K_z": 122,
    "K_1": 49,
    "K_2": 50,
    "K_3": 51,
    "K_4": 52,
    "K_EQUALS": 61,
    "K_PLUS": 43,
    "K_MINUS": 45,
    "K_KP_PLUS": 1073741911,
    "K_KP_MINUS": 1073741910,
}
globals().update(_KEYS)


class error(Exception):
    """pygame.error replacement."""


class Rect:
    """Small integer rectangle compatible with pygame.Rect."""

    def __init__(self, *args):
        if len(args) == 1 and isinstance(args[0], Rect):
            values = (args[0].x, args[0].y, args[0].w, args[0].h)
        elif len(args) == 1:
            values = tuple(args[0])
            if len(values) == 2:
                values = (values[0], values[1], 0, 0)
        elif len(args) == 2:
            values = (args[0], args[1], 0, 0)
        else:
            values = tuple(args[:4])
        self.x, self.y, self.w, self.h = [int(value) for value in values]

    @property
    def width(self):
        return self.w

    @width.setter
    def width(self, value):
        self.w = int(value)

    @property
    def height(self):
        return self.h

    @height.setter
    def height(self, value):
        self.h = int(value)

    @property
    def top(self):
        return self.y

    @top.setter
    def top(self, value):
        self.y = int(value)

    @property
    def left(self):
        return self.x

    @left.setter
    def left(self, value):
        self.x = int(value)

    @property
    def right(self):
        return self.x + self.w

    @right.setter
    def right(self, value):
        self.x = int(value) - self.w

    @property
    def bottom(self):
        return self.y + self.h

    @bottom.setter
    def bottom(self, value):
        self.y = int(value) - self.h

    @property
    def topleft(self):
        return (self.x, self.y)

    @topleft.setter
    def topleft(self, value):
        self.x, self.y = int(value[0]), int(value[1])

    @property
    def topright(self):
        return (self.right, self.y)

    @topright.setter
    def topright(self, value):
        self.w = int(value[0]) - self.x
        self.y = int(value[1])

    @property
    def bottomleft(self):
        return (self.x, self.bottom)

    @bottomleft.setter
    def bottomleft(self, value):
        self.x = int(value[0])
        self.h = int(value[1]) - self.y

    @property
    def bottomright(self):
        return (self.right, self.bottom)

    @bottomright.setter
    def bottomright(self, value):
        self.w = int(value[0]) - self.x
        self.h = int(value[1]) - self.y

    @property
    def center(self):
        return (self.x + self.w // 2, self.y + self.h // 2)

    @center.setter
    def center(self, value):
        self.x = int(value[0]) - self.w // 2
        self.y = int(value[1]) - self.h // 2

    @property
    def centerx(self):
        return self.x + self.w // 2

    @centerx.setter
    def centerx(self, value):
        self.x = int(value) - self.w // 2

    @property
    def centery(self):
        return self.y + self.h // 2

    @centery.setter
    def centery(self, value):
        self.y = int(value) - self.h // 2

    def copy(self):
        return Rect(self)

    def move(self, *args):
        dx, dy = args[0] if len(args) == 1 else args[:2]
        return Rect(self.x + int(dx), self.y + int(dy), self.w, self.h)

    def move_ip(self, *args):
        dx, dy = args[0] if len(args) == 1 else args[:2]
        self.x += int(dx)
        self.y += int(dy)

    def inflate(self, *args):
        dx, dy = args[0] if len(args) == 1 else args[:2]
        return Rect(
            self.x - int(dx) // 2,
            self.y - int(dy) // 2,
            self.w + int(dx),
            self.h + int(dy),
        )

    def clip(self, other):
        x = max(self.x, other.x)
        y = max(self.y, other.y)
        right = min(self.right, other.right)
        bottom = min(self.bottom, other.bottom)
        return Rect(x, y, max(0, right - x), max(0, bottom - y))

    def colliderect(self, other):
        return not (
            self.right <= other.x
            or other.right <= self.x
            or self.bottom <= other.y
            or other.bottom <= self.y
        )

    def collidepoint(self, point):
        return (
            self.x <= point[0] < self.right
            and self.y <= point[1] < self.bottom
        )

    def __repr__(self):
        return "Rect({}, {}, {}, {})".format(self.x, self.y, self.w, self.h)


class Surface:
    """Opaque drawing surface that records nothing."""

    def __init__(self, size, flags=0):
        self._size = (max(1, int(size[0])), max(1, int(size[1])))
        self.flags = flags
        self._clip = None
        self._alpha = None

    def get_size(self):
        return self._size

    def get_width(self):
        return self._size[0]

    def get_height(self):
        return self._size[1]

    def get_rect(self, **kwargs):
        rect = Rect(0, 0, *self._size)
        for key, value in kwargs.items():
            setattr(rect, key, value)
        return rect

    def get_alpha(self):
        return self._alpha

    def set_alpha(self, alpha):
        self._alpha = alpha

    def fill(self, color, rect=None, special_flags=0):
        return Rect(0, 0, *self._size)

    def blit(self, source, dest, area=None, special_flags=0):
        if isinstance(dest, Rect):
            position = dest.topleft
        else:
            position = (int(dest[0]), int(dest[1]))
        return Rect(position[0], position[1], *source.get_size())

    def set_clip(self, rect):
        self._clip = rect

    def get_clip(self):
        return self._clip

    def convert(self):
        return self

    def convert_alpha(self):
        return self

    def copy(self):
        return Surface(self._size, self.flags)

    def subsurface(self, rect):
        return Surface((rect.w, rect.h))


class _Draw:
    def rect(self, surface, color, rect, width=0, **kwargs):
        return Rect(rect)

    def circle(self, surface, color, center, radius, width=0):
        return Rect(center[0], center[1], radius, radius)

    def line(self, surface, color, start, end, width=1):
        return Rect(start[0], start[1], 1, 1)

    def lines(self, surface, color, closed, points, width=1):
        return Rect(points[0][0], points[0][1], 1, 1)

    def polygon(self, surface, color, points, width=0):
        return Rect(points[0][0], points[0][1], 1, 1)

    def arc(self, surface, color, rect, start, stop, width=1):
        return Rect(rect)

    def aaline(self, surface, color, start, end, blend=1):
        return Rect(start[0], start[1], 1, 1)


class _Font:
    def __init__(self, path, size):
        self.path = path
        self.size_value = max(1, int(size))
        self._bold = False
        self._italic = False

    def set_bold(self, value):
        self._bold = bool(value)

    def set_italic(self, value):
        self._italic = bool(value)

    def render(self, text, antialias, color, background=None):
        return Surface(self.size(text))

    def size(self, text):
        return (
            max(1, int(len(str(text)) * self.size_value * 0.55)),
            self.size_value,
        )

    def get_linesize(self):
        return self.size_value + 4

    def get_height(self):
        return self.size_value


class _FontModule:
    def init(self):
        return None

    def quit(self):
        return None

    def Font(self, path, size):
        return _Font(path, size)

    def match_font(self, name):
        return "stub-font.ttf"


class _Image:
    def load(self, path):
        return Surface((64, 64))

    def save(self, surface, path):
        return None


class _Transform:
    def smoothscale(self, surface, size):
        return Surface(size)

    def scale(self, surface, size):
        return Surface(size)

    def rotate(self, surface, angle):
        return Surface(surface.get_size())


class _Display:
    def __init__(self):
        self._screen = None

    def init(self):
        return None

    def quit(self):
        return None

    def set_mode(self, size, flags=0):
        if size[0] <= 0 or size[1] <= 0:
            size = (1280, 720)
        self._screen = Surface(size, flags)
        return self._screen

    def get_surface(self):
        return self._screen

    def set_caption(self, caption):
        return None

    def set_icon(self, icon):
        return None

    def flip(self):
        return None

    def update(self, *args):
        return None


class Event:
    """Event object with attribute access like pygame.event.Event."""

    def __init__(self, event_type, data=None):
        self.type = event_type
        self.dict = dict(data or {})
        for key, value in self.dict.items():
            setattr(self, key, value)

    def __repr__(self):
        return "Event({}, {!r})".format(self.type, self.dict)


class _EventModule:
    def __init__(self):
        self.queue = []

    def Event(self, event_type, data=None):
        return Event(event_type, data)

    def push(self, event):
        self.queue.append(event)

    def get(self, *args):
        events = list(self.queue)
        self.queue = []
        return events

    def poll(self):
        if self.queue:
            return self.queue.pop(0)
        return Event(0)

    def clear(self):
        self.queue = []

    def pump(self):
        return None


class _Key:
    def __init__(self):
        self._repeat = (0, 0)

    def set_repeat(self, delay=0, interval=0):
        self._repeat = (delay, interval)

    def get_pressed(self):
        return [False] * 512


_ticks = 0


class _Clock:
    def tick(self, fps=0):
        global _ticks
        _ticks += 16
        return 16

    def get_fps(self):
        return 60.0

    def get_time(self):
        return 16


class _Time:
    def get_ticks(self):
        return _ticks

    def Clock(self):
        return _Clock()

    def wait(self, milliseconds):
        return None

    def delay(self, milliseconds):
        return None


class _Music:
    def load(self, path):
        return None

    def play(self, loops=0, start=0.0, fade_ms=0):
        return None

    def stop(self):
        return None

    def pause(self):
        return None

    def unpause(self):
        return None

    def set_volume(self, volume):
        return None

    def get_busy(self):
        return False


class _Mixer:
    def __init__(self):
        self._music = _Music()
        self.music = self._music
        self._init = False

    def init(self, *args, **kwargs):
        self._init = True
        return None

    def quit(self):
        self._init = False

    def get_init(self):
        return (44100, -16, 2, 512) if self._init else None

    def set_num_channels(self, count):
        return None

    def Sound(self, path):
        return _Sound()


class _Sound:
    def play(self):
        return None

    def set_volume(self, volume):
        return None

    def stop(self):
        return None


draw = _Draw()
font = _FontModule()
image = _Image()
transform = _Transform()
display = _Display()
event = _EventModule()
key = _Key()
time = _Time()
mixer = _Mixer()


def init():
    return None


def quit():
    return None


def get_init():
    return True
