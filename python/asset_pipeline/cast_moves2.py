#!/usr/bin/env python3
"""cast_moves2.py - motion styles for the 14 roster characters (cast_roster). Each has its OWN attack choreography, idle, dodge and death:

  darius   heavy overhead chop + shield bash; BLOCKS instead of dodging; slow
  leif     rising diagonal slash + flourish; shield sidestep
  corin    two-handed spin cut + rising second cut
  ilsa     rapier lunge and flurry; bouncy idle; light hop dodge
  kaida    cutlass twirl, slash, boot kick; swaggering idle (blade on the shoulder)
  ragnar   crouch, LEAP and axe slam with a ground burst; heavy breathing idle
  halden   measured halberd sweep + spike thrust; almost still idle; parry dodge
  idris    quarterstaff combo (low end, spin, overhead, thrust); fluid; bows after
  varek    sword cut then a spell blast from the free palm; glowing palm idle
  tamsin   staff raised in prayer, pillar of light on the target
  wilhelmina  stooped staff tap, thorns erupt at the target; slow
  nerys    crouch and throw both knives; knife-toss idle
  maren    drops to one knee for a double shot
  ysolde   sky shot: the arrow goes up, ice shards rain on the target

Rows are lists of cast_sheet.F frames (pose, ms, tags, fx, mouth, tint) and T in-betweens.
"""
from cast_sheet import F, T, ov, sh, shift_all, lift_feet, bob, hover


def idle(R, amp=1.0, ms=150, lean=0.5, **extra):
    return [F(bob(R, 0, **extra), ms + 20), F(bob(R, amp, lean, **extra), ms), F(bob(R, amp, lean, **extra), ms), F(bob(R, 0, **extra), ms + 20)]


def hurt(R, back=2.0, lk="lean", lean=-8.0, **kw):
    hit = ov(shift_all(R, -back), **{lk: R.get(lk, 0) + lean}, **kw)
    return [F(R, 60), F(hit, 90, mouth="key", tint="hurt"), F(ov(shift_all(R, -back), **{lk: R.get(lk, 0) + lean * 0.7}), 130, mouth="key"), F(R, 120)]


def death(R, steps, lk="lean", back=2.0, hold=240):
    """steps: list of (dy, lean, overrides) from the hit to the final slump; then flash and fade on the last pose."""
    hit = ov(shift_all(R, -back), **{lk: R.get(lk, 0) - 8})
    frames = [F(hit, 100, mouth="key", tint="hurt")]
    for k, (dy, lean, o) in enumerate(steps):
        q = ov(sh(shift_all(R, -back), pelvis=(0, dy)), **{lk: R.get(lk, 0) + lean}, **o)
        frames.append(F(q, hold if k == len(steps) - 1 else 150, mouth="key"))
    last = frames[-1].Q
    return frames + [F(last, 100, mouth="key", tint="flash"), F(last, 180, mouth="key", tint="fade")]


def crit_of(R, attack, glint="glint"):
    """Critical = crit flash + glint, the attack with longer anticipation holds and bigger effects."""
    out = [F(R, 90), F(R, 60, tint="flash"), F(R, 110, fx=glint)]
    for f in attack[1:]:
        if not hasattr(f, "Q"):
            out.append(f); continue
        g = F(f.Q, int(f.ms * (1.35 if (f.ms >= 120 and "strike" not in f.tags) else 1.0)), " ".join(f.tags), f.fx, f.mouth, f.tint)
        if g.fx and not g.fx.endswith("_big") and g.fx in BIG:
            g.fx = g.fx + "_big"
        out.append(g)
    return out


BIG = {"impact", "glint", "spark", "spell", "pillar", "thorns", "knives1", "knives2", "rain", "frost", "slam", "arrow1", "arrow2", "hit", "shield",
       "burst", "bolt1", "bolt2", "target", "volley"}


