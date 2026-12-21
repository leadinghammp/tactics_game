#!/usr/bin/env python3
"""rig_style.py - makes the keyed animations quick and gives each character moves of their own.

rig_moves.py holds the choreography (what the hands and blade do).  This turns it into what plays:
  retime     every move is shortened to its own tempo and its keys land on the 25 fps frame grid, so a blow is one frame
  amplify    reach is lengthened (super-human lunges)
  flair      per character: whole-frame flips (roll), turns toward / away from us (yaw), leaps and tucked legs
  death      rigged falls, five kinds
An animation may carry "overlay" windows; rig_cast applies them after the keys are resolved on the body.
"""
from __future__ import annotations

import copy
import math

import rig_moves as rm
import rig_space as space
import rig_travel
from rig_moves import k, span

STEP = 0.04                                   # one frame at 25 fps


def grid(t):
    return round(t / STEP) * STEP


def duration(anim):
    return anim["keys"][-1]["t"]


# ------------------------------------------------------------------------------------------------ tempo
TEMPO = {                                    # (normal, crit, dodge, hurt): how much of the old length remains
    "default": (0.60, 0.60, 0.55, 0.70),
    "ilsa": (0.52, 0.56, 0.5, 0.7), "leif": (0.58, 0.58, 0.55, 0.7), "darius": (0.66, 0.66, 0.6, 0.78),
    "kaida": (0.50, 0.52, 0.48, 0.7), "varek": (0.56, 0.58, 0.52, 0.7), "corin": (0.54, 0.56, 0.5, 0.7),
    "halden": (0.62, 0.64, 0.58, 0.78), "ragnar": (0.64, 0.66, 0.6, 0.8), "idris": (0.52, 0.54, 0.5, 0.7),
    "brisa": (0.56, 0.58, 0.54, 0.74), "soraya": (0.64, 0.64, 0.56, 0.7), "tamsin": (0.66, 0.66, 0.58, 0.78),
    "wilhelmina": (0.66, 0.66, 0.58, 0.8), "nerys": (0.46, 0.5, 0.44, 0.66), "tobias": (0.46, 0.5, 0.44, 0.66),
    "pip": (0.54, 0.56, 0.5, 0.68), "maren": (0.56, 0.58, 0.52, 0.7), "ysolde": (0.62, 0.62, 0.56, 0.72),
}
REACH = {"default": 1.2, "darius": 1.15, "ragnar": 1.15, "halden": 1.15, "nerys": 1.3, "tobias": 1.35, "kaida": 1.3, "ilsa": 1.3,
         "soraya": 1.0, "tamsin": 1.0, "wilhelmina": 1.0, "pip": 1.0, "maren": 1.0, "ysolde": 1.0}


def retime(anim, f, reach):
    out = dict(anim)
    keys, last = [], -1.0
    for key in anim["keys"]:
        key = dict(key)
        prev = keys[-1] if keys else None
        far = prev is not None and (abs(key.get("hip", (0, 0))[1] - prev.get("hip", (0, 0))[1]) > 16 or abs(key.get("hip", (0, 0))[0] - prev.get("hip", (0, 0))[0]) > 26)
        step_ = prev is not None and any(abs(key.get(n, (0, 0))[0] - prev.get(n, (0, 0))[0]) > 8 for n in ("fn", "ff"))   # a foot that travels needs a frame in the air
        t = max(grid(key["t"] * f), last + (2 * STEP if far or step_ else STEP)) if keys else 0.0
        key["t"] = round(t, 3)
        last = t
        for name in ("hip", "fn", "ff"):
            if name in key and reach != 1.0:
                key[name] = (key[name][0] * reach, key[name][1])
        keys.append(key)
    out["keys"] = keys
    ends, fx = {}, []
    for t0, t1, e, e1 in sorted(anim.get("fx", []), key=lambda s: s[0]):
        kind = "slash" if e[0] in ("cres", "arc") else e[0]
        a = max(grid(t0 * f), ends.get(kind, 0.0))
        b = a + max(STEP, round((t1 - t0) * f / STEP) * STEP)
        ends[kind] = b
        fx.append((round(a, 3), round(b, 3), e, e1))
    out["fx"] = fx
    return out


