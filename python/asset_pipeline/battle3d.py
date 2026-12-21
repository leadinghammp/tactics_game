#!/usr/bin/env python3
"""battle3d.py - skeleton with body rotation about the vertical axis (hips, shoulders and head each have their own yaw).

Planar joints come from battle_rig.joints (x forward, y down, in the character's own frame); every joint gets a lateral offset s
(near side +, far side -) and the group's yaw, then is projected orthographically:
    X = root_x + f*cos(yaw) - s*sin(yaw)      Y = root_y + y      depth Z = f*sin(yaw) + s*cos(yaw)   (bigger Z = nearer the camera)
yaw 0 = facing right (side view), 90 = facing the camera, -90 = facing away, 180 = facing left. Mirrored scenes use chir = -1.
Pose keys added to battle_rig.P poses:  yaw (hips and legs), twist (shoulders relative to hips), hturn (head relative to hips),
ab = (near-arm, far-arm) lateral spread.
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle_rig as br                    # noqa: E402

K = br.K
G = 128
IDS = dict(head=1, torso=2, cape=3, ln_thigh=4, ln_shin=5, ln_foot=6, lf_thigh=7, lf_shin=8, lf_foot=9, sh_upper=10, sh_fore=11,
           sw_upper=13, sw_fore=14, blade=15)
HIP_S, SHO_S = 2.6, 3.8
GRIP_S = 0.5
WEAPON_TURN = 0.35


def rad(a):
    return math.radians(a)


def sh3(look, pose, chir=1):
    """Projected 3D joints: name -> (X, Y, Z). Also returns planar joints."""
    pj = br.joints(look, pose)
    rx, ry = pose["root"]
    yh = rad(pose.get("yaw", 0))
    ys = rad(pose.get("yaw", 0) + pose.get("twist", 0))
    yd = rad(pose.get("yaw", 0) + pose.get("hturn", 0))
    ab = pose.get("ab", (0, 0))
    out = {}

    def proj(p, s, yaw):
        f, y = p[0] - rx, p[1] - ry
        return (rx + f * math.cos(yaw) - s * math.sin(yaw), ry + y, f * math.sin(yaw) + s * math.cos(yaw))
    out["pelvis"] = proj(pj["pelvis"], 0, ys)
    out["neck"] = proj(pj["neck"], 0, ys)
    nk = pj["neck"]
    hp = pj["head"]
    d = proj((rx + (hp[0] - nk[0]), ry + (hp[1] - nk[1])), 0, yd)
    base = out["neck"]
    out["head"] = (base[0] + (d[0] - rx), base[1] + (d[1] - ry), base[2] + d[2])
    for nm, sgn in (("ln", 1), ("lf", -1)):
        hip, kn, an = pj[nm]
        s0 = HIP_S * sgn * chir
        out[nm + "_hip"], out[nm + "_knee"], out[nm + "_ankle"] = proj(hip, s0, yh), proj(kn, s0, yh), proj(an, s0, yh)
    grip = pose.get("grip2") or pose.get("nock") is not None
    p0 = pj["sw"][2]                                   # where the haft is held (the authored rear hand), planar
    if pose.get("grip2"):
        # the hand farther along the haft must come from the shoulder nearer that end, or the arms cross: decide by the haft's direction
        dvec = br.v(pose["blade"], 1.0)
        x_near = -SHO_S * chir * math.sin(ys)           # screen x of the near shoulder relative to the far one (opposite sign)
        pj = dict(pj)
        pfront = (p0[0] + dvec[0] * 12, p0[1] + dvec[1] * 12)
        b = br.Look.__dataclass_fields__ if False else None
        U, F = look.bone["uarm"], look.bone["farm"]
        if x_near * dvec[0] > 0:                        # the near shoulder is nearer the front end: it holds the front, the far arm the rear
            pj["sw"] = br.ik(pj["sw"][0], pfront, U, F)
            pj["sh"] = br.ik(pj["sh"][0], p0, U, F)
        else:
            pj["sh"] = br.ik(pj["sh"][0], pfront, U, F)
    pj["haft"] = p0
    for nm, sgn, a in (("sw", 1, ab[0]), ("sh", -1, ab[1])):
        s, e, h = pj[nm]
        s0 = SHO_S * sgn * chir
        s_h = s0 + a * chir
        if nm == "sh" and grip:                       # the second hand reaches across to the shaft / string
            s_h = SHO_S * chir
        if pose.get("grip2"):                         # two-handed haft: it runs down the middle of the chest, both arms converge on it, elbows out
            s_h = GRIP_S * chir
        out[nm + "_shoulder"], out[nm + "_elbow"], out[nm + "_hand"] = proj(s, s0, ys), proj(e, (s0 + s_h) / 2, ys), proj(h, s_h, ys)
    s_haft = (GRIP_S * chir) if pose.get("grip2") else (SHO_S * chir + ab[0] * chir)
    out["haft"] = proj(p0, s_haft, ys)
    if pose.get("grip2"):
        # two-handed grip solved in SCREEN space: the haft is where the weapon is drawn; both hands sit on it 12 cells apart; elbows point down
        d2 = (math.cos(math.radians(pose["blade"])), math.sin(math.radians(pose["blade"])))
        U, F = look.bone["uarm"], look.bone["farm"]
        near_sh, far_sh = out["sw_shoulder"], out["sh_shoulder"]
        T_rear = (out["haft"][0], out["haft"][1])
        reach = U + F - 1.0
        best = None
        gap0 = int(pose.get("gap", 8))
        for g in sorted({gap0, max(gap0 - 2, 3), max(gap0 - 4, 3), 3}, reverse=True):      # the pose's hand gap, shrinking only if both arms cannot reach
            for t in [x * 0.5 for x in range(0, 61)]:             # slide the haft toward the body along its own line until both hands reach
                rear = (T_rear[0] - d2[0] * t, T_rear[1] - d2[1] * t)
                front = (rear[0] + d2[0] * g, rear[1] + d2[1] * g)
                near_front_ = (near_sh[0] * d2[0] + near_sh[1] * d2[1]) > (far_sh[0] * d2[0] + far_sh[1] * d2[1])
                a_r, a_f = (far_sh, near_sh) if near_front_ else (near_sh, far_sh)
                if math.hypot(rear[0] - a_r[0], rear[1] - a_r[1]) <= reach and math.hypot(front[0] - a_f[0], front[1] - a_f[1]) <= reach:
                    best = (rear, front, g)
                    break
            if best:
                break
        if not best:
            best = (T_rear, (T_rear[0] + d2[0] * 3, T_rear[1] + d2[1] * 3), 3)
        T_rear, T_front, _g = best
        out["haft"] = (T_rear[0], T_rear[1], out["haft"][2])      # the weapon is anchored where the rear hand really is
        near_front = (near_sh[0] * d2[0] + near_sh[1] * d2[1]) > (far_sh[0] * d2[0] + far_sh[1] * d2[1])
        for nm, tgt in (("sw", T_front if near_front else T_rear), ("sh", T_rear if near_front else T_front)):
            sh_ = out[nm + "_shoulder"]
            side = -1 if sh_[0] <= (far_sh[0] if nm == "sw" else near_sh[0]) else 1          # the left shoulder's elbow goes left, the right one's goes right
            e2, h2 = ik_down((sh_[0], sh_[1]), tgt, U, F, side)
            zh = out["haft"][2]
            out[nm + "_elbow"] = (e2[0], e2[1], (sh_[2] + zh) / 2)
            out[nm + "_hand"] = (h2[0], h2[1], zh + (0.3 if nm == "sw" else -0.3))
    out["_planar"] = pj
    out["_ys"], out["_yh"], out["_yd"] = ys, yh, yd
    return out


def ik_down(s, t, l1, l2, side=0):
    """2D two-link arm from shoulder s to target t. side -1/+1 puts the elbow on the outside (left/right of the arm); 0 puts it low.
    Returns (elbow, hand)."""
    dx, dy = t[0] - s[0], t[1] - s[1]
    d = max(0.5, min(math.hypot(dx, dy), l1 + l2 - 0.05))
    phi = math.atan2(dy, dx)
    al = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    cands = [(s[0] + math.cos(phi + sg * al) * l1, s[1] + math.sin(phi + sg * al) * l1) for sg in (1, -1)]
    if side == 0:
        e = max(cands, key=lambda c: c[1])
    else:
        e = max(cands, key=lambda c: side * c[0] - 0.15 * (-c[1]))      # outward first, hanging low as the tie-break
    return e, (s[0] + math.cos(phi) * d, s[1] + math.sin(phi) * d)


def ang2(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def weapon3(look, pose, J, chir=1):
    """Weapon primitives in screen space: list of (kind, pts_xyz..., width/radius, key). Planar shapes are carried to 3D at the hand's s."""
    pj = J["_planar"]
    hand_p, rear_p = pj["haft"], pj["sh"][2]
    hxyz = J["haft"]
    ys = J["_ys"] * WEAPON_TURN                      # the weapon plane turns less than the body so it never goes edge-on
    rel_rear = (rear_p[0] - hand_p[0], rear_p[1] - hand_p[1])
    shapes = []
    if look.weapon == "sword":
        a = pose["blade"]
        dr, pp = br.v(a, 1.0), br.v(a + 90, 1.0)

        def at(t, w=0.0):
            return (dr[0] * t + pp[0] * w, dr[1] * t + pp[1] * w)
        shapes = [("cap", at(2.5), at(look.wlen), 3.3 if look.wlen > 15 else 2.4, "metal"), ("cap", at(0, -4.2), at(0, 4.2), 2.4, "guard")]
    else:
        shapes = br.weapon_shapes(look, pose, (0, 0), rel_rear)
    s_h = None
    out = []

    def P3(pt):
        f, y = pt
        X = hxyz[0] + f * math.cos(ys)
        Z = hxyz[2] + f * math.sin(ys)
        return (X, hxyz[1] + y, Z)
    for sh in shapes:
        if sh[0] == "cap":
            out.append(("cap", P3(sh[1]), P3(sh[2]), sh[3], sh[4]))
        elif sh[0] == "poly":
            out.append(("poly", [P3(q) for q in sh[1]], sh[2]))
        else:
            out.append(("circle", P3(sh[1]), sh[2], sh[3]))
    return out


