"""Movement for the painted cast (art from paint_rig).

Feet are placed in world space and legs solved to them (no sliding, soles flat), hands travel on arcs about the
shoulder, the trunk bends at the waist and turns at the shoulders, off arm and head lag behind, and the cape is a
small simulation.  Each fighting style has its own ready pose, attack and critical; standing, dodging, being hurt
and falling are shared and start from that ready pose.

Pose lengths are written for a figure of Ilsa's size and scaled by each character's k.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

import paint_rig as pr
from cast2 import anim
from cast2.body import bow_pixels, weapon_pixels

W, H, OX, GROUND = pr.W, pr.H, pr.OX, pr.GROUND
FRAME = anim.FRAME_MS
ENEMY = OX + anim.ENEMY


def rot(v, deg):
    a = math.radians(deg)
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def along(deg):
    """unit step on screen for a weapon or hand angle (0 = ahead, up positive)"""
    return (math.cos(math.radians(deg)), -math.sin(math.radians(deg)))


def mix(a, b, u):
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)


def ik(root, end, a, b, pick):
    """two bones from root toward end; `pick` chooses between the two places the joint can go"""
    d = (end[0] - root[0], end[1] - root[1])
    dist = math.hypot(*d) or 0.01
    ux, uy = d[0] / dist, d[1] / dist
    reach = min(max(dist, abs(a - b) + 0.5), (a + b) * 0.999)
    t = (a * a - b * b + reach * reach) / (2 * reach)
    h = math.sqrt(max(0.0, a * a - t * t))
    j = [(root[0] + ux * t - uy * h * s, root[1] + uy * t + ux * h * s) for s in (1, -1)]
    return max(j, key=pick), (root[0] + ux * reach, root[1] + uy * reach)


HIPS = dict(n=(1.5, 0.5), f=(-1.5, 0.5))     # where each leg hangs from, about the hip
STRAIGHT = 0.997                                # a planted leg's length in use: under 10 degrees at the knee


def solve(C, p):
    """pose -> joint positions on screen"""
    k = C.k
    hipx = OX + p["x"]
    upright = min(1.0, max(0.0, (p["hy"] - 24.0) / 4.0))             # standing poses rise onto straight legs,
    hy = (p["hy"] + 4.0 * upright) * k                               # crouches and kneels keep their height
    feet = {}
    for leg, pre in (("n", "f"), ("f", "b")):                          # near leg leads, far leg is the rear one
        feet[leg] = (OX + p[pre + "f"], GROUND - C.ankle_h - p[pre + "l"] * k)
        if p[pre + "l"] < 1.5:                                       # a planted foot: the hips come down to reach it
            dx = abs(feet[leg][0] - hipx - HIPS[leg][0])
            drop = math.sqrt(max(16.0, ((C.thigh + C.shin) * STRAIGHT) ** 2 - dx * dx))
            hy = min(hy, C.ankle_h + p[pre + "l"] * k + drop + HIPS[leg][1])
    hip = (hipx, GROUND - hy)
    s = dict(hip=hip)
    for leg in "nf":
        h = add(hip, HIPS[leg])
        knee, ankle = ik(h, feet[leg], C.thigh, C.shin, lambda q: q[0])     # knees point forward
        knee = (knee[0], min(knee[1], GROUND - 3.5))                 # a kneeling knee rests on the floor
        s.update({"hip_" + leg: h, "knee_" + leg: knee, "ankle_" + leg: ankle})
    lean, chest = p["lean"], p["lean"] + p["bend"]
    waist = add(hip, rot((0, -C.waist_up), lean * 0.5))
    neck = add(waist, rot((0, -C.chest_up), chest))
    t = p["twist"]
    sh_n = add(neck, rot((C.sh_off["n"][0] + 8 * t, C.sh_off["n"][1]), chest))
    sh_f = add(neck, rot((C.sh_off["f"][0] - 7 * t, C.sh_off["f"][1]), chest))
    s.update(waist=waist, neck=neck, sh_n=sh_n, sh_f=sh_f, chest=chest)

    def arm(side, sh, goal):
        el, hand = ik(sh, goal, C.uarm, C.farm, lambda q: q[1] * 1.0 - q[0] * 0.3)      # elbows hang low and back
        s.update({"el_" + side: el, "hand_" + side: hand})

    def goal(sh, angle, reach):
        d = along(angle)
        L = (C.uarm + C.farm) * reach
        return (sh[0] + d[0] * L, sh[1] + d[1] * L)

    near = goal(sh_n, p["ha"], p["hr"])
    if p["pull"]:                                                    # drawing a bow: the hand comes to the cheek
        near = mix(near, add(neck, (1.0, -1.0)), p["pull"])
    arm("n", sh_n, near)
    far = goal(sh_f, p["fa"], p["fr"])
    if p["grip"]:                                                    # two-handed: the far hand takes the shaft
        d = along(p["w"])
        g = C.second_grip
        far = mix(far, (s["hand_n"][0] + d[0] * g, s["hand_n"][1] + d[1] * g), p["grip"])
    arm("f", sh_f, far)
    return s


def weapon_spec(C):
    """the roster's weapon, blades a little longer because the painted arm is shorter"""
    spec = dict(C.design["weapon"])
    if spec["kind"] == "blade":
        spec["length"] += 4 if C.design["weapon_name"] == "rapier" else 2
    return spec