# ------------------------------------------------------------------------------------------------ flair
# roll: whole-body turn in the screen plane, degrees, + = a forward somersault, - = backward.  arc: a tilt that returns.
# yaw: [(share of the window, degrees)] turn toward (+) or away (-) from us.  bump: extra height.  tuck: legs drawn up.
# window: "air" = the leap the move already has (or `frac` of the move when it has none); length at least `min_len` seconds.
FLAIR = {
    "ilsa":       dict(crit=dict(yaw=[(0, 0), (.5, 24), (1, 6)]), dodge=dict(roll=-360, tuck=8, frac=(.1, .75), bump=8)),
    "leif":       dict(crit=dict(yaw=[(0, 0), (.5, -18), (1, 20)]), dodge=dict(yaw=[(0, 0), (.4, 30), (1, -8)], frac=(.1, .7))),
    "darius":     dict(crit=dict(bump=14, yaw=[(0, 0), (.4, -22), (1, 28)]), dodge=dict(yaw=[(0, 0), (.5, 24), (1, 0)], frac=(.1, .7))),
    "kaida":      dict(normal=dict(roll=360, bump=11, tuck=7, frac=(.05, .6)), crit=dict(roll=720, tuck=8, bump=10, yaw=[(0, 0), (.3, 30), (.7, -20), (1, 10)]),
                       dodge=dict(roll=-360, tuck=7, frac=(.05, .75), bump=9)),
    "varek":      dict(crit=dict(roll=-360, tuck=6, bump=8, frac=(.05, .5), yaw=[(0, 0), (.5, -20), (1, 18)]), dodge=dict(roll=-360, tuck=6, bump=6, frac=(.05, .8))),
    "corin":      dict(crit=dict(yaw=[(0, 0), (.4, 20), (1, -6)]), dodge=dict(arc=-16, frac=(.1, .7))),
    "halden":     dict(crit=dict(yaw=[(0, 0), (.3, -26), (.65, 34), (1, 0)], bump=6), dodge=dict(yaw=[(0, 0), (.5, 20), (1, 0)], frac=(.1, .7))),
    "ragnar":     dict(crit=dict(bump=16, yaw=[(0, 0), (.35, -30), (.7, 34), (1, 8)]), dodge=dict(yaw=[(0, 0), (.5, 20), (1, 0)], frac=(.1, .7))),
    "idris":      dict(normal=dict(roll=360, bump=9, tuck=7, frac=(.5, .95)), crit=dict(roll=360, tuck=7, yaw=[(0, 0), (.5, 26), (1, 0)]), dodge=dict(roll=-360, tuck=6, frac=(.05, .8), bump=7)),
    "brisa":      dict(crit=dict(bump=8, yaw=[(0, 0), (.3, -18), (.9, 22), (1, 8)]), dodge=dict(yaw=[(0, 0), (.5, 22), (1, 0)], frac=(.1, .7))),
    "soraya":     dict(normal=dict(bump=7, arc=-10, frac=(.15, .8)), crit=dict(bump=22, arc=-14, yaw=[(0, 0), (.5, 24), (1, 0)], frac=(.15, .85)),
                       dodge=dict(roll=-360, tuck=5, bump=8, frac=(.05, .8))),
    "tamsin":     dict(normal=dict(bump=6, frac=(.15, .8)), crit=dict(bump=20, yaw=[(0, 0), (.5, -20), (1, 0)], frac=(.15, .85)), dodge=dict(arc=-14, bump=7, frac=(.1, .7))),
    "wilhelmina": dict(normal=dict(bump=7, arc=10, frac=(.15, .8)), crit=dict(bump=22, arc=12, yaw=[(0, 0), (.5, 22), (1, 0)], frac=(.15, .85)), dodge=dict(arc=-16, bump=6, frac=(.1, .7))),
    "nerys":      dict(normal=dict(roll=360, bump=10, tuck=8, frac=(.05, .55)), crit=dict(yaw=[(0, 0), (.5, 30), (1, -10)]), dodge=dict(roll=-360, tuck=8, bump=9, frac=(.05, .75))),
    "tobias":     dict(normal=dict(yaw=[(0, 0), (.4, -26), (1, 24)], frac=(.05, .8)), crit=dict(roll=-360, tuck=8, bump=6, yaw=[(0, 0), (.5, -24), (1, 14)]), dodge=dict(roll=360, tuck=7, bump=7, frac=(.05, .75))),
    "pip":        dict(normal=dict(arc=-8, bump=5, frac=(.1, .6)), crit=dict(roll=-360, tuck=7, bump=14, frac=(.0, .5)), dodge=dict(roll=-360, tuck=7, bump=9, frac=(.05, .8))),
    "maren":      dict(normal=dict(yaw=[(0, 0), (.5, 18), (1, 0)], frac=(.1, .8)), crit=dict(yaw=[(0, 0), (.4, -22), (1, 14)], bump=10, frac=(.05, .7)), dodge=dict(roll=360, tuck=7, bump=9, frac=(.05, .8))),
    "ysolde":     dict(normal=dict(arc=-8, frac=(.1, .7)), crit=dict(bump=18, arc=-14, yaw=[(0, 0), (.5, 26), (1, 0)], frac=(.1, .8)), dodge=dict(arc=-16, bump=8, frac=(.1, .7))),
}
MIN_LEN = 0.36                                # a somersault never takes less than this


