#!/usr/bin/env python3
"""cast_moves.py - per-character attacks for cast_attack.py (12 frames each, 45-degree view, each with its own body mechanic).

Each entry: keys = [(planar pose, (yaw, twist, hturn, depth))], ms = per-frame hold, strike = frames that should get the largest weapon-tip step,
effects(pup, poses, frames, fx). Joint limits as in the rig: shin angle >= thigh angle, forearm angle <= upper-arm angle + 3.
"""
import math

import battle3d as b3
import battle_styles as bs


def plant(*a, gap=8, squash=0.0, elbow_up=False, **kw):
    p = bs.plant(*a, **kw)
    p["elbow_up"] = elbow_up
    p["gap"] = gap
    p["squash"] = squash
    return p


G2 = dict(grip2=True)


def _tip(pup, pose):
    import cast_attack as ca
    return ca.tip(pup, pose)


# ================================================================================================ BRISA: spear lunge (knight, linear power)
BRISA_KEYS = [
    # KNIGHT silhouette: upright torso, spear at SHOULDER height angled down at the target, rear leg locked straight
    # 0 high guard: square stance, rear hand at the shoulder, point low toward the foe
    (plant(14, 6, (128, 130), (58, 100), sw=(104, -52), blade=10, gap=10, **G2), (50, 0, -6, 0.0)),
    # 1 draw: the spear pulled straight back at the same height, chest turns away, weight on the rear leg
    (plant(12, -4, (122, 128), (64, 104), sw=(156, -34), blade=8, gap=10, **G2), (56, -24, -10, 0.0)),
    # 2 drive: the rear leg straightens and pushes, the body moves forward as a block, spear still cocked
    (plant(16, 10, (136, 136), (50, 102), lift=0.5, sw=(166, -24), blade=8, gap=10, **G2), (52, -14, -8, 0.0)),
    # 3 THRUST: long lunge, rear leg dead straight, the spear punched out at shoulder height (fastest step)
    (plant(22, 17, (150, 150), (28, 98), sw=(14, -4), blade=10, gap=10, **G2), (42, 20, 0, 0.0)),
    # 4 impact: full extension, held, torso still upright
    (plant(23, 19, (152, 152), (24, 96), sw=(4, -2), blade=10, gap=10, **G2), (40, 26, 2, 0.0)),
    # 5 recoil: the spear snaps back to the shoulder, the lunge holds
    (plant(22, 15, (150, 150), (28, 98), sw=(116, -50), blade=10, gap=10, **G2), (44, 8, 0, 0.0)),
    # 6 second jab (fast)
    (plant(23, 18, (152, 152), (25, 97), sw=(6, -2), blade=12, gap=10, **G2), (40, 26, 2, 0.0)),
    # 7 second impact, held
    (plant(23, 19, (152, 152), (24, 96), sw=(4, -2), blade=12, gap=10, **G2), (40, 27, 2, 0.0)),
    # 8 retract: spear back to the shoulder, rear foot draws in
    (plant(19, 12, (140, 140), (40, 100), sw=(110, -52), blade=10, gap=10, **G2), (44, 8, -2, 0.0)),
    # 9 step back
    (plant(16, 8, (132, 134), (52, 100), sw=(106, -52), blade=10, gap=10, **G2), (48, 2, -4, 0.0)),
    # 10 settle into the guard
    (plant(14, 7, (128, 130), (58, 100), sw=(104, -52), blade=10, gap=10, **G2), (50, 0, -6, 0.0)),
    # 11 guard, breathing out
    (plant(14, 6, (128, 130), (58, 100), sw=(104, -51), blade=10, gap=10, **G2), (50, 0, -6, 0.0)),
]
BRISA_MS = [160, 150, 70, 50, 140, 70, 45, 120, 80, 90, 110, 120]


def brisa_fx(pup, poses, frames, fx):
    for i, o in enumerate(frames):
        (tx, ty), J = _tip(pup, poses[i])
        an, af = J["ln_ankle"], J["lf_ankle"]
        if i == 2:
            fx.kick(o, an[0] * pup.scale + 32 * (1 - pup.scale) - 2, n=3, size=0.9, seed=i)
        if i == 3:
            fx.kick(o, af[0] * pup.scale + 32 * (1 - pup.scale) + 1, n=3, size=1.0, seed=i)
        if i == 4:
            fx.spark(o, tx - 1, ty, r=3.4, over=True)
        if i == 7:
            fx.spark(o, tx - 1, ty, r=2.8, over=True)


