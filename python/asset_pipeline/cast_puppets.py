#!/usr/bin/env python3
"""cast_puppets.py - one puppet per character, each with its own skeleton and part set (derived from fe_battle_anatomy_spec.json).

This file only DEFINES the puppets and draws flat schematic previews (rest pose + one signature key) to check silhouettes.
It does not run the builder pipeline (no SDXL bases, no cast_attack renders).

Conventions: 64 x 64 cell, ground at y = 58, figure faces right. Angles are screen degrees (0 = right, 90 = down).
"near" limbs sit on the REAR side of the silhouette (the viewer-side arm carries a shield, a cloak edge or the draw hand);
"far" limbs reach toward the target (the weapon hand for lance, staff and bow). Each part is drawn in its material colour
with a 1-px outline in that material's own dark tone (FE rule), in layer order: back < far < body < near < front.

Usage: python cast_puppets.py <out_dir>   -> puppets_sheet.png (rest + key per character, element boxes, metrics vs FE)
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

GROUND = 58.0
K = 4                       # supersampling for clean shapes
LAYERS = ("back", "far", "body", "near", "front")
TIER = {"back": "background - behind the whole body",
        "far": "midground, far side - behind the torso (far limbs, the far-hand weapon)",
        "body": "midground - the torso, head and near leg; everything else stacks on this",
        "near": "foreground - near arm and what it carries, overlapping the torso",
        "front": "foreground, top - drawn over everything"}

# what each part does in the stack (keyed by "element:material"); the overlap lists are measured from pixels in stacking_table()
NOTES = {
    "brisa": {
        "front_leg:legs": "far leg, behind the torso and the near leg", "front_leg:boot": "far greave and foot, behind the near leg",
        "front_arm:armour": "far (spear) arm: upper arm hidden behind the torso, forearm shows past the body edge; far pauldron peeks over the far shoulder",
        "weapon:wood": "spear shaft in the far hand: beside the body, tip above the head; the far fist is drawn after it so it wraps the shaft",
        "weapon:metal": "spear head, top of the far-side stack", "front_arm:skin": "far fist, over the spear shaft",
        "rear_leg:legs": "near leg: midground, in front of the far leg", "rear_leg:boot": "near greave and foot",
        "torso:armour": "breastplate: the core that everything stacks on", "torso:cloth": "tabard: hangs from the belt over the hips and the top of both legs",
        "torso:belt": "belt over the breastplate and tabard seam", "head:skin": "face over the breastplate collar", "head:hair": "hair over the back edge of the face",
        "rear_arm:armour": "near (shield) arm and the near pauldron: foreground, the widest point of the shoulders",
        "shield:shield": "kite shield on the near forearm: foreground, covers the rear half of the torso and the top of the near leg",
        "shield:trim": "emblem stripe on the shield face, top of the stack"},
    "soraya": {
        "head:hair": "long hair: back piece in the background behind the shoulders; the front fringe sits over the face",
        "weapon:wood": "staff in the far hand: midground far side, beside the body", "weapon:gold": "staff cap",
        "weapon:glow": "orb above the head (or behind it when tilted back)",
        "front_arm:cloth": "far sleeve: behind the torso at the shoulder, bell cuff over the staff", "front_arm:skin": "far hand wrapping the staff",
        "robe:cloth": "robe: one mass from waist to ground that replaces both legs; the bodice and belt sit on its waistline",
        "robe:boot": "toe peeking out under the hem, over the robe", "robe:trim": "gold trim panel down the robe front",
        "torso:cloth": "bodice over the robe waistline", "torso:belt": "sash over the bodice and robe seam", "head:skin": "face over the collar",
        "rear_arm:cloth": "near (casting) arm: foreground, the bell sleeve crosses in front of the bodice", "rear_arm:skin": "casting palm, top of its stack"},
    "tobias": {
        "cape:scarf": "scarf: the tail trails in the background behind the head; the knot sits over the throat",
        "front_leg:legs": "far leg, behind the torso", "front_leg:boot": "far boot",
        "front_arm:cloth": "far (dagger) arm: behind the torso at the shoulder", "weapon:metal": "dagger blade (reverse grip), drawn before the fist",
        "weapon:gold": "dagger guard", "front_arm:skin": "far fist over the dagger grip",
        "rear_leg:legs": "near leg: midground, straddled back", "rear_leg:boot": "near boot",
        "torso:cloth": "two-piece hunched jerkin (lower and upper spine)", "torso:belt": "belt over the lower jerkin",
        "head:skin": "face over the collar", "head:hair": "hair over the back edge of the face",
        "cape:cloak": "cloak flap: foreground, hangs over the rear hip and the top of the near leg",
        "rear_arm:cloak": "near upper arm in the cloak colour so it merges with the flap", "rear_arm:cloth": "near forearm", "rear_arm:skin": "near hand"},
    "pip": {
        "cape:leather": "quiver: background, behind the rear shoulder", "cape:fletch": "fletchings poking above the quiver mouth",
        "head:cloth": "hood folded behind the head, background", "front_leg:legs": "far leg, behind the torso", "front_leg:boot": "far boot",
        "front_arm:cloth": "far (bow) arm: behind the torso at the shoulder", "front_arm:leather": "far bracer",
        "rear_leg:legs": "near leg", "rear_leg:boot": "near boot", "torso:cloth": "tunic to mid-thigh", "torso:leather": "vest over the tunic",
        "torso:belt": "belt over tunic and vest", "head:skin": "face", "head:hair": "hair over the back edge of the face",
        "rear_arm:cloth": "near (draw) arm: foreground over the tunic", "rear_arm:leather": "near bracer", "rear_arm:skin": "draw hand",
        "weapon:string": "bow string: top of the stack, crosses over the body when drawn",
        "weapon:wood": "bow limbs (and the drawn arrow): top of the stack, in front of the whole body",
        "weapon:leather": "bow grip wrap", "weapon:metal": "arrow head", "front_arm:skin": "bow hand drawn last so the fist wraps the grip"},
}
SPEC = Path(__file__).resolve().parents[1] / "graphics" / "house_style" / "references" / "fe_battle_anatomy_spec.json"


# ------------------------------------------------------------------------------------------------ geometry helpers
def v(a, l):
    r = math.radians(a)
    return (math.cos(r) * l, math.sin(r) * l)


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def frame(p, ang):
    """Local frame on a bone: t along the bone, n to its right-hand side (for a bone pointing up, +n = toward the target)."""
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return lambda t, n: (p[0] + ux * t - uy * n, p[1] + uy * t + ux * n)


def limb(root, a1, l1, a2, l2):
    e = add(root, v(a1, l1))
    return e, add(e, v(a2, l2))


@dataclass
class Part:
    layer: str
    elem: str                    # element class for the analysis boxes: head, torso, front_arm, rear_arm, front_leg, rear_leg, weapon, shield, robe, cape
    mat: str                     # material key into the puppet palette
    kind: str                    # tube | poly | ellipse | chain | line
    geo: tuple


@dataclass
class Puppet:
    name: str
    cls: str
    palette: dict
    rest: dict
    key: dict
    notes: list = field(default_factory=list)

    def build(self, pose):       # overridden per character
        raise NotImplementedError


# ------------------------------------------------------------------------------------------------ rasteriser
def _mask(part):
    m = Image.new("L", (64 * K, 64 * K), 0)
    d = ImageDraw.Draw(m)
    S = lambda p: (p[0] * K, p[1] * K)
    g = part.geo
    if part.kind == "tube":                         # (a, b, w0, w1)
        a, b, w0, w1 = g
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        nx, ny = -math.sin(ang), math.cos(ang)
        pts = [(a[0] + nx * w0 / 2, a[1] + ny * w0 / 2), (b[0] + nx * w1 / 2, b[1] + ny * w1 / 2),
               (b[0] - nx * w1 / 2, b[1] - ny * w1 / 2), (a[0] - nx * w0 / 2, a[1] - ny * w0 / 2)]
        d.polygon([S(p) for p in pts], fill=255)
        for c, w in ((a, w0), (b, w1)):
            d.ellipse([(c[0] - w / 2) * K, (c[1] - w / 2) * K, (c[0] + w / 2) * K, (c[1] + w / 2) * K], fill=255)
    elif part.kind == "poly":
        d.polygon([S(p) for p in g], fill=255)
    elif part.kind == "ellipse":                    # (centre, rx, ry)
        c, rx, ry = g
        d.ellipse([(c[0] - rx) * K, (c[1] - ry) * K, (c[0] + rx) * K, (c[1] + ry) * K], fill=255)
    elif part.kind == "chain":                      # (points, w0, w1): union of tapered tubes, returned directly
        pts, w0, w1 = g
        n = len(pts) - 1
        acc = np.zeros((64, 64), bool)
        for i in range(n):
            wa, wb = w0 + (w1 - w0) * i / n, w0 + (w1 - w0) * (i + 1) / n
            acc |= _mask(Part(part.layer, part.elem, part.mat, "tube", (pts[i], pts[i + 1], wa, wb)))
        return acc
    elif part.kind == "line":                       # (a, b) one cell wide
        a, b = g
        d.line([S(a), S(b)], fill=255, width=K)
    arr = np.asarray(m).reshape(64, K, 64, K).mean(axis=(1, 3)) / 255.0
    return arr >= (0.35 if part.kind == "line" else 0.5)


def render(pup, pose):
    parts = pup.build(pose)
    out = np.zeros((64, 64, 4), np.uint8)
    owner = np.full((64, 64), "", dtype=object)
    for layer in LAYERS:
        for p in [q for q in parts if q.layer == layer]:
            m = _mask(p)
            if not m.any():
                continue
            col = np.array(pup.palette[p.mat])
            dark = (col * 0.52).astype(np.uint8)
            if p.kind == "line":
                out[m, :3] = col; out[m, 3] = 255; owner[m] = p.elem
                continue
            ring = ndi.binary_dilation(m, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) & ~m
            inner = m & ~ndi.binary_erosion(m, np.ones((3, 3)), border_value=0)
            out[m, :3] = col
            out[m, 3] = 255
            hi = m & np.roll(~m, 1, axis=0)                          # top edge catches light: one lighter row
            out[hi & ~inner, :3] = np.minimum(255, col * 1.18 + 10).astype(np.uint8)
            out[inner, :3] = dark                                     # outline in the material's own dark tone, inside the shape
            owner[m] = p.elem
    # flat ground shadow under the footprint
    al = out[..., 3] > 0
    cols = np.nonzero(al[50:59].any(0))[0]
    if len(cols):
        sh = np.zeros((64, 64), bool)
        cx, hw = (cols.min() + cols.max()) / 2, (cols.max() - cols.min()) / 2 + 2
        yy, xx = np.mgrid[0:64, 0:64]
        sh = (((xx - cx) / hw) ** 2 + ((yy - 58.5) / 1.6) ** 2 <= 1) & ~al
        out[sh, :3] = (40, 34, 48); out[sh, 3] = 255; owner[sh] = "shadow"
    return out, owner


def stacking_table(pup, pose):
    """Parts in draw order (back to front) with depth tier, note, and which earlier parts each one covers (measured in pixels)."""
    parts = pup.build(pose)
    order = [p for layer in LAYERS for p in parts if p.layer == layer]
    owner = np.full((64, 64), -1, int)
    names, seen, rows = [], {}, []
    for i, p in enumerate(order):
        key = f"{p.elem}:{p.mat}"
        seen[key] = seen.get(key, 0) + 1
        nm = key if seen[key] == 1 else f"{key}#{seen[key]}"
        names.append(nm)
        m = _mask(p)
        covered = sorted({names[j] for j in owner[m] if j >= 0})
        owner[m] = i
        rows.append(dict(order=i + 1, part=nm, tier=p.layer, depth=TIER[p.layer], note=NOTES.get(pup.name, {}).get(key, ""), overlaps=covered, px=int(m.sum())))
    for i, r in enumerate(rows):
        r["visible_px"] = int((owner == i).sum())
        r["covered_by"] = sorted({rows[j]["part"] for j in range(i + 1, len(rows)) if r["part"] in rows[j]["overlaps"]})
    return rows


# ------------------------------------------------------------------------------------------------ BRISA: shield knight (sentinel / halberdier family)
class Brisa(Puppet):
    """Short, armoured, upright. Kite shield on the near arm covers the rear half of the body; the spear stands VERTICAL in the far hand
    at rest (tip above the head) and drops LEVEL to thrust from behind the shield. Pauldrons and a hanging tabard widen the torso."""
    B = dict(thigh=8.0, shin=8.0, torso=15.0, neck=2.0, head_r=6.2, sh_w=14.0, hip_w=8.0, uarm=7.0, farm=7.0, spear=46.0, grip=16.0)

    def build(self, P):
        B = self.B
        hip = P["root"]
        top = add(hip, v(-90 + P["lean"], B["torso"]))
        tf = frame(hip, -90 + P["lean"])
        neck = add(top, v(-90 + P["lean"] * 0.5, B["neck"]))
        head = add(neck, v(-90 + P["lean"] * 0.3 + P.get("head", 0), B["head_r"]))
        shn, shf = tf(B["torso"] - 1.5, -B["sh_w"] / 2 + 1), tf(B["torso"] - 1.5, B["sh_w"] / 2 - 1)
        hpn, hpf = tf(0, -B["hip_w"] / 2 + 1), tf(0, B["hip_w"] / 2 - 1)
        kn_n, an_n = limb(hpn, *P["ln"][:1], B["thigh"], P["ln"][1], B["shin"])
        kn_f, an_f = limb(hpf, P["lf"][0], B["thigh"], P["lf"][1], B["shin"])
        el_n, hd_n = limb(shn, P["sn"][0], B["uarm"], P["sn"][1], B["farm"])
        el_f, hd_f = limb(shf, P["sf"][0], B["uarm"], P["sf"][1], B["farm"])
        sa = P["spear"]
        butt = add(hd_f, v(sa, -P.get("grip", B["grip"])))
        tip = add(butt, v(sa, B["spear"]))
        sp = frame(butt, sa)
        shc = add(hd_n, (-3.5, -1.0))                                          # shield rides the REAR half of the body
        kf = frame(shc, -90 + P["lean"] * 0.4)
        parts = [
            # far side (behind the body)
            Part("far", "front_leg", "legs", "tube", (hpf, kn_f, 5.6, 5.0)), Part("far", "front_leg", "boot", "tube", (kn_f, an_f, 5.0, 4.6)),
            Part("far", "front_leg", "boot", "poly", [add(an_f, (-2, -1)), add(an_f, (4, -1)), add(an_f, (4, 1.5)), add(an_f, (-2, 1.5))]),
            Part("far", "front_arm", "armour", "tube", (shf, el_f, 4.8, 4.4)), Part("far", "front_arm", "armour", "tube", (el_f, hd_f, 4.4, 4.0)),
            Part("far", "weapon", "wood", "tube", (butt, sp(B["spear"] - 8, 0), 1.6, 1.6)),
            Part("far", "weapon", "metal", "poly", [sp(B["spear"] - 8, -1.8), sp(B["spear"] - 4, -2.3), sp(B["spear"], 0), sp(B["spear"] - 4, 2.3), sp(B["spear"] - 8, 1.8)]),
            Part("far", "front_arm", "skin", "ellipse", (hd_f, 2.0, 2.0)),
            Part("far", "front_arm", "armour", "ellipse", (shf, 3.6, 3.2)),                      # far pauldron
            # body
            Part("body", "rear_leg", "legs", "tube", (hpn, kn_n, 5.8, 5.2)), Part("body", "rear_leg", "boot", "tube", (kn_n, an_n, 5.2, 4.8)),
            Part("body", "rear_leg", "boot", "poly", [add(an_n, (-2, -1)), add(an_n, (4, -1)), add(an_n, (4, 1.5)), add(an_n, (-2, 1.5))]),
            Part("body", "torso", "armour", "poly", [tf(-1, -5.5), tf(B["torso"], -7.5), tf(B["torso"] + 1, 7.0), tf(-1, 5.0)]),
            Part("body", "torso", "cloth", "poly", [tf(3, -3.2), tf(3, 3.6), tf(-9, 3.0), tf(-9, -2.6)]),                  # tabard hanging below the belt
            Part("body", "torso", "belt", "poly", [tf(1.2, -5.6), tf(1.2, 5.2), tf(-0.6, 5.2), tf(-0.6, -5.6)]),
            Part("body", "head", "skin", "ellipse", (head, B["head_r"] - 0.6, B["head_r"])),
            Part("body", "head", "hair", "poly", [add(head, (-6.4, -1)), add(head, (-4, -6.6)), add(head, (3, -6.8)), add(head, (5.6, -3)), add(head, (1, -2.6)),
                                                  add(head, (-1.5, 1)), add(head, (-5.4, 5.6)), add(head, (-6.8, 3))]),
            # near side (in front of the body)
            Part("near", "rear_arm", "armour", "tube", (shn, el_n, 4.8, 4.4)), Part("near", "rear_arm", "armour", "tube", (el_n, hd_n, 4.4, 4.0)),
            Part("near", "rear_arm", "armour", "ellipse", (shn, 4.2, 3.6)),                      # near pauldron, the widest point
            Part("near", "shield", "shield", "poly", [kf(8, -5.4), kf(10, 0), kf(8, 5.4), kf(-3, 5.2), kf(-11, 0), kf(-3, -5.2)]),
            Part("near", "shield", "trim", "poly", [kf(6.5, -1.0), kf(8.5, 0), kf(6.5, 1.0), kf(-8.5, 0.8), kf(-8.5, -0.8)]),
        ]
        return parts


# ------------------------------------------------------------------------------------------------ SORAYA: robed caster (cleric / mage family)
class Soraya(Puppet):
    """Tallest of the four and the only one with NO legs: the robe is one trapezoid from the waist to the ground that sways as a mass,
    with the toes peeking out. Bell sleeves widen at the wrist. The staff stands vertical in the far hand with the orb above the head;
    the near hand is free and casts (crossing in front of the body), so the magic happens on the open palm."""
    B = dict(torso=15.0, neck=2.0, head_r=6.4, sh_w=11.0, uarm=8.0, farm=9.0, staff=46.0, grip=24.0, hem_w=26.0, waist_w=11.0)

    def build(self, P):
        B = self.B
        hip = P["root"]
        tf = frame(hip, -90 + P["lean"])
        top = tf(B["torso"], 0)
        neck = add(top, v(-90 + P["lean"] * 0.5, B["neck"]))
        head = add(neck, v(-90 + P["lean"] * 0.3, B["head_r"]))
        shn, shf = tf(B["torso"] - 1.5, -B["sh_w"] / 2 + 1), tf(B["torso"] - 1.5, B["sh_w"] / 2 - 1)
        el_n, hd_n = limb(shn, P["sn"][0], B["uarm"], P["sn"][1], B["farm"])
        el_f, hd_f = limb(shf, P["sf"][0], B["uarm"], P["sf"][1], B["farm"])
        sw = P.get("sway", 0.0)                                                 # hem shift (+ = trails toward the target)
        hx = hip[0]
        hem_back, hem_front = (hx - B["hem_w"] * 0.55 + sw, GROUND - 0.5), (hx + B["hem_w"] * 0.45 + sw, GROUND - 0.5)
        sa = P["staff"]
        butt = add(hd_f, v(sa, -P.get("grip", B["grip"])))
        st = frame(butt, sa)
        orb = st(B["staff"], 0)

        def sleeve(sh, el, hd, layer, elem):
            ang = math.atan2(hd[1] - el[1], hd[0] - el[0])
            n = (-math.sin(ang), math.cos(ang))
            bell = [add(el, (n[0] * 2.4, n[1] * 2.4)), add(hd, (n[0] * 3.8 - math.cos(ang) * 1.2, n[1] * 3.8 - math.sin(ang) * 1.2)),
                    add(hd, (-n[0] * 3.8 - math.cos(ang) * 1.2, -n[1] * 3.8 - math.sin(ang) * 1.2)), add(el, (-n[0] * 2.4, -n[1] * 2.4))]
            return [Part(layer, elem, "cloth", "tube", (sh, el, 4.6, 4.4)), Part(layer, elem, "cloth", "poly", bell),
                    Part(layer, elem, "skin", "ellipse", (add(hd, v(math.degrees(ang), 1.6)), 1.9, 1.9))]

        parts = [
            Part("back", "head", "hair", "poly", [add(head, (-4, -4)), add(head, (-9.5, 6)), add(head, (-8, 14)), add(head, (-3, 12)), add(head, (0, 2))]),   # long hair behind
            Part("far", "weapon", "wood", "tube", (butt, st(B["staff"] - 3, 0), 1.6, 1.6)),
            Part("far", "weapon", "gold", "tube", (st(B["staff"] - 5, 0), st(B["staff"] - 2.5, 0), 3.2, 3.2)),
            Part("far", "weapon", "glow", "ellipse", (orb, 3.4, 3.4)),
            *sleeve(shf, el_f, hd_f, "far", "front_arm"),
            Part("body", "robe", "cloth", "poly", [tf(1.5, -B["waist_w"] / 2), tf(1.5, B["waist_w"] / 2), hem_front, hem_back]),
            Part("body", "robe", "boot", "poly", [(hem_front[0] - 7, GROUND - 1.5), (hem_front[0] - 1, GROUND - 1.5), (hem_front[0] - 1, GROUND + 0.4), (hem_front[0] - 7, GROUND + 0.4)]),
            Part("body", "robe", "trim", "poly", [tf(1.5, 1.0), tf(1.5, 2.6), (hem_front[0] - 8.5 + sw * 0.3, GROUND - 0.6), (hem_front[0] - 11 + sw * 0.3, GROUND - 0.6)]),
            Part("body", "torso", "cloth", "poly", [tf(0, -B["waist_w"] / 2), tf(B["torso"], -B["sh_w"] / 2 - 0.5), tf(B["torso"] + 1, B["sh_w"] / 2 + 0.5), tf(0, B["waist_w"] / 2)]),
            Part("body", "torso", "belt", "poly", [tf(2.6, -B["waist_w"] / 2 - 0.4), tf(2.6, B["waist_w"] / 2 + 0.4), tf(0.4, B["waist_w"] / 2 + 0.4), tf(0.4, -B["waist_w"] / 2 - 0.4)]),
            Part("body", "head", "skin", "ellipse", (head, B["head_r"] - 0.8, B["head_r"])),
            Part("body", "head", "hair", "poly", [add(head, (-6.4, 2)), add(head, (-5, -6)), add(head, (2, -7.2)), add(head, (6, -3.6)), add(head, (1.5, -3.2)), add(head, (-2, 1.5))]),
            *sleeve(shn, el_n, hd_n, "near", "rear_arm"),
        ]
        return parts


# ------------------------------------------------------------------------------------------------ TOBIAS: cloaked rogue (thief family)
class Tobias(Puppet):
    """Wiry and low with a TWO-PIECE spine that curls into a hunch, long legs in a wide straddle, a scarf that trails behind as a chain,
    and a short cloak flap on the rear hip. The dagger sits in the far hand forward and low in a reverse grip (blade down from the fist);
    the near arm stays back, covered by the cloak."""
    B = dict(spine_lo=7.0, spine_hi=7.0, neck=1.6, head_r=6.0, sh_w=10.0, hip_w=7.0, thigh=10.5, shin=10.5, uarm=8.0, farm=8.5, dagger=9.0)

    def build(self, P):
        B = self.B
        hip = P["root"]
        mid = add(hip, v(-90 + P["lean_lo"], B["spine_lo"]))
        top = add(mid, v(-90 + P["lean_hi"], B["spine_hi"]))
        neck = add(top, v(-90 + P["lean_hi"] * 0.7, B["neck"]))
        head = add(neck, v(-90 + P["lean_hi"] * 0.35 + P.get("head", 0), B["head_r"]))
        tlo, thi = frame(hip, -90 + P["lean_lo"]), frame(mid, -90 + P["lean_hi"])
        shn, shf = thi(B["spine_hi"] - 1.2, -B["sh_w"] / 2 + 1), thi(B["spine_hi"] - 1.2, B["sh_w"] / 2 - 1)
        hpn, hpf = tlo(0, -B["hip_w"] / 2 + 1), tlo(0, B["hip_w"] / 2 - 1)
        kn_n, an_n = limb(hpn, P["ln"][0], B["thigh"], P["ln"][1], B["shin"])
        kn_f, an_f = limb(hpf, P["lf"][0], B["thigh"], P["lf"][1], B["shin"])
        el_n, hd_n = limb(shn, P["sn"][0], B["uarm"], P["sn"][1], B["farm"])
        el_f, hd_f = limb(shf, P["sf"][0], B["uarm"], P["sf"][1], B["farm"])
        da = P["dagger"]
        df = frame(hd_f, da)
        scarf = [neck]
        for a in P["scarf"]:
            scarf.append(add(scarf[-1], v(a, 4.2)))
        parts = [
            Part("back", "cape", "scarf", "chain", (scarf, 3.2, 1.8)),
            Part("far", "front_leg", "legs", "tube", (hpf, kn_f, 4.6, 4.0)), Part("far", "front_leg", "legs", "tube", (kn_f, an_f, 4.0, 3.6)),
            Part("far", "front_leg", "boot", "poly", [add(an_f, (-2, -1.5)), add(an_f, (4.5, -0.5)), add(an_f, (4.5, 1.5)), add(an_f, (-2, 1.5))]),
            Part("far", "front_arm", "cloth", "tube", (shf, el_f, 3.8, 3.4)), Part("far", "front_arm", "cloth", "tube", (el_f, hd_f, 3.4, 3.0)),
            Part("far", "weapon", "metal", "poly", [df(0.5, -1.1), df(B["dagger"] - 2, -1.0), df(B["dagger"], 0), df(B["dagger"] - 2, 1.0), df(0.5, 1.1)]),
            Part("far", "weapon", "gold", "tube", (df(0.3, -2.2), df(0.3, 2.2), 1.2, 1.2)),
            Part("far", "front_arm", "skin", "ellipse", (hd_f, 1.8, 1.8)),
            Part("body", "rear_leg", "legs", "tube", (hpn, kn_n, 4.8, 4.2)), Part("body", "rear_leg", "legs", "tube", (kn_n, an_n, 4.2, 3.8)),
            Part("body", "rear_leg", "boot", "poly", [add(an_n, (-2, -1.5)), add(an_n, (4.5, -0.5)), add(an_n, (4.5, 1.5)), add(an_n, (-2, 1.5))]),
            Part("body", "torso", "cloth", "poly", [tlo(-1, -4.2), tlo(B["spine_lo"] + 0.5, -4.6), thi(B["spine_hi"], -5.4), thi(B["spine_hi"] + 0.5, 5.2),
                                                    thi(0, 5.0), tlo(-1, 4.0)]),
            Part("body", "torso", "belt", "poly", [tlo(1.6, -4.4), tlo(1.6, 4.2), tlo(0.0, 4.2), tlo(0.0, -4.4)]),
            Part("body", "head", "skin", "ellipse", (head, B["head_r"] - 0.7, B["head_r"])),
            Part("body", "head", "hair", "poly", [add(head, (-6, 1)), add(head, (-4.5, -6)), add(head, (2.5, -7)), add(head, (6.2, -3.2)), add(head, (2, -3)), add(head, (-2, 0.5))]),
            Part("body", "cape", "scarf", "ellipse", (add(neck, (0.6, 0.6)), 3.4, 2.4)),                 # scarf knot at the throat
            Part("near", "cape", "cloak", "poly", [thi(B["spine_hi"], -5.6), thi(B["spine_hi"] - 1, -8.5), tlo(-7, -9.5), tlo(-9, -3), tlo(-1, -2)]),  # cloak flap, rear hip
            Part("near", "rear_arm", "cloak", "tube", (shn, el_n, 4.0, 3.6)), Part("near", "rear_arm", "cloth", "tube", (el_n, hd_n, 3.4, 3.0)),
            Part("near", "rear_arm", "skin", "ellipse", (hd_n, 1.8, 1.8)),
        ]
        return parts


# ------------------------------------------------------------------------------------------------ PIP: young archer (sniper family)
class Pip(Puppet):
    """Smallest body with the biggest head; the BOW is the silhouette: taller than Pip, held upright in the far hand in FRONT of the body.
    A hood rides the back of the head and a quiver sits on the rear shoulder with fletchings above it. Narrow, still stance.
    Drawing raises the near elbow high behind the head (the string runs from the bow tips to that hand)."""
    B = dict(torso=11.0, neck=1.4, head_r=6.4, sh_w=9.0, hip_w=6.5, thigh=7.2, shin=7.2, uarm=6.2, farm=6.2, bow=44.0)

    def build(self, P):
        B = self.B
        hip = P["root"]
        tf = frame(hip, -90 + P["lean"])
        top = tf(B["torso"], 0)
        neck = add(top, v(-90 + P["lean"] * 0.5, B["neck"]))
        head = add(neck, v(-90 + P["lean"] * 0.3 + P.get("head", 0), B["head_r"]))
        shn, shf = tf(B["torso"] - 1.2, -B["sh_w"] / 2 + 1), tf(B["torso"] - 1.2, B["sh_w"] / 2 - 1)
        hpn, hpf = tf(0, -B["hip_w"] / 2 + 1), tf(0, B["hip_w"] / 2 - 1)
        kn_n, an_n = limb(hpn, P["ln"][0], B["thigh"], P["ln"][1], B["shin"])
        kn_f, an_f = limb(hpf, P["lf"][0], B["thigh"], P["lf"][1], B["shin"])
        el_n, hd_n = limb(shn, P["sn"][0], B["uarm"], P["sn"][1], B["farm"])
        el_f, hd_f = limb(shf, P["sf"][0], B["uarm"], P["sf"][1], B["farm"])
        ba = P["bow"]                                                            # bow axis angle (-90 = upright)
        bf = frame(hd_f, ba)
        L, bend = B["bow"] / 2, P.get("bend", 2.5)
        limbpts = [bf(-L, -0.5), bf(-L * 0.6, bend * 0.8), bf(-L * 0.2, bend), bf(0, bend * 0.9), bf(L * 0.2, bend), bf(L * 0.6, bend * 0.8), bf(L, -0.5)]
        string_mid = hd_n if P.get("draw") else bf(0, -1.0)
        qf = frame(shn, -90 - 25 + P["lean"])
        parts = [
            Part("back", "cape", "leather", "poly", [qf(-9, -1.8), qf(4, -2.6), qf(4, 2.2), qf(-9, 1.8)]),               # quiver on the rear shoulder
            Part("back", "cape", "fletch", "poly", [qf(4, -2.4), qf(7.5, -3.2), qf(7.5, 2.6), qf(4, 2.0)]),
            Part("back", "head", "cloth", "poly", [add(head, (-3, -5)), add(head, (-9, 1)), add(head, (-6.5, 8)), add(head, (-1, 6))]),   # hood folded behind
            Part("far", "front_leg", "legs", "tube", (hpf, kn_f, 4.2, 3.8)), Part("far", "front_leg", "boot", "tube", (kn_f, an_f, 3.9, 3.6)),
            Part("far", "front_leg", "boot", "poly", [add(an_f, (-1.5, -1)), add(an_f, (3.5, -0.5)), add(an_f, (3.5, 1.5)), add(an_f, (-1.5, 1.5))]),
            Part("far", "front_arm", "cloth", "tube", (shf, el_f, 3.6, 3.2)), Part("far", "front_arm", "leather", "tube", (el_f, hd_f, 3.4, 3.2)),
            Part("body", "rear_leg", "legs", "tube", (hpn, kn_n, 4.4, 4.0)), Part("body", "rear_leg", "boot", "tube", (kn_n, an_n, 4.0, 3.8)),
            Part("body", "rear_leg", "boot", "poly", [add(an_n, (-1.5, -1)), add(an_n, (3.5, -0.5)), add(an_n, (3.5, 1.5)), add(an_n, (-1.5, 1.5))]),
            Part("body", "torso", "cloth", "poly", [tf(-3.5, -4.4), tf(B["torso"], -4.8), tf(B["torso"] + 0.8, 4.6), tf(-3.5, 4.4)]),       # tunic skirt to mid-thigh
            Part("body", "torso", "leather", "poly", [tf(2, -3.4), tf(B["torso"] - 1, -3.8), tf(B["torso"] - 1, 0.6), tf(2, 1.0)]),          # vest
            Part("body", "torso", "belt", "poly", [tf(1.4, -4.6), tf(1.4, 4.6), tf(0, 4.6), tf(0, -4.6)]),
            Part("body", "head", "skin", "ellipse", (head, B["head_r"] - 0.7, B["head_r"])),
            Part("body", "head", "hair", "poly", [add(head, (-6.2, 1)), add(head, (-5, -6.2)), add(head, (2, -7.4)), add(head, (6.4, -4)), add(head, (3.5, -2.2)),
                                                  add(head, (1, -3.6)), add(head, (-2, 0.5))]),
            Part("near", "rear_arm", "cloth", "tube", (shn, el_n, 3.6, 3.2)), Part("near", "rear_arm", "leather", "tube", (el_n, hd_n, 3.4, 3.2)),
            Part("near", "rear_arm", "skin", "ellipse", (hd_n, 1.7, 1.7)),
            Part("front", "weapon", "string", "line", (limbpts[0], string_mid)), Part("front", "weapon", "string", "line", (string_mid, limbpts[-1])),
            Part("front", "weapon", "wood", "chain", (limbpts, 1.6, 1.6)),
            Part("front", "weapon", "leather", "tube", (bf(-1.8, bend * 0.9), bf(1.8, bend * 0.9), 2.4, 2.4)),
            Part("front", "front_arm", "skin", "ellipse", (hd_f, 1.8, 1.8)),
        ]
        if P.get("draw"):
            parts += [Part("front", "weapon", "wood", "line", (hd_n, bf(0, 13))), Part("front", "weapon", "metal", "ellipse", (bf(0, 13.5), 1.2, 1.2))]
        return parts


# ------------------------------------------------------------------------------------------------ the cast: palettes, rest pose, one signature key
def grounded(build_pose, B, legs):
    """Root height so the lowest foot touches the ground."""
    off = max(B["thigh"] * math.sin(math.radians(a)) + B["shin"] * math.sin(math.radians(b)) for a, b in legs)
    return GROUND - 1.2 - off


def make():
    pal_b = dict(skin=(226, 170, 140), hair=(170, 60, 35), armour=(176, 182, 196), cloth=(168, 40, 44), belt=(122, 80, 50), legs=(70, 80, 112),
                 boot=(150, 156, 170), wood=(150, 104, 62), metal=(214, 220, 232), shield=(150, 34, 40), trim=(214, 176, 80))
    pal_s = dict(skin=(110, 75, 55), hair=(232, 232, 244), cloth=(112, 52, 162), trim=(206, 160, 62), belt=(40, 150, 150), boot=(60, 34, 70),
                 wood=(120, 82, 54), gold=(206, 160, 62), glow=(110, 190, 255))
    pal_t = dict(skin=(210, 150, 110), hair=(170, 80, 40), cloth=(74, 66, 68), belt=(90, 62, 40), legs=(112, 82, 58), boot=(52, 40, 36),
                 metal=(206, 212, 224), gold=(196, 150, 60), scarf=(206, 160, 52), cloak=(58, 52, 56))
    pal_p = dict(skin=(235, 190, 150), hair=(215, 170, 80), cloth=(78, 122, 64), leather=(124, 86, 52), belt=(110, 74, 44), legs=(124, 110, 70),
                 boot=(92, 62, 40), wood=(150, 100, 56), string=(232, 227, 217), fletch=(232, 227, 217), metal=(214, 214, 216))

    b = Brisa("brisa", "shield knight (spear)", pal_b, {}, {})
    lb_rest, lb_key = ((98, 96), (80, 92)), ((132, 132), (44, 100))
    b.rest = dict(root=(26, grounded(None, b.B, lb_rest)), lean=2, ln=lb_rest[0], lf=lb_rest[1], sn=(112, -6), sf=(62, -28), spear=-90)
    b.key = dict(root=(24, grounded(None, b.B, lb_key)), lean=14, ln=lb_key[0], lf=lb_key[1], sn=(104, -14), sf=(4, 0), spear=6, grip=30.0)

    s = Soraya("soraya", "robed caster (staff)", pal_s, {}, {})
    s.rest = dict(root=(26, GROUND - 18.0), lean=-2, sn=(96, 66), sf=(60, -36), staff=-88, sway=0.0)
    s.key = dict(root=(27, GROUND - 18.5), lean=8, sn=(-6, -12), sf=(96, 40), staff=-118, sway=-3.0, grip=12.0)

    t = Tobias("tobias", "cloaked rogue (dagger)", pal_t, {}, {})
    lt_rest, lt_key = ((126, 156), (40, 98)), ((150, 160), (22, 96))
    t.rest = dict(root=(24, grounded(None, t.B, lt_rest)), lean_lo=26, lean_hi=44, head=-28, ln=lt_rest[0], lf=lt_rest[1], sn=(112, 84), sf=(48, 18), dagger=102,
                  scarf=(176, 168, 160))
    t.key = dict(root=(28, grounded(None, t.B, lt_key)), lean_lo=40, lean_hi=56, head=-40, ln=lt_key[0], lf=lt_key[1], sn=(128, 104), sf=(8, 4), dagger=84,
                 scarf=(186, 182, 178))

    p = Pip("pip", "young archer (great bow)", pal_p, {}, {})
    lp_rest, lp_key = ((100, 92), (80, 90)), ((112, 96), (70, 90))
    p.rest = dict(root=(22, grounded(None, p.B, lp_rest)), lean=0, ln=lp_rest[0], lf=lp_rest[1], sn=(94, 76), sf=(50, -6), bow=-92, bend=2.6)
    p.key = dict(root=(20, grounded(None, p.B, lp_key)), lean=-4, head=-4, ln=lp_key[0], lf=lp_key[1], sn=(190, 4), sf=(-2, -2), bow=-90, bend=4.0, draw=True)
    return [b, s, t, p]


# ------------------------------------------------------------------------------------------------ analysis: same boxes and ratios as the FE study
ECOL = {"head": (255, 230, 0), "torso": (0, 220, 255), "front_arm": (60, 255, 60), "rear_arm": (30, 140, 30), "front_leg": (255, 120, 255),
        "rear_leg": (160, 60, 160), "weapon": (255, 60, 60), "shield": (255, 160, 0), "robe": (0, 120, 255), "cape": (120, 200, 255), "shadow": (200, 200, 200)}


def boxes(owner):
    out = {}
    for e in ECOL:
        ys, xs = np.nonzero(owner == e)
        if len(xs):
            out[e] = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    return out


def ratios(bx):
    top = min(b[1] for k, b in bx.items() if k not in ("weapon", "shadow"))
    H = GROUND - top
    hd, to = bx["head"], bx["torso"]
    r = {"figure_h": round(H, 1), "head_h_frac": round((hd[3] - hd[1]) / H, 2), "torso_w_frac": round((to[2] - to[0]) / H, 2)}
    if "weapon" in bx:
        w = bx["weapon"]
        r["weapon_h_frac"] = round((w[3] - w[1]) / H, 2)
        r["weapon_cx_vs_torso_cx"] = round(((w[0] + w[2]) / 2 - (to[0] + to[2]) / 2) / H, 2)
        r["weapon_top_above_head"] = bool(w[1] < hd[1])
    if "shield" in bx:
        s = bx["shield"]
        r["shield_h_frac"] = round((s[3] - s[1]) / H, 2)
        r["shield_side"] = "rear" if (s[0] + s[2]) / 2 < (to[0] + to[2]) / 2 else "front"
    if "rear_leg" in bx and "front_leg" in bx:
        r["stance_w_over_torso_w"] = round((bx["front_leg"][2] - bx["rear_leg"][0]) / (to[2] - to[0]), 2)
    return r


def tile(img, owner, label, S=6, show_boxes=True):
    t = np.zeros((64, 64, 3), np.uint8); t[:] = (62, 54, 80)
    m = img[..., 3] > 0; t[m] = img[..., :3][m]
    big = Image.fromarray(t).resize((64 * S, 64 * S), Image.NEAREST)
    d = ImageDraw.Draw(big)
    if show_boxes:
        for e, (x0, y0, x1, y1) in boxes(owner).items():
            if e == "shadow":
                continue
            d.rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], outline=ECOL[e], width=2)
            d.text((x0 * S + 3, y0 * S + 2), e, fill=ECOL[e])
    d.text((6, 64 * S - 16), label, fill=(255, 255, 255))
    return big


def main(out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    cast = make()
    S = 6
    rows, report = [], {}
    for pup in cast:
        ri, ro = render(pup, pup.rest)
        ki, ko = render(pup, pup.key)
        rows.append([tile(ri, ro, f"{pup.name} rest", S, False), tile(ri, ro, f"{pup.name} rest: elements", S), tile(ki, ko, f"{pup.name} key", S, False),
                     tile(ki, ko, f"{pup.name} key: elements", S)])
        report[pup.name] = {"class": pup.cls, "rest": ratios(boxes(ro)), "key": ratios(boxes(ko))}
        np.save(out / f"puppet_{pup.name}_rest.npy", ri)
    W = 4 * 64 * S + 3 * 8
    sheet = Image.new("RGB", (W, len(rows) * (64 * S + 8)), (14, 14, 14))
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            sheet.paste(im, (c * (64 * S + 8), r * (64 * S + 8)))
    save_png(sheet, out / "puppets_sheet.png")
    # silhouette-only lineup (what reads at a glance)
    sil = Image.new("RGB", (4 * 64 * 4 + 24, 64 * 4), (210, 205, 195))
    for k, pup in enumerate(cast):
        for j, pose in enumerate((pup.rest,)):
            img, _ = render(pup, pose)
            t = np.full((64, 64, 3), 210, np.uint8); t[img[..., 3] > 0] = (30, 26, 36)
            sil.paste(Image.fromarray(t).resize((256, 256), Image.NEAREST), (k * (256 + 8), 0))
    save_png(sil, out / "puppets_silhouettes.png")
    (out / "puppets_metrics.json").write_text(json.dumps(report, indent=1))
    md = ["# Puppet stacking (back to front)", "", "Tiers:"] + [f"- **{k}**: {v_}" for k, v_ in TIER.items()] + [""]
    stacks = {}
    for pup in cast:
        rows_ = stacking_table(pup, pup.rest)
        stacks[pup.name] = rows_
        md += [f"## {pup.name} ({pup.cls})", "", "| # | part | tier | what it does | overlaps (covers) | covered by | visible px |", "|---|---|---|---|---|---|---|"]
        for r in rows_:
            md.append(f"| {r['order']} | {r['part']} | {r['tier']} | {r['note']} | {', '.join(r['overlaps']) or '-'} | {', '.join(r['covered_by']) or '-'} | {r['visible_px']} |")
        md.append("")
    (out / "puppets_stacking.md").write_text("\n".join(md), encoding="utf-8")
    (out / "puppets_stacking.json").write_text(json.dumps(stacks, indent=1))
    fe = json.loads(SPEC.read_text())["figures"] if SPEC.exists() else {}
    for n, v_ in report.items():
        print(n, "rest", v_["rest"])
        print(n, "key ", v_["key"])
    return fe


if __name__ == "__main__":
    main(sys.argv[1])
