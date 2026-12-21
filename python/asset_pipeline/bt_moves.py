#!/usr/bin/env python3
"""bt_moves.py - choreography. Rows and beats follow the Ilsa sheet (ILSA_SHEET_NOTES.md):
Idle 10, Normal 10 (ready, lift, draw back, step, strike, held strike, recover), Critical 14 (crouch, coil, leap / charge-up,
held payoff, flourish, ease home), Dodge 6, Hurt 6, Death 7.
Authored as 10 / 14 / 6 frames; reg() adds LEAD (2) easing frames after the standing pose of a normal attack and a critical,
so the built rows are Normal 12, Critical 16, Dodge 6. Each character has its own stance, attack, critical and dodge.

Pose: F(torso, head, near_arm, far_arm, near_leg, far_leg, shift=, plant=, w=weapon angle, expr=, fx=[...]).
"""
from bt_core import F, mix
import bt_cast
import bt_footwork
import bt_stance
import bt_strikes
import bt_trails
from bt_stance import REST, STANCE

# leg presets (near leg is the rear leg, far leg leads)
GUARD = dict(ln=(112, .96), lf=(66, .96), plant=True)
WIDE = dict(ln=(126, .93), lf=(54, .91), plant=True)
LUNGE = dict(ln=(146, 1.0), lf=(42, .86), plant=True)
DEEP = dict(ln=(156, 1.0), lf=(32, .86), plant=True)
CROUCH = dict(ln=(124, .74), lf=(58, .72), plant=True)
LOW = dict(ln=(140, .82), lf=(42, .68), plant=True)
LEAP = dict(ln=(150, .80), lf=(44, .62), plant=False)
FLY = dict(ln=(164, .95), lf=(26, .80), plant=False)
HOP = dict(ln=(78, .72), lf=(50, .82), plant=False)
KICK = dict(ln=(2, 1.06), lf=(96, .98), plant=True)
KNEEL = dict(ln=("fk", 100, 172), lf=("fk", 22, 96), plant=True)


# ------------------------------------------------------------------------------------------------------ lead-in
LEAD_IN = (0.22, 0.55)      # how far along from the standing pose to the first wind-up pose each added frame is (slow, then quicker)
LEAD = len(LEAD_IN)         # frames added to the start of a normal attack and of a critical


def _lerp(a, b, t):
    return a + (b - a) * t


def _turn(a, b, t):
    return a + ((b - a + 180.0) % 360.0 - 180.0) * t


def _limb(a, b, t):
    if a[0] == "fk" and b[0] == "fk":
        return ("fk", _turn(a[1], b[1], t), _turn(a[2], b[2], t))
    if a[0] == "fk" or b[0] == "fk":
        return a if t < 0.5 else b
    return (_turn(a[0], b[0], t), _lerp(a[1], b[1], t))


def blend(a, b, t):
    """The pose a fraction t of the way from pose a to pose b: planted feet, no effects, the weapon habits of the nearer pose."""
    p = mix(a if t < 0.5 else b, torso=_lerp(a["torso"], b["torso"], t), head=_lerp(a["head"], b["head"], t),
            shift=(_lerp(a["shift"][0], b["shift"][0], t), _lerp(a["shift"][1], b["shift"][1], t)),
            bob=int(round(_lerp(a["bob"], b["bob"], t))), plant=a["plant"] and b["plant"], wv=a["wv"] and b["wv"], fx=[],
            lift=None, hop=False, expr=b["expr"])
    for k in ("an", "af", "ln", "lf"):
        p[k] = _limb(a[k], b[k], t)
    for k in ("w", "oa"):
        if a[k] is not None and b[k] is not None:
            p[k] = _turn(a[k], b[k], t)
    if a["draw"] is not None and b["draw"] is not None:
        p["draw"] = _lerp(a["draw"], b["draw"], t)
        p["arrow"] = a["arrow"] and b["arrow"]
    return p


def sparks(row, kind):
    """The blow lands with a pixelfx spark where a plain star was drawn (the small glint before a critical stays), and the
    sparks scatter on the following frame."""
    follow = []
    sizes = [max([e[3] for e in p["fx"] if e[0] == "star" and e[3] >= 3], default=0) for p in row]
    great = sizes.index(max(sizes)) if max(sizes) else -1
    for i, p in enumerate(row):
        hits = [e for e in p["fx"] if e[0] == "star" and e[3] >= 3]
        if not hits:
            continue
        use = kind if i == great else "fxhit"
        row[i] = mix(p, fx=[e for e in p["fx"] if e not in hits] + [(use, hits[0][1], hits[0][2], 0)])
        follow.append((i + 1, (use, hits[0][1], hits[0][2], 1)))
    for i, e in follow:
        if i < len(row) - 1 and not any(f[0] in ("fxhit", "fxcrit") for f in row[i]["fx"]):
            row[i] = mix(row[i], fx=row[i]["fx"] + [e])


def lead_in(row):
    """Frames between the standing pose and the first wind-up pose, so the body eases into the move instead of jumping."""
    row[1:1] = [blend(row[0], row[1], t) for t in LEAD_IN]


def Q(base, legs=None, **kw):
    d = dict(legs or {})
    d.update(kw)
    d.setdefault("fx", [])
    d.setdefault("expr", base["expr"])
    return mix(base, **d)


def idle_rows(b, sway=(0, 0, 0, 1, 1, 1, 1, 1, 0, 0), blink=5, extra=None):
    out = []
    b = mix(b, **REST.get(b.get("who"), {}))
    n = len(sway)
    side = RHYTHM.get(b.get("who"), (None, None, None))[1]
    sway = RHYTHM.get(b.get("who"), (sway, None, None))[0] or sway
    n = len(sway)
    for i, bob in enumerate(sway):
        p = mix(b, bob=bob, expr="blink" if i == blink else b["expr"], lag_head=sway[(i - 1) % n] - bob, lag_hand=sway[(i - 2) % n] - bob)
        if side:
            p["sway"] = side[i]
        if extra:
            p = extra(p, i)
        out.append(p)
    return out


#       who: (bob per frame, side-to-side per frame, -)
RHYTHM = {
    "ilsa": (None, None, None),
    "brisa": ((0, 0, 0, 0, 1, 1, 1, 1, 0, 0), None, None),                          # a held guard
    "darius": ((0, 0, 1, 1, 2, 2, 1, 1, 0, 0), None, None),                         # heavy breathing
    "leif": ((0, 1, 1, 0, 0, 0, 1, 1, 0, 0), None, None),                           # eager
    "corin": ((0, 0, 0, 1, 1, 1, 1, 0, 0, 0), (0, 0, 1, 1, 1, 1, 0, 0, 0, 0), None),  # weight rocking forward
    "kaida": ((0, 0, 1, 1, 0, 0, 1, 1, 0, 0), (0, 0, 0, -1, -1, -1, -1, 0, 0, 0), None),
    "halden": ((0, 0, 0, 0, 0, 1, 1, 1, 0, 0), None, None),
    "idris": ((0, 0, 1, 1, 1, 0, 0, 0, 0, 0), (0, 0, 0, 0, 1, 1, 1, 1, 0, 0), None),
    "nerys": ((0, 0, 1, 1, 1, 1, 0, 0, 0, 0), (0, 0, 1, 1, 1, 0, -1, -1, -1, 0), None),  # restless
    "tobias": ((0, 0, 0, 1, 1, 1, 1, 1, 0, 0), (0, 0, 0, 0, 0, 1, 1, 1, 0, 0), None),
    "pip": ((0, 0, 1, 1, 0, 0, 1, 1, 0, 0), None, None),                             # bouncing
    "soraya": ((0, 0, 0, 0, 1, 1, 1, 0, 0, 0), None, None),
    "wilhelmina": ((0, 0, 0, 0, 1, 1, 1, 1, 0, 0), None, None),
    "ragnar": ((0, 0, 1, 2, 2, 2, 1, 0, 0, 0), None, None),
    "varek": ((0, 0, 0, 1, 1, 1, 0, 0, 0, 0), (0, 0, 1, 1, 1, 1, 0, 0, 0, 0), None),  # a slow roll of the shoulders
    "tamsin": ((0, 0, 0, 0, 0, 1, 1, 1, 1, 0), None, None),                          # long calm breaths
    "maren": ((0, 1, 1, 1, 0, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, -1, -1, -1, 0, 0), None),  # shifting her weight to aim
    "ysolde": ((0, 0, 0, 0, 0, 0, 1, 1, 0, 0), None, None),                          # barely moves
}


def dodge_hop(b, far=11, up=5, lean=-18, **kw):
    """The Ilsa dodge: lean away, airborne hop back, land, return."""
    return [b,
            Q(b, GUARD, torso=-12, head=-4, shift=(-2, 0), expr="wide", **kw),
            Q(b, HOP, torso=lean - 4, head=-6, shift=(-int(far * .55), -up + 1), expr="wide", **kw),
            Q(b, HOP, torso=lean, head=-6, shift=(-far + 1, -up), expr="wide", **kw),
            Q(b, CROUCH, torso=-8, shift=(-far, 0), expr="focus", **kw),
            Q(b, GUARD, torso=2, shift=(-int(far * .6), 0), expr="focus")]


def dodge_duck(b, far=10, **kw):
    return [b,
            Q(b, CROUCH, torso=10, shift=(-1, 0), expr="wide", **kw),
            Q(b, LOW, torso=34, head=-18, shift=(-int(far * .5), 0), expr="grit", fx=[("speed", 3)], **kw),
            Q(b, LOW, torso=38, head=-20, shift=(-far, 0), expr="grit", fx=[("speed", 2)], **kw),
            Q(b, CROUCH, torso=14, shift=(-far, 0), expr="focus", **kw),
            Q(b, GUARD, torso=4, shift=(-int(far * .6), 0), expr="focus")]


def dodge_block(b, arm=(-18, .9), far=5, spark=True, brace=None, **kw):
    """Shield or weapon brought up; the blow skids the body back."""
    hit = [("star", 0, 0, 4)] if spark else []
    guard = dict(kw)
    return [b,
            Q(b, GUARD, torso=-2, af=arm, expr="focus", **guard),
            Q(b, brace or WIDE, torso=-8, af=arm, shift=(-int(far * .6), 0), expr="grit", **guard),
            Q(b, brace or WIDE, torso=(4 if brace else -12), head=-4, af=(arm[0] - 8, arm[1]), shift=(-far, 0), expr="grit", fx=[("dust", -8, 0)], **guard),
            Q(b, brace or WIDE, torso=(8 if brace else -6), af=arm, shift=(-far, 0), expr="focus", fx=[("dust", -10, 1)], **guard),
            Q(b, GUARD, torso=0, shift=(-int(far * .4), 0))]


# ====================================================================================================== characters
M = {}