def measure(C):
    """the weapon's reach past the hand, and where a second hand holds it"""
    spec = weapon_spec(C)
    C.is_bow = spec["kind"] == "bow"
    if C.is_bow:
        C.reach, C.second_grip = 4.0, 0.0
    elif spec["kind"] == "blade":
        C.reach, C.second_grip = float(spec["length"]), -3.0
    else:
        hilt, tip = weapon_pixels(spec, 100, 50, 0.0, {})[1:3]
        C.reach, C.second_grip = tip[0] - hilt[0], float(spec.get("hand2", 6))


def held_at(C, s):
    """where the weapon is held: the near hand, or the far one for a bow"""
    hand = s["hand_f" if C.is_bow else "hand_n"]
    return (hand[0] - 0.5, hand[1] - 0.5)


def blade_ends(C, p, s):
    """hilt and tip of the weapon, without plotting its pixels"""
    hx, hy = held_at(C, s)
    d = along(p["w"])
    return (hx, hy), (hx + d[0] * C.reach, hy + d[1] * C.reach)


def weapon_image(C, spec, hx, hy, angle):
    """(pixel dict) the weapon alone at (hx, hy); a bow without its string, which is drawn per frame"""
    if spec["kind"] == "bow":
        px = bow_pixels(spec, hx, hy, angle, (hx, hy), 0.0, 0.0)[0]
        return {at: v for at, v in px.items() if v[0] != "ink"}
    return weapon_pixels(spec, hx, hy, angle, {})[0]


# ---------------------------------------------------------------------------------------------- cloth
def cape_colours(parts, picks=(0.2, 0.55, 0.9)):
    """shade, base, light: taken from the cut cape"""
    cols = sorted(set(pr.colours_of(parts, ("cape",), 0)), key=lambda c: pr.lum(np.array(c, float)))
    return [cols[int(len(cols) * q)] for q in picks]


CAPE_LINKS = [(-1.6, 5.6), (-1.4, 5.7), (-0.9, 5.8), (-0.6, 5.8)]


def cape_links(C):
    """the hanging shape of this character's cape: offsets link to link"""
    s = C.design["cape"].get("length", 19.0) / 19.0 if C.design.get("cape") else 1.0
    s *= C.k * C.data.get("cape_length", 1.0)
    back = (C.bulk - 1.0) * 3.0                      # a broad back pushes the cloth further out
    return [((x - back) * s, y * s) for x, y in CAPE_LINKS]


def cape_anchor(C, s):
    return add(s["waist"], rot((-4 * C.bulk ** 2, -C.chest_up + 1), s["chest"]))


def cape_picture(colours, nodes, wide=1.0):
    """the cape drawn along its chain of points"""
    shade, base, light = colours
    widths = tuple(w * wide for w in (1.8, 2.8, 3.8, 4.8, 5.4))
    front, back, mid = [], [], []
    for i, (q, w) in enumerate(zip(nodes, widths)):
        a, b = nodes[max(0, i - 1)], nodes[min(len(nodes) - 1, i + 1)]
        d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        nx, ny = (b[1] - a[1]) / d, -(b[0] - a[0]) / d          # across the cloth, toward the body side
        front.append((q[0] + nx * w * 0.8, q[1] + ny * w * 0.8))
        back.append((q[0] - nx * w, q[1] - ny * w))
        mid.append((q[0] + nx * w * 0.2, q[1] + ny * w * 0.2))
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    a0, b0 = nodes[-2], nodes[-1]
    ux, uy = (b0[0] - a0[0]) / 5.8, (b0[1] - a0[1]) / 5.8
    point = (back[-1][0] + ux * 4.0, back[-1][1] + uy * 4.0)            # the hem ends in two tails
    notch = ((front[-1][0] + back[-1][0]) / 2 - ux * 1.5, (front[-1][1] + back[-1][1]) / 2 - uy * 1.5)
    d.polygon(front + [(front[-1][0] + ux * 2, front[-1][1] + uy * 2), notch, point] + back[::-1], fill=2)
    d.polygon(mid + front[::-1], fill=1)                          # the inner fold falls in shade
    d.line(back[1:], fill=3, width=2)
    d.line(mid[2:], fill=1)
    d.line([back[-1], mid[-1]], fill=3)
    a = np.array(im)
    g = np.zeros((H, W), np.uint32)
    for v, c in ((1, shade), (2, base), (3, light)):
        g[a == v] = pr.pack(c)
    return g


class Chain:
    """points hung one below another; inertia, weight and a pull toward a resting shape"""

    def __init__(self, rest, keep=0.16, damp=0.62, weight=0.9):
        self.rest, self.keep, self.damp, self.weight = rest, keep, damp, weight      # rest: offsets link to link
        self.p = self.q = None

    def step(self, anchor):
        if self.p is None:
            self.p = [anchor]
            for o in self.rest:
                self.p.append(add(self.p[-1], o))
            self.q = list(self.p)
        new = [anchor]
        for i in range(1, len(self.p)):
            p, q, o = self.p[i], self.q[i], self.rest[i - 1]
            x = p[0] + (p[0] - q[0]) * self.damp
            y = p[1] + (p[1] - q[1]) * self.damp + self.weight
            goal = add(new[-1], o)
            x += (goal[0] - x) * self.keep
            y += (goal[1] - y) * self.keep
            dx, dy = x - new[-1][0], y - new[-1][1]
            d = math.hypot(dx, dy) or 1.0
            L = math.hypot(*o)
            new.append((max(11.0, min(new[-1][0] + dx / d * L, anchor[0] + 1)), min(new[-1][1] + dy / d * L, GROUND - 2)))
        self.q, self.p = self.p, new
        return new