# ================================================================================================ SORAYA: levitating staff cast (sorceress, gathers then releases)
SORAYA_KEYS = [
    # SORCERESS silhouette: a vertical pillar, legs together, staff upright; the FREE ARM makes the gesture and casts from the palm
    # 0 calm: staff upright, free hand loose at the side
    (plant(18, -6, (96, 94), (88, 92), sw=(100, 64), sh=(24, -24), blade=-124), (45, 0, -4, 0.0)),
    # 1 gather: sinks, the free arm sweeps out low and back, palm open
    (plant(17, -8, (102, 108), (84, 102), sw=(100, 64), sh=(110, 90), blade=-124), (48, -10, -6, 0.0)),
    # 2 rise: leaves the ground, legs together, the free arm sweeps up behind
    (plant(18, -6, (100, 106), (94, 102), lift=1.3, sw=(96, 60), sh=(-10, -50), blade=-118), (47, -8, -6, 0.0)),
    # 3 high: floating, toes pointed down, the free hand straight overhead, head back
    (plant(18, -8, (98, 100), (94, 98), lift=2.0, sw=(98, 62), sh=(-24, -64), blade=-116, head=-3), (46, -6, -4, 0.0)),
    # 4 charge hold: power gathers in the raised palm
    (plant(18, -9, (98, 100), (94, 98), lift=2.2, sw=(98, 62), sh=(-16, -56), blade=-116, head=-3), (46, -6, -4, 0.0)),
    # 5 arch back: the raised arm and the staff tip back, the body bows like a drawn bow
    (plant(17, -14, (100, 104), (96, 102), lift=2.1, sw=(100, 64), sh=(-22, -62), blade=-114, head=-4), (50, -12, -6, 0.0)),
    # 6 CAST: the free arm whips forward, palm at the target, the body snaps forward, staff counter-tilts
    (plant(19, 16, (106, 112), (98, 108), lift=2.0, sw=(100, 64), sh=(-4, -8), blade=-122, head=4), (40, 18, 4, 0.0)),
    # 7 release: palm held out, the bolt leaves
    (plant(19, 12, (104, 110), (98, 106), lift=2.0, sw=(98, 62), sh=(0, -4), blade=-120, head=3), (41, 14, 2, 0.0)),
    # 8 bolt in flight, the arm begins to lower
    (plant(18, 6, (102, 106), (96, 104), lift=1.8, sw=(98, 60), sh=(30, 6), blade=-118), (43, 8, 0, 0.0)),
    # 9 descends
    (plant(18, 2, (100, 100), (92, 100), lift=1.0, sw=(96, 58), sh=(64, 30), blade=-116), (44, 2, -2, 0.0)),
    # 10 lands softly, knees give
    (plant(18, -2, (102, 110), (84, 104), lift=0.0, sw=(98, 62), sh=(40, 0), blade=-120), (45, 0, -4, 0.0)),
    # 11 calm
    (plant(18, -6, (96, 94), (88, 92), sw=(100, 64), sh=(24, -24), blade=-124), (45, 0, -4, 0.0)),
]
SORAYA_MS = [160, 110, 90, 100, 150, 120, 50, 90, 100, 100, 110, 130]


def soraya_fx(pup, poses, frames, fx):
    """The magic lives in the FREE PALM: motes gather to it, a ring charges round it, the bolt leaves it."""
    import cast_attack as ca
    glow, core = pup.look.glow, tuple(min(255, v * 0.35 + 170) for v in pup.look.glow)
    rim = glow                                           # a darker rim snaps to grey in this palette
    for i, o in enumerate(frames):
        (tx, ty), J = _tip(pup, poses[i])
        px, py = ca.to_cell(pup, J["sh_hand"])
        if i in (2, 3):                                  # motes drawn toward the raised palm
            for k, (dx, dy) in enumerate(((-6, 5), (6, 4), (-4, -6)) if i == 2 else ((-4, 3), (4, 3), (-2, -4))):
                fx.disc(o, px + dx, py + dy, 1.0, glow if k % 2 else core)
        if i in (3, 4, 5):                               # charge: a glowing ball in the palm, ring around it
            fx.disc(o, px, py - 1.5, 2.4 if i < 5 else 2.8, glow, over=True)
            fx.disc(o, px, py - 1.5, 1.2, core, over=True)
        if i in (4, 5):
            r = 4.4 if i == 4 else 3.8
            for a0 in (20, 110, 200, 290):
                q = [(px + r * math.cos(math.radians(a0 + t)), py - 1.5 + r * math.sin(math.radians(a0 + t))) for t in (0, 25, 50)]
                fx.bar(o, q[0], q[1], 1.4, glow)
                fx.bar(o, q[1], q[2], 1.4, glow)
        if i == 6:                                       # bolt bursting from the palm
            fx.disc(o, px + 3.5, py, 3.0, rim)
            fx.disc(o, px + 3.5, py, 2.2, glow)
            fx.disc(o, px + 4.0, py, 1.2, core)
        if i in (7, 8):                                  # bolt in flight with a tapering tail
            bx = min(px + (11 if i == 7 else 20), 58.5)
            fx.bar(o, (bx - 9, py), (bx, py), 2.0, rim)
            fx.bar(o, (bx - 5, py), (bx, py), 2.6, glow)
            fx.disc(o, bx, py, 2.6, glow)
            fx.disc(o, bx + 0.5, py, 1.3, core)
        if i == 9:                                       # burst at the target
            fx.spark(o, 57.5, py, r=4.0, rgb=core, rim=glow)
        if i == 10:
            fx.kick(o, (J["ln_ankle"][0] + J["lf_ankle"][0]) / 2 * pup.scale + 32 * (1 - pup.scale), n=2, size=0.7, seed=i)