def strike_time(anim):
    t = [s[0] for s in anim.get("fx", []) if s[2][0] in ("cres", "fxhit", "fxcrit", "bolt", "streak", "loose", "pillar", "thorns", "ring")]
    return min(t) if t else duration(anim) * 0.5


def airborne(anim):
    keys = anim["keys"]
    up = [i for i, key in enumerate(keys) if key.get("hip", (0, 0))[1] >= 5]
    if not up:
        return None
    a = keys[max(0, up[0] - 1)]["t"]
    b = keys[min(len(keys) - 1, up[-1] + 1)]["t"]
    return a, b


def add_overlay(anim, spec):
    T = duration(anim)
    win = airborne(anim) if "frac" not in spec else None
    if win is None:
        f0, f1 = spec.get("frac", (0.3, 0.75))
        win = (T * f0, T * f1)
    t0, t1 = grid(win[0]), grid(win[1])
    if spec.get("roll") and t1 - t0 < MIN_LEN:                      # room for the turn: it begins earlier
        t0 = max(0.0, grid(t1 - MIN_LEN))
        t1 = max(t1, grid(t0 + MIN_LEN))
    if t1 - t0 < 2 * STEP:
        t1 = t0 + 2 * STEP
    out = dict(anim)
    out["overlay"] = list(anim.get("overlay", [])) + [dict(spec, t0=t0, t1=t1)]
    return out


def flair(key, name, anim):
    spec = FLAIR.get(key, {}).get(name)
    if spec:
        anim = add_overlay(anim, spec)
    if name == "hurt":
        anim = dict(anim)
        anim["overlay"] = [dict(t0=0.0, t1=grid(duration(anim) * 0.7), arc=-9)]
    return anim


# ------------------------------------------------------------------------------------------------ the gap to the enemy
# The cast showcase puts every character in a PITCH px tile, so an enemy halfway between two of them stands PITCH/2 from each
# attacker's anchor.  A melee attacker runs that whole gap, strikes with the blade tip at the enemy, and runs back.
PITCH = 250                                   # px between neighbouring characters in the cast showcase (anchor to anchor)
ENEMY = PITCH // 2 + 12                       # the blade tip ends 12 px past the enemy's centre: enemies come in different sizes, so the blow must land in the body with room to spare
MELEE_OFF = ("soraya", "tamsin", "wilhelmina", "pip", "maren", "ysolde", "varek")   # casters, archers and the bolt-caster Varek        # casters and archers strike from where they stand
RUN_SPEED = 230.0                             # px per second while dashing
TABLE_FILE = "reach_table.json"