def rows_darius(R, K, A):
    raised = ov(R, spear_ang=-100, grip=(27, 17), lean=-6)                 # sword high behind the head (fit_reach keeps it in the arm)
    chop = ov(K, spear_ang=62, grip=(43, 44), lean=18)
    bash = ov(sh(K, pelvis=(3, 0), foot_f=(2, 0)), spear_ang=50, grip=(40, 42), shield_hand=(34, 37), lean=18)
    attack = [F(R, 160), T(1, 110), F(raised, 220, mouth="key"), F(ov(raised, spear_ang=-118), 200, mouth="key"),
              F(A(.6, spear_ang=-20, grip=(41, 33)), 50, "strike", fx="smear", mouth="key"), F(chop, 60, "strike", fx="impact", mouth="key"),
              F(chop, 220, mouth="key"), F(bash, 70, "strike", fx="shield", mouth="key"), F(bash, 150, mouth="key"), T(1, 120), F(R, 170)]
    return {"Idle": idle(R, 1.0, 200, 0.3),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 80), F(ov(sh(R, pelvis=(0, 1)), shield_hand=(30, 30), lean=2), 80),
                      F(ov(sh(shift_all(R, -2), pelvis=(0, 2)), shield_hand=(32, 27), lean=-2), 160, fx="shield"),
                      F(ov(sh(R, pelvis=(0, 1)), shield_hand=(29, 31), lean=1), 120), F(R, 120)],                     # he blocks, he does not leave the spot
            "Hurt": hurt(R, 1.0, lean=-5),
            "Death": death(R, [(3, 10, dict(spear_ang=80, grip=(40, 46))), (6, 18, dict(spear_ang=86, grip=(41, 50))),
                               (7, 26, dict(spear_ang=88, grip=(40, 51)))])}


def rows_leif(R0, K, A):
    R = ov(R0, grip=(42, 39), spear_ang=-110)                              # sword hand forward of the body: the forearm shows
    low = ov(sh(R, pelvis=(-1, 1)), spear_ang=150, grip=(32, 44), lean=0)
    rise = K
    flourish = ov(K, spear_ang=-78, grip=(43, 31), lean=8)
    attack = [F(R, 130), F(low, 150, mouth="key"), F(A(.5, spear_ang=-150, grip=(36, 42)), 50, mouth="key"),
              F(rise, 50, "strike", fx="smear", mouth="key"), F(rise, 120, fx="impact", mouth="key"), F(flourish, 120), T(1, 90), F(R, 140)]
    return {"Idle": idle(R, 1.0, 160, 0.6),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 80), F(ov(sh(shift_all(R, -2), shield_hand=(3, -3)), lean=-4), 80), F(ov(sh(shift_all(R, -5), shield_hand=(4, -3)), lean=-6), 110),
                      T(1, 80), F(R, 100)],
            "Hurt": hurt(R),
            "Death": death(R, [(2, 8, dict(spear_ang=-60, grip=(39, 40))), (5, 18, dict(spear_ang=-30, grip=(40, 45))), (7, 28, dict(spear_ang=-10, grip=(41, 48)))])}


def rows_corin(R, K, A):
    wind = ov(sh(R, pelvis=(-1, 0)), spear_ang=176, grip=(30, 39), lean=-4)
    cut = ov(K, spear_ang=2, grip=(44, 37))
    follow = ov(K, spear_ang=52, grip=(44, 48), lean=26)
    rise = ov(sh(K, pelvis=(1, 0)), spear_ang=-70, grip=(42, 30), lean=16)
    raise_ = ov(sh(R, pelvis=(-1, 0)), spear_ang=-100, grip=(33, 25), lean=-5)
    attack = [F(R, 130), T(1, 90), F(raise_, 150, mouth="key"), F(wind, 120, mouth="key"), F(A(.5, spear_ang=100, grip=(36, 42)), 50, mouth="key"),
              F(cut, 45, "strike", fx="smear", mouth="key"), F(follow, 90, fx="impact", mouth="key"), F(rise, 50, "strike", fx="smear", mouth="key"),
              F(rise, 130, mouth="key"), T(1, 90), F(R, 140)]
    return {"Idle": idle(R, 1.0, 150, 1.0, spear_ang=R["spear_ang"]),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 80), F(ov(shift_all(R, -3), lean=-2, spear_ang=-80), 80), F(ov(shift_all(R, -6), lean=-4, spear_ang=-84), 110, fx="dust"),
                      T(1, 80), F(R, 100)],
            "Hurt": hurt(R),
            "Death": death(R, [(3, 10, dict(spear_ang=-30, grip=(38, 44))), (6, 20, dict(spear_ang=10, grip=(39, 49))), (8, 30, dict(spear_ang=20, grip=(38, 51)))])}


