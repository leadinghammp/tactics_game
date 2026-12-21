#!/usr/bin/env python3
"""battle_styles.py - a different body mechanic per weapon type (principles from the 2026-11-18 references, not copies):

  spear  (Brisa)   CHARGE: low wide stance, deep coil, long driving lunge with the rear leg extended, two quick jabs, dust + speed lines.
  axe    (Ragnar)  SLAM: deep crouch and lean-back, jump, overhead fall, heavy landing with a ground burst, long hold, slow recovery.
  staff  (Soraya)  HOVER CAST: rises off the ground, legs trailing, robe billows, charge ring around the orb, thrust and release a bolt.
  dagger (Tobias)  DASH: very low prowl, dash with a blur, crossing double slash, hop-spin away.
  bow    (Pip)     PLANTED SHOT: wide stance, raise, draw, hold, release with recoil, arrow in flight.

Every character has its own pose list, frame count, timing and effects; nothing is borrowed from another character's legs or lean.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle_rig as br                      # noqa: E402

THIGH, SHIN = 11, 11


def plant(x, lean, ln, lf, lift=0.0, **kw):
    """Pose whose lowest foot touches the ground (y=60) unless lifted: the root height follows from the leg angles."""
    off = max(THIGH * math.sin(math.radians(ln[0])) + SHIN * math.sin(math.radians(ln[1])),
              THIGH * math.sin(math.radians(lf[0])) + SHIN * math.sin(math.radians(lf[1])))
    return br.P(root=(x, 60 - off - lift), lean=lean, ln=ln, lf=lf, **kw)


# ------------------------------------------------------------------------------------------------------------ BRISA: spear charge
S = dict(grip2=True)
BRISA = [
    plant(10, 8, (118, 92), (62, 96), sw=(62, 38), blade=-22, cape=(-10, 3), **S),                                  # 1 low ready, spear levelled
    plant(10, 13, (122, 100), (58, 106), sw=(70, 60), blade=-14, cape=(-11, 3), head=3, **S),                       # 2 sink into the stance
    plant(10, 4, (126, 104), (56, 112), sw=(104, 132), blade=-5, cape=(-13, 4), head=-2, **S),                      # 3 coil: hand to the hip, spear back
    plant(11, 20, (140, 118), (48, 100), lift=0.5, sw=(100, 125), blade=-6, cape=(-15, 5), head=4, **S),         # 4 drive off the rear leg
    plant(12.5, 30, (150, 132), (42, 84), lift=3, sw=(80, 95), blade=-5, cape=(-17, 6), head=5, **S),             # 5 airborne glide, body flat behind the spear
    plant(14.5, 34, (156, 140), (40, 96), sw=(24, 8), blade=-4, cape=(-18, 7), head=6, **S),                       # 6 lunge lands, spear thrust out
    plant(15, 36, (158, 142), (38, 98), sw=(14, 2), blade=-3, cape=(-18, 8), head=7, **S),                         # 7 impact, rear leg fully extended
    plant(14.5, 33, (156, 140), (40, 96), sw=(30, 14), blade=-5, cape=(-17, 7), head=6, **S),                      # 8 spear pulls back
    plant(15, 35, (157, 141), (39, 97), sw=(16, 4), blade=-4, cape=(-18, 8), head=7, **S),                         # 9 second jab
    plant(13.5, 26, (150, 128), (46, 100), sw=(48, 30), blade=-10, cape=(-15, 6), **S),                            # 10 retract
    plant(11, 18, (138, 112), (58, 98), sw=(56, 34), blade=-16, cape=(-13, 4), **S),                               # 11 step back
    plant(9, 11, (124, 100), (60, 98), sw=(60, 36), blade=-20, cape=(-11, 3), **S),                                # 12 settle
]
BRISA_MS = [150, 100, 150, 70, 60, 45, 140, 70, 60, 90, 100, 120]

# ------------------------------------------------------------------------------------------------------------ RAGNAR: axe slam
RAGNAR = [
    plant(18, 4, (112, 96), (68, 92), sw=(75, 25), sh=(75, 40), blade=-62, cape=(-9, 3)),                          # 1 stands, axe on the shoulder
    plant(17, -8, (128, 104), (62, 110), sw=(-62, -8), sh=(100, 70), blade=-72, cape=(-12, 3), head=-4),       # 2 sink and lean back, axe up behind
    plant(16, -16, (136, 112), (58, 118), sw=(-56, 2), sh=(112, 80), blade=-78, cape=(-14, 4), head=-6),      # 3 coil to the deepest crouch
    plant(16, -6, (130, 100), (60, 96), lift=5, sw=(-82, -45), sh=(70, 30), blade=-95, cape=(-8, -2), head=-2),   # 4 jump, legs tucked
    plant(17, 6, (100, 120), (80, 125), lift=6, sw=(-68, -35), sh=(60, 20), blade=-75, cape=(-4, -5), head=2),    # 5 apex, axe overhead
    plant(19, 20, (98, 108), (74, 108), lift=2.5, sw=(-30, -8), sh=(65, 40), blade=-28, cape=(-12, 4), head=5),   # 6 falls, axe coming down
    plant(21, 34, (112, 124), (50, 112), sw=(28, 52), sh=(55, 50), blade=35, cape=(-16, 6), head=8),             # 7 SLAM: deep landing, axe low front
    plant(21, 36, (114, 126), (48, 114), sw=(32, 58), sh=(52, 50), blade=40, cape=(-17, 7), head=9),             # 8 hold, shaking
    plant(21, 35, (113, 125), (49, 113), sw=(30, 56), sh=(53, 52), blade=38, cape=(-16, 7), head=8),             # 9 hold
    plant(20, 28, (110, 118), (56, 108), sw=(38, 48), sh=(58, 48), blade=18, cape=(-15, 6)),                      # 10 strain to lift
    plant(19, 18, (108, 108), (62, 102), sw=(46, 36), blade=-10, sh=(66, 44), cape=(-13, 5)),                    # 11 haul the axe up
    plant(18, 9, (112, 98), (68, 94), sw=(66, 30), sh=(72, 42), blade=-45, cape=(-10, 3)),                       # 12 straighten
]
RAGNAR_MS = [140, 130, 160, 70, 90, 60, 45, 170, 120, 110, 110, 130]

# ------------------------------------------------------------------------------------------------------------ SORAYA: hover cast
SORAYA = [
    plant(18, 0, (98, 90), (82, 92), sw=(72, 28), sh=(78, 42), blade=-84, cape=(-8, 3)),                            # 1 calm, staff upright
    plant(18, -2, (96, 100), (84, 104), lift=1.5, sw=(66, 22), sh=(76, 36), blade=-86, cape=(-9, 2)),              # 2 rises
    plant(18, -4, (110, 128), (100, 124), lift=3.5, sw=(46, -6), sh=(40, -4), blade=-92, cape=(-5, -2), head=-2), # 3 floats, legs trail
    plant(18, -6, (114, 132), (104, 128), lift=5, sw=(-14, -58), sh=(-22, -62), blade=-78, cape=(-3, -5), head=-4),  # 4 staff overhead, both hands
    plant(18, -6, (114, 132), (104, 128), lift=5, sw=(-12, -56), sh=(-20, -60), blade=-76, cape=(-2, -6), head=-4),  # 5 charge hold, ring forms
    plant(18, 10, (108, 120), (98, 118), lift=4.5, sw=(-12, -38), sh=(-20, -44), blade=-58, cape=(-8, -2), head=2),  # 6 leans in, staff tilts
    plant(18, 20, (112, 126), (100, 120), lift=4, sw=(6, -10), sh=(0, -14), blade=-16, cape=(-12, 0), head=6),     # 7 CAST: staff thrust forward
    plant(17, 14, (116, 130), (104, 124), lift=4, sw=(8, -2), sh=(-4, -10), blade=-8, cape=(-14, 2), head=4),      # 8 release: bolt leaves, recoil
    plant(16, 6, (112, 124), (100, 118), lift=3.5, sw=(26, 8), sh=(30, 6), blade=-30, cape=(-10, 0)),              # 9 bolt in flight
    plant(17, 2, (104, 104), (92, 102), lift=2, sw=(60, 24), sh=(70, 34), blade=-70, cape=(-8, 2)),               # 10 drifts down
    plant(18, 0, (100, 94), (86, 98), lift=0.5, sw=(70, 26), sh=(76, 40), blade=-82, cape=(-8, 3)),               # 11 lands softly
]
SORAYA_MS = [160, 90, 90, 100, 150, 90, 60, 90, 110, 100, 130]

# ------------------------------------------------------------------------------------------------------------ TOBIAS: dagger dash
TOBIAS = [
    plant(16, 24, (72, 108), (60, 104), sw=(40, 60), sh=(70, 50), blade=20, head=6, cape=(-10, 3)),                   # 1 low prowl, dagger low in front
    plant(15, 30, (70, 112), (62, 110), sw=(110, 140), sh=(60, 40), blade=170, head=8, cape=(-12, 4)),               # 2 coil: dagger hand drawn back
    plant(16, 36, (145, 120), (46, 100), lift=1, sw=(120, 150), sh=(50, 30), blade=175, head=8, cape=(-16, 5)),      # 3 push off
    plant(21, 40, (160, 150), (35, 90), lift=3.5, sw=(100, 140), sh=(40, 20), blade=170, head=9, cape=(-20, 6)),     # 4 flat dash, body horizontal
    plant(26, 26, (130, 110), (48, 104), lift=0.5, sw=(45, 40), sh=(60, 30), blade=-5, head=6, cape=(-16, 5)),       # 5 lands, first cut starts low
    plant(26, 22, (128, 108), (50, 104), sw=(-10, -40), sh=(70, 40), blade=-60, head=4, cape=(-14, 4)),              # 6 cut rises across the body
    plant(25, 18, (124, 106), (52, 102), sw=(5, 30), sh=(75, 45), blade=50, head=4, cape=(-12, 4)),                  # 7 reverse cut comes down
    plant(24, 26, (124, 110), (54, 106), sw=(40, 60), sh=(70, 50), blade=80, head=6, cape=(-12, 4)),                 # 8 finishes low
    plant(20, -22, (45, 130), (35, 120), lift=6, sw=(70, 20), sh=(100, 60), blade=-40, head=-10, cape=(-3, -7)),     # 9 tucked hop away
    plant(17, 10, (80, 108), (62, 104), lift=0.5, sw=(60, 45), sh=(80, 55), blade=10, head=2, cape=(-10, 3)),        # 10 lands
    plant(16, 20, (72, 108), (60, 104), sw=(45, 55), sh=(72, 50), blade=18, head=5, cape=(-10, 3)),                  # 11 settles back to the prowl
]
TOBIAS_MS = [160, 110, 70, 50, 50, 45, 45, 100, 80, 90, 110]

# ------------------------------------------------------------------------------------------------------------ PIP: planted shot
PIP = [
    plant(18, 0, (112, 92), (68, 90), sw=(50, 35), sh=(75, 45), blade=25, cape=(-8, 3)),                              # 1 relaxed, bow low
    plant(18, -2, (116, 92), (66, 90), sw=(12, 6), sh=(70, 40), blade=4, nock=3, cape=(-9, 3)),                       # 2 bow rises, hand reaches the string
    plant(18, -3, (118, 92), (64, 90), sw=(5, 0), sh=(70, 40), blade=0, nock=5, head=2, cape=(-9, 3)),                # 3 nock the arrow
    plant(18, -4, (118, 92), (64, 90), sw=(5, 0), sh=(70, 40), blade=0, nock=8, head=2, cape=(-10, 3)),               # 4 draw
    plant(18, -6, (120, 92), (62, 90), sw=(4, -1), sh=(70, 40), blade=-1, nock=11, head=3, cape=(-11, 3)),            # 5 full draw
    plant(18, -6, (120, 92), (62, 90), sw=(4, -2), sh=(70, 40), blade=-2, nock=11, head=3, cape=(-11, 3)),            # 6 hold, steady
    plant(18, -5, (120, 92), (62, 90), sw=(5, 0), sh=(135, 100), blade=0, head=2, cape=(-12, 4)),                     # 7 release: string snaps, hand flies back
    plant(18, -9, (122, 94), (62, 92), sw=(10, 4), sh=(145, 110), blade=4, head=0, cape=(-14, 5)),                    # 8 recoil, arrow in flight
    plant(18, -4, (118, 92), (66, 90), sw=(28, 18), sh=(120, 80), blade=14, cape=(-10, 3)),                           # 9 bow lowers
    plant(18, -1, (114, 92), (68, 90), sw=(44, 30), sh=(90, 60), blade=22, cape=(-8, 3)),                             # 10 settles
]
PIP_MS = [160, 100, 90, 110, 130, 220, 50, 120, 110, 120]

SEQ = {
    "tobias": (TOBIAS, TOBIAS_MS),
    "pip": (PIP, PIP_MS),

    "brisa": (BRISA, BRISA_MS),
    "ragnar": (RAGNAR, RAGNAR_MS),
    "soraya": (SORAYA, SORAYA_MS),
}

# ------------------------------------------------------------------------------------------------------------ pixel effects
WHITE, PALE, DUST, DUST2 = (245, 248, 255), (200, 215, 235), (200, 186, 160), (160, 146, 126)
GLOW, CORE, GLOW2 = (110, 190, 255), (228, 248, 255), (70, 130, 230)


def put(o, x, y, col):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < 64 and 0 <= y < 64 and o[y, x, 3] == 0:
        o[y, x, :3] = col
        o[y, x, 3] = 255


def disc(o, x, y, r, col):
    for yy in range(int(y - r) - 1, int(y + r) + 2):
        for xx in range(int(x - r) - 1, int(x + r) + 2):
            if math.hypot(xx - x, yy - y) <= r:
                put(o, xx, yy, col)


def dust(o, x, y, n=3, spread=5, up=3, seed=0):
    rng = np.random.default_rng(seed)
    for k in range(n):
        dx = rng.uniform(-spread, spread)
        dy = -rng.uniform(0.5, up)
        disc(o, x + dx, y + dy, rng.choice([1.0, 1.4, 1.8]), DUST if k % 2 == 0 else DUST2)


def speed(o, y0, y1, x_from, length, n=4, seed=0):
    n = n + 3
    rng = np.random.default_rng(seed)
    for k in range(n):
        y = rng.uniform(y0, y1)
        ln = rng.uniform(length * 0.5, length)
        for t in range(int(ln)):
            put(o, x_from - t, y, PALE if t % 2 == 0 else WHITE)


def burst(o, x, y, r=9):
    """Ground burst: radial spikes along the floor line plus a pale dust ring."""
    for ang in (-170, -150, -125, -100, -80, -55, -30, -10):
        a = math.radians(ang)
        for t in range(2, r):
            put(o, x + math.cos(a) * t * 1.15, y + math.sin(a) * t * 0.9, WHITE if t < r - 3 else PALE)
    disc(o, x - 6, y - 1, 1.6, DUST)
    disc(o, x + 7, y - 1, 1.6, DUST)


def ring(o, x, y, r, col=GLOW, dots=16, phase=0.0):
    for k in range(dots):
        a = 2 * math.pi * k / dots + phase
        put(o, x + math.cos(a) * r, y + math.sin(a) * r * 0.8, col if k % 2 == 0 else CORE)


def orb(o, x, y, r):
    disc(o, x, y, r, GLOW2)
    disc(o, x, y, r * 0.7, GLOW)
    disc(o, x, y, r * 0.35, CORE)


def bolt(o, x, y, length=40):
    for t in range(int(length)):
        w = 1 + (1 if t < length * 0.3 else 0)
        for dy in range(w):
            put(o, x + t, y + dy - (w - 1) // 2 + (1 if t % 5 == 2 else 0), CORE if t % 3 else GLOW)
    disc(o, x + 2, y, 2.4, GLOW)


STRING = (235, 235, 225)


def line_px(o, a, b, col):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2) + 1
    for t in range(n + 1):
        put(o, a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, col)


def tri_px(o, pts, col):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 2):
        for xx in range(int(min(xs)), int(max(xs)) + 2):
            (x1, y1), (x2, y2), (x3, y3) = pts
            d = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
            if abs(d) < 1e-6:
                continue
            a = ((y2 - y3) * (xx - x3) + (x3 - x2) * (yy - y3)) / d
            b = ((y3 - y1) * (xx - x3) + (x1 - x3) * (yy - y3)) / d
            if a >= -0.1 and b >= -0.1 and 1 - a - b >= -0.1:
                put(o, xx, yy, col)


def arrow_px(o, x, y):
    line_px(o, (x - 14, y), (x, y), (150, 105, 62))
    tri_px(o, [(x, y + 1.3), (x + 4, y), (x, y - 1.3)], (225, 230, 240))
    line_px(o, (x - 14, y - 1), (x - 12, y), WHITE)


def feet(look, pose):
    j = br.joints(look, pose)
    return j["ln"][2], j["lf"][2], j


def tip_of(look, pose, dist):
    j = br.joints(look, pose)
    h = j["sw"][2]
    a = math.radians(pose["blade"])
    return h[0] + math.cos(a) * dist, h[1] + math.sin(a) * dist


def effects(ch, look, poses, frames, tip_dist):
    """Per-character effects over the finished frames (empty pixels only)."""
    n = len(poses)
    for i, o in enumerate(frames):
        an, af, j = feet(look, poses[i])
        tx, ty = tip_of(look, poses[i], tip_dist)
        if ch == "brisa":
            if i in (3, 4):                       # the drive and the glide: dust kicks up behind, speed lines
                dust(o, an[0] - 3, 60, n=3, spread=4, seed=i)
                speed(o, 26, 50, 8 if i == 3 else 10, 8, n=3, seed=i)
            if i in (5, 6, 8):                    # the lunge lands: dust, streak lines trailing the thrust
                dust(o, an[0] - 2, 60, n=4, spread=5, seed=i)
                speed(o, 30, 46, 22, 14, n=4, seed=i + 3)
            if i in (5, 6, 8):                    # a thin ring where the spear head meets
                for k in range(8):
                    a = math.radians(-70 + k * 20)
                    put(o, tx + 2 + math.cos(a) * 3, ty + math.sin(a) * 3, WHITE)
        if ch == "ragnar":
            if i in (3, 5):
                dust(o, an[0], 60, n=3, spread=5, seed=i)
            if i == 6:
                burst(o, min(tx + 2, 58), 60, r=11)
                dust(o, an[0] - 4, 60, n=4, spread=6, seed=i)
            if i in (7, 8):
                burst(o, min(tx + 2, 58), 60, r=8 if i == 7 else 6)
        if ch == "soraya":
            if i in (3, 4, 5):
                ring(o, tx, ty, 6 + (i - 3) * 1.5, phase=i * 0.4)
                orb(o, tx, ty, 3.6 + (i - 3) * 0.6)
            if i == 6:
                orb(o, tx, ty, 5.2)
                ring(o, tx, ty, 8, GLOW2, 20)
            if i == 7:
                orb(o, tx, ty, 4)
                bolt(o, tx + 3, ty, 62 - tx)
            if i == 8:
                bolt(o, min(tx + 14, 50), ty - 1, 14)
                for k in range(6):
                    put(o, tx + 3 + k * 2, ty - 3 + (k % 3), CORE)
            if i in (1, 2, 9, 10):                # small orb glow while idle
                disc(o, tx, ty, 3.6, GLOW)
                disc(o, tx, ty, 1.8, CORE)
        if ch == "tobias":
            import puppet_build as pb
            if i in (3, 4):
                speed(o, 22, 52, an[0] if i == 4 else 14, 18, n=5, seed=i)
                dust(o, an[0] - 4, 60, n=3, spread=5, seed=i)
            if i == 5:
                dust(o, an[0], 60, n=3, spread=5, seed=i)
            if i in (5, 6, 7):
                pts = []
                for k in range(11):
                    ps = br.blend(poses[i - 1], poses[i], k / 10)
                    pts.append(tip_of(look, ps, tip_dist + 2))
                pb.add_trail(o, pts, WHITE, PALE)
        if ch == "pip":
            j = br.joints(look, poses[i])
            hx, hy = j["sw"][2]
            if i in (1, 2, 3, 4, 5):                       # string and nocked arrow follow the drawing hand
                for shp in br.weapon_shapes(look, poses[i], j["sw"][2], j["sh"][2]):
                    if str(shp[-1]).startswith("x_"):
                        if shp[0] == "cap":
                            line_px(o, shp[1], shp[2], STRING if shp[4] == "x_string" else (150, 105, 62))
                        else:
                            tri_px(o, shp[1], (225, 230, 240))
            elif i == 6:                                   # released: slack string, arrow leaves
                line_px(o, (hx - 2.5, hy - 10), (hx - 2.5, hy + 10), STRING)
                arrow_px(o, hx + 8, hy)
                speed(o, hy - 1, hy + 2, hx + 4, 8, n=2, seed=i)
            elif i == 7:
                line_px(o, (hx - 2.5, hy - 10), (hx - 2.5, hy + 10), STRING)
                arrow_px(o, hx + 28, hy)
                speed(o, hy - 2, hy + 3, hx + 24, 14, n=3, seed=i)
            elif i == 8:
                line_px(o, (hx - 2.5, hy - 10), (hx - 2.5, hy + 10), STRING)
                arrow_px(o, min(hx + 46, 58), hy)
    for o in frames:                            # no stray single pixels (8-connected), effects included
        a = o[..., 3] > 0
        p = np.pad(a, 1)
        nb = sum(p[1 + dy:1 + dy + 64, 1 + dx:1 + dx + 64].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        o[a & (nb == 0), 3] = 0
    return frames