def reg(key, idle, normal, crit, dodge, death="thrown", ms=(100, 70, 70, 80)):
    assert len(normal) == 10 and len(crit) == 14 and len(dodge) == 6, (key, len(normal), len(crit), len(dodge))
    who = idle[0].get("who")
    guard = mix(normal[0], one_hand=bool(normal[0].get("idle_one_hand")))   # the combat stance: blows land on this
    for row in (normal, crit, dodge):                           # every action starts from, and returns to, the standing pose
        for i in (0, len(row) - 1):
            row[i] = mix(row[i], **REST.get(who, {}))
    for name, row in (("normal", normal), ("crit", crit)):
        bt_strikes.apply(who, name, row)                        # the reviewed strike and critical poses
    for name, row in (("normal", normal), ("crit", crit), ("dodge", dodge)):
        for i, change in getattr(bt_stance, "FRAMES", {}).get(who, {}).get(name, {}).items():
            row[i] = mix(row[i], **change)               # the reviewed limb positions of single frames
    for row in (normal, crit, dodge):                            # steps instead of sliding feet; only a dodge may hop
        bt_footwork.apply(bt_cast.BY_KEY[who]["body"], row, hops=row is dodge)
    for name, row in (("normal", normal), ("crit", crit)):
        bt_trails.apply(who, name, row)                          # one solid slash then a broken arc; arrow release
    if idle[0].get("idle_one_hand"):                       # a one-handed ready stance: standing frames only
        idle = [mix(p, one_hand=True) for p in idle]
        for row in (normal, crit, dodge):
            for i in (0, len(row) - 1):
                row[i] = mix(row[i], one_hand=True)
    sparks(normal, "fxhit")
    sparks(crit, "fxcrit")
    lead_in(normal)                                              # attacks ease in from the standing pose
    lead_in(crit)
    for name, row in (("idle", idle), ("normal", normal), ("crit", crit), ("dodge", dodge)):
        for i, change in bt_stance.SAVED["frames"].get(who, {}).get(name, {}).items():
            if int(i) < len(row):
                row[int(i)] = mix(row[int(i)], **change)       # hand-posed frames have the last word
    rest = idle[0]["torso"]
    for p in idle + normal + crit + dodge + [guard]:
        p["rest"] = rest                           # the head leads by how far a pose leans past this stance
    M[key] = dict(guard=guard, idle=idle, normal=normal, crit=crit, dodge=dodge, death=death, ms=ms)


# ------------------------------------------------------------------------------------------ Ilsa: finesse rapier (the reference beats)
b = F(6, 4, (24, .9), (128, .86), (112, .96), (66, .96), w=-24, expr="focus")
b["who"] = "ilsa"
b.update(STANCE["ilsa"])
R = F(6, 4, (-14, 1.0), (-112, .92), (118, .95), (56, .94), w=-14, expr="focus")
normal = [b, Q(R, torso=-2, head=0, an=(-40, 1.0), shift=(-1, 0), w=-48),
          Q(R, WIDE, torso=-10, head=-2, an=(-66, 1.0), af=(-122, .95), shift=(-1, 0), w=-76, expr="grit"),
          Q(R, LUNGE, torso=6, an=(-46, 1.0), shift=(1, 0), w=-56, expr="grit"),
          Q(R, LUNGE, torso=16, head=8, an=(-24, 1.1), shift=(3, 0), w=-30, expr="shout", fx=[("cres", 13, -150, -40, 3.2, -2, -2)]),
          Q(R, DEEP, torso=22, head=10, an=(18, 1.16), af=(-150, 1.0), shift=(4, 0), w=14, expr="shout", fx=[("cres", 15, -80, 36, 4.0, -4, 0)]),
          Q(R, DEEP, torso=24, head=8, an=(10, 1.2), af=(-155, 1.0), shift=(5, 0), w=4, expr="shout", fx=[("cres", 13, -34, 46, 2.6, -5, 1), ("star", 2, 0, 3)]),
          Q(R, DEEP, torso=22, head=8, an=(18, 1.15), af=(-148, 1.0), shift=(5, 0), w=16),
          Q(R, GUARD, torso=14, an=(0, 1.0), shift=(2, 0), w=-10), b]
crit = [b, Q(R, CROUCH, torso=18, an=(-30, 1.0), shift=(0, 0), w=-40), Q(R, LOW, torso=26, head=-4, an=(-58, .95), shift=(-2, 0), w=-72, expr="grit"),
        Q(R, CROUCH, torso=-8, an=(-84, 1.0), shift=(-4, 0), w=-96, expr="grit"),
        Q(R, LEAP, torso=22, head=12, an=(-22, 1.1), shift=(5, -9), w=-26, expr="shout", fx=[("speed", 3)]),
        Q(R, FLY, torso=26, an=(14, 1.15), af=(-160, 1.0), shift=(14, -10), w=12, expr="shout", fx=[("cres", 14, -160, -30, 3.4, -6, -2), ("speed", 3)]),
        Q(R, FLY, torso=28, an=(8, 1.2), af=(-165, 1.0), shift=(22, -5), w=6, expr="shout", fx=[("cres", 18, -52, 50, 4.6, -10, 2), ("speed", 2)]),
        Q(R, DEEP, torso=28, an=(12, 1.15), af=(-165, 1.0), shift=(26, 0), w=10, expr="shout", fx=[("cres", 15, 16, 82, 3.0, -8, 3), ("star", 3, 0, 4)]),
        Q(R, DEEP, torso=26, an=(22, 1.15), shift=(26, 0), w=24, expr="shout", fx=[("ring", 3, 0, 5)]),
        Q(R, LUNGE, torso=18, an=(-58, 1.05), shift=(24, 0), w=-70, fx=[("cres", 12, -170, -70, 3.0, -2, -2)]),
        Q(R, GUARD, torso=8, an=(-96, 1.05), shift=(20, 0), w=-112, fx=[("cres", 15, -200, -84, 3.6, 0, -2)]),
        Q(R, LUNGE, torso=18, an=(20, 1.05), shift=(14, 0), w=26, fx=[("cres", 14, -100, 20, 3.4, -4, 0)]),
        Q(R, GUARD, torso=8, an=(-14, 1.0), shift=(6, 0), w=-14), b]
reg("ilsa", idle_rows(b), normal, crit, dodge_hop(R, an=(-34, 1.0), w=-44))

# ------------------------------------------------------------------------------------------ Brisa: shield-first spear charge
b = F(6, 2, (108, .74), (22, .74), (126, .88), (54, .88), w=-30, expr="focus")
b["who"] = "brisa"
b.update(STANCE["brisa"])
low = dict(an=(104, .86), w=-6)
normal = [b, Q(b, WIDE, torso=4, an=(124, .8), w=-26, af=(8, .8)),
          Q(b, WIDE, torso=-8, an=(160, .86), w=-6, af=(4, .82), shift=(-3, 0), expr="grit"),
          Q(b, CROUCH, torso=14, an=(166, .9), w=-2, af=(0, .84), shift=(-2, 0), expr="grit"),
          Q(b, LUNGE, torso=20, an=(30, 1.0), w=0, af=(52, .75), shift=(5, 0), expr="shout", fx=[("streak", 2, 0, 18, 0, 2.6)]),
          Q(b, DEEP, torso=26, an=(6, 1.18), w=0, af=(120, .7), shift=(8, 0), expr="shout", fx=[("streak", 5, 0, 24, 0, 3.4), ("star", 4, 0, 4)]),
          Q(b, DEEP, torso=26, an=(8, 1.16), w=2, af=(124, .7), shift=(8, 0), expr="shout", fx=[("ring", 4, 0, 5)]),
          Q(b, DEEP, torso=20, an=(24, 1.05), w=4, af=(90, .7), shift=(7, 0), expr="focus"),
          Q(b, GUARD, torso=10, an=(96, .85), w=-24, shift=(3, 0)), b]
crit = [b, Q(b, CROUCH, torso=16, af=(-6, .86), **low), Q(b, LOW, torso=30, head=-14, an=(130, .8), w=0, af=(-8, .9), shift=(-3, 0), expr="grit"),
        Q(b, LOW, torso=34, head=-16, an=(140, .8), w=0, af=(-8, .9), shift=(-4, 0), expr="grit", fx=[("dust", -10, 0)]),
        Q(b, LUNGE, torso=30, head=-12, an=(112, .85), w=0, af=(-6, .9), shift=(5, 0), expr="shout", fx=[("speed", 3), ("dust", -8, 1)]),
        Q(b, FLY, torso=32, head=-12, an=(108, .85), w=0, af=(-4, .9), shift=(15, -4), expr="shout", fx=[("speed", 4), ("streak", 2, 0, 20, 0, 2.6)]),
        Q(b, LUNGE, torso=30, head=-10, an=(60, .9), w=0, af=(40, .8), shift=(24, 0), expr="shout", fx=[("speed", 3), ("dust", -6, 1)]),
        Q(b, DEEP, torso=28, an=(0, 1.2), w=-4, af=(130, .75), shift=(28, 0), expr="shout", fx=[("streak", 7, 0, 30, -4, 4.4), ("star", 5, 0, 5)]),
        Q(b, DEEP, torso=28, an=(0, 1.2), w=-6, af=(132, .75), shift=(28, 0), expr="shout", fx=[("ring", 5, 0, 6)]),
        Q(b, DEEP, torso=10, an=(-30, 1.1), w=-42, af=(130, .75), shift=(26, 0), expr="shout", fx=[("cres", 22, -70, 0, 3.6, -4, 4)]),
        Q(b, GUARD, torso=0, an=(-70, 1.0), w=-86, shift=(22, 0)),
        Q(b, GUARD, torso=4, an=(60, .8), w=-130, shift=(16, 0), fx=[("cres", 18, -190, -90, 3.0, 0, -2)]),
        Q(b, GUARD, torso=6, an=(130, .75), w=-100, shift=(7, 0)), b]
reg("brisa", idle_rows(b), normal, crit, dodge_block(b, arm=(-6, .86), far=6), ms=(105, 75, 70, 80))

# ------------------------------------------------------------------------------------------ Darius: overhead chop, shield bash
b = F(4, 0, (106, .92), (18, .76), (120, .97), (58, .97), w=148, expr="focus")
b["who"] = "darius"
b.update(STANCE["darius"])
normal = [b, Q(b, WIDE, torso=-4, an=(-150, .8), w=-150, af=(24, .8)),
          Q(b, WIDE, torso=-14, head=-6, an=(-112, .96), w=-158, af=(10, .85), shift=(-2, 0), expr="grit"),
          Q(b, WIDE, torso=-18, head=-8, an=(-104, 1.0), w=-166, af=(6, .85), shift=(-2, 0), expr="grit"),
          Q(b, LUNGE, torso=10, an=(-62, 1.08), w=-58, af=(100, .7), shift=(3, 0), expr="shout", fx=[("cres", 17, -160, -50, 4.0, -3, 1)]),
          Q(b, WIDE, torso=22, head=-4, an=(24, 1.12), w=40, af=(132, .72), shift=(5, 0), expr="shout", fx=[("cres", 19, -105, 44, 5.4, -6, -3)]),
          Q(b, WIDE, torso=30, head=-8, an=(48, 1.05), w=64, af=(136, .72), shift=(5, 0), expr="shout", fx=[("dust", 22, 0), ("star", 0, -2, 4)]),
          Q(b, WIDE, torso=28, head=-8, an=(50, 1.05), w=64, af=(132, .72), shift=(5, 0), fx=[("dust", 22, 1)]),
          Q(b, GUARD, torso=14, an=(92, .9), w=88, shift=(3, 0)), b]