# ---------------------------------------------------------------------------------------------- keys -> frames
CH = ("x", "hy", "lean", "bend", "head", "twist", "ha", "hr", "w", "fa", "fr", "ff", "fl", "fp", "bf", "bl", "bp",
      "grip", "pull", "w2", "draw", "arrow")
LAG = dict(head=50, fa=70, fr=70)


def sample(keys, loop=False):
    """keys: (ms after the last one, pose, ease) -> one pose per frame"""
    times = [0]
    for ms, _, _ in keys[1:]:
        times.append(times[-1] + ms)
    total = times[-1]

    def at(t, c):
        t = max(0, min(total, t % total if loop else t))
        j = max(i for i in range(len(times)) if times[i] <= t)
        if j >= len(keys) - 1:
            return keys[-1][1][c]
        u = (t - times[j]) / max(1, times[j + 1] - times[j])
        a, b, e = keys[j][1], keys[j + 1][1], keys[j + 1][2]
        v = a[c] + (b[c] - a[c]) * anim.ease(e, u)
        foot = {"fl": "ff", "fp": "ff", "bl": "bf", "bp": "bf"}.get(c)
        if foot and abs(b[foot] - a[foot]) > 2 and not b.get("drag"):          # a foot that travels is picked up
            arc = math.sin(math.pi * u)
            if c in ("fl", "bl"):
                v += min(4.5, abs(b[foot] - a[foot]) * 0.22) * arc
            else:
                v += (-18 if c == "fp" else 22) * arc                          # heel lands first, toe pushes off
        return v

    poses = []
    for i in range(int(round(total / FRAME)) + (0 if loop else 1)):
        t = i * FRAME
        p = {c: at(t - LAG.get(c, 0), c) for c in CH}
        j = max(k for k in range(len(times)) if times[k] <= t)
        nxt = min(len(keys) - 1, j + (1 if t > times[j] else 0))
        p["fx"] = tuple(keys[nxt][1].get("fx", ()))
        p["blink"] = 0.0
        poses.append(p)
    return poses


# ---------------------------------------------------------------------------------------------- ready poses
# written for Ilsa's rapier; every other style changes what it holds differently
BASE = dict(x=0.0, hy=28.6, lean=3.0, bend=2.0, head=3.0, twist=0.45, ha=-22.0, hr=0.76, w=12.0, fa=255.0, fr=0.80,
            ff=8.0, fl=0.0, fp=0.0, bf=-8.0, bl=0.0, bp=0.0, grip=0.0, pull=0.0, w2=15.0, draw=0.0, arrow=0.0, fx=())
STYLE = {
    "rapier": dict(),
    "spear": dict(ha=-52.0, hr=0.62, w=14.0, fa=322.0, fr=0.62),                  # shield forward
    "sword_shield": dict(ha=-48.0, hr=0.66, w=52.0, fa=322.0, fr=0.62),
    "sword": dict(ha=-36.0, hr=0.68, w=38.0, fa=232.0, fr=0.66),
    "greatsword": dict(ha=-52.0, hr=0.56, w=60.0, grip=1.0),
    "chop": dict(ha=-44.0, hr=0.66, w=38.0, grip=1.0),
    "pole": dict(ha=-54.0, hr=0.58, w=26.0, grip=1.0),
    "spellblade": dict(ha=-36.0, hr=0.68, w=30.0, fa=240.0, fr=0.62),
    "cast": dict(ha=-30.0, hr=0.86, w=72.0, fa=252.0, fr=0.70),
    "dual": dict(ha=-34.0, hr=0.62, w=-16.0, fa=330.0, fr=0.62, lean=8.0, hy=27.2),
    "dagger": dict(ha=-40.0, hr=0.66, w=-22.0, fa=300.0, fr=0.62, lean=7.0, hy=27.4),
    "bow": dict(ha=-78.0, hr=0.70, w=-12.0, fa=316.0, fr=0.86, twist=0.55),
    "none": dict(ha=-80.0, hr=0.92, w=-80.0, fa=272.0, fr=0.90, lean=1.0, twist=0.3),     # folk: hands at the sides
}


