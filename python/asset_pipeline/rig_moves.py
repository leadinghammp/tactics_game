#!/usr/bin/env python3
"""rig_moves.py - the animations keyed on the Rigby rigs, one set per way of fighting, tuned per character.

A key states a moment:  t seconds; hip (forward, up) and lean / head (degrees forward) as changes from the standing pose;
arms an (near) and af (far) as (upper, fore) screen directions (0 forward, 90 down, -90 up) or ik(angle, reach), left
out = where the standing pose has them; w / oa weapon directions; fn / ff each foot's (forward, up) from where it stands;
ease = how the movement leaves the key.  Distances are for Ilsa's legs and are scaled to each body.

Effects are (from, to, effect[, effect at `to`]): shown while from <= t < to, numbers sliding toward the second form.
"""
from __future__ import annotations


def ik(angle, reach):
    return ("ik", angle, reach)


def k(t, **kw):
    return dict(dict(t=t, ease="easeInOut"), **kw)


def span(t0, t1, e, e1=None):
    return (t0, t1, e, e1)


def spark(t, kind="fxhit", dx=0, dy=0):
    return [span(t, t + 0.04, (kind, dx, dy, 0)), span(t + 0.04, t + 0.08, (kind, dx, dy, 1))]


def slash(t, r, a0, a1, wd, dx=0, dy=0, ramp=None):
    tail = (ramp,) if ramp else ()
    return [span(t, t + 0.04, ("cres", r, a0, a1, wd, dx, dy) + tail), span(t + 0.04, t + 0.08, ("cres", r, a0 * 0.4 + a1 * 0.6, a1 + 6, wd * 0.65, dx, dy + 1) + tail),
            span(t + 0.08, t + 0.12, ("arc", r, a0 * 0.4 + a1 * 0.6, a1 + 6, wd * 0.65, dx, dy + 1) + tail)]


# ------------------------------------------------------------------------------------------------ shared
def idle(period=1.6, drop=1.2, tip=3, **guard_kw):
    mid = k(period / 2, hip=(0, -drop), lean=1.5, head=-1.5, dw=-tip, darm=3, **guard_kw)
    return dict(loop=True, keys=[k(0.0, **guard_kw), mid, k(period, **guard_kw)])


def hop_back(far=22, high=7, **hold):
    """The dodge: sink, spring back, land, come home.  `hold` keeps the arms and weapon ready."""
    return dict(keys=[
        k(0.0),
        k(0.10, hip=(-2, -5), lean=4, ease="easeIn", **hold),
        k(0.18, hip=(-far * .35, 0), lean=-18, head=6, fn=(-6, 0), ff=(-5, 5), ease="linear", **hold),
        k(0.30, hip=(-far * .8, high), lean=-20, head=8, fn=(-far * .9, 9), ff=(-far * .65, 11), ease="easeIn", **hold),
        k(0.42, hip=(-far, -8), lean=-5, fn=(-far * 1.1, 0), ff=(-far * .85, 0), ease="easeOut", **hold),
        k(0.56, hip=(-far * .95, -3), fn=(-far * 1.1, 0), ff=(-far * .85, 0), **hold),
        k(0.72, hip=(-far * .45, 0), lean=5, fn=(-far * .55, 4), ff=(-far * .3, 0)),
        k(0.90)])


def block(**hold):
    """Shield or weapon brought up; the blow skids the body back a little."""
    return dict(keys=[
        k(0.0),
        k(0.12, hip=(-2, -5), lean=2, ease="easeIn", **hold),
        k(0.18, hip=(-7, -7), lean=-9, head=-3, ff=(-3, 0), fn=(-7, 0), ease="easeOut", **hold),
        k(0.34, hip=(-10, -6), lean=-5, ff=(-6, 0), fn=(-11, 0), **hold),
        k(0.52, hip=(-8, -4), lean=0, ff=(-6, 0), fn=(-9, 0), **hold),
        k(0.78)],
        fx=spark(0.16, "fxhit", 0, 0) + [span(0.18, 0.28, ("dust", -10, 0)), span(0.28, 0.38, ("dust", -12, 1))])


def hurt(sag=False):
    back = dict(keys=[
        k(0.0, ease="linear"),
        k(0.06, hip=(-4, -2), lean=-22, head=-18, an=(140, 100), af=(-25, -65), w=115, ease="easeOut"),
        k(0.18, hip=(-7, -5), lean=-17, head=-10, an=(125, 90), af=(10, -30), w=100, fn=(-6, 0), ff=(-3, 0)),
        k(0.36, hip=(-5, -5), lean=-6, head=2, fn=(-6, 0), ff=(-3, 0)),
        k(0.52, hip=(-2, -3), fn=(-4, 0), ff=(-1, 0)),
        k(0.72)])
    if sag:                                                            # the frail fold forward
        back["keys"][1] = k(0.06, hip=(-3, -4), lean=-10, head=-14, an=(95, 60), af=(70, 30), ease="easeOut")
        back["keys"][2] = k(0.20, hip=(-5, -9), lean=22, head=20, an=(80, 40), af=(90, 50), fn=(-4, 0), ff=(-2, 0))
        back["keys"][3] = k(0.42, hip=(-5, -8), lean=16, head=12, fn=(-4, 0), ff=(-2, 0))
    return back