crit = [b, Q(b, CROUCH, torso=14, af=(-10, .9), an=(140, .8), w=150), Q(b, CROUCH, torso=18, af=(150, .7), an=(150, .8), w=165, expr="grit"),
        Q(b, WIDE, torso=14, af=(-4, 1.1), an=(150, .8), w=165, shift=(5, 0), expr="shout"),
        Q(b, LUNGE, torso=28, af=(0, 1.25), an=(160, .8), w=170, shift=(13, 0), expr="shout", fx=[("cres_at", 18, -20, 11, -75, 75, 4.0), ("star", 4, 2, 4)]),
        Q(b, LUNGE, torso=26, af=(-4, 1.22), an=(165, .8), w=175, shift=(14, 0), expr="shout", fx=[("cres_at", 19, -20, 13, -60, 60, 2.6)]),
        Q(b, CROUCH, torso=-6, an=(-110, .96), w=-140, af=(40, .8), shift=(13, 0), expr="grit"),
        Q(b, LEAP, torso=-16, head=-8, an=(-100, 1.05), w=-160, af=(-10, .85), shift=(18, -11), expr="grit"),
        Q(b, LEAP, torso=8, an=(-72, 1.1), w=-76, af=(110, .7), shift=(22, -12), expr="shout", fx=[("cres", 18, -175, -60, 4.0, -2, 2)]),
        Q(b, LOW, torso=40, head=-14, an=(40, 1.15), w=50, af=(145, .7), shift=(27, 0), expr="shout", fx=[("cres", 21, -115, 50, 6.0, -7, -5), ("dust", 24, 0), ("star", 0, -3, 6)]),
        Q(b, LOW, torso=42, head=-16, an=(54, 1.05), w=62, af=(145, .7), shift=(27, 0), expr="shout", fx=[("dust", 24, 1), ("ring", 0, -4, 7)]),
        Q(b, CROUCH, torso=28, an=(60, 1.0), w=56, shift=(24, 0), fx=[("dust", 24, 2)]),
        Q(b, GUARD, torso=6, an=(104, .86), w=104, shift=(10, 0)), b]
reg("darius", idle_rows(b), normal, crit, dodge_block(b, arm=(-22, .84), far=4, brace=CROUCH), ms=(115, 85, 78, 90), death="crumple")     # ducks behind the shield

# ------------------------------------------------------------------------------------------ Leif: rising diagonal cut, shield side-step
b = F(6, 2, (122, .80), (8, .72), (100, .98), (62, .97), w=-156, expr="focus")
b["who"] = "leif"
b.update(STANCE["leif"])
normal = [b, Q(b, WIDE, torso=8, an=(150, .72), w=-142),
          Q(b, CROUCH, torso=18, head=-6, an=(142, .96), w=150, af=(-6, .85), shift=(-2, 0), expr="grit"),
          Q(b, LOW, torso=24, head=-8, an=(124, 1.0), w=134, af=(0, .85), shift=(1, 0), expr="grit"),
          Q(b, LUNGE, torso=14, an=(52, 1.12), w=36, af=(110, .75), shift=(5, 0), expr="shout", fx=[("cres", 17, 20, 150, 4.0, -4, -3)]),
          Q(b, LUNGE, torso=2, an=(-34, 1.15), w=-42, af=(140, .75), shift=(7, 0), expr="shout", fx=[("cres", 20, -30, 118, 5.0, -8, 2)]),
          Q(b, LUNGE, torso=-6, head=-6, an=(-62, 1.15), w=-72, af=(146, .75), shift=(7, 0), expr="shout", fx=[("cres", 20, -62, 30, 3.0, -8, 6)]),
          Q(b, LUNGE, torso=-6, head=-4, an=(-64, 1.12), w=-76, af=(140, .75), shift=(7, 0)),
          Q(b, GUARD, torso=4, an=(64, .82), w=-86, shift=(3, 0)), b]
crit = [b, Q(b, CROUCH, torso=18, an=(150, .74), w=-146), Q(b, LOW, torso=30, head=-12, an=(150, .95), w=160, af=(-8, .88), shift=(-3, 0), expr="grit"),
        Q(b, LOW, torso=34, head=-14, an=(158, .98), w=168, af=(-8, .9), shift=(-4, 0), expr="grit", fx=[("dust", -9, 0)]),
        Q(b, LUNGE, torso=22, an=(66, 1.1), w=52, shift=(8, 0), expr="shout", fx=[("cres", 18, 30, 165, 4.2, -4, -3), ("speed", 3)]),
        Q(b, LEAP, torso=0, an=(-30, 1.15), w=-36, af=(120, .75), shift=(16, -9), expr="shout", fx=[("cres", 21, -24, 130, 5.4, -8, 3)]),
        Q(b, LEAP, torso=-12, head=-8, an=(-76, 1.15), w=-88, af=(140, .75), shift=(20, -15), expr="shout", fx=[("cres", 20, -70, 50, 4.4, -6, 7), ("star", 2, 0, 4)]),
        Q(b, LEAP, torso=-4, an=(-120, 1.05), w=-140, af=(40, .8), shift=(23, -13), expr="grit", fx=[("cres", 17, -140, -50, 3.0, -2, 2)]),
        Q(b, LUNGE, torso=16, head=4, an=(14, 1.18), w=22, af=(150, .75), shift=(27, 0), expr="shout", fx=[("cres", 21, -130, 34, 5.6, -7, -4), ("dust", 22, 0), ("star", 2, 0, 5)]),
        Q(b, LUNGE, torso=14, head=4, an=(22, 1.15), w=30, af=(150, .75), shift=(27, 0), expr="shout", fx=[("dust", 22, 1), ("ring", 2, 0, 5)]),
        Q(b, GUARD, torso=-4, head=-6, an=(-82, .96), w=-90, shift=(24, 0), fx=[("cres", 16, -110, -50, 2.4, 0, 6)]),
        Q(b, GUARD, torso=0, an=(-60, .9), w=-84, shift=(18, 0), expr="blink"),
        Q(b, GUARD, torso=6, an=(96, .84), w=-112, shift=(8, 0)), b]
reg("leif", idle_rows(b), normal, crit, dodge_hop(b, far=10, up=3, lean=-10, af=(-12, .86), an=(112, .84), w=-176), ms=(100, 70, 68, 80))

# ------------------------------------------------------------------------------------------ Corin: two-hand horizontal sweep + spin
b = F(10, 2, (52, .58), (40, .8), (118, .94), (60, .93), w=-138, expr="focus")
b["who"] = "corin"
b.update(STANCE["corin"])
normal = [b, Q(b, WIDE, torso=2, an=(100, .74), w=-120),
          Q(b, WIDE, torso=-10, head=4, an=(148, .78), w=178, shift=(-2, 0), expr="grit"),
          Q(b, LOW, torso=8, an=(156, .82), w=170, shift=(-1, 0), expr="grit"),
          Q(b, LUNGE, torso=14, an=(84, .86), w=104, shift=(3, 0), expr="shout", fx=[("cres", 19, 90, 200, 3.6, 0, -4)]),
          Q(b, DEEP, torso=24, an=(8, 1.0), w=2, shift=(6, 0), expr="shout", fx=[("cres", 22, 0, 150, 6.0, -4, -4)]),
          Q(b, DEEP, torso=20, an=(-26, .96), w=-48, shift=(7, 0), expr="shout", fx=[("cres", 22, -50, 56, 4.0, -5, -1)]),
          Q(b, DEEP, torso=18, an=(-30, .94), w=-54, shift=(7, 0)),
          Q(b, GUARD, torso=12, an=(40, .84), w=-58, shift=(3, 0)), b]
spin = lambda a0, dx: ("cres_at", dx, -17, 22, a0, a0 + 150, 5.0)
crit = [b, Q(b, CROUCH, torso=16, an=(130, .76), w=165), Q(b, LOW, torso=22, an=(156, .82), w=176, shift=(-3, 0), expr="grit"),
        Q(b, LOW, torso=26, an=(160, .84), w=182, shift=(-4, 0), expr="grit", fx=[("dust", -9, 0)]),
        Q(b, LEAP, torso=14, an=(60, 1.0), w=30, shift=(4, -8), expr="shout", fx=[spin(20, 5)]),
        Q(b, LEAP, torso=-6, head=8, an=(-100, .9), w=-100, shift=(11, -12), expr="grit", fx=[spin(150, 12)]),
        Q(b, LEAP, torso=-14, head=12, an=(176, .86), w=186, shift=(18, -11), expr="grit", fx=[spin(250, 18)]),
        Q(b, LOW, torso=26, an=(6, 1.05), w=6, shift=(25, 0), expr="shout", fx=[spin(-30, 25), ("star", 3, 0, 5), ("dust", 18, 0)]),
        Q(b, LOW, torso=24, an=(-16, 1.0), w=-30, shift=(26, 0), expr="shout", fx=[("dust", 18, 1)]),
        Q(b, CROUCH, torso=28, an=(80, .9), w=64, shift=(25, 0), fx=[("cres", 20, 40, 130, 3.0, 0, -6)]),
        Q(b, LUNGE, torso=0, head=-6, an=(-52, 1.05), w=-70, shift=(25, 0), expr="shout", fx=[("cres", 22, -66, 66, 5.4, -6, 4), ("star", 2, 0, 4)]),
        Q(b, GUARD, torso=-2, an=(-80, .85), w=-112, shift=(18, 0)),
        Q(b, GUARD, torso=8, an=(40, .75), w=-50, shift=(8, 0)), b]
reg("corin", idle_rows(b), normal, crit, dodge_hop(b, far=12, up=4, lean=-14, an=(66, .8), w=-62))

# ------------------------------------------------------------------------------------------ Kaida: cutlass twirl, slash, boot
b = F(-4, 0, (6, .88), (112, .60), (94, 1.0), (54, 1.0), w=-56, expr="focus")
b["who"] = "kaida"
b.update(STANCE["kaida"])
twirl = lambda a, r=11: ("cres", r, a, a + 190, 2.8, 0, 0)
normal = [b, Q(b, GUARD, torso=2, an=(20, .86), w=-20, af=(130, .8)),
          Q(b, GUARD, torso=0, an=(6, .9), w=70, af=(135, .8), fx=[twirl(-90)]),
          Q(b, WIDE, torso=-8, an=(-96, .92), w=-130, af=(30, .8), shift=(-1, 0), expr="grit", fx=[twirl(120)]),
          Q(b, LUNGE, torso=16, an=(-30, 1.1), w=-24, af=(150, .9), shift=(4, 0), expr="shout", fx=[("cres", 17, -165, -30, 4.4, -2, 0)]),
          Q(b, DEEP, torso=26, an=(36, 1.12), w=52, af=(165, .95), shift=(6, 0), expr="shout", fx=[("cres", 18, -75, 56, 5.0, -5, -2), ("star", 1, 0, 3)]),
          Q(b, KICK, torso=-18, head=8, an=(130, .8), w=160, af=(-150, .7), shift=(8, 0), expr="shout", fx=[("star", -4, 0, 1)]),
          Q(b, KICK, torso=-22, head=10, an=(140, .8), w=170, af=(-150, .7), shift=(10, 0), expr="shout", fx=[("cres_at", 22, -14, 9, -80, 70, 3.2)]),
          Q(b, GUARD, torso=4, an=(44, .85), w=48, shift=(4, 0)), b]
