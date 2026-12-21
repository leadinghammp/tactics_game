"""cast2 body: a pose (joint angles) -> the figure's parts as rings, in fixed draw slots.

Pose fields (degrees; missing ones fall back to STAND):
  x, y          root offset (pixels)            lean   torso pitch forward      twist  torso turn toward the viewer
  head          head pitch (down +)             hturn  head turned toward the viewer beyond the body
  hip_n hip_f   thigh angle from straight down (forward +)      knee_n knee_f   knee bend (shin back +)
  foot_n foot_f foot pitch (toe down +)
  sh_n sh_f     upper arm from straight down (forward +)        el_n el_f       elbow bend (forearm forward/up +)
  ab_n ab_f     upper arm spread sideways
  w             weapon angle (0 = straight ahead, up +)         w_f    off-hand weapon angle
  grip2         1 = the far hand holds the weapon too (two-handed weapons), 0 = it follows its own angles
  draw          bow: how far the string is drawn (0..1)         arrow  1 = an arrow is nocked
  cape          cape swing back (pixels)       tail   ponytail swing back (pixels)       blink  1 = eyes shut
  roll          the whole figure turned in the picture plane about its middle (degrees, counter-clockwise +;
                a front flip runs 0 -> -360, a back flip 0 -> +360; weapons turn with it)

Design keys: see looks.py, which builds a design from a short character spec.
"""
from __future__ import annotations

import math

import numpy as np

from .figure import YAW, Part, Ring, frame_of, project, unit, v3

STAND = dict(x=0.0, y=0.0, lean=3.0, twist=0.0, head=0.0, hturn=22.0, hip_n=-6.0, hip_f=10.0, knee_n=4.0, knee_f=8.0,
             foot_n=0.0, foot_f=0.0, sh_n=10.0, sh_f=-4.0, el_n=30.0, el_f=18.0, ab_n=-8.0, ab_f=8.0, w=-35.0, w_f=-35.0,
             grip2=1.0, draw=0.0, arrow=0.0, cape=0.0, tail=0.0, blink=0.0, roll=0.0)

SLOTS = ["cape", "back", "weapon_f", "arm_f", "hand_f", "leg_f", "foot_f", "leg_n", "foot_n", "skirt", "torso", "sash",
         "mantle", "shield", "neck", "collar", "hair_back", "head", "hair", "arm_n", "weapon", "hand_n"]


def D(a):
    return math.radians(a)


def sag(angle_from_down, ab=0.0, side=1.0):
    """a unit direction hanging `angle_from_down` forward, spread `ab` toward `side`"""
    a, b = D(angle_from_down), D(ab)
    return unit(v3(math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), side * math.sin(b)))


def tube(points, radii, mats, slot, name, far=False):
    rings = []
    for i, (p, (ru, rl)) in enumerate(zip(points, radii)):
        a = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        u, l = frame_of(a)
        rings.append(Ring(p, u, l, ru, rl))
    return Part(name, rings, SLOTS.index(slot), mats, far)


def along(a, b, t):
    return a + (b - a) * t


def surf(part, tg, deg, lift=0.0):
    """the 3D point (and outward normal) on `part` at fraction tg along it and angle deg around it (0 = u side)"""
    n = len(part.rings) - 1
    i = min(n - 1, int(tg * n))
    t = tg * n - i
    r0, r1 = part.rings[i], part.rings[i + 1]
    c = r0.c + (r1.c - r0.c) * t
    u = unit(r0.u + (r1.u - r0.u) * t)
    l = unit(r0.l + (r1.l - r0.l) * t)
    ru, rl = r0.ru + (r1.ru - r0.ru) * t, r0.rl + (r1.rl - r0.rl) * t
    a = math.radians(deg)
    nrm = unit(u * math.cos(a) / max(ru, 0.3) + l * math.sin(a) / max(rl, 0.3))
    return c + u * ru * math.cos(a) + l * rl * math.sin(a) + nrm * lift, nrm


def screen_dir(dx, dy):
    """a screen direction (x right, y down) as a world vector with no depth change"""
    c, s = math.cos(YAW), math.sin(YAW)
    return v3(dx * c, -dy, -dx * s)


def roll_matrix(deg):
    """a world rotation that turns everything by `deg` in the picture plane (about the camera's view axis)"""
    from .figure import view
    M = np.array([view(*e) for e in np.eye(3)]).T                     # world -> camera
    c, s = math.cos(D(deg)), math.sin(D(deg))
    Rz = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    return M.T @ Rz @ M


def ik(root, target, l1, l2, pole):
    """two-bone reach from root toward target; the joint bends toward `pole`; returns (joint, end)"""
    d = target - root
    dist = min(np.linalg.norm(d), (l1 + l2) * 0.999)
    dist = max(dist, abs(l1 - l2) + 0.01)
    ax = unit(d)
    a = (l1 * l1 + dist * dist - l2 * l2) / (2 * dist)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    side = unit(pole - ax * float(pole @ ax))
    joint = root + ax * a + side * h
    return joint, root + ax * dist


# ---------------------------------------------------------------------------------------------- weapons (flat pixels)
def _put(px, x, y, mat, tone, keep=False):
    k = (int(round(x)), int(round(y)))
    if keep:
        px.setdefault(k, (mat, tone))
    else:
        px[k] = (mat, tone)