# ------------------------------------------------------------------------------------------------ one-handed swords
def rapier():                                                          # Ilsa: gather, lunge thrust
    return {
        "normal": dict(keys=[
            k(0.0), k(0.20, hip=(-3, -2), lean=-6, an=(122, 35), w=-6, af=(45, 12), fn=(-1, 0)),
            k(0.36, hip=(-5, -3), lean=-10, head=3, an=(142, 18), w=-9, af=(30, -2), fn=(-1, 0), ease="easeIn"),
            k(0.44, hip=(1, -2), lean=4, an=(88, 8), w=-5, af=(80, 55), ff=(7, 4), ease="linear"),
            k(0.48, hip=(10, -7), lean=19, head=-9, an=(6, -2), w=-2, af=(168, 188), fn=(-3, 0), ff=(15, 0), ease="easeOut"),
            k(0.60, hip=(12, -8), lean=22, head=-8, an=(3, -6), w=-6, af=(174, 196), fn=(-3, 0), ff=(15, 0)),
            k(0.76, hip=(11, -7), lean=19, head=-7, an=(12, 3), w=4, af=(170, 190), fn=(-3, 0), ff=(15, 0)),
            k(0.92, hip=(6, -3), lean=8, head=-2, an=(52, 30), w=18, af=(132, 118), fn=(-2, 0), ff=(8, 3)), k(1.16)],
            fx=slash(0.48, 13, -86, 38, 4.0, -6, 0) + spark(0.52)),
        "crit": dict(keys=[
            k(0.0), k(0.24, hip=(-4, -9), lean=12, head=-4, an=(125, 70), w=40, af=(60, 28), fn=(-3, 0), ff=(3, 0)),
            k(0.52, hip=(-6, -13), lean=17, head=-8, an=(160, 168), w=184, af=(28, -12), fn=(-4, 0), ff=(3, 0), ease="easeIn"),
            k(0.60, hip=(3, -4), lean=20, head=-8, an=(158, 150), w=176, af=(20, -5), ff=(10, 5), ease="linear"),
            k(0.72, hip=(18, 10), lean=22, head=-8, an=(150, 110), w=150, af=(15, -10), fn=(5, 11), ff=(24, 15), ease="easeOut"),
            k(0.84, hip=(31, 14), lean=10, an=(-70, -55), w=-62, af=(130, 150), fn=(21, 15), ff=(36, 17), ease="easeIn"),
            k(0.92, hip=(41, 2), lean=26, head=-10, an=(6, 2), w=6, af=(165, 190), fn=(31, 6), ff=(48, 2), ease="linear"),
            k(1.00, hip=(43, -12), lean=29, head=-12, an=(18, 16), w=20, af=(170, 195), fn=(31, 0), ff=(51, 0), ease="easeOut"),
            k(1.22, hip=(42, -10), lean=25, head=-9, an=(22, 14), w=14, af=(165, 188), fn=(31, 0), ff=(51, 0)),
            k(1.40, hip=(30, -1), lean=4, an=(-45, -82), w=-88, af=(120, 100), fn=(27, 3), ff=(32, 0)),
            k(1.60, hip=(12, -2), an=(40, 5), w=10, af=(118, 90), fn=(7, 4), ff=(14, 0)), k(1.84)],
            fx=slash(0.84, 16, -170, -40, 4.2, -4, -2) + slash(0.92, 17, -60, 52, 4.6, -10, 1) + spark(0.96, "fxcrit")
            + slash(1.40, 13, -170, -80, 3.0, -2, -2)),
        "dodge": hop_back(23, 7, an=(52, 8), w=-24, af=(60, 30)),
        "hurt": hurt()}


def cross_slash():                                                     # Leif: high diagonal cut behind the shield
    shield = ik(30, 0.5)
    return {
        "normal": dict(keys=[
            k(0.0), k(0.18, hip=(-3, -3), lean=-6, an=(-40, -110), w=-140, af=shield),
            k(0.34, hip=(-4, -4), lean=-10, head=3, an=(-75, -140), w=-165, af=shield, ease="easeIn"),
            k(0.44, hip=(3, -2), lean=6, an=(-60, -75), w=-80, af=shield, ff=(9, 5), ease="linear"),
            k(0.48, hip=(10, -7), lean=20, head=-7, an=(15, 25), w=38, af=shield, ff=(15, 0), ease="easeOut"),
            k(0.62, hip=(11, -8), lean=24, head=-6, an=(55, 70), w=84, af=shield, ff=(15, 0)),
            k(0.80, hip=(9, -6), lean=16, an=(62, 60), w=70, af=shield, ff=(15, 0)),
            k(0.98, hip=(4, -2), lean=5, an=(80, 50), w=45, ff=(6, 3)), k(1.20)],
            fx=slash(0.46, 17, -125, 40, 5.0, -7, -3) + spark(0.50)),
        "crit": dict(keys=[
            k(0.0), k(0.26, hip=(-4, -10), lean=14, an=(110, 140), w=165, af=shield),
            k(0.44, hip=(-5, -12), lean=18, head=-6, an=(125, 160), w=178, af=shield, ff=(2, 0), ease="easeIn"),
            k(0.56, hip=(6, -3), lean=16, an=(60, 30), w=20, af=shield, ff=(14, 5), ease="linear"),
            k(0.62, hip=(14, -5), lean=14, an=(-25, -40), w=-52, af=shield, ff=(21, 0), ease="easeOut"),
            k(0.84, hip=(16, -2), lean=-4, an=(-85, -115), w=-128, af=shield, fn=(8, 0), ff=(21, 0), ease="easeIn"),
            k(0.98, hip=(26, 10), lean=6, an=(-80, -100), w=-105, af=shield, fn=(18, 11), ff=(32, 13), ease="easeIn"),
            k(1.10, hip=(34, -12), lean=30, head=-10, an=(35, 45), w=55, af=shield, fn=(23, 0), ff=(42, 0), ease="easeOut"),
            k(1.36, hip=(33, -10), lean=24, head=-7, an=(55, 62), w=68, af=shield, fn=(23, 0), ff=(42, 0)),
            k(1.62, hip=(16, -2), lean=4, an=(80, 45), w=40, af=shield, fn=(8, 4), ff=(20, 0)), k(1.90)],
            fx=slash(0.60, 17, 60, -75, 4.4, -6, 2) + slash(1.08, 21, -135, 62, 6.2, -9, -4) + spark(1.12, "fxcrit")),
        "dodge": block(af=ik(10, 0.5), an=(120, 70), w=30),
        "hurt": hurt()}


def heavy_chop():                                                      # Darius: slow high raise, the blade falls
    shield = ik(36, 0.5)
    return {
        "normal": dict(keys=[
            k(0.0), k(0.26, hip=(-3, -4), lean=-5, an=(-10, -95), w=-100, af=shield, fn=(-2, 0)),
            k(0.52, hip=(-4, -4), lean=-11, head=3, an=(-55, -125), w=-140, af=shield, fn=(-2, 0), ease="easeIn"),
            k(0.62, hip=(4, -3), lean=8, an=(-35, -50), w=-50, af=shield, ff=(9, 5), ease="linear"),
            k(0.66, hip=(9, -10), lean=26, head=-8, an=(38, 52), w=62, af=shield, ff=(13, 0), ease="easeOut"),
            k(0.90, hip=(9, -11), lean=28, head=-7, an=(46, 60), w=68, af=shield, ff=(13, 0)),
            k(1.14, hip=(5, -4), lean=12, an=(70, 55), w=66, af=shield, ff=(6, 3)), k(1.40)],
            fx=slash(0.64, 19, -115, 50, 5.6, -7, -4) + spark(0.68) + [span(0.68, 0.76, ("dust", 24, 0)), span(0.76, 0.86, ("dust", 24, 1))]),
        "crit": dict(keys=[
            k(0.0), k(0.30, hip=(-4, -9), lean=14, an=(120, 80), w=60, af=ik(5, 0.5)),
            k(0.62, hip=(-5, -6), lean=-12, head=4, an=(-60, -130), w=-150, af=shield, fn=(-3, 0), ease="easeIn"),
            k(0.78, hip=(8, 12), lean=2, an=(-80, -110), w=-118, af=shield, fn=(2, 12), ff=(14, 14), ease="easeOut"),
            k(0.92, hip=(16, 15), lean=-4, an=(-85, -115), w=-125, af=shield, fn=(11, 15), ff=(22, 16), ease="easeIn"),
            k(1.02, hip=(26, -14), lean=34, head=-12, an=(45, 62), w=70, af=shield, fn=(16, 0), ff=(32, 0), ease="easeOut"),
            k(1.34, hip=(26, -13), lean=32, head=-8, an=(50, 66), w=74, af=shield, fn=(16, 0), ff=(32, 0)),
            k(1.62, hip=(14, -3), lean=8, an=(78, 62), w=66, af=shield, fn=(6, 4), ff=(16, 0)), k(1.92)],
            fx=slash(1.00, 23, -135, 65, 7.0, -10, -4) + spark(1.04, "fxcrit") + [span(1.04, 1.14, ("dust", 40, 0)), span(1.14, 1.26, ("dust", 40, 1))]),
        "dodge": block(af=ik(8, 0.5)),
        "hurt": hurt()}


