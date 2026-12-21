#!/usr/bin/env python3
"""bt_core.py - our own layered battle templates: body types, the pose format, a jointed skeleton and one pixel mask per limb.

Same pose language as the Ilsa sheet (see graphics/new_character/ILSA_SHEET_NOTES.md):
    angle 0 = forward (right), 90 = down, 180 = back, -90 = up; torso / head = lean, + forward
    limb = (angle, reach): direction from shoulder/hip to hand/foot and how far, 1.0 = straight.
    A reach under 1.0 bends the elbow or knee (two-bone solve). ("fk", upper_angle, lower_angle) sets both bones directly.
    shift = (dx, dy), plant = keep the lowest foot on the ground, bob = drop the upper body and bend the knees.
"""
from __future__ import annotations

import math

CW, CH = 390, 180          # working canvas (wide enough for a run to an enemy 125 px away plus its effects)
ANCHOR_X, GROUND = 150, 156  # pelvis x at rest; GROUND = the row the soles stand on (exclusive)

# ------------------------------------------------------------------------------------------------------ body types
# torso: length neck->pelvis; chest / waist / hips: widths; sh: near / far shoulder offset along the chest;
# arm / leg: bone lengths; arm_r / leg_r: radii at root, middle joint, end; stoop: built-in forward lean
def _body(head, torso, chest, waist, hips, sh, uarm, farm, arm_r, fist, thigh, shin, leg_r, foot, stoop=0):
    return dict(head=head, torso=torso, chest=chest, waist=waist, hips=hips, sh=sh, uarm=uarm, farm=farm, arm_r=arm_r,
                fist=fist, thigh=thigh, shin=shin, leg_r=leg_r, foot=foot, stoop=stoop)


BODIES = {
    #                     head     torso chest waist hips   shoulders    arm bones  arm radii        fist  leg bones  leg radii       foot stoop
    "lithe":     _body("soft",  10.5,  8.6,  6.0,  8.2, (-2.8, 2.4), 5.4, 5.2, (1.8, 1.5, 1.25), 1.5, 6.6, 6.8, (2.3, 1.8, 1.4), 3.2),
    "vanguard":  _body("soft",  11.0,  9.8,  7.6,  8.8, (-3.1, 2.8), 5.4, 5.2, (2.1, 1.8, 1.5),  1.6, 6.4, 6.6, (2.5, 2.1, 1.7), 3.3),
    "knight":    _body("adult", 11.5, 11.2,  8.6,  8.8, (-3.6, 3.2), 5.8, 5.6, (2.35, 1.95, 1.6), 1.8, 6.6, 6.8, (2.65, 2.2, 1.75), 3.6),
    "bulwark":   _body("broad", 12.0, 13.4, 10.4,  9.8, (-4.4, 3.8), 5.8, 5.6, (2.75, 2.35, 1.95), 2.1, 6.6, 6.6, (3.1, 2.6, 2.1), 4.0),
    "berserker": _body("broad", 11.8, 14.0,  9.0,  8.8, (-4.8, 4.0), 6.4, 6.0, (2.95, 2.45, 1.9), 2.2, 6.4, 6.6, (2.95, 2.35, 1.85), 3.8, 2),
    "veteran":   _body("adult", 12.4, 11.2,  9.2,  9.4, (-3.6, 3.2), 6.0, 5.8, (2.3, 1.9, 1.6),  1.8, 7.0, 7.2, (2.6, 2.15, 1.75), 3.6, 2),
    "monk":      _body("adult", 12.0, 10.2,  7.6,  8.2, (-3.3, 3.0), 6.2, 6.0, (2.1, 1.75, 1.4), 1.7, 7.2, 7.4, (2.45, 1.95, 1.5), 3.4),
    "ranger":    _body("soft",  10.0,  8.2,  6.4,  7.8, (-2.7, 2.3), 5.0, 4.9, (1.75, 1.45, 1.2), 1.5, 6.0, 6.3, (2.15, 1.75, 1.35), 3.0),
    "youth":     _body("youth",  9.0,  8.8,  7.0,  7.4, (-2.9, 2.5), 4.6, 4.5, (1.85, 1.55, 1.25), 1.5, 5.0, 5.4, (2.2, 1.8, 1.45), 3.0),
    "rogue":     _body("adult", 10.6,  9.6,  7.2,  7.6, (-3.2, 2.8), 5.6, 5.4, (2.0, 1.65, 1.3), 1.6, 6.4, 6.8, (2.35, 1.85, 1.45), 3.2, 5),
    "robed":     _body("soft",  10.6,  9.8,  7.6, 10.4, (-2.9, 2.6), 5.4, 5.2, (1.95, 1.75, 1.55), 1.5, 6.4, 6.6, (2.2, 1.8, 1.45), 3.0),
    "elder":     _body("elder",  9.6,  9.4,  8.4,  9.4, (-3.0, 2.6), 4.8, 4.6, (1.9, 1.65, 1.4),  1.5, 5.2, 5.2, (2.25, 1.9, 1.5), 3.0, 15),
}