def items(look, pose, chir=1):
    """Everything to draw for a pose as (depth, part, kind, args), sorted far to near. Colours resolved by the caller."""
    J = sh3(look, pose, chir)
    hv = look.heavy
    it = []
    ys, yh, yd = J["_ys"], J["_yh"], J["_yd"]

    def cap(part, a, b, w, bias=0.0):
        it.append(((a[2] + b[2]) / 2 + bias, part, "cap", (a, b, w)))
    # legs
    for nm, pre, wt, ws in (("lf", "lf", 7.4, 5.8), ("ln", "ln", 7.8, 6.0)):
        cap(f"{pre}_thigh", J[nm + "_hip"], J[nm + "_knee"], wt * hv)
        cap(f"{pre}_shin", J[nm + "_knee"], J[nm + "_ankle"], ws * hv)
        an = J[nm + "_ankle"]
        toe = (an[0] + 5.5 * math.cos(yh), an[1] + 0.8, an[2] + 5.5 * math.sin(yh))
        cap(f"{pre}_foot", an, toe, 4.4)
    # torso
    pel, nk = J["pelvis"], J["neck"]
    wt = 2 * math.sqrt((5.0 * math.cos(ys)) ** 2 + (6.4 * math.sin(ys)) ** 2) * hv
    it.append(((pel[2] + nk[2]) / 2, "torso", "cap", (pel, nk, wt)))
    # cape: behind the body relative to the facing direction (none when the look has no cape)
    if look.cape is not None:
        cx, cy = pose["cape"]
        back = (-math.cos(ys), -math.sin(ys))
        tail = (pel[0] + (-abs(cx)) * math.cos(ys) + 0, pel[1] + cy + 8, pel[2] + (-abs(cx)) * math.sin(ys))
        it.append((min(pel[2], nk[2]) - 4, "cape", "poly", ([(nk[0], nk[1], nk[2] - 1), (nk[0] - 3 * math.cos(ys) * 0.6, nk[1] + 1, nk[2] - 3),
                                                           (tail[0], tail[1] - 4, tail[2]), (tail[0] + 2, tail[1] + 4, tail[2]),
                                                           (pel[0], pel[1] + 7, pel[2] - 2)],)))
    # head
    it.append((J["head"][2] + 0.5, "head", "head", (J["head"], yd)))
    # arms
    for nm, pre in (("sh", "sh"), ("sw", "sw")):
        cap(f"{pre}_upper", J[nm + "_shoulder"], J[nm + "_elbow"], 4.8 * hv if nm == "sh" else 4.6 * hv)
        cap(f"{pre}_fore", J[nm + "_elbow"], J[nm + "_hand"], 4.3 * hv if nm == "sh" else 4.1 * hv, bias=0.2)
    # weapon
    for w in weapon3(look, pose, J, chir):
        z = J["haft"][2] + 100.0                # the weapon is always drawn in the foreground
        it.append((z, "blade", w[0], w[1:]))
    it.sort(key=lambda t: t[0])
    return J, it


