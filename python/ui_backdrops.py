"""
ui_backdrops.py — painted scenes behind the menus and story screens, plus the carved
title lettering. Scenes are painted once at half size (720x450) in the master palette,
dithered, then doubled. A few things move on top: embers, wind, flames, rain, stars.
"""
from __future__ import annotations

import math
import random

import pygame

from ui_font import PixelFont
from ui_skin import P, INK

W, H = 720, 450

_BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
_scenes: dict[tuple, pygame.Surface] = {}


def _mix(a, b, t: float):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _sky(s: pygame.Surface, stops: list, bottom: int) -> None:
    """Vertical bands of colour, stepping from one to the next with ordered dithering."""
    bands = len(stops) - 1
    s.fill(stops[-1])                       # so no gap shows where the land dips
    strip = pygame.Surface((4, 1))
    for y in range(bottom):
        pos = y / max(1, bottom - 1) * bands
        i = min(bands - 1, int(pos))
        t = pos - i
        for x in range(4):
            strip.set_at((x, 0), stops[i + 1] if t * 16 > _BAYER[y % 4][x] + 0.5 else stops[i])
        for x in range(0, s.get_width(), 4):
            s.blit(strip, (x, y))


def _ridge(s, color, base: int, rise: int, seed: int, step: int = 24, rim=None) -> list:
    """A range of hills from a seeded walk; returns its crest points."""
    rng = random.Random(seed)
    pts = []
    x, y = -step, base
    while x <= W + step:
        y = max(base - rise, min(base + rise // 3, y + rng.randint(-rise // 3, rise // 3)))
        pts.append((x, y))
        x += rng.randint(step // 2, step)
    pygame.draw.polygon(s, color, pts + [(W + step, H), (-step, H)])
    if rim:
        pygame.draw.lines(s, rim, False, pts, 1)
    return pts


def _tower(s, x, y, w, h, stone, shade, roof, lit_windows=True, seed=0) -> None:
    pygame.draw.rect(s, stone, (x, y, w, h))
    pygame.draw.rect(s, shade, (x + w * 2 // 3, y, w - w * 2 // 3, h))
    for i in range(x - 2, x + w + 2, 6):
        pygame.draw.rect(s, stone, (i, y - 4, 4, 5))
    if roof:
        pygame.draw.polygon(s, roof, [(x - 3, y - 4), (x + w // 2, y - 4 - w), (x + w + 2, y - 4)])
        pygame.draw.line(s, INK, (x + w // 2, y - 4 - w), (x + w // 2, y - 12 - w))
        pygame.draw.polygon(s, P["ember"][2], [(x + w // 2 + 1, y - 12 - w), (x + w // 2 + 9, y - 10 - w),
                                              (x + w // 2 + 1, y - 7 - w)])
    if lit_windows:
        rng = random.Random(seed + x)
        for wy in range(y + 7, y + h - 8, 13):
            for wx in range(x + 4, x + w - 5, 9):
                if rng.random() < 0.45:
                    pygame.draw.rect(s, P["gold"][1], (wx, wy, 2, 4))
                    pygame.draw.rect(s, P["gold"][3], (wx, wy + 4, 2, 1))


def _castle(s, cx: int, base: int, scale: float, stone, shade, roof) -> None:
    def r(dx, dy, w, h, **kw):
        _tower(s, int(cx + dx * scale), int(base - dy * scale), int(w * scale), int(h * scale),
               stone, shade, kw.get("roof", roof), seed=kw.get("seed", 1))
    pygame.draw.rect(s, stone, (int(cx - 70 * scale), int(base - 42 * scale), int(140 * scale), int(60 * scale)))
    for i in range(int(cx - 70 * scale), int(cx + 70 * scale), 8):
        pygame.draw.rect(s, stone, (i, int(base - 42 * scale) - 4, 5, 5))
    r(-84, 70, 22, 90, seed=2)
    r(62, 62, 22, 84, seed=3)
    r(-30, 92, 58, 98, roof=None, seed=4)
    r(-44, 118, 18, 70, seed=5)
    r(24, 108, 18, 62, seed=6)
    r(-8, 140, 20, 60, seed=7)
    gx, gy = int(cx - 10 * scale), int(base - 26 * scale)
    pygame.draw.rect(s, INK, (gx, gy, int(20 * scale), int(44 * scale)))
    pygame.draw.circle(s, INK, (gx + int(10 * scale), gy), int(10 * scale))


def _banner(s, x: int, y: int, w: int, h: int, ramp: str, emblem: str, sway: int = 0) -> None:
    c = P[ramp]
    pygame.draw.rect(s, P["umber"][4], (x - 6, y - 3, w + 12, 4))
    pygame.draw.circle(s, P["gold"][1], (x - 6, y - 1), 3)
    pygame.draw.circle(s, P["gold"][1], (x + w + 6, y - 1), 3)
    for row in range(h):
        off = int(math.sin(row / 17.0 + sway / 14.0) * 2.0 * (row / h))
        tail = 0
        if row > h - w // 2:
            tail = row - (h - w // 2)
        if tail:
            pygame.draw.line(s, c[3], (x + off, y + row), (x + off + w // 2 - tail, y + row))
            pygame.draw.line(s, c[3], (x + off + w // 2 + tail, y + row), (x + off + w - 1, y + row))
        else:
            pygame.draw.line(s, c[3], (x + off, y + row), (x + off + w - 1, y + row))
            for fold in (w // 4, w * 3 // 4):
                s.set_at((max(0, min(s.get_width() - 1, x + off + fold)), y + row), c[4])
                s.set_at((max(0, min(s.get_width() - 1, x + off + fold + 1)), y + row), c[2])
        s.set_at((max(0, min(s.get_width() - 1, x + off)), y + row), P["gold"][2])
        s.set_at((max(0, min(s.get_width() - 1, x + off + w - 1)), y + row), P["gold"][3])
    mx, my = x + w // 2 + int(math.sin((h * 0.4) / 17.0 + sway / 14.0)), y + int(h * 0.4)
    if emblem == "flame":
        pygame.draw.polygon(s, P["gold"][1], [(mx, my - 16), (mx + 8, my - 2), (mx + 5, my + 10),
                                             (mx - 5, my + 10), (mx - 8, my), (mx - 3, my - 5)])
        pygame.draw.polygon(s, P["gold"][0], [(mx + 1, my - 4), (mx + 4, my + 4), (mx, my + 9),
                                             (mx - 3, my + 3)])
    else:  # a wind knot: three curling strokes
        for k, dy in enumerate((-9, 0, 9)):
            pygame.draw.line(s, P["gold"][1], (mx - 11 + k * 2, my + dy), (mx + 5 + k * 2, my + dy), 2)
            pygame.draw.arc(s, P["gold"][1], (mx + k * 2 - 1, my + dy - 6, 12, 8), -0.6, 2.4, 2)


# ─── scenes ───

def _paint_title(s) -> None:
    _sky(s, [P["plum"][4], P["plum"][3], P["plum"][1], P["ember"][2], P["ember"][0], P["gold"][1]], 300)
    pygame.draw.circle(s, P["gold"][1], (250, 268), 38)
    pygame.draw.circle(s, P["gold"][0], (250, 268), 30)
    for y, w in ((206, 90), (222, 150), (238, 70), (176, 60)):
        for x0 in (60, 300, 500):
            pygame.draw.rect(s, P["plum"][2], (x0 + (y % 3) * 20, y, w, 2))
    _ridge(s, P["plum"][3], 300, 66, 7, 38, rim=P["plum"][1])
    _ridge(s, P["plum"][4], 336, 44, 11, 30, rim=P["plum"][3])
    crag = [(420, 450), (452, 372), (486, 344), (520, 312), (640, 314), (668, 352), (700, 368), (720, 450)]
    pygame.draw.polygon(s, P["ink"][7], crag)
    _castle(s, 580, 312, 0.86, P["ink"][6], P["ink"][7], P["plum"][4])
    _ridge(s, P["ink"][7], 402, 30, 23, 22, rim=P["plum"][4])
    rng = random.Random(5)
    for _ in range(26):
        x, y = rng.randint(0, W), rng.randint(420, 445)
        pygame.draw.line(s, P["ink"][6], (x, y), (x + rng.randint(-2, 2), y - rng.randint(5, 11)))


def _paint_camp(s) -> None:
    _sky(s, [P["ink"][7], (32, 30, 60), P["cerulean"][4], (52, 70, 120)], 300)
    rng = random.Random(9)
    for _ in range(150):
        s.set_at((rng.randrange(W), rng.randrange(230)), P["ink"][rng.choice((2, 3, 4, 1))])
    pygame.draw.circle(s, P["ink"][0], (610, 70), 24)
    pygame.draw.circle(s, P["ink"][1], (618, 66), 7)
    pygame.draw.circle(s, P["ink"][1], (602, 80), 5)
    _ridge(s, (30, 34, 66), 290, 60, 31, 44)
    for x in range(-10, W + 20, 17):                       # a wall of pines
        h = 34 + (x * 7) % 41
        base = 330 + (x * 3) % 14
        for k in range(3):
            pygame.draw.polygon(s, (22, 30, 46), [(x - 14 + k * 3, base - k * h // 4),
                                                 (x, base - h // 2 - k * h // 4),
                                                 (x + 14 - k * 3, base - k * h // 4)])
    pygame.draw.rect(s, (26, 34, 44), (0, 326, W, H - 326))
    _ridge(s, (38, 44, 46), 344, 14, 41, 40)
    for x, ramp, size in ((86, "cerulean", 1.0), (520, "umber", 0.85), (634, "cerulean", 0.66)):
        w, h = int(118 * size), int(80 * size)
        top, base = (x + w // 2, 366 - h), 368
        pygame.draw.polygon(s, P[ramp][3], [(x, base), top, (x + w, base)])
        pygame.draw.polygon(s, P[ramp][4], [(x + w // 2, base), top, (x + w, base)])
        pygame.draw.polygon(s, INK, [(x + w // 2 - 11, base), (x + w // 2, base - h // 2), (x + w // 2 + 11, base)])
        pygame.draw.line(s, P["gold"][2], (x, base), top)
        pygame.draw.line(s, P["gold"][4], top, (x + w, base))
        pygame.draw.line(s, P["umber"][4], top, (top[0], top[1] - 12), 2)
        pygame.draw.polygon(s, P["ember"][2], [(top[0] + 1, top[1] - 12), (top[0] + 14, top[1] - 9),
                                              (top[0] + 1, top[1] - 6)])
    for r, a in ((96, 16), (66, 26), (40, 40)):            # firelight on the ground
        glow = pygame.Surface((r * 2, r), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (*P["gold"][3], a), glow.get_rect())
        s.blit(glow, (360 - r, 396 - r // 2))
    for i in range(7):                                     # stones round the fire
        pygame.draw.circle(s, P["slate"][3], (336 + i * 8, 400 + (i % 2) * 2), 5)
    pygame.draw.line(s, P["umber"][3], (340, 398), (382, 388), 5)
    pygame.draw.line(s, P["umber"][4], (340, 388), (382, 398), 5)


def _paint_hall(s) -> None:
    _sky(s, [(24, 20, 38), P["ink"][6], (74, 66, 90)], 320)
    for row, y in enumerate(range(0, 320, 22)):            # ashlar wall
        pygame.draw.line(s, P["ink"][7], (0, y), (W, y))
        for x in range((row % 2) * 24, W, 48):
            pygame.draw.line(s, P["ink"][7], (x, y), (x, y + 22))
    for cx in (150, 360, 570):                             # tall windows
        pygame.draw.rect(s, P["slate"][3], (cx - 34, 70, 68, 170))
        pygame.draw.circle(s, P["slate"][3], (cx, 72), 34)
        pygame.draw.rect(s, P["cerulean"][3], (cx - 28, 74, 56, 160))
        pygame.draw.circle(s, P["cerulean"][3], (cx, 74), 28)
        for k in range(-28, 29, 14):
            pygame.draw.line(s, P["ink"][7], (cx + k, 48), (cx + k, 234), 1)
        for k in range(60, 236, 20):
            pygame.draw.line(s, P["ink"][7], (cx - 28, k), (cx + 28, k), 1)
        beam = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(beam, (*P["gale"][1], 22), [(cx - 26, 100), (cx + 26, 100), (cx + 96, 420),
                                                       (cx - 4, 420)])
        s.blit(beam, (0, 0))
    for x in (40, 236, 450, 646):                          # pillars
        pygame.draw.rect(s, P["slate"][3], (x, 0, 34, 330))
        pygame.draw.rect(s, P["slate"][2], (x + 4, 0, 6, 330))
        pygame.draw.rect(s, P["slate"][4], (x + 24, 0, 10, 330))
        for y in (8, 312):
            pygame.draw.rect(s, P["slate"][2], (x - 6, y, 46, 10))
            pygame.draw.rect(s, P["slate"][4], (x - 6, y + 10, 46, 4))
    _banner(s, 244 + 28, 40, 40, 190, "cerulean", "wind")
    _banner(s, 406, 40, 40, 190, "ember", "flame")
    pygame.draw.rect(s, P["slate"][4], (0, 326, W, H - 326))
    for i in range(-12, 13):                               # flagstones running to the wall
        pygame.draw.line(s, P["ink"][7], (360 + i * 34, 326), (360 + i * 96, H))
    for y in (340, 360, 388, 424):
        pygame.draw.line(s, P["ink"][7], (0, y), (W, y))
    pygame.draw.polygon(s, P["ember"][4], [(326, 326), (394, 326), (478, H), (242, H)])
    pygame.draw.line(s, P["gold"][2], (330, 326), (256, H), 3)
    pygame.draw.line(s, P["gold"][3], (390, 326), (464, H), 3)


def _paint_castle(s) -> None:
    _sky(s, [P["ink"][7], (36, 28, 62), P["plum"][4], P["plum"][3], P["plum"][1]], 320)
    rng = random.Random(3)
    for _ in range(120):
        s.set_at((rng.randrange(W), rng.randrange(180)), P["ink"][rng.choice((2, 3, 4))])
    pygame.draw.circle(s, P["ink"][0], (120, 86), 30)
    pygame.draw.circle(s, (36, 28, 62), (132, 78), 27)
    _ridge(s, P["plum"][4], 318, 56, 51, 46, rim=P["plum"][2])
    pygame.draw.polygon(s, P["ink"][7], [(150, 450), (210, 352), (268, 330), (460, 330), (522, 356), (590, 450)])
    _castle(s, 364, 328, 1.35, P["slate"][4], P["ink"][6], P["plum"][3])
    _ridge(s, P["ink"][7], 410, 24, 61, 26, rim=P["ink"][6])


def _paint_victory(s) -> None:
    _sky(s, [P["cerulean"][3], P["cerulean"][1], P["gale"][1], P["gold"][0], P["gold"][1]], 310)
    for i in range(18):                                    # dawn rays
        a = math.pi + i * math.pi / 17
        ray = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(ray, (*P["gold"][0], 36 if i % 2 else 18),
                            [(360, 330), (360 + math.cos(a - 0.05) * 620, 330 + math.sin(a - 0.05) * 620),
                             (360 + math.cos(a + 0.05) * 620, 330 + math.sin(a + 0.05) * 620)])
        s.blit(ray, (0, 0))
    pygame.draw.circle(s, P["gold"][0], (360, 318), 46)
    _ridge(s, P["jade"][2], 326, 40, 71, 44, rim=P["jade"][0])
    _ridge(s, P["jade"][3], 366, 30, 73, 34, rim=P["jade"][1])
    _ridge(s, P["jade"][4], 408, 20, 79, 28, rim=P["jade"][2])


def _paint_defeat(s) -> None:
    _sky(s, [P["ink"][7], P["ink"][6], P["slate"][3], P["slate"][2]], 320)
    for y, x, w in ((60, 40, 220), (90, 300, 260), (130, 120, 180), (50, 470, 200), (160, 420, 230)):
        pygame.draw.ellipse(s, P["ink"][6], (x, y, w, 30))
        pygame.draw.ellipse(s, P["slate"][4], (x + 10, y - 8, w - 40, 24))
    _ridge(s, P["slate"][4], 330, 40, 81, 40)
    _ridge(s, P["ink"][7], 372, 26, 83, 28, rim=P["ink"][6])
    for x, lean, h in ((150, -26, 92), (196, 14, 70), (512, 30, 104), (548, -10, 60), (610, 22, 78)):
        pygame.draw.line(s, P["umber"][3], (x, 396), (x + lean, 396 - h), 3)
        pygame.draw.polygon(s, P["slate"][1], [(x + lean - 3, 396 - h), (x + lean + lean // 8, 396 - h - 12),
                                              (x + lean + 4, 396 - h)])
    _banner(s, 176, 300, 30, 70, "cerulean", "wind", 20)


_PAINTERS = {"title": _paint_title, "camp": _paint_camp, "hall": _paint_hall, "castle": _paint_castle,
             "victory": _paint_victory, "defeat": _paint_defeat}


def _scene(name: str) -> pygame.Surface:
    key = (name,)
    if key not in _scenes:
        small = pygame.Surface((W, H))
        _PAINTERS[name](small)
        _scenes[key] = small
    return _scenes[key]


# ─── the living layer ───

def _embers(s, t: int, count: int = 46) -> None:
    for i in range(count):
        speed = 0.35 + (i % 5) * 0.13
        y = 440 - ((t * speed + i * 57) % 330)
        x = (i * 97 + t * (0.25 + (i % 3) * 0.12) + math.sin((t + i * 40) / 31.0) * 12) % W
        c = P["gold"][1] if i % 3 else P["ember"][0]
        s.fill(c, (int(x), int(y), 2 if i % 7 == 0 else 1, 1))


def _wind(s, t: int) -> None:
    for i in range(7):
        x = ((t * (2.2 + i * 0.3) + i * 211) % (W + 260)) - 130
        y = 60 + i * 41 + int(math.sin((t + i * 90) / 47.0) * 8)
        pygame.draw.line(s, P["gale"][1], (int(x), y), (int(x) + 34 + i * 4, y))
        pygame.draw.line(s, P["gale"][0], (int(x) + 16, y), (int(x) + 30, y))
        pygame.draw.arc(s, P["gale"][1], (int(x) + 28 + i * 4, y - 8, 14, 9), -1.2, 2.2)


def _flames(s, x: int, y: int, t: int, size: float = 1.0) -> None:
    for i, (color, w, h) in enumerate(((P["ember"][3], 26, 34), (P["ember"][1], 20, 27),
                                       (P["gold"][1], 13, 20), (P["gold"][0], 7, 11))):
        flick = math.sin(t / 5.0 + i * 1.7) * 3 + math.sin(t / 2.7 + i) * 2
        w, h = int(w * size), int((h + flick) * size)
        pygame.draw.polygon(s, color, [(x - w // 2, y), (x - w // 4, y - h // 2), (x + int(flick), y - h),
                                       (x + w // 3, y - h // 2), (x + w // 2, y)])


def draw(screen: pygame.Surface, name: str, tick: int, shade: int = 0) -> None:
    """Paint a named scene over the whole screen, with its moving parts."""
    frame = _scene(name).copy()
    if name == "title":
        _banner(frame, 34, 26, 62, 236, "cerulean", "wind", tick)
        _banner(frame, W - 96, 26, 62, 236, "ember", "flame", tick + 40)
        _wind(frame, tick)
        _embers(frame, tick)
    elif name == "camp":
        _flames(frame, 361, 395, tick)
        for i in range(14):
            y = 392 - ((tick * 0.5 + i * 23) % 120)
            x = 361 + math.sin((tick + i * 33) / 19.0) * (6 + i % 6 * 3)
            frame.fill(P["gold"][1 + i % 3], (int(x), int(y), 1, 1))
    elif name == "hall":
        for x in (57, 253, 467, 663):
            frame.fill(P["umber"][3], (x - 3, 200, 6, 14))
            _flames(frame, x, 202, tick + x, 0.55)
    elif name == "castle":
        for x in (330, 398, 262, 466):
            _flames(frame, x, 322, tick + x, 0.4)
        _wind(frame, tick // 2)
    elif name == "victory":
        _banner(frame, 120, 150, 44, 170, "cerulean", "wind", tick)
        _banner(frame, W - 164, 150, 44, 170, "gold", "flame", tick + 30)
        for i in range(60):
            y = (tick * (0.4 + i % 4 * 0.2) + i * 41) % 420
            x = (i * 71 + math.sin((tick + i * 9) / 23.0) * 14) % W
            frame.fill((P["gold"][1], P["gale"][0], P["ember"][0])[i % 3], (int(x), int(y), 2, 2))
    elif name == "defeat":
        for i in range(120):
            y = (tick * 6 + i * 53) % H
            x = (i * 89 - tick * 2) % W
            pygame.draw.line(frame, P["slate"][1], (x, y), (x - 2, y + 7))
    screen.blit(pygame.transform.scale(frame, screen.get_size()), (0, 0))
    if shade:
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((14, 10, 24, shade))
        screen.blit(veil, (0, 0))


def arena(width: int, height: int) -> pygame.Surface:
    """The ground a duel is fought on, for the battle window."""
    key = ("arena", width, height)
    if key not in _scenes:
        w, h = width // 2, height // 2
        s = pygame.Surface((w, h))
        horizon = h * 2 // 3
        _sky(s, [P["cerulean"][2], P["cerulean"][1], P["gale"][1], P["gale"][0]], horizon)
        rng = random.Random(13)
        for base, color in ((horizon - 18, P["slate"][2]), (horizon - 4, P["jade"][3])):
            pts, x = [(0, h)], 0
            y = base
            while x < w + 30:
                y = max(base - 20, min(base + 6, y + rng.randint(-9, 9)))
                pts.append((x, y))
                x += 22
            pygame.draw.polygon(s, color, pts + [(w + 30, h)])
        pygame.draw.rect(s, P["jade"][2], (0, horizon, w, h - horizon))
        pygame.draw.rect(s, P["jade"][1], (0, horizon, w, 2))
        for _ in range(w * 2):
            x, y = rng.randrange(w), rng.randrange(horizon + 4, h)
            s.fill(rng.choice((P["jade"][1], P["jade"][3], P["jade"][3])), (x, y, 1, rng.choice((1, 2, 3))))
        pygame.draw.ellipse(s, P["umber"][1], (w // 14, horizon + 14, w * 6 // 7, (h - horizon) * 5 // 8))
        for _ in range(w):
            x, y = rng.randrange(w // 10, w * 9 // 10), rng.randrange(horizon + 22, horizon + (h - horizon) * 5 // 8)
            s.fill(rng.choice((P["umber"][0], P["umber"][2])), (x, y, 2, 1))
        _scenes[key] = pygame.transform.scale(s, (width, height))
    return _scenes[key]


# ─── carved lettering ───

def big_title(screen: pygame.Surface, text: str, cx: int, y: int, scale: int = 10) -> int:
    """Gilded letters with a dark rim and a shadow. Returns the y under them."""
    key = ("title", text, scale)
    if key not in _scenes:
        glyphs, _ = PixelFont(12, shadow=False).render(text, (255, 255, 255))
        half = max(1, scale // 2)                 # build at half the final block size
        big = pygame.transform.scale(glyphs, (glyphs.get_width() * half, glyphs.get_height() * half))
        solid = pygame.mask.from_surface(big)
        w, h = big.get_width() + 8, big.get_height() + 10
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        shadow = solid.to_surface(setcolor=(14, 10, 24, 190), unsetcolor=(0, 0, 0, 0))
        out.blit(shadow, (6, 8))
        rim = solid.to_surface(setcolor=(*INK, 255), unsetcolor=(0, 0, 0, 0))
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                out.blit(rim, (3 + dx, 3 + dy))
        cap = 7 * half
        for px in range(big.get_width()):
            for py in range(big.get_height()):
                if solid.get_at((px, py)):
                    t = min(1.0, py / cap)
                    color = (P["gold"][0] if t < 0.24 else P["gold"][1] if t < 0.56
                             else P["gold"][2] if t < 0.82 else P["gold"][3])
                    if py and not solid.get_at((px, py - 1)):
                        color = (255, 255, 255)
                    elif py + 1 < big.get_height() and not solid.get_at((px, py + 1)):
                        color = P["gold"][4]
                    out.set_at((px + 3, py + 3), color)
        _scenes[key] = pygame.transform.scale(out, (w * 2, h * 2))
    img = _scenes[key]
    screen.blit(img, (cx - img.get_width() // 2, y))
    return y + img.get_height()