def rows_ilsa(R, K, A):
    back = ov(shift_all(R, -2), lean=-2, grip=(34, 38))
    K = sh(K, grip=(-5, 0), pelvis=(-3, 0), foot_f=(-1, 0))
    ext = lambda dx: ov(sh(K, grip=(dx, 0)), spear_ang=-6)
    ext_ = lambda dx: ov(sh(K, grip=(dx, 0)), spear_ang=-6)
    attack = [F(R, 110), F(back, 110, mouth="key"), T(1, 45), F(K, 40, "strike", fx="impact", mouth="key"), F(ext(-5), 45, mouth="key"),
              F(ext(1), 40, "strike", fx="impact", mouth="key"), F(ext(-5), 40, mouth="key"), F(ext(2), 40, "strike", fx="impact", mouth="key"),
              F(ext(2), 120, mouth="key"), T(2, 80), F(ov(R, spear_ang=-84, grip=(38, 34)), 160), T(1, 90), F(R, 120)]       # salute
    return {"Idle": [F(R, 110), F(lift_feet(bob(R, -2), 2.0), 100, "air"), F(R, 110), F(bob(R, 1), 110)],   # bouncing on her toes
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 60), F(lift_feet(shift_all(R, -4, -4), 3.5), 70, "air"), F(lift_feet(shift_all(R, -7, -3), 2.5), 70, "air"),
                      F(shift_all(R, -7), 90), T(1, 70), F(R, 90)],
            "Hurt": hurt(R, 2.5, lean=-10),
            "Death": death(R, [(1, -10, dict(spear_ang=-50)), (4, -16, dict(spear_ang=30, grip=(36, 46))), (6, -20, dict(spear_ang=60, grip=(35, 50)))])}


def rows_kaida(R, K, A):
    twirl1 = ov(R, spear_ang=-90, grip=(42, 36), lean=2)
    twirl2 = ov(R, spear_ang=-20, grip=(43, 36), lean=6)
    kick = ov(sh(K, foot_f=(6, -5)), spear_ang=70, grip=(38, 43), lean=-6, shield_hand=(21, 39))
    back = ov(K, spear_ang=-60, grip=(45, 31), lean=10)
    attack = [F(R, 130), F(twirl1, 70), F(twirl2, 70), F(ov(R, spear_ang=-136, grip=(39, 27)), 120, mouth="key"),
              F(K, 50, "strike", fx="smear", mouth="key"), F(K, 100, fx="impact", mouth="key"), F(kick, 60, "air strike", fx="spark", mouth="key"),
              F(back, 50, "strike", fx="smear", mouth="key"), F(back, 140, mouth="key"), T(1, 90), F(R, 140)]
    return {"Idle": idle(R, 2.0, 170, -1.5),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 80), F(ov(shift_all(R, -2), lean=-14), 100, mouth="key"), F(ov(shift_all(R, -3), lean=-16), 120, mouth="key"), T(1, 80), F(R, 100)],
            "Hurt": hurt(R),
            "Death": death(R, [(2, 6, dict(spear_ang=60, grip=(38, 44))), (5, 14, dict(spear_ang=90, grip=(37, 49))), (7, 22, dict(spear_ang=95, grip=(36, 51)))])}


def rows_ragnar(R0, K, A):
    R = ov(R0, spear_ang=150, grip=(37, 44))                              # axe hanging low and back in both hands
    coil = ov(sh(R, pelvis=(0, 3)), spear_ang=-160, grip=(30, 36), lean=14)
    leap = lift_feet(ov(shift_all(R, 4, -9), spear_ang=-84, grip=(41, 18), lean=-4), 7.0)
    slam = K
    attack = [F(R, 160), F(coil, 200, mouth="key"), F(coil, 120, mouth="key"), F(ov(sh(R, pelvis=(1, -1.5)), spear_ang=-150, grip=(31, 27), lean=2), 60, mouth="key"), F(leap, 90, "air", mouth="key"), F(ov(leap, spear_ang=-60, grip=(42, 26)), 60, "air", mouth="key"),
              F(slam, 50, "strike", fx="slam", mouth="key"), F(slam, 200, mouth="key"), T(1, 140), F(R, 180)]
    return {"Idle": idle(R, 2.0, 190, 1.5),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 90), F(ov(shift_all(R, -3), lean=-6), 100), F(ov(shift_all(R, -4), lean=-2), 140), T(1, 100), F(R, 120)],
            "Hurt": hurt(R, 1.0, lean=-4),
            "Death": death(R, [(3, 20, dict(spear_ang=40, grip=(40, 46))), (6, 34, dict(spear_ang=70, grip=(42, 50))), (8, 44, dict(spear_ang=80, grip=(43, 52)))])}


