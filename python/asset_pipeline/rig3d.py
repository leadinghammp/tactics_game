#!/usr/bin/env python3
"""rig3d.py - the figure moves in three dimensions and is projected onto the screen at every frame.

World axes (a figure facing right, turned 30 degrees toward the camera as the art is drawn):
    X  forward (the way it faces)      Y  up      Z  toward the camera side (the near arm and leg are on +Z)
Camera: orthographic, yawed CAM degrees and pitched a little, so
    screen x = X - T*Z            (T = tan CAM, the art's forward axis keeps its full length)
    screen y = -Y + PV*(T*X + Z)  (things nearer the camera sit a little lower)

The sprite renderer still draws flat limbs and layers, so the 3D figure is built as a *change* from the flat pose the rig
carries: every joint of the flat pose gets a 3D place, the 3D channels move it, and the screen difference is added.  With all
channels at zero nothing changes, so the old art is exactly what it was.

Channels (one helper bone each in the Rigby rig, "c_<name>", rotation in degrees; the two shifts are pixels):
    yaw    the whole figure turns about the vertical axis, + toward the camera
    twist  the chest turns against the hips, same sign
    bank   the whole figure tips about its forward axis, + the head toward the camera (a fall sideways, a cartwheel)
    azn, azf  the near / far arm swings about the vertical axis through its shoulder, + toward the camera, - across or away
              (0 keeps the flat pose: a swing in the plane of the screen; 90 swings it straight toward the camera)
    azw    the weapon's own swing plane, the same sign (a two-handed weapon takes both hands with it)
    sha, she  the shield's face turns about the vertical axis (+ toward the camera, - toward the enemy) and tips up (+)
    dz     the whole figure steps toward the camera (+, pixels) or away
    fzn, fzf  the near / far foot steps toward the camera (+) or away, pixels
"""
from __future__ import annotations

import math

import bt_core as core

CAM = 30.0
T = math.tan(math.radians(CAM))
PV = 0.22
CHANNELS = ("yaw", "twist", "bank", "azn", "azf", "azw", "sha", "she", "dz", "fzn", "fzf")
SHIELD_FACE = 60.0           # the shield's own azimuth when it faces the camera squarely
LIMITS = {"yaw": 80.0, "twist": 70.0, "bank": 100.0, "azn": 200.0, "azf": 200.0, "azw": 200.0, "sha": 120.0, "she": 60.0}


def bone(name):
    return "c_" + name


# ------------------------------------------------------------------------------------------------------ small vector kit
def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    return math.sqrt(dot(a, a))


def unit(a, fallback=(1.0, 0.0, 0.0)):
    n = norm(a)
    return mul(a, 1.0 / n) if n > 1e-6 else fallback


def yawv(v, deg):
    """Turn about the vertical axis; + takes the forward axis toward the camera side."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (v[0] * c - v[2] * s, v[1], v[0] * s + v[2] * c)


def bankv(v, deg):
    """Tip about the world X axis; + takes the top toward the camera side."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c)