def corsair():                                                         # Kaida: loose wrist, a rising sweep and a turn back
    return {
        "normal": dict(keys=[
            k(0.0), k(0.18, hip=(-2, -4), lean=6, an=(125, 155), w=170, af=(60, 20)),
            k(0.30, hip=(-3, -5), lean=9, head=-3, an=(135, 175), w=195, af=(50, 0), ease="easeIn"),
            k(0.40, hip=(4, -3), lean=10, an=(60, 50), w=40, af=(120, 140), ff=(10, 5), ease="linear"),
            k(0.44, hip=(9, -6), lean=12, an=(-15, -35), w=-48, af=(150, 170), ff=(14, 0), ease="easeOut"),
            k(0.56, hip=(10, -5), lean=6, an=(-60, -90), w=-110, af=(155, 175), ff=(14, 0)),
            k(0.66, hip=(11, -6), lean=14, an=(10, 20), w=15, af=(120, 100), ff=(14, 0), ease="easeOut"),
            k(0.84, hip=(8, -4), lean=8, an=(60, 40), w=35, ff=(14, 0)), k(1.10)],
            fx=slash(0.42, 16, 75, -80, 4.2, -6, 2) + spark(0.46) + slash(0.62, 14, -120, 20, 3.2, -4, -1)),
        "crit": dict(keys=[
            k(0.0), k(0.22, hip=(-3, -10), lean=12, an=(150, 175), w=185, af=(40, 5)),
            k(0.34, hip=(8, -4), lean=14, an=(30, 15), w=5, af=(150, 165), ff=(16, 5), ease="linear"),
            k(0.40, hip=(16, -6), lean=16, an=(-30, -50), w=-65, af=(160, 178), ff=(23, 0), ease="easeOut"),
            k(0.58, hip=(20, -5), lean=4, an=(-110, -150), w=-170, af=(40, 10), fn=(10, 0), ff=(23, 0)),
            k(0.70, hip=(30, 4), lean=18, an=(0, -8), w=-12, af=(155, 175), fn=(22, 8), ff=(40, 6), ease="easeIn"),
            k(0.78, hip=(36, -9), lean=26, head=-8, an=(40, 55), w=60, af=(165, 185), fn=(24, 0), ff=(46, 0), ease="easeOut"),
            k(0.98, hip=(36, -10), lean=20, an=(150, 165), w=175, af=(60, 20), fn=(24, 0), ff=(46, 0), ease="easeIn"),
            k(1.10, hip=(40, -6), lean=10, an=(-40, -60), w=-70, af=(150, 170), fn=(28, 0), ff=(48, 0), ease="easeOut"),
            k(1.34, hip=(32, -3), lean=4, an=(60, 20), w=10, fn=(24, 0), ff=(40, 0)),
            k(1.58, hip=(14, -2), fn=(8, 5), ff=(18, 0)), k(1.84)],
            fx=slash(0.38, 17, 80, -85, 4.6, -6, 2) + spark(0.42) + slash(0.74, 18, -130, 55, 5.0, -8, -2) + slash(1.08, 19, 110, -75, 5.4, -6, 3)
            + spark(1.12, "fxcrit")),
        "dodge": hop_back(25, 9, an=(30, -10), w=-45, af=(150, 130)),
        "hurt": hurt()}


def spellblade():                                                      # Varek: cut, then the casting hand
    return {
        "normal": dict(keys=[
            k(0.0), k(0.18, hip=(-3, -3), lean=-4, an=(-50, -120), w=-150, af=(60, 20)),
            k(0.30, hip=(-3, -4), lean=-8, an=(-70, -135), w=-162, af=(50, 10), ease="easeIn"),
            k(0.42, hip=(7, -7), lean=18, head=-6, an=(30, 45), w=58, af=(120, 100), ff=(13, 0), ease="easeOut"),
            k(0.58, hip=(6, -6), lean=8, an=(100, 80), w=70, af=(150, 120), ff=(13, 0)),
            k(0.74, hip=(8, -6), lean=12, an=(110, 90), w=75, af=(0, -4), ff=(13, 0), ease="easeOut"),
            k(0.94, hip=(6, -5), lean=8, an=(108, 88), w=72, af=(5, 0), ff=(13, 0)), k(1.22)],
            fx=slash(0.40, 17, -115, 50, 5.2, -6, -3) + spark(0.44)
            + [span(0.62, 0.74, ("orb", "far", 4, 0, 2.0, "fx_blue"), ("orb", "far", 4, 0, 4.2, "fx_blue")),
               span(0.74, 0.82, ("bolt", 22, 0, 13, "fx_blue", "af")), span(0.82, 0.90, ("bolt", 44, 0, 11, "fx_blue", "af")), span(0.74, 0.86, ("ring", -8, -6, 3, "fx_blue"))]),
        "crit": dict(keys=[
            k(0.0), k(0.30, hip=(-3, -6), lean=4, an=(100, 120), w=140, af=(-20, -60)),
            k(0.70, hip=(-4, -7), lean=-8, head=-6, an=(110, 130), w=150, af=(-60, -90), ease="easeIn"),
            k(0.86, hip=(2, -3), lean=8, an=(-60, -110), w=-135, af=(100, 70), ff=(8, 4), ease="linear"),
            k(0.92, hip=(9, -8), lean=22, head=-8, an=(35, 50), w=64, af=(150, 130), ff=(14, 0), ease="easeOut"),
            k(1.12, hip=(5, -5), lean=0, an=(115, 100), w=80, af=(150, 170), ff=(14, 0)),
            k(1.26, hip=(11, -8), lean=18, an=(130, 105), w=80, af=(0, -4), ff=(14, 0), ease="easeOut"),
            k(1.54, hip=(7, -7), lean=12, an=(120, 100), w=78, af=(4, 0), ff=(14, 0)), k(1.90)],
            fx=[span(0.14, 0.40, ("orb", "far", 2, -2, 1.5, "fx_blue"), ("orb", "far", 0, -4, 4.4, "fx_blue")),
                span(0.40, 0.72, ("orb", "far", 0, -6, 4.4, "fx_blue"), ("orb", "far", 0, -6, 5.2, "fx_blue"))]
            + slash(0.90, 22, -120, 55, 7.0, -6, -3, "fx_blue") + spark(0.94)
            + [span(1.16, 1.26, ("orb", "far", 5, 0, 3.0, "fx_blue"), ("orb", "far", 5, 0, 5.2, "fx_blue")),
               span(1.26, 1.34, ("bolt", 24, 0, 17, "fx_blue", "af")), span(1.34, 1.42, ("bolt", 46, 0, 15, "fx_blue", "af")),
               span(1.42, 1.50, ("bolt", 68, 0, 11, "fx_blue", "af")), span(1.26, 1.40, ("ring", -12, -6, 4, "fx_blue"))]),
        "dodge": hop_back(20, 5, an=(70, 40), w=-10, af=(0, -20)),
        "hurt": hurt()}