crit = [b, Q(b, GUARD, torso=4, an=(0, .9), w=30, fx=[twirl(-60)]), Q(b, GUARD, torso=2, an=(0, .9), w=160, fx=[twirl(80)]),
        Q(b, CROUCH, torso=16, an=(-20, .9), w=-80, fx=[twirl(200)], expr="grit"),
        Q(b, LOW, torso=24, an=(140, .9), w=170, af=(-10, .8), shift=(-3, 0), expr="grit"),
        Q(b, LUNGE, torso=22, an=(40, 1.1), w=30, af=(160, .9), shift=(8, 0), expr="shout", fx=[("cres", 18, 10, 170, 4.6, -4, -2), ("speed", 3)]),
        Q(b, DEEP, torso=18, an=(-52, 1.12), w=-60, af=(160, .9), shift=(15, 0), expr="shout", fx=[("cres", 20, -50, 100, 5.0, -8, 4), ("star", 2, 0, 4)]),
        Q(b, LEAP, torso=-10, an=(-104, 1.0), w=-130, shift=(19, -10), expr="grit", fx=[twirl(40, 14)]),
        Q(b, FLY, torso=26, an=(30, 1.12), w=46, af=(168, .95), shift=(26, -5), expr="shout", fx=[("cres", 21, -160, 30, 6.0, -7, -3), ("speed", 3)]),
        Q(b, KICK, torso=-24, head=10, an=(140, .8), w=165, af=(-150, .7), shift=(28, 0), expr="shout", fx=[("cres_at", 42, -14, 10, -80, 80, 4.0), ("ring", 0, 4, 4)]),
        Q(b, KICK, torso=-20, head=8, an=(140, .8), w=165, af=(-150, .7), shift=(28, 0), expr="shout"),
        Q(b, GUARD, torso=-6, an=(-60, .8), w=-100, shift=(22, 0), fx=[twirl(150)]),
        Q(b, GUARD, torso=-2, an=(112, .7), w=-126, shift=(10, 0), expr="blink"), b]
reg("kaida", idle_rows(b, (0, 0, 1, 1, 0, 0, 1, 1, 0, 0), blink=7), normal, crit, dodge_hop(b, far=12, up=7, lean=-24, an=(20, .9), w=-60), ms=(95, 68, 66, 75))

# ------------------------------------------------------------------------------------------ Ragnar: leaping axe slam
b = F(3, -1, (104, .80), (52, .72), (130, .90), (50, .90), w=34, expr="focus")
b["who"] = "ragnar"
b.update(STANCE["ragnar"])
normal = [b, Q(b, WIDE, torso=4, an=(132, .76), w=112),
          Q(b, WIDE, torso=-12, head=-6, an=(-130, .84), w=-160, shift=(-3, 0), expr="grit"),
          Q(b, CROUCH, torso=-18, head=-8, an=(-112, .92), w=-172, shift=(-3, 0), expr="grit"),
          Q(b, LUNGE, torso=8, an=(-70, 1.05), w=-72, shift=(3, 0), expr="shout", fx=[("cres", 18, -170, -62, 4.6, -3, 2)]),
          Q(b, LOW, torso=34, head=-12, an=(36, 1.08), w=44, shift=(6, 0), expr="shout", fx=[("cres", 21, -115, 44, 6.4, -6, -4), ("star", 0, -2, 5)]),
          Q(b, LOW, torso=40, head=-14, an=(54, 1.0), w=60, shift=(6, 0), expr="shout", fx=[("dust", 24, 0)]),
          Q(b, LOW, torso=40, head=-14, an=(56, 1.0), w=60, shift=(6, 0), expr="grit", fx=[("dust", 24, 1)]),
          Q(b, CROUCH, torso=18, an=(88, .86), w=12, shift=(3, 0), fx=[("dust", 24, 2)]), b]
crit = [b, Q(b, CROUCH, torso=18, an=(118, .82), w=100, expr="shout"), Q(b, LOW, torso=30, head=-14, an=(150, .84), w=176, shift=(-3, 0), expr="shout"),
        Q(b, LOW, torso=34, head=-16, an=(156, .86), w=182, shift=(-4, 0), expr="grit", fx=[("dust", -10, 0)]),
        Q(b, LEAP, torso=4, an=(-150, .85), w=-170, shift=(3, -13), expr="grit", fx=[("dust", -10, 1)]),
        Q(b, LEAP, torso=-18, head=-8, an=(-112, 1.0), w=-168, shift=(11, -23), expr="shout", fx=[("speed", 3)]),
        Q(b, LEAP, torso=-22, head=-8, an=(-104, 1.05), w=-176, shift=(17, -25), expr="shout"),
        Q(b, FLY, torso=18, an=(-52, 1.15), w=-40, shift=(23, -15), expr="shout", fx=[("cres", 20, -175, -40, 5.4, -3, 3)]),
        Q(b, LOW, torso=46, head=-20, an=(44, 1.1), w=52, shift=(28, 0), expr="shout", fx=[("cres", 24, -125, 52, 8.0, -8, -6), ("dust", 26, 0), ("star", 0, -3, 7)]),
        Q(b, LOW, torso=48, head=-22, an=(56, 1.02), w=62, shift=(28, 0), expr="shout", fx=[("dust", 26, 1), ("ring", 0, -5, 9)]),
        Q(b, LOW, torso=44, head=-20, an=(56, 1.0), w=60, shift=(28, 0), expr="grit", fx=[("dust", 26, 2)]),
        Q(b, CROUCH, torso=24, an=(80, .9), w=24, shift=(23, 0)),
        Q(b, GUARD, torso=4, an=(66, .86), w=-24, shift=(11, 0), expr="shout"), b]
reg("ragnar", idle_rows(b, (0, 0, 1, 2, 2, 2, 1, 0, 0, 0), blink=8), normal, crit, dodge_hop(b, far=8, up=2, lean=-14, an=(40, .85), w=-20), ms=(120, 90, 80, 90), death="crumple")    # one heavy step back

# ------------------------------------------------------------------------------------------ Halden: measured halberd sweep and thrust
b = F(-2, 2, (14, 1.04), (126, .66), (97, 1.0), (80, 1.0), w=-90, expr="focus")
b["who"] = "halden"
b.update(STANCE["halden"])
normal = [b, Q(b, GUARD, torso=0, an=(70, .8), w=-110),
          Q(b, WIDE, torso=-10, an=(136, .8), w=-146, shift=(-2, 0)),
          Q(b, WIDE, torso=-8, an=(120, .82), w=-120, shift=(-1, 0), expr="grit"),
          Q(b, LUNGE, torso=12, an=(30, 1.0), w=-30, shift=(3, 0), expr="shout", fx=[("cres", 27, -140, -35, 4.0, -2, 0)]),
          Q(b, WIDE, torso=12, an=(32, 1.08), w=24, shift=(4, 0), expr="shout", fx=[("cres", 29, -75, 30, 5.4, -4, -2), ("star", 0, 0, 3)]),
          Q(b, WIDE, torso=12, an=(36, 1.08), w=28, shift=(4, 0)),
          Q(b, DEEP, torso=24, an=(8, 1.15), w=-2, shift=(8, 0), expr="shout", fx=[("streak", 4, 0, 20, 0, 3.0)]),
          Q(b, GUARD, torso=8, an=(40, .9), w=-60, shift=(3, 0)), b]
crit = [b, Q(b, GUARD, torso=-2, an=(-30, .86), w=-96, expr="closed"), Q(b, WIDE, torso=4, an=(120, .75), w=-170, shift=(-2, 0)),
        Q(b, WIDE, torso=-4, an=(140, .8), w=-200, shift=(-3, 0), expr="grit", fx=[("cres", 24, -220, -130, 3.0, 0, 0)]),
        Q(b, CROUCH, torso=8, an=(110, .85), w=150, shift=(-1, 0), expr="grit", fx=[("cres", 28, 150, 260, 4.0, 0, -4)]),
        Q(b, LUNGE, torso=14, an=(60, 1.0), w=40, shift=(6, 0), expr="shout", fx=[("cres", 30, 40, 175, 6.0, -3, -5)]),
        Q(b, LUNGE, torso=8, an=(-30, 1.05), w=-50, shift=(10, 0), expr="shout", fx=[("cres", 31, -48, 80, 6.4, -4, 0), ("star", 0, 0, 4)]),
        Q(b, WIDE, torso=-6, an=(-86, 1.0), w=-110, shift=(10, 0), expr="shout", fx=[("cres", 30, -110, -30, 4.0, -3, 4)]),
        Q(b, CROUCH, torso=-6, an=(166, .9), w=0, shift=(9, 0), expr="grit"),
        Q(b, DEEP, torso=30, an=(2, 1.22), w=2, shift=(20, 0), expr="shout", fx=[("streak", 7, 0, 32, 2, 4.4), ("star", 5, 0, 5), ("speed", 3)]),
        Q(b, DEEP, torso=30, an=(2, 1.22), w=2, shift=(20, 0), expr="shout", fx=[("ring", 5, 0, 6)]),
        Q(b, LUNGE, torso=14, an=(40, 1.0), w=-30, shift=(17, 0)),
        Q(b, GUARD, torso=2, an=(18, 1.0), w=-84, shift=(8, 0)), b]
reg("halden", idle_rows(b, (0, 0, 0, 0, 1, 1, 1, 0, 0, 0), blink=2), normal, crit, dodge_block(b, arm=(40, .8), far=7, an=(-14, .8), w=-78), ms=(130, 80, 75, 90), death="crumple")