def load_table():
    import json
    from pathlib import Path
    f = Path(__file__).resolve().parent / TABLE_FILE
    return json.loads(f.read_text()) if f.exists() else {}


# How each character gets across the gap, per attack (see rig_travel): appr = the way out (run, march, leap, slide, flip), ret = the way home
# (run, leap, flip, skid), through = px carried on past the enemy after the blow, ghost = afterimages while dashing, height = a leap's height.
STYLE = {
    "ilsa":   dict(normal=dict(appr="slide", ret="run"),
                   crit=dict(appr="run", ghost=True, through=44, ret="flip")),
    "leif":   dict(normal=dict(appr="run", ret="run"),
                   crit=dict(appr="leap", height=64, ret="leap")),
    "darius": dict(normal=dict(appr="march", lunge=26, ret="skid"),
                   crit=dict(appr="run", ret="skid")),
    "kaida":  dict(normal=dict(appr="flip", ret="leap"),
                   crit=dict(appr="run", ghost=True, through=46, ret="flip")),
    "corin":  dict(normal=dict(appr="run", through=34, ret="run"),
                   crit=dict(appr="flip", ret="skid")),
    "halden": dict(normal=dict(appr="leap", height=22, ret="skid"),
                   crit=dict(appr="leap", height=58, ret="skid")),
    "ragnar": dict(normal=dict(appr="march", lunge=30, ret="skid"),
                   crit=dict(appr="march", ret="skid")),
    "idris":  dict(normal=dict(appr="flip", ret="run"),
                   crit=dict(appr="slide", ghost=True, through=40, ret="flip")),
    "brisa":  dict(normal=dict(appr="march", lunge=22, ret="skid"),
                   crit=dict(appr="leap", height=26, ret="leap")),
    "nerys":  dict(normal=dict(appr="run", ret="run"),
                   crit=dict(appr="run", ghost=True, through=44, ret="flip")),
    "tobias": dict(normal=dict(appr="slide", ghost=True, through=38, ret="run"),
                   crit=dict(appr="flip", ret="leap")),
}
# hold and snap: how long (ms) the anticipation frame and the impact frame stay on screen (the other frames are 40 ms)
# FE-scale (references_1208): motion at 20-40 ms a frame, key poses held 330-500 ms; light bodies hold the wind-up least.
HOLD = {"default": (240, 360), "ragnar": (330, 450), "darius": (330, 450), "halden": (330, 450), "brisa": (300, 420), "leif": (260, 400),
        "ilsa": (160, 340), "kaida": (160, 340), "nerys": (160, 340), "tobias": (160, 340), "idris": (200, 360), "corin": (240, 380),
        "soraya": (300, 400), "tamsin": (300, 400), "wilhelmina": (300, 400), "varek": (280, 400), "pip": (220, 360), "maren": (260, 360), "ysolde": (240, 380)}


# One signature trick per melee crit, shared by nobody else (references_1208: every class owns its crit gimmick).
GIMMICK = {"ilsa": "flurry", "kaida": "clones", "nerys": "starburst", "tobias": "cross", "idris": "spindash", "ragnar": "whirl",
           "halden": "slam", "leif": "skyfall", "darius": "charge", "corin": "rising", "brisa": "quake"}


