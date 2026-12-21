#!/usr/bin/env python3
"""kiln_cast.py - the battle cast drawn with the knight method: bodies as lit 3D capsules rendered by Kiln.

    python kiln_cast.py [out_dir] [character ...]     default: graphics/new_character/cast_v27, all 18

Everything up to the joints is unchanged: the Rigby template motions, rig3d's 3D channels, the limb rules
(rig_template.py cast).  What changes is the body painter.  For every frame:

  1  the flat joints get depth: the near side of the body at z = 0, the centre line at W, the far side at 2W
     (W is half the body's width), so the figure is a solid 3D body, not two outlines;
  2  the figure is turned TURN degrees away from the viewer (near shoulder toward the enemy, back showing): an
     oblique turn that moves points back on the screen by z * sin(TURN) and leaves the near side where it was,
     so weapon tips, slash trails and every measured strike reach stay as calibrated;
  3  legs, feet, torso halves, belt, skirt / coat / robe, arms and pauldrons become tapered capsules following the
     same limb profiles and torso frame the 2D masks used, in each character's own material bands, and Kiln
     (examples/knight.kiln) renders them in one pass: depth, rounded lighting, colour ramps, inner lines;
  4  a second pass records which body layer every pixel belongs to, so the pixels go back into the painter's
     own layer order: arms still pass in front of or behind the head, weapon and shield as before;
  5  heads (each character's face and haircut), capes, hair tails, mantles, fur, scarves, fists, weapons, shields
     and effects stay the painter's pixel layers, moved by the same turn, and the house render law composes all.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
KILN = Path.home() / "projects" / "kiln_v2"
sys.path.insert(0, str(KILN))
import kiln                             # noqa: E402
import bt_core as core                  # noqa: E402
import bt_paint as pt                   # noqa: E402

TURN = math.radians(30)                 # away from the viewer
K = math.sin(TURN)
LIGHT_SHIFT = -0.5                      # half a ramp step down: the lightest tone only on the highlights
DEPTH_X = 0.2                           # points further forward are a little further away (the figure faces away)

BODY = ("leg_far", "leg_near", "knee", "skirt", "torso", "neck", "arm_far", "arm_near", "pauldron_far", "pauldron_near")
GROUPS = ("leg_far", "leg_near", "skirt", "torso", "arm_far", "arm_near")      # what Kiln draws, by layer
NEAR = ("weapon", "tassel", "fist_near", "fist_grip", "string")                # on the near side: not moved
FAR = ("fist_far", "offhand", "shield", "bow")                                 # on the far side: moved the most
SENTINEL = (1.0, 0.0, 1.0)

_mod = None
CUR = {"on": False, "spec": None, "J": None}


def mod():
    """examples/knight.kiln from kiln_v2, compiled once to a DLL cached next to kiln_v2's own (the JIT if it cannot be built)"""
    global _mod
    if _mod is None:
        import hashlib
        import os
        src = KILN / "examples" / "knight.kiln"
        h = hashlib.sha256()
        for f in [src, *sorted((KILN / "kiln").glob("*.py")), *sorted((KILN / "kiln" / "native").glob("*.c"))]:
            h.update(f.read_bytes())
        build = KILN / "cast" / ".build"
        dll = build / ("knight_%s.dll" % h.hexdigest()[:16])
        try:
            if not dll.exists():
                from kiln.kilnc import compile_library
                tmp = build / ("tmp_%d" % os.getpid())
                tmp.mkdir(parents=True, exist_ok=True)
                compile_library(src.read_text(encoding="utf-8"), str(tmp / dll.name), report=lambda *a, **k: None)
                for f in tmp.iterdir():
                    os.replace(f, build / f.name)
                tmp.rmdir()
            _mod = kiln.load_library(str(dll))
        except Exception as e:                                      # noqa: BLE001 - no C toolchain: the JIT still works
            print("kilnc build failed (%s); using the JIT" % e, file=sys.stderr)
            _mod = kiln.load(str(src))
    return _mod