# ================================================================================================ TOBIAS: dagger dash (rogue, low and quick)
TOBIAS_KEYS = [
    # ROGUE silhouette: very low and hunched, legs splayed and deeply bent, REVERSE-GRIP dagger, free hand always forward
    # 0 low prowl: blade down along the forearm, free hand out front
    (plant(16, 42, (134, 168), (16, 108), sw=(88, 54), sh=(24, -12), blade=118, head=6), (46, 6, -4, 0.0)),
    # 1 coil: sinks even lower, dagger fist cocked back at the hip
    (plant(15, 40, (130, 166), (20, 110), sw=(124, 100), sh=(24, -10), blade=150), (52, -14, -8, 0.0)),
    # 2 push off the back foot
    (plant(17, 44, (148, 166), (40, 102), lift=1, sw=(120, 96), sh=(14, -10), blade=154), (48, -10, -6, 0.0)),
    # 3 flat dash, legs split, body near horizontal
    (plant(22, 50, (160, 172), (30, 96), lift=3.5, sw=(110, 92), sh=(0, -8), blade=160), (44, -4, -4, 0.0)),
    # 4 lands low; reverse-grip slash: the fist leads forward-high, the blade trails
    (plant(26, 36, (132, 162), (28, 104), lift=0.5, sw=(16, -30), sh=(70, 40), blade=-160), (38, 22, 2, 0.0)),
    # 5 backhand slash down across, still low
    (plant(26, 34, (130, 160), (30, 104), sw=(64, 40), sh=(20, -10), blade=96), (40, 12, 0, 0.0)),
    # 6 the fist goes high for the hammer stab, the body rises a little
    (plant(25, 24, (124, 150), (36, 104), sw=(-6, -44), sh=(30, -4), blade=96), (42, 6, -2, 0.0)),
    # 7 HAMMER STAB: drives the point down into the target, crouching into it (the finisher)
    (plant(27, 40, (134, 164), (24, 106), sw=(36, 6), sh=(40, 0), blade=84), (38, 24, 2, 0.0)),
    # 8 hold, buried
    (plant(27, 41, (134, 164), (24, 106), sw=(38, 8), sh=(40, 2), blade=86), (38, 24, 2, 0.0)),
    # 9 low back-hop away, knees tucked
    (plant(21, 10, (70, 140), (40, 130), lift=5, sw=(84, 50), sh=(20, -12), blade=120), (50, -4, -6, 0.0)),
    # 10 lands in a crouch
    (plant(17, 38, (130, 164), (22, 108), lift=0.3, sw=(86, 52), sh=(26, -10), blade=118, head=5), (46, 4, -4, 0.0)),
    # 11 back to the prowl
    (plant(16, 42, (134, 168), (16, 108), sw=(88, 54), sh=(24, -12), blade=118, head=6), (46, 6, -4, 0.0)),
]
TOBIAS_MS = [150, 120, 60, 50, 45, 45, 50, 60, 140, 90, 100, 120]


def tobias_fx(pup, poses, frames, fx):
    for i, o in enumerate(frames):
        (tx, ty), J = _tip(pup, poses[i])
        fx_x = lambda p: p[0] * pup.scale + 32 * (1 - pup.scale)
        if i in (5, 7):                                  # steel smear on the backhand and the hammer stab
            import cast_attack as ca
            ca.crescent(pup, o, poses[i - 1], poses[i], pup.look.wlen, pup.look.wlen - 2.0)
        if i == 4:
            fx.kick(o, fx_x(J["lf_ankle"]) + 1, n=2, size=0.8, seed=i)
        if i == 8:
            fx.spark(o, tx + 1, ty, r=3.0)
        if i == 10:
            fx.kick(o, fx_x(J["lf_ankle"]), n=2, size=0.7, seed=i)


