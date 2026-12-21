"""
ui_skin.py — the interface's furniture: dressed stone, forged iron bands, heraldic
cloth and parchment. Everything is drawn at half size in the master palette and
doubled, so interface pixels stay square and match the 2x lettering.

All public draw functions take rectangles in screen pixels.
"""
from __future__ import annotations

import json
import os

import pygame

SCALE = 2

_FALLBACK = {
    "gold": ["#FFF6DF", "#E7BE5E", "#DB8F56", "#CF5F4B", "#A63845"],
    "ember": ["#E48D60", "#E2603E", "#CE4546", "#C32649", "#831947"],
    "jade": ["#78C97E", "#4E9E78", "#33826D", "#24625F", "#1F4148"],
    "cerulean": ["#52B6A2", "#3E86C8", "#2C6BC2", "#1B4DBC", "#1E3381"],
    "plum": ["#A95C69", "#944068", "#8A2C65", "#6C2059", "#42183D"],
    "umber": ["#9F7950", "#8A5A34", "#864130", "#7F292D", "#571B2C"],
    "slate": ["#97B1AD", "#7A8696", "#626C7E", "#4C5163", "#353743"],
    "ink": ["#F4ECDF", "#D6CEC6", "#B8B1AE", "#9A9395", "#7C757D", "#5E5764", "#403A4C", "#221C33"],
}


def _load_palette() -> dict:
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "graphics", "master_palette.json")
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        data = _FALLBACK
    return {name: [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in ramp]
            for name, ramp in {**_FALLBACK, **data}.items()}


P = _load_palette()

INK = P["ink"][7]
IRON = P["ink"][6]
IRON_LIT = P["ink"][5]
TEXT = P["ink"][0]
DIM = P["ink"][2]
FAINT = P["ink"][4]
GOLD = P["gold"][1]
GOLD_DEEP = P["gold"][2]
PARCHMENT = (246, 230, 196)
PARCHMENT_INK = P["umber"][4]

# side -> heraldic cloth ramp: azure for the player, gules for the foe
CLOTH = {"player": "cerulean", "enemy": "ember", "ally": "jade", "neutral": "slate",
         "gold": "gold", "plum": "plum"}

_cache: dict[tuple, pygame.Surface] = {}


def _cached(key: tuple, make) -> pygame.Surface:
    found = _cache.get(key)
    if found is None:
        if len(_cache) > 400:
            _cache.clear()
        small = make()
        found = pygame.transform.scale(small, (small.get_width() * SCALE, small.get_height() * SCALE))
        _cache[key] = found
    return found


def _surf(w: int, h: int) -> pygame.Surface:
    return pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)


def _box(s: pygame.Surface, color, x: int, y: int, w: int, h: int) -> None:
    if w > 0 and h > 0:
        s.fill(color, (x, y, w, h))


def _frame(s: pygame.Surface, inset: int, lit, dim) -> None:
    w, h = s.get_size()
    _box(s, lit, inset, inset, w - 2 * inset, 1)
    _box(s, lit, inset, inset, 1, h - 2 * inset)
    _box(s, dim, inset, h - 1 - inset, w - 2 * inset, 1)
    _box(s, dim, w - 1 - inset, inset, 1, h - 2 * inset)


def _chamfer(s: pygame.Surface, cut: int = 1) -> None:
    w, h = s.get_size()
    for i in range(cut):
        for j in range(cut - i):
            for x, y in ((i, j), (w - 1 - i, j), (i, h - 1 - j), (w - 1 - i, h - 1 - j)):
                if 0 <= x < w and 0 <= y < h:
                    s.set_at((x, y), (0, 0, 0, 0))