def gimmick(key, anim):
    g = GIMMICK.get(key)
    if not g:
        return anim
    th = anim.get("strike") or strike_time(anim)
    out = dict(anim)
    fx = list(anim.get("fx", []))

    def at(dt, e, n=1):
        a = grid(th + dt)
        fx.append(span(a, round(a + STEP * n, 3), e))
    if g == "flurry":                                     # three more cuts through the target, each from a new angle
        for i, (a0, a1, dy) in enumerate(((-160, -20, -6), (20, 160, -14), (-110, 70, -10))):
            at(0.08 + 0.08 * i, ("cres", 20, a0, a1, 6, 10, dy), 2)
    elif g == "clones":                                   # afterimage copies of herself around the blow
        out["clones"] = (grid(th - 0.04), grid(th + 0.2))
    elif g == "starburst":                                # the knives' flashes going off one after another
        for i, (dx, dy, s) in enumerate(((0, 0, 8), (-12, -14, 5), (10, 12, 6), (-4, 18, 4))):
            at(0.04 * i, ("star", dx, dy, s), 2)
    elif g == "cross":                                    # two cuts crossing in an X
        at(0.0, ("cres", 18, -150, -30, 6, 8, 6), 2)
        at(0.08, ("cres", 18, 30, 150, 6, 8, -22), 2)
    elif g == "spindash":                                 # a full turn while sliding in, a disc of steel around him
        for k in range(6):
            at(-0.32 + 0.04 * k, ("cres_at", 0, -26, 22, k * 100, k * 100 + 220, 6))
    elif g == "whirl":                                    # the great axe spun into a disc before it falls
        for k in range(9):
            at(-0.44 + 0.04 * k, ("cres_at", 0, -30, 26, k * 95, k * 95 + 230, 8))
    elif g == "slam":                                     # a high leap and a landing that shakes the ground
        for i, x in enumerate((18, 34, 50)):
            at(0.04 * i, ("dust", x, 0), 2)
        at(0.0, ("ring", 0, 6, 12), 3)
    elif g == "skyfall":                                  # dropping out of a very high leap
        at(-0.16, ("speed", 5), 4)
        at(0.0, ("star", 0, 0, 10), 2)
    elif g == "charge":                                   # a shield charge: speed lines the whole way in
        fx.append(span(0.04, max(0.08, grid(th - 0.04)), ("speed", 4)))
        at(0.0, ("star", 0, 0, 9), 2)
        at(0.04, ("ring", 0, 0, 14), 2)
    elif g == "rising":                                   # the blow carries on up into a tall rising arc
        at(0.04, ("cres", 30, 150, 330, 8, 6, -12), 2)
        at(0.12, ("arc", 30, 150, 330, 8, 6, -12), 2)
    elif g == "quake":                                    # the hammer's shock running along the ground
        for i, x in enumerate((16, 30, 44, 58)):
            at(0.04 * i, ("dust", x, i % 2), 2)
        at(0.0, ("ring", 0, 4, 10), 2)
    out["fx"] = fx
    return out


def advance(anim, D, name, style=None):
    """Cross D px to the enemy before the blow and back after it: the keys move later, the move gets an approach and a return."""
    if D < 6:
        return anim
    style = style or {}
    through = style.get("through", 0.0)
    T0, ts = duration(anim), strike_time(anim)
    A = min(0.56, max(0.2, grid(D / RUN_SPEED)))
    R = min(0.56, max(0.2, grid((D + through) / (RUN_SPEED * 0.9))))
    out = dict(anim)
    keys = [dict(key, t=round(key["t"] + A, 3)) for key in anim["keys"]]
    keys.insert(0, dict(anim["keys"][0], t=0.0))
    out["fx"] = [(round(a + A, 3), round(b + A, 3), e, e1) for a, b, e, e1 in anim.get("fx", [])]
    t_hit = grid(ts + A)
    t_back = grid(t_hit + 0.5 * (T0 - ts) + (0.08 if through else 0.0))
    end = max(keys[-1]["t"], grid(t_back + R))
    if end > keys[-1]["t"] + 1e-6:
        keys.append(dict(keys[-1], t=round(end, 3)))
    out["keys"] = keys
    out["strike"] = t_hit
    L = min(style.get("lunge", 0.0), D * 0.5)
    tr = dict(D=D - L, t_hit=t_hit, t_back=t_back, R=R, stride=7.0, lift=5.5, lean=9.0, appr=style.get("appr", "run"), ret=style.get("ret", "run"),
              through=through, ghost=style.get("ghost", False), lunge=L)
    if "height" in style:
        tr["height"] = style["height"]
    out["overlay"] = list(anim.get("overlay", [])) + [dict(t0=0.0, t1=end, travel=rig_travel.finish(tr))]
    out["fx"] = list(out["fx"]) + [span(0.04, 0.12, ("dust", -10, 0)), span(0.12, 0.2, ("dust", -12, 1)), span(t_hit - 0.04, t_hit + 0.04, ("dust", -14, 0)), span(t_hit + 0.04, t_hit + 0.12, ("dust", -16, 1))]
    if tr["appr"] in ("run", "slide") and (D - L) / max(0.08, t_hit) > 170:     # a fast way in streaks: speed lines through the middle of the dash
        out["fx"].append(span(grid(t_hit * 0.3), grid(max(t_hit * 0.3 + 0.08, t_hit - 0.04)), ("speed", 3)))
    return out