def weapon_pixels(W, hx, hy, ang, P):
    """the weapon held at screen (hx, hy) pointing at `ang` degrees; returns (pixels, hilt, tip, second-hand point)"""
    a = D(ang)
    dx, dy = math.cos(a), -math.sin(a)
    pdx, pdy = -dy, dx                                                 # across (toward screen down when pointing right)
    px = {}
    kind = W["kind"]
    L = W["length"]
    at = lambda i, k=0.0: (hx + dx * i + pdx * k, hy + dy * i + pdy * k)          # noqa: E731
    second = None
    if kind == "blade":
        curve = W.get("curve", 0.0)
        for i in range(1, L + 1):
            off = -curve * math.sin(math.pi * i / L) * (1 if i < L * 0.8 else 0.6)
            x, y = at(i, off)
            _put(px, x, y, W["blade"], 0 if i < L - 2 else 1)
            if W.get("width", 2) >= 2 and i < L - 3:
                q = (x, y + 1) if abs(dx) >= abs(dy) else (x + 1, y)
                _put(px, *q, W["blade"], 2, keep=True)
        g = W.get("guard_w", 2)
        for k in range(-g, g + 1):
            _put(px, *at(1, k), W["guard"], 0 if k == -1 else 1)
        if W.get("guard_kind") == "swept":                            # the knuckle bow round the grip
            for a_ in range(0, 181, 30):
                r = math.radians(a_)
                f = 0.5 - 2.2 * (1 - math.cos(r)) / 2 * 1.6
                _put(px, *at(f, 2.4 * math.sin(r) + 0.4), W["guard"], 1, keep=True)
        gl = W.get("grip_len", 2)
        for i in range(1, gl + 1):
            _put(px, *at(-i), W["grip"], 1)
        _put(px, *at(-gl - 1), W["guard"], 0)                          # pommel
        second = at(-gl + 0.5) if gl >= 3 else None
        tip = at(L)
    else:                                                              # a shaft through the hand: pole, axe, staff
        back = W.get("back", 6)
        for i in range(-back, L + 1):
            x, y = at(i)
            _put(px, x, y, W["shaft"], 1)
            q = (x, y + 1) if abs(dx) >= abs(dy) else (x + 1, y)
            _put(px, *q, W["shaft"], 2, keep=True)
        head = W.get("head")
        hm = W.get("head_mat", W["shaft"])
        if head == "spear":
            for i in range(L - 1, L + 5):
                k = max(0.0, 1.4 - abs(i - (L + 1)) * 0.45)
                for kk in np.arange(-k, k + 0.01, 1.0):
                    _put(px, *at(i, kk), hm, 0 if kk <= 0 else 1)
            if W.get("tassel"):
                for j in range(1, 5):
                    _put(px, *at(L - 3 - j * 0.3, 1 + j), W["tassel"], 1 if j < 4 else 2)
            tip = at(L + 4)
        elif head == "halberd":
            for i in range(L, L + 5):
                _put(px, *at(i), hm, 0)
            for i in range(L - 6, L):                                  # the axe blade on the lower side
                depth = 4 - abs(i - (L - 3)) * 0.8
                for k in np.arange(1, depth + 0.01, 1.0):
                    _put(px, *at(i, k), hm, 0 if k > depth - 1 else 1)
            for k in (1, 2):                                           # the back hook
                _put(px, *at(L - 3, -k), hm, 1)
            tip = at(L + 4)
        elif head == "axe":
            for i in range(L - 8, L + 1):
                depth = 6.5 - abs(i - (L - 4)) * 0.9
                for k in np.arange(1, depth + 0.01, 1.0):
                    _put(px, *at(i + (k * 0.25), k), hm, 0 if k > depth - 1.2 else 1)
            _put(px, *at(L + 1), hm, 1)
            tip = at(L + 1)
        elif head in ("orb", "knot"):
            r = 1.6 if head == "orb" else 1.8
            cx, cy = at(L + 1.5)
            for yy in range(-2, 3):
                for xx in range(-2, 3):
                    dd = math.hypot(xx, yy)
                    if dd <= r:
                        _put(px, cx + xx, cy + yy, hm, 1 if dd > r - 1 else 2)
            gem = W.get("gem")
            if gem:
                _put(px, cx, cy, gem, 0)
                _put(px, cx - 1, cy - 1, gem, 1) if head == "orb" else None
            tip = (cx, cy)
        elif head == "cross":
            for i in range(L, L + 4):
                _put(px, *at(i), hm, 0)
            for k in (-2, -1, 1, 2):
                _put(px, *at(L + 2, k), hm, 1)
            tip = at(L + 3)
        else:                                                          # quarterstaff: banded ends
            for i in list(range(L - 2, L + 1)) + list(range(-back, -back + 3)):
                _put(px, *at(i), hm, 1)
            tip = at(L)
        second = at(-W.get("hand2", 6)) if W.get("two_hand") else None
    return px, (hx, hy), tip, second


