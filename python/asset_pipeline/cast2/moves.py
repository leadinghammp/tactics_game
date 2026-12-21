"""cast2 moves: the six battle rows for any character, from their fighting family (looks.FIGHT).

Rows (ART_STYLE.md): stand, attack, critical, dodge, hurt, death. Every clip starts and ends on the ready pose.
Melee attacks cover the whole gap: the enemy's centre is ENEMY px ahead and the contact pose's root x is solved so
the weapon tip ends PAST px beyond it. Casters and archers stay put and send a bolt or an arrow.
Timing: hold, then snap (ART_STYLE); 40 ms frames.
"""
from __future__ import annotations

from .anim import ENEMY, reach
from .stances import POINT, ready, strike

PAST = 12

STRIDE_A = dict(lean=20, hip_n=42, knee_n=34, hip_f=-34, knee_f=64, foot_f=34)
STRIDE_B = dict(lean=22, hip_n=-26, knee_n=78, hip_f=40, knee_f=26, foot_n=36, air=True)
LUNGE_LEGS = dict(lean=18, hip_n=53, knee_n=40, hip_f=-36, knee_f=6, foot_f=-24)
HOP = dict(lean=2, hip_n=30, knee_n=60, hip_f=10, knee_f=70, foot_n=20, foot_f=30, air=True)
KNEEL = dict(hip_n=-6, knee_n=100, foot_n=80, hip_f=70, knee_f=70, foot_f=0)          # near knee down, far foot planted

# per build: how heavy the run is (strides, ms per stride, lean)
GAIT = {"bulwark": (4, 100, 0.6), "berserker": (3, 90, 0.85), "elder": (4, 110, 0.5), "veteran": (3, 90, 0.8)}


def P(*dicts, **kw):
    out = {}
    for d in dicts:
        out.update(d)
    out.update(kw)
    return out


def solve(d, pose):
    """root x that puts the weapon tip PAST px beyond the enemy's centre in `pose`"""
    return ENEMY + PAST - reach(d, pose)


def run_in(d, hit, arm):
    n, ms, lean = GAIT.get(d["body_kind"], (3, 80, 1.0))
    keys = []
    for i in range(n):
        st = STRIDE_A if i % 2 == 0 else STRIDE_B
        f = 0.12 + 0.62 * (i + 1) / n
        k = P(arm, st, x=hit * f, lean=st["lean"] * lean)
        if st is STRIDE_B:
            k["y"] = 2.0
        keys.append((k, ms, "slow" if i == 0 else "linear"))
    return keys


def run_back(d, r, hit):
    return [(P(r, HOP, x=hit * 0.5, y=6, w=r.get("w", 0)), 160, "smooth"),
            (P(r, HOP, x=hit * 0.12, y=2, w=r.get("w", 0)), 120, "slow"),
            (P(r, x=0, knee_n=r.get("knee_n", 10) + 12, knee_f=r.get("knee_f", 10) + 6, lean=r.get("lean", 4) + 3), 80, "snap"),
            (dict(r), 160, "smooth")]