def colour_of(look, part, key=None):
    sh = br.shade
    lg = look.legs
    bt = look.boot
    c = {"lf_thigh": sh(lg, .85) if lg else sh(look.armour_dark, .9), "lf_shin": sh(lg, .8) if lg else sh(look.armour_dark, .8),
         "lf_foot": sh(bt, .8) if bt else sh(look.armour_dark, .55),
         "ln_thigh": lg or look.armour, "ln_shin": lg or look.armour, "ln_foot": bt or sh(look.armour_dark, .7), "torso": look.armour, "cape": look.cape,
         "head": look.skin, "sh_upper": look.armour_dark, "sh_fore": look.armour, "sw_upper": look.armour, "sw_fore": look.armour}
    if part == "blade":
        return {"wood": look.wood, "metal": look.blade, "glow": look.glow, "guard": (200, 160, 70), "x_string": look.string,
                "x_wood": look.wood, "x_metal": look.blade}[key]
    return c[part]


def draw_head(d, look, hd, yd, fill_skin, fill_hair, face=True):
    hx, hy = hd[0] * K, hd[1] * K
    sy, cy = math.sin(yd), math.cos(yd)
    ax = math.sqrt((6.2 * cy) ** 2 + (5.6 * sy) ** 2) * K
    ay = 7.0 * K
    d.ellipse([hx - ax, hy - ay, hx + ax, hy + ay], fill=fill_skin)
    away = sy < -0.2
    # hair: a cap on top and the back of the head (opposite the facing direction)
    if away:
        d.ellipse([hx - ax * 1.02, hy - ay * 1.05, hx + ax * 1.02, hy + ay * 0.9], fill=fill_hair)
    else:
        d.pieslice([hx - ax * 1.1, hy - ay * 1.12, hx + ax * 1.05, hy + ay * 0.7], 175, 365, fill=fill_hair)
        shift = -2.4 * cy * K
        d.ellipse([hx + shift - ax * 0.5, hy - ay * 0.45, hx + shift + ax * 0.5, hy + ay * 0.5], fill=fill_hair) if abs(cy) > 0.35 else None
    if face and not away:
        fcx = hx + 3.2 * cy * K
        dark = tuple(int(c * 0.35) for c in fill_skin)
        if abs(sy) > 0.35:
            sep = 2.1 * abs(sy) * K
            for sx in (-1, 1):
                d.ellipse([fcx + sx * sep - 1.0 * K, hy - 1.2 * K, fcx + sx * sep + 1.0 * K, hy + 0.5 * K], fill=dark)
            d.line([fcx - sep * 0.8, hy + 3.6 * K, fcx + sep * 0.8, hy + 3.7 * K], fill=dark, width=int(0.8 * K))
        else:
            d.ellipse([fcx - 0.2 * K, hy - 1.2 * K, fcx + 1.8 * K, hy + 0.5 * K], fill=dark)
        nx = fcx + 2.6 * cy * K
        d.polygon([(nx, hy + 0.2 * K), (nx + 2.2 * K * (1 if cy >= 0 else -1) * abs(cy), hy + 2.6 * K), (nx - 0.2 * K, hy + 3.0 * K)],
                  fill=tuple(int(c * 0.85) for c in fill_skin))


