"""cast2 signature attacks: every character's own attack and critical (rows 1 and 2), keyed by roster key.

Shared rules (moves.py): every clip starts and ends on the ready pose; a melee weapon tip ends PAST px beyond the
enemy's centre on the contact frame (solve); hold, then snap; a spark marks each hit (sheet json hit_frames).
The physicality is stretched on purpose: leaps far higher than a body could, flips (the `roll` key), a dive from out
of the frame, afterimage dashes, ground quakes, and rune circles for anyone who uses magic.
What differs per character is the approach (run, march, creep, dash, leap, flip, stay), the cut, the number of hits,
the wind-up and the effect.
"""
from __future__ import annotations

from .moves import HOP, KNEEL, LUNGE_LEGS, P, run_back, run_in, solve
from .anim import ENEMY, slot_reach
from .stances import POINT, strike

STEP_A = dict(hip_n=22, knee_n=16, hip_f=-16, knee_f=30, foot_f=10)
STEP_B = dict(hip_n=-14, knee_n=30, hip_f=22, knee_f=14, foot_n=10)
CROUCH = dict(lean=26, hip_n=40, knee_n=80, hip_f=-10, knee_f=90, foot_n=-20, foot_f=30)
CREEP_A = dict(lean=28, hip_n=50, knee_n=70, hip_f=-4, knee_f=96, foot_n=-10, foot_f=30)
CREEP_B = dict(lean=28, hip_n=10, knee_n=96, hip_f=36, knee_f=70, foot_n=20, foot_f=-6)
AIRBORNE = dict(hip_n=40, knee_n=80, hip_f=-10, knee_f=60, air=True)
TUCK = dict(lean=20, head=8, hip_n=100, knee_n=135, hip_f=88, knee_f=130, foot_n=30, foot_f=30)
LAND = dict(lean=28, hip_n=60, knee_n=100, hip_f=-12, knee_f=104, foot_n=-34, foot_f=30)      # a deep landing crouch
SPRING = dict(lean=8, hip_n=-12, knee_n=8, hip_f=-34, knee_f=24, foot_n=50, foot_f=56)        # take-off, toes pointed


# ---------------------------------------------------------------------------------------------- helpers
def walk_in(hit, arm, n=4, ms=140, frac=0.86, lean=6.0, x0=0.0):
    """a march: no flight phase, the feet swap each step"""
    keys = []
    for i in range(n):
        st = STEP_A if i % 2 == 0 else STEP_B
        keys.append((P(arm, st, x=x0 + (hit * frac - x0) * (i + 1) / n, lean=lean), ms, "smooth" if i else "slow"))
    return keys


def walk_back(r, hit, n=3, ms=140):
    keys = []
    for i in range(n):
        st = STEP_B if i % 2 == 0 else STEP_A
        keys.append((P(r, st, x=hit * (1 - (i + 1) / (n + 0.6)), lean=r.get("lean", 4) - 2), ms, "smooth"))
    return keys + [(dict(r), 140, "smooth")]


def creep_in(hit, arm, n=3, ms=160, frac=0.8):
    keys = []
    for i in range(n):
        st = CREEP_A if i % 2 == 0 else CREEP_B
        keys.append((P(arm, st, x=hit * frac * (i + 1) / n), ms, "smooth"))
    return keys


def fxs(keys, *fx):
    """add effects to every key of a run of keys (speed lines and afterimages on a dash)"""
    return [(P(k, fx=tuple(k.get("fx", ())) + fx), ms, e) for k, ms, e in keys]


def fast(keys, ms):
    return [(k, ms, e) for k, _, e in keys]


def bolt_keys(pose, t=(0.3, 0.65, 1.0), name="bolt"):
    return [(P(pose, fx=("%s%.2f" % (name, u),)), 40, "hold") for u in t]


def bloom(pose, crit=False, extra=()):
    b = [("burst1",), ("burst2", "spark"), ("burst3",), ("burst4",)]
    if crit:
        b[1] = ("burst2", "spark", "flash")
    return [(P(pose, fx=f + tuple(extra)), 40 if k < 3 else 80, "hold") for k, f in enumerate(b)]


def quake(pose, crit=False, at=4, hold=200):
    """a blow that cracks the ground: spark and the first ring, then the ring spreads"""
    first = ("spark", "quake1", "edust1", "at%d" % at) + (("flash",) if crit else ())
    return [(P(pose, fx=first), 40, "snap"), (P(pose, fx=("quake2", "edust2")), 40, "hold"),
            (P(pose, fx=("quake3", "edust3")), 80, "hold"), (P(pose), hold, "hold")]


def land(pose, ms=40, hold=80):
    """touch down in a crouch with dust at the feet"""
    return [(P(pose, fx=("dust1",)), ms, "snap"), (P(pose, fx=("dust2",)), 40, "hold"), (P(pose, fx=("dust3",)), hold, "hold")]


def arc(x0, x1, apex, n, fn, y0=0.0, y1=0.0, ms=40, skip_last=False):
    """keys along a jump: x from x0 to x1, y from y0 to y1 with `apex` px of extra height; fn(u, x, y) -> pose"""
    keys = []
    for i in range(1, n + 1 - (1 if skip_last else 0)):
        u = i / n
        keys.append((fn(u, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + 4 * apex * u * (1 - u)), ms, "linear"))
    return keys


def flip(x0, x1, apex, turns, arm, n=6, y0=0.0, y1=0.0, fx=("ghost",), tuck=TUCK, out=AIRBORNE):
    """a somersault along a jump arc: turns -1 = a front flip, +1 = a back flip. Every key is one frame, so the
    roll never interpolates backward; the last key comes out of the tuck, upright."""
    def fn(u, x, y):
        if u >= 1:
            return P(arm, out, x=x, y=y, roll=0.0, air=True)
        return P(arm, tuck, x=x, y=y, roll=turns * 360 * u, air=True, fx=fx)
    return arc(x0, x1, apex, n, fn, y0, y1)


def start(r):
    return [(dict(r), 0, "smooth")]


def tip_rel(d, pose):
    """the weapon tip relative to the root on the ground line, with x = y = 0 (screen px, y down)"""
    from .anim import draw
    from .body import STAND
    p = dict(STAND, **{k: v for k, v in dict(pose, x=0.0, y=0.0).items() if k in STAND})
    _, blade, _, _ = draw(d, p, 200, 104, 40)
    return blade[1][0] - 40, blade[1][1] - 100


def charge(n, ms=80):
    """a rune circle drawn on the ground under the caster, stage by stage"""
    return [("circle%d" % k,) for k in range(1, n + 1)], ms