# ---------------------------------------------------------------------------------------------- attack families
def thrust(d, r, crit):
    spear = d["weapon_name"] == "spear"
    if spear:
        wind = P(r, x=-5, lean=-6, hip_n=4, hip_f=-24, knee_n=26, knee_f=34, sh_n=-24, el_n=84, w=6)
        lunge = strike(d, P(LUNGE_LEGS, sh_n=56, el_n=26, sh_f=70, el_f=10, w=2))
        arm = dict(sh_n=-10, el_n=80, w=8)
    else:
        wind = P(r, x=-4, lean=-6, hip_n=4, hip_f=-24, knee_n=26, knee_f=34, sh_n=-30, el_n=120, sh_f=20, el_f=60, ab_f=30, w=8)
        lunge = strike(d, P(LUNGE_LEGS, sh_n=85, el_n=2, sh_f=-46, el_f=14, ab_f=24, w=1))
        arm = dict(sh_n=30, el_n=78, sh_f=-34, el_f=80, ab_f=18, w=6)
    hit = solve(d, lunge)
    over = P(lunge, x=hit + 2, lean=21, sh_n=lunge["sh_n"] + 3)
    if not crit:
        return [(dict(r), 0, "smooth"), (wind, 120, "smooth"), (P(wind, x=-5), 200, "hold"), *run_in(d, hit, arm),
                (P(lunge, x=hit, fx=("smear",)), 80, "snap"), (P(lunge, x=hit, fx=("spark",)), 80, "hold"),
                (P(lunge, x=hit), 80, "hold"), (over, 80, "smooth"), (dict(over), 120, "hold"), *run_back(d, r, hit)]
    salute = P(r, x=-2, lean=-1, hip_n=4, knee_n=16, hip_f=-20, knee_f=26, sh_n=40, el_n=104, w=86)
    pull = P(lunge, x=hit - 7, lean=12, sh_n=lunge["sh_n"] - 25, el_n=50, w=6, knee_n=46)
    return [(dict(r), 0, "smooth"), (salute, 200, "smooth"), (P(salute, fx=("glint",)), 360, "hold"),
            (wind, 80, "snap"), *run_in(d, hit, arm),
            (P(lunge, x=hit - 3, fx=("smear",)), 40, "snap"), (pull, 80, "smooth"),
            (P(lunge, x=hit, fx=("smear",)), 40, "snap"), (P(lunge, x=hit, fx=("flash", "spark")), 80, "hold"),
            (P(lunge, x=hit), 160, "hold"), (over, 80, "smooth"), (dict(over), 120, "hold"), *run_back(d, r, hit)]


def slash(d, r, crit, heavy=False):
    """raise the weapon behind the head, run in, cut down through the enemy, follow through"""
    up = 150 if heavy else 132
    wind = P(r, x=-3, lean=-6, knee_n=22, knee_f=28, sh_n=150, el_n=36, sh_f=30, el_f=40, w=up)
    arm = dict(sh_n=118, el_n=50, w=up - 10, sh_f=20, el_f=50)
    contact = strike(d, P(LUNGE_LEGS, lean=22 if heavy else 16, sh_n=78, el_n=4, sh_f=50, el_f=20, w=-8))
    follow_ = P(contact, lean=28 if heavy else 20, sh_n=contact["sh_n"] - 42, el_n=contact["el_n"] + 10, w=-46)
    hit = solve(d, contact)
    hold = 300 if heavy else 200
    if not crit:
        return [(dict(r), 0, "smooth"), (wind, 140, "smooth"), (P(wind, x=-4), hold, "hold"), *run_in(d, hit, arm),
                (P(contact, x=hit, fx=("smear",)), 80, "snap"), (P(contact, x=hit, fx=("spark",)), 80, "hold"),
                (P(follow_, x=hit + 2, fx=("smear",)), 80, "smooth"), (P(follow_, x=hit + 2), 160, "hold"),
                *run_back(d, r, hit)]
    # critical: a leap from the run, the weapon high, and a cut down out of the air
    leap = P(wind, x=hit * 0.86, y=9, lean=4, hip_n=40, knee_n=80, hip_f=-10, knee_f=60, air=True)
    return [(dict(r), 0, "smooth"), (wind, 140, "smooth"), (P(wind, x=-4, fx=("glint",)), hold + 200, "hold"),
            *run_in(d, hit * 0.8, arm), (leap, 120, "smooth"), (P(leap, y=10, fx=("glint",)), 80, "hold"),
            (P(contact, x=hit, fx=("smear",)), 40, "snap"), (P(contact, x=hit, fx=("flash", "spark")), 80, "hold"),
            (P(follow_, x=hit + 2, fx=("smear",)), 40, "snap"), (P(follow_, x=hit + 2), 200, "hold"),
            *run_back(d, r, hit)]