# ================================================================================================ PIP: longbow shot (archer, stillness then snap)
PIP_KEYS = [
    # ARCHER silhouette: side-on and upright, bow arm locked straight, draw elbow HIGH, hand thrown straight back on release
    # 0 relaxed, bow upright at the hip
    (plant(18, 0, (108, 96), (70, 92), sw=(66, 38), sh=(75, 45), blade=4), (40, 0, -4, 0.0)),
    # 1 reaches over the shoulder to the quiver
    (plant(18, -2, (114, 98), (66, 92), sw=(56, 34), sh=(-112, -150), blade=4, head=-2), (36, -6, -4, 0.0)),
    # 2 turns side-on, bow arm swings up straight, arrow to the string
    (plant(18, -2, (118, 100), (64, 92), sw=(4, 2), blade=1, nock=3), (32, -6, -2, 0.0)),
    # 3 draw begins, elbow lifting
    (plant(18, -3, (118, 100), (64, 92), sw=(0, 0), blade=0, nock=7, elbow_up=True, head=1), (30, -8, -2, 0.0)),
    # 4 full draw: string to the cheek, elbow high and level, chest open
    (plant(18, -5, (120, 100), (62, 92), sw=(0, 0), blade=-1, nock=12, elbow_up=True, head=2), (28, -10, -2, 0.0)),
    # 5 hold, dead still (long)
    (plant(18, -5, (120, 100), (62, 92), sw=(0, 0), blade=-1, nock=12, elbow_up=True, head=2), (28, -10, -2, 0.0)),
    # 6 RELEASE: the draw hand flies straight back past the ear
    (plant(18, -6, (120, 100), (62, 92), sw=(0, 0), sh=(186, 182), blade=0, head=1), (28, -12, -2, 0.0)),
    # 7 recoil: the bow arm kicks up a touch
    (plant(18, -8, (122, 100), (62, 92), sw=(-6, -8), sh=(190, 186), blade=-6), (29, -14, -4, 0.0)),
    # 8 follow-through hold, watching the arrow
    (plant(18, -6, (120, 100), (62, 92), sw=(-2, -4), sh=(186, 180), blade=-3), (30, -10, -4, 0.0)),
    # 9 bow lowers, draw arm comes down
    (plant(18, -3, (114, 98), (66, 92), sw=(34, 20), sh=(110, 80), blade=4), (35, -4, -4, 0.0)),
    # 10 settles
    (plant(18, -1, (110, 96), (68, 92), sw=(56, 32), sh=(84, 52), blade=4), (38, -1, -4, 0.0)),
    # 11 relaxed
    (plant(18, 0, (108, 96), (70, 92), sw=(66, 38), sh=(75, 45), blade=4), (40, 0, -4, 0.0)),
]
PIP_MS = [160, 100, 90, 100, 110, 140, 220, 50, 110, 120, 110, 140]


def pip_fx(pup, poses, frames, fx):
    shaft, head, fl = (201, 160, 100), (214, 214, 216), (232, 227, 217)
    for i, o in enumerate(frames):
        (tx, ty), J = _tip(pup, poses[i])
        if i in (7, 8):                                  # the arrow leaves: solid shaft, head, fletching; a release flash at the bow
            hx, hy = ca_cell(pup, J["haft"])
            ax_ = min(hx + (14 if i == 7 else 24), 60.5)
            fx.bar(o, (ax_ - 9, hy), (ax_, hy), 1.2, shaft)
            fx.bar(o, (ax_ - 0.5, hy), (ax_ + 2.0, hy), 1.8, head)
            fx.bar(o, (ax_ - 10, hy - 0.8), (ax_ - 8, hy - 0.8), 1.2, fl)
            fx.bar(o, (ax_ - 10, hy + 0.8), (ax_ - 8, hy + 0.8), 1.2, fl)
            if i == 7:
                fx.thrust(o, (hx + 2, hy), 0, length=3.0, w=3.0, back=2.0)


def ca_cell(pup, p):
    import cast_attack as ca
    return ca.to_cell(pup, p)


CAST = {
    "brisa": dict(keys=BRISA_KEYS, ms=BRISA_MS, strike=[3, 6], x_shift=-1, y_shift=-3.0, effects=brisa_fx, steps_ok=True),
    "soraya": dict(keys=SORAYA_KEYS, ms=SORAYA_MS, strike=[], x_shift=5, y_shift=-3.0, effects=soraya_fx, steps_ok=False),
    "tobias": dict(keys=TOBIAS_KEYS, ms=TOBIAS_MS, strike=[4, 5, 7], x_shift=-2, y_shift=-3.0, effects=tobias_fx, steps_ok=True),
    "pip": dict(keys=PIP_KEYS, ms=PIP_MS, strike=[], x_shift=3, y_shift=-3.0, effects=pip_fx, steps_ok=False),
}