# ---------------------------------------------------------------------------------------------- spear and shield
def brisa(d, r, crit):
    """attack: a sprint behind the shield, a shield bash, then the spear overhand over the rim.
    critical: a crouch, a leap straight up out of the picture, a dive spear-first onto the enemy that cracks the
    ground, and a back flip off it"""
    shield = dict(grip2=0, sh_f=62, el_f=40, ab_f=8)
    cover = dict(shield, sh_n=150, el_n=120, w=-6, lean=10)
    cocked = P(LUNGE_LEGS, shield, lean=8, sh_n=160, el_n=140, w=-4, knee_n=50)
    jab = P(LUNGE_LEGS, shield, sh_n=118, el_n=18, w=-12, lean=20)
    hit = solve(d, jab)
    if not crit:
        bash = P(LUNGE_LEGS, cover, lean=26, sh_f=80, el_f=4, ab_f=4)
        hb = ENEMY - 3 - slot_reach(d, bash, "shield")
        keys = start(r) + [(P(r, cover), 120, "smooth"), (P(r, cover, x=-3), 160, "hold"),
                           *fxs(run_in(d, hb, cover), "speed"),
                           (P(bash, x=hb, fx=("spark", "at4", "edust1")), 40, "snap"), (P(bash, x=hb, fx=("edust2",)), 80, "hold"),
                           (P(cocked, x=min(hb, hit) - 3), 120, "smooth"), (P(cocked, x=min(hb, hit) - 4), 80, "hold"),
                           (P(jab, x=hit, fx=("smear",)), 40, "snap"), (P(jab, x=hit, fx=("spark",)), 80, "hold"),
                           (P(jab, x=hit), 120, "hold"), (P(cocked, x=hit - 3), 120, "smooth")]
        return keys + walk_back(r, hit, n=3, ms=110)
    dive = P(shield, lean=34, head=4, sh_n=50, el_n=10, w=-62, hip_n=-30, knee_n=70, hip_f=-44, knee_f=56, foot_n=40,
             foot_f=50, air=True)                        # pitched into the dive, legs trailing up behind
    tx, ty = tip_rel(d, dive)
    xd, yd = ENEMY + 1 - tx, ty + 22                     # the spear point lands in the enemy's middle
    crouch = P(r, LAND, cover)
    keys = start(r) + [(crouch, 160, "smooth"), (P(crouch, fx=("glint",)), 240, "hold"),
                       (P(SPRING, cover, x=4, y=14, air=True, fx=("dust1",)), 40, "snap"),
                       (P(SPRING, cover, x=10, y=48, air=True, fx=("dust2", "ghost")), 40, "linear"),
                       (P(SPRING, cover, x=16, y=96, air=True, fx=("dust3", "ghost")), 40, "linear"),
                       (P(SPRING, cover, x=20, y=150, air=True), 40, "linear"),
                       (P(SPRING, cover, x=20, y=150, air=True), 360, "hold"),          # gone above the picture
                       (P(dive, x=xd - 12, y=yd + 80, fx=("glint", "fall")), 40, "hold"),
                       (P(dive, x=xd - 5, y=yd + 38, fx=("ghost", "fall")), 40, "linear"),
                       (P(dive, x=xd, y=yd, fx=("ghost", "fall")), 40, "linear"),
                       *quake(P(dive, x=xd, y=yd), crit=True, at=-4, hold=160)]
    keys += flip(xd, 0, 26, 1, cover, n=7, y0=yd)
    return keys + land(P(r, LAND, cover, x=0)) + [(dict(r), 200, "smooth")]


# ---------------------------------------------------------------------------------------------- sword and kite shield
def darius(d, r, crit):
    """attack: a heavy march under the raised shield, a shield bash, then the sword over it in a ground-cracking cleave.
    critical: a holy circle under him and a lit blade, a charge, a shield slam, a rising cut that carries him into
    the air, and a cleave from above"""
    guard = dict(sh_f=74, el_f=64, ab_f=6, sh_n=40, el_n=80, w=70, lean=8)
    raise_ = P(guard, sh_n=158, el_n=40, w=150, lean=-4, knee_n=24, knee_f=30)
    cleave = strike(d, P(LUNGE_LEGS, lean=24, sh_n=70, el_n=6, w=-24))
    hit = solve(d, cleave)
    bash = P(LUNGE_LEGS, lean=28, sh_f=76, el_f=2, ab_f=2, sh_n=-30, el_n=60, w=-150, head=6)
    hb = ENEMY - 3 - slot_reach(d, bash, "shield")               # the shield's face meets the enemy's front
    if not crit:
        keys = start(r) + [(P(r, guard), 200, "smooth"), *walk_in(hb, guard, n=4, ms=150, lean=8),
                           (P(bash, x=hb, fx=("spark", "at4", "edust1")), 40, "snap"), (P(bash, x=hb, fx=("edust2",)), 120, "hold"),
                           (P(raise_, x=hit - 3), 160, "smooth"), (P(raise_, x=hit - 3), 160, "hold"),
                           (P(cleave, x=hit, fx=("smear",)), 40, "snap"), *quake(P(cleave, x=hit, lean=28, knee_n=50))]
        return keys + walk_back(r, hit, n=3, ms=150)
    rise = strike(d, P(LUNGE_LEGS, lean=12, sh_n=84, el_n=6, w=12))
    up = P(AIRBORNE, guard, sh_n=160, el_n=30, w=120, lean=-6)
    low = P(LUNGE_LEGS, lean=26, sh_n=-10, el_n=20, w=-80, sh_f=50, el_f=60, knee_n=56)
    hr = solve(d, rise)
    holy = P(r, guard, sh_n=96, el_n=56, w=90, lean=-2, head=-6)
    keys = start(r) + [(holy, 160, "smooth")]
    keys += [(P(holy, fx=("circle%d" % k, "aura")), 80, "hold") for k in (1, 2, 3, 4)]
    keys += [(P(holy, fx=("circle4", "aura", "glint")), 200, "hold"),
             *fxs(run_in(d, hb, guard), "speed"), (P(bash, x=hb, fx=("spark", "at4", "edust1")), 40, "snap"),
             (P(bash, x=hb, fx=("edust2",)), 80, "hold"), (P(low, x=hr - 4), 80, "smooth"),
             (P(rise, x=hr, fx=("smear", "aura")), 40, "snap"), (P(rise, x=hr, y=6, air=True, fx=("spark", "aura")), 40, "hold"),
             (P(up, x=hr - 2, y=13, fx=("smear", "aura")), 80, "snap"), (P(up, x=hr - 4, y=16, fx=("aura", "glint")), 120, "hold"),
             (P(cleave, x=hit, y=8, air=True, fx=("smear", "aura")), 40, "snap"),
             *quake(P(cleave, x=hit, lean=30, knee_n=60), crit=True, hold=240)]
    return keys + walk_back(r, hit, n=3, ms=140)


# ---------------------------------------------------------------------------------------------- sword and round shield
def leif(d, r, crit):
    """attack: a dash so fast it leaves afterimages, a flat sweep, and a hopping spin back the other way.
    critical: a rising cut that throws him into the air, two cuts up there, and a plunge back to the ground"""
    back = dict(twist=-34, sh_n=-40, el_n=24, w=196, sh_f=60, el_f=30, lean=12)
    sweep = strike(d, P(LUNGE_LEGS, twist=14, sh_n=86, el_n=4, w=2))
    after = P(sweep, twist=34, sh_n=60, el_n=30, ab_n=30, w=-60, lean=20)
    hit = solve(d, sweep)
    if not crit:
        keys = start(r) + [(P(r, back), 120, "smooth"), (P(r, back, x=-2), 160, "hold")]
        keys += fxs(fast(run_in(d, hit, back), 60), "speed", "ghost")
        keys += [(P(sweep, x=hit, fx=("smear", "ghost")), 40, "snap"), (P(sweep, x=hit, fx=("spark",)), 80, "hold"),
                 (P(after, x=hit + 2, fx=("smear",)), 40, "snap"), (P(after, x=hit + 2), 80, "hold"),
                 (P(back, AIRBORNE, x=hit, y=8, twist=-40), 80, "smooth"),
                 (P(sweep, x=hit + 1, fx=("smear",)), 40, "snap"), (P(sweep, x=hit + 1, fx=("spark", "at6")), 80, "hold"),
                 (P(after, x=hit + 2, fx=("smear",)), 40, "snap"), (P(after, x=hit + 2), 160, "hold")]
        return keys + run_back(d, r, hit)
    low = P(LUNGE_LEGS, lean=28, sh_n=-20, el_n=10, w=-80, knee_n=60)
    rise = strike(d, P(LUNGE_LEGS, lean=8, sh_n=120, el_n=10, w=60))
    hr = solve(d, rise)
    a_dn = strike(d, P(AIRBORNE, lean=22, sh_n=78, el_n=4, w=-20))
    a_up = P(a_dn, sh_n=140, el_n=20, w=100, lean=6)
    down = strike(d, P(LUNGE_LEGS, lean=24, sh_n=74, el_n=4, w=-14))
    hd = solve(d, down)
    xa = solve(d, a_dn)
    keys = start(r) + [(P(r, back, fx=("glint",)), 160, "smooth"), (P(r, back, x=-3, fx=("glint",)), 240, "hold"),
                       *fxs(fast(run_in(d, hr - 6, back), 60), "speed", "ghost"), (P(low, x=hr - 4), 60, "smooth"),
                       (P(rise, x=hr, fx=("smear",)), 40, "snap"), (P(rise, x=hr, y=10, air=True, fx=("spark", "at6")), 40, "hold"),
                       (P(AIRBORNE, a_up, x=xa - 2, y=22, fx=("ghost",)), 80, "smooth"), (P(AIRBORNE, a_up, x=xa, y=25), 80, "hold"),
                       (P(a_dn, x=xa, y=28, fx=("smear",)), 40, "snap"), (P(a_dn, x=xa, y=27, fx=("spark", "at-8")), 40, "hold"),
                       (P(AIRBORNE, a_up, x=xa, y=23, fx=("smear",)), 40, "snap"), (P(AIRBORNE, a_up, x=xa, y=21), 80, "hold"),
                       (P(down, x=hd, y=6, air=True, fx=("smear", "ghost")), 40, "snap"),
                       *quake(P(down, x=hd, knee_n=60, lean=28), crit=True)]
    return keys + run_back(d, r, hd)