def bow_pixels(W, bx, by, ang, hand_xy, draw, arrow):
    """a bow held at (bx, by) aimed at `ang`; the string runs to the drawing hand when drawn"""
    a = D(ang)
    dx, dy = math.cos(a), -math.sin(a)
    pdx, pdy = -dy, dx
    half = W["length"] / 2
    stave, string = {}, {}
    tips = []
    for s in (-1, 1):
        for j in range(0, int(half) + 1):
            k = s * j
            bend = (j / half) ** 2 * (4.5 + 2.0 * draw)
            x, y = bx + pdx * k - dx * bend + dx * 1.0, by + pdy * k - dy * bend + dy * 1.0
            _put(stave, x, y, W["shaft"], 1 if j < half - 1 else 2)
            _put(stave, x - dx, y - dy, W["shaft"], 2, keep=True)
        tips.append((x, y))
    chord = ((tips[0][0] + tips[1][0]) / 2, (tips[0][1] + tips[1][1]) / 2)
    nock = hand_xy if draw > 0.05 else chord
    for (tx, ty) in tips:
        n = int(max(abs(nock[0] - tx), abs(nock[1] - ty))) + 1
        for i in range(n + 1):
            _put(string, tx + (nock[0] - tx) * i / n, ty + (nock[1] - ty) * i / n, "ink", 0, keep=True)
    tip = (bx + dx * 4, by + dy * 4)
    if arrow > 0.5:
        n = int(math.hypot(bx + dx * 4 - nock[0], by + dy * 4 - nock[1]))
        for i in range(n + 1):
            _put(string, nock[0] + dx * i, nock[1] + dy * i, W.get("arrow", "umber"), 1)
        _put(string, nock[0] + dx * (n + 1), nock[1] + dy * (n + 1), "slate", 0)
        _put(string, nock[0] - pdx, nock[1] - pdy, W.get("fletch", "ember"), 1)
        _put(string, nock[0] + pdx, nock[1] + pdy, W.get("fletch", "ember"), 1)
        tip = (nock[0] + dx * (n + 1), nock[1] + dy * (n + 1))
    return stave, string, tip