def rows_halden(R, K, A):
    up = ov(R, spear_ang=-66, grip=(36, 36), lean=0)
    sweep = ov(K, spear_ang=40, grip=(36, 41))
    thrust = ov(sh(K, grip=(4, -1), pelvis=(1, 0)), spear_ang=-6)
    attack = [F(R, 170), F(up, 150, mouth="key"), F(A(.5, spear_ang=-40, grip=(38, 37)), 80, mouth="key"), F(sweep, 60, "strike", fx="smear", mouth="key"),
              F(sweep, 150, fx="impact", mouth="key"), F(thrust, 60, "strike", fx="impact", mouth="key"), F(thrust, 160, mouth="key"), T(1, 120), F(R, 180)]
    return {"Idle": idle(R, 0.5, 240, 0.2),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 90), F(ov(R, spear_ang=-30, grip=(37, 35)), 100), F(ov(shift_all(R, -2), spear_ang=-24, grip=(36, 34)), 150, fx="shield"),
                      T(1, 100), F(R, 120)],                                                      # a parry with the pole
            "Hurt": hurt(R, 1.5, lean=-6),
            "Death": death(R, [(2, 6, dict(spear_ang=-110, grip=(37, 40))), (5, 12, dict(spear_ang=-140, grip=(36, 44))), (7, 18, dict(spear_ang=-160, grip=(35, 47)))])}


def rows_idris(R, K, A):
    low = ov(sh(R, pelvis=(1, 0)), spear_ang=24, grip=(41, 40), lean=10)
    spin1 = ov(R, spear_ang=-90, grip=(38, 34), lean=6)
    spin2 = ov(R, spear_ang=-170, grip=(37, 34), lean=6)
    over = ov(K, spear_ang=-20, grip=(41, 33))
    attack = [F(R, 120), F(low, 50, "strike", fx="smear", mouth="key"), F(spin1, 50), F(spin2, 50), F(over, 50, "strike", fx="smear", mouth="key"),
              F(K, 50, "strike", fx="impact", mouth="key"), F(K, 120, mouth="key"), T(1, 90),
              F(ov(sh(R, pelvis=(0, 1)), lean=14, spear_ang=-80), 180), F(R, 130)]                 # the bow after the combo
    return {"Idle": idle(R, 1.0, 160, 1.0),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 60), T(1, 50), F(lift_feet(ov(shift_all(R, -4, -2), lean=-10), 2.4), 80, "air"), F(ov(shift_all(R, -7), lean=4), 100, fx="dust"),
                      T(1, 80), F(R, 100)],
            "Hurt": hurt(R),
            "Death": death(R, [(3, 8, dict(spear_ang=-50, grip=(40, 41))), (6, 16, dict(spear_ang=-30, grip=(42, 45))), (7, 22, dict(spear_ang=-20, grip=(42, 47)))])}


def rows_varek(R0, K, A):
    R = ov(R0, grip=(42, 40), spear_ang=-96)
    cut = ov(sh(R, pelvis=(1, 0)), spear_ang=30, grip=(43, 41), lean=12)
    cast = K
    attack = [F(R, 130), F(ov(R, spear_ang=-118, grip=(40, 27)), 140, mouth="key"), F(cut, 50, "strike", fx="smear", mouth="key"),
              F(cut, 110, mouth="key"), F(ov(cast, shield_hand=(38, 34)), 140, fx="glow", mouth="key"),
              F(cast, 50, "strike", fx="spell", mouth="key"), F(cast, 110, fx="spell2", mouth="key"), F(cast, 110, fx="target"), T(1, 90), F(R, 140)]
    return {"Idle": [F(R, 170, fx="glow"), F(bob(R, 1), 150), F(bob(R, 1), 150, fx="glow"), F(R, 170)],
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 60), F(ov(shift_all(R, -4), lean=-6), 60, tint="flash"), F(ov(shift_all(R, -7), lean=-4), 110), T(1, 80), F(R, 100)],
            "Hurt": hurt(R),
            "Death": death(R, [(1, -6, dict(spear_ang=-60)), (4, -12, dict(spear_ang=10, grip=(37, 46))), (6, -16, dict(spear_ang=40, grip=(36, 50)))])}