GROUND_REACH = 7.5           # a planted foot up to this far off the ground is meant to stand on it (higher: a kick, a step)
STRETCH = 1.1                # the most an arm may lengthen for a reaching pose


def F(torso=0, head=0, an=(100, .96), af=(78, .96), ln=(106, .99), lf=(74, .99), shift=(0, 0), plant=True,
      w=None, expr=None, fx=(), bob=0, oa=None, wv=True, draw=None, arrow=False):
    """One pose. an/af near and far arm, ln/lf near and far leg, w weapon angle, oa off-hand weapon angle,
    draw = bowstring pull 0..1, arrow = an arrow is nocked, fx = list of effect tuples."""
    return dict(torso=torso, head=head, an=an, af=af, ln=ln, lf=lf, shift=shift, plant=plant, w=w, expr=expr,
                fx=list(fx), bob=bob, oa=oa, wv=wv, draw=draw, arrow=arrow)


def mix(base, **kw):
    p = dict(base)
    p["fx"] = list(base["fx"])
    p.update(kw)
    return p


# ------------------------------------------------------------------------------------------------------ geometry
def vec(deg, length=1.0):
    r = math.radians(deg)
    return (math.cos(r) * length, math.sin(r) * length)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def ang_of(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def two_bone(root, target, l1, l2, side):
    """Middle joint and end of a two-bone limb reaching for target. side -1: the joint swings toward the front (knee),
    +1: toward the back (elbow)."""
    d = math.hypot(*sub(target, root))
    base = ang_of(root, target) if d > 1e-6 else 90.0
    d = max(abs(l1 - l2) + 0.3, min(d, l1 + l2))
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    phi = math.degrees(math.acos(max(-1.0, min(1.0, c))))
    mid = add(root, vec(base + side * phi, l1))
    end = add(root, vec(base, d))
    return mid, end


def half(p):
    return (round(p[0] * 2) / 2.0, round(p[1] * 2) / 2.0)


def solve(body, pose, two_hand=None):
    """Joint positions on the working canvas. two_hand = fn(hand_near) -> target for the far hand (second grip)."""
    B = BODIES[body] if isinstance(body, str) else body
    size = BUILDS[BUILD]
    if size["bone"] or size["trunk"]:
        girth = size.get("girth", 0.0)
        B = dict(B, thigh=B["thigh"] + size["bone"], shin=B["shin"] + size["bone"], torso=B["torso"] + size["trunk"],
                 chest=B["chest"] + girth, waist=B["waist"] + girth, hips=B["hips"] + girth * 0.6)
    B = proportion(B)
    kf = 1.0                                                          # turning the whole body about its vertical axis
    if pose.get("view"):
        t0, t1 = math.radians(30.0), math.radians(max(8.0, min(70.0, 30.0 + pose["view"])))   # the art is drawn turned 30 degrees
        kf = math.cos(t1) / math.cos(t0)                              # depth shortens, width opens: 2.5D on the flat canvas
        kl = math.sin(t1) / math.sin(t0)
        ws = (1.08 * math.sin(t1) + 0.54 * math.cos(t1)) / (1.08 * math.sin(t0) + 0.54 * math.cos(t0))
        B = dict(B, chest=B["chest"] * ws, waist=B["waist"] * ws, hips=B["hips"] * ws, sh=(B["sh"][0] * kl, B["sh"][1] * kl))
    if pose.get("stretch"):                                          # longer in the air, squashed on landing
        B = dict(B, torso=B["torso"] + pose["stretch"] * shape()["t"])
    lean = pose["torso"] + B["stoop"]
    up = vec(-90 + lean)
    fwd = vec(lean)

    def torso_pt(pelvis, a, b):
        return (pelvis[0] + up[0] * a * kf + fwd[0] * b, pelvis[1] + up[1] * a + fwd[1] * b)

    L = B["thigh"] + B["shin"]
    legs = {}
    pelvis = (0.0, 0.0)
    for key, off in (("ln", -B["hips"] * 0.22), ("lf", B["hips"] * 0.22)):
        hip = torso_pt(pelvis, 0.6, off)
        sp = pose[key]
        if sp[0] == "fk":
            knee = add(hip, vec(sp[1], B["thigh"]))
            ankle = add(knee, vec(sp[2], B["shin"]))
        else:
            knee, ankle = two_bone(hip, add(hip, vec(sp[0], L * min(sp[1], 1.0))), B["thigh"], B["shin"], -1)
        if kf != 1.0:
            knee = (hip[0] + (knee[0] - hip[0]) * kf, knee[1])
            ankle = (hip[0] + (ankle[0] - hip[0]) * kf, ankle[1])
        legs[key] = [hip, knee, ankle]
    sx, sy = (v * shape()["g"] for v in pose["shift"])
    if pose["plant"] and not pose.get("hop"):
        floor = max(legs[k][2][1] for k in legs)
        for k in legs:                                       # a foot left hanging just off the ground reaches down to it
            hip, knee, ankle = legs[k]
            short = floor - ankle[1]
            if pose[k][0] != "fk" and pose.get("lift") != k and 0.4 < short <= GROUND_REACH * shape()["l"]:
                drop = min(floor - hip[1], L * 0.995)
                span = math.sqrt(max(0.0, (L * 0.995) ** 2 - drop ** 2))
                x = hip[0] + max(-span, min(span, ankle[0] - hip[0]))
                knee, ankle = two_bone(hip, (x, hip[1] + drop), B["thigh"], B["shin"], -1)
                legs[k] = [hip, knee, ankle]
        low = max(legs[k][2][1] for k in legs) + 2.0
        low = max(low, max(legs[k][1][1] + B["leg_r"][1] for k in legs))      # a kneeling knee rests on the ground
        oy = GROUND - low + sy
    else:
        oy = GROUND - (L * 0.93 + 2.0) + sy
    origin = (round(ANCHOR_X + sx), round(oy))
    for k in legs:
        legs[k] = [half(add(origin, p)) for p in legs[k]]
    pelvis = half(origin)
    sway = pose.get("sway", 0)
    if pose["bob"] or sway:                                  # the hips move over feet that stay where they are
        pelvis = (pelvis[0] + sway, pelvis[1] + pose["bob"])
        for k, off in (("ln", -B["hips"] * 0.22), ("lf", B["hips"] * 0.22)):
            hip = half(torso_pt(pelvis, 0.6, off))
            knee, _ = two_bone(hip, legs[k][2], B["thigh"], B["shin"], -1)
            legs[k] = [hip, half(knee), legs[k][2]]
    J = dict(B=B, lean=lean, pelvis=pelvis, origin=origin, ln=legs["ln"], lf=legs["lf"])
    J["neck"] = half(torso_pt(pelvis, B["torso"], 0.4))
    J["torso_pt"] = lambda a, b, p=pelvis: torso_pt(p, a, b)
    arm_len = B["uarm"] + B["farm"]
    for key, off in (("an", B["sh"][0]), ("af", B["sh"][1])):
        sh = half(torso_pt(pelvis, B["torso"] - 2.4 * shape()["t"], off))
        sp = pose[key]
        if key == "af" and two_hand is not None:
            target = two_hand(J["an"][2])
            el, hand = two_bone(sh, target, B["uarm"] * 1.12, B["farm"] * 1.12, +1)
        elif sp[0] == "fk":
            el = add(sh, vec(sp[1], B["uarm"]))
            hand = add(el, vec(sp[2], B["farm"]))
        else:
            reach = sp[1]
            reach = min(reach, STRETCH)
            s = max(1.0, reach)                          # over 1.0 the whole arm stretches (a thrust reads longer)
            el, hand = two_bone(sh, add(sh, vec(sp[0], arm_len * reach)), B["uarm"] * s, B["farm"] * s, +1)
        if kf != 1.0 and not (key == "af" and two_hand is not None):
            el = (sh[0] + (el[0] - sh[0]) * kf, el[1])
            hand = (sh[0] + (hand[0] - sh[0]) * kf, hand[1])
        J[key] = [sh, half(el), half(hand)]
    J["kf"] = kf
    J["head_angle"] = lean + pose["head"]
    lag, side = pose.get("lag_head", 0), pose.get("lag_head_x", 0)
    if lag or side:                                                # overlapping action: head and hands arrive late
        J["neck"] = (J["neck"][0] + side, J["neck"][1] + lag)
    lag = pose.get("lag_hand", 0)
    if lag:
        for key in ("an", "af"):
            s_, e_, h_ = J[key]
            J[key] = [s_, (e_[0], e_[1] + lag * 0.5), (h_[0], h_[1] + lag)]
    return J


# ------------------------------------------------------------------------------------------------------ rasterising
LIGHT = (-0.6, -0.8)


def capsule(pts, radii):
    """Tapered limb along a polyline -> {(x, y): (u, v)}. u 0..1 root to end, v -1..1 shade side to lit side."""
    segs, total = [], 0.0
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        ln = math.hypot(x1 - x0, y1 - y0) or 1e-6
        segs.append((x0, y0, x1, y1, total, ln, radii[i], radii[i + 1]))
        total += ln
    out = {}
    rmax = max(radii) + 1
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys) - rmax), int(max(ys) + rmax) + 1):
        for x in range(int(min(xs) - rmax), int(max(xs) + rmax) + 1):
            px, py = x + 0.5, y + 0.5
            best = None
            for (x0, y0, x1, y1, t0, ln, r0, r1) in segs:
                dx, dy = (x1 - x0) / ln, (y1 - y0) / ln
                t = max(0.0, min(ln, (px - x0) * dx + (py - y0) * dy))
                cx, cy = x0 + dx * t, y0 + dy * t
                r = r0 + (r1 - r0) * t / ln
                dist = math.hypot(px - cx, py - cy)
                if dist <= r and (best is None or dist / r < best[0]):
                    nx, ny = -dy, dx
                    if nx * LIGHT[0] + ny * LIGHT[1] < 0:
                        nx, ny = -nx, -ny
                    side = ((px - cx) * nx + (py - cy) * ny) / r
                    best = (dist / r, (t0 + t) / total, side)
            if best:
                out[(x, y)] = (best[1], best[2])
    return out


