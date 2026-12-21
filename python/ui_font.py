"""
ui_font.py — the game's own pixel lettering: upright Roman capitals with wedge
serifs, as if cut into a lintel. No script or blackletter forms.

PixelFont answers the same calls the game already makes of pygame.freetype.Font
(get_rect, render, render_to, with an optional point `size`), so it drops into
every drawing site. Point sizes map to whole-number enlargements, which keeps
the pixels square: up to 13 -> 1x, 14 to 21 -> 2x, 22 to 30 -> 3x.

The (x, y) given to render_to is the top left of the capitals; tails hang below.
"""
from __future__ import annotations

import pygame

CAP = 7            # height of a capital, in font pixels
TAIL = 2           # rows below the baseline
GAP = 1            # clear columns after a glyph
SPACE = 3
SHADOW = (20, 16, 30)

# char: (first row relative to the capital top, rows)
GLYPHS: dict[str, tuple[int, tuple[str, ...]]] = {}


def _cap(char: str, *rows: str) -> None:
    GLYPHS[char] = (0, rows)


def _low(char: str, *rows: str) -> None:
    GLYPHS[char] = (2, rows)


def _at(char: str, top: int, *rows: str) -> None:
    GLYPHS[char] = (top, rows)


# ─── Capitals ───
_cap("A", "..#..", ".#.#.", ".#.#.", "#...#", "#####", "#...#", "##.##")
_cap("B", "####.", ".#..#", ".#..#", ".###.", ".#..#", ".#..#", "####.")
_cap("C", ".####", "#...#", "#....", "#....", "#....", "#...#", ".###.")
_cap("D", "####.", ".#..#", ".#..#", ".#..#", ".#..#", ".#..#", "####.")
_cap("E", "#####", ".#..#", ".#...", ".###.", ".#...", ".#..#", "#####")
_cap("F", "#####", ".#..#", ".#...", ".###.", ".#...", ".#...", "###..")
_cap("G", ".####", "#...#", "#....", "#..##", "#...#", "#...#", ".###.")
_cap("H", "##.##", ".#.#.", ".#.#.", ".###.", ".#.#.", ".#.#.", "##.##")
_cap("I", "###", ".#.", ".#.", ".#.", ".#.", ".#.", "###")
_cap("J", ".###", "..#.", "..#.", "..#.", "..#.", "#.#.", ".#..")
_cap("K", "##.##", ".#.#.", ".##..", ".##..", ".#.#.", ".#.#.", "##.##")
_cap("L", "###..", ".#...", ".#...", ".#...", ".#...", ".#..#", "#####")
_cap("M", "##...##", ".##.##.", ".#.#.#.", ".#.#.#.", ".#...#.", ".#...#.", "###.###")
_cap("N", "##..##", ".##..#", ".##..#", ".#.#.#", ".#..##", ".#..##", "##...#")
_cap("O", ".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.")
_cap("P", "####.", ".#..#", ".#..#", ".###.", ".#...", ".#...", "###..")
_cap("Q", ".###..", "#...#.", "#...#.", "#...#.", "#.#.#.", "#..#..", ".##.##")
_cap("R", "####.", ".#..#", ".#..#", ".###.", ".#.#.", ".#..#", "###.#")
_cap("S", ".####", "#...#", "#....", ".###.", "....#", "#...#", "####.")
_cap("T", "#####", "#.#.#", "..#..", "..#..", "..#..", "..#..", ".###.")
_cap("U", "##.##", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.")
_cap("V", "##.##", "#...#", "#...#", ".#.#.", ".#.#.", ".#.#.", "..#..")
_cap("W", "##.#.##", "#..#..#", "#..#..#", "#.#.#.#", "#.#.#.#", ".#...#.", ".#...#.")
_cap("X", "##.##", ".#.#.", ".#.#.", "..#..", ".#.#.", ".#.#.", "##.##")
_cap("Y", "##.##", "#...#", ".#.#.", "..#..", "..#..", "..#..", ".###.")
_cap("Z", "#####", "#...#", "...#.", "..#..", ".#...", "#...#", "#####")

# ─── Figures ───
_cap("0", ".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###.")
_cap("1", "..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####")
_cap("2", ".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####")
_cap("3", "####.", "....#", "....#", ".###.", "....#", "....#", "####.")
_cap("4", "...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "..###")
_cap("5", "#####", "#....", "####.", "....#", "....#", "#...#", ".###.")
_cap("6", "..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###.")
_cap("7", "#####", "#...#", "...#.", "..#..", ".#...", ".#...", ".#...")
_cap("8", ".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###.")
_cap("9", ".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##..")

# ─── Small letters ───
_low("a", ".##..", "...#.", ".###.", "#..#.", ".##.#")
_cap("b", "##...", ".#...", ".###.", ".#..#", ".#..#", ".#..#", "####.")
_low("c", ".###", "#..#", "#...", "#..#", ".##.")
_cap("d", "..##.", "...#.", ".###.", "#..#.", "#..#.", "#..#.", ".####")
_low("e", ".##.", "#..#", "####", "#...", ".###")
_cap("f", "..##", ".#..", "###.", ".#..", ".#..", ".#..", "###.")
_at("g", 2, ".####", "#..#.", "#..#.", ".###.", "...#.", "#..#.", ".##..")
_cap("h", "##...", ".#...", ".###.", ".#..#", ".#..#", ".#..#", "##.##")
_cap("i", ".#.", "...", "##.", ".#.", ".#.", ".#.", "###")
_at("j", 0, "..#", "...", ".##", "..#", "..#", "..#", "..#", "#.#", ".#.")
_cap("k", "##...", ".#...", ".#.##", ".#.#.", ".##..", ".#.#.", "##.##")
_cap("l", "##.", ".#.", ".#.", ".#.", ".#.", ".#.", "###")
_low("m", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#")
_low("n", "##.#.", ".##.#", ".#..#", ".#..#", "##.##")
_low("o", ".##.", "#..#", "#..#", "#..#", ".##.")
_at("p", 2, "##.#.", ".##.#", ".#..#", ".#..#", ".###.", ".#...", "###..")
_at("q", 2, ".#.##", "#.##.", "#..#.", "#..#.", ".###.", "...#.", "..###")
_low("r", "##.#", ".##.", ".#..", ".#..", "###.")
_low("s", ".###", "#...", ".##.", "...#", "###.")
_at("t", 1, ".#..", "###.", ".#..", ".#..", ".#..", "..##")
_low("u", "#..#.", "#..#.", "#..#.", "#..#.", ".##.#")
_low("v", "##.##", "#...#", ".#.#.", ".#.#.", "..#..")
_low("w", "##.#.##", "#..#..#", ".#.#.#.", ".#.#.#.", "..#.#..")
_low("x", "##.##", ".#.#.", "..#..", ".#.#.", "##.##")
_at("y", 2, "##.##", "#...#", ".#.#.", ".#.#.", "..#..", "..#..", "##...")
_low("z", "####", "#..#", "..#.", ".#.#", "####")

# ─── Marks ───
_cap("!", "#", "#", "#", "#", "#", ".", "#")
_cap('"', "#.#", "#.#")
_cap("#", ".....", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".....")
_cap("$", "..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#..")
_cap("%", "##..#", "##.#.", "...#.", "..#..", ".#...", ".#.##", "#..##")
_cap("&", ".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#")
_cap("'", "#", "#")
_cap("(", ".#", "#.", "#.", "#.", "#.", "#.", ".#")
_cap(")", "#.", ".#", ".#", ".#", ".#", ".#", "#.")
_at("*", 1, "#.#", ".#.", "#.#")
_at("+", 2, "..#..", "..#..", "#####", "..#..", "..#..")
_at(",", 6, ".#", "#.")
_at("-", 4, "###")
_at(".", 6, "#")
_cap("/", "....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#....")
_at(":", 3, "#", ".", ".", "#")
_at(";", 3, ".#", "..", "..", ".#", "#.")
_at("<", 2, "..#", ".#.", "#..", ".#.", "..#")
_at("=", 3, "####", "....", "####")
_at(">", 2, "#..", ".#.", "..#", ".#.", "#..")
_cap("?", ".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#..")
_cap("@", ".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###.")
_cap("[", "##", "#.", "#.", "#.", "#.", "#.", "##")
_cap("\\", "#....", ".#...", ".#...", "..#..", "...#.", "...#.", "....#")
_cap("]", "##", ".#", ".#", ".#", ".#", ".#", "##")
_cap("^", ".#.", "#.#")
_at("_", 7, "####")
_cap("`", "#.", ".#")
_cap("{", "..#", ".#.", ".#.", "#..", ".#.", ".#.", "..#")
_cap("|", "#", "#", "#", "#", "#", "#", "#")
_cap("}", "#..", ".#.", ".#.", "..#", ".#.", ".#.", "#..")
_at("~", 3, ".#..#", "#.##.")

# ─── Typographic ───
_cap("‘", ".#", "#.", "##")
_cap("’", "##", ".#", "#.")
_cap("“", ".#.#", "#.#.", "####")
_cap("”", "####", ".#.#", "#.#.")
_at("…", 6, "#.#.#")
_at("–", 4, "####")
_at("—", 4, "#######")
_at("·", 3, "##", "##")
_at("•", 2, ".##.", "####", "####", ".##.")
_at("×", 2, "#...#", ".#.#.", "..#..", ".#.#.", "#...#")
_at("±", 1, "..#..", "..#..", "#####", "..#..", "..#..", "#####")
_at("→", 2, "...#..", "....#.", "######", "....#.", "...#..")
_at("←", 2, "..#...", ".#....", "######", ".#....", "..#...")
_at("↔", 2, "..#.#..", ".#...#.", "#######", ".#...#.", "..#.#..")
_at("∞", 3, ".##.##.", "#..#..#", ".##.##.")


def _scale_for(size: float) -> int:
    if size < 13.5:
        return 1
    if size < 21.5:
        return 2
    if size < 30.5:
        return 3
    return max(4, int(size // 10))


class PixelFont:
    """A drop-in stand-in for pygame.freetype.Font that draws the glyphs above."""

    _cache: dict[tuple, pygame.Surface] = {}

    def __init__(self, size: int = 14, shadow: bool = True):
        self.size = size
        self.shadow = shadow

    # ── measuring ──
    def scale(self, size: float = 0) -> int:
        return _scale_for(size or self.size)

    @staticmethod
    def columns(text: str) -> int:
        """Width of `text` in font pixels."""
        total = 0
        for char in str(text):
            if char == " ":
                total += SPACE
            else:
                _, rows = GLYPHS.get(char, GLYPHS["?"])
                total += len(rows[0]) + GAP
        return max(0, total - GAP) if total else 0

    def get_rect(self, text: str, style=None, rotation=0, size: float = 0) -> pygame.Rect:
        s = self.scale(size)
        return pygame.Rect(0, 0, self.columns(text) * s, CAP * s)

    def line_height(self, size: float = 0) -> int:
        return (CAP + TAIL + 2) * self.scale(size)

    # ── drawing ──
    def _mask(self, text: str, color: tuple, shadow: bool) -> pygame.Surface:
        """The text at one screen pixel per font pixel. Row 0 is the capital top."""
        key = (text, color, shadow)
        found = self._cache.get(key)
        if found is not None:
            return found
        width = self.columns(text) + 1
        surf = pygame.Surface((max(1, width), CAP + TAIL + 1), pygame.SRCALPHA)
        passes = ((1, SHADOW), (0, color)) if shadow else ((0, color),)
        for offset, ink in passes:
            x = 0
            for char in text:
                if char == " ":
                    x += SPACE
                    continue
                top, rows = GLYPHS.get(char, GLYPHS["?"])
                for r, row in enumerate(rows):
                    for c, mark in enumerate(row):
                        if mark == "#":
                            px, py = x + c + offset, top + r + offset
                            if 0 <= px < surf.get_width() and 0 <= py < surf.get_height():
                                surf.set_at((px, py), ink)
                x += len(rows[0]) + GAP
        if len(self._cache) > 900:
            self._cache.clear()
        self._cache[key] = surf
        return surf

    def render(self, text: str, fgcolor=None, bgcolor=None, style=None, rotation=0,
               size: float = 0, shadow: bool | None = None) -> tuple[pygame.Surface, pygame.Rect]:
        color = tuple(pygame.Color(*fgcolor) if fgcolor else pygame.Color(240, 236, 223))
        alpha = color[3] if len(color) > 3 else 255
        use_shadow = self.shadow if shadow is None else shadow
        s = self.scale(size)
        mask = self._mask(str(text), color[:3], use_shadow)
        surf = pygame.transform.scale(mask, (mask.get_width() * s, mask.get_height() * s))
        if alpha < 255:
            surf.set_alpha(alpha)
        if bgcolor:
            back = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            back.fill(bgcolor)
            back.blit(surf, (0, 0))
            surf = back
        return surf, surf.get_rect()

    def render_to(self, target: pygame.Surface, pos, text: str, fgcolor=None, bgcolor=None,
                  style=None, rotation=0, size: float = 0, shadow: bool | None = None) -> pygame.Rect:
        surf, _ = self.render(text, fgcolor, bgcolor, size=size, shadow=shadow)
        x, y = (pos[0], pos[1])
        target.blit(surf, (int(x), int(y)))
        return pygame.Rect(int(x), int(y), surf.get_width(), CAP * self.scale(size))