# ------------------------------------------------------------------------------------------ Idris: staff combo and spin
b = F(8, 0, (112, .80), (-6, .96), (132, .84), (48, .84), w=-124, expr="focus")
b["who"] = "idris"
b.update(STANCE["idris"])
whirl = lambda a, dx=0: ("cres", 17, a, a + 160, 3.6, dx, 0)
normal = [b, Q(b, WIDE, torso=2, an=(124, .8), w=172),
          Q(b, LOW, torso=14, an=(130, .86), w=96, shift=(-1, 0), expr="grit"),
          Q(b, LUNGE, torso=18, an=(60, 1.0), w=-12, shift=(3, 0), expr="shout", fx=[("cres", 18, -20, 110, 4.0, -4, -2)]),
          Q(b, LUNGE, torso=6, an=(-30, .9), w=-80, shift=(4, 0), expr="shout", fx=[whirl(-110)]),
          Q(b, WIDE, torso=-8, an=(-90, .9), w=-150, shift=(3, 0), expr="grit", fx=[whirl(120)]),
          Q(b, DEEP, torso=26, an=(26, 1.1), w=34, shift=(7, 0), expr="shout", fx=[("cres", 19, -130, 36, 5.0, -4, -2), ("star", 0, 0, 4)]),
          Q(b, DEEP, torso=22, an=(4, 1.18), w=2, shift=(9, 0), expr="shout", fx=[("streak", 3, 0, 16, 0, 2.6)]),
          Q(b, GUARD, torso=10, an=(88, .84), w=-72, shift=(4, 0)), b]
crit = [b, Q(b, GUARD, torso=6, an=(20, .75), w=-90, fx=[whirl(-80)]), Q(b, GUARD, torso=4, an=(20, .75), w=60, fx=[whirl(60)]),
        Q(b, CROUCH, torso=10, an=(20, .75), w=200, fx=[whirl(200)], expr="grit"),
        Q(b, LOW, torso=18, an=(140, .85), w=40, shift=(-2, 0), expr="grit", fx=[("dust", -8, 0)]),
        Q(b, LUNGE, torso=16, an=(40, 1.05), w=-30, shift=(8, 0), expr="shout", fx=[("cres", 20, -40, 130, 5.0, -4, -2), ("speed", 3)]),
        Q(b, LEAP, torso=-7, an=(-60, 1.0), w=-110, shift=(14, -12), expr="shout", fx=[whirl(-130)]),
        Q(b, LEAP, torso=-18, head=-6, an=(-108, 1.0), w=-170, shift=(19, -17), expr="grit", fx=[whirl(100)]),
        Q(b, LOW, torso=38, head=-14, an=(36, 1.15), w=44, shift=(24, 0), expr="shout", fx=[("cres", 22, -140, 46, 6.4, -6, -4), ("dust", 22, 0), ("star", 0, -2, 5)]),
        Q(b, DEEP, torso=24, an=(4, 1.2), w=0, shift=(28, 0), expr="shout", fx=[("streak", 6, 0, 26, 0, 4.0), ("star", 5, 0, 5)]),
        Q(b, DEEP, torso=24, an=(4, 1.2), w=0, shift=(28, 0), expr="shout", fx=[("ring", 5, 0, 6)]),
        Q(b, GUARD, torso=-2, an=(70, .7), w=-90, shift=(22, 0)),
        Q(b, GUARD, torso=30, head=14, an=(80, .75), w=-88, shift=(10, 0), expr="closed"), b]
reg("idris", idle_rows(b, blink=6, extra=lambda p, i: mix(p, one_hand=True)), normal, crit, dodge_hop(b, far=13, up=8, lean=-26, an=(0, .8), w=-60), ms=(110, 70, 68, 80))

# ------------------------------------------------------------------------------------------ Varek: blade then spell from the free hand
b = F(4, 0, (84, .92), (24, .66), (104, .99), (66, .94), w=46, expr="focus")
b["who"] = "varek"
b.update(STANCE["varek"])


def palm(p, i):
    return mix(p, fx=[("orb", "far", 2, -1, (2.4, 2.6, 2.8, 3.0, 2.8, 2.6, 2.4, 2.6, 2.8, 2.6)[i], "fx_blue")])


normal = [b, Q(b, GUARD, torso=0, an=(112, .84), w=102, af=(10, .8)),
          Q(b, WIDE, torso=-12, an=(-118, .9), w=-146, af=(-4, .9), shift=(-2, 0), expr="grit"),
          Q(b, WIDE, torso=-6, an=(-92, 1.0), w=-114, af=(20, .85), shift=(-1, 0), expr="grit"),
          Q(b, LUNGE, torso=16, an=(-22, 1.12), w=-18, af=(130, .7), shift=(3, 0), expr="shout", fx=[("cres", 17, -165, -28, 4.2, -2, 0)]),
          Q(b, DEEP, torso=26, an=(36, 1.1), w=48, af=(150, .75), shift=(5, 0), expr="shout", fx=[("cres", 18, -75, 52, 4.8, -5, -2)]),
          Q(b, LUNGE, torso=14, an=(130, .8), w=150, af=(-8, 1.15), shift=(6, 0), expr="shout", fx=[("orb", "far", 4, 0, 4.0, "fx_blue")]),
          Q(b, LUNGE, torso=6, an=(136, .8), w=156, af=(-6, 1.2), shift=(5, 0), expr="shout", fx=[("bolt", 22, 0, 13, "fx_blue", "af"), ("ring", -8, -6, 3, "fx_blue")]),
          Q(b, GUARD, torso=6, an=(104, .86), w=104, shift=(2, 0)), b]
crit = [b, Q(b, GUARD, torso=-2, an=(100, .9), w=80, af=(-30, .8), fx=[("orb", "far", 3, -2, 2.4, "fx_blue")]),
        Q(b, WIDE, torso=-8, an=(120, .9), w=110, af=(-62, .95), expr="grit", fx=[("orb", "far", 2, -4, 3.6, "fx_blue")]),
        Q(b, WIDE, torso=-12, an=(130, .9), w=130, af=(-80, 1.05), shift=(-1, 0), expr="grit", fx=[("orb", "far", 0, -6, 5.0, "fx_blue"), ("dust", 0, 0)]),
        Q(b, CROUCH, torso=14, an=(-130, .8), w=-150, af=(-60, .9), shift=(0, 0), expr="shout", fx=[("orb", "tip", 0, 0, 4.4, "fx_blue")]),
        Q(b, LEAP, torso=-10, an=(-104, 1.05), w=-150, af=(40, .8), shift=(10, -12), expr="shout", fx=[("orb", "tip", 0, 0, 3.6, "fx_blue"), ("speed", 3)]),
        Q(b, FLY, torso=18, an=(-40, 1.15), w=-36, af=(140, .8), shift=(18, -9), expr="shout", fx=[("cres", 20, -170, -36, 5.4, -3, 1, "fx_blue")]),
        Q(b, LUNGE, torso=16, head=-4, an=(18, 1.15), w=26, af=(176, 1.0), shift=(24, 0), expr="shout", fx=[("cres", 22, -110, 48, 6.4, -6, -3, "fx_blue"), ("dust", 22, 0)]),
        Q(b, LUNGE, torso=10, an=(40, 1.05), w=48, af=(168, .95), shift=(24, 0), expr="grit", fx=[("dust", 22, 1)]),
        Q(b, LUNGE, torso=10, an=(140, .8), w=160, af=(-6, 1.2), shift=(23, 0), expr="shout", fx=[("orb", "far", 5, 0, 5.2, "fx_blue")]),
        Q(b, LUNGE, torso=-4, an=(150, .8), w=170, af=(-6, 1.22), shift=(20, 0), expr="shout", fx=[("bolt", 24, 0, 17, "fx_blue", "af"), ("ring", -12, -6, 4, "fx_blue")]),
        Q(b, WIDE, torso=-6, an=(130, .85), w=120, af=(-4, 1.1), shift=(17, 0), fx=[("bolt", 40, 0, 11, "fx_blue", "af")]),
        Q(b, GUARD, torso=4, an=(88, .92), w=50, shift=(8, 0), fx=[("orb", "far", 3, -2, 1.5, "fx_blue")]), b]
reg("varek", idle_rows(b, extra=palm), normal, crit, dodge_hop(b, far=10, up=4, lean=-14, an=(56, .85), w=-6), ms=(100, 72, 72, 80))

# ------------------------------------------------------------------------------------------ Soraya: rises off the ground and fires
b = F(-4, 6, (22, .92), (108, .76), (101, .98), (70, .97), w=-66, expr="focus")
b["who"] = "soraya"
b.update(STANCE["soraya"])
air = dict(ln=(100, .9), lf=(68, .86), plant=False)
orb = lambda r, dx=0, dy=-1: ("orb", "tip", dx, dy, r, "fx_arcane")
normal = [b, Q(b, torso=-4, an=(-4, 1.0), w=-80, af=(120, .85), fx=[orb(2.0)]),
          Q(b, torso=-10, an=(-34, 1.0), w=-88, af=(150, .9), shift=(-1, 0), expr="grit", fx=[orb(3.0)]),
          Q(b, torso=-12, an=(-44, 1.05), w=-94, af=(-30, .9), shift=(-1, 0), expr="grit", fx=[orb(4.2)]),
          Q(b, WIDE, torso=12, an=(-12, 1.1), w=-34, af=(-16, 1.1), shift=(2, 0), expr="shout", fx=[orb(5.0), ("cres", 16, -150, -50, 3.4, -2, 0, "fx_arcane")]),
          Q(b, WIDE, torso=16, an=(2, 1.12), w=-8, af=(-8, 1.15), shift=(2, 0), expr="shout", fx=[("bolt", 34, -2, 13, "fx_arcane"), ("ring", 0, 0, 5, "fx_arcane")]),
          Q(b, WIDE, torso=10, an=(6, 1.05), w=-8, af=(-8, 1.1), shift=(1, 0), expr="shout", fx=[("bolt", 54, -2, 11, "fx_arcane")]),
          Q(b, WIDE, torso=4, an=(16, 1.0), w=-34, af=(40, .9), fx=[orb(1.6)]),
          Q(b, torso=0, an=(14, .94), w=-76), b]
crit = [b, Q(b, CROUCH, torso=8, an=(34, .9), w=-78, expr="closed"),
        Q(b, air, torso=-4, an=(-6, 1.0), w=-80, af=(150, .9), shift=(0, -4), expr="closed", fx=[orb(2.4), ("dust", 0, 0)]),
        Q(b, air, torso=-8, an=(-30, 1.05), w=-80, af=(160, 1.0), shift=(-1, -8), expr="closed", fx=[orb(3.4), ("dust", 0, 1)]),
        Q(b, air, torso=-10, an=(-42, 1.1), w=-80, af=(-160, 1.0), shift=(-1, -11), expr="grit", fx=[orb(4.6, 0, -3), ("ring", 0, -3, 8, "fx_arcane")]),
        Q(b, air, torso=-12, an=(-48, 1.15), w=-78, af=(-130, 1.0), shift=(-1, -13), expr="grit", fx=[orb(6.0, 0, -4)]),
        Q(b, air, torso=-12, an=(-48, 1.15), w=-78, af=(-100, 1.0), shift=(-1, -14), expr="wide", fx=[orb(7.0, 0, -5), ("ring", 0, -5, 11, "fx_arcane")]),
        Q(b, air, torso=14, an=(-10, 1.15), w=-24, af=(-14, 1.15), shift=(2, -12), expr="shout", fx=[orb(6.0, 2, 0), ("cres", 18, -160, -40, 4.4, -2, 0, "fx_arcane")]),
        Q(b, air, torso=22, an=(10, 1.12), w=2, af=(0, 1.15), shift=(0, -11), expr="shout", fx=[("bolt", 36, 0, 22, "fx_arcane"), ("star", 2, 0, 6, "fx_arcane")]),
        Q(b, air, torso=16, an=(14, 1.1), w=0, af=(4, 1.1), shift=(-3, -10), expr="shout", fx=[("bolt", 54, 0, 20, "fx_arcane"), ("ring", 2, 0, 7, "fx_arcane")]),
        Q(b, air, torso=6, an=(24, 1.0), w=-30, af=(40, .9), shift=(-4, -7), fx=[("bolt", 66, 0, 12, "fx_arcane")]),
        Q(b, air, torso=-2, an=(20, .95), w=-70, af=(80, .85), shift=(-2, -3), expr="closed"),
        Q(b, CROUCH, torso=8, an=(24, .9), w=-80, shift=(0, 0), fx=[("dust", 0, 1)]), b]