# ---------------------------------------------------------------------------------------------- longsword
def corin(d, r, crit):
    """attack: from a low hanging guard, a run and a rising cut that carries him up into the air.
    critical: eyes shut, stillness, then one blur through the enemy; he holds the finish with his back to it, and
    only then do the cuts open on the enemy"""
    low = dict(sh_n=-8, el_n=20, w=-70, lean=12, knee_n=24, knee_f=30)
    cut = strike(d, P(LUNGE_LEGS, sh_n=96, el_n=4, w=34, lean=10))
    up = P(AIRBORNE, cut, sh_n=128, el_n=20, w=56, lean=-2, hip_n=10, knee_n=30, hip_f=-20, knee_f=40)
    hit = solve(d, cut)
    if not crit:
        keys = start(r) + [(P(r, low), 160, "smooth"), (P(r, low, x=-3), 220, "hold"), *fxs(run_in(d, hit, low), "speed"),
                           (P(cut, x=hit, fx=("smear",)), 40, "snap"), (P(cut, x=hit, y=4, air=True, fx=("smear", "spark", "at-4")), 40, "hold"),
                           (P(up, x=hit + 4, y=14, fx=("smear", "ghost")), 40, "snap"), (P(up, x=hit + 6, y=19, fx=("ghost",)), 80, "smooth"),
                           (P(up, x=hit + 6, y=20), 120, "hold"), (P(up, x=hit + 4, y=8), 120, "slow"),
                           *land(P(LAND, up, x=hit + 3, sh_n=60, el_n=20, w=-40))]
        return keys + walk_back(r, hit + 3, n=3, ms=130)
    sheath = P(r, lean=10, head=10, blink=1, sh_n=-20, el_n=60, w=-170, twist=-20, knee_n=30, knee_f=36, hip_n=10)
    flat = strike(d, P(LUNGE_LEGS, lean=30, sh_n=88, el_n=2, w=-2, twist=20, knee_n=60))
    hf = solve(d, flat)
    fin = P(flat, x=ENEMY + 14, sh_n=60, el_n=10, ab_n=40, w=-40, lean=32, twist=40, head=10, blink=1)
    keys = start(r) + [(sheath, 200, "smooth"), (P(sheath, fx=("glint",)), 480, "hold"), (P(sheath, blink=0), 80, "hold"),
                       (P(flat, x=hf * 0.5, lean=34, fx=("ghost", "speed")), 40, "snap"),
                       (P(flat, x=hf, fx=("smear", "ghost", "speed")), 40, "linear"),
                       (P(fin, fx=("ghost", "speed")), 40, "snap"), (P(fin, fx=("ghost",)), 40, "hold"),
                       (dict(fin), 280, "hold"),
                       (P(fin, fx=("slashes1", "spark", "at-8")), 40, "hold"), (P(fin, fx=("slashes2", "spark", "at6")), 40, "hold"),
                       (P(fin, fx=("slashes3", "spark", "flash")), 80, "hold"), (P(fin, fx=("slashes3", "burst3")), 80, "hold"),
                       (P(fin, fx=("burst4",)), 80, "hold"), (P(fin, blink=0, w=-100, sh_n=20), 200, "smooth")]
    return keys + walk_back(r, ENEMY + 14, n=4, ms=120)


# ---------------------------------------------------------------------------------------------- rapier
def ilsa(d, r, crit):
    """attack: two quick advances, a balestra (a jump forward) and a long lunge that leaves afterimages.
    critical: a salute, a fleche at a run, then a storm of thrusts too fast to follow and a final lunge"""
    wind = P(r, lean=-6, hip_n=4, hip_f=-24, knee_n=26, knee_f=34, sh_n=-30, el_n=120, sh_f=20, el_f=60, ab_f=30, w=8)
    lunge = strike(d, P(LUNGE_LEGS, sh_n=85, el_n=2, sh_f=-46, el_f=14, ab_f=24, w=1, lean=22, hip_n=66, hip_f=-50, knee_f=0))
    guard = dict(sh_n=30, el_n=78, sh_f=-34, el_f=80, ab_f=18, w=6)
    hit = solve(d, lunge)
    if not crit:
        keys = start(r) + [(P(wind, x=-3), 120, "smooth"), (P(wind, x=-4), 120, "hold")]
        for i, f in enumerate((0.25, 0.5)):
            keys += [(P(r, guard, HOP, x=hit * f - 4, y=3), 80, "smooth"), (P(r, guard, x=hit * f, knee_n=20, knee_f=26), 60, "snap")]
        keys += [(P(r, guard, SPRING, x=hit * 0.7, y=12, air=True), 80, "smooth"), (P(r, guard, AIRBORNE, x=hit - 16, y=10), 80, "smooth"),
                 (P(r, guard, x=hit - 14, knee_n=30, knee_f=30), 40, "snap"),
                 (P(lunge, x=hit, fx=("smear", "ghost", "speed")), 40, "snap"), (P(lunge, x=hit, fx=("spark", "ghost")), 80, "hold"),
                 (P(lunge, x=hit), 200, "hold")]
        return keys + run_back(d, r, hit)
    salute = P(r, x=-2, lean=-1, hip_n=4, knee_n=16, hip_f=-20, knee_f=26, sh_n=40, el_n=104, w=86)
    pull = P(lunge, sh_n=lunge["sh_n"] - 25, el_n=60, w=6, lean=14)
    keys = start(r) + [(salute, 200, "smooth"), (P(salute, fx=("glint",)), 360, "hold"), (wind, 80, "snap"),
                       *fxs(fast(run_in(d, hit - 3, guard), 60), "speed", "ghost")]
    for k, (dw, at) in enumerate(((8, -10), (-6, 6), (14, -14), (-2, 0), (4, -4))):
        j = P(lunge, w=lunge["w"] + dw)
        hj = solve(d, j)
        keys += [(P(j, x=hj, fx=("smear", "ghost")), 40, "snap"), (P(j, x=hj, fx=("spark", "ghost", "at%d" % at)), 40, "hold"),
                 (P(pull, x=hit - 4, fx=("ghost",)), 40, "linear")]
    keys += [(P(pull, x=hit - 6), 120, "hold"), (P(lunge, x=hit + 2, fx=("smear", "speed")), 40, "snap"),
             (P(lunge, x=hit + 2, fx=("spark", "flash", "burst2")), 80, "hold"), (P(lunge, x=hit + 2, fx=("burst3",)), 80, "hold"),
             (P(lunge, x=hit + 2), 200, "hold")]
    return keys + run_back(d, r, hit)