def rows_tamsin(R, K, A):
    pray = ov(R, hand_n=(36, 33), staff_hand=(38, 32), lean=2)
    over = ov(R, staff_hand=(40, 28), hand_n=(39, 30), staff_ang=-98, lean=-6, grip_t=24)
    drive = ov(sh(R, pelvis=(3, 1)), staff_hand=(44, 37), hand_n=(42, 38), staff_ang=-58, lean=12, grip_t=22)
    attack = [F(R, 150), F(pray, 180, fx="motes"), T(1, 90), F(over, 160, mouth="key"), F(over, 140, fx="charge", mouth="key"),
              F(drive, 50, "strike", fx="pillar", mouth="key"), F(drive, 130, fx="pillar2", mouth="key"), F(drive, 120, fx="target"), T(1, 110), F(R, 160)]
    return {"Idle": idle(R, 1.0, 190, 0.0, sway=-0.6),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 90), F(ov(R, staff_hand=(38, 30), hand_n=(40, 30), lean=-2, grip_t=26), 90),
                      F(ov(R, staff_hand=(38, 30), hand_n=(40, 30), lean=-2, grip_t=26), 200, fx="charge_big"), T(1, 90), F(R, 120)],   # a holy ward: she holds
            "Hurt": hurt(R),
            "Death": death(R, [(1, 6, dict(staff_ang=-80, sway=-2, staff_hand=(39, 37))), (2, 14, dict(staff_ang=-70, staff_hand=(41, 40))),
                               (3, 20, dict(staff_ang=-62, staff_hand=(43, 43)))])}


def rows_wilhelmina(R, K, A):
    lift = ov(sh(R, staff_hand=(0, -5)), staff_ang=-100, lean=-5)
    tap = ov(sh(R, staff_hand=(3, 4)), staff_ang=-76, lean=18)
    step = ov(shift_all(R, 4), lean=12)
    attack = [F(R, 200), F(ov(shift_all(R, 2), lean=11), 160), F(step, 180), F(shift_all(lift, 6), 200), F(ov(shift_all(lift, 6), hand_n=(46, 34)), 180, fx="motes"),
              F(shift_all(tap, 6), 70, "strike", fx="thorns", mouth="key"), F(shift_all(tap, 6), 160, fx="thorns2", mouth="key"), T(1, 120), F(shift_all(K, 4), 160, fx="motes"),
              T(2, 160), F(R, 220)]
    return {"Idle": idle(R, 0.6, 230, 0.3, sway=-0.4),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 120), F(ov(shift_all(R, -3), lean=-4), 120), F(ov(shift_all(R, -6), lean=-6), 160), T(1, 120), F(R, 140)],
            "Hurt": hurt(R, 1.5, lean=-6),
            "Death": death(R, [(1, 14, dict(staff_ang=-70, staff_hand=(41, 41))), (2, 20, dict(staff_ang=-62, staff_hand=(43, 44))),
                               (3, 26, dict(staff_ang=-56, staff_hand=(44, 46)))])}


def rows_nerys(R, K, A):
    cross = ov(sh(R, pelvis=(-1, 4), hand_f=(-9, 0), hand_n=(-9, -2)), lean_hi=38)
    attack = [F(R, 120), F(cross, 160, mouth="key"), F(K, 50, "strike", fx="knives1", mouth="key"), F(K, 80, fx="knives2", mouth="key"),
              F(K, 110, fx="hit", mouth="key"), T(1, 80), F(ov(R, hand_f=(38, 46), hand_n=(34, 44)), 120), F(R, 120)]
    return {"Idle": [F(R, 150), F(sh(R, hand_n=(0, -3)), 120), F(sh(R, hand_n=(0, -5)), 110), F(sh(R, hand_n=(0, -2)), 130)],   # tossing a knife
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 60), F(ov(sh(R, pelvis=(0, 3)), lean_hi=40), 60), T(1, 50), F(lift_feet(shift_all(R, -6, -1), 2.0), 80, "air"), F(shift_all(R, -7), 90, fx="dust"),
                      T(1, 70), F(R, 90)],
            "Hurt": hurt(R, lk="lean_hi", lean=-10),
            "Death": death(R, [(2, 10, {}), (4, 22, {}), (5, 30, {})], lk="lean_hi")}