# A dodge leaps away from the blow.  The enemy comes the whole gap, so the dodge covers a comparable distance: a long leap back,
# a landing, and a spring home.  Distance in px per character (agile ones go farther, heavy ones less).
DODGE_BACK = {"default": 78, "ilsa": 86, "kaida": 86, "nerys": 86, "tobias": 86, "pip": 84, "maren": 84, "ysolde": 80, "varek": 82,
              "corin": 76, "idris": 76, "soraya": 76, "tamsin": 74, "wilhelmina": 74, "leif": 70, "brisa": 66, "darius": 62, "ragnar": 60,
              "halden": 60}


# dodge: the way out is a leap unless the body is heavy (it skids back, braced) or agile (a backward somersault where the flair does not already roll)
DODGE_STYLE = {"leif": dict(appr="skid"), "darius": dict(appr="skid"), "ragnar": dict(appr="skid"), "halden": dict(appr="skid"), "brisa": dict(appr="skid"),
               "corin": dict(appr="skid", ret="run")}


def retreat(anim, D, style=None):
    style = style or {}
    """Give a dodge its long leap back: the keys keep their own timing, the move gets a little longer to land and spring home."""
    far_x = abs(min(q.get("hip", (0, 0))[0] for q in anim["keys"]))      # the keys already carry a short hop back; the leap adds the rest
    D = max(12.0, D - far_x)
    T0 = duration(anim)
    E = grid(D / 280.0)
    end = grid(T0 + E)
    keys = [dict(key) for key in anim["keys"]]
    far = min(keys, key=lambda q: q.get("hip", (0, 0))[0])
    t_land = grid(max(0.28, far["t"]))
    keys.append(dict(keys[-1], t=round(end, 3)))
    out = dict(anim)
    out["keys"] = keys
    t_back = grid(t_land + 2 * STEP)
    tr = dict(D=-D, t_hit=t_land, t_back=t_back, R=end - t_back, appr=style.get("appr", "leap"), ret=style.get("ret", "leap"), height=D * 0.18, tuck=D * 0.1, lean=-14.0)
    out["overlay"] = list(anim.get("overlay", [])) + [dict(t0=0.0, t1=end, travel=rig_travel.finish(tr))]
    out["fx"] = list(anim.get("fx", [])) + [span(t_land - 0.04, t_land + 0.04, ("dust", -12, 0)), span(t_land + 0.04, t_land + 0.12, ("dust", -14, 1))]
    return out


# ------------------------------------------------------------------------------------------------ death
# Lying pelvis height: the standing pelvis is about 27 above the ground for Ilsa's legs; lying it rests about 6 up.
DOWN = -21


def dust(t, x=-10):
    return [span(t, t + 0.04, ("dust", x, 0)), span(t + 0.04, t + 0.08, ("dust", x, 1))]