# ------------------------------------------------------------------------------------------------ two hands
def longsword():                                                       # Corin: low draw, rising cut, falling cut
    two = dict(one_hand=False, post=False)
    return {
        "normal": dict(keys=[
            k(0.0), k(0.20, hip=(-3, -5), lean=4, an=(112, 70), w=150, **two),
            k(0.34, hip=(-5, -6), lean=6, head=-4, an=(125, 95), w=170, ease="easeIn", **two),
            k(0.44, hip=(4, -6), lean=14, an=(70, 30), w=40, ff=(10, 4), ease="linear", **two),
            k(0.48, hip=(10, -6), lean=12, an=(5, -25), w=-40, ff=(15, 0), ease="easeOut", **two),
            k(0.66, hip=(11, -4), lean=2, an=(-30, -65), w=-80, ff=(15, 0), **two),
            k(0.86, hip=(9, -5), lean=10, an=(40, 10), w=-30, ff=(15, 0), **two),
            k(1.02, hip=(4, -2), lean=4, an=(70, 40), w=20, ff=(6, 3), **two), k(1.24)],
            fx=slash(0.46, 19, 90, -55, 5.2, -6, 2) + spark(0.50)),
        "crit": dict(keys=[
            k(0.0), k(0.28, hip=(-4, -12), lean=16, an=(115, 90), w=168, **two),
            k(0.46, hip=(10, -4), lean=18, an=(30, -10), w=-20, ff=(18, 5), ease="linear", **two),
            k(0.52, hip=(18, -4), lean=6, an=(-35, -70), w=-85, ff=(24, 0), ease="easeOut", **two),
            k(0.74, hip=(22, 2), lean=-8, an=(-60, -105), w=-130, fn=(14, 4), ff=(26, 4), ease="easeIn", **two),
            k(0.92, hip=(32, 13), lean=4, an=(-65, -100), w=-115, fn=(24, 13), ff=(40, 15), ease="easeIn", **two),
            k(1.02, hip=(40, -13), lean=32, head=-10, an=(40, 55), w=62, fn=(28, 0), ff=(48, 0), ease="easeOut", **two),
            k(1.32, hip=(40, -12), lean=28, head=-6, an=(48, 60), w=68, fn=(28, 0), ff=(48, 0), **two),
            k(1.62, hip=(18, -3), lean=6, an=(70, 40), w=10, fn=(10, 4), ff=(22, 0), **two), k(1.92)],
            fx=slash(0.48, 19, 90, -80, 5.0, -6, 2) + spark(0.52) + slash(1.00, 23, -130, 60, 6.6, -10, -4) + spark(1.04, "fxcrit")),
        "dodge": hop_back(21, 6, an=(40, -20), w=-55, one_hand=False),
        "hurt": hurt()}


def halberd():                                                         # Halden: planted stance, a measured chop, then the point
    two = dict(one_hand=False, post=False)
    return {
        "normal": dict(keys=[
            k(0.0), k(0.28, hip=(-2, -4), lean=-3, an=(20, -50), w=-80, **two),
            k(0.52, hip=(-4, -5), lean=-9, head=3, an=(-40, -110), w=-125, ease="easeIn", **two),
            k(0.64, hip=(3, -5), lean=8, an=(0, -35), w=-40, ff=(8, 4), ease="linear", **two),
            k(0.68, hip=(8, -9), lean=22, head=-7, an=(45, 30), w=32, ff=(12, 0), ease="easeOut", **two),
            k(0.94, hip=(8, -10), lean=23, head=-6, an=(52, 36), w=38, ff=(12, 0), **two),
            k(1.18, hip=(4, -3), lean=8, an=(40, -20), w=-50, ff=(5, 3), **two), k(1.46)],
            fx=slash(0.66, 22, -120, 30, 6.0, -8, -4) + spark(0.70) + [span(0.70, 0.80, ("dust", 28, 0)), span(0.80, 0.92, ("dust", 28, 1))]),
        "crit": dict(keys=[
            k(0.0), k(0.32, hip=(-4, -9), lean=10, an=(120, 60), w=165, **two),
            k(0.52, hip=(-4, -9), lean=12, head=-4, an=(130, 70), w=175, ease="easeIn", **two),
            k(0.68, hip=(6, -7), lean=14, an=(30, 0), w=-5, ff=(10, 0), **two),
            k(0.84, hip=(0, -4), lean=-6, an=(-45, -110), w=-128, ease="easeIn", **two),
            k(1.00, hip=(10, -12), lean=26, an=(45, 35), w=40, ff=(14, 0), ease="easeOut", **two),
            k(1.22, hip=(1, -7), lean=6, an=(120, 20), w=0, ff=(14, 0), ease="easeIn", **two),
            k(1.34, hip=(24, -11), lean=24, head=-8, an=(8, -2), w=-2, fn=(12, 0), ff=(32, 0), ease="easeOut", **two),
            k(1.60, hip=(24, -10), lean=20, an=(14, 4), w=2, fn=(12, 0), ff=(32, 0), **two),
            k(1.88, hip=(10, -3), lean=4, an=(40, -20), w=-60, fn=(5, 4), ff=(14, 0), **two), k(2.16)],
            fx=slash(0.66, 22, 130, -10, 5.4, -6, 2) + spark(0.70) + slash(0.98, 24, -125, 42, 6.8, -8, -5) + spark(1.02)
            + [span(1.32, 1.40, ("streak", 6, 0, 28, 0, 4.0)), span(1.40, 1.48, ("ring", 5, 0, 6))] + spark(1.36, "fxcrit", 4, 0)),
        "dodge": block(an=(30, -50), w=-80, one_hand=False),
        "hurt": hurt()}