# ---------------------------------------------------------------------------------------------- the body
def build(design, pose, origin):
    P = dict(STAND, **pose)
    B = design["body"]
    k = B.get("limb", 1.0)
    parts = []
    # x travels straight across the screen (the battle line), not along the body's turned world axis
    pelvis = v3(P["x"] * math.cos(YAW), B["hip_h"] + P["y"], -P["x"] * math.sin(YAW))
    up = unit(v3(math.sin(D(P["lean"])), math.cos(D(P["lean"])), 0.0))
    fwd = unit(v3(math.cos(D(P["lean"])), -math.sin(D(P["lean"])), 0.0))
    tw = D(P["twist"])
    lat = unit(v3(-math.sin(tw) * fwd[0], 0.0, math.cos(tw)))             # the body's near side, turned by twist
    fwd_t = unit(np.cross(up, lat)) * -1.0
    if fwd_t[0] < 0:
        fwd_t = -fwd_t
    M = design["materials"]
    fam = lambda m: M[m][0] if m in M else m                               # noqa: E731

    # ---------------- legs and feet
    legs = {}
    L = design["legs"]
    for s, sign, far in (("n", 1.0, False), ("f", -1.0, True)):
        hip = pelvis + v3(0, -1.0, sign * B["hip_w"])
        knee = hip + sag(P["hip_" + s]) * B["thigh"]
        ankle = knee + sag(P["hip_" + s] - P["knee_" + s]) * B["shin"]
        legs[s] = (hip, knee, ankle)
        k_lo, k_hi = along(hip, knee, 0.88), along(knee, ankle, 0.12)
        boot = along(knee, ankle, L.get("boot_top", 0.55))
        pts = [hip, along(hip, knee, 0.5), k_lo, knee, k_hi, boot, ankle]
        rad = [(3.3 * k, 3.0 * k), (2.8 * k, 2.6 * k), (2.2 * k, 2.2 * k), (2.3 * k, 2.3 * k), (2.0 * k, 2.0 * k),
               (1.9 * k, 1.9 * k), (1.6 * k, 1.6 * k)]
        shin = L.get("shin", L["trousers"])
        mats = [L["trousers"], L["trousers"], L["knee"], L["knee"], shin, L["boots"]]
        leg = tube(pts, rad, mats, "leg_" + s, "leg_" + s, far)
        leg.decals += [("folds", 3.0, 50.0, 0.05, 0.55, 0.9), ("band", 0.835, 0.875, L["boots"], 0)]
        parts.append(leg)
        fa = D(P["foot_" + s])
        toe = ankle + v3(math.cos(fa) * B["foot"], -1.6 - math.sin(fa) * B["foot"], 0.0)
        heel = ankle + v3(-1.0, -1.4, 0.0)
        parts.append(tube([heel, along(heel, toe, 0.5), toe], [(1.7 * k, 1.7 * k), (1.6 * k, 1.7 * k), (1.1 * k, 1.4 * k)],
                          [L["boots"], L["boots"]], "foot_" + s, "foot_" + s, far))

    # ---------------- torso: rings along the trunk, ovals wider than deep
    T = design["torso"]
    trunk = []
    for t, ru, rl, mat in T["rings"]:
        c = pelvis + up * (B["trunk"] * t) + fwd_t * T.get("bust", 0.0) * max(0.0, 1 - abs(t - 0.62) / 0.14)
        trunk.append(Ring(c, fwd_t, lat, ru, rl, mat))
    torso = Part("torso", trunk, SLOTS.index("torso"), [r.mat for r in trunk[:-1]])

    def torso_r(t):
        rs = T["rings"]
        for a, b in zip(rs, rs[1:]):
            if a[0] <= t <= b[0]:
                u = (t - a[0]) / (b[0] - a[0])
                return a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
        return rs[-1][1], rs[-1][2]

    det = design.get("detail", {})
    seam = T.get("seam")
    if seam:                                           # the centre line of the chest: shows which way it faces
        torso.decals.append(("line", 0.0, 13.0, 0.42, 0.92, seam, 1))
    for side in ((-1, 1) if det.get("lapel") else ()):
        torso.decals.append(("line", 18.0 * side, 7.0, 0.55, 0.95, det["lapel"], 0))
    if det.get("strap"):                               # a baldric from the near shoulder to the far hip
        torso.decals.append(("diag", 75.0, -70.0, 16.0, 0.2, 0.95, det["strap"], 1))
    torso.decals.append(("folds", 3.0, 0.0, 0.45, 0.7, 0.93))
    for tg in det.get("buttons", []):
        torso.stamps.append((*surf(torso, tg, 0.0, 0.2), [(0, 0, "gold", 0)]))
    if det.get("buckle"):
        torso.stamps.append((*surf(torso, 0.3, 0.0, 0.3), [(0, 0, "gold", 0), (1, 0, "gold", 1), (0, 1, "gold", 1), (1, 1, "gold", 2)]))
    med = det.get("medallion")
    if med == "cross":
        torso.stamps.append((*surf(torso, 0.72, 0.0, 0.3), [(0, -1, "gold", 0), (0, 0, "gold", 0), (-1, 0, "gold", 1),
                                                            (1, 0, "gold", 1), (0, 1, "gold", 1), (0, 2, "gold", 2)]))
    elif med:
        torso.stamps.append((*surf(torso, 0.72, 0.0, 0.3), [(0, 0, fam(med), 0), (1, 0, fam(med), 1), (0, 1, fam(med), 1),
                                                            (1, 1, fam(med), 2)]))
    parts.append(torso)
    neck_base = pelvis + up * B["trunk"]
    shoulder_c = pelvis + up * (B["trunk"] * 0.88)

    if det.get("sash"):                                # a waist sash with a tail hanging at the near hip
        sm, slen = det["sash"]
        torso.decals.append(("band", 0.14, 0.24, sm, None))
        top = pelvis + up * (B["trunk"] * 0.18) + lat * (torso_r(0.18)[1] * 0.8) + fwd_t * 0.8
        sp = P["cape"] * 0.4
        parts.append(tube([top, top - up * slen * 0.5 - fwd_t * (0.5 + sp), top - up * slen - fwd_t * (1.0 + sp * 2)],
                          [(1.0, 1.4), (0.8, 1.3), (0.6, 1.0)], [sm, sm], "sash", "sash"))

    # ---------------- skirt: from the waist to a hem that spans both thighs (tunic, coat) or both shins (robe)
    if design.get("skirt"):
        S = design["skirt"]
        hw = B.get("hips", 1.0)
        top = pelvis + up * (B["trunk"] * 0.30)
        rings = [Ring(top, fwd_t, lat, 3.0 * hw, 4.2 * hw), Ring(pelvis + up * 1.0, fwd_t, lat, 3.9 * hw, 5.4 * hw)]
        mats = [S["mat"], S["mat"]]
        if S.get("kind") == "robe":
            kn = (legs["n"][1] + legs["f"][1]) / 2
            spread_k = abs(legs["n"][1][0] - legs["f"][1][0])
            rings.append(Ring(kn, v3(1, 0, 0), v3(0, 0, 1), (3.9 + spread_k * 0.4) * hw, 5.6 * hw))
            mats.append(S["mat"])
            hn = along(legs["n"][1], legs["n"][2], S["reach"])
            hf = along(legs["f"][1], legs["f"][2], S["reach"])
            hem = (hn + hf) / 2
            spread = abs(hn[0] - hf[0])
            ru, rl = (4.2 + spread * 0.42) * hw, 6.2 * hw
        else:
            hn = along(legs["n"][0], legs["n"][1], S["reach"])
            hf = along(legs["f"][0], legs["f"][1], S["reach"])
            hem = (hn + hf) / 2
            spread = abs(hn[0] - hf[0])
            ru, rl = (3.6 + spread * 0.45) * hw, 5.8 * hw
        rings += [Ring(hem + v3(0, 1.3, 0), v3(1, 0, 0), v3(0, 0, 1), ru, rl),
                  Ring(hem, v3(1, 0, 0), v3(0, 0, 1), ru + 0.2, rl + 0.2)]
        mats += [S["mat"], S["hem"]]
        skirt = Part("skirt", rings, SLOTS.index("skirt"), mats)
        skirt.decals.append(("folds", 6.0, 10.0, 0.4, 0.95, 0.82))
        if S.get("split"):                             # a coat opened at the front
            skirt.decals.append(("line", 0.0, 9.0, 0.55, 1.0, S["split"], None))
        parts.append(skirt)

    # ---------------- mantle: a short shoulder cape over the chest
    if design.get("mantle"):
        mm, mt = design["mantle"]
        rings = []
        for t, add in ((0.5, 1.3), (0.68, 1.1), (0.86, 0.9), (1.0, 0.6)):
            ru, rl = torso_r(t)
            rings.append(Ring(pelvis + up * (B["trunk"] * t) - fwd_t * 0.2, fwd_t, lat, ru + add, rl + add))
        mp = Part("mantle", rings[::-1], SLOTS.index("mantle"), [mm, mm, mm])
        mp.decals += [("folds", 6.0, 0.0, 0.3, 1.0, 0.8), ("band", 0.9, 1.0, mt or mm, None)]
        parts.append(mp)

    # ---------------- neck and head
    head_up = unit(v3(math.sin(D(P["lean"] * 0.4 + P["head"])), math.cos(D(P["lean"] * 0.4 + P["head"])), 0.0))
    side_fwd = unit(v3(head_up[1], -head_up[0], 0.0))
    ht = D(P["hturn"])                                                # head turned further toward the viewer than the body
    head_fwd = unit(side_fwd * math.cos(ht) + v3(0, 0, 1) * math.sin(ht))
    head_lat = unit(v3(0, 0, 1) * math.cos(ht) - side_fwd * math.sin(ht))
    chin = neck_base + up * 1.6
    nk = B.get("neck", 1.0)
    parts.append(tube([neck_base - up * 1.0, chin + head_up * 1.5], [(1.6 * nk, 1.8 * nk), (1.5 * nk, 1.6 * nk)],
                      [design.get("neck_mat", design["skin"])], "neck", "neck"))
    Hh = B["head"]
    jaw = design.get("jaw", 1.0)
    head_rings = []
    for t, ru, rl, f in ((0.0, 1.2 * jaw, 1.3 * jaw, 1.9), (0.18, 2.8 * jaw, 2.6 * jaw, 1.3), (0.42, 4.1, 3.6 * (0.5 + jaw * 0.5), 0.6),
                         (0.66, 4.5, 3.9, 0.2), (0.86, 3.8, 3.4, -0.2), (1.0, 1.6, 1.6, -0.3)):
        head_rings.append(Ring(chin + head_up * (Hh * t) + head_fwd * f, head_fwd, head_lat, ru, rl, design["skin"]))
    head = Part("head", head_rings, SLOTS.index("head"), [design["skin"]] * 5)
    head.shade_at = 0.3                                              # faces keep their shade to the far cheek
    # face: stamps on the head surface (they turn with the head and hide when it turns away)
    F = design["face"]
    Hd = design["hair"]
    hair_fam = fam(Hd["mat"])
    brow_fam = fam(F.get("brow_mat", Hd["mat"]))
    skin_fam = fam(design["skin"])
    shut = P["blink"] > 0.5
    near_eye = [(0, 0, "ink", 0), (1, 0, F["iris"], 3), (0, -1, "ink", 3), (1, -1, "ink", 3)]
    if F.get("lash", True):
        near_eye.append((-1, -1, "ink", 3))
    if shut:
        near_eye = [(0, 0, skin_fam, 3), (1, 0, skin_fam, 3), (-1, 0, skin_fam, 2)]
    bt = 2 if brow_fam in ("ink", "gale", "gold", "grey") else 3          # light hair keeps light brows
    brow = [(0, -3, brow_fam, bt), (1, -3, brow_fam, bt)]
    if F.get("brow") == "thick":
        brow = [(0, -3, brow_fam, bt), (1, -3, brow_fam, bt), (-1, -3, brow_fam, bt), (2, -3, brow_fam, 2)]
    far_eye = [(0, 0, skin_fam, 3)] if shut else [(0, 0, F["iris"], 3), (0, -1, "ink", 3)]
    mouth_fam = fam(F["lips"]) if F.get("lips") else skin_fam
    mouth = [(0, 0, mouth_fam, 2 if F.get("lips") else 3), (1, 0, mouth_fam, 1 if F.get("lips") else 2)]
    head.stamps += [
        (*surf(head, 0.53, 34.0), near_eye + brow),                                                       # near eye + brow
        (*surf(head, 0.53, -26.0), far_eye + [(0, -3, brow_fam, bt), (-1, -3, brow_fam, bt)] * (1 if F.get("brow") == "thick" else 0)
                                     + [(0, -3, brow_fam, bt)]),  # far eye + brow
        (*surf(head, 0.24, 6.0), mouth),                                                                   # mouth
        (*surf(head, 0.4, 4.0), [(0, 0, skin_fam, 2)]),                                                    # nose shadow
        (*surf(head, 0.48, 100.0), [(0, 0, skin_fam, 2), (0, 1, skin_fam, 2), (-1, 0, skin_fam, 3), (-1, 1, skin_fam, 3)]
         + ([(0, 2, "gold", 0)] if F.get("earring") else [])),                                              # ear
    ]
    if F.get("age"):                                                  # lines under the eye and at the mouth
        head.stamps += [(*surf(head, 0.44, 38.0), [(0, 0, skin_fam, 2), (1, 0, skin_fam, 2)]),
                        (*surf(head, 0.3, 26.0), [(0, 0, skin_fam, 2)])]
    if F.get("paint"):                                                # a painted stripe under the near eye
        head.stamps.append((*surf(head, 0.44, 30.0), [(0, 0, fam(F["paint"]), 1), (1, 0, fam(F["paint"]), 1),
                                                      (-1, 0, fam(F["paint"]), 1)]))
    if F.get("scar"):
        head.stamps.append((*surf(head, 0.6, 46.0), [(0, 0, skin_fam, 3), (1, 1, skin_fam, 3), (2, 2, skin_fam, 2)]))
    head.decals.append(("band", 0.18, 0.4, design["skin"], None))
    beard = F.get("beard")
    if beard:
        kind, bm = beard
        if kind in ("full", "boxed", "braided"):
            head.decals.append(("line", 0.0, 82.0 if kind != "boxed" else 70.0, 0.0, 0.36, bm, None))
        elif kind == "scruff":
            head.decals.append(("line", 0.0, 70.0, 0.02, 0.22, bm, 2))
        elif kind == "goatee":
            head.decals.append(("line", 0.0, 24.0, 0.0, 0.3, bm, None))
        if kind in ("walrus", "goatee", "full", "braided", "boxed"):
            head.decals.append(("line", 0.0, 46.0 if kind == "walrus" else 36.0, 0.27, 0.34, bm, None))
        if kind == "braided":
            b0, _ = surf(head, 0.02, 0.0, 0.4)
            parts.append(tube([b0, b0 - head_up * 3.0 + head_fwd * 0.3, b0 - head_up * 6.0 + head_fwd * 0.2],
                              [(1.2, 1.2), (1.0, 1.0), (0.6, 0.6)], [bm, bm], "hair", "beard_braid"))
            parts[-1].decals.append(("band", 0.45, 0.6, design.get("trim_mat", bm), 1))
    parts.append(head)

    # ---------------- hair (or hood): a mass behind the head (drawn before it) and a cap over the crown (after it)
    hood = design.get("hood")
    back_rings = Hd.get("back", [(0.3, 2.6, 3.4, -2.6), (0.55, 4.0, 4.2, -1.8), (0.8, 4.1, 4.0, -1.0), (1.02, 2.4, 2.4, -0.6)])
    cap_rings = Hd.get("cap", [(0.7, 4.7, 4.2, -0.3), (0.86, 4.3, 3.9, -0.2), (1.05, 2.3, 2.3, -0.4)])
    back_mat = Hd["mat"]
    if hood:
        back_rings = [(-0.3, 4.2, 6.0, -1.6), (0.1, 3.4, 4.4, -1.8), (0.45, 4.9, 4.9, -1.3), (0.8, 5.0, 4.7, -0.7),
                      (1.12, 2.8, 2.8, -0.5)]
        cap_rings = [(0.74, 4.9, 4.5, -0.4), (0.9, 4.6, 4.2, -0.3), (1.12, 2.8, 2.8, -0.5)]
        back_mat = hood
    if back_rings:
        back = [Ring(chin + head_up * (Hh * t) + head_fwd * f, head_fwd, head_lat, ru, rl) for t, ru, rl, f in back_rings]
        hb = Part("hair_back", back, SLOTS.index("hair_back"), [back_mat] * (len(back) - 1))
        hb.decals.append(("folds", 7.0, 0.0, 0.0, 1.0, 0.86))
        parts.append(hb)
    hc = None
    if cap_rings:
        cap = [Ring(chin + head_up * (Hh * t) + head_fwd * f, head_fwd, head_lat, ru, rl) for t, ru, rl, f in cap_rings]
        hc = Part("hair", cap, SLOTS.index("hair"), [hood or Hd["mat"]] * (len(cap) - 1))
        hc.decals.append(("folds", 9.0, 0.0, 0.0, 0.9, 0.86))
        hg = design.get("headgear")
        if hg and hg[0] == "band":
            hc.decals.append(("band", 0.0, 0.3, hg[1], 1))
        if hg and hg[0] == "flower":
            hc.stamps.append((*surf(hc, 0.25, 70.0, 0.3), [(0, 0, fam(hg[1]), 0), (1, 0, fam(hg[1]), 1), (-1, 0, fam(hg[1]), 1),
                                                           (0, 1, fam(hg[1]), 1), (0, -1, fam(hg[1]), 1)]))
        parts.append(hc)
    for deg, length, w in ([] if hood and not Hd.get("lock_in_hood") else Hd.get("locks", [])):
        if hc is None:
            break
        a0, _ = surf(hc, 0.05, deg, 0.4)
        tip = a0 - head_up * length + head_fwd * (0.8 if abs(deg) < 40 else -0.4)
        mid = along(a0, tip, 0.5) + head_fwd * 0.4
        parts.append(tube([a0, mid, tip], [(w, w), (w * 0.75, w * 0.75), (0.45, 0.45)], [Hd["mat"]] * 2, "hair", "lock"))
    if Hd.get("bun") and not hood:
        bc = chin + head_up * (Hh * 0.85) - head_fwd * 4.2
        parts.append(tube([bc + head_up * 1.4, bc, bc - head_up * 1.4], [(0.8, 0.8), (2.0, 2.0), (0.8, 0.8)],
                          [Hd["mat"]] * 2, "hair_back", "bun"))
    if Hd.get("tail") and not hood:
        tl = Hd.get("tail_len", 11.0)
        root = chin + head_up * (Hh * Hd.get("tail_at", 0.92)) - head_fwd * 2.6
        sw = P["tail"]
        pts = [root, root - head_fwd * (3.0 + sw * 0.3) - head_up * (tl * 0.18),
               root - head_fwd * (4.5 + sw * 0.7) - head_up * (tl * 0.55), root - head_fwd * (5.0 + sw) - head_up * tl]
        tw_ = Hd.get("tail_w", 1.0)
        tail = tube(pts, [(1.5 * tw_, 1.5 * tw_), (1.9 * tw_, 1.8 * tw_), (1.6 * tw_, 1.5 * tw_), (0.8, 0.8)], [Hd["mat"]] * 3,
                    "hair_back", "tail")
        tail.decals += [("folds", 4.0, 0.0, 0.1, 1.0, 0.8), ("band", 0.0, 0.1, Hd.get("tie", Hd["mat"]), 1)]
        if Hd.get("braid"):
            tail.decals += [("band", t0, t0 + 0.05, Hd["mat"], 2) for t0 in (0.3, 0.5, 0.7)]
        parts.append(tail)

    # ---------------- collar: fur, scarf or wimple round the neck
    col = design.get("collar")
    if col:
        cm, size = col
        c0 = neck_base - up * 0.6
        rings = [Ring(c0 - up * 0.8, fwd_t, lat, 2.4 * size, 3.6 * size), Ring(c0 + up * 0.4, fwd_t, lat, 3.0 * size, 4.4 * size),
                 Ring(c0 + up * 1.6, fwd_t, lat, 2.0 * size, 2.8 * size)]
        cp = Part("collar", rings, SLOTS.index("collar"), [cm, cm])
        cp.decals.append(("folds", 9.0, 0.0, 0.0, 1.0, 0.55 if design.get("collar_fur") else 0.85))
        parts.append(cp)
    if design.get("scarf_tail"):
        sm = design["scarf_tail"]
        top = neck_base - fwd_t * 2.0
        sw = P["cape"]
        parts.append(tube([top, top - up * 3.5 - fwd_t * (1.5 + sw * 0.4), top - up * 7.0 - fwd_t * (2.5 + sw * 0.8)],
                          [(0.9, 1.4), (0.8, 1.3), (0.5, 0.9)], [sm, sm], "back", "scarf"))

    # ---------------- cape: hangs from the shoulders behind the body
    if design.get("cape"):
        C = design["cape"]
        top = shoulder_c - fwd_t * 2.2
        sw = P["cape"]
        bottom = top - up * C["length"] - fwd_t * (3.0 + sw)
        mid = along(top, bottom, 0.5) - fwd_t * (0.6 + sw * 0.3)
        cw = C.get("w", 1.0)
        cape = [Ring(top, fwd_t, lat, 1.2, 5.6 * cw), Ring(mid, fwd_t, lat, 1.2, 6.8 * cw), Ring(bottom, fwd_t, lat, 1.0, 7.4 * cw)]
        cp = Part("cape", cape, SLOTS.index("cape"), [C["mat"], C["mat"]], True)
        cp.decals.append(("folds", 5.0, 0.0, 0.2, 1.0, 0.72))
        if C.get("trim"):
            cp.decals.append(("band", 0.94, 1.0, C["trim"], 1))
        parts.append(cp)

    # ---------------- quiver on the back
    if design.get("quiver"):
        qm = design["quiver"]
        top = shoulder_c - fwd_t * 3.0 + lat * 1.2 + up * 3.0
        bot = top - up * 12.0 - fwd_t * 2.5 - lat * 2.0
        q = tube([top, along(top, bot, 0.5), bot], [(1.6, 1.6), (1.5, 1.5), (1.3, 1.3)], [qm, qm], "back", "quiver")
        q.decals.append(("band", 0.0, 0.08, design.get("trim_mat", qm), 1))
        tx, ty, _ = project(top, origin)
        for j, (ddx, ddy, fm) in enumerate(((-1, -1, "ink"), (0, -2, "ember"), (1, -1, "ink"), (1, -2, "ember"), (-1, -2, "ink"))):
            q.flat[(int(round(tx + ddx)), int(round(ty + ddy)))] = (fm, 1)
        q.flat_ok = True
        parts.append(q)

    # ---------------- arms and hands
    A = design["arms"]
    W = design["weapon"]
    hands, elbows = {}, {}
    pauldrons = []
    near_hand_xy = None
    weapon_parts = []
    for s, sign, far in (("n", 1.0, False), ("f", -1.0, True)):
        sh = shoulder_c + lat * (sign * B["sh_w"])
        el = sh + sag(P["sh_" + s], P["ab_" + s], sign) * B["uarm"]
        hand = el + sag(P["sh_" + s] + P["el_" + s], P["ab_" + s] * 0.5, sign) * B["farm"]
        if s == "f" and W.get("two_hand") and P["grip2"] > 0.5 and near_hand_xy is not None:
            # the off hand takes the weapon's second grip: reach for it, elbow bending down and out
            _, _, _, second = weapon_pixels(W, *near_hand_xy, P["w"], P)
            if second is not None:
                n3 = hands["n"]
                target = n3 + screen_dir(second[0] - near_hand_xy[0], second[1] - near_hand_xy[1]) - lat * 1.2
                el, hand = ik(sh, target, B["uarm"], B["farm"], v3(0, -1, 0) - lat * 0.5 - fwd_t * 0.3)
        hands[s], elbows[s] = hand, el
        if s == "n":
            hx, hy, _ = project(hand, origin)
            near_hand_xy = (hx, hy)
        pts = [sh, along(sh, el, 0.55), el, along(el, hand, 0.45), hand]
        bell = A.get("bell", 0.0)
        rad = [(2.2 * k, 2.2 * k), (1.9 * k, 1.9 * k), (1.6 * k + bell * 0.3, 1.6 * k + bell * 0.3),
               (1.5 * k + bell * 0.6, 1.5 * k + bell * 0.6), (1.25 * k + bell, 1.25 * k + bell)]
        mats = A.get("mats", [A["sleeve"], A["sleeve"], A["bracer"], A["bracer"]])
        arm = tube(pts, rad, mats, "arm_" + s, "arm_" + s, far)
        arm.casts = not far
        arm.decals += [("folds", 3.0, 30.0, 0.05, 0.4, 0.9)]
        if A.get("cuff"):
            arm.decals.append(("band", 0.44, 0.5, A["cuff"], 1))
        if not bell:
            arm.decals.append(("band", 0.72, 0.78, A["glove"], 1))
        parts.append(arm)
        if design.get("pauldron"):
            pm, size = design["pauldron"]
            top = sh + up * 1.2 + fwd_t * 0.3
            pd = Part("pauldron_" + s, [Ring(top + up * 0.6, fwd_t, lat, 1.2, 1.2), Ring(top, fwd_t, lat, size * 0.9, size * 0.95),
                                        Ring(top - up * 2.4, fwd_t, lat, size * 1.15, size * 1.2),
                                        Ring(top - up * 3.0, fwd_t, lat, size * 1.1, size * 1.15)],
                      SLOTS.index("arm_" + s), [pm, pm, design.get("pauldron_trim", pm)], far)
            pauldrons.append(pd)
        d = unit(hand - el)
        hp = tube([hand, hand + d * 2.2], [(1.5 * k, 1.4 * k), (1.2 * k, 1.1 * k)], [A["glove"]], "hand_" + s, "hand_" + s, far)
        hp.casts = not far
        parts.append(hp)

    # ---------------- shield on the off arm, facing forward and out toward the viewer
    if design.get("shield"):
        Sh = design["shield"]
        kind = Sh["kind"]
        prof = {"round": [(5.0, 0.6), (3.4, 3.8), (0.0, 5.0), (-3.4, 3.8), (-5.0, 0.6)],
                "heater": [(6.0, 4.6), (3.0, 4.8), (0.0, 4.4), (-3.5, 3.0), (-6.8, 0.5)],
                "kite": [(6.0, 4.0), (3.0, 4.6), (-1.0, 4.0), (-6.0, 2.4), (-10.0, 0.4)]}[kind]
        nrm = unit(fwd_t + v3(0, 0, 1) * 0.55)
        sup = unit(up - nrm * float(up @ nrm))
        side = unit(np.cross(sup, nrm))
        c = hands["f"] + nrm * 1.6 + sup * Sh.get("lift", 1.0)
        rings = [Ring(c + sup * off, nrm, side, 0.9, wd) for off, wd in prof]
        sp = Part("shield", rings, SLOTS.index("shield"), [Sh["mat"]] * 4)
        if Sh.get("trim"):
            sp.decals += [("line", 0.0, 22.0, 0.1, 0.85, Sh["trim"], 1)]
        if kind == "round":
            sp.stamps.append((*surf(sp, 0.5, 0.0, 0.4), [(0, 0, "gold", 0), (1, 0, "gold", 1), (0, 1, "gold", 1), (1, 1, "gold", 2)]))
        parts.append(sp)

    # ---------------- roll: the whole figure turned in the picture plane (flips, cartwheels), weapons follow below
    if P["roll"]:
        piv = pelvis + up * (B["trunk"] * 0.3)
        R = roll_matrix(P["roll"])
        px0, py0, _ = project(piv, origin)
        ca, sa = math.cos(D(P["roll"])), math.sin(D(P["roll"]))
        seen = set()
        for part in parts + pauldrons:
            for rg in part.rings:
                if id(rg) not in seen:
                    seen.add(id(rg))
                    rg.c, rg.u, rg.l = piv + R @ (rg.c - piv), R @ rg.u, R @ rg.l
            part.stamps = [(piv + R @ (q - piv), None if n is None else R @ n, pat) for q, n, pat in part.stamps]
            if part.flat:
                part.flat = {(int(round(px0 + (x - px0) * ca + (y - py0) * sa)),
                              int(round(py0 - (x - px0) * sa + (y - py0) * ca))): v for (x, y), v in part.flat.items()}
        hands = {s: piv + R @ (h - piv) for s, h in hands.items()}
        hx, hy, _ = project(hands["n"], origin)
        near_hand_xy = (hx, hy)
        P = dict(P, w=P["w"] + P["roll"], w_f=P["w_f"] + P["roll"])

    # ---------------- weapons: crisp flat pixels from the hands
    wk = W["kind"]
    if wk == "bow":
        fx_, fy_, _ = project(hands["f"], origin)
        stave, string, tip = bow_pixels(W, fx_, fy_, P["w"], near_hand_xy, P["draw"], P["arrow"])
        sp = Part("bow", [], SLOTS.index("weapon_f"), [], flat=stave)
        st = Part("weapon", [], SLOTS.index("weapon"), [], flat=string)
        st.hilt, st.tip = (fx_, fy_), tip
        parts += [sp, st]
    else:
        px, hilt, tip, _ = weapon_pixels(W, *near_hand_xy, P["w"], P)
        wp = Part("weapon", [], SLOTS.index("weapon"), [], flat=px)
        wp.hilt, wp.tip = hilt, tip                                    # for smears and reach checks
        parts.append(wp)
    if design.get("offhand"):
        O = design["offhand"]
        fx_, fy_, _ = project(hands["f"], origin)
        px, _, _, _ = weapon_pixels(O, fx_, fy_, P["w_f"], P)
        parts.append(Part("weapon_f", [], SLOTS.index("weapon_f"), [], flat=px))
    parts += pauldrons
    return sorted(parts, key=lambda p: p.slot)