def _ashlar(s: pygame.Surface, x0: int, y0: int, w: int, h: int,
            face, lit, seam, course: int = 14, block: int = 34) -> None:
    """Courses of dressed stone, each course offset by half a block."""
    _box(s, face, x0, y0, w, h)
    for n, y in enumerate(range(y0, y0 + h, course)):
        _box(s, seam, x0, y, w, 1)
        _box(s, lit, x0, y + 1, w, 1)
        shift = (block // 2) if n % 2 else 0
        for x in range(x0 + shift, x0 + w, block):
            _box(s, seam, x, y, 1, min(course, y0 + h - y))
            _box(s, lit, x + 1, y + 1, 1, min(course - 2, y0 + h - y - 1))
        # a few chips so the courses do not look printed
        for k in range(x0 + (n * 13) % 29 + 4, x0 + w - 3, 41):
            if y + 7 < y0 + h:
                _box(s, seam, k, y + 6, 2, 1)
                _box(s, lit, k + 9, y + 10 if y + 10 < y0 + h else y + 2, 1, 1)


def _rivet(s: pygame.Surface, x: int, y: int) -> None:
    _box(s, INK, x - 1, y - 1, 4, 4)
    _box(s, P["slate"][1], x, y, 2, 2)
    _box(s, P["slate"][0], x, y, 1, 1)


def _gold_corner(s: pygame.Surface, size: int = 9) -> None:
    w, h = s.get_size()
    lit, mid, dim = P["gold"][1], P["gold"][2], P["gold"][4]
    for fx in (1, -1):
        for fy in (1, -1):
            x0, y0 = (0 if fx == 1 else w - 1), (0 if fy == 1 else h - 1)
            for i in range(size):
                for j in range(3):
                    s.set_at((x0 + fx * i, y0 + fy * j), (lit, mid, dim)[j])
                    s.set_at((x0 + fx * j, y0 + fy * i), (lit, mid, dim)[j])
            s.set_at((x0 + fx * 1, y0 + fy * 1), P["gold"][0])


# ─── panels ───

def _stone_panel(w: int, h: int) -> pygame.Surface:
    s = _surf(w, h)
    _ashlar(s, 3, 3, w - 6, h - 6, P["slate"][4], (61, 64, 79), INK)
    _frame(s, 0, INK, INK)
    _frame(s, 1, IRON_LIT, IRON)
    _frame(s, 2, IRON, INK)
    for x, y in ((2, 2), (w - 4, 2), (2, h - 4), (w - 4, h - 4)):
        _rivet(s, x, y)
    _chamfer(s, 2)
    return s


def _column_panel(w: int, h: int) -> pygame.Surface:
    """The battle sidebar: stone with an iron band down the map side."""
    s = _surf(w, h)
    _ashlar(s, 0, 0, w, h, P["slate"][4], (61, 64, 79), INK, course=18, block=44)
    _box(s, INK, 0, 0, 1, h)
    _box(s, IRON_LIT, 1, 0, 1, h)
    _box(s, IRON, 2, 0, 3, h)
    _box(s, INK, 5, 0, 1, h)
    for y in range(8, h - 4, 40):
        _rivet(s, 2, y)
    return s


def _window(w: int, h: int) -> pygame.Surface:
    """A modal window: heavier, with gilt corner fittings."""
    s = _surf(w, h)
    _ashlar(s, 5, 5, w - 10, h - 10, P["ink"][6], (73, 67, 87), INK, course=16, block=40)
    _frame(s, 0, INK, INK)
    _frame(s, 1, P["slate"][1], P["slate"][3])
    _frame(s, 2, P["slate"][2], P["slate"][3])
    _frame(s, 3, P["slate"][3], P["slate"][4])
    _frame(s, 4, INK, P["slate"][2])
    _gold_corner(s, 11)
    for x in range(26, w - 20, 48):
        _rivet(s, x, 1)
        _rivet(s, x, h - 4)
    _chamfer(s, 2)
    return s


def _parchment(w: int, h: int) -> pygame.Surface:
    s = _surf(w, h)
    _box(s, PARCHMENT, 0, 0, w, h)
    edge, shade = (214, 180, 132), P["umber"][1]
    for n in range(3, w - 6, 17):          # uneven, hand-cut edges
        _box(s, edge, n, 2, 5 + (n % 3) * 2, 1)
        _box(s, edge, n + 6, h - 3, 4 + (n % 4), 1)
    for n in range(5, h - 8, 13):
        _box(s, edge, 2, n, 1, 4)
        _box(s, edge, w - 3, n + 4, 1, 5)
    _frame(s, 1, (232, 208, 164), edge)
    _frame(s, 0, shade, P["umber"][3])
    _chamfer(s, 3)
    for x, y in ((3, 3), (w - 5, 3), (3, h - 5), (w - 5, h - 5)):
        _rivet(s, x, y)
    return s


def _inset(w: int, h: int) -> pygame.Surface:
    """A sunken field inside a panel."""
    s = _surf(w, h)
    _box(s, (30, 25, 44), 0, 0, w, h)
    _frame(s, 0, INK, P["slate"][3])
    _chamfer(s, 1)
    return s


def _plaque(w: int, h: int, state: str) -> pygame.Surface:
    s = _surf(w, h)
    face, lit, dim, edge = {
        "normal": (P["slate"][3], P["slate"][2], P["slate"][4], INK),
        "selected": (P["cerulean"][4], P["cerulean"][2], INK, P["gold"][1]),
        "confirm": (P["jade"][4], P["jade"][2], INK, P["jade"][0]),
        "cancel": (P["umber"][4], P["ember"][3], INK, P["ember"][0]),
        "off": (P["ink"][6], P["ink"][5], INK, INK),
    }[state]
    _box(s, face, 1, 1, w - 2, h - 2)
    _frame(s, 0, edge, edge)
    _box(s, lit, 1, 1, w - 2, 1)
    _box(s, dim, 1, h - 2, w - 2, 1)
    _chamfer(s, 2)
    if state != "off" and w > 16:
        for x in (3, w - 5):
            _box(s, lit, x, h // 2 - 1, 2, 2)
    return s


def _ribbon(w: int, h: int, ramp: str) -> pygame.Surface:
    """A cloth ribbon with swallowtail ends and gilt edging."""
    s = _surf(w, h)
    c = P[ramp]
    tail = min(14, w // 6)
    _box(s, c[3], tail, 0, w - 2 * tail, h)
    for x0, step in ((0, 1), (w - 1, -1)):
        for i in range(tail):
            x = x0 + step * i
            notch = max(0, (tail - i) * (h // 2) // tail)
            _box(s, c[4], x, 2, 1, h // 2 - 2 - notch + 2 if notch < h // 2 else 0)
            _box(s, c[4], x, h // 2 + notch, 1, h - 2 - h // 2 - notch)
    _box(s, c[2], tail, 1, w - 2 * tail, 2)
    _box(s, c[4], tail, h - 3, w - 2 * tail, 2)
    _box(s, P["gold"][1], tail, 0, w - 2 * tail, 1)
    _box(s, P["gold"][3], tail, h - 1, w - 2 * tail, 1)
    for x in range(tail + 22, w - tail - 10, 37):       # folds in the cloth
        _box(s, c[4], x, 3, 2, h - 6)
        _box(s, c[2], x + 2, 3, 1, h - 6)
    _box(s, INK, tail - 1, 0, 1, h)
    _box(s, INK, w - tail, 0, 1, h)
    return s


def _draw(screen: pygame.Surface, key: str, rect, make, *extra) -> pygame.Rect:
    rect = pygame.Rect(rect)
    w, h = max(1, rect.w // SCALE), max(1, rect.h // SCALE)
    screen.blit(_cached((key, w, h) + extra, lambda: make(w, h, *extra)), rect.topleft)
    return rect


def panel(screen, rect):
    return _draw(screen, "stone", rect, _stone_panel)


def column(screen, rect):
    return _draw(screen, "column", rect, _column_panel)


def window(screen, rect):
    return _draw(screen, "window", rect, _window)


def parchment(screen, rect):
    return _draw(screen, "parchment", rect, _parchment)


def inset(screen, rect):
    return _draw(screen, "inset", rect, _inset)


def plaque(screen, rect, state: str = "normal"):
    return _draw(screen, "plaque", rect, _plaque, state)


def ribbon(screen, rect, ramp: str = "cerulean"):
    return _draw(screen, "ribbon", rect, _ribbon, ramp)


# ─── small fittings ───

def rule(screen, x: int, y: int, width: int) -> None:
    """A gilt hairline with a diamond at its middle."""
    def make():
        w = max(8, width // SCALE)
        s = _surf(w, 5)
        _box(s, P["gold"][4], 0, 2, w, 1)
        _box(s, INK, 0, 3, w, 1)
        mid = w // 2
        for dy, half in ((0, 0), (1, 1), (2, 2), (3, 1), (4, 0)):
            _box(s, P["gold"][1], mid - half, dy, half * 2 + 1, 1)
        return s
    screen.blit(_cached(("rule", width), make), (x, y))


def gauge(screen, rect, fraction: float, fill, ghost: float | None = None) -> None:
    """A health or experience bar in an iron casing. `ghost` shows HP just lost."""
    rect = pygame.Rect(rect)
    w, h = rect.w // SCALE, max(4, rect.h // SCALE)
    small = _surf(w, h)
    _box(small, INK, 0, 0, w, h)
    _frame(small, 0, IRON_LIT, IRON_LIT)
    _chamfer(small, 1)
    inner = w - 2
    if ghost is not None and ghost > fraction:
        _box(small, P["gold"][1], 1, 1, int(round(inner * max(0.0, min(1.0, ghost)))), h - 2)
    filled = int(round(inner * max(0.0, min(1.0, fraction))))
    if fraction > 0 and filled == 0:
        filled = 1
    _box(small, fill, 1, 1, filled, h - 2)
    light = tuple(min(255, c + 55) for c in fill[:3])
    _box(small, light, 1, 1, filled, 1)
    screen.blit(pygame.transform.scale(small, (w * SCALE, h * SCALE)), rect.topleft)


_EMBLEMS = {
    "player": ["..#..", ".###.", "#####", ".###.", "..#.."],   # lozenge
    "enemy": ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],    # saltire
    "ally": ["..#..", "..#..", "#####", "..#..", "..#.."],     # cross
}


def shield(screen, x: int, y: int, team: str = "player", scale: int = SCALE) -> None:
    """A small heater shield, 11 by 13 before scaling."""
    def make():
        s = _surf(11, 13)
        ramp = P[CLOTH.get(team, "slate")]
        outline = [(0, 0), (10, 0), (10, 6), (8, 9), (5, 12), (2, 9), (0, 6)]
        pygame.draw.polygon(s, ramp[3], outline)
        pygame.draw.line(s, ramp[1], (1, 1), (9, 1))
        pygame.draw.polygon(s, P["gold"][1], outline, 1)
        for r, row in enumerate(_EMBLEMS.get(team, _EMBLEMS["ally"])):
            for c, mark in enumerate(row):
                if mark == "#":
                    s.set_at((3 + c, 3 + r), P["gold"][0])
        return s
    key = ("shield", team, scale)
    found = _cache.get(key)
    if found is None:
        found = _cache[key] = pygame.transform.scale(make(), (11 * scale, 13 * scale))
    screen.blit(found, (x, y))


def sword_pointer(screen, x: int, y: int) -> None:
    """A dagger pointing right; (x, y) is the left of its middle line."""
    def make():
        s = _surf(17, 7)
        _box(s, P["umber"][2], 0, 3, 4, 1)          # grip
        _box(s, P["gold"][1], 0, 2, 1, 3)           # pommel
        _box(s, P["gold"][1], 4, 0, 2, 7)           # cross guard
        _box(s, P["gold"][3], 5, 1, 1, 5)
        _box(s, P["slate"][0], 6, 2, 8, 1)          # blade
        _box(s, P["slate"][1], 6, 3, 9, 1)
        _box(s, P["slate"][2], 6, 4, 8, 1)
        _box(s, P["slate"][0], 14, 3, 2, 1)
        _box(s, P["ink"][0], 16, 3, 1, 1)
        return s
    img = _cached(("sword",), make)
    screen.blit(img, (x, y - img.get_height() // 2))


def key_hint(screen, font, x: int, y: int, key: str, label: str, color=None) -> int:
    """A stone key cap with its meaning beside it. Returns the x after the pair."""
    width = font.get_rect(key, size=14).width + 16
    plaque(screen, (x, y, width, 24), "normal")
    font.render_to(screen, (x + 8, y + 5), key, fgcolor=GOLD, size=14)
    x += width + 8
    font.render_to(screen, (x, y + 5), label, fgcolor=color or DIM, size=14)
    return x + font.get_rect(label, size=14).width + 26


def portrait_frame(screen, rect, team: str = "player") -> pygame.Rect:
    """An iron and gilt frame around a portrait; returns the space inside it."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(screen, INK, rect.inflate(16, 16))
    pygame.draw.rect(screen, P["gold"][2], rect.inflate(12, 12))
    pygame.draw.rect(screen, P["gold"][4], rect.inflate(8, 8))
    pygame.draw.rect(screen, P[CLOTH.get(team, "slate")][4], rect.inflate(4, 4))
    pygame.draw.rect(screen, (34, 28, 50), rect)
    for corner in (rect.inflate(14, 14).topleft, rect.inflate(14, 14).topright,
                   rect.inflate(14, 14).bottomleft, rect.inflate(14, 14).bottomright):
        pygame.draw.rect(screen, P["gold"][1], (corner[0] - 3, corner[1] - 3, 8, 8))
        pygame.draw.rect(screen, P["gold"][0], (corner[0] - 1, corner[1] - 1, 2, 2))
    return rect