def rod(v, axis, deg):
    """Rodrigues rotation of v about a unit axis."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return add(add(mul(v, c), mul(cross(axis, v), s)), mul(axis, dot(axis, v) * (1 - c)))


def screen(v):
    """3D vector (a difference) -> screen vector, y down."""
    return (v[0] - T * v[2], -v[1] + PV * (T * v[0] + v[2]))


def ik3(root, target, l1, l2, pole):
    """Middle joint and end of a two-bone chain reaching for target; the middle joint bends toward `pole`."""
    d = sub(target, root)
    dist = max(abs(l1 - l2) + 0.05, min(norm(d), l1 + l2 - 0.02))
    axis = unit(d)
    a = (l1 * l1 + dist * dist - l2 * l2) / (2 * dist)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    pv = sub(pole, mul(axis, dot(pole, axis)))
    if norm(pv) < 1e-4:
        pv = sub((1.0, 0.0, 0.0), mul(axis, axis[0]))
    return add(add(root, mul(axis, a)), mul(unit(pv), h)), add(root, mul(axis, dist))


def clean(m):
    """The channels of a pose, limited."""
    out = {}
    for n in CHANNELS:
        v = (m or {}).get(n, 0.0)
        lim = LIMITS.get(n)
        out[n] = max(-lim, min(lim, v)) if lim else v
    return out


def active(m):
    return bool(m) and any(abs(m.get(n, 0.0)) > 1e-6 for n in CHANNELS)


def width_scale(deg):
    """How wide the shoulder / hip line reads when the figure is turned `deg` more toward us than the art is drawn."""
    t0, t1 = math.radians(CAM), math.radians(max(8.0, min(78.0, CAM + deg)))
    return (1.08 * math.sin(t1) + 0.54 * math.cos(t1)) / (1.08 * math.sin(t0) + 0.54 * math.cos(t0))


def tilt_dir(w, tilt, aim, prev_az=0.0):
    """A blade swinging in the flat plane at screen angle w (0 forward, -90 up), the plane tipped about the forward axis by
    `tilt` degrees (0 = a chop in the plane of the screen, 90 = a flat sweep) and turned about the vertical axis by `aim`
    (+ toward the camera).  Returns (flat angle, azimuth) in the form the lift takes."""
    a = math.radians(w)
    x, y, z = math.cos(a), -math.sin(a), 0.0
    y, z = y * math.cos(math.radians(tilt)) - z * math.sin(math.radians(tilt)), y * math.sin(math.radians(tilt)) + z * math.cos(math.radians(tilt))
    x, z = x * math.cos(math.radians(aim)) - z * math.sin(math.radians(aim)), x * math.sin(math.radians(aim)) + z * math.cos(math.radians(aim))
    h = math.hypot(x, z)
    az = prev_az if h < 0.12 else math.degrees(math.atan2(z, x))
    az = prev_az + ((az - prev_az + 180.0) % 360.0 - 180.0)
    return math.degrees(math.atan2(-y, max(h, 1e-6))), az


def blade_angle(w, m):
    """Screen angle of a blade whose flat angle is w under the channels m (what the renderer will draw)."""
    m = clean(m)
    a = math.radians(w)
    d0 = (math.cos(a), -math.sin(a), 0.0)
    d1 = bankv(yawv(yawv(d0, m["azw"] + m["twist"]), m["yaw"]), m["bank"])
    sv = tuple(p - q for p, q in zip(screen(d1), screen(d0)))
    return math.degrees(math.atan2(math.sin(a) + sv[1], math.cos(a) + sv[0]))


# ------------------------------------------------------------------------------------------------------ the lift
def lift(spec, pose, J, two, angle):
    """J: the flat pose's joints.  Returns (J moved by the 3D channels, projected weapon (angle, length share), info)."""
    m = clean(pose.get("m3"))
    if not active(m):
        return J, (angle, 1.0), None
    B = J["B"]
    P = J["pelvis"]
    psi, tau, bank, dz = m["yaw"], m["twist"], m["bank"], m["dz"]
    hs = (abs(B["sh"][0]) + abs(B["sh"][1])) / 2.0 / T            # half the shoulder span, from the art's screen offsets
    hw = B["hips"] * 0.22 / T
    to3 = lambda p: (p[0] - P[0], P[1] - p[1], 0.0)
    body = lambda r: bankv(yawv(r, psi), bank)                    # the whole figure's turn, about the pelvis
    trans = (-T * dz, 0.0)                                        # a step toward / away shifts the figure along the screen only
    scr = lambda r0, r1: tuple(a - b for a, b in zip(screen(r1), screen(r0)))
    out = {}

    def moved(p, r0, r1):
        d = scr(r0, r1)
        return (p[0] + d[0] + trans[0], p[1] + d[1] + trans[1])

    # trunk
    n0 = to3(J["neck"])
    n1 = body(n0)
    axis_t = unit(n0, (0.0, 1.0, 0.0))
    chest0 = to3(J["torso_pt"](B["torso"] - 2.4 * core.shape()["t"], 0.0))
    chest1 = body(chest0)
    # arms
    tc = lambda r: T * r[0] + r[2]                                # how far toward the camera a point is
    depth = {}
    shoulder = {}
    for key, side, az in (("an", 1.0, m["azn"]), ("af", -1.0, m["azf"])):
        lat = (0.0, 0.0, side * hs)
        shoulder[key] = (add(chest0, lat), add(chest0, rod(lat, axis_t, -tau)))
    hands = {}
    for key, side, az in (("an", 1.0, m["azn"]), ("af", -1.0, m["azf"])):
        s2, e2, h2 = J[key]
        s0, s1 = shoulder[key]
        u0 = sub(to3(e2), to3(s2))
        h0 = sub(to3(h2), to3(s2))
        rot = az + tau
        e_loc = add(s1, yawv(u0, rot))
        h_loc = add(s1, yawv(h0, rot))
        hands[key] = (s0, s1, u0, h0, e_loc, h_loc, math.dist(s2, e2), math.dist(e2, h2), e2, s2, h2)
    if two is not None:                                           # a two-handed weapon: the far hand stays on the shaft
        s0, s1, u0, h0, e_loc, h_loc, l1, l2, e2, s2, h2 = hands["af"]
        near_hand = hands["an"][5]
        grip = sub(to3(J["af"][2]), to3(J["an"][2]))
        far_hand = add(near_hand, yawv(grip, m["azw"] + tau))
        mid = mul(add(to3(s2), to3(h2)), 0.5)
        pole = yawv(sub(to3(e2), mid), m["azw"] + tau)
        e_loc, h_loc = ik3(s1, far_hand, l1, l2, pole)
        hands["af"] = (s0, s1, u0, h0, e_loc, h_loc, l1, l2, e2, s2, h2)
    for key in ("an", "af"):
        s0, s1, u0, h0, e_loc, h_loc, l1, l2, e2, s2, h2 = hands[key]
        r_e0, r_h0 = add(s0, u0), add(s0, h0)
        e_new, h_new = body(e_loc), body(h_loc)
        s_new = body(s1)
        out[key] = [moved(s2, s0, s_new), moved(e2, r_e0, e_new), moved(h2, r_h0, h_new)]
        depth[key] = (tc(s_new) + tc(e_new) + tc(h_new)) / 3.0 - tc(chest1)
        depth[key + "0"] = (tc(s0) + tc(r_e0) + tc(r_h0)) / 3.0 - tc(chest0)
    # legs
    thigh, shin = B["thigh"], B["shin"]
    for key, side, fz in (("ln", 1.0, m["fzn"]), ("lf", -1.0, m["fzf"])):
        h2, k2, a2 = J[key]
        z0 = (0.0, 0.0, side * hw)
        h0, k0, a0 = add(to3(h2), z0), add(to3(k2), z0), add(to3(a2), z0)
        h1 = body(h0)
        planted = a2[1] >= core.GROUND - 3.5 and not pose.get("airborne") and abs(bank) < 6
        if planted:
            a1 = add(a0, (0.0, 0.0, fz))                          # the foot stays where it stands in the world
        else:
            a1 = add(body(a0), (0.0, 0.0, fz))
        pole = unit(sub(body(k0), body(mul(add(h0, a0), 0.5))), body((1.0, 0.0, 0.0)))
        k1, a1 = ik3(h1, a1, thigh, shin, pole)
        hip_new = moved(h2, h0, h1)
        knee_new = moved(k2, k0, k1)
        if planted:
            ank_new = (a2[0] + screen(sub(a1, a0))[0] + trans[0], a2[1])     # a planted foot keeps its row on the ground
        else:
            ank_new = moved(a2, a0, a1)
        out[key] = [hip_new, knee_new, ank_new]
        depth[key] = tc(add(h1, k1)) / 2.0
    # place the results
    half = core.half
    for key in ("an", "af", "ln", "lf"):
        J[key] = [half(p) for p in out[key]]
    pelvis = half((P[0] + trans[0], P[1] + trans[1]))
    neck = half(moved(J["neck"], n0, n1))
    old_up = (J["neck"][0] - P[0], J["neck"][1] - P[1])
    new_up = (neck[0] - pelvis[0], neck[1] - pelvis[1])
    ol, nl = math.hypot(*old_up) or 1.0, math.hypot(*new_up) or 1.0
    lean_shift = math.degrees(math.atan2(new_up[1], new_up[0]) - math.atan2(old_up[1], old_up[0]))
    lean_shift = (lean_shift + 180.0) % 360.0 - 180.0
    unit_up = (new_up[0] / nl, new_up[1] / nl)
    scale = nl / ol
    fwd = (-unit_up[1], unit_up[0])                    # the flat pose's convention: up = vec(lean - 90), fwd = vec(lean)

    def torso_pt(a, b, p=pelvis, up=unit_up, f=fwd, s=scale):
        return (p[0] + up[0] * a * s + f[0] * b, p[1] + up[1] * a * s + f[1] * b)

    J["pelvis"] = pelvis
    J["origin"] = (J["origin"][0] + trans[0], J["origin"][1])
    J["neck"] = neck
    J["torso_pt"] = torso_pt
    J["lean"] = J["lean"] + lean_shift
    J["head_angle"] = J["head_angle"] + lean_shift
    ws_c, ws_h = width_scale(psi + tau), width_scale(psi)
    J["B"] = dict(B, chest=B["chest"] * ws_c, waist=B["waist"] * (ws_c + ws_h) / 2.0, hips=B["hips"] * ws_h)
    # which limbs now pass in front of or behind the trunk, compared with how the flat pose drew them
    margin = 1.6
    order = {"far_front": depth["af"] > margin and not depth["af0"] > margin,
             "near_back": depth["an"] < -margin and not depth["an0"] < -margin,
             "legs_swap": depth["lf"] > depth["ln"] + 2.5}
    # the weapon: the flat pose's blade direction, swung about the vertical axis and turned with the body
    a_rad = math.radians(angle)
    d0 = (math.cos(a_rad), -math.sin(a_rad), 0.0)
    d1 = body(yawv(d0, m["azw"] + tau))
    flat = (math.cos(a_rad), math.sin(a_rad))
    sv = tuple(a - b for a, b in zip(screen(d1), screen(d0)))
    v = (flat[0] + sv[0], flat[1] + sv[1])
    length = math.hypot(*v)
    w_angle = math.degrees(math.atan2(v[1], v[0])) if length > 1e-6 else angle
    info = dict(order=order, shield=(m["sha"] + psi + tau + m["azf"], m["she"]), back=bank, weapon_depth=tc(d1))
    return J, (w_angle, min(1.08, length)), info