# ------------------------------------------------------------------------------------------------ materials
class Mats:
    """material name -> ramp row (5 shades, dark to light, from the painter's 4-step ramps)"""

    def __init__(self):
        self.rows, self.idx = [], {}

    def __call__(self, name):
        if name not in self.idx:
            m = pt.M[name]                          # light .. dark
            self.idx[name] = len(self.rows)
            self.rows.append([m[3], m[2], m[1], m[1], m[0]])
        return self.idx[name]

    def ramps(self):
        return np.array(self.rows, np.float32) / 255.0


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def band(bands, f):
    """[(upto, material)] along a limb -> the material at fraction f"""
    for upto, name in bands:
        if f <= upto + 1e-6:
            return name
    return bands[-1][1]


# ------------------------------------------------------------------------------------------------ the 3D body
def segments(spec, J, mats):
    """capsules in canvas pixels: (p0, p1, r0, r1, mat, mat2, pat, round, group, shade, lateral)"""
    B = J["B"]
    W = B["chest"] * 0.55
    T = J["torso_pt"]
    H = B["torso"]
    female = J.get("female")
    out = []

    def cap(p0, p1, r0, r1, mat, group, lat, mat2=None, pat=0, rnd=1.0, shade=0.0):
        k, d = (1.0, 0.0) if group.startswith("leg") else (0.94, 0.2)
        out.append((p0, p1, max(r0 * k - d, 0.6), max(r1 * k - d, 0.6), mats(mat), mats(mat2 or mat), pat, rnd,
                    GROUPS.index(group), shade + LIGHT_SHIFT, lat))

    def chain(pts, rad, bands, group, lat, shade):
        acc = [0.0]
        for a, b in zip(pts, pts[1:]):
            acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        total = acc[-1] or 1.0
        for i in range(len(pts) - 1):
            f = (acc[i] + acc[i + 1]) / 2 / total
            cap(pts[i], pts[i + 1], rad[i], rad[i + 1], band(bands, f), group, lat, shade=shade)

    # legs and feet
    for key, group, lat, shade in (("lf", "leg_far", 0.55, -0.7), ("ln", "leg_near", -0.55, 0.0)):
        pts, rad = core.limb_profile(J[key], B["leg_r"], "leg")
        chain(pts, rad, spec["legs"], group, lat, shade)
        hip, knee, ankle = J[key]
        tilt = max(-55.0, min(55.0, (core.ang_of(knee, ankle) - 90.0) * 0.55))
        n = B["foot"] + core.BUILDS[core.BUILD].get("foot_len", 0.0)
        c, s = core.vec(tilt)
        rf = B["leg_r"][2]
        sole = 2.15                                                   # the 2D foot's sole, below the ankle
        heel = (ankle[0] - 0.4, ankle[1] + sole - rf * 1.05)
        toe = (ankle[0] + n * c, ankle[1] + n * s + sole - rf * 0.75)
        cap(heel, toe, rf * 1.05, rf * 0.75, spec["legs"][-1][1], group, lat, shade=shade)

    # torso: a near and a far half along the torso frame; side thickness from the same profile as the 2D mask
    c, w, h = B["chest"] / 2.0, B["waist"] / 2.0, B["hips"] / 2.0
    chest = c + (0.7 + B.get("bust", 0.0) * 0.5 if female else 0.4)
    waist = w - (0.5 if female else 0.2) - B.get("pinch", 0.0) * 0.5
    prof = [(0.0, h * 0.68), (H * 0.34, waist), (H - 3.9, chest), (H - 0.8, c * 0.62)]
    for lat, shade in ((0.45, -0.5), (-0.45, 0.0)):
        for (a0, r0), (a1, r1) in zip(prof, prof[1:]):
            cap(T(a0, 0.0), T(a1, 0.0), r0, r1, spec["torso"], "torso", lat, shade=shade)
    sh_n, sh_f = J["an"][0], J["af"][0]
    cap(sh_n, sh_f, B["arm_r"][0] * 1.15, B["arm_r"][0] * 1.15, spec["torso"], "torso", 0.0)           # shoulder line
    cap(T(H * 0.22, 0.0), T(H * 0.34, 0.0), waist + 0.6, waist + 0.6, spec["belt"], "torso", -0.3)      # belt, near side
    cap(J["neck"], T(H - 0.2, 0.0), 1.4, 1.6, spec["skin"], "torso", 0.0)

    # skirt / coat / robe: three strips hanging from the hips (front, middle, back) along the thighs, flaring
    # with the stride; the hem is the accent at the lower end
    kind, mat = spec["skirt"]
    reach = {"tunic": 0.45, "coat": 0.98, "robe": 1.92}.get(kind, 0.5)
    fwd = core.sub(T(0.0, 1.0), T(0.0, 0.0))
    sgn = 1.0 if fwd[0] >= 0 else -1.0                                # +b points to the chest side when sgn > 0
    ends = []
    for key in ("ln", "lf"):
        hip, knee, ankle = J[key]
        ends.append(lerp(hip, knee, reach) if reach <= 1.0 else lerp(knee, ankle, reach - 1.0))
    front_end, back_end = sorted(ends, key=lambda p: p[0])[::-1]
    flare = {"tunic": 1.2, "coat": 1.8, "robe": 2.6}.get(kind, 1.2)
    rs = max(2.0, h * 0.42)
    sides = (-1.0, 0.0, 1.0) if kind == "tunic" else (-1.0, -0.5, 0.0, 0.5, 1.0)    # long cloth stays one piece
    grow = {"tunic": 0.35, "coat": 0.7, "robe": 1.0}.get(kind, 0.35)
    for side in sides:
        top = T(H * 0.24, sgn * side * h * 0.55)
        t = (side + 1.0) / 2.0                                         # 0 back .. 1 front
        end = (back_end[0] + (front_end[0] - back_end[0]) * t, back_end[1] + (front_end[1] - back_end[1]) * t)
        r1 = rs + flare * grow
        end = (end[0] + side * flare, end[1] - r1 * 0.6)
        for lat in (0.3, -0.3):
            cap(top, end, rs, r1, mat, "skirt", lat, mat2=spec.get("hem", mat), pat=2,
                shade=-0.2 * (1 - t) - (0.4 if lat > 0 else 0.0))

    # arms and pauldrons
    for key, group, lat, shade in (("af", "arm_far", 1.0, -0.7), ("an", "arm_near", -1.0, 0.0)):
        pts, rad = core.limb_profile(J[key], B["arm_r"], "arm")
        chain(pts, rad, spec["arms"], group, lat, shade)
        if spec.get("pauldron"):
            pm, size = spec["pauldron"]
            p = core.add(J[key][0], (0.3, -0.5))
            cap(p, core.add(p, (0.6, 0.9)), size * 1.25, size * 1.1, pm, group, lat - 0.1,
                mat2=spec.get("pauldron_trim", spec.get("trim")), pat=1, shade=shade)
    return out, W