def death(style):
    limp = dict(an=(105, 95), af=(70, 80), w=100)
    if style == "back":                      # thrown backward, a bounce, flat on the back
        keys = [k(0.0), k(0.04, hip=(-4, 1), lean=-12, head=-10, an=(150, 110), af=(-30, -60), w=120, roll=-8, ease="easeOut"),
                k(0.16, hip=(-18, 11), lean=-8, head=-8, an=(165, 135), af=(-50, -90), w=140, roll=-46, fn=(-8, 8), ff=(-4, 10), ease="easeIn"),
                k(0.28, hip=(-32, -14), lean=0, an=(150, 120), af=(-20, -60), w=125, roll=-84, fn=(-6, 3), ff=(-4, 4), ease="easeOut"),
                k(0.36, hip=(-35, DOWN), lean=0, roll=-90, **limp, ease="easeOut"),
                k(0.44, hip=(-36, DOWN + 4), roll=-86, **limp), k(0.52, hip=(-37, DOWN), roll=-90, **limp), k(0.64, hip=(-37, DOWN), roll=-90, **limp)]
        fx = dust(0.30, -6)
    elif style == "launch":                  # flung into the air, tumbling backward, lands on the face
        keys = [k(0.0), k(0.04, hip=(-3, 1), lean=-12, head=-10, an=(150, 110), af=(-30, -60), w=120, roll=-10, ease="easeOut"),
                k(0.12, hip=(-14, 14), lean=-6, an=(160, 130), af=(-50, -90), w=140, roll=-80, fn=(-6, 12), ff=(-2, 14), ease="linear"),
                k(0.24, hip=(-32, 26), lean=-2, an=(140, 120), af=(-40, -80), w=125, roll=-170, fn=(-6, 14), ff=(-2, 16), ease="linear"),
                k(0.36, hip=(-48, 14), lean=0, an=(130, 110), af=(-20, -50), w=120, roll=-250, fn=(-4, 8), ff=(-2, 10), ease="easeIn"),
                k(0.44, hip=(-56, DOWN), lean=0, roll=-270, **limp, ease="easeOut"),
                k(0.52, hip=(-57, DOWN + 5), roll=-266, **limp), k(0.60, hip=(-58, DOWN), roll=-270, **limp), k(0.72, hip=(-58, DOWN), roll=-270, **limp)]
        fx = dust(0.42, -8)
    elif style == "spin":                    # struck round, collapses on the back
        keys = [k(0.0), k(0.04, hip=(-3, 0), lean=-10, head=-8, an=(150, 110), af=(-30, -60), w=120, yaw=-8, ease="easeOut"),
                k(0.12, hip=(-8, 4), lean=-4, an=(130, 100), af=(-10, -40), w=110, yaw=38, roll=-12, ease="linear"),
                k(0.24, hip=(-16, 3), lean=4, an=(110, 90), af=(10, -20), w=100, yaw=-22, roll=-36, fn=(-6, 3), ease="linear"),
                k(0.34, hip=(-24, -12), lean=0, an=(110, 95), af=(30, 20), w=100, yaw=14, roll=-70, fn=(-8, 2), ease="easeOut"),
                k(0.44, hip=(-28, DOWN), roll=-90, yaw=0, **limp, ease="easeOut"),
                k(0.52, hip=(-29, DOWN + 3), roll=-88, **limp), k(0.62, hip=(-29, DOWN), roll=-90, **limp), k(0.72, hip=(-29, DOWN), roll=-90, **limp)]
        fx = dust(0.40, -6)
    elif style == "forward":                 # staggers, folds, falls on the face
        keys = [k(0.0), k(0.04, hip=(-3, 0), lean=-12, head=-10, an=(150, 110), af=(-30, -60), w=120, ease="easeOut"),
                k(0.14, hip=(-5, -3), lean=14, head=10, an=(110, 90), af=(80, 60), w=100, fn=(-4, 0), ff=(3, 3)),
                k(0.26, hip=(-3, -10), lean=26, head=14, an=(100, 85), af=(90, 70), w=100, fn=(-5, 0), ff=(2, 0)),
                k(0.38, hip=(2, -16), lean=20, head=10, an=(90, 80), af=(80, 70), w=100, roll=34, fn=(-3, 0), ff=(4, 0), ease="easeIn"),
                k(0.48, hip=(10, -20), roll=80, **limp, ease="easeOut"),
                k(0.54, hip=(12, DOWN), roll=90, **limp), k(0.60, hip=(12, DOWN + 3), roll=87, **limp), k(0.68, hip=(12, DOWN), roll=90, **limp), k(0.78, hip=(12, DOWN), roll=90, **limp)]
        fx = dust(0.50, 6)
    else:                                     # kneel: drops to the knees, bows, topples slowly
        keys = [k(0.0), k(0.04, hip=(-3, 0), lean=-12, head=-10, an=(150, 110), af=(-30, -60), w=120, ease="easeOut"),
                k(0.16, hip=(-6, -6), lean=6, head=8, an=(120, 95), af=(80, 70), w=105, fn=(-5, 0), ff=(2, 0)),
                k(0.30, hip=(-4, -14), lean=22, head=14, an=(100, 85), af=(90, 75), w=100, fn=(-9, 0), ff=(7, 0)),
                k(0.46, hip=(-2, -15), lean=30, head=20, an=(92, 82), af=(95, 80), w=100, fn=(-9, 0), ff=(7, 0)),
                k(0.62, hip=(4, -18), lean=22, roll=28, **limp, fn=(-7, 0), ff=(6, 0), ease="easeIn"),
                k(0.74, hip=(12, -20), roll=76, **limp, ease="easeOut"),
                k(0.82, hip=(14, DOWN), roll=90, **limp), k(0.90, hip=(14, DOWN + 3), roll=88, **limp), k(1.0, hip=(14, DOWN), roll=90, **limp), k(1.12, hip=(14, DOWN), roll=90, **limp)]
        fx = dust(0.78, 8)
    return dict(keys=keys, fx=fx)


