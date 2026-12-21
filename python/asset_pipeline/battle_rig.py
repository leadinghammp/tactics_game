#!/usr/bin/env python3
"""battle_rig.py - skeleton + colour-block guide for battle poses (the portrait method applied to bodies).

A pose is authored as absolute joint angles on a 4-head skeleton in 64x64 cell units (feet on y=60, 56 px tall).
The rig is drawn as a flat colour-block figure in the character's own portrait colours (armour, cape, skin, hair, shield, blade),
upscaled 16x to a 1024 canvas (128 native cells at the model's 8 px pitch). That image is the img2img start for SDXL + pixel-art-xl.
Angles: degrees, 0 = toward the facing direction (right), 90 = down, -90 = up. Characters face right; mirror afterwards for the left.
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import math
from dataclasses import dataclass, field

from PIL import Image, ImageDraw

K = 16                       # cell -> canvas scale
SIZE = 64 * K                # 1024


@dataclass
class Look:
    skin: tuple
    hair: tuple
    armour: tuple
    armour_dark: tuple
    cape: tuple
    shield: tuple
    rim: tuple
    blade: tuple = (215, 220, 230)
    wood: tuple = (120, 85, 55)
    glow: tuple = (90, 170, 255)
    weapon: str = "sword"
    wlen: float = 21.0
    legs: tuple = None
    belt: tuple = None
    fur: tuple = None
    bracer: tuple = None
    boot: tuple = None
    string: tuple = (235, 235, 225)
    bg: tuple = (104, 96, 118)
    heavy: float = 1.0            # width multiplier
    bone: dict = field(default_factory=lambda: dict(thigh=11, shin=11, torso=16, uarm=9, farm=9, head=9))


DARIUS = Look(skin=(80, 52, 38), hair=(40, 28, 24), armour=(150, 155, 170), armour_dark=(95, 100, 118), cape=(40, 70, 170),
              shield=(40, 70, 170), rim=(190, 195, 205), heavy=1.15)


def P(root=(30, 38), lean=6, head=0, sw=(70, 20), sh=(75, 15), ln=(105, 85), lf=(78, 95), blade=-60, cape=(-9, 3), shield_off=(6, 0),
      guard=True, expr="calm", grip2=False, nock=None):
    return dict(root=root, lean=lean, head=head, sw=sw, sh=sh, ln=ln, lf=lf, blade=blade, cape=cape, shield_off=shield_off, guard=guard, expr=expr,
                grip2=grip2, nock=nock)


def v(a, l):
    r = math.radians(a)
    return (math.cos(r) * l, math.sin(r) * l)


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def shade(c, f):
    return tuple(max(0, min(255, int(x * f))) for x in c)


def joints(look, pose):
    b = look.bone
    pel = pose["root"]
    tdir = -90 + pose["lean"]
    neck = add(pel, v(tdir, b["torso"]))
    head = add(neck, v(-90 + pose["lean"] * 0.6 + pose["head"], b["head"] * 0.95))
    j = dict(pelvis=pel, neck=neck, head=head)
    for name, (u, f) in (("sw", pose["sw"]), ("sh", pose["sh"])):
        f = max(u - 150.0, min(u + 3.0, f))              # an elbow only flexes one way: forearm angle <= upper arm angle (facing right)
        s = add(neck, (1.2 if name == "sw" else -1.5, 1.5))
        e = add(s, v(u, b["uarm"]))
        h = add(e, v(f, b["farm"]))
        j[name] = (s, e, h)
    if pose.get("nock") is not None:            # archer: the rear hand draws the string, `nock` units behind the bow hand
        j["sh"] = ik(j["sh"][0], add(j["sw"][2], v(pose["blade"] + 180, pose["nock"])), b["uarm"], b["farm"], up=bool(pose.get("elbow_up")))
    if pose.get("grip2"):                       # two-handed weapon: the second hand holds the shaft 12 units ahead of the first
        s2 = j["sh"][0]
        tgt = add(j["sw"][2], v(pose["blade"], 12))
        j["sh"] = ik(s2, tgt, b["uarm"], b["farm"])
    for name, (t, s) in (("ln", pose["ln"]), ("lf", pose["lf"])):
        s = max(t, min(t + 150.0, s))                    # a knee only flexes one way: shin angle >= thigh angle
        hip = add(pel, (1.0 if name == "ln" else -1.0, 0))
        kn = add(hip, v(t, b["thigh"]))
        an = add(kn, v(s, b["shin"]))
        j[name] = (hip, kn, an)
    return j


def ik(s, t, l1, l2, up=False):
    """Two-link arm reaching t from shoulder s, elbow below the line (above it when up=True, the archer's high draw elbow). Returns (s, elbow, hand)."""
    dx, dy = t[0] - s[0], t[1] - s[1]
    d = max(0.5, min(math.hypot(dx, dy), l1 + l2 - 0.05))
    phi = math.atan2(dy, dx)
    al = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    e = (s[0] + math.cos(phi - al if up else phi + al) * l1, s[1] + math.sin(phi - al if up else phi + al) * l1)
    hnd = (s[0] + math.cos(phi) * d, s[1] + math.sin(phi) * d)
    return (s, e, hnd)


def weapon_shapes(look, pose, h, rear=None):
    """Non-sword weapons as primitives in cell units: ('cap', a, b, width, key) / ('poly', pts, key) / ('circle', c, r, key). key: wood|metal|glow."""
    ang = pose["blade"]
    dr = v(ang, 1.0)
    pp = v(ang + 90, 1.0)

    def at(t, w=0.0):
        return (h[0] + dr[0] * t + pp[0] * w, h[1] + dr[1] * t + pp[1] * w)
    if look.weapon == "bow":
        pts = [at(-2.5, -10), at(0, -5), at(2.5, 0), at(0, 5), at(-2.5, 10)]
        shp = [("cap", pts[k], pts[k + 1], 2.2, "wood") for k in range(4)]
        nockpt = rear if pose.get("nock") is not None and rear is not None else at(-2.5, 0)
        shp += [("cap", pts[0], nockpt, 0.9, "x_string"), ("cap", nockpt, pts[4], 0.9, "x_string")]
        if pose.get("nock") is not None and rear is not None and pose["nock"] > 2.5:
            shp += [("cap", nockpt, at(15, 0), 1.0, "x_wood"), ("poly", [at(15, 1.3), at(19, 0), at(15, -1.3)], "x_metal")]
        return shp
    if look.weapon == "spear":
        return [("cap", at(-8), at(21), 2.4, "wood"), ("poly", [at(21, 2.8), at(29, 0), at(21, -2.8)], "metal"), ("cap", at(19, 0), at(22, 0), 3.2, "metal")]
    if look.weapon == "axe":
        f = pose.get("hflip", 1)                                  # +1: head on the +perp side (leads on a downswing); -1 for an upswing
        return [("cap", at(-5), at(24), 2.7, "wood"),
                ("poly", [at(15, 0.8 * f), at(13, 9.0 * f), at(18, 11.5 * f), at(23, 9.0 * f), at(24, 0.8 * f)], "metal")]
    if look.weapon == "staff":
        return [("cap", at(-8), at(22), 2.3, "wood"), ("circle", at(25), 3.8, "glow"), ("cap", at(20), at(22), 3.6, "metal")]
    return []


def px(p):
    return (p[0] * K, p[1] * K)


def cap(d, a, b, w, col):
    a, b = px(a), px(b)
    d.line([a, b], fill=col, width=int(w * K))
    r = w * K / 2
    for p in (a, b):
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)


