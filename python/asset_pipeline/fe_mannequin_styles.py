#!/usr/bin/env python3
"""fe_mannequin_styles.py - ten combat-style pose templates.

Each style is a short sequence of key poses (ready, preparation, strike, recovery) built by posing the body's own idle
mannequin. Poses are authored with ABSOLUTE limb directions, so they are easy to read and hold on any body variant:

    angle 0 = forward, 90 = straight down, 180 = back, -90 = straight up        (degrees, from the joint to the free end)
    torso / head = lean in degrees (+ = forward, - = back), head relative to the torso
    arm_n, arm_f, leg_n, leg_f = (absolute angle, length scale)
    plant = keep the lowest foot on the ground (default); shift = (dx, dy) in pixels

Real-world rules built into the poses: weight stays over the support foot (a lunge reaches forward with the rear leg straight
and the torso leaning into it; a back-weighted wind-up leans away before the strike), strikes lead with the hips, the off-hand
balances the strike, kicks stand on one leg and lean back, and a thrown weapon leaves the hand and flies on.

Per-frame weapon data (absolute angle or forearm offset, visibility, projectile, bow state, off-hand angle) is stored beside the
pose in mq.STYLE_META. Styles: stealth, brute, kneeling archery, finesse, caster, guardian, martial, dual wield, polearm, thrower.
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_mannequin as mq                      # noqa: E402
import fe_mannequin_variants as mv             # noqa: E402

N = None


def F(torso=0, head=0, arm_n=N, arm_f=N, leg_n=(90, 1.0), leg_f=(90, 1.0), shift=(0, 0), plant=True,
      w=N, wo=0, wv=True, proj=N, oa=N, bow=N, expr=N):
    return dict(torso=torso, head=head, arm_n=arm_n, arm_f=arm_f, leg_n=leg_n, leg_f=leg_f, shift=shift, plant=plant,
                w=w, wo=wo, wv=wv, proj=proj, oa=oa, bow=bow, expr=expr)


STYLES = {
    # ------------------------------------------------------------------------------------------ 1
    "stealth": dict(
        label="Stealth - low prowl, reverse-grip dagger, strike from behind", weapon="dagger", ms=95,
        frames=[
            F(32, 10, (55, 1.0), (25, 1.0), (55, .7), (120, .68), expr="focus", wo=180),
            F(36, 12, (62, 1.0), (15, 1.0), (45, .7), (132, .68), shift=(1, 0), expr="focus", wo=180),
            F(40, 14, (125, 1.0), (10, 1.0), (52, .75), (135, .78), expr="grit", wo=180),
            F(44, 16, (10, 1.05), (120, 1.0), (30, .9), (160, .95), expr="shout", wo=0),
            F(28, 8, (70, 1.0), (40, 1.0), (65, .72), (115, .7), shift=(-3, 0), expr="focus", wo=180),
        ]),
    # ------------------------------------------------------------------------------------------ 2
    "brute": dict(
        label="Brute - wide stance, two-hand overhead smash, heavy recovery", weapon="hammer", two_hand=True, ms=110,
        frames=[
            F(8, 0, (30, 1.0), (60, 1.2), (58, .92), (122, .92), w=-120, expr="focus"),
            F(-14, -8, (-60, 1.0), (-50, 1.3), (65, .95), (115, .95), w=-110, expr="grit"),
            F(-22, -10, (-95, 1.05), (-90, 1.35), (68, .95), (112, .95), shift=(-1, 0), w=-100, expr="grit"),
            F(36, 14, (50, 1.0), (55, 1.2), (40, .95), (150, 1.0), w=55, expr="shout"),
            F(40, 16, (70, 1.0), (70, 1.2), (40, .95), (150, 1.0), w=78, expr="shout"),
            F(15, 4, (25, 1.0), (40, 1.2), (58, .92), (122, .92), w=-45, expr="focus"),
        ]),
    # ------------------------------------------------------------------------------------------ 3
    "kneeling_archery": dict(
        label="Archery - kneeling shot: ready, draw, full draw, release, recover", weapon="bow", ms=90,
        frames=[
            F(4, 0, (0, 1.0), (50, 1.7), (22, .82), (162, .8), bow="ready", expr="focus"),
            F(2, 0, (0, 1.0), (100, 1.7), (22, .82), (162, .8), bow="draw", expr="focus"),
            F(0, 0, (0, 1.0), (128, 1.7), (22, .82), (162, .8), bow="hold", expr="grit"),
            F(1, -2, (0, 1.0), (150, 1.7), (22, .82), (162, .8), shift=(-1, 0), bow="release", expr="shout"),
            F(4, 0, (10, 1.0), (45, 1.7), (22, .82), (162, .8), bow="ready", expr="focus"),
        ]),
    # ------------------------------------------------------------------------------------------ 4
    "finesse": dict(
        label="Finesse - en garde, feint, lunge, recover", weapon="sword", ms=85,
        frames=[
            F(6, 4, (-18, 1.0), (-105, 1.0), (52, .95), (128, .95), w=-15, expr="focus"),
            F(8, 4, (-30, 1.0), (-110, 1.0), (52, .95), (128, .95), shift=(1, 0), w=-40, expr="focus"),
            F(28, 14, (-2, 1.15), (-125, 1.0), (28, .97), (176, 1.0), w=-2, expr="shout"),
            F(12, 6, (-12, 1.0), (-100, 1.0), (50, .95), (130, .95), w=-10, expr="focus"),
        ]),
    # ------------------------------------------------------------------------------------------ 5
    "caster": dict(
        label="Caster - channel, gather, release, follow through", weapon="staff", two_hand=True, ms=100,
        frames=[
            F(-4, -4, (-70, 1.0), (-110, 1.2), (86, 1.0), (94, 1.0), w=-90, expr="focus"),
            F(-10, -6, (-85, 1.05), (-100, 1.3), (86, 1.0), (94, 1.0), shift=(0, -2), plant=False, w=-92, expr="grit"),
            F(14, 6, (-8, 1.1), (-5, 1.4), (65, .95), (115, .95), w=-8, expr="shout"),
            F(10, 4, (15, 1.05), (10, 1.3), (70, .97), (110, .97), w=12, expr="focus"),
        ]),
    # ------------------------------------------------------------------------------------------ 6
    "guardian": dict(
        label="Guardian - brace behind the shield, bash, stab over the rim", weapon="sword", shield=True, ms=100,
        frames=[
            F(14, 8, (130, 1.0), (-10, 1.0), (60, .9), (120, .9), w=-150, expr="focus"),
            F(16, 8, (140, 1.0), (-45, 1.0), (60, .9), (120, .9), w=-160, expr="grit"),
            F(30, 14, (150, 1.0), (0, 1.1), (38, .95), (150, 1.0), w=-150, expr="shout"),
            F(26, 10, (-12, 1.1), (-30, 1.0), (40, .95), (148, 1.0), w=-12, expr="shout"),
            F(14, 8, (130, 1.0), (-10, 1.0), (60, .9), (120, .9), w=-150, expr="focus"),
        ]),
    # ------------------------------------------------------------------------------------------ 7
    "martial": dict(
        label="Martial - guard, chamber, punch, knee chamber, kick (unarmed)", weapon=None, ms=85,
        frames=[
            F(10, 4, (-25, .9), (-55, .9), (55, .95), (125, .95), expr="focus"),
            F(-8, -4, (170, .9), (-30, .9), (60, .95), (120, .95), expr="grit"),
            F(26, 12, (-5, 1.1), (150, .8), (45, .97), (145, 1.0), expr="shout"),
            F(-12, -4, (-60, .9), (-40, .9), (-20, .95), (90, 1.0), expr="grit"),
            F(-22, -8, (150, 1.0), (-80, 1.0), (2, 1.05), (92, 1.0), expr="shout"),
            F(4, 0, (-25, .9), (-55, .9), (60, .95), (120, .95), expr="focus"),
        ]),
    # ------------------------------------------------------------------------------------------ 8
    "dual_wield": dict(
        label="Dual wield - cross guard, wind-up twist, spin slash, over-swing", weapon="sword", offhand="dagger", ms=75,
        frames=[
            F(12, 4, (35, 1.0), (20, 1.0), (55, .95), (125, .95), w=-40, oa=-140, expr="focus"),
            F(-24, -10, (175, 1.0), (-170, 1.0), (62, .95), (118, .95), w=190, oa=170, expr="grit"),
            F(18, 8, (-10, 1.1), (10, 1.1), (45, .97), (140, 1.0), w=-10, oa=15, expr="shout"),
            F(30, 12, (60, 1.0), (40, 1.0), (38, .97), (150, 1.0), w=55, oa=35, expr="shout"),
            F(12, 4, (35, 1.0), (20, 1.0), (55, .95), (125, .95), w=-40, oa=-140, expr="focus"),
        ]),
    # ------------------------------------------------------------------------------------------ 9
    "polearm": dict(
        label="Polearm - guard, draw back, thrust, sweep", weapon="spear", two_hand=True, ms=95,
        frames=[
            F(8, 0, (25, 1.0), (45, 1.3), (58, .93), (122, .93), w=-30, expr="focus"),
            F(-10, -4, (165, 1.05), (150, 1.3), (62, .95), (118, .95), w=-5, expr="grit"),
            F(28, 12, (0, 1.1), (10, 1.5), (35, .97), (160, 1.0), w=0, expr="shout"),
            F(14, 6, (40, 1.0), (50, 1.3), (50, .95), (135, .95), w=40, expr="grit"),
            F(8, 0, (25, 1.0), (45, 1.3), (58, .93), (122, .93), w=-30, expr="focus"),
        ]),
    # ------------------------------------------------------------------------------------------ 10
    "thrower": dict(
        label="Thrower - ready, wind back, release, follow through (javelin leaves the hand)", weapon="spear", ms=90,
        frames=[
            F(6, 0, (-70, 1.0), (-20, 1.2), (60, .95), (120, .95), w=-15, expr="focus"),
            F(-22, -8, (170, 1.1), (-20, 1.2), (70, .95), (110, .95), w=-8, expr="grit"),
            F(24, 10, (-25, 1.15), (160, 1.0), (38, .97), (150, 1.0), wv=False, proj=(14, -6, -8), expr="shout"),
            F(34, 14, (60, 1.0), (170, 1.0), (40, .97), (135, 1.0), wv=False, proj=(34, -9, -6), expr="shout"),
            F(10, 4, (40, 1.0), (150, 1.0), (60, .95), (120, .95), wv=False, expr="focus"),
        ]),
}


def clip_name(name):
    return f"style_{name}"


def register():
    for name, st in STYLES.items():
        fr = st["frames"]
        mq.STYLE_META[clip_name(name)] = dict(
            weapon_angle=[f["w"] for f in fr], weapon_offset=[f["wo"] for f in fr], weapon_visible=[f["wv"] for f in fr],
            projectile=[f["proj"] for f in fr], offhand_angle=[f["oa"] for f in fr],
            bow=[f["bow"] for f in fr] if st["weapon"] == "bow" else None, exprs=[f["expr"] for f in fr])
        mq.FPS_MS[clip_name(name)] = st["ms"]


register()


def build_style(body, name):
    """Pose the body's idle frame into the style's key poses and store them like a template clip."""
    st = STYLES[name]
    L0, m0, k0 = mv.load(body, "idle")
    base = (L0[0], m0[0], tuple(int(v) for v in k0[0]))
    Ls, Ms, Ks = [], [], []
    for fr in st["frames"]:
        lean = fr["torso"]
        var = dict(torso=(1, 1, lean), head=(1, 1, fr["head"]), shift=fr["shift"], plant=fr["plant"])
        for key, lid in (("arm_n", mv.ARM_N), ("arm_f", mv.ARM_F)):
            if fr[key] is not None:
                ang, ln = fr[key]
                var[key] = (ln, 1, mv.rel_rot(base[0], lid, ang, lean))
        for key, lid in (("leg_n", mv.LEG_N), ("leg_f", mv.LEG_F)):
            ang, ln = fr[key]
            var[key] = (ln, 1, mv.rel_rot(base[0], lid, ang))
        L2, m2, k2 = mv.transform_frame(base[0], base[1], base[2], var)
        Ls.append(mv.clean_isolated(L2)); Ms.append(m2); Ks.append(k2 if k2 is not None else (-1, -1))
    out = mv.VAR_DIR / body
    clip = clip_name(name)
    np.savez_compressed(out / f"{clip}.npz", L=np.stack(Ls), mint=np.stack(Ms), marker=np.array(Ks))
    sheet = Image.new("RGB", (128 * len(Ls), 128), (255, 0, 255))
    px = sheet.load()
    for i, L2 in enumerate(Ls):
        for (y, x) in zip(*np.nonzero(L2)):
            px[i * 128 + x, y] = mv.COLOUR.get(int(L2[y, x]), (255, 255, 255))
    save_png(sheet, out / f"{clip}.png")
    return len(Ls)


def build_all(bodies=None):
    for body in (bodies or [b for b in mv.VARIANTS]):
        for name in STYLES:
            build_style(body, name)


if __name__ == "__main__":
    build_all(sys.argv[1:] or None)
    print("built", len(STYLES), "styles")