# ---------------------------------------------------------------------------------------------- cutlass
def kaida(d, r, crit):
    """attack: bounding hops, a cartwheeling front flip over the gap, then a cut down and a back-hand cut up (an X).
    critical: a twirl of the cutlass, a high leap, a double somersault that saws through the enemy on the way down,
    a plunging cut, and a back flip home"""
    cock = dict(sh_n=140, el_n=40, w=120, lean=6)
    down = strike(d, P(LUNGE_LEGS, lean=20, sh_n=76, el_n=6, w=-12))
    low = P(down, sh_n=20, el_n=40, w=-100, lean=24)
    back = strike(d, P(LUNGE_LEGS, lean=14, sh_n=96, el_n=8, w=30, twist=20))
    hit = solve(d, down)
    hb = solve(d, back)
    if not crit:
        keys = start(r) + [(P(r, cock), 140, "smooth")]
        for f in (0.2, 0.4):
            keys += [(P(r, HOP, cock, x=hit * f, y=6), 90, "smooth"), (P(r, cock, x=hit * f + 4, knee_n=30, knee_f=30), 60, "snap")]
        keys += flip(hit * 0.4 + 4, hit - 6, 20, -1, cock, n=6)
        keys += [(P(down, x=hit, fx=("smear",)), 40, "snap"), (P(down, x=hit, fx=("spark", "at-6", "dust1")), 80, "hold"),
                 (P(low, x=hit), 80, "smooth"), (P(back, x=hb, fx=("smear",)), 40, "snap"),
                 (P(back, x=hb, fx=("spark", "at4")), 80, "hold"), (P(back, x=hb), 160, "hold")]
        return keys + run_back(d, r, hit)
    twirl = [P(r, sh_n=70, el_n=60, w=a, head=-4) for a in (60, 150, 240, 330, 420)]
    plunge = strike(d, P(KNEEL, lean=30, sh_n=70, el_n=4, w=-30))
    hp = solve(d, plunge)
    saw = dict(sh_n=90, el_n=6, w=0)                     # the blade held straight out: the spin saws
    keys = start(r) + [(t, 40, "linear") for t in twirl] + [(P(twirl[-1], fx=("glint",)), 200, "hold")]
    keys += fxs(fast(run_in(d, hp * 0.4, cock), 70), "speed")
    keys += [(P(LAND, cock, x=hp * 0.45), 60, "snap"), (P(SPRING, cock, x=hp * 0.5, y=16, air=True, fx=("dust1",)), 40, "snap")]
    # two full turns: up over the top, then the blade, held straight out, saws through the enemy each time it comes
    # round to the front
    x0 = hp * 0.5
    xs = solve(d, P(TUCK, saw))
    path = [(0.25, 30, -90, 0), (0.5, 36, -180, 0), (0.75, 30, -270, 0), (1.0, 8, -360, 1), (1.04, 12, -450, 0),
            (1.06, 14, -540, 0), (1.08, 12, -630, 0), (1.1, 6, -720, 2)]
    for f, y, ang, hit_no in path:
        fx = ("smear", "ghost") + (("spark", "at%d" % (-6 if hit_no == 1 else 4)) if hit_no else ())
        keys.append((P(TUCK, saw, x=x0 + (xs - x0) * f, y=y, roll=ang, air=True, fx=fx), 40, "linear"))
    keys += [(P(plunge, x=hp, fx=("smear",)), 40, "snap"), *quake(P(plunge, x=hp), crit=True, at=0, hold=160)]
    keys += flip(hp, 0, 22, 1, cock, n=7)
    return keys + land(P(r, LAND, x=0)) + [(dict(r), 200, "smooth")]


# ---------------------------------------------------------------------------------------------- battleaxe
def ragnar(d, r, crit):
    """attack: a roar, a charge, a leap far too high for his bulk and an overhead cleave that cracks the ground.
    critical: a roar that shakes the dust, the axe swung round and round through the enemy, then a jump into the sky
    and a slam that splits the ground"""
    roar = P(r, lean=-16, head=-24, sh_n=100, el_n=50, ab_n=40, w=40, sh_f=70, el_f=80, ab_f=50, grip2=0, knee_n=24,
             knee_f=30, hip_n=-20, hip_f=26)
    high = dict(sh_n=160, el_n=40, w=160, lean=-6)
    chop = P(LUNGE_LEGS, lean=30, sh_n=60, el_n=10, w=-40, knee_n=56)
    hit = solve(d, chop)
    if not crit:
        keys = start(r) + [(roar, 200, "smooth"), (P(roar, head=-24, y=0.5, fx=("dust2",)), 320, "hold"),
                           *fxs(run_in(d, hit * 0.55, high), "speed"), (P(LAND, high, x=hit * 0.6), 60, "snap")]
        keys += arc(hit * 0.6, hit - 2, 19, 5, lambda u, x, y: P(AIRBORNE, high, x=x, y=y + 4 * u, lean=-10, air=True))
        keys += [(P(chop, x=hit, fx=("smear",)), 40, "snap"), *quake(P(chop, x=hit, lean=34), hold=240),
                 (P(chop, x=hit - 3, lean=10, w=20, sh_n=40), 120, "smooth")]
        return keys + walk_back(r, hit, n=3, ms=170)
    wide = P(LUNGE_LEGS, sh_n=86, el_n=4, w=0, lean=16)
    hs = solve(d, wide)
    spin = []
    for k in range(2):
        spin += [(P(wide, x=hs - 6 + 3 * k, twist=-60, w=150, sh_n=60, fx=("ghost",)), 60, "smooth"),
                 (P(wide, x=hs - 3 + 3 * k, twist=0, fx=("smear",)), 40, "snap"),
                 (P(wide, x=hs - 3 + 3 * k, twist=0, fx=("spark", "at%d" % (-4 + 8 * k))), 40, "hold"),
                 (P(wide, x=hs - 2 + 3 * k, twist=60, w=-90, sh_n=50, fx=("smear",)), 40, "snap")]
    jump = P(AIRBORNE, high, lean=-10)
    slam = P(chop, lean=36)
    keys = start(r) + [(roar, 200, "smooth"), (P(roar, fx=("glint", "dust1")), 120, "hold"), (P(roar, fx=("dust2", "aura")), 160, "hold"),
                       (P(roar, fx=("dust3", "aura")), 140, "hold"), *fxs(run_in(d, hs - 6, high), "speed"), *spin,
                       (P(LAND, high, x=hs - 2), 80, "smooth")]
    keys += arc(hs - 2, hit - 2, 16, 6, lambda u, x, y: P(jump, x=x, y=y + 5 * u, air=True))
    keys += [(P(jump, x=hit - 2, y=17), 120, "hold"), (P(slam, x=hit, y=14, air=True, fx=("smear", "ghost")), 40, "snap"),
             *quake(P(slam, x=hit), crit=True, hold=280)]
    return keys + walk_back(r, hit, n=3, ms=170)