class Moves:
    """the six clips of one character"""

    def __init__(self, C):
        self.C, self.k = C, C.k
        self.guard = dict(BASE, **STYLE[C.family], **C.data.get("guard", {}))
        g = self.guard
        self.low = dict(g, hy=25.5, lean=15.0, bend=7.0, head=4.0, twist=0.95, ha=4.0, hr=1.0, w=2.0, bp=14.0,
                        fa=g["fa"] + 13.3, fr=min(1.0, g["fr"] + 0.16))

    # ------------------------------------------------------------------------------------------ making poses
    def K(self, x=0.0, ff=9.0, bf=-8.0, base=None, rel=False, **kw):
        """a pose at root x; ff / bf are the feet measured from it.  `oa` / `or` turn and stretch the off arm from
        where the style holds it; with rel, the weapon arm's values are changes written from Ilsa's ready pose"""
        g = self.guard
        p = dict(base or g)
        if "oa" in kw:
            kw["fa"] = g["fa"] + (kw.pop("oa") - 170.0) * 0.35
        if "or" in kw:
            kw["fr"] = min(1.0, g["fr"] + kw.pop("or") - 0.80)
        if rel:
            for c in ("ha", "hr", "w"):
                if c in kw:
                    kw[c] = g[c] + (kw[c] - BASE[c])
            if "hr" in kw:
                kw["hr"] = min(1.0, max(0.4, kw["hr"]))
        p.update(x=x, ff=x + ff * 0.9 * self.k, bf=x + bf * self.k, fx=(), drag=False)
        p.update(kw)
        return p

    @staticmethod
    def P(base, **kw):
        return dict(base, **dict(dict(fx=()), **kw))

    def lunge(self, x, back, **kw):
        """a lunge whose rear foot stays where it already stood (`back`, world)"""
        p = self.K(x, ff=15, bf=0, base=self.low, **kw)
        p["bf"] = back
        return p

    def reach_x(self, pose, past=12):
        """the root x at which this pose puts the weapon tip `past` px beyond the enemy's centre"""
        q = dict(pose, x=0.0, ff=pose["ff"] - pose["x"], bf=pose["bf"] - pose["x"])
        return ENEMY + past - blade_ends(self.C, q, solve(self.C, q))[1][0] - 0.5

    # ------------------------------------------------------------------------------------------ shared clips
    def stand(self):
        K = self.K
        a = K()
        return [(0, a, "smooth"),
                (360, K(x=1.4, hy=27.2, lean=5, bend=4, head=5, ha=-27, hr=0.73, w=19, oa=202, rel=True), "smooth"),
                (320, K(x=0.4, hy=28.8, lean=3, bend=1, ha=-18, hr=0.79, w=9, oa=166, rel=True), "smooth"),
                (360, K(x=-1.4, hy=27.0, lean=1, bend=3, head=1, ha=-24, hr=0.74, w=5, oa=204, rel=True), "smooth"),
                (360, a, "smooth")]

    def retreat(self, back_from):
        """two springy steps home: rear foot first, front foot after"""
        K = self.K
        x = back_from
        a, b = x * 0.55, x * 0.2
        return [(200, K(x - 8, ff=12, bf=-12, hy=26.8, lean=6, ha=-35, w=14, oa=166, rel=True), "smooth"),
                (120, K(a, ff=15, bf=-13, hy=29.8, fl=2, bl=2, lean=-2, ha=-40, w=22, oa=170, rel=True), "smooth"),
                (100, K(a - 3, ff=10, bf=-9, hy=25.8, lean=5), "snap"),
                (120, K(b, ff=14, bf=-13, hy=29.8, fl=2, bl=2, lean=-3, ha=-36, w=20, oa=166, rel=True), "smooth"),
                (100, K(b - 2, ff=11, bf=-9, hy=26.3, lean=5), "snap"),
                (160, K(0, ff=10, bf=-10, hy=27.3), "smooth"), (160, K(), "smooth")]

    def dodge(self):
        K = self.K
        back = K(-6, ff=13, bf=-10, hy=24.8, lean=-18, bend=-9, head=-4, ha=-5, hr=0.55, w=55, oa=112, twist=0.2,
                 rel=True, **{"or": 0.9})
        return [(0, K(), "smooth"), (80, back, "snap"), (160, self.P(back, x=-7, hy=22, lean=-20), "smooth"),
                (120, K(-5, ff=12, bf=-10, hy=26.8, lean=4, ha=-24, w=18, rel=True), "smooth"), (120, K(), "smooth")]

    def hurt(self):
        K, P = self.K, self.P
        jolt = K(-5, ff=13, bf=-11, hy=25.8, lean=-10, bend=-14, head=-22, ha=-70, hr=0.85, w=-35, oa=60, twist=0.1,
                 rel=True, fx=("dim",), **{"or": 0.85})
        limp = P(jolt, x=-8, ff=4 * self.k, bf=-19 * self.k, hy=21, lean=6, bend=12, head=10, ha=jolt["ha"] - 10,
                 w=jolt["w"] - 20, fa=jolt["fa"] - 35, fx=("dim",))
        return [(0, K(), "smooth"), (40, jolt, "snap"), (120, limp, "smooth"),
                (160, K(-4, ff=10, bf=-12, hy=25.8, lean=6, bend=4, ha=-45, w=0, rel=True), "smooth"),
                (160, K(), "smooth")]

    def death(self):
        K, P = self.K, self.P
        stagger = K(-5, ff=7, bf=-13, hy=24, lean=-9, bend=-12, head=-20, ha=-72, hr=0.85, w=-40, oa=40, twist=0.2,
                    fx=("dim",), pull=0, draw=0, arrow=0)
        buckle = K(-4, ff=11, bf=-13, hy=17, lean=8, bend=10, head=14, ha=-68, hr=0.9, w=-55, oa=250, twist=0.4,
                   fx=("dim",), grip=0)
        kneel = K(-3, ff=11, bf=-14, hy=12, lean=14, bend=14, head=24, ha=-55, hr=0.95, w=-30, oa=262, twist=0.6,
                  bp=60, grip=0, **{"or": 0.95})
        fall = K(2, ff=8, bf=-20, hy=8, lean=58, bend=18, head=62, ha=-22, hr=1.0, w=-6, oa=232, twist=0.9, bp=75,
                 fp=20, drag=True, grip=0)
        down = P(fall, x=4, hy=5.5, lean=82, bend=8, head=86, ha=-34, hr=0.85, w=0,
                 fa=self.guard["fa"] + 15.75, bp=80, fp=70)
        down.update(ff=down["x"] - 17 * self.k, bf=down["x"] - 21 * self.k)          # face down, legs behind
        return [(0, K(), "smooth"), (80, stagger, "snap"), (160, P(stagger, x=-6, hy=23), "smooth"),
                (160, buckle, "slow"), (120, kneel, "slow"), (280, P(kneel, hy=11.5, head=30, bend=18), "smooth"),
                (120, fall, "slow"), (80, down, "snap"), (240, down, "hold"), (120, P(down, fx=("fade1",)), "hold"),
                (120, P(down, fx=("fade2",)), "hold"), (160, P(down, fx=("fade3",)), "hold"),
                (80, P(down, fx=("fade3", "alpha50")), "hold"), (80, P(down, fx=("fade3", "alpha25")), "hold"),
                (80, P(down, fx=("gone",)), "hold")]

    # ------------------------------------------------------------------------------------------ melee building blocks
    def approach(self, L, load, carry=None):
        """gather, two shuffling advances, a bound, and arrive with the weapon drawn back"""
        K = self.K
        k = self.k
        plant = L - 19 * k                                               # where the rear foot stands for the lunge
        carry = carry or dict(ha=(self.guard["ha"] + load["ha"]) / 2, hr=self.guard["hr"],
                              w=(self.guard["w"] + load["w"]) / 2)
        pre = K(L - 14 * k, ff=9, bf=-10, hy=25.3, lean=8, bend=4, **load)
        pre["bf"] = plant
        keys = [(0, K(), "smooth"),
                (240, K(-3, ff=13, bf=-7, hy=25.8, lean=-3, bend=-2, **load), "smooth"),
                (80, K(-3, ff=13, bf=-7, hy=25.3, lean=-4, bend=-2, **load), "smooth")]
        x0 = -3
        for x in (L * 0.17, L * 0.36):                                   # two advances: front foot, then the rear one
            keys += [(120, K(x - 7, ff=17, bf=x0 - 7 - x + 7, hy=27.3, lean=6, **carry), "smooth"),
                     (100, K(x, ff=10, bf=-10, hy=25.8, lean=4, **carry), "smooth")]
            x0 = x
        keys += [(80, K(L * 0.36 - 1, ff=11, bf=-9, hy=22, lean=9, bend=5, **carry), "snap"),
                 (120, K(L * 0.55, ff=13, bf=-12, hy=30, fl=7, bl=4, fp=-14, bp=26, lean=8, **carry), "smooth"),
                 (120, pre, "slow")]
        return keys, pre, plant

    def recover(self, L):
        return [(200, self.K(L - 11, ff=12, bf=-13, hy=26.3, lean=0, bend=0, ha=-26, hr=0.66, w=16, oa=166, rel=True),
                 "smooth")] + self.retreat(L - 11)

    def contact(self, **kw):
        hit = self.K(0, ff=15, bf=-15, base=self.low, **kw)
        return self.reach_x(hit, self.past)

    past = 12

    def strike(self, load, hit, follow, quake=False):
        """one blow: gather, run in, cut or thrust through the enemy, follow through, go home"""
        P = self.P
        L = self.contact(**hit)
        keys, pre, plant = self.approach(L, load)
        end = self.lunge(L, plant, **hit)
        after = self.lunge(L + 1, plant, **dict(hit, **follow))
        keys += [(80, P(pre, x=L - 10 * self.k, lean=11, twist=0.85), "snap"),
                 (80, P(end, fx=("smear", "ghost", "speed")), "snap"),
                 (80, P(end, x=L + 1, fx=("spark", "ghost") + (("quake1",) if quake else ())), "snap"),
                 (80, P(after, fx=("smear",) + (("quake2", "spark") if quake else ("spark",))), "smooth"),
                 (80, P(after, fx=("quake3",) if quake else ()), "hold"), (160, P(after), "smooth")]
        return keys + self.recover(L)

    def leap(self, load, hit, follow, quake=True):
        """a critical: brace, run, spring high with the weapon raised and bring it down through the enemy"""
        K, P, k = self.K, self.P, self.k
        L = self.contact(**hit)
        plant = L - 19 * k
        brace = K(-2, ff=8, bf=-8, hy=29.6, lean=-2, bend=-4, **load)
        crouch = K(-4, ff=13, bf=-11, hy=21, lean=14, bend=8, **load)
        keys = [(0, K(), "smooth"), (280, brace, "smooth"), (240, P(brace, fx=("glint",)), "smooth"),
                (160, crouch, "smooth"), (120, crouch, "hold")]
        for i in range(1, 5):
            a, b = (15, -13) if i % 2 else (-9, 11)
            keys.append((80, K(L * 0.12 * i, ff=a, bf=b, hy=27.8 + (i % 2), lean=18, bend=6, head=6, fx=("speed",),
                               **load), "linear"))
        keys += [(120, K(L * 0.62, ff=12, bf=-6, hy=37, fl=9, bl=7, fp=-20, bp=40, lean=4, fx=("ghost",), **load), "smooth"),
                 (120, K(L * 0.82, ff=10, bf=-9, hy=42, fl=14, bl=12, bp=30, lean=-6, bend=-8, fx=("ghost", "glint"),
                         **load), "slow"),
                 (80, K(L * 0.84, ff=10, bf=-9, hy=42, fl=14, bl=12, bp=30, lean=-7, bend=-9, **load), "hold")]
        end = self.lunge(L + 2, plant, **hit)
        end["ff"] = L + 21 * k
        after = P(end, **dict(dict(hy=23.0, lean=22.0), **follow))
        keys += [(80, P(end, fx=("smear", "speed")), "snap"),
                 (80, P(end, x=L + 3, hy=25.0, fx=("spark", "flash") + (("quake1",) if quake else ("burst2",))), "snap"),
                 (80, P(after, x=L + 3, fx=("smear",) + (("quake2",) if quake else ("burst3",))), "smooth"),
                 (80, P(after, x=L + 3, fx=("quake3",) if quake else ("burst4",)), "hold"),
                 (240, P(after, x=L + 2), "smooth")]
        return keys + self.recover(L)

    def flurry(self, hits, other=False):
        """a critical: salute, sprint, five quick blows and a last lunge.  With `other`, every second blow is the far
        hand's"""
        K, P, k = self.K, self.P, self.k
        L = self.contact(ha=4, hr=1.0, w=2)
        salute = K(-2, ff=5, bf=-5, hy=30.8, lean=-2, bend=-2, head=-4, ha=-28, hr=0.46, w=90, oa=262, twist=0.6,
                   rel=False, **{"or": 0.92})
        crouch = K(-4, ff=13, bf=-11, hy=21, lean=14, bend=8, head=6, ha=-62, hr=0.62, w=14, oa=166, twist=0.2)
        keys = [(0, K(), "smooth"), (280, salute, "smooth"), (200, P(salute, fx=("glint",)), "smooth"),
                (160, P(salute, ha=-55, w=-30, hr=0.8), "slow"), (160, crouch, "smooth"), (120, crouch, "hold")]
        for i in range(1, 7):                                            # the fleche: a sprint, legs passing
            x = -4 + (L - 18 * k + 4) * i / 6
            a, b = (15, -13) if i % 2 else (-9, 11)
            keys.append((80, K(x, ff=a, bf=b, hy=27.8 + (i % 2), lean=20, bend=6, head=8, ha=-14, hr=0.8, w=5,
                               oa=200 + 12 * (i % 2), twist=0.75, fx=("speed",)), "linear"))
        base_bf = L - 15 * k
        stance = K(L - 3, base=self.low, hy=25.3, lean=10, bend=5)
        stance.update(ff=L + 13 * k, bf=base_bf)
        fa = self.guard["fa"]
        keys.append((100, P(stance, ha=-24, hr=0.55, w=8, twist=0.5, fa=fa + 3.5), "snap"))
        for i, (ha, w, at) in enumerate(hits):
            far = other and i % 2
            if far:
                blow = P(stance, fa=ha, fr=1.0, w2=w, ha=-30, hr=0.6, twist=0.2, lean=18, x=L, grip=0)
            else:
                blow = P(stance, ha=ha, hr=1.0, w=w, twist=0.95, lean=16 + (i % 2) * 2, x=L)
                blow = P(blow, x=self.reach_x(blow, self.past))
            keys += [(40, P(blow, fx=("smear", "ghost")), "snap"), (40, P(blow, fx=("spark", "ghost", "at%d" % at)), "hold"),
                     (80, P(stance, ha=-30 + (i % 2) * 16, hr=0.5, w=w * 0.4, twist=0.5, lean=9, fa=fa + 2.1,
                            fx=("ghost",)), "smooth")]
        wind = P(stance, x=L - 9 * k, hy=26, lean=-2, bend=-6, ha=-48, hr=0.45, w=20, twist=0.1, fa=fa)
        last = self.lunge(L + 2, base_bf)
        last["ff"] = L + 21 * k
        keys += [(200, wind, "smooth"), (120, wind, "hold"),
                 (80, P(last, fx=("smear", "speed")), "snap"),
                 (80, P(last, x=L + 3, hy=26.4, fx=("spark", "flash", "burst2")), "snap"),
                 (80, P(last, x=L + 3, hy=26.4, fx=("burst3",)), "hold"), (240, P(last, x=L + 2, lean=17), "smooth"),
                 (240, K(L - 10, ff=12, bf=-12, hy=26.3, lean=0, ha=-26, hr=0.66, w=16, oa=166, rel=True), "smooth")]
        return keys + self.retreat(L - 10)

    # ------------------------------------------------------------------------------------------ Ilsa's rapier
    def rapier_attack(self):
        K, P, k = self.K, self.P, self.k
        hit = K(0, ff=15, bf=-15, base=self.low)
        L = self.reach_x(hit)
        plant = L - 19 * k                                               # where the rear foot stands for the lunge
        pre = K(L - 14, ff=9, bf=-10, hy=25.3, lean=8, bend=4, ha=-20, hr=0.55, w=6, oa=165, twist=0.3)
        pre["bf"] = plant
        end = self.lunge(L, plant)
        keys = [(0, K(), "smooth"),
                # settle: weight drops to the back leg, blade draws in
                (240, K(-3, ff=13, bf=-7, hy=25.8, lean=-3, bend=-2, ha=-48, hr=0.52, w=24, oa=165, twist=0.25), "smooth"),
                (80, K(-3, ff=13, bf=-7, hy=25.3, lean=-4, bend=-2, ha=-50, hr=0.5, w=26, oa=162, twist=0.2), "smooth")]
        x0 = -3
        for x in (L * 0.17, L * 0.36):                                   # two advances: front foot, then the rear one
            keys += [(120, K(x - 7, ff=17, bf=x0 - 7 - x + 7, hy=27.3, lean=6, ha=-24, hr=0.72, w=10, oa=172), "smooth"),
                     (100, K(x, ff=10, bf=-10, hy=25.8, lean=4, ha=-30, hr=0.68, w=13, oa=170), "smooth")]
            x0 = x
        keys += [(80, K(L * 0.36 - 1, ff=11, bf=-9, hy=22, lean=9, bend=5, ha=-40, hr=0.55, w=18, oa=166), "snap"),
                 (120, K(L * 0.55, ff=13, bf=-12, hy=30, fl=7, bl=4, fp=-14, bp=26, lean=8, ha=-18, hr=0.6, w=10, oa=160),
                  "smooth"),
                 (120, pre, "slow"),
                 # the arm goes first, then the front foot
                 (80, P(pre, x=L - 10, ha=6, hr=1.0, w=3, twist=0.85, lean=11, fa=self.guard["fa"] + 1.75,
                        fr=self.guard["fr"] + 0.05), "snap"),
                 (80, P(end, fx=("smear", "ghost", "speed")), "snap"),
                 (80, P(end, x=L + 1, hy=26.8, lean=17, fx=("spark", "ghost")), "snap"),
                 (120, P(end, x=L + 1, hy=26.4, lean=18, bend=9, w=4, fx=("spark",)), "smooth"),
                 (160, P(end, x=L, lean=14, bend=5, fa=self.guard["fa"] + 9.1), "smooth"),
                 # recover: the front heel pushes, the rear knee takes the weight
                 (200, K(L - 11, ff=12, bf=-13, hy=26.3, lean=0, bend=0, ha=-26, hr=0.66, w=16, oa=166, twist=0.4),
                  "smooth")]
        return keys + self.retreat(L - 11)

    # ------------------------------------------------------------------------------------------ casting and shooting
    def cast(self, crit):
        """stay put: raise, charge, point; the spell crosses to the enemy"""
        K, P = self.K, self.P
        spell = self.C.data.get("spell", "bolt")
        blade = self.C.family == "spellblade"
        grip = dict(grip=0)
        up = K(-2, ff=12, bf=-11, hy=29.4, lean=-4, bend=-3, head=-5, ha=62 if blade else 34, hr=0.82 if blade else 0.95, w=100 if blade else 70, oa=120,
               twist=0.35, **grip)
        out = K(2, ff=14, bf=-12, hy=27.0, lean=10, bend=5, head=2, ha=4, hr=0.96, w=8 if blade else 34, oa=215,
                twist=0.85, **grip)
        keys = [(0, K(), "smooth"), (180, up, "smooth"), (240, P(up, fx=("glint",)), "smooth")]
        if crit:
            keys += [(160, P(up, hy=28.6, fx=("circle1",)), "smooth"), (160, P(up, fx=("circle2",)), "hold"),
                     (200, P(up, fx=("circle3", "glint")), "hold")]
        keys.append((80, P(out, fx=("smear",) if blade else ()), "snap"))
        name = "wave" if blade else spell
        if name == "pillar":
            keys += [(80, P(out, fx=("pillar1",)), "hold"), (80, P(out, fx=("pillar2",)), "hold"),
                     (120, P(out, fx=("pillar3", "spark") + (("flash",) if crit else ())), "hold"),
                     (80, P(out, fx=("pillar4",)), "hold")]
        else:
            lob = ("lob12",) if name == "orb" else ()
            step = 80 if name == "orb" else 40
            for t in (0.2, 0.45, 0.7, 1.0):
                keys.append((step, P(out, fx=("%s%.2f" % (name, t),) + lob), "hold"))
            bloom = [("burst1",), ("burst2", "spark"), ("burst3",), ("burst4",)]
            if crit:
                bloom = [("burst1", "flash"), ("burst2", "spark", "quake1"), ("burst3", "quake2"), ("burst4", "quake3")]
            keys += [(40 if i < 3 else 80, P(out, fx=f), "hold") for i, f in enumerate(bloom)]
        keys += [(160, P(out), "hold"), (240, K(), "smooth")]
        return keys

    def shoot(self, crit):
        """stay put: raise the bow, draw to the cheek, hold, loose"""
        K, P = self.K, self.P
        aim = K(0, ff=13, bf=-11, hy=28.4, lean=0, bend=0, head=0, ha=-4, hr=0.62, w=2, fa=1.0, fr=0.96, arrow=1,
                twist=0.7)
        drawn = P(aim, pull=1.0, draw=1.0, head=-2, lean=-3, bend=-2)
        loose = P(drawn, draw=0.0, arrow=0.0, pull=0.55, ha=-2, lean=-1)
        keys = [(0, K(), "smooth"), (200, aim, "smooth"), (240, drawn, "smooth"),
                (520 if crit else 320, P(drawn, fx=("glint",) if crit else ()), "hold")]
        trail = ("trail",) if crit else ()
        for shot in range(2 if crit else 1):
            last = crit and shot == 1
            keys.append((40, loose, "snap"))
            keys += [(40, P(loose, fx=("arrow%.2f" % t,) + trail), "hold") for t in (0.25, 0.55, 0.85)]
            keys.append((80, P(loose, fx=("arrow1.00", "spark") + (("flash", "burst2") if last else ())), "hold"))
            if crit and shot == 0:
                keys += [(120, aim, "smooth"), (160, drawn, "smooth"), (120, P(drawn, fx=("glint",)), "hold")]
        keys += [(160, P(loose, fx=("arrow1.00",)), "hold"), (280, K(), "smooth")]
        return keys

    # ------------------------------------------------------------------------------------------ by style
    def attack(self):
        f = self.C.family
        if f == "none":                                                   # folk never strike: a nervous shuffle
            return self.stand()
        if f == "rapier":
            return self.rapier_attack()
        if f in ("cast", "spellblade"):
            return self.cast(False)
        if f == "bow":
            return self.shoot(False)
        if f == "spear":                                                  # drawn back low, driven straight through
            return self.strike(dict(ha=205, hr=0.55, w=6, twist=0.15), dict(ha=8, hr=1.0, w=-2),
                               dict(ha=2, w=-6, lean=17))
        if f == "sword_shield":
            return self.strike(dict(ha=104, hr=0.68, w=128, twist=0.2), dict(ha=6, hr=0.98, w=-6),
                               dict(ha=-46, hr=0.88, w=-52, lean=19))
        if f == "sword":
            return self.strike(dict(ha=128, hr=0.66, w=150, twist=0.2, oa=120), dict(ha=12, hr=0.98, w=4, oa=230),
                               dict(ha=-52, hr=0.9, w=-58, lean=18))
        if f == "greatsword":
            return self.strike(dict(ha=98, hr=0.6, w=126, grip=1), dict(ha=0, hr=0.92, w=-10, grip=1),
                               dict(ha=-44, hr=0.8, w=-46, lean=21, grip=1))
        if f == "chop":
            return self.strike(dict(ha=96, hr=0.62, w=118, grip=1), dict(ha=-4, hr=0.9, w=-16, grip=1, lean=19, hy=24.0),
                               dict(ha=-38, hr=0.82, w=-36, lean=25, hy=22.0, grip=1), quake=True)
        if f == "pole":
            return self.strike(dict(ha=150, hr=0.55, w=40, grip=1), dict(ha=6, hr=0.9, w=2, grip=1),
                               dict(ha=30, hr=0.7, w=-42, lean=18, grip=1))
        if f == "dagger":
            return self.strike(dict(ha=218, hr=0.55, w=-20, twist=0.2), dict(ha=8, hr=1.0, w=-4),
                               dict(ha=-30, hr=0.8, w=-40, lean=18))
        if f == "dual":                                                   # near blade first, then the far one
            L = self.contact(ha=12, hr=1.0, w=-4)
            keys, pre, plant = self.approach(L, dict(ha=140, hr=0.62, w=120, twist=0.2))
            one = self.lunge(L, plant, ha=12, hr=1.0, w=-4, fa=210.0, w2=40)
            two = self.P(one, x=L + 2, ha=-46, hr=0.75, w=-50, fa=6.0, fr=1.0, w2=-6, twist=0.2, lean=19)
            keys += [(80, self.P(pre, x=L - 10 * self.k, lean=11, twist=0.85), "snap"),
                     (40, self.P(one, fx=("smear", "ghost")), "snap"), (80, self.P(one, fx=("spark", "ghost")), "hold"),
                     (120, self.P(two, fx=("ghost",)), "snap"), (80, self.P(two, fx=("spark",)), "hold"),
                     (160, two, "smooth")]
            return keys + self.recover(L)
        raise KeyError(f)

    def critical(self):
        f = self.C.family
        hits = ((10, 12, -10), (-10, -6, 6), (18, 20, -14), (-2, 0, 4), (6, -4, -4))
        if f == "none":
            return self.stand()
        if f in ("rapier", "spear", "dagger"):
            return self.flurry(hits)
        if f == "dual":
            return self.flurry(hits, other=True)
        if f == "cast":
            return self.cast(True)
        if f == "bow":
            return self.shoot(True)
        if f == "sword_shield":
            return self.leap(dict(ha=108, hr=0.7, w=134), dict(ha=4, hr=0.98, w=-10), dict(ha=-44, w=-50), quake=False)
        if f == "sword":
            return self.leap(dict(ha=124, hr=0.7, w=150, oa=110), dict(ha=2, hr=0.98, w=-12), dict(ha=-50, w=-56),
                             quake=False)
        if f == "spellblade":
            return self.leap(dict(ha=108, hr=0.7, w=132), dict(ha=2, hr=0.96, w=-10), dict(ha=-44, w=-50))
        if f == "greatsword":
            return self.leap(dict(ha=96, hr=0.64, w=130, grip=1), dict(ha=-6, hr=0.9, w=-14, grip=1),
                             dict(ha=-44, w=-44, grip=1))
        if f == "chop":
            return self.leap(dict(ha=94, hr=0.66, w=124, grip=1), dict(ha=-8, hr=0.9, w=-20, grip=1),
                             dict(ha=-40, w=-38, grip=1))
        if f == "pole":
            return self.leap(dict(ha=100, hr=0.62, w=150, grip=1), dict(ha=-2, hr=0.9, w=-8, grip=1),
                             dict(ha=-40, w=-36, grip=1))
        raise KeyError(f)

    def clips(self):
        """[(row name, keys, loop)]"""
        return [("stand", self.stand(), True), ("attack", self.attack(), False), ("critical", self.critical(), False),
                ("dodge", self.dodge(), False), ("hurt", self.hurt(), False), ("death", self.death(), False)]


def strip(frames, path, step=2, cols=8, scale=4):
    """every `step`th frame, cropped round the body, for checking the poses by eye"""
    picks = list(range(0, len(frames), step))
    rows = (len(picks) + cols - 1) // cols
    cw, ch = 96, 90
    sheet = Image.new("RGBA", (cols * cw * scale, rows * ch * scale), pr.BG)
    d = ImageDraw.Draw(sheet)
    for i, k in enumerate(picks):
        col = frames[k][14:104, :, 3].sum(0).astype(float)
        cx = int((col * np.arange(W)).sum() / max(1.0, col.sum()))
        x0 = max(0, min(W - cw, cx - 44))
        xy = ((i % cols) * cw * scale, (i // cols) * ch * scale)
        sheet.paste(pr.flat(frames[k][14:104, x0:x0 + cw], scale), xy)
        d.text((xy[0] + 4, xy[1] + 4), str(k), fill="white")
    sheet.save(path)