floatpose = dict(ln=(100, .9), lf=(70, .86))
dod = [b, Q(b, torso=-10, an=(30, .8), w=-70, expr="wide"),
       Q(b, floatpose, plant=False, torso=-20, an=(20, .8), w=-62, af=(150, .9), shift=(-6, -7), expr="wide", fx=[("orb", "far", 0, 0, 2.0, "fx_arcane")]),
       Q(b, floatpose, plant=False, torso=-18, an=(20, .8), w=-64, af=(150, .9), shift=(-11, -9), expr="focus", fx=[("speed", 3)]),
       Q(b, floatpose, plant=False, torso=-8, an=(30, .84), w=-78, shift=(-11, -4)),
       Q(b, torso=0, shift=(-6, 0))]
reg("soraya", idle_rows(b, blink=4, extra=lambda p, i: mix(p, fx=[("orb", "tip", 0, 0, (1.7, 1.8, 2.1, 2.3, 2.1, 1.8, 1.7, 1.8, 2.1, 1.8)[i], "fx_arcane")])),
    normal, crit, dod, death="crumple", ms=(110, 75, 75, 85))

# ------------------------------------------------------------------------------------------ Tamsin: prayer and pillar of light
b = F(5, 5, (14, 1.04), (52, .58), (100, .98), (77, .96), w=-68, expr="focus")
b["who"] = "tamsin"
b.update(STANCE["tamsin"])
g = lambda r, dy=-1: ("orb", "tip", 0, dy, r, "fx_gold")
px_ = 38
normal = [b, Q(b, torso=4, head=10, an=(10, .9), af=(20, .6), w=-90, expr="closed"),
          Q(b, torso=0, head=4, an=(-16, 1.0), af=(0, .62), w=-90, expr="closed", fx=[g(2.0)]),
          Q(b, torso=-8, head=-6, an=(-42, 1.08), af=(-20, .8), w=-82, expr="focus", fx=[g(3.0)]),
          Q(b, torso=-10, head=-6, an=(-48, 1.12), af=(-30, .9), w=-82, expr="grit", fx=[g(3.8, -2), ("pillar", px_, 0, "fx_gold")]),
          Q(b, GUARD, torso=0, head=-4, an=(-36, 1.12), af=(-28, 1.0), w=-68, expr="shout", fx=[g(3.0), ("pillar", px_, 1, "fx_gold")]),
          Q(b, GUARD, torso=-2, head=-6, an=(-30, 1.12), af=(-34, 1.05), w=-62, expr="shout", fx=[("pillar", px_, 2, "fx_gold")]),
          Q(b, WIDE, torso=10, an=(-4, 1.05), af=(10, .9), w=-40, fx=[("pillar", px_, 3, "fx_gold")]),
          Q(b, torso=4, an=(14, .95), w=-74), b]
crit = [b, Q(b, torso=8, head=14, an=(8, .9), af=(14, .55), w=-90, expr="closed"),
        Q(b, KNEEL, torso=10, head=14, an=(2, .92), af=(8, .55), w=-90, expr="closed"),
        Q(b, KNEEL, torso=12, head=16, an=(2, .92), af=(8, .55), w=-90, expr="closed", fx=[g(2.2)]),
        Q(b, KNEEL, torso=0, head=-8, an=(-36, 1.0), af=(0, .7), w=-82, expr="closed", fx=[g(3.4), ("orb", "far", 2, -2, 1.8, "fx_gold")]),
        Q(b, torso=-8, head=-10, an=(-50, 1.15), af=(-60, 1.0), w=-80, expr="wide", fx=[g(4.6, -2), ("ring", 0, -2, 8, "fx_gold")]),
        Q(b, torso=-10, head=-12, an=(-54, 1.18), af=(-80, 1.05), w=-80, shift=(0, -3), plant=False, expr="wide", fx=[g(5.4, -3), ("pillar", 0, 0, "fx_gold")]),
        Q(b, WIDE, torso=14, an=(-16, 1.12), af=(-10, 1.1), w=-40, expr="shout", fx=[g(4.0), ("pillar", px_, 0, "fx_gold")]),
        Q(b, WIDE, torso=18, an=(-4, 1.15), af=(-6, 1.15), w=-24, expr="shout", fx=[("pillar", px_, 2, "fx_gold"), ("star", 3, 0, 5, "fx_gold")]),
        Q(b, WIDE, torso=18, an=(-4, 1.15), af=(-6, 1.15), w=-24, expr="shout", fx=[("pillar", px_ + 8, 2, "fx_gold"), ("ring", 3, 0, 6, "fx_gold")]),
        Q(b, WIDE, torso=14, an=(0, 1.1), af=(0, 1.1), w=-30, fx=[("pillar", px_ + 8, 3, "fx_gold")]),
        Q(b, torso=6, head=8, an=(14, .92), af=(30, .6), w=-80, expr="closed"),
        Q(b, torso=2, head=4, an=(14, .95), af=(50, .6), w=-86, expr="closed", fx=[g(1.4)]), b]
reg("tamsin", idle_rows(b, blink=7), normal, crit, dodge_hop(b, far=9, up=3, lean=-14, an=(14, .8), w=-74), death="crumple", ms=(110, 80, 80, 85))

# ------------------------------------------------------------------------------------------ Wilhelmina: staff taps, thorns erupt
b = F(0, -8, (12, 1.16), (74, .7), (100, .95), (78, .95), w=-76, expr="focus")
b["who"] = "wilhelmina"
b.update(STANCE["wilhelmina"])
tx = 36
normal = [b, Q(b, torso=-2, an=(-6, 1.0), w=-72),
          Q(b, torso=-8, an=(-30, .9), w=-94, af=(110, .75), expr="grit"),
          Q(b, torso=-10, an=(-40, .95), w=-100, af=(130, .75), expr="grit", fx=[("orb", "tip", 0, 0, 2.2, "fx_green")]),
          Q(b, CROUCH, torso=10, an=(40, .95), w=-70, af=(30, .8), expr="shout", fx=[("dust", 14, 0), ("thorns", tx, 0)]),
          Q(b, CROUCH, torso=12, an=(44, .95), w=-62, af=(10, .9), expr="shout", fx=[("thorns", tx, 1), ("dust", 14, 1)]),
          Q(b, CROUCH, torso=12, an=(44, .95), w=-62, af=(6, .95), expr="shout", fx=[("thorns", tx, 2)]),
          Q(b, torso=6, an=(14, 1.0), w=-70, af=(20, .85), fx=[("thorns", tx, 3)]),
          Q(b, torso=2, an=(6, 1.0), w=-72), b]
crit = [b, Q(b, torso=6, head=6, an=(8, .95), af=(20, .6), w=-72, expr="closed"),
        Q(b, torso=2, head=4, an=(2, .95), af=(14, .6), w=-72, expr="closed", fx=[("orb", "tip", 0, 0, 2.0, "fx_green")]),
        Q(b, torso=-8, an=(-24, .9), af=(-20, .85), w=-90, expr="grit", fx=[("orb", "tip", 0, 0, 3.0, "fx_green")]),
        Q(b, torso=-16, head=-10, an=(-58, 1.0), af=(-60, .95), w=-96, shift=(-1, 0), expr="grit", fx=[("orb", "tip", 0, -1, 4.0, "fx_green"), ("ring", 0, -1, 7, "fx_green")]),
        Q(b, torso=-18, head=-10, an=(-66, 1.05), af=(-90, 1.0), w=-100, shift=(-1, -2), plant=False, expr="wide", fx=[("orb", "tip", 0, -2, 5.0, "fx_green")]),
        Q(b, CROUCH, torso=16, an=(46, 1.0), af=(0, .95), w=-58, expr="shout", fx=[("dust", 16, 0), ("star", 0, 0, 3, "fx_green")]),
        Q(b, CROUCH, torso=18, an=(48, 1.0), af=(-6, 1.0), w=-58, expr="shout", fx=[("thorns", 26, 1), ("dust", 16, 1)]),
        Q(b, CROUCH, torso=18, an=(48, 1.0), af=(-8, 1.05), w=-58, expr="shout", fx=[("thorns", 26, 2), ("thorns", 48, 1)]),
        Q(b, CROUCH, torso=18, an=(48, 1.0), af=(-10, 1.05), w=-58, expr="shout", fx=[("thorns", 26, 3), ("thorns", 48, 2)]),
        Q(b, CROUCH, torso=12, an=(44, .95), af=(0, .9), w=-62, fx=[("thorns", 48, 3)]),
        Q(b, torso=6, head=10, an=(12, 1.0), w=-72, expr="closed"),
        Q(b, torso=2, an=(6, 1.0), w=-72, expr="blink"), b]
reg("wilhelmina", idle_rows(b, (0, 0, 0, 0, 1, 1, 1, 1, 0, 0), blink=3), normal, crit, dodge_block(b, arm=(10, .8), far=5, spark=False, an=(-6, .8), w=-66), death="crumple", ms=(140, 90, 85, 100))

# ------------------------------------------------------------------------------------------ Nerys: crouched knife thrower
b = F(16, -8, (100, .80), (36, .78), (122, .84), (56, .82), w=146, oa=-22, expr="focus")
b["who"] = "nerys"
b.update(STANCE["nerys"])


def toss(p, i):
    if i in (3, 4, 5):
        return mix(p, fx=[("knife", 6, (-9, -13, -9)[i - 3], (-60, -90, -130)[i - 3])], wv=False, keep_off=True, an=(40, .75), w=100)
    return p