def great_axe():                                                       # Ragnar: the whole body behind a long swing
    two = dict(one_hand=False, post=False)
    return {
        "normal": dict(keys=[
            k(0.0), k(0.26, hip=(-4, -8), lean=10, an=(105, 125), w=160, **two),
            k(0.52, hip=(-3, -2), lean=-14, head=2, an=(-70, -130), w=-150, fn=(-3, 0), ease="easeIn", **two),
            k(0.64, hip=(5, -3), lean=6, an=(-45, -60), w=-60, ff=(10, 5), ease="linear", **two),
            k(0.68, hip=(11, -13), lean=34, head=-12, an=(50, 62), w=66, ff=(15, 0), ease="easeOut", **two),
            k(0.96, hip=(11, -14), lean=36, head=-10, an=(56, 68), w=72, ff=(15, 0), **two),
            k(1.24, hip=(6, -5), lean=14, an=(70, 50), w=50, ff=(7, 3), **two), k(1.54)],
            fx=slash(0.66, 22, -130, 55, 7.0, -8, -5) + spark(0.70) + [span(0.70, 0.80, ("dust", 28, 0)), span(0.80, 0.94, ("dust", 28, 1))]),
        "crit": dict(keys=[
            k(0.0), k(0.34, hip=(-5, -13), lean=22, an=(120, 150), w=175, **two),
            k(0.60, hip=(-5, -14), lean=24, head=-6, an=(128, 160), w=185, ease="easeIn", **two),
            k(0.76, hip=(10, 12), lean=6, an=(30, -20), w=-35, fn=(4, 10), ff=(18, 14), ease="easeOut", **two),
            k(0.94, hip=(24, 17), lean=-14, an=(-70, -120), w=-140, fn=(17, 16), ff=(31, 18), ease="easeIn", **two),
            k(1.04, hip=(36, -16), lean=40, head=-14, an=(55, 68), w=74, fn=(24, 0), ff=(44, 0), ease="easeOut", **two),
            k(1.42, hip=(36, -15), lean=38, head=-10, an=(58, 70), w=76, fn=(24, 0), ff=(44, 0), **two),
            k(1.72, hip=(18, -5), lean=12, an=(70, 50), w=50, fn=(10, 4), ff=(22, 0), **two), k(2.04)],
            fx=slash(1.02, 27, -140, 65, 8.5, -10, -5) + spark(1.06, "fxcrit")
            + [span(1.06, 1.18, ("dust", 40, 0)), span(1.18, 1.30, ("dust", 40, 1)), span(1.30, 1.44, ("dust", 40, 2))]),
        "dodge": hop_back(18, 3, an=(60, 20), w=-30, one_hand=False),
        "hurt": hurt()}


def quarterstaff():                                                    # Idris: low sweep, high turn, straight thrust
    two = dict(one_hand=False, post=False)
    return {
        "normal": dict(keys=[
            k(0.0), k(0.20, hip=(-3, -6), lean=6, an=(110, 40), w=165, **two),
            k(0.34, hip=(5, -8), lean=16, an=(50, 10), w=20, ff=(11, 4), ease="easeIn", **two),
            k(0.40, hip=(10, -9), lean=18, an=(10, -20), w=-18, ff=(15, 0), ease="easeOut", **two),
            k(0.58, hip=(9, -4), lean=0, an=(-30, -90), w=-110, ff=(15, 0), **two),
            k(0.72, hip=(5, -7), lean=4, an=(120, 20), w=0, ff=(15, 0), ease="easeIn", **two),
            k(0.80, hip=(14, -9), lean=22, head=-7, an=(6, -2), w=0, ff=(20, 0), ease="easeOut", **two),
            k(1.00, hip=(13, -8), lean=19, an=(14, 4), w=2, ff=(20, 0), **two),
            k(1.18, hip=(5, -2), lean=4, an=(50, 0), w=-40, ff=(7, 3), **two), k(1.40)],
            fx=slash(0.36, 19, 120, -20, 4.6, -6, 2) + spark(0.42) + [span(0.78, 0.86, ("streak", 2, 0, 22, 0, 3.0))] + spark(0.82, "fxhit", 3, 0)),
        "crit": dict(keys=[
            k(0.0), k(0.22, hip=(-3, -9), lean=10, an=(120, 90), w=170, **two),
            k(0.36, hip=(8, -8), lean=18, an=(10, -25), w=-25, ff=(14, 0), ease="easeOut", **two),
            k(0.50, hip=(8, -4), lean=-4, an=(-70, -120), w=-135, ff=(14, 0), **two),
            k(0.64, hip=(14, -9), lean=22, an=(45, 50), w=52, ff=(19, 0), ease="easeOut", **two),
            k(0.82, hip=(20, 8), lean=0, an=(-60, -100), w=-120, fn=(14, 10), ff=(28, 12), ease="easeIn", **two),
            k(0.96, hip=(32, -12), lean=28, head=-9, an=(45, 55), w=60, fn=(20, 0), ff=(40, 0), ease="easeOut", **two),
            k(1.14, hip=(28, -8), lean=8, an=(125, 25), w=0, fn=(20, 0), ff=(40, 0), ease="easeIn", **two),
            k(1.24, hip=(40, -11), lean=26, head=-8, an=(4, -2), w=0, fn=(24, 0), ff=(48, 0), ease="easeOut", **two),
            k(1.50, hip=(39, -10), lean=22, an=(12, 4), w=2, fn=(24, 0), ff=(48, 0), **two),
            k(1.76, hip=(16, -3), lean=4, an=(40, -20), w=-60, fn=(9, 4), ff=(20, 0), **two), k(2.04)],
            fx=slash(0.32, 19, 120, -25, 4.4, -6, 2) + spark(0.38) + slash(0.60, 19, -140, 50, 4.6, -6, -2) + spark(0.66)
            + slash(0.94, 21, -125, 60, 5.6, -8, -4) + [span(1.22, 1.30, ("streak", 4, 0, 28, 0, 4.0))] + spark(1.26, "fxcrit", 4, 0)),
        "dodge": hop_back(25, 11, an=(20, -30), w=-60, one_hand=False),
        "hurt": hurt()}