def disc(c, r, ry=None):
    ry = ry or r
    out = {}
    for y in range(int(c[1] - ry - 1), int(c[1] + ry + 2)):
        for x in range(int(c[0] - r - 1), int(c[0] + r + 2)):
            ex, ey = (x + 0.5 - c[0]) / r, (y + 0.5 - c[1]) / ry
            if ex * ex + ey * ey <= 1.0:
                out[(x, y)] = (0.5, -(ex * 0.6 + ey * 0.8))
    return out


def polygon(pts):
    """Pixel centres inside a polygon."""
    out = set()
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)) - 1, int(max(ys)) + 2):
        py = y + 0.5
        cross = []
        for i in range(len(pts)):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
            if (y0 <= py < y1) or (y1 <= py < y0):
                cross.append(x0 + (py - y0) * (x1 - x0) / (y1 - y0))
        cross.sort()
        for a, b in zip(cross[::2], cross[1::2]):
            for x in range(int(a) - 1, int(b) + 2):
                if a <= x + 0.5 <= b:
                    out.add((x, y))
    return out


def spline(pts, n=4):
    """Closed Catmull-Rom curve through the control points, n samples per span."""
    out = []
    m = len(pts)
    for i in range(m):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        for k in range(n):
            t = k / float(n)
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 +
                                    (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    return out


# radius profiles along a limb: (fraction of the bone, share of the root / middle / end radius, which one, sideways shift)
PROFILE = {
    "arm": (((0.0, 0.92, 0, 0), (0.34, 0.99, 0, 0), (0.80, 0.86, 1, 0)), ((0.30, 1.04, 1, 0), (0.78, 0.90, 2, 0), (1.0, 0.84, 2, 0))),
    "leg": (((0.0, 0.95, 0, 0), (0.30, 0.99, 0, 0), (0.82, 0.84, 1, 0)), ((0.30, 1.00, 1, 0.55), (0.80, 0.82, 2, 0), (1.0, 0.92, 2, 0))),
}


# How a limb is sized.  "taper" is the earlier look (thick at the root, narrow at wrist and ankle).  The others follow what the
# study sprites do: slim upper limbs, the forearm and boot flaring toward big hands and feet.  Numbers are our own.
BUILDS = {
    "taper": dict(profile=PROFILE, hand=1.0, foot_len=0.0, foot_top=1.1, cuff=False, bone=0.0, trunk=0.0),
    "ends": dict(profile={
        "arm": (((0.0, 0.84, 0, 0), (0.34, 0.84, 0, 0), (0.80, 0.74, 1, 0)), ((0.28, 0.82, 1, 0), (0.70, 1.20, 2, 0), (1.0, 1.04, 2, 0))),
        "leg": (((0.0, 0.88, 0, 0), (0.30, 0.88, 0, 0), (0.82, 0.76, 1, 0)), ((0.28, 0.80, 1, 0.4), (0.68, 1.18, 2, 0), (1.0, 1.18, 2, 0))),
    }, hand=1.18, foot_len=1.0, foot_top=1.7, cuff=True, bone=0.0, trunk=0.0),
    "compact": None, "big": None,
}
BUILDS["compact"] = dict(BUILDS["ends"], bone=-0.6, trunk=-0.4)
BUILDS["big"] = dict(BUILDS["ends"], hand=1.34, foot_len=1.8, foot_top=2.1, bone=-0.6, trunk=-0.4)
BUILDS["sturdy"] = dict(BUILDS["compact"], foot_len=1.3, foot_top=1.9, girth=-1.6, profile={     # chosen 2026-11-29
    "arm": (((0.0, 0.76, 0, 0), (0.34, 0.76, 0, 0), (0.80, 0.66, 1, 0)), ((0.28, 0.72, 1, 0), (0.70, 1.12, 2, 0), (1.0, 0.98, 2, 0))),
    "leg": (((0.0, 0.76, 0, 0), (0.30, 0.76, 0, 0), (0.82, 0.66, 1, 0)), ((0.28, 0.70, 1, 0.4), (0.68, 1.08, 2, 0), (1.0, 1.10, 2, 0))),
})
BUILDS["slender"] = dict(profile=dict(PROFILE, leg=(((0.0, 0.95, 0, 0), (0.30, 0.99, 0, 0), (0.82, 0.82, 1, 0)),
                                                    ((0.28, 0.92, 1, 0.45), (0.56, 1.14, 2, 0), (1.0, 1.10, 2, 0)))),
                         hand=1.12, foot_len=1.15, foot_top=1.7, cuff=True, bone=0.0, trunk=0.0)
BUILD = "slender"

# Proportions.  t torso, l legs, a arms, w trunk and shoulder width, r limb thickness (multipliers on BODIES); head = how many
# rows and columns come out of the 10 x 11 face (bt_heads.CUTS); g = travel, effects, cloth; gear = weapons and shields.
SHAPES = {
    "chibi": dict(t=1.0, l=1.0, a=1.0, w=1.0, r=1.0, head=0, g=1.0, gear=1.0, build="sturdy"),
    "four": dict(t=1.30, l=1.60, a=1.46, w=1.04, r=1.0, head=1, g=1.36, gear=1.28, build="slender"),
    "five": dict(t=1.50, l=2.00, a=1.76, w=1.04, r=1.04, head=1, g=1.60, gear=1.28, build="slender"),   # chosen 2026-11-29
    "six": dict(t=1.68, l=2.35, a=2.02, w=1.08, r=1.06, head=3, g=1.80, gear=1.60, build="slender"),
}
SHAPE = "five"


def set_shape(name):
    global SHAPE, BUILD
    SHAPE, BUILD = name, SHAPES[name]["build"]


def shape():
    return SHAPES[SHAPE]


set_shape(SHAPE)                      # the limb build always follows the proportion: change SHAPE above to switch


def proportion(B):
    """A body type at the chosen number of heads."""
    q = shape()
    mul = lambda v, k: tuple(x * k for x in v)
    return dict(B, torso=B["torso"] * q["t"], thigh=B["thigh"] * q["l"], shin=B["shin"] * q["l"], uarm=B["uarm"] * q["a"],
                farm=B["farm"] * q["a"], chest=B["chest"] * q["w"], waist=B["waist"] * q["w"], hips=B["hips"] * q["w"],
                sh=mul(B["sh"], q["w"]), arm_r=mul(B["arm_r"], q["r"]), leg_r=mul(B["leg_r"], q["r"]), fist=B["fist"] * q["r"],
                foot=B["foot"] * (1.0 + (q["g"] - 1.0) * 0.4))


def limb_profile(joints, radii, kind):
    """Three joints and three radii -> a smooth tapered polyline: swelling muscle, narrow joint, narrow wrist or ankle, rounded bend."""
    a, j, b = joints
    upper, lower = BUILDS[BUILD]["profile"][kind]
    pts, rad = [], []

    def along(p, q, t, shift):
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if shift:
            ln = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
            nx, ny = -(q[1] - p[1]) / ln, (q[0] - p[0]) / ln                  # points backward for a leg that hangs down
            x, y = x + nx * shift, y + ny * shift
        return (x, y)
    for t, share, which, shift in upper:
        pts.append(along(a, j, t, shift))
        rad.append(radii[which] * share)
    start = pts[-1]
    stop = along(j, b, 0.20, 0)
    for k in (0.35, 0.65):                                                      # round the bend
        pts.append(tuple((1 - k) ** 2 * start[i] + 2 * (1 - k) * k * j[i] + k ** 2 * stop[i] for i in (0, 1)))
        rad.append(radii[1] * 0.86)
    for t, share, which, shift in lower:
        pts.append(along(j, b, t, shift))
        rad.append(radii[which] * share)
    return pts, rad


def torso_mask(J):
    """{(x, y): (u, v)}: u 0 at the neck to 1 at the hips, v + on the back (lit) side, - on the chest side."""
    B, T = J["B"], J["torso_pt"]
    H, c, w, h = B["torso"], B["chest"] / 2.0, B["waist"] / 2.0, B["hips"] / 2.0
    waist = w - (0.5 if J.get("female") else 0.2)
    chest = c + (0.7 if J.get("female") else 0.4)
    top = 0.45 + B.get("yoke", 0.0)                       # a broad yoke squares the shoulders
    chest += B.get("bust", 0.0)
    waist -= B.get("pinch", 0.0)
    flare = B.get("flare", 0.0)
    outline = [(H + 0.5, -c * top), (H + 0.5, c * top), (H - 1.9, c * (0.92 + B.get("yoke", 0.0) * 0.4)), (H - 3.9, chest), (H - 5.8, c * 0.80),
               (H * 0.34, waist), (1.2, h * 0.96 + flare), (-1.0, h * 0.74), (-1.8, 0.0), (-1.0, -h * 0.78), (0.9, -h * 1.03 - flare),
               (H * 0.36, -waist * 0.86), (H - 4.4, -c * 0.92), (H - 1.7, -c * (0.96 + B.get("yoke", 0.0) * 0.4))]
    curve = max(-1.3, min(1.3, -J["lean"] * 0.045))
    k = shape()["t"]                                     # the shoulder, waist and hip points stretch with the trunk
    outline = [(H + (a - H) * k if a > H * 0.55 else a * k, b) for a, b in outline]
    cells = polygon([T(a, b + curve * math.sin(math.pi * max(0.0, min(1.0, a / H)))) for a, b in spline(outline, 4)])
    up = sub(T(1, 0), T(0, 0))
    fw = sub(T(0, 1), T(0, 0))
    o = T(0, 0)
    out = {}
    for (x, y) in cells:
        rx, ry = x + 0.5 - o[0], y + 0.5 - o[1]
        a, b = rx * up[0] + ry * up[1], rx * fw[0] + ry * fw[1]
        u = max(0.0, min(1.0, 1.0 - a / H))
        width = c + (h - c) * u
        out[(x, y)] = (u, max(-1.0, min(1.0, -b / max(width, 1.0))))
    return out


def foot_mask(J, key):
    B = J["B"]
    hip, knee, ankle = J[key]
    tilt = max(-55.0, min(55.0, (ang_of(knee, ankle) - 90.0) * 0.55))
    n = B["foot"]
    r = B["leg_r"][2]
    size = BUILDS[BUILD]
    n += size["foot_len"]
    top = size["foot_top"]
    local = [(-r, -top), (r * 0.75, -top - 0.4), (n * 0.62, -top * 0.55), (n + 0.2, 0.2), (n + 0.8, 1.35), (n + 0.1, 2.15),
             (-r + 0.4, 2.15), (-r - 0.25, 1.1)]
    cs, sn = vec(tilt)
    pts = [(ankle[0] + x * cs - y * sn, ankle[1] + x * sn + y * cs) for x, y in local]
    return {p: (1.0, 0.4 if p[1] < ankle[1] + 0.5 else -0.4) for p in polygon(pts)}


def limb_masks(J):
    """The six mannequin layers (torso, two arms, two legs, plus the two fists); the head is built by bt_head."""
    B = J["B"]
    m = {}
    for key, name in (("ln", "leg_n"), ("lf", "leg_f")):
        leg = capsule(*limb_profile(J[key], B["leg_r"], "leg"))
        for p, uv in foot_mask(J, key).items():
            leg.setdefault(p, uv)
            if p[1] + 0.5 >= J[key][2][1] - 0.5:
                leg[p] = uv
        m[name] = leg
    for key, name in (("an", "arm_n"), ("af", "arm_f")):
        m[name] = capsule(*limb_profile(J[key], B["arm_r"], "arm"))
        sh, el, hand = J[key]
        dx, dy = hand[0] - el[0], hand[1] - el[1]
        ln = math.hypot(dx, dy) or 1.0
        tip = (hand[0] + dx / ln * 0.9, hand[1] + dy / ln * 0.9)
        wrist = (hand[0] - dx / ln * 0.5, hand[1] - dy / ln * 0.5)
        fist = B["fist"] * BUILDS[BUILD]["hand"]
        m["fist_" + key[1]] = capsule([wrist, hand, tip], [fist * 0.86, fist * 0.98, fist * 0.62])
    m["torso"] = torso_mask(J)
    return m