def draw_pose(look, pose, bg=True):
    im = Image.new("RGB", (SIZE, SIZE), look.bg)
    d = ImageDraw.Draw(im)
    j = joints(look, pose)
    hv = look.heavy
    # ground shadow
    d.ellipse([20 * K, 59 * K, 46 * K, 62.5 * K], fill=shade(look.bg, 0.8))
    # far leg, far arm (darker)
    for nm, (w1, w2) in (("lf", (6.4 * hv, 5.2 * hv)),):
        hip, kn, an = j[nm]
        cap(d, hip, kn, w1, shade(look.armour_dark, 0.9)); cap(d, kn, an, w2, shade(look.armour_dark, 0.8))
        cap(d, an, add(an, (5, 0.6)), 4.2, shade(look.armour_dark, 0.55))
    # cape behind the body
    neck = j["neck"]; pel = j["pelvis"]
    cx, cy = pose["cape"]
    d.polygon([px(add(neck, (-1, 0))), px(add(neck, (-2.5, 1))), px(add(pel, (cx - 2, cy + 4))), px(add(pel, (cx + 3, cy + 12))), px(add(pel, (-1, 7)))], fill=look.cape)
    # torso
    cap(d, pel, neck, 10.0 * hv, look.armour)
    d.line([px(add(pel, (0, -2))), px(add(neck, (0, 2)))], fill=look.armour_dark, width=int(2.2 * K))      # breastplate seam
    mid = add(pel, v(-90 + pose["lean"], 7))
    d.line([px(add(mid, (-4.5, 0))), px(add(mid, (4.5, 0.6)))], fill=(120, 80, 50), width=int(1.8 * K))      # belt
    d.line([px(add(pel, (-4.5, 3))), px(add(pel, (4.5, 3.4)))], fill=look.armour_dark, width=int(1.2 * K))   # tasset line
    # near leg
    hip, kn, an = j["ln"]
    cap(d, hip, kn, 6.8 * hv, look.armour); cap(d, kn, an, 5.4 * hv, look.armour)
    cap(d, an, add(an, (6, 0.6)), 4.6, shade(look.armour_dark, 0.7))
    # head: skin, hair, helm-less
    hd = j["head"]
    hx, hy = px(hd)
    d.ellipse([hx - 5.4 * K, hy - 6.2 * K, hx + 5.6 * K, hy + 6.4 * K], fill=look.skin)                       # head, face toward +x
    d.pieslice([hx - 6.4 * K, hy - 7.6 * K, hx + 5.0 * K, hy + 5.0 * K], 170, 340, fill=look.hair)           # hair cap on top and back only
    d.ellipse([hx - 7.0 * K, hy - 4.0 * K, hx - 2.0 * K, hy + 3.5 * K], fill=look.hair)                      # back of the head
    d.ellipse([hx + 1.6 * K, hy - 1.4 * K, hx + 3.6 * K, hy + 0.4 * K], fill=shade(look.skin, 0.35))        # eye toward the facing side
    d.line([px(add(hd, (1.2, -2.6))), px(add(hd, (4.2, -2.9)))], fill=shade(look.hair, 0.8), width=int(0.9 * K))   # brow
    d.line([px(add(hd, (1.6, 3.8))), px(add(hd, (4.2, 3.9)))], fill=shade(look.skin, 0.4), width=int(0.8 * K))     # mouth
    d.polygon([px(add(hd, (5.2, 0.4))), px(add(hd, (7.4, 2.6))), px(add(hd, (5.0, 3.0)))], fill=shade(look.skin, 0.85))   # nose
    # pauldron on the near shoulder
    sx, sy = px(j["sh"][0])
    d.ellipse([sx - 3.6 * K, sy - 3.2 * K, sx + 3.6 * K, sy + 3.4 * K], fill=look.armour_dark)
    # shield arm (near) and shield disc
    s, e, h = j["sh"]
    cap(d, s, e, 4.8 * hv, look.armour_dark); cap(d, e, h, 4.3 * hv, look.armour)
    if look.shield is not None:
        sc = add(h, pose["shield_off"]); scx, scy = px(sc)
        r = 7.0 * K * hv
        d.ellipse([scx - r, scy - r, scx + r, scy + r], fill=look.rim)
        r2 = r * 0.82
        d.ellipse([scx - r2, scy - r2, scx + r2, scy + r2], fill=look.shield)
    # sword arm last, then blade
    s, e, h = j["sw"]
    cap(d, s, e, 4.6 * hv, look.armour); cap(d, e, h, 4.1 * hv, look.armour)
    if look.weapon == "sword":
        cap(d, h, add(h, v(pose["blade"] + 180, 1.5)), 3.6, look.skin)                                          # fist
        tip = add(h, v(pose["blade"], look.wlen))
        cap(d, add(h, v(pose["blade"], 2.5)), tip, 3.3 if look.wlen > 15 else 2.4, look.blade)
        g1, g2 = add(h, v(pose["blade"] + 90, 4.2)), add(h, v(pose["blade"] - 90, 4.2))
        d.line([px(g1), px(g2)], fill=(200, 160, 70), width=int(2.4 * K))                                         # cross guard
    else:
        cols = dict(wood=look.wood, metal=look.blade, glow=look.glow, x_string=look.string, x_wood=look.wood, x_metal=look.blade)
        if pose.get("grip2"):                                                                                  # rear arm drawn after the shaft
            pass
        for sh in weapon_shapes(look, pose, h, j["sh"][2]):
            if sh[0] == "cap":
                cap(d, sh[1], sh[2], sh[3], cols[sh[4]])
            elif sh[0] == "poly":
                d.polygon([px(p) for p in sh[1]], fill=cols[sh[2]])
            else:
                cx0, cy0 = px(sh[1]); rr = sh[2] * K
                d.ellipse([cx0 - rr, cy0 - rr, cx0 + rr, cy0 + rr], fill=cols[sh[3]])
        cap(d, h, add(h, v(pose["blade"] + 180, 1.5)), 3.6, look.skin)                                          # fist over the shaft
        if pose.get("grip2"):
            cap(d, j["sh"][2], add(j["sh"][2], v(pose["blade"] + 180, 1.2)), 3.4, look.skin)
    return im