DEATH = {"ilsa": "back", "leif": "launch", "darius": "kneel", "kaida": "spin", "varek": "back", "corin": "launch", "halden": "kneel",
         "ragnar": "kneel", "idris": "back", "brisa": "forward", "soraya": "spin", "tamsin": "kneel", "wilhelmina": "forward",
         "nerys": "launch", "tobias": "spin", "pip": "launch", "maren": "back", "ysolde": "spin"}


# ------------------------------------------------------------------------------------------------ the set
def animations(key):
    base = rm.base_animations(key)
    t_normal, t_crit, t_dodge, t_hurt = TEMPO.get(key, TEMPO["default"])
    reach = REACH.get(key, REACH["default"])
    out = {"idle": base["idle"]}
    for name, f in (("normal", t_normal), ("crit", t_crit), ("dodge", t_dodge), ("hurt", t_hurt)):
        anim = retime(copy.deepcopy(base[name]), f, reach if name in ("normal", "crit") else 1.0)
        if name in ("normal", "crit") and key not in MELEE_OFF and (key, name) != ("nerys", "normal"):       # Nerys throws her normal
            anim = advance(anim, load_table().get(key, {}).get(name, 0.0), name, STYLE.get(key, {}).get(name))
            if name == "crit":
                anim = gimmick(key, anim)
        if name == "dodge":
            anim = retreat(anim, DODGE_BACK.get(key, DODGE_BACK["default"]), DODGE_STYLE.get(key))
        out[name] = flair(key, name, anim)
    out["death"] = death(DEATH.get(key, "back"))
    for name, anim in out.items():                                  # and how the body is turned in depth while it does all that
        ov = space.overlay(key, name, anim, DEATH.get(key, "back"))
        if ov:
            anim["overlay"] = list(anim.get("overlay", [])) + [ov]
    return out