normal = [b, Q(b, torso=6, an=(130, .8), w=170, af=(10, .9), oa=0),
          Q(b, WIDE, torso=-10, head=4, an=(-140, .9), w=-170, af=(0, 1.0), oa=0, shift=(-2, 0), expr="grit"),
          Q(b, WIDE, torso=-16, head=8, an=(-112, .95), w=-140, af=(-8, 1.0), oa=-8, shift=(-2, 0), expr="grit"),
          Q(b, LOW, torso=32, head=-16, an=(-20, 1.15), w=-10, af=(150, .85), oa=170, shift=(3, 0), expr="shout", wv=False,
            fx=[("knife", 8, -1, 0), ("cres", 14, -160, -30, 3.4, -2, 0)]),
          Q(b, LOW, torso=36, head=-18, an=(14, 1.12), w=20, af=(158, .85), oa=170, shift=(4, 0), expr="shout", wv=False, fx=[("knife", 28, -3, 0)]),
          Q(b, LOW, torso=20, an=(150, .8), w=170, af=(-4, 1.15), oa=0, shift=(4, 0), expr="shout", wv=False, fx=[("knife", 48, -4, 0), ("cres", 13, -120, 20, 3.0, -16, 4)]),
          Q(b, LOW, torso=18, an=(150, .8), af=(10, 1.05), oa=14, shift=(4, 0), wv=False, fx=[("knife", 56, -4, 0)]),
          Q(b, torso=16, an=(132, .82), w=122, shift=(2, 0)), b]
crit = [b, Q(b, CROUCH, torso=26, head=-14, an=(130, .8), w=160, oa=150), Q(b, LOW, torso=34, head=-20, an=(150, .84), w=175, af=(160, .8), oa=170, shift=(-2, 0), expr="grit"),
        Q(b, LOW, torso=38, head=-22, an=(156, .84), w=180, af=(160, .82), oa=180, shift=(-3, 0), expr="grit", fx=[("dust", -9, 0)]),
        Q(b, LEAP, torso=10, an=(-130, .85), w=-160, af=(-50, .9), oa=-90, shift=(2, -13), expr="grit", fx=[("dust", -9, 1)]),
        Q(b, LEAP, torso=-14, head=6, an=(-110, 1.0), w=-130, af=(-80, 1.0), oa=-60, shift=(6, -20), expr="shout"),
        Q(b, LEAP, torso=14, an=(24, 1.15), w=30, af=(150, .9), oa=170, shift=(8, -21), expr="shout", wv=False, fx=[("knife", 9, 5, 30), ("cres", 15, -140, 30, 3.6, -3, -1)]),
        Q(b, LEAP, torso=22, an=(120, .8), w=140, af=(34, 1.15), oa=34, shift=(10, -17), expr="shout", wv=False, fx=[("knife", 24, 18, 32), ("cres", 15, -120, 36, 3.6, -6, -2)]),
        Q(b, LOW, torso=30, head=-16, an=(140, .84), w=170, af=(40, 1.0), oa=40, shift=(10, 0), expr="focus", wv=False, fx=[("knife", 36, 9, 0), ("dust", 0, 0), ("star", 26, 10, 4)]),
        Q(b, LUNGE, torso=30, an=(0, 1.15), w=0, af=(150, .85), oa=170, shift=(24, 0), expr="shout", fx=[("speed", 3), ("cres", 16, -90, 40, 4.4, -4, -1)]),
        Q(b, DEEP, torso=26, an=(-14, 1.2), w=-30, af=(30, 1.1), oa=44, shift=(30, 0), expr="shout", fx=[("cres", 17, -60, 80, 4.4, -8, 3), ("cres", 14, -80, 70, 3.0, -2, -4), ("star", 3, 0, 4)]),
        Q(b, HOP, torso=-12, an=(84, .8), w=36, shift=(20, -8), expr="focus"),
        Q(b, CROUCH, torso=18, shift=(9, 0)), b]
for i_ in range(len(normal)):
    if not normal[i_]["wv"]:
        normal[i_] = mix(normal[i_], keep_off=True)             # only the lead knife is thrown
crit[6] = mix(crit[6], keep_off=True)                           # the second knife follows a frame later
reg("nerys", idle_rows(b, blink=8, extra=toss), normal, crit, dodge_duck(b, far=13, oa=160, an=(130, .82), w=150), ms=(90, 65, 62, 70))

# ------------------------------------------------------------------------------------------ Tobias: low prowl, dash, cross cut
b = F(20, -10, (62, .82), (130, .70), (140, .86), (66, .78), w=-20, expr="focus")
b["who"] = "tobias"
b.update(STANCE["tobias"])
normal = [b, Q(b, CROUCH, torso=24, an=(104, .86), w=76),
          Q(b, LOW, torso=32, head=-18, an=(156, .9), w=178, af=(0, .8), shift=(-2, 0), expr="grit"),
          Q(b, LOW, torso=38, head=-20, an=(150, .9), w=160, af=(10, .8), shift=(2, 0), expr="grit", fx=[("speed", 2)]),
          Q(b, DEEP, torso=36, head=-14, an=(14, 1.15), w=0, af=(160, .85), shift=(12, 0), expr="shout", fx=[("streak", 2, 0, 18, 2, 2.6), ("speed", 3)]),
          Q(b, DEEP, torso=30, head=-12, an=(-6, 1.2), w=-28, af=(165, .85), shift=(15, 0), expr="shout", fx=[("cres", 15, -60, 100, 4.4, -7, 4), ("star", 2, 0, 4)]),
          Q(b, DEEP, torso=28, head=-12, an=(-22, 1.18), w=-46, af=(165, .85), shift=(15, 0), expr="shout", fx=[("cres", 14, -70, 20, 2.6, -6, 5)]),
          Q(b, LOW, torso=24, an=(34, .9), w=6, shift=(12, 0)),
          Q(b, HOP, torso=4, an=(50, .86), w=-4, shift=(5, -5)), b]
crit = [b, Q(b, CROUCH, torso=28, head=-14, an=(104, .8), w=76, expr="closed"),
        Q(b, LOW, torso=40, head=-24, an=(155, .85), w=178, af=(160, .8), shift=(-2, 0), expr="grit"),
        Q(b, LOW, torso=44, head=-26, an=(160, .85), w=182, af=(165, .8), shift=(-3, 0), expr="grit", fx=[("dust", -9, 0)]),
        Q(b, FLY, torso=46, head=-26, an=(150, .9), w=170, af=(0, .9), shift=(11, -3), expr="shout", fx=[("speed", 4), ("dust", -8, 1)]),
        Q(b, FLY, torso=42, head=-22, an=(0, 1.2), w=-4, af=(170, .9), shift=(27, -4), expr="shout", fx=[("streak", 4, 0, 30, -2, 3.6), ("speed", 4)]),
        Q(b, DEEP, torso=28, an=(-24, 1.2), w=-44, af=(160, .9), shift=(36, 0), expr="shout", fx=[("cres", 18, -70, 120, 5.0, -9, 5), ("star", 1, 0, 5)]),
        Q(b, LOW, torso=-4, head=4, an=(-112, 1.0), w=-134, af=(40, .8), shift=(36, 0), expr="grit"),
        Q(b, LOW, torso=34, head=-14, an=(40, 1.12), w=52, af=(150, .8), shift=(36, 0), expr="shout", fx=[("cres", 18, -140, 50, 5.4, -6, -3), ("star", 2, 0, 4)]),
        Q(b, LOW, torso=34, head=-14, an=(60, 1.0), w=80, shift=(36, 0), fx=[("ring", 4, -4, 5)]),
        Q(b, HOP, torso=-8, an=(96, .84), w=104, shift=(27, -10), fx=[("speed", 2)]),
        Q(b, HOP, torso=-14, an=(86, .84), w=60, shift=(15, -9), fx=[("speed", 2)]),
        Q(b, CROUCH, torso=24, shift=(6, 0)), b]
reg("tobias", idle_rows(b, blink=2), normal, crit, dodge_duck(b, far=14), ms=(100, 62, 58, 70))

# ------------------------------------------------------------------------------------------ Pip: planted shot
b = F(2, 0, (104, .8), (66, .92), (98, .98), (70, .90), w=62, expr="focus", draw=0.0)
b["who"] = "pip"
b.update(STANCE["pip"])
aim = dict(af=(-2, 1.0), w=0)


def shot(base, ang, pull, nock=True, fx=(), torso=0, legs=GUARD, expr="focus", shift=(0, 0), plant=None, head=0):
    """Bow arm out along `ang`, drawing hand pulled from the grip back toward the cheek by `pull` 0..1."""
    an = ((ang - 8, .62), (ang - 40, .30), (ang + 215, .30), (ang + 196, .50))[min(3, int(pull * 3 + .5))]
    if not nock and pull == 0:
        an = (ang + 200, .46)                                     # follow-through: the loosing hand stays back
    kw = dict(torso=torso, head=head, af=(ang, 1.16), w=ang, an=an, draw=pull, arrow=nock, fx=list(fx), expr=expr, shift=shift)
    p = Q(base, legs, **kw)
    if plant is not None:
        p["plant"] = plant
    return p


normal = [b, shot(b, 14, 0.0), shot(b, 0, .35, legs=WIDE), shot(b, -2, .7, legs=WIDE, torso=-4),
          shot(b, -3, 1.0, legs=WIDE, torso=-6, expr="grit"), shot(b, -3, 1.0, legs=WIDE, torso=-7, expr="grit"),
          shot(b, -3, 0.0, False, [("arrow", 16, 0, 0), ("star", -2, 0, 2)], legs=WIDE, torso=-8, expr="shout", shift=(-1, 0)),
          shot(b, 2, 0.0, False, [("arrow", 40, 1, 0)], legs=WIDE, torso=-4),
          shot(b, 20, 0.0, False, legs=dict(plant=True)), b]          # back on the ready stance's own feet
crit = [b, Q(b, CROUCH, torso=10, an=(-130, .5), af=(70, .9), w=60), shot(b, 20, 0.0, legs=CROUCH, torso=8),
        shot(b, 4, .35, legs=WIDE, torso=4), shot(b, 0, .7, legs=WIDE, torso=0, expr="grit"),
        shot(b, -2, 1.0, legs=WIDE, torso=-4, expr="grit", fx=[("orb", "far", 7, 0, 1.6, "fx_gold")]),
        shot(b, -2, 1.0, legs=WIDE, torso=-6, expr="grit", fx=[("orb", "far", 7, 0, 2.8, "fx_gold"), ("ring", 0, 0, 6, "fx_gold")]),
        shot(b, -2, 1.0, legs=WIDE, torso=-8, expr="grit", fx=[("orb", "far", 7, 0, 4.0, "fx_gold")]),
        shot(b, -2, 0.0, False, [("arrow", 20, 0, 0), ("streak", 28, 0, 24, 0, 2.4, "fx_gold"), ("star", 0, 0, 5, "fx_gold")], torso=-14, legs=WIDE, expr="shout", shift=(-3, 0)),
        shot(b, 0, 0.0, False, [("arrow", 48, 0, 0), ("streak", 52, 0, 28, 0, 2.0, "fx_gold"), ("ring", 2, 0, 6, "fx_gold")], torso=-14, legs=WIDE, expr="shout", shift=(-5, 0)),
        shot(b, 6, 0.0, False, [("streak", 62, 0, 16, 0, 1.2, "fx_gold")], torso=-8, legs=WIDE, shift=(-5, 0)),
        shot(b, 24, 0.0, False, torso=-2, legs=CROUCH, shift=(-4, 0), expr="wide"),
        Q(b, GUARD, torso=-2, shift=(-2, 0), expr="blink"), b]