def spear():                                                           # Brisa: spear couched, driven from behind the shield
    shield = ik(24, 0.5)
    low = dict(post=False)
    return {
        "normal": dict(keys=[
            k(0.0), k(0.20, hip=(-3, -4), lean=-2, an=(125, 40), w=-6, af=shield, **low),
            k(0.38, hip=(-6, -6), lean=-8, head=3, an=(160, 30), w=-2, af=ik(8, 0.5), ease="easeIn", **low),
            k(0.46, hip=(3, -5), lean=10, an=(95, 15), w=0, af=shield, ff=(10, 4), ease="linear", **low),
            k(0.50, hip=(14, -9), lean=24, head=-8, an=(2, 0), w=0, af=(130, 90), fn=(-2, 0), ff=(18, 0), ease="easeOut", **low),
            k(0.74, hip=(14, -9), lean=22, head=-6, an=(8, 2), w=2, af=(125, 90), fn=(-2, 0), ff=(18, 0), **low),
            k(0.96, hip=(6, -3), lean=8, an=(80, 20), w=-20, af=shield, ff=(8, 3), **low), k(1.22)],
            fx=[span(0.48, 0.54, ("streak", 4, 0, 24, 0, 3.4)), span(0.54, 0.62, ("ring", 4, 0, 5))] + spark(0.50, "fxhit", 3, 0)),
        "crit": dict(keys=[
            k(0.0), k(0.28, hip=(-4, -13), lean=18, head=-10, an=(130, 20), w=0, af=ik(5, 0.5), **low),
            k(0.50, hip=(-6, -14), lean=22, head=-12, an=(145, 25), w=0, af=ik(5, 0.5), ff=(2, 0), ease="easeIn", **low),
            k(0.64, hip=(16, -7), lean=26, head=-10, an=(110, 15), w=0, af=ik(5, 0.5), fn=(6, 5), ff=(28, 6), ease="linear", **low),
            k(0.78, hip=(38, -4), lean=26, head=-10, an=(60, 10), w=0, af=ik(30, 0.5), fn=(28, 6), ff=(50, 5), ease="linear", **low),
            k(0.86, hip=(50, -13), lean=28, head=-9, an=(0, -2), w=-3, af=(135, 90), fn=(36, 0), ff=(60, 0), ease="easeOut", **low),
            k(1.14, hip=(50, -12), lean=26, an=(4, 0), w=-5, af=(135, 90), fn=(36, 0), ff=(60, 0), **low),
            k(1.34, hip=(44, -4), lean=4, an=(-40, -50), w=-55, af=shield, fn=(34, 0), ff=(52, 0), **low),
            k(1.66, hip=(18, -3), lean=4, an=(100, 40), w=-90, af=shield, fn=(12, 5), ff=(22, 0), **low), k(1.96)],
            fx=[span(0.30, 0.42, ("dust", -10, 0)), span(0.64, 0.78, ("speed", 3)), span(0.78, 0.86, ("speed", 4)),
                span(0.84, 0.92, ("streak", 7, 0, 30, -4, 4.4)), span(0.92, 1.02, ("ring", 5, 0, 6))] + spark(0.88, "fxcrit", 4, 0)
            + slash(1.30, 22, -70, 0, 3.6, -4, 4)),
        "dodge": block(af=ik(8, 0.5)),
        "hurt": hurt()}


# ------------------------------------------------------------------------------------------------ spells
def caster(spell, ramp, slow=1.0):
    """Gather the light on the raised staff, then send it.  spell: bolt (Soraya), pillar (Tamsin), thorns (Wilhelmina)."""
    up = dict(post=False)
    t = lambda x: round(x * slow, 2)
    def release(at, far):
        if spell == "bolt":
            return [span(at, at + 0.08, ("bolt", 34, -2, 13, ramp)), span(at + 0.08, at + 0.16, ("bolt", 54, -2, 11, ramp)),
                    span(at + 0.16, at + 0.22, ("bolt", 72, -2, 8, ramp)), span(at, at + 0.14, ("ring", 0, 0, 5, ramp))]
        return [span(at + 0.08 * i, at + 0.08 * (i + 1) + (0.06 if i == 2 else 0), (spell, far, i, ramp) if spell == "pillar" else (spell, far, i)) for i in range(4)]
    n_far = 38 if spell != "thorns" else 36
    return {
        "normal": dict(keys=[
            k(0.0), k(t(0.24), hip=(-1, -2), lean=-3, an=(30, -45), w=-86, af=(70, 20), **up),
            k(t(0.56), hip=(-3, -1), lean=-8, head=-6, an=(-15, -80), w=-80, af=(40, -20), ease="easeIn", **up),
            k(t(0.70), hip=(5, -5), lean=12, head=-2, an=(5, -15), w=-30, af=(10, -5), ff=(8, 0), ease="easeOut", **up),
            k(t(0.98), hip=(5, -5), lean=10, an=(15, -5), w=-24, af=(14, 0), ff=(8, 0), **up),
            k(t(1.24), hip=(2, -2), lean=3, an=(40, -30), w=-80, ff=(3, 2), **up), k(t(1.46))],
            fx=[span(t(0.18), t(0.64), ("orb", "tip", 0, -1, 1.6, ramp), ("orb", "tip", 0, -1, 5.0, ramp))] + release(t(0.68), n_far)),
        "crit": dict(keys=[
            k(0.0), k(t(0.28), hip=(-2, -8), lean=12, head=10, an=(60, -30), w=-92, af=(60, 10), **up),
            k(t(0.62), hip=(-2, -9), lean=14, head=12, an=(55, -35), w=-92, af=(55, 5), **up),
            k(t(0.94), hip=(-3, 0), lean=-8, head=-10, an=(-45, -85), w=-84, af=(-30, -70), ease="easeInOut", **up),
            k(t(1.24), hip=(-4, 2), lean=-11, head=-12, an=(-55, -95), w=-86, af=(-40, -85), ease="easeIn", **up),
            k(t(1.38), hip=(8, -7), lean=18, head=-4, an=(10, -10), w=-26, af=(4, -8), ff=(11, 0), ease="easeOut", **up),
            k(t(1.80), hip=(8, -7), lean=14, an=(18, -2), w=-22, af=(10, -2), ff=(11, 0), **up),
            k(t(2.06), hip=(3, -2), lean=3, an=(40, -30), w=-80, ff=(4, 2), **up), k(t(2.30))],
            fx=[span(t(0.20), t(0.92), ("orb", "tip", 0, -1, 1.5, ramp), ("orb", "tip", 0, -3, 4.2, ramp)),
                span(t(0.92), t(1.32), ("orb", "tip", 0, -4, 4.4, ramp), ("orb", "tip", 0, -5, 7.0, ramp)),
                span(t(1.00), t(1.14), ("ring", 0, -3, 8, ramp)), span(t(1.18), t(1.32), ("ring", 0, -5, 11, ramp))]
            + release(t(1.36), n_far) + (release(t(1.52), n_far + 22) if spell != "bolt" else [span(t(1.38), t(1.52), ("ring", 2, 0, 9, ramp))])),
        "dodge": hop_back(17, 4, an=(30, -35), w=-70, post=False),
        "hurt": hurt(sag=spell != "bolt")}