def project(segs, W, pelvis):
    """canvas joints + lateral position -> knight.kiln rows (screen x, y, depth)"""
    rows = []
    for p0, p1, r0, r1, m, m2, pat, rnd, g, shade, lat in segs:
        z = W + lat * W
        ends = []
        for x, y in (p0, p1):
            ends += [x - z * K, y, z + DEPTH_X * (x - pelvis[0])]
        rows.append(ends + [r0, r1, m, m2, pat, rnd, g, shade])
    return np.array(rows, np.float32)


def kiln_body(spec, J):
    """{layer name: {(x, y): rgb}} for the body, drawn by Kiln"""
    mats = Mats()
    segs, W = segments(spec, J, mats)
    rows = project(segs, W, J["pelvis"])
    pad = 3
    x0 = int(math.floor(min(rows[:, [0, 3]].min() - rows[:, 6:8].max(), 1e9))) - pad
    y0 = int(math.floor(rows[:, [1, 4]].min() - rows[:, 6:8].max())) - pad
    x1 = int(math.ceil(rows[:, [0, 3]].max() + rows[:, 6:8].max())) + pad
    y1 = int(math.ceil(rows[:, [1, 4]].max() + rows[:, 6:8].max())) + pad
    local = rows.copy()
    local[:, [0, 3]] -= x0
    local[:, [1, 4]] -= y0
    seg = np.ascontiguousarray(local[None])
    ramps = mats.ramps()
    Hh, Ww = y1 - y0, x1 - x0
    img = mod().knight(seg, ramps, np.array(SENTINEL, np.float32), 0.0, Hh, Ww)[0]
    # second pass: every material replaced by its pixel's group, read back from the colour
    gseg = seg.copy()
    gseg[0, :, 8] = gseg[0, :, 12]
    gseg[0, :, 9] = gseg[0, :, 12]
    gramp = np.zeros((len(GROUPS), 5, 3), np.float32)
    for i in range(len(GROUPS)):
        gramp[i] = (i + 1) / 16.0
    gid = mod().knight(gseg, gramp, np.array(SENTINEL, np.float32), 0.0, Hh, Ww)[0]
    out = {g: {} for g in GROUPS}
    on = img[..., 3] > 0.5
    ys, xs = np.nonzero(on)
    for y, x in zip(ys, xs):
        c = img[y, x, :3]
        if abs(c[0] - 1) < 1e-3 and c[1] < 1e-3 and abs(c[2] - 1) < 1e-3:
            continue                                                     # Kiln's own outline: the render law draws ours
        g = int(round(gid[y, x, 0] * 16.0)) - 1
        if 0 <= g < len(GROUPS) and y + y0 < core.GROUND:              # nothing goes through the floor
            out[GROUPS[g]][(int(x + x0), int(y + y0))] = tuple(int(round(v * 255)) for v in c)
    return out, W