reg("pip", idle_rows(b, blink=5), normal, crit, dodge_duck(b, far=9, af=(24, .9), w=30, draw=0.0), ms=(95, 75, 75, 75))

# ------------------------------------------------------------------------------------------ Maren: kneeling double shot
b = F(6, 0, (100, .82), (30, 1.06), (116, .93), (62, .93), w=20, expr="focus", draw=0.0)
b["who"] = "maren"
b.update(STANCE["maren"])
normal = [b, shot(b, 6, 0.0, legs=CROUCH, torso=8), shot(b, 0, .5, legs=KNEEL, torso=4), shot(b, -2, 1.0, legs=KNEEL, expr="grit"),
          shot(b, -2, 0.0, False, [("arrow", 18, 0, 0), ("star", -2, 0, 2)], legs=KNEEL, torso=-3, expr="shout"),
          shot(b, 0, .35, legs=KNEEL, fx=[("arrow", 50, 0, 0)]), shot(b, -6, 1.0, legs=KNEEL, torso=-3, expr="grit"),
          shot(b, -6, 0.0, False, [("arrow", 22, -2, -6), ("star", -2, 0, 2)], legs=KNEEL, torso=-5, expr="shout"),
          shot(b, 14, 0.0, False, [("arrow", 52, -6, -6)], legs=CROUCH, torso=6), b]
crit = [b, Q(b, LOW, torso=24, head=-14, an=(130, .8), af=(40, .9), w=20), Q(b, LOW, torso=30, head=-18, an=(150, .8), af=(30, .9), w=10, shift=(-4, 0), fx=[("speed", 3)]),
        shot(b, 0, .5, legs=KNEEL, torso=6, shift=(-8, 0)), shot(b, 0, 1.0, legs=KNEEL, shift=(-8, 0), expr="grit"),
        shot(b, 0, 0.0, False, [("arrow", 20, 0, 0)], legs=KNEEL, shift=(-8, 0), expr="shout"),
        shot(b, -10, .7, legs=KNEEL, shift=(-8, 0), fx=[("arrow", 48, 0, 0)], expr="grit"),
        shot(b, -12, 0.0, False, [("arrow", 20, -4, -12)], legs=KNEEL, shift=(-8, 0), expr="shout"),
        shot(b, 8, .7, legs=KNEEL, shift=(-8, 0), fx=[("arrow", 46, -10, -12)], expr="grit"),
        shot(b, 6, 1.0, legs=WIDE, torso=-8, shift=(-8, 0), fx=[("orb", "far", 7, 1, 2.0, "fx_green")], expr="grit"),
        shot(b, 6, 0.0, False, [("arrow", 20, 2, 6), ("arrow", 18, -5, -4), ("arrow", 16, 9, 14), ("star", 0, 0, 4)], legs=WIDE, torso=-12, shift=(-10, 0), expr="shout"),
        shot(b, 8, 0.0, False, [("arrow", 50, 6, 6), ("arrow", 46, -8, -4), ("arrow", 42, 17, 14)], legs=WIDE, torso=-8, shift=(-10, 0)),
        Q(b, CROUCH, torso=12, shift=(-5, 0)), b]
reg("maren", idle_rows(b, blink=6), normal, crit, dodge_hop(b, far=15, up=2, lean=-8, af=(10, 1.0), w=0, an=(150, .8), draw=0.0), ms=(100, 72, 70, 75))

# ------------------------------------------------------------------------------------------ Ysolde: sky shot, falling frost
b = F(-2, 0, (110, .86), (36, 1.08), (95, 1.0), (64, .99), w=-14, expr="focus", draw=0.0)
b["who"] = "ysolde"
b.update(STANCE["ysolde"])
sx = 44
normal = [b, shot(b, 10, 0.0), shot(b, -20, .35, torso=-6), shot(b, -38, .7, torso=-10, legs=WIDE),
          shot(b, -48, 1.0, torso=-14, legs=WIDE, expr="grit", fx=[("orb", "far", 5, -6, 1.8, "fx_ice")]),
          shot(b, -48, 0.0, False, [("arrow", 14, -15, -48), ("star", -2, 0, 3, "fx_ice")], torso=-16, legs=WIDE, expr="shout"),
          shot(b, -40, 0.0, False, [("shards", sx, 0, "fx_ice")], torso=-12, legs=WIDE),
          shot(b, -20, 0.0, False, [("shards", sx, 1, "fx_ice")], torso=-6, legs=GUARD),
          shot(b, 16, 0.0, False, [("shards", sx, 3, "fx_ice")], legs=GUARD), b]
crit = [b, Q(b, CROUCH, torso=12, an=(-130, .5), af=(60, .9), w=50, draw=0.0),
        shot(b, -10, .35, torso=0, legs=CROUCH),
        shot(b, -34, .7, torso=-10, legs=HOP, shift=(-3, -8), plant=False, expr="grit", fx=[("dust", 0, 0)]),
        shot(b, -52, 1.0, torso=-16, legs=HOP, shift=(-7, -15), plant=False, expr="grit", fx=[("orb", "far", 5, -6, 2.4, "fx_ice")]),
        shot(b, -56, 1.0, torso=-20, legs=HOP, shift=(-9, -18), plant=False, expr="grit", fx=[("orb", "far", 5, -7, 4.0, "fx_ice"), ("ring", 0, -4, 8, "fx_ice")]),
        shot(b, -56, 0.0, False, [("arrow", 14, -20, -56), ("streak", 20, -28, 24, -56, 3.4, "fx_ice"), ("star", 0, 0, 5, "fx_ice")], torso=-22, legs=HOP, shift=(-11, -18), plant=False, expr="shout"),
        shot(b, -46, 0.0, False, [("shards", sx, 0, "fx_ice")], torso=-14, legs=HOP, shift=(-12, -12), plant=False),
        shot(b, -20, 0.0, False, [("shards", sx, 1, "fx_ice"), ("shards", sx + 20, 0, "fx_ice")], torso=0, legs=CROUCH, shift=(-12, 0)),
        shot(b, -6, 0.0, False, [("shards", sx, 2, "fx_ice"), ("shards", sx + 20, 1, "fx_ice")], torso=4, legs=CROUCH, shift=(-12, 0)),
        shot(b, 10, 0.0, False, [("shards", sx, 3, "fx_ice"), ("shards", sx + 20, 2, "fx_ice")], legs=GUARD, shift=(-12, 0)),
        shot(b, 30, 0.0, False, [("shards", sx + 20, 3, "fx_ice")], legs=GUARD, shift=(-9, 0), expr="blink"),
        Q(b, GUARD, shift=(-4, 0)), b]
reg("ysolde", idle_rows(b, (0, 0, 0, 1, 1, 1, 1, 0, 0, 0), blink=4), normal, crit, dodge_hop(b, far=13, up=9, lean=-24, af=(40, .9), w=36, an=(120, .8), draw=0.0), ms=(115, 80, 75, 80))


# ====================================================================================================== shared hit and death
# how each takes a hit: braced behind steel, whipped back off a light stance, folded up (the frail), or staggering
BRACED = ("brisa", "darius", "leif", "halden", "ragnar", "idris", "varek")
FRAIL = ("soraya", "tamsin", "wilhelmina")
WHIPPED = ("ilsa", "kaida", "nerys", "tobias", "pip", "ysolde")


def hurt_poses(base):
    """recoil, deeper, recovering."""
    who = base.get("who")
    low = base["w"] is None

    def h(torso, head, an, af, ln, lf, sx, **kw):
        d = dict(torso=base["torso"] + torso, head=head, an=an, af=af, ln=ln, lf=lf, shift=(sx, 0), plant=True, expr="pain",
                 w=an[0] + 18, fx=[], draw=0.0, arrow=False, oa=an[0] + 30, wv=True, bob=0, lag_head=0, lag_hand=0, sway=0, one_hand=False,
                 post=False)
        d.update(kw)
        return mix(base, **d)
    settle = None if low else base["w"] + 20
    if who in BRACED:                                   # chin down, weapon held, the heels slide
        keep = None if low else base["w"] + (12 if who == "halden" else -14)
        return [h(-10, 6, (118, .78), (4, .74), (124, .88), (58, .86), -3, w=keep, oa=keep, lag_head_x=1),
                h(-14, 10, (126, .74), (-8, .70), (130, .84), (60, .82), -5, w=keep, oa=keep, bob=1),
                h(-4, 8, (112, .82), (28, .78), (118, .90), (64, .90), -4, expr="grit", w=settle, bob=2)]
    if who in FRAIL:                                    # doubles over, knees giving, the staff almost lost
        sag = None if low else base["w"] + 34
        return [h(-12, -10, (96, .74), (58, .66), (104, .88), (74, .86), -2, w=sag, oa=sag),
                h(14, 22, (80, .80), (70, .60), (112, .76), (66, .72), -4, w=sag, oa=sag, bob=2),
                h(20, 16, (62, .82), (64, .64), (110, .80), (68, .78), -4, expr="wince", w=settle, bob=3)]
    if who in WHIPPED:                                  # head snaps back, a leg comes up, hair and cloth whip forward
        return [h(-26, -16, (160, .94), (-18, .92), (104, .96), (34, .80), -4, lag_head_x=-1),
                h(-34, -20, (186, .96), (-44, .94), (92, .98), (18, .86), -7, plant=False, shift=(-7, -3)),
                h(-14, -2, (130, .84), (30, .84), (122, .86), (56, .86), -5, expr="wince", w=settle, bob=1)]
    return [h(-18, -8, (152, .9), (24, .82), (118, .94), (62, .96), -3),
            h(-24, -10, (172, .9), (2, .86), (124, .93), (66, .98), -5),
            h(-12, -4, (126, .86), (48, .84), (114, .95), (68, .96), -3, expr="wince", w=96 if low else base["w"] + 20)]


def death_poses(base, style):
    h = dict(fx=[], draw=0.0, arrow=False, wv=False, bob=0, one_hand=False, post=False)      # wv False: the weapon has left the hand
    if style == "crumple":
        return [mix(base, torso=8, head=14, an=(70, .75), af=(80, .7), shift=(-1, 0), expr="pain", w=-40, air_lift=0.35, **h, **KNEEL),
                mix(base, torso=40, head=18, an=(80, .9), af=(60, .9), shift=(0, 0), expr="closed", w=20, air_lift=0.65, **h, **KNEEL)]
    return [mix(base, torso=-38, head=-12, an=(-150, .9), af=(-20, .9), ln=(62, .9), lf=(30, .88), shift=(-6, -8), plant=False, expr="pain", w=-165,
                oa=-40, air_lift=0.7, **h),
            mix(base, torso=-62, head=-10, an=(-124, 1.0), af=(-54, .95), ln=(38, .9), lf=(6, .88), shift=(-11, -7), plant=False, expr="wince", w=-110,
                oa=-60, air_lift=1.0, **h)]