# ------------------------------------------------------------------------------------------------ daggers
def knives():                                                          # Nerys: two cuts and a thrown blade
    return {
        "normal": dict(keys=[
            k(0.0), k(0.18, hip=(-3, -8), lean=10, an=(150, 130), w=150, af=(40, -10), oa=-20),
            k(0.30, hip=(-4, -9), lean=12, an=(165, 120), w=140, af=(30, -20), oa=-28, ease="easeIn"),
            k(0.40, hip=(8, -9), lean=20, an=(0, -10), w=-8, af=(150, 130), oa=150, ff=(13, 0), ease="easeOut"),
            k(0.52, hip=(10, -10), lean=22, an=(70, 80), w=70, af=(-60, -100), oa=-110, ff=(13, 0)),
            k(0.64, hip=(11, -8), lean=18, an=(90, 80), w=60, af=(20, 10), oa=15, ff=(13, 0), ease="easeOut"),
            k(0.88, hip=(8, -5), lean=8, ff=(13, 0)), k(1.14)],
            fx=slash(0.38, 13, -120, 25, 3.4, -4, 0) + spark(0.42)
            + [span(0.62, 0.70, ("knife", 10, -1, 0)), span(0.70, 0.78, ("knife", 30, -3, 0)), span(0.78, 0.86, ("knife", 52, -4, 0))]),
        "crit": dict(keys=[
            k(0.0), k(0.22, hip=(-4, -13), lean=18, an=(150, 140), w=160, af=(150, 135), oa=150),
            k(0.36, hip=(14, -8), lean=24, an=(20, 0), w=0, af=(160, 150), oa=165, ff=(22, 6), fn=(4, 4), ease="easeOut"),
            k(0.48, hip=(22, -10), lean=20, an=(120, 130), w=150, af=(0, -15), oa=-10, fn=(12, 0), ff=(28, 0), ease="easeOut"),
            k(0.62, hip=(24, -9), lean=10, an=(-60, -95), w=-105, af=(60, 40), oa=40, fn=(14, 0), ff=(28, 0)),
            k(0.76, hip=(30, 14), lean=8, an=(-70, -90), w=-95, af=(-50, -80), oa=-90, fn=(22, 13), ff=(38, 16), ease="easeIn"),
            k(0.88, hip=(40, -12), lean=30, head=-10, an=(40, 50), w=55, af=(30, 40), oa=45, fn=(28, 0), ff=(48, 0), ease="easeOut"),
            k(1.12, hip=(40, -11), lean=26, an=(120, 125), w=140, af=(10, 0), oa=0, fn=(28, 0), ff=(48, 0)),
            k(1.36, hip=(30, -3), lean=2, an=(100, 80), w=70, af=(40, 10), fn=(20, 4), ff=(34, 0)),
            k(1.58, hip=(12, -2), fn=(7, 4), ff=(15, 0)), k(1.82)],
            fx=slash(0.34, 14, -120, 25, 3.6, -4, 0) + spark(0.38) + slash(0.46, 13, 110, -30, 3.2, -4, 2) + spark(0.50)
            + slash(0.86, 17, -125, 60, 5.4, -6, -2) + spark(0.90, "fxcrit")
            + [span(1.10, 1.18, ("knife", 20, 4, 0)), span(1.18, 1.26, ("knife", 40, 3, 0))]),
        "dodge": hop_back(26, 9, an=(130, 120), w=140, af=(30, 10), oa=0),
        "hurt": hurt()}


def rogue():                                                           # Tobias: a low rush and two stabs
    return {
        "normal": dict(keys=[
            k(0.0), k(0.20, hip=(-4, -12), lean=26, head=-14, an=(140, 60), w=20, af=(150, 130)),
            k(0.34, hip=(-5, -13), lean=28, head=-15, an=(150, 50), w=14, af=(155, 135), ease="easeIn"),
            k(0.46, hip=(14, -9), lean=30, head=-14, an=(80, 10), w=0, af=(140, 120), fn=(5, 5), ff=(22, 5), ease="linear"),
            k(0.52, hip=(24, -11), lean=28, head=-12, an=(0, -4), w=-4, af=(165, 175), fn=(10, 0), ff=(30, 0), ease="easeOut"),
            k(0.66, hip=(23, -11), lean=24, an=(100, 40), w=10, af=(150, 130), fn=(10, 0), ff=(30, 0)),
            k(0.74, hip=(26, -10), lean=26, an=(-8, -20), w=-24, af=(165, 175), fn=(10, 0), ff=(30, 0), ease="easeOut"),
            k(0.94, hip=(18, -5), lean=10, an=(70, 40), w=30, fn=(8, 3), ff=(22, 0)), k(1.20)],
            fx=[span(0.46, 0.52, ("speed", 3))] + slash(0.50, 12, -80, 40, 3.0, -4, 0) + spark(0.54) + slash(0.72, 12, 70, -50, 2.8, -4, 0) + spark(0.76)),
        "crit": dict(keys=[
            k(0.0), k(0.30, hip=(-5, -14), lean=30, head=-16, an=(155, 130), w=160, af=(150, 130), ff=(2, 0), ease="easeIn"),
            k(0.46, hip=(20, 8), lean=24, an=(150, 120), w=140, af=(20, -10), fn=(10, 10), ff=(30, 12), ease="easeOut"),
            k(0.62, hip=(52, 14), lean=6, an=(-80, -100), w=-100, af=(150, 130), fn=(46, 14), ff=(60, 17), ease="easeIn"),
            k(0.72, hip=(62, -12), lean=-18, an=(120, 150), w=165, af=(40, 10), fn=(52, 0), ff=(68, 0), ease="easeOut"),
            k(0.84, hip=(56, -11), lean=-22, an=(140, 175), w=185, af=(30, 0), fn=(52, 0), ff=(68, 0)),
            k(0.94, hip=(50, -9), lean=-10, an=(180, 185), w=188, af=(40, 20), fn=(46, 0), ff=(68, 0), ease="easeOut"),
            k(1.18, hip=(50, -8), lean=-6, an=(165, 170), w=170, fn=(46, 0), ff=(66, 0)),
            k(1.46, hip=(28, 6), lean=-8, an=(80, 50), w=40, fn=(22, 9), ff=(36, 9)),
            k(1.66, hip=(6, -8), lean=6, fn=(2, 0), ff=(10, 0)), k(1.90)],
            fx=[span(0.30, 0.46, ("speed", 3))] + slash(0.68, 18, -130, 60, 5.2, -8, -2) + spark(0.72, "fxcrit") + slash(0.92, 15, -40, 190, 4.0, 4, 0) + spark(0.96)),
        "dodge": hop_back(27, 4, an=(120, 60), w=20, af=(40, 10)),
        "hurt": hurt()}