def rows_maren(R, K, A):
    kneel = ov(R, pelvis=(25, 51.5), foot_n=(12, 57.4), foot_f=(33, 55.4), lean=4)
    nock = ov(kneel, draw=True, bow_hand=(37, 36), hand_n=(34, 36), bend=2.8)
    loose = lambda Q, **kw: ov(Q, draw=False, bend=2.6, **kw)
    attack = [F(R, 120), F(kneel, 120), T(1, 70), F(nock, 90), F(K, 100, mouth="key"), F(loose(K, hand_n=(13, 33)), 45, "strike", fx="arrow1"),
              F(nock, 70, fx="arrow2"), F(K, 80, mouth="key"), F(loose(K, hand_n=(13, 33)), 45, "strike", fx="arrow1"), F(loose(K, hand_n=(19, 36)), 110, fx="hit"),
              F(loose(kneel), 110), T(1, 90), F(R, 130)]
    return {"Idle": idle(R, 1.0, 160, 0.5),
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 60), F(ov(sh(R, pelvis=(0, 4)), lean=20), 60), F(lift_feet(ov(shift_all(R, -5, 3), lean=24), 1.5), 70, "air"),
                      F(ov(shift_all(R, -8, 2), lean=16), 80, fx="dust"), T(1, 70), F(R, 90)],                       # a tumbling roll back
            "Hurt": hurt(R),
            "Death": death(R, [(2, -6, dict(bow_ang=-70)), (5, -12, dict(bow_ang=-50, bow_hand=(33, 42))), (7, -16, dict(bow_ang=-40, bow_hand=(32, 46)))])}


def rows_ysolde(R, K, A):
    loose = lambda Q, **kw: ov(Q, draw=False, bend=2.6, **kw)
    aim = ov(K, draw=True)
    attack = [F(R, 150), F(shift_all(R, 3), 110), T(1, 80), F(ov(shift_all(A(.5), 3), draw=True, hand_n=(35, 29), bend=3.0), 120),
              F(shift_all(aim, 3), 160, mouth="key"), F(shift_all(aim, 3), 260, fx="glint", mouth="key"), F(aim, 140, mouth="key"),
              F(lift_feet(shift_all(loose(K, hand_n=(13, 26)), -4, -8), 6.0), 50, "strike air", fx="volley"),
              F(lift_feet(shift_all(loose(K, hand_n=(18, 29)), -7, -5), 4.0), 110, "air"), F(shift_all(loose(K, hand_n=(19, 30)), -7), 90, fx="rain"),
              F(shift_all(loose(K, hand_n=(19, 31)), -7), 110, fx="frost"), T(2, 100), F(R, 150)]
    return {"Idle": [F(R, 260), F(R, 240, fx="glint"), F(bob(R, 0.5), 240), F(R, 260)],                      # she holds still; frost glints on the bow
            "Attack": attack, "Critical": crit_of(R, attack),
            "Dodge": [F(R, 100), F(shift_all(R, -4), 120), F(shift_all(R, -8), 160), T(2, 110), F(R, 120)],          # a glide, no lean
            "Hurt": hurt(R),
            "Death": death(R, [(2, 6, dict(bow_ang=-80)), (4, 12, dict(bow_ang=-60, bow_hand=(34, 42))), (6, 18, dict(bow_ang=-45, bow_hand=(33, 46)))])}


ROWS = {"darius": rows_darius, "leif": rows_leif, "corin": rows_corin, "ilsa": rows_ilsa, "kaida": rows_kaida, "ragnar": rows_ragnar,
        "halden": rows_halden, "idris": rows_idris, "varek": rows_varek, "tamsin": rows_tamsin, "wilhelmina": rows_wilhelmina, "nerys": rows_nerys,
        "maren": rows_maren, "ysolde": rows_ysolde}