def dual(d, r, crit):
    """daggers: run in low, cut with the near blade, then the far one, (critical: a third, spinning)"""
    arm = dict(sh_n=40, el_n=90, w=-10, sh_f=40, el_f=70, w_f=10)
    cut1 = P(LUNGE_LEGS, lean=24, sh_n=80, el_n=6, w=-4, sh_f=10, el_f=60, w_f=40)
    hit = solve(d, cut1)
    cut1_end = P(cut1, sh_n=40, w=-50)
    cut2 = P(cut1_end, x=hit + 2, sh_f=84, el_f=4, w_f=-10, sh_n=10, el_n=60)
    crouch = P(r, x=-3, lean=18, knee_n=34, knee_f=40, hip_n=10, hip_f=-10, sh_n=60, el_n=100, w=20)
    keys = [(dict(r), 0, "smooth"), (crouch, 120, "smooth"), (P(crouch, x=-4), 180 if not crit else 360, "hold"),
            *run_in(d, hit, arm), (P(cut1, x=hit, fx=("smear",)), 40, "snap"), (P(cut1, x=hit, fx=("spark",)), 80, "hold"),
            (P(cut1_end, x=hit, fx=("smear",)), 40, "smooth"), (cut2, 80, "snap"), (P(cut2, fx=("spark",)), 80, "hold")]
    if crit:
        keys += [(P(cut1, x=hit + 3, lean=30, fx=("smear",)), 40, "snap"), (P(cut1, x=hit + 3, fx=("flash", "spark")), 80, "hold"),
                 (P(cut1_end, x=hit + 3), 160, "hold")]
    else:
        keys += [(dict(cut2), 120, "hold")]
    return keys + run_back(d, r, hit)


def cast(d, r, crit, blade=False):
    """stay put: raise the staff (or blade), charge with a glint, point it, a bolt flies, a bloom on the enemy"""
    if blade:
        raise_ = P(r, lean=-2, sh_n=150, el_n=30, w=100)
        point = strike(d, P(r, lean=10, hip_n=20, knee_n=20, **POINT[d["arms_style"]["point"]]))
    else:
        raise_ = strike(d, P(r, lean=-3, sh_n=60, el_n=60, w=88, head=-6))
        point = strike(d, P(r, lean=8, head=2, **POINT[d["arms_style"]["point"]]))
    charge = 520 if crit else 320
    keys = [(dict(r), 0, "smooth"), (raise_, 160, "smooth"), (P(raise_, fx=("glint",)), charge, "hold"),
            (P(point, fx=("smear",) if blade else (), launch=True), 80, "snap")]
    for k, t in enumerate((0.3, 0.65, 1.0)):
        keys.append((P(point, fx=("bolt%.2f" % t,)), 40, "hold"))
    bloom = [("burst1",), ("burst2", "spark"), ("burst3",), ("burst4",)]
    if crit:
        bloom[1] = ("burst2", "spark", "flash")
    for k, f in enumerate(bloom):
        keys.append((P(point, fx=f), 40 if k < 3 else 80, "hold"))
    keys += [(dict(point), 120, "hold"), (dict(r), 200, "smooth")]
    return keys


def shoot(d, r, crit):
    """stay put: nock, draw to the cheek, hold, loose; the arrow flies and sticks 12 px past the enemy centre"""
    e = d["arms_style"].get("ext", 0.0)
    aim = P(r, lean=2, sh_f=86 - e * 0.4, el_f=e * 0.5, ab_f=6, sh_n=84, el_n=40, w=2, arrow=1)
    drawn = P(aim, sh_n=88 - e * 0.3, el_n=148 + e * 0.4, ab_n=10 + e * 0.3, draw=1, head=-2)
    loose = P(drawn, draw=0, arrow=0, el_n=168, sh_n=80)
    keys = [(dict(r), 0, "smooth"), (P(aim, draw=0), 160, "smooth"), (drawn, 160, "smooth"),
            (P(drawn, fx=("glint",) if crit else ()), 520 if crit else 300, "hold"),
            (P(loose, launch=True), 40, "snap")]
    shots = 2 if crit else 1
    for s in range(shots):
        for t in (0.25, 0.55, 0.85):
            keys.append((P(loose, fx=("arrow%.2f" % t,)), 40, "hold"))
        keys.append((P(loose, fx=("arrow1.00", "spark") + (("flash",) if crit and s == shots - 1 else ())), 80, "hold"))
        if s < shots - 1:
            keys += [(P(drawn, launch=True), 80, "snap"), (P(loose, launch=True), 40, "snap")]
    keys += [(P(loose, fx=("arrow1.00",)), 160, "hold"), (dict(r), 240, "smooth")]
    return keys