# ---------------------------------------------------------------------------------------------------- authored key poses
K0 = P(root=(20, 38), lean=5, head=0, sw=(75, 25), sh=(80, 20), ln=(104, 86), lf=(76, 94), blade=-62, cape=(-9, 3), shield_off=(5, 0))     # poised stance
K1 = P(root=(18, 38), lean=-8, head=-4, sw=(210, -60), sh=(84, 24), ln=(100, 82), lf=(70, 100), blade=30, cape=(-12, 2))                  # sword drawn back and up
K2 = P(root=(24, 40), lean=24, head=6, sw=(14, -2), sh=(60, 10), ln=(52, 98), lf=(120, 110), blade=0, cape=(-15, 4), shield_off=(5, 1))    # strike landed


def ease(t):
    return t * t * (3 - 2 * t)


def mix(a, b, t, e=True):
    t = ease(t) if e else t
    if isinstance(a, (int, float)):
        return a + (b - a) * t
    if isinstance(a, tuple):
        return tuple(mix(x, y, t, False) for x, y in zip(a, b))
    return a if t < 0.5 else b


def blend(a, b, t, **over):
    out = {k: mix(a[k], b[k], t) for k in a}
    out.update(over)
    return out


# SIDE SLASH: the sword starts low behind the hip, the hand crosses the body at waist height, and the blade sweeps up on a diagonal
# toward the top right of the frame (user direction, 2026-11-18). Blade angle runs 150 (down-back) -> 90 -> 0 -> -45 (up-right).
STAND = dict(ln=(104, 86), lf=(76, 94))
LUNGE = dict(ln=(52, 98), lf=(120, 110))
ATTACK = [
    K0,                                                                                                         # 1 poised stance
    P(root=(20, 38.5), lean=2, head=0, sw=(82, 42), sh=(80, 22), blade=15, cape=(-10, 3), **STAND),             # 2 weight shifts, hand starts to drop
    P(root=(19, 39), lean=-3, head=-2, sw=(100, 120), sh=(82, 24), blade=105, cape=(-11, 3), ln=(100, 84), lf=(80, 98)),   # 3 sword swings down and back
    P(root=(21, 34.5), lean=-9, head=-4, sw=(105, 140), sh=(84, 26), blade=140, cape=(-13, 4), ln=(80, 120), lf=(40, 120)),  # 4 hop in, sword low behind the hip
    P(root=(21, 39), lean=8, head=2, sw=(78, 95), sh=(70, 18), blade=105, cape=(-14, 4), ln=(70, 105), lf=(105, 100)),      # 5 land, hand sweeps forward low
    P(root=(23, 40), lean=16, head=4, sw=(42, 40), sh=(62, 12), blade=40, cape=(-15, 4), **LUNGE),                          # 6 hand crosses the body
    P(root=(22.5, 40), lean=20, head=5, sw=(12, -8), sh=(60, 10), blade=-14, cape=(-15, 4), **LUNGE),                        # 7 blade rising, forward
    P(root=(24, 40), lean=25, head=6, sw=(-18, -42), sh=(58, 10), blade=-44, cape=(-16, 4), **LUNGE),                       # 8 strike lands, up-right
    P(root=(24.5, 40), lean=27, head=6, sw=(-24, -50), sh=(58, 10), blade=-52, cape=(-16, 5), shield_off=(6, 1), **LUNGE),  # 9 follow-through hold
    P(root=(21.5, 39.5), lean=14, head=3, sw=(16, 14), sh=(66, 16), blade=-40, cape=(-13, 4), ln=(62, 100), lf=(108, 100)),     # 10 arm eases down
    P(root=(21, 38.5), lean=8, head=1, sw=(45, 28), sh=(76, 20), blade=-52, cape=(-10, 3), ln=(95, 88), lf=(80, 94)),       # 11 step back, settling
    K0,                                                                                                         # 12 = frame 1
]
POSES = {"idle": K0, "windup": K1, "strike": K2}

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "rig_sheet.png"
    ims = [draw_pose(DARIUS, p).resize((256, 256), Image.NEAREST) for p in ATTACK]
    sh = Image.new("RGB", (256 * 6, 256 * 2))
    for i, im in enumerate(ims):
        sh.paste(im, ((i % 6) * 256, (i // 6) * 256))
    save_png(sh, out)