# ------------------------------------------------------------------------------------------------------ the shield
def _frame(az, el):
    a, e = math.radians(az), math.radians(el)
    n = (math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a))
    u = (-math.sin(a), 0.0, math.cos(a))
    v = (-math.sin(e) * math.cos(a), math.cos(e), -math.sin(e) * math.sin(a))
    return n, u, v


def shield_cells(cells, centre, shield, min_thick=0.22):
    """The flat shield picture turned in 3D: shield = (azimuth, elevation) of its face.  Returns (cells, seen from behind)."""
    az, el = shield
    n0, u0, v0 = _frame(SHIELD_FACE, 0.0)
    n1, u1, v1 = _frame(SHIELD_FACE + az - 0.0, el)
    cam = unit((T, 0.0, 1.0))                                    # toward the camera
    back = dot(n1, cam) < -0.02

    def basis(u, v):
        eu, ev = screen(u), screen(mul(v, -1.0))
        return ((eu[0], ev[0]), (eu[1], ev[1]))
    b0, b1 = basis(u0, v0), basis(u1, v1)
    det0 = b0[0][0] * b0[1][1] - b0[0][1] * b0[1][0]
    inv0 = ((b0[1][1] / det0, -b0[0][1] / det0), (-b0[1][0] / det0, b0[0][0] / det0))
    M = tuple(tuple(sum(b1[i][k] * inv0[k][j] for k in range(2)) for j in range(2)) for i in range(2))
    det = M[0][0] * M[1][1] - M[0][1] * M[1][0]
    if abs(det) < min_thick:                                      # edge-on: a shield still has thickness
        s = min_thick / (abs(det) or 1e-3)
        sx, sy = math.hypot(M[0][0], M[1][0]), math.hypot(M[0][1], M[1][1])
        if sx <= sy:
            M = ((M[0][0] * s, M[0][1]), (M[1][0] * s, M[1][1]))
        else:
            M = ((M[0][0], M[0][1] * s), (M[1][0], M[1][1] * s))
        det = M[0][0] * M[1][1] - M[0][1] * M[1][0]
    inv = ((M[1][1] / det, -M[0][1] / det), (-M[1][0] / det, M[0][0] / det))
    xs = [p[0] for p in cells]
    ys = [p[1] for p in cells]
    cx, cy = (min(xs) + max(xs) + 1) / 2.0, (min(ys) + max(ys) + 1) / 2.0
    corners = [((x - cx), (y - cy)) for x in (min(xs), max(xs) + 1) for y in (min(ys), max(ys) + 1)]
    mapped = [(M[0][0] * a + M[0][1] * b, M[1][0] * a + M[1][1] * b) for a, b in corners]
    x0, x1 = int(math.floor(min(p[0] for p in mapped) + centre[0] - 1)), int(math.ceil(max(p[0] for p in mapped) + centre[0] + 1))
    y0, y1 = int(math.floor(min(p[1] for p in mapped) + centre[1] - 1)), int(math.ceil(max(p[1] for p in mapped) + centre[1] + 1))
    out = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            rx, ry = x + 0.5 - centre[0], y + 0.5 - centre[1]
            sx_ = inv[0][0] * rx + inv[0][1] * ry + cx
            sy_ = inv[1][0] * rx + inv[1][1] * ry + cy
            ch = cells.get((int(math.floor(sx_)), int(math.floor(sy_))))
            if ch:
                if back and ch in "abc":
                    ch = "bcd"["abc".index(ch)]
                out[(x, y)] = ch
    return out, back