# ---------------------------------------------------------------------------------------------- shared rows
def stand(r):
    breathe = P(r, y=-0.4, lean=r.get("lean", 4) - 1, sh_n=r.get("sh_n", 10) + 2, el_n=r.get("el_n", 30) + 2)
    return [(dict(r), 680, "smooth"), (breathe, 680, "smooth"), (P(breathe, blink=1), 40, "hold"), (dict(breathe), 120, "hold")]


def dodge(r):
    out = P(r, x=-11, y=3, lean=-14, head=-6, hip_n=-4, knee_n=36, hip_f=-30, knee_f=40, sh_n=r.get("sh_n", 10) - 10,
            air=True)
    return [(dict(r), 0, "smooth"), (out, 40, "snap"), (P(out, x=-12, y=1, lean=-15), 160, "smooth"), (dict(r), 80, "smooth")]


def hurt(r):
    flinch = P(r, x=-2, lean=-13, head=-16, sh_n=r.get("sh_n", 10) - 14, el_n=r.get("el_n", 30) - 16, sh_f=30, el_f=40,
               ab_f=26, w=r.get("w", 0) - 22, knee_n=22, hip_n=-20, hip_f=16, knee_f=20)
    return [(dict(r), 0, "smooth"), (P(flinch, fx=("dim",)), 40, "snap"), (P(flinch, x=-3, fx=("dim",)), 120, "hold"),
            (dict(r), 120, "smooth")]


def death(r, d):
    low = -64 if d["fight"] not in ("cast", "shoot") else (70 if d["fight"] == "cast" else -50)
    stagger = P(r, x=-3, lean=-10, head=-14, sh_n=16, el_n=30, w=r.get("w", 0) - 30, knee_n=20)
    buckle = P(KNEEL, x=-2, lean=10, head=8, sh_n=34, el_n=14, sh_f=0, el_f=50, w=low, grip2=0)
    slump = P(KNEEL, x=-1, lean=24, head=16, sh_n=40, el_n=10, sh_f=20, el_f=40, w=low - 8, grip2=0)
    return [(dict(r), 0, "smooth"), (P(stagger, fx=("dim",)), 80, "snap"), (P(stagger, fx=("dim",)), 40, "hold"),
            (buckle, 120, "smooth"), (slump, 120, "slow"), (dict(slump), 200, "hold"),
            (P(slump, fx=("fade1",)), 120, "hold"), (P(slump, fx=("fade2",)), 120, "hold"),
            (P(slump, fx=("fade3",)), 160, "hold"),
            (P(slump, fx=("fade3", "alpha50")), 80, "hold"), (P(slump, fx=("fade3", "alpha25")), 80, "hold"),
            (P(slump, fx=("gone",)), 80, "hold")]


def attack(d, r, crit):
    from .signature import SIGNATURE                          # each character's own attack, when it has one
    if d.get("key") in SIGNATURE:
        return SIGNATURE[d["key"]](d, r, crit)
    f = d["fight"]
    if f == "thrust":
        return thrust(d, r, crit)
    if f == "slash":
        return slash(d, r, crit)
    if f == "chop":
        return slash(d, r, crit, heavy=True)
    if f == "dual":
        return dual(d, r, crit)
    if f == "cast":
        return cast(d, r, crit)
    if f == "spellblade":
        return cast(d, r, False, blade=True) if not crit else slash(d, r, True)
    if f == "shoot":
        return shoot(d, r, crit)
    raise KeyError(f)


def clips(d):
    """[(row name, keys, loop)]"""
    r = ready(d)
    return [("stand", stand(r), True), ("attack", attack(d, r, False), False), ("critical", attack(d, r, True), False),
            ("dodge", dodge(r), False), ("hurt", hurt(r), False), ("death", death(r, d), False)]