# ------------------------------------------------------------------------------------------------ the hooks
_render, _limb_masks, _compose = pt.render, core.limb_masks, pt.LAW.compose


def shifted(px, dx):
    d = int(round(dx))
    return {(x + d, y): c for (x, y), c in px.items()} if d else px


def render(spec, pose, phase=0.0, speed=0.0, opts=None):
    CUR.update(on=True, spec=pt.sized(spec), J=None)
    try:
        return _render(spec, pose, phase, speed, opts)
    finally:
        CUR["on"] = False


def limb_masks(J):
    if CUR["on"]:
        CUR["J"] = J
    return _limb_masks(J)


MODE = "capsule"                 # capsule: Kiln draws the body | turn: the painter's layers, turned | light: turned + Kiln light
_REV = None


def reverse():
    """painter colour -> (material, tone 0 light .. 3 dark)"""
    global _REV
    if _REV is None:
        _REV = {}
        for name, ramp in pt.M.items():
            for i, c in enumerate(ramp[:4]):
                _REV.setdefault(tuple(c), (name, i))
    return _REV


def kiln_levels(spec, J):
    """{(x, y): light level 0..4} over the capsule body, no inner lines"""
    mats = Mats()
    segs, W = segments(spec, J, mats)
    rows = project(segs, W, J["pelvis"])
    rows[:, 8:10] = 0
    rows[:, 10] = 0
    rows[:, 12] = 0
    pad = 3
    rmax = rows[:, 6:8].max()
    x0 = int(math.floor(rows[:, [0, 3]].min() - rmax)) - pad
    y0 = int(math.floor(rows[:, [1, 4]].min() - rmax)) - pad
    x1 = int(math.ceil(rows[:, [0, 3]].max() + rmax)) + pad
    y1 = int(math.ceil(rows[:, [1, 4]].max() + rmax)) + pad
    rows[:, [0, 3]] -= x0
    rows[:, [1, 4]] -= y0
    ramp = np.zeros((1, 5, 3), np.float32)
    for k in range(5):
        ramp[0, k] = (k + 1) / 8.0
    img = mod().knight(np.ascontiguousarray(rows[None]), ramp, np.array(SENTINEL, np.float32), 0.0, y1 - y0, x1 - x0)[0]
    out = {}
    ys, xs = np.nonzero(img[..., 3] > 0.5)
    for y, x in zip(ys, xs):
        if img[y, x, 1] < 1e-3:                                    # the sentinel outline
            continue
        out[(int(x + x0), int(y + y0))] = int(round(img[y, x, 0] * 8.0)) - 1
    return out, W