# ---------------------------------------------------------------------------------------------- halberd
def halden(d, r, crit):
    """attack: a windmill of the halberd over his head as he strides in, a wide sweep, the butt planted after.
    critical: a lowered charge like a lance, a thrust, a hook and drag, then a leap and a cleave from above"""
    level = dict(sh_n=20, el_n=70, w=4, lean=6)
    push = P(LUNGE_LEGS, lean=16, sh_n=70, el_n=10, w=0)
    hit = solve(d, push)
    if not crit:
        sweep = P(LUNGE_LEGS, lean=14, twist=12, sh_n=80, el_n=8, w=-6)
        hs = solve(d, sweep)
        after = P(sweep, twist=34, sh_n=50, el_n=20, ab_n=30, w=-50, lean=18)
        plant = P(r, x=hs, sh_n=14, el_n=74, w=92, lean=0, head=-4, grip2=0, sh_f=-10, el_f=90, ab_f=30, hip_n=-10, hip_f=14,
                  knee_n=4, knee_f=6)
        over = dict(sh_n=150, el_n=30, sh_f=150, el_f=30, lean=-2)
        keys = start(r) + [(P(r, over, w=170), 200, "smooth")]
        for i in range(8):                                # the halberd wheels overhead, a quarter turn a frame
            st = STEP_A if (i // 2) % 2 == 0 else STEP_B
            keys.append((P(over, st, x=hs * 0.9 * (i + 1) / 8, w=170 - 95 * (i + 1), fx=("smear",)), 60, "linear"))
        keys += [(P(over, LUNGE_LEGS, x=hs - 1, w=170 - 95 * 9, twist=-30, fx=("smear",)), 60, "smooth"),
                 (P(sweep, x=hs, fx=("smear",)), 40, "snap"), (P(sweep, x=hs, fx=("spark",)), 80, "hold"),
                 (P(after, x=hs, fx=("smear",)), 40, "snap"), (P(after, x=hs), 120, "hold"), (plant, 120, "smooth"),
                 (P(plant, fx=("edust1",)), 40, "hold"), (P(plant, fx=("edust2",)), 200, "hold")]
        return keys + walk_back(r, hs, n=3, ms=150)
    hook = P(push, x=hit - 8, lean=0, sh_n=40, el_n=60, w=14, knee_n=20)
    lift = P(AIRBORNE, sh_n=160, el_n=30, w=150, lean=-6)
    cleave = P(LUNGE_LEGS, lean=24, sh_n=64, el_n=8, w=-30)
    hc = solve(d, cleave)
    keys = start(r) + [(P(r, level, head=-6), 200, "smooth"), (P(r, level, fx=("glint",)), 360, "hold"),
                       *fxs(run_in(d, hit, P(level, lean=20)), "speed", "ghost"), (P(push, x=hit, fx=("smear", "speed")), 40, "snap"),
                       (P(push, x=hit, fx=("spark",)), 80, "hold"), (hook, 160, "smooth"), (P(hook, fx=("spark", "at6", "edust1")), 40, "hold"),
                       (P(hook, fx=("edust2",)), 80, "hold"), (P(LAND, level, x=hit - 10), 80, "smooth")]
    keys += arc(hit - 10, hc - 4, 20, 5, lambda u, x, y: P(lift, x=x, y=y + 8 * u, air=True))
    keys += [(P(lift, x=hc - 4, y=12, air=True), 80, "hold"), (P(cleave, x=hc, fx=("smear", "ghost")), 40, "snap"),
             *quake(P(cleave, x=hc), crit=True)]
    return keys + walk_back(r, hc, n=3, ms=140)


# ---------------------------------------------------------------------------------------------- quarterstaff
def idris(d, r, crit):
    """attack: a run, a sliding sweep at the legs, a handspring over his staff, and a blow down from above.
    critical: the staff planted, a vault with both feet into the enemy, a back flip off it high into the air, and a
    crushing blow on the way down"""
    jab = P(LUNGE_LEGS, lean=24, sh_n=50, el_n=10, w=-34, knee_n=60)       # a low sweep at the legs
    hit = solve(d, jab)
    top = P(LUNGE_LEGS, lean=22, sh_n=74, el_n=4, w=-20)
    ht = solve(d, top)
    carry = dict(sh_n=20, el_n=80, w=10)
    if not crit:
        keys = start(r) + [(P(r, sh_n=10, el_n=90, w=10, lean=8), 160, "smooth"), *fxs(run_in(d, hit - 6, carry), "speed"),
                           (P(jab, x=hit - 2, knee_n=80, hip_n=70, fx=("dust1",)), 60, "smooth"),
                           (P(jab, x=hit, fx=("smear", "dust2")), 40, "snap"), (P(jab, x=hit, fx=("spark", "at10", "dust3")), 80, "hold")]
        keys += flip(hit, ht - 4, 22, -1, P(carry, sh_n=140, el_n=40, w=120), n=6)
        keys += [(P(top, x=ht, fx=("smear",)), 40, "snap"), *quake(P(top, x=ht), at=-4, hold=200)]
        return keys + run_back(d, r, ht)
    plant = P(LUNGE_LEGS, lean=24, sh_n=60, el_n=20, w=-70)
    vault = P(sh_n=90, el_n=30, w=-60, lean=-24, hip_n=88, knee_n=4, hip_f=70, knee_f=10, foot_n=-30, foot_f=-30, air=True)
    land_ = P(KNEEL, lean=22, sh_n=74, el_n=4, w=-30)
    hl = solve(d, land_)
    hk = ENEMY - 2 - slot_reach(d, vault, "foot_n")              # the near foot meets the enemy
    over = P(carry, sh_n=150, el_n=30, w=140)
    keys = start(r) + [(P(r, head=6, blink=1), 200, "smooth"), (P(r, head=6, blink=1, fx=("glint",)), 360, "hold"),
                       *fxs(run_in(d, hit * 0.55, carry), "speed"), (P(plant, x=hit * 0.6, fx=("dust1",)), 80, "snap"),
                       (P(vault, x=hk - 8, y=14, fx=("ghost",)), 80, "smooth"), (P(vault, x=hk, y=10, fx=("spark", "at-8", "ghost")), 40, "snap"),
                       (P(vault, x=hk - 2, y=12), 80, "hold")]
    keys += flip(hk - 2, hl - 6, 24, 1, over, n=7, y0=12, y1=16, out=P(AIRBORNE, over))
    keys += [(P(AIRBORNE, over, x=hl - 3, y=16, air=True), 80, "hold"), (P(land_, x=hl, fx=("smear", "ghost")), 40, "snap"),
             *quake(P(land_, x=hl), crit=True)]
    return keys + run_back(d, r, hl)


# ---------------------------------------------------------------------------------------------- spellblade
def varek(d, r, crit):
    """attack: the blade traces a rune circle in the air and a cut through it throws a crescent of force.
    critical: a rune circle at his feet, a blur of a dash and a cut, a back flip away, and from the top of the flip
    a second crescent down at the enemy"""
    lift = P(r, lean=-4, sh_n=128, el_n=30, w=104, sh_f=40, el_f=10, ab_f=60, knee_n=20)
    point = P(r, lean=4, sh_n=96, el_n=6, w=30, sh_f=40, el_f=10, ab_f=60)
    cut = strike(d, P(LUNGE_LEGS, lean=18, sh_n=84, el_n=4, w=0))
    after = P(cut, sh_n=30, el_n=20, w=-70, lean=24)
    if not crit:
        keys = start(r) + [(point, 160, "smooth")]
        keys += [(P(point, w=30 + 40 * k, sh_n=96 + 10 * k, fx=("aura", "sigil%d" % k)), 80, "smooth") for k in (1, 2, 3, 4)]
        keys += [(P(lift, fx=("aura", "sigil4")), 80, "smooth"), (P(lift, fx=("aura", "sigil4", "glint")), 120, "hold"),
                 (P(cut, x=4, fx=("smear", "aura", "sigil4"), launch=True), 40, "snap"), (P(after, x=5, fx=("smear",)), 40, "snap")]
        keys += [(P(after, x=5, fx=("wave%.2f" % u,)), 40, "hold") for u in (0.25, 0.5, 0.75, 1.0)]
        keys += bloom(P(after, x=5))
        return keys + [(P(after, x=5), 120, "hold"), (dict(r), 200, "smooth")]
    hit = solve(d, cut)
    keys = start(r) + [(lift, 160, "smooth")]
    keys += [(P(lift, fx=("aura", "circle%d" % k)), 80, "hold") for k in (1, 2, 3, 4)]
    keys += [(P(lift, fx=("aura", "circle4", "glint")), 200, "hold"), *fxs(fast(run_in(d, hit, P(lift, fx=("aura",))), 60), "ghost", "speed"),
             (P(cut, x=hit, fx=("smear", "aura")), 40, "snap"), (P(cut, x=hit, fx=("spark", "aura")), 80, "hold")]
    keys += flip(hit, hit - 40, 30, 1, lift, n=6, out=P(AIRBORNE, lift), fx=("ghost", "aura"))
    air_cut = P(AIRBORNE, cut, lean=30, w=-30, sh_n=70)
    keys += [(P(AIRBORNE, lift, x=hit - 42, y=10, fx=("aura", "glint")), 80, "hold"),
             (P(air_cut, x=hit - 42, y=10, fx=("smear", "aura"), launch=True), 40, "snap")]
    keys += [(P(air_cut, x=hit - 42, y=10 - 4 * u, fx=("wave%.2f" % u,)), 40, "hold") for u in (0.4, 0.8)]
    keys += [(P(air_cut, x=hit - 42, y=2, fx=("wave1.00",)), 40, "hold")]
    keys += bloom(P(after, x=hit - 42), crit=True)
    return keys + [(P(after, x=hit - 42), 120, "hold"), *run_back(d, r, hit - 42)]


# ---------------------------------------------------------------------------------------------- casters
def soraya(d, r, crit):
    """attack: a rune circle opens under her as the staff rises, a second one stands in the air before the orb, and
    one bolt flies through it.
    critical: she rises off the ground on her circle, a circle opens under the enemy, three bolts, a great bloom"""
    up = strike(d, P(r, lean=-6, head=-8, sh_n=150, el_n=10, w=96))
    point = strike(d, P(r, lean=8, head=2, **POINT[d["arms_style"]["point"]]))
    if not crit:
        keys = start(r) + [(up, 160, "smooth")]
        keys += [(P(up, fx=("circle%d" % k, "gather%d" % min(3, k))), 80, "hold") for k in (1, 2, 3, 4)]
        keys += [(P(point, fx=("circle4", "sigil1")), 80, "snap")]
        keys += [(P(point, fx=("circle4", "sigil%d" % k)), 40, "hold") for k in (2, 3, 4)]
        keys += [(P(point, launch=True, fx=("sigil4",)), 40, "hold"), *bolt_keys(point), *bloom(point)]
        return keys + [(dict(point), 120, "hold"), (dict(r), 200, "smooth")]
    fl = dict(y=16, air=True, foot_n=40, foot_f=40, knee_n=24, knee_f=30, hip_f=4)
    keys = start(r) + [(P(up, fx=("circle1",)), 120, "smooth"), (P(up, fx=("circle2",)), 80, "hold"),
                       (P(up, fl, y=6, fx=("circle3", "gather1")), 120, "smooth"), (P(up, fl, y=12, fx=("circle4", "gather2")), 120, "smooth"),
                       (P(up, fl, fx=("circle4", "gather3")), 120, "smooth")]
    keys += [(P(up, fl, fx=("ecircle%d" % k, "gather3")), 80, "hold") for k in (1, 2, 3, 4)]
    for i in range(3):
        p = P(point, fl, sh_n=point["sh_n"] + (10 - 10 * i), launch=True, fx=("ecircle4", "sigil4"))
        keys += [(p, 60, "snap"), *[(P(p, launch=False, fx=k[0]["fx"] + ("ecircle4",)), 40, "hold") for k in bolt_keys(p, (0.4, 1.0))]]
        if i < 2:
            keys += [(P(p, launch=False, fx=("burst2", "spark", "ecircle4", "at%d" % (6 - 6 * i))), 40, "hold"),
                     (P(up, fl, fx=("gather3", "ecircle4")), 60, "smooth")]
    keys += bloom(P(point, fl), crit=True, extra=("ecircle4",))
    return keys + [(P(point, fl), 120, "hold"), (P(r, y=4, air=True), 160, "smooth"), (dict(r), 160, "smooth")]


def tamsin(d, r, crit):
    """attack: the staff held upright before a bowed head; a holy circle opens under the enemy, then the staff lifts
    and a column of light falls into it.
    critical: she kneels in a circle of her own, the staff glows, and the column comes down twice as wide with a flash"""
    pray = P(r, head=16, blink=1, lean=6, sh_n=50, el_n=100, w=92, sh_f=40, el_f=110)
    lift = strike(d, P(r, head=-10, lean=-6, sh_n=150, el_n=10, w=96))
    pil = [("pillar1",), ("pillar2",), ("pillar3", "spark"), ("pillar3",), ("pillar4",)]
    if not crit:
        keys = start(r) + [(pray, 200, "smooth")]
        keys += [(P(pray, fx=("ecircle%d" % k,)), 100, "hold") for k in (1, 2, 3, 4)]
        keys += [(P(pray, fx=("glint", "ecircle4")), 160, "hold"), (P(lift, fx=("ecircle4",)), 80, "snap")]
        keys += [(P(lift, fx=f + ("ecircle4",)), 40 if k < 4 else 120, "hold") for k, f in enumerate(pil)]
        return keys + [(dict(lift), 120, "hold"), (dict(r), 200, "smooth")]
    kneel = P(pray, KNEEL, lean=10)
    keys = start(r) + [(kneel, 240, "smooth")]
    keys += [(P(kneel, fx=("circle%d" % k,) + (("aura",) if k > 2 else ())), 100, "hold") for k in (1, 2, 3, 4)]
    keys += [(P(kneel, fx=("aura", "glint", "circle4", "ecircle%d" % k)), 60, "hold") for k in (1, 2, 3, 4)]
    keys += [(P(lift, KNEEL, lean=-4, fx=("circle4", "ecircle4")), 80, "snap")]
    pil2 = [("pillar1",), ("pillar2",), ("pillar3", "spark", "flash"), ("pillar3", "burst3"), ("pillar4", "burst4"), ("pillar4",)]
    keys += [(P(lift, KNEEL, lean=-4, fx=f + ("ecircle4", "quake%d" % min(3, k + 1) if k < 3 else "ecircle4")), 40 if k < 4 else 120, "hold")
             for k, f in enumerate(pil2)]
    return keys + [(P(kneel, blink=0), 200, "smooth"), (dict(r), 240, "smooth")]


def wilhelmina(d, r, crit):
    """attack: two taps of the staff on the ground, a rune circle drawn in the air with the knob, and a slow wobbling
    orb lobbed through it.
    critical: she hobbles up to the enemy, then, far too spry for her years, leaps in a front flip and lands a bonk
    that shakes the ground, and a second for luck"""
    tap = P(r, lean=10, sh_n=40, el_n=30, w=-70, head=4)
    tap_up = P(tap, sh_n=50, w=-60, y=0.0)
    wave = strike(d, P(r, lean=4, sh_n=110, el_n=20, w=70, head=-4))
    if not crit:
        keys = start(r) + [(tap, 160, "smooth"), (tap_up, 120, "smooth"), (P(tap, fx=("glint", "dust1")), 40, "snap"),
                           (tap_up, 120, "smooth"), (P(tap, fx=("gather1", "dust1")), 40, "snap"), (P(tap, fx=("gather2", "dust2")), 120, "hold")]
        keys += [(P(wave, w=70 + 25 * k, sh_n=110 - 4 * k, fx=("sigil%d" % k,)), 80, "smooth") for k in (1, 2, 3, 4)]
        keys += [(P(wave, launch=True, fx=("sigil4",)), 80, "smooth")]
        keys += [(P(wave, fx=("orb%.2f" % u, "lob12") + (("sigil4",) if u < 0.4 else ())), 40, "hold")
                 for u in (0.12, 0.24, 0.36, 0.48, 0.6, 0.72, 0.84, 1.0)]
        keys += bloom(wave)
        return keys + [(dict(wave), 120, "hold"), (dict(r), 240, "smooth")]
    hob = dict(sh_n=50, el_n=40, w=60, lean=14)
    bonk_up = P(hob, sh_n=150, el_n=40, w=140, lean=2, head=-6)
    bonk = strike(d, P(STEP_A, lean=26, sh_n=74, el_n=6, w=-50, head=6))       # the knob comes down on the head
    hb = solve(d, bonk)
    keys = start(r) + [(P(r, hob), 160, "smooth"), *walk_in(hb * 0.55, hob, n=4, ms=110, frac=1.0, lean=14),
                       (P(LAND, hob, x=hb * 0.55, head=-10), 160, "smooth"), (P(LAND, hob, x=hb * 0.55, fx=("glint",)), 200, "hold"),
                       (P(SPRING, hob, x=hb * 0.6, y=10, air=True, fx=("dust1",)), 40, "snap")]
    keys += flip(hb * 0.6, hb - 3, 24, -1, P(hob, sh_n=120, w=110), n=7, y0=10, y1=6, out=P(AIRBORNE, bonk_up))
    keys += [(P(bonk, x=hb, fx=("smear",)), 40, "snap"), *quake(P(bonk, x=hb), crit=True, at=-14, hold=120),
             (P(bonk_up, x=hb - 1, sh_n=110, w=80), 80, "smooth"),
             (P(bonk, x=hb, fx=("spark", "at-14")), 40, "snap"), (P(bonk, x=hb), 240, "hold")]
    return keys + walk_back(r, hb, n=5, ms=110)


# ---------------------------------------------------------------------------------------------- daggers
def nerys(d, r, crit):
    """attack: a dash that leaves afterimages, two cuts with the two blades, and a back flip out.
    critical: a four-cut flurry, a front-flip spin cut through the enemy, and a back flip home"""
    arm = dict(sh_n=40, el_n=90, w=-10, sh_f=40, el_f=70, w_f=10)
    a = P(LUNGE_LEGS, lean=24, sh_n=80, el_n=6, w=-4, sh_f=10, el_f=60, w_f=40)
    hit = solve(d, a)
    a_end = P(a, sh_n=40, w=-50)
    b = P(a_end, sh_f=84, el_f=4, w_f=-10, sh_n=10, el_n=60)
    crouch = P(r, x=-3, lean=18, knee_n=34, knee_f=40, hip_n=10, hip_f=-10, sh_n=60, el_n=100, w=20)
    tuck_arm = dict(sh_n=60, el_n=110, w=30, sh_f=60, el_f=110, w_f=30)
    if not crit:
        keys = start(r) + [(crouch, 120, "smooth"), (P(crouch, x=-4), 160, "hold"), *fxs(fast(run_in(d, hit, arm), 60), "ghost", "speed"),
                           (P(a, x=hit, fx=("smear", "ghost")), 40, "snap"), (P(a, x=hit, fx=("spark", "at-6")), 40, "hold"),
                           (P(a_end, x=hit), 40, "smooth"), (P(b, x=hit + 1, fx=("smear",)), 40, "snap"),
                           (P(b, x=hit + 1, fx=("spark", "at4")), 80, "hold"), (P(crouch, x=hit), 80, "smooth")]
        keys += flip(hit, 6, 26, 1, tuck_arm, n=7)
        return keys + land(P(crouch, x=0)) + [(dict(r), 160, "smooth")]
    keys = start(r) + [(crouch, 120, "smooth"), (P(crouch, x=-4, fx=("glint",)), 360, "hold"),
                       *fxs(fast(run_in(d, hit, arm), 60), "ghost", "speed")]
    for k in range(4):
        pose, at = (a, -6) if k % 2 == 0 else (b, 4)
        keys += [(P(pose, x=hit + k, fx=("smear", "ghost")), 40, "snap"),
                 (P(pose, x=hit + k, fx=("spark", "at%d" % (at + k))), 40, "hold")]
        if k < 3:
            keys.append((P(a_end if k % 2 == 0 else crouch, x=hit + k), 40, "smooth"))
    spin = dict(sh_n=90, el_n=4, w=0, sh_f=90, el_f=4, w_f=0)
    keys += [(P(crouch, x=hit - 6), 80, "smooth"), (P(SPRING, spin, x=hit - 6, y=10, air=True), 40, "snap")]
    for i in range(1, 7):                                # a front-flip spin cut straight through the enemy
        u = i / 6
        fx = ("smear", "ghost") + (("spark", "flash", "at-2") if i == 3 else ())
        keys.append((P(TUCK, spin, x=hit - 6 + 20 * u, y=10 + 22 * 4 * u * (1 - u), roll=-360 * u if i < 6 else 0, air=True, fx=fx),
                     40, "linear"))
    keys += land(P(crouch, x=hit + 14), hold=120)
    keys += flip(hit + 14, 4, 30, 1, tuck_arm, n=8)
    return keys + land(P(crouch, x=0)) + [(dict(r), 160, "smooth")]


def tobias(d, r, crit):
    """attack: a crouched creep, a pounce with a stab down from the air, a twist of the knife and a back flip off.
    critical: a back flip in place that throws a knife from upside down, a second knife on landing, then a blur of a
    dash and a stab while the enemy reels"""
    sneak = dict(sh_n=30, el_n=100, w=-30, sh_f=40, el_f=60)
    stab = strike(d, P(LUNGE_LEGS, lean=26, knee_n=60, sh_n=74, el_n=10, w=18))
    hit = solve(d, stab)
    pounce = strike(d, P(TUCK, lean=24, sh_n=100, el_n=10, w=-40))
    hp = solve(d, pounce)
    tuck_arm = dict(sh_n=60, el_n=110, w=30)
    if not crit:
        keys = start(r) + [(P(r, CROUCH, sneak), 200, "smooth"), *creep_in(hit * 0.8, sneak),
                           (P(CROUCH, sneak, x=hit * 0.66, head=-6, lean=34), 160, "hold")]
        keys += arc(hit * 0.66, hp, 22, 4, lambda u, x, y: P(AIRBORNE, sneak, sh_n=150, el_n=40, w=100, x=x, y=y + 14 * u,
                                                            air=True, fx=("ghost",)), skip_last=True)
        keys += [(P(pounce, x=hp, y=14, air=True, fx=("smear",)), 40, "snap"), (P(pounce, x=hp, y=12, air=True, fx=("spark", "at-4")), 80, "hold"),
                 (P(pounce, x=hp, y=12, air=True, w=-26), 80, "snap"), (P(pounce, x=hp, y=12, air=True, w=-46), 80, "snap")]
        keys += flip(hp, 4, 26, 1, tuck_arm, n=7, y0=12)
        return keys + land(P(r, CROUCH, sneak, x=0)) + [(dict(r), 160, "smooth")]
    wind = P(r, sh_n=160, el_n=60, w=150, lean=-8, sh_f=80, el_f=10, ab_f=10)
    throw = P(r, sh_n=80, el_n=4, w=0, lean=16, sh_f=-30, el_f=30, hip_n=30, knee_n=30)
    keys = start(r) + [(P(r, CROUCH, sneak), 160, "smooth"), (P(SPRING, sneak, y=10, air=True, fx=("dust1",)), 40, "snap")]
    # a back flip in place: the knife leaves from upside down at the top
    for i, (ang, y) in enumerate(((60, 18), (120, 24), (180, 26), (240, 24), (300, 18))):
        p = P(TUCK, wind if i < 2 else throw, y=y, x=16 - 2 * i, roll=ang, air=True, fx=("ghost",), launch=i == 2)
        keys.append((p, 40, "linear"))
    keys += [(P(AIRBORNE, throw, x=0, y=10, fx=("knife@0.45",)), 40, "linear"),
             (P(LAND, throw, x=0, fx=("knife@0.75", "dust1")), 40, "snap"),
             (P(LAND, throw, x=0, fx=("knife@1.00", "spark", "at-6", "dust2")), 40, "hold"), (P(wind, x=0), 80, "smooth"),
             (P(throw, x=0, launch=True), 40, "snap")]
    keys += [(P(throw, x=0, fx=("knife@%.2f" % u,)), 40, "hold") for u in (0.3, 0.65)]
    keys += [(P(throw, x=0, fx=("knife@1.00", "spark", "at4")), 40, "hold")]
    keys += [(P(stab, x=hit * 0.5, fx=("ghost", "speed")), 40, "snap"), (P(stab, x=hit, fx=("smear", "ghost", "speed")), 40, "linear"),
             (P(stab, x=hit, fx=("spark", "flash", "burst2")), 80, "hold"), (P(stab, x=hit, fx=("burst3",)), 160, "hold")]
    keys += flip(hit, 4, 26, 1, tuck_arm, n=7)
    return keys + land(P(r, CROUCH, sneak, x=0)) + [(dict(r), 160, "smooth")]


# ---------------------------------------------------------------------------------------------- archers
def _bow(d, r):
    e = d["arms_style"].get("ext", 0.0)
    aim = P(r, lean=2, sh_f=86 - e * 0.4, el_f=e * 0.5, ab_f=6, sh_n=84, el_n=40, w=2, arrow=1)
    drawn = P(aim, sh_n=88 - e * 0.3, el_n=148 + e * 0.4, ab_n=10 + e * 0.3, draw=1, head=-2)
    loose = P(drawn, draw=0, arrow=0, el_n=168, sh_n=80)
    return aim, drawn, loose


def flight(loose, fx_more=(), n=(0.25, 0.55, 0.85), name="arrow", end=("spark",), lob=0):
    lb = ("lob%d" % lob,) if lob else ()
    keys = [(P(loose, fx=("%s%.2f" % (name, u),) + lb + tuple(fx_more)), 40, "hold") for u in n]
    keys.append((P(loose, fx=("%s1.00" % name,) + lb + tuple(end)), 80, "hold"))
    return keys


def pip(d, r, crit):
    """attack: a short run-up, a jump, a hasty shot from the top of the jump, and a landing in the dust.
    critical: three arrows as fast as he can nock them: one standing, one from a hop forward, the last from upside down
    in the middle of a back flip"""
    aim, drawn, loose = _bow(d, r)
    half = P(drawn, draw=0.6, el_n=drawn["el_n"] - 30)
    legs = dict(hip_n=30, knee_n=70, hip_f=-20, knee_f=80, foot_n=30, foot_f=40)
    if not crit:
        keys = start(r) + [(P(aim, draw=0), 100, "smooth"), *run_in(d, 22, P(aim, draw=0)),
                           (P(LAND, aim, draw=0, x=24), 60, "snap"), (P(SPRING, aim, draw=0, x=28, y=14, air=True, fx=("dust1",)), 40, "snap"),
                           (P(half, legs, x=32, y=26, air=True), 80, "smooth"), (P(half, legs, x=33, y=28, air=True), 80, "hold"),
                           (P(loose, legs, x=34, y=28, air=True, launch=True), 40, "snap")]
        keys += [(P(loose, legs, x=34 + 2 * k, y=(28, 24, 16, 6)[k], air=True, fx=f[0]["fx"]), 40, "hold")
                 for k, f in enumerate(flight(loose, lob=4, end=("spark", "at2")))]
        keys += land(P(LAND, loose, x=40, fx=("arrow1.00", "lob4")), hold=120)
        return keys + run_back(d, r, 40)
    keys = start(r) + [(P(aim, draw=0), 100, "smooth"), (P(half, arrow=1), 80, "smooth"), (P(loose, launch=True), 40, "snap")]
    keys += flight(loose, n=(0.4, 0.8), end=("spark", "at-4"), lob=6)
    keys += [(P(half, HOP, arrow=1, x=6, y=8), 80, "smooth"), (P(loose, HOP, x=10, y=9, launch=True), 40, "snap")]
    keys += [(P(k, HOP, x=12, y=6), ms, e) for k, ms, e in flight(loose, n=(0.4, 0.8), end=("spark", "at0"), lob=6)]
    keys += land(P(LAND, loose, x=14), hold=40)
    # the back flip: draw on the way up, loose upside down at the top
    for i, (ang, y) in enumerate(((50, 14), (110, 22), (170, 26))):
        keys.append((P(TUCK, half, arrow=1, x=14 - i, y=y, roll=ang, air=True, fx=("ghost",)), 40, "linear"))
    keys.append((P(TUCK, loose, x=11, y=26, roll=190, air=True, launch=True), 40, "snap"))
    for k, (ang, y) in enumerate(((250, 22), (310, 14), (0, 6))):
        u = (0.3, 0.65, 1.0)[k]
        fx = ("arrow%.2f" % u, "lob2") + (("spark", "flash", "at4") if u == 1.0 else ())
        keys.append((P(TUCK if ang else AIRBORNE, loose, x=11 - k, y=y, roll=ang, air=True, fx=fx), 40, "linear"))
    keys += land(P(LAND, loose, x=8, fx=("arrow1.00",)), hold=120)
    return keys + [(P(r, x=4), 160, "smooth"), (dict(r), 160, "smooth")]


def maren(d, r, crit):
    """attack: she slides forward onto one knee in a spray of dust, a slow steady full draw, a flat shot.
    critical: she aims at the sky, and the sky answers: a rain of arrows on the enemy"""
    aim, drawn, loose = _bow(d, r)
    if not crit:
        k_aim, k_drawn, k_loose = (P(p, KNEEL, lean=6) for p in (aim, drawn, loose))
        keys = start(r) + [(P(aim, STEP_A, draw=0, x=-4), 120, "smooth"), (P(k_aim, draw=0, x=10, fx=("dust1", "speed")), 80, "snap"),
                           (P(k_aim, draw=0, x=14, fx=("dust2",)), 80, "smooth"), (P(k_aim, draw=0, x=15, fx=("dust3",)), 80, "hold"),
                           (P(k_drawn, x=15), 200, "smooth"), (P(k_drawn, x=15, head=0), 320, "hold"),
                           (P(k_loose, x=15, launch=True), 40, "snap"), *[(P(k, x=15), ms, e) for k, ms, e in flight(k_loose)],
                           (P(k_loose, x=15, fx=("arrow1.00",)), 160, "hold")]
        return keys + [(P(r, x=8), 160, "smooth"), (dict(r), 200, "smooth")]
    s_aim = P(aim, sh_f=aim["sh_f"] + 50, sh_n=aim["sh_n"] + 50, lean=-12, head=-20, w=50)
    s_drawn = P(drawn, sh_f=aim["sh_f"] + 50, sh_n=drawn["sh_n"] + 50, lean=-12, head=-20, w=50)
    s_loose = P(s_drawn, draw=0, arrow=0, el_n=168)
    keys = start(r) + [(P(s_aim, draw=0), 200, "smooth"), (s_drawn, 200, "smooth"), (P(s_drawn, fx=("glint",)), 320, "hold")]
    for k in range(3):                                   # three arrows up, as fast as she can
        keys += [(P(s_loose, launch=True), 40, "snap"), (P(s_loose, fx=("arrow0.20", "lob90")), 40, "hold"),
                 (P(s_loose, fx=("arrow0.30", "lob90")), 40, "hold")]
        if k < 2:
            keys += [(P(s_drawn), 80, "smooth")]
    keys += [(P(s_loose), 240, "hold")]
    keys += [(P(s_loose, fx=("rain@%.2f" % u,) + (("spark", "at4") if u == 0.6 else ()) + (("spark", "flash", "at-6") if u == 1.0 else ())),
              40, "hold") for u in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0)]
    keys += [(P(s_loose, fx=("rain@1.00", "edust2")), 80, "hold"), (P(s_loose, fx=("rain@1.00",)), 200, "hold")]
    return keys + [(dict(r), 280, "smooth")]


