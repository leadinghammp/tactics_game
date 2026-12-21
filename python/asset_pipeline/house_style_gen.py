#!/usr/bin/env python3
"""Generate sample characters in the house style defined by art_style.json.

Pipeline (what the videos call the mannequin method):
  1. SKELETON  - joints (neck, shoulders, elbows, wrists, hips, knees, ankles) from a build and a pose
  2. MANNEQUIN - every limb is a tapered capsule / profile shape with its own part id; a debug render
                 colours each part differently so the template can be judged on its own
  3. COSTUME   - parts map to palette families (sleeve, gauntlet, boot...), hair and headgear follow the
                 head profile and break the outline with locks, weapons hang off the wrist joint
  4. RENDER    - the style law: base tone, bottom-right shade band, lines in the material's own darker
                 steps dropped on the lit side, rims only on metal / eyes / blades
Portraits are built from per-row width profiles (forehead, cheekbone, jaw, chin, neck, sloping
shoulders), never from rectangles.

Outputs go to python/graphics/house_style/ as .png (mandatory rule) plus .json atlases and .gif loops.
Run:  python python/asset_pipeline/house_style_gen.py [--chars elena,aria]
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import argparse
import json
import math
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
STYLE = json.loads((ROOT / "art_style.json").read_text(encoding="utf-8"))
PAL = json.loads((ROOT / STYLE["palette"]["master_json"]).read_text(encoding="utf-8"))
OUT = ROOT / "python" / "graphics" / "house_style"
MOTION = STYLE["motion"]


def C(fam, step):
    ramp = PAL[fam]
    return tuple(int(ramp[max(0, min(step, len(ramp) - 1))][i:i + 2], 16) for i in (1, 3, 5))


INK = [C("ink", i) for i in range(8)]
CREAM, INKD = INK[0], INK[7]
FIXED = "__fixed__"
KEY = (255, 0, 255)


# ============================================================================ region canvas
class Doll:
    """A map of pixel -> (family, kind, part id, far). Later draws overwrite earlier ones."""

    def __init__(self, w, h):
        self.w, self.h, self.g = w, h, {}

    def put(self, x, y, fam, kind, rid, far=False):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[(x, y)] = (fam, kind, rid, far)

    def fixed(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[(x, y)] = (FIXED, color, "fx", False)

    def span(self, y, x0, x1, fam, kind, rid, far=False):
        for x in range(int(min(x0, x1)), int(max(x0, x1)) + 1):
            self.put(x, int(y), fam, kind, rid, far)

    def rect(self, x0, y0, x1, y1, fam, kind, rid, far=False):
        for y in range(int(min(y0, y1)), int(max(y0, y1)) + 1):
            self.span(y, x0, x1, fam, kind, rid, far)

    def disc(self, cx, cy, r, fam, kind, rid, far=False):
        """Pixel centres within r of (cx, cy); cx, cy in pixel-centre coordinates."""
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            for y in range(int(cy - r) - 1, int(cy + r) + 2):
                if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                    self.put(x, y, fam, kind, rid, far)

    def ellipse(self, cx, cy, rx, ry, fam, kind, rid, far=False):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                    self.put(x, y, fam, kind, rid, far)

    def capsule(self, p0, p1, r0, r1, fam, kind, rid, far=False):
        """Tapered limb between two joints: a disc swept from p0 (radius r0) to p1 (radius r1)."""
        (x0, y0), (x1, y1) = p0, p1
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2) + 1)
        for i in range(n):
            t = i / (n - 1)
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t, fam, kind, rid, far)

    def profile(self, rows, fam, kind, rid, far=False):
        """rows: iterable of (y, centre_x, half_width) -> one span per row (organic silhouettes)."""
        for y, cx, hw in rows:
            if hw <= 0:
                continue
            self.span(y, round(cx - hw), round(cx + hw) - (1 if (2 * hw) % 2 == 0 and hw >= 1 else 0), fam, kind, rid, far)

    def lock(self, x, y_top, length, half, fam, kind, rid, far=False):
        """A downward hair lock: tapers from half to a point over `length` rows."""
        for i in range(length):
            hw = half * (1 - i / length)
            self.span(y_top + i, round(x - hw), round(x + hw), fam, kind, rid, far)

    def spike(self, x, y_base, length, fam, kind, rid, far=False, lean=0):
        """An upward spike breaking the outline."""
        for i in range(length):
            self.put(x + round(lean * i / max(1, length)), y_base - i, fam, kind, rid, far)


def interp_profile(keys, y):
    """keys: [(y, value)...] sorted; linear interpolation."""
    if y <= keys[0][0]:
        return keys[0][1]
    for (ya, va), (yb, vb) in zip(keys, keys[1:]):
        if ya <= y <= yb:
            t = (y - ya) / max(1e-6, (yb - ya))
            return va + (vb - va) * t
    return keys[-1][1]


def head_rows(cx, top, h, rx, jaw=0.3, chin_flat=0.9):
    """Row profile of a head: ellipse on top, tapering jaw, slightly flat chin."""
    rows = []
    ry = h / 2
    cy = top + ry
    for y in range(top, top + h):
        u = (y + 0.5 - cy) / ry
        hw = rx * math.sqrt(max(0.0, 1 - u * u))
        if u > 0:
            hw *= (1 - jaw * u * u)
        if y == top + h - 1:
            hw = max(hw, rx * 0.35) * chin_flat
        rows.append((y, cx, hw))
    return rows


# ============================================================================ renderer
RENDER_CFG = {
    # v0.3 (2026-11-16): four tones (highlight, base, shade, line), full outline on every side,
    # highlight rims on hair and metal as well as eyes / blades / orbs.
    "map":      dict(base=1, shade=2, line=3, sil=3, band=1, hi=0, hi_band=1, full_outline=True, hi_kinds={"metal", "eye", "blade", "orb", "hair"}),
    "battle":   dict(base=1, shade=2, line=3, sil=4, band=2, hi=0, hi_band=1, full_outline=True, hi_kinds={"metal", "eye", "blade", "orb", "hair"}),
    "portrait": dict(base=1, shade=2, line=3, sil=4, band=3, hi=0, hi_band=2, full_outline=True, hi_kinds={"metal", "eye", "orb", "hair"}),
    "tile":     dict(base=1, shade=2, line=2, sil=2, band=1, hi=1, hi_kinds=set()),
}


def render(d: Doll, cfg_name, flash=False, no_hi=False):
    cfg = RENDER_CFG[cfg_name]
    img = Image.new("RGBA", (d.w, d.h), (0, 0, 0, 0))
    px = img.load()
    g = d.g
    for (x, y), (fam, kind, rid, far) in g.items():
        if fam == FIXED:
            px[x, y] = tuple(kind) + (255,)
            continue
        off = 0
        if isinstance(kind, tuple):
            kind, off = kind
        R = lambda dx, dy: g.get((x + dx, y + dy))
        same = lambda n: n is not None and n[2] == rid
        right, down, left, up = R(1, 0), R(0, 1), R(-1, 0), R(0, -1)
        outside = right is None or down is None or R(1, 1) is None
        if cfg.get("full_outline"):
            outside = outside or left is None or up is None
        if outside:
            step = cfg["shade"] if (kind == "skin" and cfg_name == "map") else cfg["sil"]
        elif not same(right) or not same(down):
            step = cfg["line"]
        else:
            step = cfg["base"]
            for k in range(1, cfg["band"] + 1):
                if not (same(R(k, 0)) and same(R(0, k)) and same(R(k, k))):
                    step = cfg["shade"]
                    break
            if step == cfg["base"] and kind in cfg["hi_kinds"] and not no_hi:
                hb = cfg.get("hi_band", 1)
                if any(not same(R(-k, 0)) or not same(R(0, -k)) for k in range(1, hb + 1)):
                    step = cfg["hi"]
        if far:
            step += 1
        step = max(0, min(step + off, 4))
        px[x, y] = C(fam, step) + (255,)
    if flash:
        for (x, y) in g:
            px[x, y] = CREAM + (255,)
    return img


MANNEQUIN_COLORS = {
    "head": (240, 200, 160), "neck": (210, 170, 130), "torso": (90, 140, 220), "robe": (120, 90, 200),
    "uarmL": (230, 120, 60), "farmL": (250, 170, 90), "handL": (255, 220, 120),
    "uarmR": (200, 60, 60), "farmR": (240, 110, 110), "handR": (255, 170, 170),
    "thighL": (60, 160, 90), "shinL": (110, 200, 120), "footL": (170, 230, 160),
    "thighR": (40, 120, 140), "shinR": (80, 170, 190), "footR": (150, 220, 230),
    "hair": (120, 80, 40), "weapon": (160, 160, 170),
}


def render_mannequin(d: Doll):
    """Template render: one flat colour per body part, darker 1 px outline, no style law."""
    img = Image.new("RGBA", (d.w, d.h), (0, 0, 0, 0))
    px = img.load()
    for (x, y), (fam, kind, rid, far) in d.g.items():
        base = next((c for k, c in MANNEQUIN_COLORS.items() if rid.startswith(k)), (200, 200, 200))
        if far:
            base = tuple(int(c * 0.75) for c in base)
        edge = any(d.g.get((x + dx, y + dy), (None, None, None))[2] != rid for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)))
        px[x, y] = (tuple(int(c * 0.55) for c in base) if edge else base) + (255,)
    return img


# ============================================================================ builds and poses
# A build is the mannequin's proportions in pixels at a given scale. Standard human, map scale,
# is 26 px: head 10, neck 1, torso 8, thigh ~3.5, shin ~2.5, foot ~1.
BUILDS = {
    "map": dict(head_rx=4.4, head_h=10, jaw=0.32, neck=1.0, shoulder=3.2, chest=3.0, waist=2.3, hip=2.9, torso=8.0,
                upper=3.4, fore=3.0, arm_r=(1.25, 1.05, 0.9), hand_r=1.15,
                thigh=3.4, shin=2.6, leg_r=(1.45, 1.2, 1.0), foot=(1.6, 1.0), eye_h=2, eye_w=1, eye_dx=1.9, eye_y=5, blade=8),
    "battle": dict(head_rx=6.9, head_h=16, jaw=0.35, neck=2.0, shoulder=7.0, chest=6.4, waist=4.8, hip=6.0, torso=17.0,
                   upper=7.5, fore=7.0, arm_r=(2.7, 2.2, 1.8), hand_r=2.3,
                   thigh=8.5, shin=8.0, leg_r=(3.1, 2.5, 2.0), foot=(3.6, 2.2), eye_h=3, eye_w=2, eye_dx=3.0, eye_y=8, blade=22),
}
CELL = {"map": 32, "battle": 64}
MARGIN = {"map": 2, "battle": 4}

# Per-character modifiers of the mannequin: this is where "same skeleton, different bodies" happens.
CHARS = {
    "elena": dict(label="Elena, sword knight", mods=dict(shoulder=1.15, chest=1.1, waist=0.95, arm_r=1.05, leg_r=1.0, height=1.0),
                  skin="skin_fair", hair="gold", hair_style="ponytail", eye="cerulean",
                  torso="cerulean", sleeve="cerulean", forearm="slate", forearm_kind="metal", hands="slate", hands_kind="metal",
                  legs="slate", legs_kind="metal", boots="umber", pauldron="slate", robe=False,
                  weapon="sword", accent="gold", accent_type="sash"),
    "aria":  dict(label="Aria, hooded archer", mods=dict(shoulder=0.9, chest=0.9, waist=0.85, arm_r=0.85, leg_r=0.9, height=0.9),
                  skin="skin_deep", hair="umber", hair_style="hood", eye="jade",
                  torso="jade", sleeve="jade", forearm="skin_deep", forearm_kind="skin", hands="skin_deep", hands_kind="skin",
                  legs="umber", legs_kind="cloth", boots="umber", pauldron=None, robe=False,
                  weapon="bow", accent="gale", accent_type="scarf"),
    "theron": dict(label="Theron, hatted mage", mods=dict(shoulder=0.9, chest=0.85, waist=0.8, arm_r=0.85, leg_r=0.85, height=1.06),
                   skin="skin_fair", hair="slate", hair_style="hat", eye="plum",
                   torso="plum", sleeve="plum", forearm="plum", forearm_kind="cloth", hands="skin_fair", hands_kind="skin",
                   legs="plum", legs_kind="cloth", boots="ink", pauldron=None, robe=True,
                   weapon="staff", accent="gold", accent_type="trim"),
    "kael":  dict(label="Kael, rogue", mods=dict(shoulder=1.0, chest=0.95, waist=0.8, arm_r=0.95, leg_r=0.95, height=0.98),
                  skin="skin_deep", hair="plum", hair_style="short", eye="gold",
                  torso="slate", torso_off=1, sleeve="skin_deep", forearm="skin_deep", forearm_kind="skin", hands="skin_deep", hands_kind="skin",
                  legs="umber", legs_kind="cloth", boots="umber", pauldron=None, robe=False,
                  weapon="dagger", accent="ember", accent_type="scarf"),
}


def build_for(S, scale):
    b = dict(BUILDS[scale])
    m = S["mods"]
    for k in ("shoulder", "chest", "waist", "hip"):
        b[k] *= m.get(k, m.get("shoulder", 1.0)) if k != "hip" else m.get("waist", 1.0) ** 0.5
    b["arm_r"] = tuple(r * m.get("arm_r", 1.0) for r in b["arm_r"])
    b["leg_r"] = tuple(r * m.get("leg_r", 1.0) for r in b["leg_r"])
    hgt = m.get("height", 1.0)
    for k in ("torso", "upper", "fore", "thigh", "shin"):
        b[k] *= hgt
    return b


class Pose(dict):
    """Joint angles in degrees (0 = straight down, + = toward viewer's right) and body offsets."""
    def __getattr__(self, k):
        return self.get(k, 0)


def P(**kw):
    return Pose(kw)


def rot(p, ang_deg, length):
    a = math.radians(ang_deg)
    return (p[0] + math.sin(a) * length, p[1] + math.cos(a) * length)


CLIPS = {
    "stand":   [P(ltA=-9, rtA=11, luA=-14, ruA=16, lfA=-8, rfA=10)],
    "idle":    [P(ltA=-4, rtA=4), P(eyes="closed", bob=0, flick=1, ltA=-4, rtA=4)],
    "walk":    [P(ltA=-22, lsA=-10, rtA=20, rsA=28, luA=14, ruA=-16, lfA=10, rfA=-26),
                P(bob=1, ltA=-6, rtA=4, rsA=10, luA=4, ruA=-4),
                P(ltA=20, lsA=28, rtA=-22, rsA=-10, luA=-16, ruA=14, lfA=-26, rfA=10),
                P(bob=1, ltA=4, rtA=-6, lsA=10, luA=-4, ruA=4)],
    "attack":  [P(ruA=-150, rfA=-120, lean=-1, luA=20, weapon="raise"),
                P(ruA=-60, rfA=-20, luA=10, weapon="smear"),
                P(ruA=80, rfA=95, lean=1, dx=1, luA=-20, weapon="strike", ltA=-8, rtA=12),
                P(ruA=60, rfA=120, lean=1, dx=1, luA=-10, weapon="over", ltA=-8, rtA=12),
                P(ruA=20, rfA=20, weapon="rest")],
    "critical": [P(ruA=-160, rfA=-150, lean=-2, bob=1, luA=30, weapon="raise", ltA=10, rtA=-10),
                 P(ruA=-100, rfA=-60, luA=20, weapon="smear"),
                 P(ruA=0, rfA=30, lean=1, luA=0, weapon="smear"),
                 P(ruA=85, rfA=95, lean=2, dx=2, luA=-30, weapon="strike", flash=True, ltA=-12, rtA=16),
                 P(ruA=70, rfA=110, lean=2, dx=1, luA=-20, weapon="over", ltA=-12, rtA=16),
                 P(ruA=20, rfA=20, weapon="rest")],
    "hurt":    [P(dx=-2, lean=-2, eyes="closed", no_hi=True, luA=-30, ruA=30, lfA=-40, rfA=40),
                P(dx=-1, lean=-1, eyes="closed", no_hi=True, luA=-15, ruA=15)],
    "dodge":   [P(dx=-2, lean=-2, ltA=14, rtA=-6), P(dx=-4, lean=-3, knee=1, ltA=22, rtA=-12, luA=-20, ruA=20), P(dx=-1, lean=-1)],
    "death":   [P(knee=1, eyes="closed", lean=1, luA=-20, ruA=20),
                P(knee=2, eyes="closed", lean=2, bob=-1, luA=-40, ruA=40, lfA=-30, rfA=30),
                P(knee=3, collapse=1, eyes="closed", lean=3, bob=-2, luA=-70, ruA=70, lfA=-60, rfA=60)],
}


# ============================================================================ mannequin + costume
def skeleton(b, pose, cell, margin, facing):
    """Joint positions in pixel-centre coordinates. Everything hangs from the floor line."""
    cx = cell / 2 + pose.dx
    floor = cell - margin - pose.bob            # bottom of the feet
    knee_bend = pose.knee * (b["shin"] * 0.18)
    ankle_y = floor - b["foot"][1]
    side = facing == "side"
    hip_hw = b["hip"] * (0.45 if side else 1.0)
    sh_hw = b["shoulder"] * (0.45 if side else 1.0)
    # legs: hip -> knee -> ankle; the thigh/shin angles pose the stride, knee bend lowers the hips
    lt, rt = pose.ltA, pose.rtA
    ls, rs = pose.lsA, pose.rsA
    thigh, shin = b["thigh"], b["shin"] - knee_bend
    def leg(hx, tA, sA):
        hip = (hx, 0.0)
        knee = rot(hip, tA, thigh)
        ank = rot(knee, sA, shin)
        return hip, knee, ank
    # solve hip height so that the lower foot touches the floor
    hipL, kneeL, ankL = leg(-hip_hw * 0.55, lt, ls)
    hipR, kneeR, ankR = leg(hip_hw * 0.55, rt, rs)
    drop = max(ankL[1], ankR[1])
    hip_y = ankle_y - drop - (pose.collapse * b["torso"] * 0.35)
    def fix(p):
        return (cx + p[0], hip_y + p[1])
    J = {"hipL": fix(hipL), "kneeL": fix(kneeL), "ankL": fix(ankL), "hipR": fix(hipR), "kneeR": fix(kneeR), "ankR": fix(ankR)}
    torso = b["torso"] * (1 - 0.35 * pose.collapse)
    J["waist"] = (cx + pose.lean * 0.3, hip_y - torso * 0.45)
    J["neck"] = (cx + pose.lean, hip_y - torso)
    # shoulders sit at the outer edge of the torso, a little below the neck line, so arms hang beside
    # the body instead of in front of it
    sh_x = sh_hw + b["arm_r"][0] * (0.55 if not side else 0.1)
    sh_y = J["neck"][1] + b["neck"] * 0.3 + b["torso"] * 0.1
    J["shL"] = (J["neck"][0] - sh_x, sh_y)
    J["shR"] = (J["neck"][0] + sh_x, sh_y)
    J["elL"] = rot(J["shL"], pose.luA - (5 if not side else 0), b["upper"])
    J["elR"] = rot(J["shR"], pose.ruA + (5 if not side else 0), b["upper"])
    J["wrL"] = rot(J["elL"], pose.lfA + (pose.luA - 5 if not side else pose.luA) * 0.5 - (6 if not side else 0), b["fore"])
    J["wrR"] = rot(J["elR"], pose.rfA + (pose.ruA + 5 if not side else pose.ruA) * 0.5 + (6 if not side else 0), b["fore"])
    J["headc"] = (J["neck"][0] + pose.lean * 0.5, J["neck"][1] - b["neck"] - b["head_h"] / 2)
    J["floor"] = floor
    return J


def torso_rows(b, J, side, collapse=0):
    """Organic torso: shoulder -> chest -> waist -> hip half-widths, centre drifting with the lean."""
    y0, y1 = J["neck"][1], J["hipL"][1] + 0.5
    rows = []
    n = max(2, int(round(y1 - y0)))
    k = 0.5 if side else 1.0
    keys = [(0.0, b["shoulder"] * 0.72), (0.12, b["shoulder"]), (0.35, b["chest"]), (0.62, b["waist"]), (0.85, b["hip"] * 0.95), (1.0, b["hip"])]
    for i in range(n):
        t = i / max(1, n - 1)
        hw = interp_profile(keys, t) * k
        cx = J["neck"][0] + (J["hipL"][0] + J["hipR"][0]) / 2 * 0 + ((J["hipL"][0] + J["hipR"][0]) / 2 - J["neck"][0]) * t
        rows.append((int(y0 + i), cx, hw))
    return rows


def draw_mannequin(d, b, J, S, facing, scale, pose, costume=True):
    """Draw all body parts. With costume=False every part keeps a neutral material (template)."""
    side = facing == "side"
    up = facing == "up"
    skin = S["skin"]
    mat = (lambda part, fam, kind="cloth": (fam, kind)) if costume else (lambda part, fam, kind="cloth": ("slate", "cloth"))
    ar, lr = b["arm_r"], b["leg_r"]
    fw, fh = b["foot"]
    legs_fam, legs_kind = S["legs"], S["legs_kind"]
    sleeve = S["sleeve"]
    torso_fam = S["torso"]
    torso_kind = ("cloth", S.get("torso_off", 0))
    robe = S["robe"]

    def limb(p0, p1, r0, r1, fam, kind, rid, far=False):
        f, k = mat(rid, fam, kind)
        d.capsule(p0, p1, r0, r1, f, k, rid, far)

    def foot(ank, rid, far=False, fwd=0):
        f, k = mat(rid, S["boots"], "cloth")
        cx = ank[0] + (fwd if side else 0)
        d.ellipse(cx, J["floor"] - fh / 2, fw if side else fw * 0.95, fh, f, k, rid, far)

    # cast shadow under the feet (ink tone, drawn first so everything sits on it)
    if costume and scale == "battle":
        sw = b["hip"] * 1.9
        d.ellipse(cx_of(J), J["floor"] - 0.6, sw, 1.6, "ink", ("cloth", 4), "shadow")
    # cape hangs from the shoulders, behind everything, swinging against the lean
    if costume and S.get("cape") and not up:
        n0 = J["neck"]
        y_hem = J["kneeL"][1] + (1 if scale == "map" else 3)
        n = int(y_hem - n0[1])
        rows_c = []
        for i in range(max(1, n)):
            t = i / max(1, n - 1)
            hw = b["shoulder"] * (0.9 if not side else 0.45) * (1 + 0.35 * t)
            cxc = n0[0] - pose.lean * 0.6 * t - (b["shoulder"] * 0.5 * t if side else 0)
            rows_c.append((int(n0[1] + 1 + i), cxc, hw))
        d.profile(rows_c, S["cape"], ("cloth", 1), "cape")
    # draw order by facing: far side first
    order_far = ["legL", "armL"] if side else []
    if side:
        # far leg and arm, pushed back by one pixel
        sh = (-1, 0)
        limb(add(J["hipL"], sh), add(J["kneeL"], sh), lr[0] * 0.9, lr[1] * 0.9, legs_fam, legs_kind, "thighL", far=True)
        limb(add(J["kneeL"], sh), add(J["ankL"], sh), lr[1] * 0.9, lr[2] * 0.9, legs_fam, legs_kind, "shinL", far=True)
        foot(add(J["ankL"], sh), "footL", far=True, fwd=0.6)
        limb(add(J["shL"], sh), add(J["elL"], sh), ar[0] * 0.9, ar[1] * 0.9, sleeve, "cloth", "uarmL", far=True)
        limb(add(J["elL"], sh), add(J["wrL"], sh), ar[1] * 0.9, ar[2] * 0.9, S["forearm"], S["forearm_kind"], "farmL", far=True)
        d.disc(*add(J["wrL"], sh), b["hand_r"] * 0.9, *mat("handL", S["hands"], S["hands_kind"]), "handL", True)
    else:
        limb(J["hipL"], J["kneeL"], lr[0], lr[1], legs_fam, legs_kind, "thighL")
        limb(J["kneeL"], J["ankL"], lr[1], lr[2], legs_fam, legs_kind, "shinL")
        foot(J["ankL"], "footL")
    limb(J["hipR"], J["kneeR"], lr[0], lr[1], legs_fam, legs_kind, "thighR")
    limb(J["kneeR"], J["ankR"], lr[1], lr[2], legs_fam, legs_kind, "shinR")
    foot(J["ankR"], "footR", fwd=1.0)
    # torso (and robe skirt)
    rows = torso_rows(b, J, side, pose.collapse)
    f, k = mat("torso", torso_fam, torso_kind)
    d.profile(rows, f, k, "torso")
    if robe:
        y_hip = J["hipL"][1]
        n = int(J["floor"] - fh - y_hip) + 1
        skirt = []
        for i in range(n):
            t = i / max(1, n - 1)
            hw = b["hip"] * (0.5 if side else 1.0) * (1.0 + 0.6 * t)
            cx = (J["hipL"][0] + J["hipR"][0]) / 2
            skirt.append((int(y_hip + i), cx + (pose.lean * 0.2 if i < 2 else 0), hw))
        f, k = mat("robe", legs_fam, legs_kind)
        d.profile(skirt, f, k, "robe")
    # near arm(s)
    if not side or True:
        if not side:
            limb(J["shL"], J["elL"], ar[0], ar[1], sleeve, "cloth", "uarmL")
            limb(J["elL"], J["wrL"], ar[1], ar[2], S["forearm"], S["forearm_kind"], "farmL")
            d.disc(*J["wrL"], b["hand_r"], *mat("handL", S["hands"], S["hands_kind"]), "handL")
    # pauldrons / belt / accents sit on the torso before the near arm
    if S["pauldron"] and costume and not up:
        pr = ar[0] * 1.15
        for shoulder, rid in ((J["shL"], "pL"), (J["shR"], "pR")):
            if side and rid == "pL":
                continue
            d.disc(shoulder[0], shoulder[1] - 0.3, pr, S["pauldron"], "metal", rid)
    if costume and not robe:
        by = int(J["hipL"][1] - (1 if scale == "map" else 2))
        hw = interp_profile([(0, 0)], 0)
        tr = [r for r in rows if r[0] == by]
        if tr:
            d.span(by, tr[0][1] - tr[0][2] + 0.5, tr[0][1] + tr[0][2] - 0.5, S["boots"], "cloth", "belt")
    if costume:
        acc = S["accent"]
        if S["accent_type"] == "sash" and not side:
            d.capsule((J["shL"][0] + 0.5, J["shL"][1] + 1), (J["hipR"][0] - 0.3, J["hipR"][1] - 1), 0.6 if scale == "map" else 1.3, 0.6 if scale == "map" else 1.3, acc, "cloth", "sash")
        elif S["accent_type"] == "trim":
            n0, h0 = J["neck"], J["hipL"]
            d.capsule((n0[0], n0[1] + 1), ((h0[0] + J["hipR"][0]) / 2, h0[1] + 1), 0.6 if scale == "map" else 1.2, 0.6 if scale == "map" else 1.2, acc, "cloth", "trim")
    # weapon hand side arm (right) drawn after torso
    limb(J["shR"], J["elR"], ar[0], ar[1], sleeve, "cloth", "uarmR")
    limb(J["elR"], J["wrR"], ar[1], ar[2], S["forearm"], S["forearm_kind"], "farmR")
    d.disc(*J["wrR"], b["hand_r"], *mat("handR", S["hands"], S["hands_kind"]), "handR")
    # scarf wraps the neck after arms
    if costume and S["accent_type"] == "scarf":
        n0 = J["neck"]
        r = 1.1 if scale == "map" else 2.4
        d.capsule((n0[0] - b["shoulder"] * 0.6, n0[1] + 0.6), (n0[0] + b["shoulder"] * 0.6, n0[1] + 0.6), r, r, S["accent"], "cloth", "scarf")
        if not up:
            tail = (n0[0] + b["shoulder"] * 0.9 + 0.5, n0[1] + b["torso"] * 0.35 + pose.flick)
            d.capsule((n0[0] + b["shoulder"] * 0.6, n0[1] + 1), tail, r * 0.8, r * 0.5, S["accent"], "cloth", "scarfTail")
    # neck and head
    nf, nk = mat("neck", skin, "skin")
    d.capsule(J["neck"], (J["neck"][0], J["neck"][1] - b["neck"] - 0.5), b["head_rx"] * 0.33, b["head_rx"] * 0.3, nf, nk, "neck")
    hc = J["headc"]
    hrx = b["head_rx"] * (0.92 if side else 1.0)
    top = int(round(hc[1] - b["head_h"] / 2))
    hrows = head_rows(hc[0] + (0.5 if side else 0), top, b["head_h"], hrx, b["jaw"])
    hf, hk = mat("head", skin, "skin")
    d.profile(hrows, hf, hk, "head")
    if side:  # nose and chin bumps
        ny = top + b["eye_y"] + 1
        d.put(round(hc[0] + hrx + 0.5), ny, hf, hk, "head")
        if scale == "battle":
            d.put(round(hc[0] + hrx + 1.5), ny, hf, hk, "head")
            d.put(round(hc[0] + hrx + 0.5), ny + 1, hf, hk, "head")
    if costume:
        draw_hair(d, b, S, hrows, hc, top, facing, scale, pose)
        if not up:
            draw_face(d, b, S, hc, top, facing, scale, pose)
        draw_weapon(d, b, J, S, facing, scale, pose)
    else:
        # template hair cap so the head reads
        cap = [(y, cx, hw + 0.6) for (y, cx, hw) in hrows[: max(2, len(hrows) * 2 // 5)]]
        d.profile(cap, "umber", "hair", "hair")


def add(p, s):
    return (p[0] + s[0], p[1] + s[1])


def cx_of(J):
    return (J["hipL"][0] + J["hipR"][0]) / 2


def draw_hair(d, b, S, hrows, hc, top, facing, scale, pose):
    hair, hs = S["hair"], S["hair_style"]
    up, side = facing == "up", facing == "side"
    H = b["head_h"]
    fringe = max(3, H * 2 // 5)
    big = scale == "battle"
    cap = [(y - 1, cx, hw + 0.7) for (y, cx, hw) in hrows[: fringe + 1]]   # sits a pixel high and proud
    if up:
        back = [(y, cx, hw + 0.5) for (y, cx, hw) in hrows[: H - 2]]
        d.profile(back, hair, "hair", "hair")
        return
    if hs in ("short", "ponytail", "long"):
        if hs == "ponytail":
            tx = hc[0] - b["head_rx"] - 0.8 if side else hc[0] + b["head_rx"] + 0.3
            d.capsule((tx, hc[1] - 1), (tx + (0.5 if not side else -1.0), hc[1] + H * 0.75 + pose.flick), 1.2 if not big else 2.6, 0.8 if not big else 1.6, hair, "hair", "tail", far=True)
        if hs == "long":
            for sgn in (-1, 1):
                if side and sgn == 1:
                    continue
                x = hc[0] + sgn * (b["head_rx"] + 0.4)
                d.capsule((x, hc[1] - 1), (x + sgn * 0.6, hc[1] + H * 0.9), 1.2 if not big else 2.6, 1.0 if not big else 2.2, hair, "hair", "hairside", far=True)
        d.profile(cap, hair, "hair", "hair")
        # locks that break the fringe line, longer toward one side (parting)
        y0 = top + fringe - 1
        xs = [hc[0] - b["head_rx"] * 0.7, hc[0] - b["head_rx"] * 0.2, hc[0] + b["head_rx"] * 0.35, hc[0] + b["head_rx"] * 0.8]
        lens = [2, 3, 2, 4] if not big else [4, 6, 5, 8]
        halves = [1.0, 1.4, 1.1, 1.6] if not big else [2.0, 2.6, 2.2, 3.0]
        for x, ln, hw in zip(xs, lens, halves):
            d.lock(x, y0, ln, hw, hair, "hair", "hair")
        # flyaway spikes on top
        for x, ln, lean in ((hc[0] - b["head_rx"] * 0.4, 1 if not big else 3, -0.5), (hc[0] + b["head_rx"] * 0.3, 1 if not big else 2, 0.6)):
            d.spike(round(x), top - 1, ln, hair, "hair", "hair", lean=lean)
        if side:
            d.profile([(y, cx - hw * 0.45, hw * 0.55 + 0.5) for (y, cx, hw) in hrows[fringe: H - 2]], hair, "hair", "hairback")
    elif hs == "hood":
        top_fam = S["torso"]
        hood = [(y - 2, cx, hw + (1.6 if not big else 3.0)) for (y, cx, hw) in hrows]
        hood += [(hrows[-1][0] + i - 1, hrows[-1][1], hrows[-1][2] + (1.6 if not big else 3.0) + i * 0.4) for i in range(1, (2 if not big else 4))]
        hood = [(y, cx, hw) for (y, cx, hw) in hood if y < hc[1] + H / 2 + 1]
        d.profile(hood, top_fam, "cloth", "hood")
        face = [(y, cx + (0.8 if side else 0), hw * 0.8) for (y, cx, hw) in hrows[fringe - 1:]]
        d.profile(face, S["skin"], "skin", "face")
        for x, ln in ((hc[0] - b["head_rx"] * 0.3, 1 if not big else 2), (hc[0] + b["head_rx"] * 0.3, 1 if not big else 3)):
            d.lock(x, top + fringe - 1, ln, 0.8 if not big else 1.8, hair, "hair", "hairH")
    elif hs == "hat":
        d.profile(cap, hair, "hair", "hair")
        for x, ln, hw in ((hc[0] - b["head_rx"] * 0.5, 2 if not big else 5, 1.0 if not big else 2.2), (hc[0] + b["head_rx"] * 0.5, 3 if not big else 6, 1.2 if not big else 2.6)):
            d.lock(x, top + fringe - 1, ln, hw, hair, "hair", "hair")
        top_fam = S["torso"]
        brim_y = top + 1
        brim_hw = b["head_rx"] + (2.5 if not big else 5.5)
        d.profile([(brim_y, hc[0] + 0.3, brim_hw), (brim_y + (0 if not big else 1), hc[0] + 1.0, brim_hw - 1.5)], top_fam, "cloth", "brim")
        cone_h = int(H * 0.9)
        rows = []
        for i in range(cone_h):
            t = i / max(1, cone_h - 1)
            hw = (b["head_rx"] * 0.95) * (1 - t) ** 0.8
            bend = (t ** 2) * (1.5 if not big else 4.0)     # the tip droops toward the back
            rows.append((brim_y - 1 - i, hc[0] - bend * (1 if not side else -1), max(0.5, hw)))
        d.profile(rows, top_fam, "cloth", "cone")
        d.profile([(brim_y - 1, hc[0], b["head_rx"] * 0.95 + 0.3)], S["accent"], "cloth", "band")


def draw_face(d, b, S, hc, top, facing, scale, pose):
    side = facing == "side"
    ey = top + b["eye_y"]
    ew, eh = b["eye_w"], b["eye_h"]
    closed = pose.eyes == "closed"
    if side:
        xs = [round(hc[0] + b["head_rx"] * 0.45)]
    else:
        xs = [round(hc[0] - b["eye_dx"] - ew + 0.5), round(hc[0] + b["eye_dx"] - 0.5)]
    for ex in xs:
        if closed:
            for k in range(ew + (1 if scale == "battle" else 0)):
                d.fixed(ex + k, ey + eh - 1, INKD)
        else:
            for yy in range(eh):
                for k in range(ew):
                    d.fixed(ex + k, ey + yy, INKD)
            if scale == "battle":
                d.fixed(ex + ew - 1, ey, CREAM)
                d.fixed(ex - 1, ey + eh, C(S["skin"], 2))
        if scale == "battle":
            for k in range(-1, ew + 1):
                d.put(ex + k, ey - 2, S["hair"], ("hair", 1), "brow")
    if scale == "battle" and not side and not closed:
        mx = round(hc[0])
        d.fixed(mx, ey + eh + 3, C(S["skin"], 3))
        d.fixed(mx + 1, ey + eh + 3, C(S["skin"], 3))


def draw_weapon(d, b, J, S, facing, scale, pose):
    wp = S["weapon"]
    st = pose.weapon or "rest"
    up = facing == "up"
    hand = J["wrR"] if not up else J["wrL"]
    fwd = -1 if up else 1
    L = b["blade"]
    big = scale == "battle"
    r = 0.55 if not big else 1.1
    angles = {"rest": 180, "raise": -135 * fwd, "smear": -40 * fwd, "strike": 90 * fwd, "over": 40 * fwd}

    def blade_to(ang, length, fam="slate", kind="blade", rid="weapon", rr=r):
        tip = rot(hand, ang, length)
        d.capsule(hand, tip, rr, rr, fam, kind, rid)
        return tip

    if wp in ("sword", "dagger"):
        if wp == "dagger":
            L = L * 0.55
        ang = angles[st]
        blade_to(ang, L)
        # hilt: short bar across the hand
        for s in (-1, 1):
            d.capsule(hand, rot(hand, ang + 90 * s, 1.2 if not big else 2.6), r, r, "gold", "metal", "weaponHilt")
        if st == "smear":
            a0, a1 = -135 * fwd, 90 * fwd
            steps = 9 if not big else 18
            for i in range(steps):
                t = i / (steps - 1)
                a = a0 + (a1 - a0) * t
                p = rot(hand, a, L * (0.75 + 0.25 * t))
                if i % 2:
                    d.put(round(p[0] - 0.5), round(p[1] - 0.5), "slate", ("blade", -1), "weaponSmear")
                else:
                    d.fixed(round(p[0] - 0.5), round(p[1] - 0.5), CREAM)
    elif wp == "bow":
        hand = J["wrL"] if not up else J["wrR"]
        bx = hand[0] - (1.2 if not big else 2.6) * fwd
        half = L * 0.55
        for i in range(int(-half), int(half) + 1):
            t = abs(i) / half
            d.put(round(bx + (1 - t * t) * (1.0 if not big else 2.2) * fwd - 0.5), round(hand[1] + i - 0.5), "umber", "cloth", "weaponBow")
        for i in range(int(-half) + 1, int(half)):
            d.fixed(round(bx - 0.8 * fwd - 0.5), round(hand[1] + i - 0.5), INK[5])
        if st in ("strike", "smear", "raise"):
            ln = L if st != "raise" else L * 0.5
            d.capsule((bx, hand[1]), (bx + ln * fwd, hand[1]), r, r, "slate", "blade", "weaponArrow")
            if st == "smear":
                for i in range(0, int(L), 2):
                    d.fixed(round(bx + i * fwd), round(hand[1] - 1.5), CREAM)
    elif wp == "staff":
        sx = hand[0] + 1.2 * fwd
        topy = J["headc"][1] - b["head_h"] * 0.7
        d.capsule((sx, J["floor"] - 0.5), (sx, topy), r, r, "umber", "cloth", "weaponStaff")
        orb_r = 1.3 if not big else 3.0
        d.disc(sx, topy - orb_r * 0.6, orb_r, "gold", "orb", "weaponOrb")
        if st in ("raise", "strike", "smear"):
            for k in range(2 if not big else 3):
                for ang in (0, 90, 180, 270):
                    px_ = sx + math.cos(math.radians(ang + k * 30)) * (orb_r + 1.5 + k)
                    py_ = topy - orb_r * 0.6 + math.sin(math.radians(ang + k * 30)) * (orb_r + 1.5 + k)
                    d.fixed(round(px_ - 0.5), round(py_ - 0.5), C("gale", 0) if st == "smear" else C("gold", 0))
        if st == "strike":
            d.capsule((sx + (orb_r + 1) * fwd, topy), (sx + (orb_r + 1 + L) * fwd, topy + 2), r, r * 1.6, "gale", ("cloth", -1), "weaponBolt")


# ============================================================================ frames and sheets
def render_frame(S, scale, facing, pose, mannequin=False):
    b = build_for(S, scale)
    cell, margin = CELL[scale], MARGIN[scale]
    d = Doll(cell, cell)
    J = skeleton(b, pose, cell, margin, facing)
    draw_mannequin(d, b, J, S, facing, scale, pose, costume=not mannequin)
    if mannequin:
        return render_mannequin(d)
    return render(d, scale, flash=bool(pose.flash), no_hi=bool(pose.no_hi))


def build_sheet(S, scale, clips, facings, mannequin=False):
    cell = CELL[scale]
    cols = STYLE["sheets"]["map" if scale == "map" else "battle"]["cols"]
    rows = [(f, c, CLIPS[c]) for f in facings for c in clips]
    sheet = Image.new("RGBA", (cols * cell, len(rows) * cell), (0, 0, 0, 0))
    atlas = {"style": STYLE["name"], "cell": cell, "cols": cols, "anchor": "bottom-center",
             "margin_bottom": MARGIN[scale], "ticks_per_second": MOTION["ticks_per_second"], "rows": []}
    for r, (facing, clip, poses) in enumerate(rows):
        for c, pose in enumerate(poses[:cols]):
            sheet.alpha_composite(render_frame(S, scale, facing, pose, mannequin), (c * cell, r * cell))
        m = MOTION.get(clip, {})
        atlas["rows"].append({"row": r, "facing": facing, "clip": clip, "frames": len(poses),
                              "ticks": m.get("ticks", [8] * len(poses)), "hit_frame": m.get("hit_frame"),
                              "mirror_for": "left" if facing == "side" else None})
    return sheet, atlas


# ============================================================================ portraits
# Every number below is a hand-placed row profile: (y, half-width) or (y, x) tables.
# v0.3 framing: the head fills ~70% of the 80x96 bust (58 px wide), eyes are 9-11 px, hair overflows
# the head profile and carries four tones with a rim light.
HEAD_HW = [(2, 8), (4, 16), (7, 22), (11, 25.5), (16, 27.5), (22, 28.8), (30, 29.2), (38, 29), (44, 28), (49, 26.2),
           (54, 23.5), (58, 19.5), (62, 14.5), (65, 9.5), (67, 5.5), (68, 2.5)]
HEAD_CX = [(2, 41.0), (30, 41.4), (50, 42.4), (68, 43.4)]
NECK = [(62, 32.0, 50.0), (70, 31.6, 51.0), (76, 31.0, 52.4), (80, 30.0, 53.6)]
SHOULDER_HW = [(76, 10), (78, 16), (80, 23), (83, 30), (87, 36), (92, 39), (96, 40)]


def head_profile(scale_w=1.0, y_shift=0):
    return [(y + y_shift, interp_profile(HEAD_CX, y), interp_profile(HEAD_HW, y) * scale_w) for y in range(2, 69)]


def draw_bust(d, S, emo, ox=8, oy=0):
    skin, hair, top, acc, eye = S["skin"], S["hair"], S["torso"], S["accent"], S["eye"]
    hs = S["hair_style"]
    sh_scale = S["mods"].get("shoulder", 1.0)
    X = lambda x: ox + x
    Y = lambda y: oy + y

    def prof(rows, fam, kind, rid, far=False):
        d.profile([(Y(y), X(cx), hw) for (y, cx, hw) in rows], fam, kind, rid, far)

    def px(x, y, c):
        d.fixed(X(x), Y(y), c)

    # --- torso, sloping shoulders ------------------------------------------------------------
    torso = [(y, 40.5 + 1.5 * (y - 76) / 20, min(40, interp_profile(SHOULDER_HW, y) * sh_scale)) for y in range(76, 96)]
    torso_kind = ("cloth", S.get("torso_off", 0))
    if S.get("cape"):
        prof([(y, 40.5, min(40, interp_profile(SHOULDER_HW, y) * sh_scale + 4)) for y in range(78, 96)], S["cape"], ("cloth", 1), "cape", far=True)
    prof(torso, top, torso_kind, "torso")
    if S["accent_type"] == "sash":
        d.capsule((X(14), Y(84)), (X(62), Y(96)), 2.6, 3.2, acc, "cloth", "sash")
    elif S["accent_type"] == "trim":
        d.capsule((X(41), Y(79)), (X(41), Y(96)), 5.0, 6.5, acc, "cloth", "trim")
        d.capsule((X(41), Y(80)), (X(41), Y(96)), 2.4, 3.4, top, torso_kind, "torso2")
    elif S["accent_type"] == "scarf":
        prof([(y, 41, interp_profile([(72, 12), (76, 20), (82, 24), (86, 22)], y)) for y in range(72, 87)], acc, "cloth", "scarf")
    if S["pauldron"]:
        for cx, rid in ((9, "pL"), (71, "pR")):
            rows = [(y, cx + (0.5 if rid == "pR" else -0.5) * (y - 80) / 8, interp_profile([(80, 2), (82, 7), (85, 10), (90, 11.5), (96, 12)], y)) for y in range(80, 96)]
            prof(rows, S["pauldron"], "metal", rid)
    # --- hair behind the head -----------------------------------------------------------------
    if hs == "ponytail":
        rows = [(y, 9 + 4.0 * math.sin((y - 28) / 64 * math.pi), interp_profile([(28, 3), (36, 6.5), (50, 7.5), (70, 6), (86, 4), (94, 2)], y)) for y in range(28, 95)]
        prof(rows, hair, "hair", "tail", far=True)
    if hs == "long":
        rows = [(y, 41, interp_profile([(26, 22), (40, 30), (60, 34), (80, 36), (96, 36)], y)) for y in range(26, 96)]
        prof(rows, hair, "hair", "hairback", far=True)
    # --- neck and head --------------------------------------------------------------------------
    for (y0, l0, r0), (y1, l1, r1) in zip(NECK, NECK[1:]):
        for y in range(y0, y1 + 1):
            t = (y - y0) / (y1 - y0)
            d.span(Y(y), X(l0 + (l1 - l0) * t), X(r0 + (r1 - r0) * t), skin, "skin", "neck")
    prof(head_profile(), skin, "skin", "head")
    prof([(y, 11.5 + 0.35 * (y - 36), interp_profile([(36, 1), (38, 2.6), (43, 3.4), (49, 2.6), (52, 1)], y)) for y in range(36, 53)], skin, "skin", "ear")

    # --- hair and headgear ----------------------------------------------------------------------
    def cap(extra=3.5, y_top=0, y_bot=34, lift=4):
        return [(y, cx, hw + extra) for (y, cx, hw) in head_profile(1.0, -lift) if y_top <= y <= y_bot]

    def locks(spec):
        for x, y_top, ln, hw in spec:
            d.lock(X(x), Y(y_top), ln, hw, hair, "hair", "hair")

    def spikes(spec):
        for x, y, ln, lean in spec:
            d.spike(X(x), Y(y), ln, hair, "hair", "hair", lean=lean)

    if hs in ("short", "ponytail", "long"):
        prof(cap(), hair, "hair", "hair")
        locks([(20, 32, 9, 3.8), (29, 34, 13, 4.6), (39, 33, 10, 4.2), (50, 34, 16, 5.2), (60, 33, 12, 4.4), (68, 31, 7, 3.0)])
        spikes([(22, 0, 3, -0.8), (31, 0, 2, 0.3), (46, 0, 3, 0.6), (56, 1, 2, 1.0)])
        prof([(y, 12.0 - 0.3 * (y - 30), 3.4) for y in range(30, 56)], hair, "hair", "hairside")
        if hs == "short":
            prof([(y, 69 + 0.35 * (y - 30), 3.0) for y in range(30, 48)], hair, "hair", "hairsideR")
    elif hs == "hood":
        hood = [(y, cx + 0.5, hw + 8 + max(0, (y - 56)) * 0.6) for (y, cx, hw) in head_profile(1.0, -4) if y <= 82]
        prof([(y, cx, hw) for (y, cx, hw) in hood if y >= 0], top, "cloth", "hood")
        face = [(y, cx + 0.8, hw * 0.88) for (y, cx, hw) in head_profile() if y >= 26]
        prof(face, skin, "skin", "face")
        prof([(y, cx + 0.8, hw * 0.88) for (y, cx, hw) in head_profile() if 26 <= y <= 30], hair, "hair", "hairH")
        locks([(26, 30, 5, 2.4), (37, 31, 7, 3.0), (48, 30, 5, 2.6), (58, 31, 6, 2.4)])
    elif hs == "hat":
        prof(cap(extra=3.0, y_top=12), hair, "hair", "hair")
        locks([(24, 33, 9, 3.6), (35, 34, 12, 4.2), (47, 33, 14, 4.8), (58, 33, 9, 3.6)])
        prof([(y, 12.0 - 0.3 * (y - 30), 3.4) for y in range(30, 52)], hair, "hair", "hairside")
        brim = [(y, 41 + (y - 14) * 1.3, interp_profile([(12, 22), (14, 38), (17, 44), (20, 40), (23, 26)], y)) for y in range(12, 24)]
        prof(brim, top, "cloth", "brim")
        cone = [(13 - i, 41 - 3 - ((i / 13) ** 1.6) * 16, max(0.8, 24 * (1 - i / 13) ** 0.9)) for i in range(14)]
        prof(cone, top, "cloth", "cone")
        d.capsule((X(12), Y(13)), (X(70), Y(13)), 1.4, 1.4, acc, "cloth", "band")

    # --- face --------------------------------------------------------------------------------------
    brows, eyes, mouth = emo
    hl, sk2, sk3 = CREAM, C(skin, 2), C(skin, 3)
    for ex, ew, side_ in ((22, 9, "L"), (44, 11, "R")):
        ey = 38 - (1 if eyes == "wide" else 0)
        h = {"open": 7, "wide": 9, "half": 4, "closed": 0, "happy": 0}[eyes]
        if h:
            for yy in range(h):                      # almond white
                inset = 2 if yy in (0, h - 1) else (1 if yy in (1, h - 2) else 0)
                d.span(Y(ey + yy), X(ex + inset), X(ex + ew - 1 - inset), "ink", ("cloth", -1), "eyeW" + side_)
            iw = 5 if ew > 9 else 4
            ix = ex + ew - iw - 2
            d.rect(X(ix), Y(ey + 1), X(ix + iw - 1), Y(ey + h - 2), eye, "eye", "iris" + side_)
            d.rect(X(ix + iw // 2), Y(ey + 2), X(ix + iw // 2 + (1 if iw > 4 else 0)), Y(ey + h - 2), "ink", ("cloth", 3), "pupil" + side_)
            px(ix, ey + 1, hl)
            px(ix + 1, ey + 1, hl)
            for k in range(ew):                      # upper lid, two rows thick toward the outer corner
                px(ex + k, ey - 1, INKD)
                if k >= ew // 2:
                    px(ex + k, ey - 2, INKD)
            px(ex + ew, ey - 1, INKD)
            px(ex + ew, ey, INKD)
            for k in range(2, ew - 1):               # lower lid shade
                px(ex + k, ey + h, sk2)
        elif eyes == "closed":
            for k in range(ew):
                px(ex + k, ey + 3 + (1 if k in (0, ew - 1) else 0), INKD)
                px(ex + k, ey + 4 + (1 if k in (0, ew - 1) else 0), sk2)
        else:                                        # happy arcs
            for k in range(ew):
                dy = 2 if k in (0, ew - 1) else 1 if k in (1, ew - 2) else 0
                px(ex + k, ey + 1 + dy, INKD)
                px(ex + k, ey + 2 + dy, sk2)
        by = 31
        for k in range(ew + 2):                      # brows: arched, two rows, tilt by emotion
            arch = 1 if k in (0, ew + 1) else 0
            if brows == "angry":
                yy = by + (k // 4 if side_ == "L" else (ew + 1 - k) // 4)
            elif brows == "sad":
                yy = by + ((ew + 1 - k) // 4 if side_ == "L" else k // 4)
            elif brows == "raised":
                yy = by - 3 + arch
            else:
                yy = by + arch
            d.rect(X(ex - 1 + k), Y(yy), X(ex - 1 + k), Y(yy + 1), hair, ("hair", 1), "brow" + side_)
    for nx, ny in ((56, 44), (56, 45), (57, 46), (57, 47), (57, 48), (58, 49), (58, 50), (58, 51), (59, 52), (59, 53)):
        px(nx, ny, sk2)                              # nose bridge on the lit side
    for nx, ny in ((58, 54), (57, 54), (56, 54), (59, 54)):
        px(nx, ny, sk3)                              # nostril shadow
    px(55, 51, C(skin, 0))                           # nose tip light
    mx, my = 43, 60
    if mouth == "closed":
        for k in range(10):
            px(mx + k, my + (1 if k in (0, 9) else 0), INKD)
        for k in range(1, 9):
            px(mx + k, my + 2, sk2)
    elif mouth == "smile":
        for k in range(12):
            px(mx - 1 + k, my - (1 if k in (0, 11) else 0), INKD)
        for k in range(1, 11):
            px(mx - 1 + k, my + 1, sk2)
    elif mouth == "frown":
        for k in range(10):
            px(mx + k, my - 1 + (1 if k in (0, 9) else 0) + (1 if k in (1, 8) else 0), INKD)
    elif mouth == "open":
        d.rect(X(mx + 1), Y(my - 1), X(mx + 8), Y(my + 4), "ink", ("cloth", 3), "mouth")
        d.rect(X(mx + 2), Y(my - 1), X(mx + 7), Y(my), "ink", ("cloth", -1), "teeth")
        px(mx + 1, my + 4, sk3)
        px(mx + 8, my + 4, sk3)
    elif mouth == "grin":
        for k in range(12):
            px(mx - 1 + k, my + 1 - (1 if k in (0, 11) else 0), INKD)
        d.rect(X(mx + 1), Y(my - 1), X(mx + 8), Y(my), "ink", ("cloth", -1), "teeth")
    elif mouth == "small":
        for k in range(4):
            px(mx + 3 + k, my, INKD)
    for k in range(3):
        px(46 + k, 65, sk2)                          # chin crease


EMOTIONS = {
    "neutral": ("neutral", "open", "closed"), "happy": ("neutral", "happy", "smile"),
    "sad": ("sad", "half", "frown"), "angry": ("angry", "open", "frown"),
    "shocked": ("raised", "wide", "open"), "thinking": ("neutral", "half", "small"),
    "confused": ("raised", "open", "small"), "tired": ("neutral", "half", "closed"),
    "scared": ("sad", "wide", "open"), "determined": ("angry", "half", "closed"),
}


def draw_minimug(d, S):
    skin, hair, top = S["skin"], S["hair"], S["torso"]
    rows = [(y, 16.0, interp_profile([(26, 6), (28, 11), (31, 14)], y)) for y in range(26, 32)]
    d.profile(rows, top, "cloth", "torso")
    d.rect(13, 22, 18, 27, skin, "skin", "neck")
    d.profile(head_rows(16.0, 4, 21, 9.2, 0.35), skin, "skin", "head")
    hs = S["hair_style"]
    if hs == "hood":
        d.profile([(y - 2, cx, hw + 2.5) for (y, cx, hw) in head_rows(16.0, 4, 23, 9.2, 0.1)], top, "cloth", "hood")
        d.profile([(y, cx, hw * 0.85) for (y, cx, hw) in head_rows(16.0, 4, 21, 9.2, 0.35) if y >= 11], skin, "skin", "face")
    else:
        d.profile([(y - 1, cx, hw + 0.8) for (y, cx, hw) in head_rows(16.0, 4, 21, 9.2, 0.35)[:9]], hair, "hair", "hair")
        for x, ln, hw in ((9, 2, 1.0), (13, 3, 1.4), (18, 2, 1.2), (22, 3, 1.4)):
            d.lock(x, 12, ln, hw, hair, "hair", "hair")
        if hs == "hat":
            d.profile([(5, 16.5, 14), (6, 17.0, 12)], top, "cloth", "brim")
            d.profile([(4 - i, 15.5 - i * 0.3, max(0.6, 8 * (1 - i / 6))) for i in range(6)], top, "cloth", "cone")
        if hs == "ponytail":
            d.capsule((27, 12), (28, 24), 2.0, 1.2, hair, "hair", "tail", far=True)
    for ex, ew in ((10, 3), (17, 4)):
        d.rect(ex, 15, ex + ew - 1, 17, "ink", ("cloth", -1), "eyeW")
        d.rect(ex + ew - 2, 15, ex + ew - 1, 17, S["eye"], "eye", "iris")
        d.fixed(ex + ew - 1, 16, INKD)
        for k in range(ew):
            d.fixed(ex + k, 14, INKD)
    for k in range(3):
        d.fixed(15 + k, 21, INKD)


def build_portrait_sheet(S):
    cell = 96
    names = list(EMOTIONS)
    cols = 5
    sheet = Image.new("RGBA", (cols * cell, 2 * cell + 32), (0, 0, 0, 0))
    atlas = {"cell": cell, "content": [80, 96], "frames": {}}
    for i, name in enumerate(names):
        d = Doll(cell, cell)
        draw_bust(d, S, EMOTIONS[name])
        x, y = (i % cols) * cell, (i // cols) * cell
        sheet.alpha_composite(render(d, "portrait"), (x, y))
        atlas["frames"][name] = {"x": x + 8, "y": y, "w": 80, "h": 96}
    d = Doll(32, 32)
    draw_minimug(d, S)
    sheet.alpha_composite(render(d, "map"), (0, 2 * cell))
    atlas["minimug"] = {"x": 0, "y": 2 * cell, "w": 32, "h": 32}
    return sheet, atlas


# ============================================================================ tiles, rings
def build_tiles():
    specs = [("grass", "jade"), ("dirt", "umber"), ("stone", "slate"), ("water", "cerulean")]
    sheet = Image.new("RGBA", (32 * len(specs), 32), (0, 0, 0, 0))
    for i, (name, fam) in enumerate(specs):
        img = Image.new("RGBA", (32, 32), C(fam, 1) + (255,))
        px = img.load()
        base, shade, light = C(fam, 1), C(fam, 2), C(fam, 0)
        rnd = i * 7919 + 13
        if name == "grass":
            for k in range(16):
                rnd = (rnd * 1103515245 + 12345) & 0x7FFFFFFF
                x, y = rnd % 30, (rnd // 31) % 29
                px[x, y + 1] = shade + (255,)
                px[x + 1, y] = shade + (255,)
                px[x + 1, y + 1] = shade + (255,)
        elif name == "dirt":
            for k in range(12):
                rnd = (rnd * 1103515245 + 12345) & 0x7FFFFFFF
                x, y = rnd % 28, (rnd // 30) % 31
                for dx in range(2 + (rnd % 3)):
                    px[x + dx, y] = shade + (255,)
        elif name == "stone":
            for y in range(32):
                for x in range(32):
                    row = y // 8
                    if y % 8 == 7 or (x + (8 if row % 2 else 0)) % 16 == 15:
                        px[x, y] = shade + (255,)
                    elif y % 8 == 0 and (x + (8 if row % 2 else 0)) % 16 != 15:
                        px[x, y] = C(fam, 1) + (255,)
        elif name == "water":
            for y in range(32):
                for x in range(32):
                    band = ((x + y) // 8) % 2
                    if band and (x % 2) == (y % 2):
                        px[x, y] = shade + (255,)
            for x in range(3, 29):
                if (x // 3) % 2 == 0:
                    px[x, 9] = light + (255,)
                    px[x - 1, 23] = light + (255,)
        sheet.paste(img, (i * 32, 0))
    return sheet


def build_rings():
    fams = STYLE["palette"]["faction"]
    order = ["player", "enemy", "ally", "neutral"]
    sheet = Image.new("RGBA", (32 * len(order), 32), (0, 0, 0, 0))
    for i, who in enumerate(order):
        d = Doll(32, 32)
        cx, cy = 16.0, 30.2
        for x in range(32):
            for y in range(26, 32):
                e = ((x + 0.5 - cx) / 9.0) ** 2 + ((y + 0.5 - cy) / 2.8) ** 2
                e2 = ((x + 0.5 - cx) / 6.4) ** 2 + ((y + 0.5 - cy) / 1.3) ** 2
                if e <= 1.0 and e2 > 1.0:
                    d.put(x, y, fams[who], "metal", "ring")
        sheet.alpha_composite(render(d, "map"), (i * 32, 0))
    return sheet


# ============================================================================ output helpers
def upscale(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


def save_img(img, path):
    """Mandatory rule (user, 2026-11-14): pixel-art images are saved as .png. Alpha is flattened onto
    the key colour; q100 / 4:4:4 keeps damage small; palettes are validated in memory before saving."""
    path = Path(path).with_suffix(".png")
    flat = Image.new("RGB", img.size, KEY)
    flat.paste(img, mask=img.split()[3] if img.mode == "RGBA" else None)
    save_png(flat, path)
    return path


def palette_report(img, budget, label):
    cols = {c for n, c in img.getcolors(img.width * img.height) if c[3] > 0}
    flag = "OK" if len(cols) <= budget else f"OVER by {len(cols) - budget}"
    print(f"  {label}: {len(cols)} colours (budget {budget}) {flag}")
    return len(cols)


def gif_from_row(sheet, cell, row, frames, ticks, path, scale=4, bg=None, ring=None):
    imgs = []
    for c in range(frames):
        fr = sheet.crop((c * cell, row * cell, (c + 1) * cell, (row + 1) * cell))
        canvas = Image.new("RGBA", (cell, cell), (bg or INK[6]) + (255,))
        if ring is not None:
            canvas.alpha_composite(ring)
        canvas.alpha_composite(fr)
        imgs.append(upscale(canvas, scale).convert("P", palette=Image.ADAPTIVE))
    durs = [int(t * 1000 / 60) for t in ticks[:frames]]
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=durs, loop=0, disposal=2)


def build_showcase(chars, sheets, tiles, rings):
    W, H = 640, 360
    bg = Image.new("RGBA", (W, H), INK[6] + (255,))
    for ty in range(2):
        for tx in range(W // 32):
            k = (tx + ty) % 3
            bg.alpha_composite(tiles.crop((k * 32, 0, k * 32 + 32, 32)), (tx * 32, 112 + ty * 32))
    ring_p, ring_e = rings.crop((0, 0, 32, 32)), rings.crop((32, 0, 64, 32))
    x = 16
    for name in chars:
        port, _ = sheets[name]["portrait"]
        bg.alpha_composite(port.crop((0, 0, 96, 96)), (x - 8, 8))
        bg.alpha_composite(port.crop((0, 192, 32, 224)), (x + 88, 72))
        ms, _ = sheets[name]["map"]
        for i, (row, col, ry) in enumerate(((0, 0, 112), (1, 0, 112), (2, 2, 112))):
            bg.alpha_composite(ring_p, (x + i * 40, ry))
            bg.alpha_composite(ms.crop((col * 32, row * 32, col * 32 + 32, row * 32 + 32)), (x + i * 40, ry))
        bg.alpha_composite(ring_e, (x + 40, 144))
        bg.alpha_composite(ms.crop((0, 5 * 32, 32, 6 * 32)), (x + 40, 144))          # side idle as enemy
        bg.alpha_composite(ring_p, (x + 80, 144))
        bg.alpha_composite(ms.crop((2 * 32, 7 * 32, 3 * 32, 8 * 32)), (x + 80, 144))  # side attack contact
        bs, _ = sheets[name]["battle"]
        bg.alpha_composite(bs.crop((0, 0, 64, 64)), (x - 4, 196))
        bg.alpha_composite(bs.crop((2 * 64, 64, 3 * 64, 128)), (x + 60, 196))
        for j, emo in enumerate(("happy", "angry", "shocked")):
            idx = list(EMOTIONS).index(emo)
            fx, fy = (idx % 5) * 96, (idx // 5) * 96
            bg.alpha_composite(port.crop((fx + 8, fy, fx + 88, fy + 96)).resize((40, 48), Image.NEAREST), (x + j * 44, 288))
        x += 160
    return bg


def build_mannequin_sheet(chars):
    """Template bodies with one colour per limb: idle, walk 1, attack contact, side idle; map and battle."""
    cell_w = 4 * 64 + 4 * 32 + 16
    img = Image.new("RGBA", (cell_w, 64 * len(chars)), INK[5] + (255,))
    for r, name in enumerate(chars):
        S = CHARS[name]
        x = 0
        for scale, cell in (("map", 32), ("battle", 64)):
            for facing, pose in (("down", CLIPS["idle"][0]), ("down", CLIPS["walk"][0]), ("down", CLIPS["attack"][2]), ("side", CLIPS["walk"][0])):
                fr = render_frame(S, scale, facing, pose, mannequin=True)
                img.alpha_composite(fr, (x, r * 64 + (64 - cell)))
                x += cell
            x += 8
    return img


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--chars", default=",".join(CHARS))
    a = ap.parse_args(argv)
    chars = [c for c in a.chars.split(",") if c]
    OUT.mkdir(parents=True, exist_ok=True)
    tiles = build_tiles()
    save_img(tiles, OUT / "tiles_sample.png")
    rings = build_rings()
    save_img(rings, OUT / "team_rings.png")
    save_img(upscale(build_mannequin_sheet(chars), 3), OUT / "mannequins_3x.png")
    budgets = {k: v.get("max_colors", 16) for k, v in STYLE["figures"].items() if isinstance(v, dict)}
    sheets = {}
    for name in chars:
        S = CHARS[name]
        ms, ma = build_sheet(S, "map", STYLE["sheets"]["map"]["rows"], STYLE["sheets"]["map"]["facings"])
        bs, ba = build_sheet(S, "battle", STYLE["sheets"]["battle"]["rows"], ["down"])
        ps, pa = build_portrait_sheet(S)
        print(name)
        for tag, img, atlas, kind in (("map", ms, ma, "map_unit"), ("battle", bs, ba, "battle_unit"), ("portrait", ps, pa, "portrait")):
            atlas["colours"] = palette_report(img, budgets[kind], tag)
            atlas["file"] = f"{name}_{tag}.png"
            atlas["key_color"] = "#FF00FF"
            save_img(img, OUT / f"{name}_{tag}.png")
            (OUT / f"{name}_{tag}.json").write_text(json.dumps(atlas, indent=2))
        sheets[name] = {"map": (ms, ma), "battle": (bs, ba), "portrait": (ps, pa)}
        ring = rings.crop((0, 0, 32, 32))
        gif_from_row(ms, 32, 0, 2, MOTION["idle"]["ticks"], OUT / f"{name}_idle.gif", ring=ring)
        gif_from_row(ms, 32, 1, 4, MOTION["walk"]["ticks"], OUT / f"{name}_walk.gif", ring=ring)
        gif_from_row(ms, 32, 2, 5, MOTION["attack"]["ticks"], OUT / f"{name}_attack.gif", ring=ring)
        gif_from_row(ms, 32, 6, 4, MOTION["walk"]["ticks"], OUT / f"{name}_walk_side.gif", ring=ring)
        gif_from_row(bs, 64, 1, 5, MOTION["attack"]["ticks"], OUT / f"{name}_battle_attack.gif", scale=3)
        gif_from_row(bs, 64, 2, 6, MOTION["critical"]["ticks"], OUT / f"{name}_battle_crit.gif", scale=3)
    show = build_showcase(chars, sheets, tiles, rings)
    save_img(show, OUT / "showcase_1x.png")
    save_img(upscale(show, 2), OUT / "showcase_2x.png")
    save_img(upscale(show, 4).crop((0, 0, 1280, 720)), OUT / "showcase_4x_crop.png")
    print("showcase written:", OUT / "showcase_2x.png")


if __name__ == "__main__":
    main()