def lerp3(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def details(d, look, part, a, b, w):
    """Colour-block details that give the generator something to separate: belt, fur collar, bracers, boot cuffs."""
    if part == "torso":
        if look.belt:
            p1, p2 = lerp3(a, b, 0.08), lerp3(a, b, 0.22)
            br.cap(d, (p1[0], p1[1]), (p2[0], p2[1]), w * 0.96, look.belt)
        if look.fur:
            p1, p2 = lerp3(a, b, 0.86), lerp3(a, b, 1.0)
            br.cap(d, (p1[0], p1[1]), (p2[0], p2[1]), w * 1.18, look.fur)
    elif part.endswith("_fore") and look.bracer:
        p1 = lerp3(a, b, 0.68)
        br.cap(d, (p1[0], p1[1]), (b[0], b[1]), w * 1.08, look.bracer)
    elif part.endswith("_shin") and look.boot:
        p1 = lerp3(a, b, 0.5)
        br.cap(d, (p1[0], p1[1]), (b[0], b[1]), w * 1.1, look.boot)


def render(look, pose, chir=1, mode="color", only=None):
    """mode color -> 1024 RGB guide;  mode labels -> 128x128 id map (only=part draws just that part, ignoring occlusion)."""
    J, its = items(look, pose, chir)
    labels = mode == "labels"
    im = Image.new("RGB", (br.SIZE, br.SIZE), (0, 0, 0) if labels else look.bg)
    d = ImageDraw.Draw(im)
    if not labels:
        d.ellipse([18 * K, 59 * K, 46 * K, 62.5 * K], fill=br.shade(look.bg, 0.8))
    for z, part, kind, args in its:
        if labels and only and part != only:
            continue
        key = None
        if kind in ("cap", "poly", "circle", "head"):
            pass
        if part == "blade":
            key = args[-1]
            if labels and str(key).startswith("x_"):
                continue
        col = (IDS[part], 0, 0) if labels else colour_of(look, part, key)
        if kind == "cap":
            a, b, w = args[0], args[1], args[2] if part != "blade" else args[2]
            br.cap(d, (a[0], a[1]), (b[0], b[1]), w, col)
            if not labels:
                details(d, look, part, a, b, w)
        elif kind == "poly":
            pts = args[0] if part != "blade" else args[0]
            d.polygon([(p[0] * K, p[1] * K) for p in pts], fill=col)
        elif kind == "circle":
            c, r = args[0], args[1]
            d.ellipse([(c[0] - r) * K, (c[1] - r) * K, (c[0] + r) * K, (c[1] + r) * K], fill=col)
        elif kind == "head":
            hd, yd = args
            if labels:
                draw_head(d, look, hd, yd, col, col, face=False)
            else:
                draw_head(d, look, hd, yd, look.skin, look.hair)
    # hands over the arm ends
    for nm, part in (("sw", "sw_fore"), ("sh", "sh_fore")):
        if labels and only and part != only:
            continue
        h = J[nm + "_hand"]
        col = (IDS[part], 0, 0) if labels else look.skin
        r = 2.7 * K
        d.ellipse([h[0] * K - r, h[1] * K - r, h[0] * K + r, h[1] * K + r], fill=col)
    if labels:
        return np.asarray(im)[..., 0][4::8, 4::8]
    return im


if __name__ == "__main__":
    import battle_weapons as bw
    ch = sys.argv[1] if len(sys.argv) > 1 else "brisa"
    look = bw.LOOKS[ch]
    base = bw.BASES[ch]
    ims = []
    for yaw in (0, 45, 90, 135, 180, -135, -90, -45):
        p = dict(base)
        p["yaw"] = yaw
        ims.append(render(look, p).resize((256, 256)))
    sh = Image.new("RGB", (256 * 4, 256 * 2))
    for i, im in enumerate(ims):
        sh.paste(im, ((i % 4) * 256, (i // 4) * 256))
    save_png(sh, sys.argv[2] if len(sys.argv) > 2 else "yaw_test.png")


# ----------------------------------------------------------------------------------------------------------- base views
VIEWS = (0, 30, 60, 90, -30, -60, -90)
VIEW_TEXT = {30: "side view turned slightly toward the viewer", 60: "three-quarter front view, mostly facing the viewer",
             -30: "side view turned slightly away, partly seen from behind", -60: "three-quarter back view, mostly seen from behind",
             0: "side view facing right", 45: "three-quarter front view, turned toward the viewer", 90: "front view, facing the viewer",
             -45: "three-quarter back view, seen from behind and the side", -90: "back view, seen from behind, facing away"}


def view_pose(look_base, yaw):
    """Base pose for a view: arms hang where the view can see them (front and back views) so every part is visible."""
    p = dict(look_base)
    p["yaw"] = yaw
    if abs(yaw) >= 75:
        p["root"] = (32, p["root"][1])
        if not (p.get("grip2") or p.get("nock") is not None):
            p["sw"], p["sh"] = (80, 62), (86, 70)
            p["blade"] = -82 if p.get("blade", 0) < -20 else p["blade"]
        else:
            p["sw"], p["blade"] = (80, 60), (-85 if p.get("grip2") else 0)
        p["ab"] = (3, 3)
        p["lean"] = 0
        p["ln"], p["lf"] = (104, 90), (76, 90)
    elif abs(yaw) >= 30:
        p["root"] = (28, p["root"][1])
        p.setdefault("ab", (1.5, 1.5))
    return p