# ------------------------------------------------------------------------------------------------ bows
def drawing(aim, level):
    """The drawing hand for a bow aimed along `aim`, `level` 0..3 from the grip back to the cheek."""
    return (ik(aim - 8, .62), ik(aim - 40, .30), ik(aim + 215, .30), ik(aim + 196, .50))[level]


def bow(style):
    """style: gold (Pip: one charged shot), volley (Maren: three), ice (Ysolde: into the sky, ice falls)."""
    def aim_at(t, aim, level, hip=(0, -3), lean=-3, arrow=True, **kw):
        return k(t, hip=hip, lean=lean, af=ik(aim, 1.1), w=aim, an=drawing(aim, level), draw=level / 3.0, arrow=arrow, **kw)

    def loosed(t, aim, hip=(-2, -3), lean=-8, **kw):
        return k(t, hip=hip, lean=lean, af=ik(aim, 1.1), w=aim, an=ik(aim + 200, .46), draw=0.0, arrow=False, ease="easeOut", **kw)

    def shaft(at, dx=18, dy=0, ang=0):
        return [span(at, at + 0.08, ("loose", dx, dy, ang)), span(at + 0.08, at + 0.16, ("trail", dx + 30, dy, ang), ("trail", dx + 52, dy, ang))]
    stance = dict(fn=(-5, 0), ff=(6, 0))
    shot_aim = -48 if style == "ice" else -3
    normal = [k(0.0), aim_at(0.22, 14, 0, lean=0, arrow=True, **stance), aim_at(0.36, 0 if style != "ice" else -20, 1, **stance),
              aim_at(0.50, shot_aim, 2, **stance), aim_at(0.66, shot_aim, 3, lean=-6, **stance), aim_at(0.86, shot_aim, 3, lean=-7, ease="linear", **stance),
              loosed(0.90, shot_aim, **stance), loosed(1.06, shot_aim + 6, **stance), k(1.28, af=ik(30, 0.95), w=20, **stance), k(1.50)]
    fx = shaft(0.88, 18, 0 if style != "ice" else -16, 0 if style != "ice" else -48) + [span(0.88, 0.92, ("ring", 0, 0, 4))]
    if style == "ice":
        fx += [span(1.04 + 0.08 * i, 1.12 + 0.08 * i, ("shards", 44, i, "fx_ice")) for i in (0, 1, 3)]
    crit = [k(0.0), k(0.24, hip=(-2, -10), lean=12, an=(-130, -60), af=ik(70, .9), w=60, arrow=True, draw=0.0, **stance),
            aim_at(0.44, 16, 0, hip=(-1, -8), lean=8, **stance), aim_at(0.60, shot_aim, 2, hip=(-2, -6), lean=-2, **stance),
            aim_at(0.80, shot_aim, 3, hip=(-3, -6), lean=-7, **stance), aim_at(1.22, shot_aim, 3, hip=(-3, -7), lean=-10, ease="linear", **stance),
            loosed(1.26, shot_aim, hip=(-7, -6), lean=-16, **stance), loosed(1.50, shot_aim + 8, hip=(-8, -5), lean=-10, **stance),
            k(1.76, af=ik(30, 0.95), w=20, hip=(-4, -2), **stance), k(2.02)]
    charge = {"gold": "fx_gold", "volley": "fx_green", "ice": "fx_ice"}[style]
    cfx = [span(0.64, 1.00, ("orb", "far", 7, 0, 1.6, charge), ("orb", "far", 7, 0, 3.0, charge)),
           span(1.00, 1.24, ("orb", "far", 7, 0, 3.2, charge), ("orb", "far", 7, 0, 4.4, charge)), span(0.96, 1.08, ("ring", 0, 0, 6, charge))]
    if style == "volley":
        cfx += shaft(1.24, 20, 2, 6) + shaft(1.24, 18, -5, -4) + shaft(1.24, 16, 9, 14)
    elif style == "ice":
        cfx += shaft(1.24, 14, -20, -56) + [span(1.38 + 0.08 * i, 1.46 + 0.08 * i, ("shards", 44, i, "fx_ice")) for i in range(4)]
        cfx += [span(1.46 + 0.08 * i, 1.54 + 0.08 * i, ("shards", 64, i, "fx_ice")) for i in range(4)]
    else:
        cfx += shaft(1.24, 20, 0, 0) + [span(1.26, 1.34, ("streak", 28, 0, 24, 0, 2.4, "fx_gold")), span(1.34, 1.42, ("streak", 52, 0, 28, 0, 2.0, "fx_gold")),
                                        span(1.42, 1.50, ("streak", 66, 0, 16, 0, 1.2, "fx_gold"))] + spark(1.26, "fxhit", 8, 0)
    return {"normal": dict(keys=normal, fx=fx), "crit": dict(keys=crit, fx=cfx),
            "dodge": hop_back(24 if style != "ice" else 20, 8, af=ik(35, .95), w=15, an=ik(100, .8)),
            "hurt": hurt()}


# ------------------------------------------------------------------------------------------------ who fights how
#            way of fighting, idle (period, depth of breath, tip sway)
CAST = {
    "ilsa": (rapier, (1.6, 1.2, 4)), "leif": (cross_slash, (1.3, 1.3, 4)), "darius": (heavy_chop, (2.0, 1.8, 2)),
    "kaida": (corsair, (1.4, 1.1, 6)), "varek": (spellblade, (1.7, 1.2, 3)), "corin": (longsword, (1.5, 1.1, 3)),
    "halden": (halberd, (2.2, 1.0, 1)), "ragnar": (great_axe, (2.0, 2.0, 2)), "idris": (quarterstaff, (1.9, 1.1, 1)),
    "brisa": (spear, (1.7, 1.0, 1)), "soraya": (lambda: caster("bolt", "fx_arcane"), (2.0, 0.9, 1)),
    "tamsin": (lambda: caster("pillar", "fx_gold", 1.05), (2.2, 0.9, 1)), "wilhelmina": (lambda: caster("thorns", "fx_green", 1.18), (2.4, 1.0, 1)),
    "nerys": (knives, (1.2, 1.4, 6)), "tobias": (rogue, (1.6, 1.0, 4)), "pip": (lambda: bow("gold"), (1.1, 1.4, 4)),
    "maren": (lambda: bow("volley"), (1.5, 1.1, 3)), "ysolde": (lambda: bow("ice"), (2.1, 0.8, 2)),
}


def animations(key):
    """The quick, per-character set (see rig_style.py); base_animations has the plain choreography."""
    import rig_style
    return rig_style.animations(key)


def base_animations(key):
    way, (period, drop, tip) = CAST[key]
    out = {"idle": idle(period, drop, tip)}
    out.update(way())
    return out