def ysolde(d, r, crit):
    """attack: a long, still full draw; a frost rune stands before the bow and the arrow passes through it, trailing
    ice, and bursts.
    critical: a leap back into the air, the bow drawn at the top as frost gathers, two arrows together, and a landing
    in a crouch"""
    aim, drawn, loose = _bow(d, r)
    if not crit:
        keys = start(r) + [(P(aim, draw=0), 200, "smooth"), (drawn, 240, "smooth")]
        keys += [(P(drawn, fx=("sigil%d" % k,)), 80, "hold") for k in (1, 2, 3, 4)]
        keys += [(P(drawn, fx=("sigil4", "gather3")), 160, "hold"), (P(loose, launch=True, fx=("sigil4",)), 40, "snap"),
                 *flight(loose, fx_more=("trail",), end=()), *bloom(P(loose, fx=()), extra=("arrow1.00",))]
        return keys + [(dict(r), 240, "smooth")]
    legs = dict(hip_n=40, knee_n=90, hip_f=10, knee_f=100, foot_n=30, foot_f=30)
    keys = start(r) + [(P(aim, draw=0), 160, "smooth"), (P(LAND, aim, draw=0), 80, "smooth"),
                       (P(SPRING, aim, draw=0, x=-4, y=12, air=True, fx=("dust1",)), 40, "snap"),
                       (P(aim, legs, draw=0, x=-5, y=24, air=True, fx=("ghost",)), 80, "smooth"),
                       (P(drawn, legs, x=-6, y=30, air=True), 80, "smooth")]
    keys += [(P(drawn, legs, x=-6, y=30, air=True, fx=("gather%d" % k, "aura", "sigil%d" % k)), 80, "hold") for k in (1, 2, 3)]
    keys += [(P(drawn, legs, x=-6, y=30, air=True, fx=("aura", "glint", "sigil4")), 120, "hold"),
             (P(loose, legs, x=-6, y=30, air=True, launch=True, fx=("sigil4",)), 40, "snap")]
    keys += [(P(loose, legs, x=-6, y=30 - 4 * k, air=True, fx=("arrow%.2f" % u, "arrowb@%.2f" % max(0, u - 0.1), "trail")), 40, "hold")
             for k, u in enumerate((0.25, 0.55, 0.85))]
    keys += [(P(loose, legs, x=-6, y=14, air=True, fx=f), ms, e) for (pz, ms, e), f in
             zip(bloom(loose, crit=True), [("arrow1.00", "arrowb@1.00", "burst1"), ("arrow1.00", "arrowb@1.00", "burst2", "spark", "flash")])]
    keys += land(P(LAND, loose, x=-6, fx=("burst3",)), hold=80)
    return keys + [(P(loose, x=-6, fx=("burst4",)), 120, "hold"), (P(r, x=-3), 160, "smooth"), (dict(r), 160, "smooth")]


SIGNATURE = {f.__name__: f for f in (brisa, darius, leif, corin, ilsa, kaida, ragnar, halden, idris, varek, soraya, tamsin,
                                     wilhelmina, nerys, tobias, pip, maren, ysolde)}