FAR_ALL = tuple(n for n in FAR if n != "shield") + ("leg_far", "arm_far", "pauldron_far")   # a shield stays clear of the face
NEAR_ALL = NEAR + ("leg_near", "knee", "arm_near", "pauldron_near")
LIT = ("torso", "skirt", "arm_far", "arm_near", "leg_far", "leg_near", "knee", "pauldron_far", "pauldron_near", "mantle", "cape")
TONE = {4: 0, 3: 1, 2: 1, 1: 2, 0: 2}                              # Kiln level -> painter tone; tone 3 stays the painter's


def retone(px, levels, dx):
    rev = reverse()
    new = {}
    for q, c in px.items():
        hit = rev.get(tuple(c)) if isinstance(c, tuple) else None
        lv = levels.get((q[0] - int(round(dx)), q[1]))                # levels are in turned coordinates already
        if hit and lv is not None and hit[1] < 3:
            new[q] = (hit[0], TONE[max(0, min(4, lv))])
        else:
            new[q] = None
    out = {}
    for q, c in px.items():                                        # a tone that none of its neighbours share joins theirs
        v = new[q]
        if v is None:
            out[q] = c
            continue
        nb = [new.get((q[0] + dx_, q[1] + dy_)) for dx_, dy_ in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        nb = [n[1] for n in nb if n and n[0] == v[0]]
        tone = v[1] if (not nb or v[1] in nb) else max(set(nb), key=nb.count)
        out[q] = tuple(pt.M[v[0]][tone])
    return out


def compose(layers):
    if not CUR["on"] or CUR["J"] is None:
        return _compose(layers)
    spec, J = CUR["spec"], CUR["J"]
    if MODE == "capsule":
        body, W = kiln_body(spec, J)
        centre, far = -W * K, -2 * W * K
        out, placed = [], set()
        for name, px, ring in layers:
            if name in BODY:
                group = {"knee": "leg_near", "neck": "torso", "pauldron_far": "arm_far", "pauldron_near": "arm_near"}.get(name, name)
                if group not in placed:
                    placed.add(group)
                    out.append((group, body[group], True))
                continue
            dx = 0.0 if name in NEAR else far if name in FAR else centre
            out.append((name, shifted(px, dx), ring))
        for group in GROUPS:
            if group not in placed and body[group]:
                at = next((i for i, t in enumerate(out) if t[0] in ("torso", "head")), 0)
                out.insert(at, (group, body[group], True))
        return _compose(out)
    W = J["B"]["chest"] * 0.55
    centre, far = -W * K, -2 * W * K
    levels = kiln_levels(spec, J)[0] if MODE == "light" else None
    out = []
    for name, px, ring in layers:
        dx = 0.0 if name in NEAR_ALL else far if name in FAR_ALL else centre
        px = shifted(px, dx)
        if levels is not None and name in LIT:
            px = retone(px, levels, 0.0)
        out.append((name, px, ring))
    return _compose(out)


def set_turn(deg):
    global TURN, K
    TURN = math.radians(deg)
    K = math.sin(TURN)


def install():
    pt.render = render
    core.limb_masks = limb_masks
    pt.LAW.compose = compose


def main(argv):
    install()
    import rig_template
    root = HERE.parent / "graphics" / "new_character"
    out = argv[0] if argv else str(root / "cast_v27")
    rig_template.main(["cast", out] + argv[1:])


if __name__ == "__main__":
    main(sys.argv[1:])
