#!/usr/bin/env python3
"""bt_build.py - builds the layered cast sheets, the colour-coded body templates and the checks.

    python bt_build.py [out_dir] [key ...]      default: graphics/new_character/cast_v13, all 18
    python bt_build.py --templates [out_dir]    default: graphics/battle_templates
    add --tall to either for longer legs, trunk and arms (taller option shown in cast_v4); give an out_dir with it
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bt_core as core                   # noqa: E402
import bt_paint as pt                    # noqa: E402
import bt_style as st                    # noqa: E402
import bt_cast
import bt_fluid                           # noqa: E402
import bt_moves as mv                    # noqa: E402
from bt_core import CW, CH, GROUND, ANCHOR_X, F, mix   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "graphics"
BG = (62, 54, 80)
KEY = (255, 0, 255)
INK = pt.INK
ROWS = ("Idle", "Normal attack", "Critical", "Dodge", "Hurt", "Death")


def master_colours():
    d = json.loads((ROOT / "master_palette.json").read_text(encoding="utf-8"))
    return {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for ramp in d.values() for c in ramp}


# ------------------------------------------------------------------------------------------------------ clips
def motion(spec, poses, loop=False, rate=1.0):
    """Per frame: the lagged velocity of the shoulders (cloth and hair trail it) and which side of an edged weapon leads."""
    solved = [core.solve(spec["body"], p) for p in poses]
    necks = [J["neck"] for J in solved]
    air = [not p["plant"] for p in poses]
    rest = poses[0]["w"]
    out, v, lead = [], (0.0, 0.0), None
    for i, p in enumerate(poses):
        k = i - 1 if (i or loop) else 0
        d = ((necks[i][0] - necks[k][0]) * rate, (necks[i][1] - necks[k][1]) * rate)       # rate: frames per old frame
        keep = 0.5 ** (1.0 / rate)
        v = (max(-8.0, min(8.0, v[0] * keep + d[0] * 1.5 * (1 - keep))), max(-8.0, min(8.0, v[1] * keep + d[1] * 1.5 * (1 - keep))))
        w, w0 = p["w"], poses[k]["w"]
        if w is not None and w0 is not None:
            turn = (w - w0 + 180.0) % 360.0 - 180.0
            if abs(turn) > 14:
                lead = turn > 0
            elif rest is not None and abs((w - rest + 180.0) % 360.0 - 180.0) < 10:
                lead = None
        extra = {}
        if not loop and "air_lift" not in p:                               # hair and skirts: up while falling, still up on landing
            if air[i] and d[1] > 1.5:
                extra["air_lift"] = min(1.0, 0.55 + d[1] / 12.0)
            elif air[i] and d[1] > -1.5 and i:
                extra["air_lift"] = 0.55                                    # the top of a leap
            elif i and air[k] and not air[i]:
                extra["air_lift"] = 0.45
        if not loop and rate == 1.0:                        # squash and late heads last one frame: not in fluid rows
            rise = necks[k][1] - necks[i][1]
            if air[i] and rise > 2.5:                                      # launching: stretch, the head trails below
                extra.update(stretch=0.9, lag_head=1)
            elif i and air[k] and not air[i]:                              # landing: squash, the head still above
                extra.update(stretch=-1.0, lag_head=-1)
            if abs(d[0]) > 5.5 and not air[i]:                             # a burst forward or back: the head arrives late
                extra["lag_head_x"] = -1 if d[0] > 0 else 1
        out.append((v, lead, extra))
    return settled(spec, poses, out)


def settled(spec, poses, out, most=0.65):
    """No effect may blink: loose things rise at most `most` a frame, and a lord's cape never takes a shape for one frame."""
    before = 0.0
    for p, (_, _, extra) in zip(poses, out):
        if "air_lift" in extra:
            extra["air_lift"] = min(extra["air_lift"], before + most)
        before = p.get("air_lift", extra.get("air_lift", 0.0))
    lifts = [p.get("air_lift", e.get("air_lift", 0.0)) for p, (_, _, e) in zip(poses, out)]
    for i in range(1, len(lifts) - 1):                                   # nor drop for a single frame
        either = min(lifts[i - 1], lifts[i + 1])
        if either - lifts[i] >= 0.35 and "air_lift" not in poses[i]:
            out[i][2]["air_lift"] = lifts[i] = either
    if spec.get("key") in bt_cast.LORDS:
        states = [pt.cape_state(p.get("air_lift", e.get("air_lift", 0.0)), v) for p, (v, _, e) in zip(poses, out)]
        for i in range(1, len(states) - 1):
            if states[i - 1] == states[i + 1] != states[i]:
                states[i] = states[i - 1]
        for state, (_, _, extra) in zip(states, out):
            extra["cape_state"] = state
    return out


def clip(spec, poses, loop=False, rate=1.0, **opts):
    """Render a row; cloth and hair react to how the body moved over the last frames."""
    out = []
    n = len(poses)
    for i, (p, (vel, lead, extra)) in enumerate(zip(poses, motion(spec, poses, loop, rate))):
        phase = 2 * math.pi * i / n if loop else i * 0.9 / rate
        out.append(pt.render(spec, mix(p, lead=lead, **extra), phase, 0.0, dict(opts, vel=vel, calm=0.55 if loop else 1.0))[0])
    return out


def flash(frame, mode):
    a = frame.copy()
    body = a[..., 3] > 0
    if mode == "white":
        a[body, :3] = pt.M["fx"][0]
        return a
    pad = np.pad(body, 1)
    edge = body & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    lum = frame[..., 0] * 0.3 + frame[..., 1] * 0.6 + frame[..., 2] * 0.1
    a[body, :3] = pt._h("#571B2C")
    a[body & (lum > 110), :3] = pt._h("#7F292D")
    a[edge, :3] = pt._h("#CE4546")
    return a


def burst(frame, stage):
    """Impact mark in front of the body: a connected star, then a broken ring."""
    ys, xs = np.nonzero(frame[..., 3])
    cx, cy = int(xs.max()) + 1, int(ys.min() + 0.36 * (ys.max() - ys.min()))
    e = ("star", 0, 0, 4) if stage == 0 else ("ring", 0, 0, 5)
    px, _ = pt.fx_pixels({}, e, {"origin": (0, 0)}, (cx, cy), (cx, cy), None)
    a = frame.copy()
    for (x, y), c in px.items():
        if 0 <= x < CW and 0 <= y < CH:
            a[y, x] = c + (255,)
    pt.despeckle(a)
    return a


def with_shadow(spec, frame, pose):
    a = frame.copy()
    pt.shadow(a, core.solve(spec["body"], pose), pose)
    return a


def outlined(a, px, table):
    """A loose object on the canvas with its own ink edge; only empty pixels take the edge."""
    px = {p: table.get(c, c) for p, c in px.items() if 0 <= p[0] < CW and 0 <= p[1] < GROUND + 1}
    for x, y in px:
        for dx, dy in pt.N4:
            q = (x + dx, y + dy)
            if q not in px and 0 <= q[0] < CW and 0 <= q[1] < GROUND + 1 and not a[q[1], q[0], 3]:
                a[q[1], q[0]] = INK + (255,)
    for (x, y), c in px.items():
        a[y, x] = c + (255,)


def weapon_at(spec, grip, angle):
    kind = spec["weapon"]
    if kind == "bow":
        return pt.bow_pixels(pt.sized(spec), grip, angle, (0, 0), 0.0, False)[0]
    return pt.weapon_pixels(pt.sized(spec), kind, grip, angle)[0]


def resting(spec, style, x0, w):
    """Where the dropped weapon ends up beside the body: (grip point, angle)."""
    right = style == "thrown"
    wx = x0 + w + 3 if right else x0 - 6
    if spec["weapon"] == "bow":
        return (wx + 6, GROUND - 4), 90
    angle = 0 if right else 180
    px = weapon_at(spec, (0, 0), angle)
    mx, my = min(p[0] for p in px), max(p[1] for p in px)
    length = max(p[0] for p in px) - mx
    left = wx if right else x0 - length - 2
    return (left - mx, GROUND - 2 - my), angle


def falling_pixels(spec, pose, rest, share):
    """The weapon `share` of the way from the hand to where it will lie, tumbling."""
    J = core.solve(spec["body"], pose)
    hand = J["af" if spec["weapon"] == "bow" else "an"][2]
    (gx, gy), final = rest
    start = pose["w"] if pose["w"] is not None else pt.CARRY.get(spec["weapon"], 0)
    angle = start + ((final - start + 180.0) % 360.0 - 180.0) * share + 70.0 * math.sin(math.pi * share)      # it tumbles
    grip = (hand[0] + (gx - hand[0]) * share, hand[1] + (gy - hand[1]) * share ** 1.5)
    px = weapon_at(spec, grip, angle)
    low = max(p[1] for p in px)
    if low > GROUND - 2:
        px = {(x, y - (low - GROUND + 2)): c for (x, y), c in px.items()}
    return px


def falls(spec, pose, rest, i):
    """How far along its fall the weapon is in death frame i: the usual share, or further until it is clear of the head."""
    neck = core.solve(spec["body"], pose)["neck"]
    share = (0.30, 0.72)[i]
    while share < 0.92:
        px = falling_pixels(spec, pose, rest, share)
        if not any(neck[0] - 9 <= x <= neck[0] + 9 and neck[1] - 16 <= y <= neck[1] for x, y in px):
            break
        share += 0.08
    return share


def dropping(frame, spec, pose, rest, share):
    """A death frame with the weapon on its way down."""
    px = falling_pixels(spec, pose, rest, share)
    a = frame.copy()
    layer = np.zeros_like(a)
    outlined(layer, px, spec.get("colours", {}))
    empty = a[..., 3] == 0                                           # the body stays in front of the falling weapon
    shade = empty | np.all(a[..., :3] == INK, axis=2)
    take = (layer[..., 3] > 0) & shade
    a[take] = layer[take]
    pt.despeckle(a)
    return a


def hair_flip(a, spec, head, side):
    """On impact the hair carries on: two locks thrown past the head, up and toward `side` (-1 left, 1 right)."""
    if spec.get("key") == "idris" or spec.get("headgear", ("",))[0] == "wimple" or not head:
        return
    name = spec["hair"][1]
    long_ = any(not t.get("front") for t in pt.looks.HAIR.get(spec["key"], {}).get("tails", []))
    reach = (19.0 if long_ else 8.0) * core.shape()["g"] / 1.6
    xs, ys = [p[0] for p in head], [p[1] for p in head]
    root = ((min(xs) + max(xs)) / 2.0 + side * 1.5, min(ys) + 2.0)
    px = {}
    for angle, share, width in ((-58, 1.0, 2.4 if long_ else 1.8), (-28, 0.72, 1.7 if long_ else 1.3)):
        turn_ = angle if side > 0 else 180 - angle
        mid = core.add(root, core.vec(turn_, reach * share * 0.55))
        tip = core.add(mid, core.vec(turn_ + 34 * side, reach * share * 0.45))
        cells = pt.strand([root, mid, tip], width, 0.55, 0.2)
        px.update({p: pt.M[name][1 if v > -0.25 else 2] for p, (u, v) in cells.items()})
    px = {p: c for p, c in px.items() if 0 <= p[0] < CW and 0 <= p[1] < GROUND and not a[p[1], p[0], 3]}
    outlined(a, px, spec.get("colours", {}))


def lying(spec, base, style):
    """The standing figure laid down (on its back when thrown, on its face when it crumples), weapon dropped beside it.
    Returns (frames, where the weapon rests or None)."""
    # thrown: one arm flung past the head, one knee drawn up; crumpled: curled with the arms in front
    loose = dict(an=(118, .9), af=(-62, .9), ln=(104, .97), lf=(56, .78), torso=-4, head=-10) if style == "thrown" else \
        dict(an=(58, .8), af=(40, .85), ln=(112, .86), lf=(62, .8), torso=14, head=12)
    if spec.get("skirt", ("", ""))[0] == "robe":                       # a long robe lies straight
        loose.update(ln=(96, .99), lf=(82, .99), torso=0)
    pose = mix(base, expr="closed", fx=[], bob=0, draw=0.0, arrow=False, plant=True, shift=(0, 0), lag_head=0, lag_hand=0, **loose)
    body_spec = {k: v for k, v in spec.items() if k not in ("cape", "shield")}
    crops, heads_ = [], []                                       # each crop with the head's pixels in crop coordinates
    if style == "thrown":
        fig, info = pt.render(body_spec, pose, 0, 0, dict(noweapon=True, noshadow=True))
        ys, xs = np.nonzero(fig[..., 3])
        crops = [np.rot90(fig[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 1)] * 2
        wide = int(xs.max() - xs.min() + 1)
        head = [(int(y - ys.min()), int(wide - 1 - (x - xs.min()))) for n, px in info["layers"] if n == "head" for x, y in px]
        heads_ = [head] * 2
    else:                                                       # down on the knees, folding forward until the head rests
        for torso, nod, hands in ((58, 14, (62, .92)), (84, 24, (36, 1.0))):
            slump = mix(pose, torso=torso, head=nod, an=hands, af=(hands[0] - 14, .9), ln=("fk", 112, 178), lf=("fk", 20, 112),
                        expr="closed", shift=(0, 0))
            fig, info = pt.render(spec if "cape" not in spec else body_spec, slump, 0.6, 0, dict(noweapon=True, noshadow=True))
            ys, xs = np.nonzero(fig[..., 3])
            crops.append(fig[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
            heads_.append([(int(x - xs.min()), int(y - ys.min())) for n, px in info["layers"] if n == "head" for x, y in px])
    h, w = crops[-1].shape[:2]
    x0 = ANCHOR_X - w // 2 - (12 if style == "thrown" else -4)
    rest = resting(spec, style, x0, w) if spec.get("weapon") else None
    drop = weapon_at(spec, *rest) if rest else {}
    shield = {}
    if spec.get("shield"):
        rows = pt.shield_rows(spec["shield"][0])
        cells = {(x, y): ch for y, r in enumerate(rows) for x, ch in enumerate(r) if ch != "."}
        flat_ = {(x, y // 2): ch for (x, y), ch in cells.items()}                  # seen edge-on, lying in the grass
        flat_ = pt.paint_codes(flat_, spec["shield"][1], spec.get("shield_trim", "gold"))
        sy = GROUND - 1 - max(p[1] for p in flat_)
        sx = x0 - len(rows[0]) - 3 if style == "thrown" else x0 + w + 3
        shield = {(p[0] + sx, p[1] + sy): c for p, c in flat_.items()}
    frames = []
    for n_, (lift, spread) in enumerate(((3, 0.7), (0, 1.0))):
        if style != "thrown":
            lift = 0
        crop = crops[n_]
        h, w = crop.shape[:2]
        a = np.zeros((CH, CW, 4), np.uint8)
        top = GROUND - h - lift
        table = spec.get("colours", {})
        if spec.get("cape"):                                            # the cape settles around the body
            side = 1 if style == "thrown" else -1
            pt.fallen_cape(a, spec["cape"][0], x0 + w * (0.5 + 0.12 * side), w * (0.30 + 0.14 * spread), 8.0 + 2.5 * (1 - spread), lift,
                           side, table)
        region = a[top:top + h, x0:x0 + w]                                       # the figure over its cloth
        region[crop[..., 3] > 0] = crop[crop[..., 3] > 0]
        for extra in (drop, shield):
            if extra:
                outlined(a, extra, table)
        if n_ == 0:                                                     # the impact: hair carries on past the head
            hair_flip(a, spec, [(x0 + x, top + y) for x, y in heads_[n_]], -1 if style == "thrown" else 1)
        cx, rx = x0 + w // 2, w // 2 + 7
        for y in range(GROUND - 1, GROUND + 2):
            half = int(rx * math.sqrt(max(0.0, 1 - ((y - GROUND) / 1.6) ** 2)))
            for x in range(cx - half, cx + half + 1):
                if 0 <= x < CW and not a[y, x, 3]:
                    a[y, x] = INK + (255,)
        pt.despeckle(a)
        frames.append(a)
    return frames, rest


BUDGET = 32          # colours on a battle figure (effects on top); ART_STYLE.md says 22, tinted outlines need the room


def colour_map(spec, m):
    """One colour mapping for the whole character, taken from the figure pixels of every frame as the sheets draw it (the
    motion extras bring out cloth undersides and cape trims that a still pose does not show)."""
    base = m["guard"]
    hp = mv.hurt_poses(base)
    rows = [(m["idle"], True)] + [(bt_fluid.row(mv, spec, n), False) for n in ("normal", "crit", "dodge")] + [
            ([hp[1], hp[2]], False), ([hp[1]] + mv.death_poses(base, m["death"]), False)]
    fluid = [r[0] for r in rows[1:4]]
    canvases = []
    for poses, loop in rows:
        rate = FLUID_RATE if any(poses is r for r in fluid) else 1.0
        for i, (p, (vel, lead, extra)) in enumerate(zip(poses, motion(spec, poses, loop, rate))):
            phase = 2 * math.pi * i / len(poses) if loop else i * 0.9 / rate
            posed = mix(p, fx=[], lead=lead, **extra)
            canvases.append(pt.render(spec, posed, phase, 0.0, dict(noshadow=True, vel=vel, calm=0.55 if loop else 1.0))[1]["canvas"])
    protect = {INK, pt.M["white"][0], pt.M[spec.get("eyes", "navy")][2]}
    mouth = pt.looks.MOUTHS.get(pt.looks.FACES.get(spec["key"], {}).get("mouth"), [])
    if any(ch == "P" for _, _, ch in mouth):
        protect.add(pt._h(spec.get("lips", "#BC5F64")))             # the budget must not fold painted lips into the skin
    return st.budget(canvases, BUDGET - 2, protect)      # room for an outline shade the merge leaves behind


def build_character(key):
    m = mv.M[key]
    spec = dict(bt_cast.BY_KEY[key])
    spec["colours"] = colour_map(spec, m)
    rows = [clip(spec, m["idle"], loop=True)] + [clip(spec, bt_fluid.row(mv, spec, n), rate=FLUID_RATE) for n in ("normal", "crit", "dodge")]
    base = m["guard"]
    hp = mv.hurt_poses(base)
    raw = [pt.render(spec, p, i * 0.9, 0.0, dict(noshadow=True, vel=(-3.5, 0.5)))[0] for i, p in enumerate(hp)]
    white = burst(with_shadow(spec, flash(raw[0], "white"), hp[0]), 0)
    red = burst(with_shadow(spec, flash(raw[1], "red"), hp[1]), 1)
    rec = clip(spec, [hp[1], hp[2]])
    rows.append([white, red, rec[0], rec[1], rec[1], rows[0][0]])
    dp = mv.death_poses(base, m["death"])
    air = clip(spec, [hp[1]] + dp)[1:]
    ly, rest = lying(spec, base, m["death"])
    if rest:                                                        # the weapon leaves the hand at once and lands beside the body
        air = [dropping(f, spec, p, rest, falls(spec, p, rest, i)) for i, (f, p) in enumerate(zip(air, dp))]
    rows.append([white, red, air[0], air[1], ly[0], ly[1], ly[1]])
    ms = [m["ms"][0]] + [bt_fluid.FRAME_MS] * 3 + [80, 90]
    return spec, [(ROWS[i], fr, ms[i]) for i, fr in enumerate(rows)]


# ------------------------------------------------------------------------------------------------------ timing
# share of the row's base frame time, frame by frame (ART_STYLE.md: hold, then snap)
BEATS = {
    "Normal attack": (1.0, 0.75, 0.6, 1.0, 1.75, 0.7, 0.55, 0.65, 1.6, 1.1, 1.0, 1.1),
    "Critical": (1.0, 0.8, 0.65, 1.0, 1.5, 2.1, 0.75, 0.65, 0.65, 0.55, 2.0, 1.2, 0.9, 0.9, 1.0, 1.2),
    "Dodge": (0.9, 0.75, 0.65, 1.1, 1.35, 1.0),
    "Hurt": (0.75, 0.9, 1.15, 1.25, 1.0, 1.25),
    "Death": (0.75, 0.9, 1.0, 1.15, 1.35, 2.2, 6.0),
}


FLUID = ("Normal attack", "Critical", "Dodge")      # evenly timed rows (bt_fluid)
FLUID_RATE = 1.8                                     # their frames per frame of the old hand-timed rows


def frame_times(label, n, base):
    """Milliseconds for each frame of a row, rounded to the 10 ms a gif can hold."""
    if label in FLUID:
        return [bt_fluid.FRAME_MS] * n
    beats = BEATS.get(label, (1.0,) * n)
    assert len(beats) == n, (label, n)
    return [int(round(base * b / 10.0)) * 10 for b in beats]


# ------------------------------------------------------------------------------------------------------ output
def union(frames, pad=2):
    a = np.zeros((CH, CW), bool)
    for f in frames:
        a |= f[..., 3] > 0
    ys, xs = np.nonzero(a)
    return xs.min() - pad, ys.min() - pad, xs.max() + 1 + pad, ys.max() + 1 + pad


def crop(f, box):
    x0, y0, x1, y1 = box
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    sx0, sy0, sx1, sy1 = max(0, x0), max(0, y0), min(CW, x1), min(CH, y1)
    out[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = f[sy0:sy1, sx0:sx1]
    return out


def over(f, bg):
    out = np.zeros(f.shape[:2] + (3,), np.uint8)
    out[:] = bg
    m = f[..., 3] > 0
    out[m] = f[m, :3]
    return out


def save_sheet(arr, path):
    save_png(Image.fromarray(arr), path)


def up(arr, k):
    return np.repeat(np.repeat(arr, k, 0), k, 1)


def pack(key, spec, rows, out):
    box = union([f for _, fr, _ in rows for f in fr])
    cw, ch = box[2] - box[0], box[3] - box[1]
    cols = max(len(fr) for _, fr, _ in rows)
    sheet = np.zeros((ch * len(rows), cw * cols, 3), np.uint8)
    sheet[:] = KEY
    meta = dict(character=key, title=spec["title"], body=spec["body"], cell=[int(cw), int(ch)],
                anchor=[int(ANCHOR_X - box[0]), int(GROUND - box[1])], key=list(KEY), rows=[])
    used = set()
    for r, (label, fr, ms) in enumerate(rows):
        for i, f in enumerate(fr):
            c = crop(f, box)
            used |= {tuple(int(v) for v in px) for px in np.unique(c[c[..., 3] > 0][:, :3], axis=0)}
            sheet[r * ch:(r + 1) * ch, i * cw:(i + 1) * cw] = over(c, KEY)
        meta["rows"].append(dict(name=label, row=r, frames=len(fr), ms_per_frame=ms, ms=frame_times(label, len(fr), ms)))
    meta["palette"] = sorted("#%02X%02X%02X" % c for c in used)
    save_sheet(sheet, out / f"{key}_sheet.png")
    (out / f"{key}_sheet.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    # labelled 3x preview
    k, top = 3, 20
    img = Image.new("RGB", (cw * k * cols, (ch * k + top) * len(rows)), BG)
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("arial.ttf", 15)
    for r, (label, fr, ms) in enumerate(rows):
        y = r * (ch * k + top)
        d.text((6, y + 2), f"{label}  -  {len(fr)} frames, {ms} ms", fill=(255, 226, 150), font=font)
        for i, f in enumerate(fr):
            img.paste(Image.fromarray(up(over(crop(f, box), BG), k)), (i * cw * k, y + top))
    save_png(img, out / f"{key}_sheet_3x.png")
    gif(rows, box, out / f"{key}_battle.gif")
    return meta, used


def gif(rows, box, path, k=4):
    pal_list = [BG] + sorted(master_colours())
    flat = [v for c in pal_list for v in c] + [0] * (768 - 3 * len(pal_list))
    index = {c: i for i, c in enumerate(pal_list)}
    frames, times = [], []
    idle = rows[0][1][0]
    seq = []
    for label, fr, ms in rows:
        seq += list(zip(fr, frame_times(label, len(fr), ms)))
        if label == "Idle":
            seq += list(zip(fr, frame_times(label, len(fr), ms)))
        elif label != "Death":
            seq.append((idle, 350))
    for f, ms in seq:
        rgb = over(crop(f, box), BG)
        code = rgb[..., 0].astype(np.int64) << 16 | rgb[..., 1].astype(np.int64) << 8 | rgb[..., 2]
        ind = np.zeros(code.shape, np.uint8)
        for c, i in index.items():
            ind[code == (c[0] << 16 | c[1] << 8 | c[2])] = i
        im = Image.fromarray(up(ind, k), "P")
        im.putpalette(flat)
        frames.append(im)
        times.append(ms)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=times, loop=0, optimize=False, disposal=1)


# ------------------------------------------------------------------------------------------------------ layer views and templates
LAYER_COL = {"neck": (80, 150, 165), "head": (102, 190, 203), "torso": (120, 166, 108), "arm_near": (215, 126, 126), "arm_far": (169, 66, 119),
             "leg_near": (84, 137, 177), "leg_far": (40, 53, 132), "weapon": (166, 252, 219), "bow": (166, 252, 219), "offhand": (110, 200, 160),
             "string": (230, 255, 240), "shield": (240, 200, 70), "hair": (230, 120, 40), "hair_back": (170, 90, 30), "braid": (190, 100, 35),
             "beard": (140, 110, 90), "headgear": (250, 240, 150), "cape": (200, 60, 60), "cape_tail": (150, 40, 50), "skirt": (150, 110, 220),
             "mantle": (190, 150, 240), "fur": (220, 220, 200), "scarf": (240, 90, 160), "scarf_tail": (200, 70, 130), "pauldron_near": (240, 240, 90),
             "pauldron_far": (170, 170, 60), "hood": (170, 90, 200), "sash": (250, 120, 60), "knee": (60, 200, 230), "tassel": (255, 80, 80), "quiver": (130, 100, 60), "fist_near": (255, 180, 150), "fist_far": (190, 110, 100),
             "fist_grip": (255, 160, 130), "eyes": (200, 40, 40), "earring": (255, 220, 0), "medallion": (255, 200, 60)}


def label_image(layers, only=None):
    """Colour-coded view of the layer stack, outlined like the mannequin. only = one layer name."""
    canvas = {}
    for name, px in layers:
        if only and name != only:
            continue
        col = LAYER_COL.get(name, (200, 200, 200))
        for p in px:
            for dx, dy in pt.N4:
                q = (p[0] + dx, p[1] + dy)
                if q not in px:
                    canvas[q] = (0, 0, 0)
        for p in px:
            canvas[p] = col
    a = np.zeros((CH, CW, 4), np.uint8)
    for (x, y), c in canvas.items():
        if 0 <= x < CW and 0 <= y < CH:
            a[y, x] = c + (255,)
    return a


def layer_sheet(key, spec, out, k=4):
    m = mv.M[key]
    shots = [("idle", m["idle"][0]), ("strike", m["normal"][5 + mv.LEAD]), ("critical", m["crit"][7 + mv.LEAD])]
    rendered = [(n, pt.render(spec, p, 0.8, 0.5)) for n, p in shots]
    names = []
    for _, (_, info) in rendered:
        names += [n for n, _ in info["layers"] if n not in names]
    box = union([r[0] for _, r in rendered] + [label_image(r[1]["layers"]) for _, r in rendered])
    cw, ch = (box[2] - box[0]) * k, (box[3] - box[1]) * k
    cols = 2 + len(names)
    img = Image.new("RGB", (cols * cw, len(shots) * (ch + 18)), (255, 255, 255))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("arial.ttf", 13)
    for r, (shot, (frame, info)) in enumerate(rendered):
        y = r * (ch + 18)
        cells = [(f"{key} {shot}", frame, BG), ("all layers", label_image(info["layers"]), KEY)]
        cells += [(n, label_image(info["layers"], n), KEY) for n in names]
        for i, (title, a, bg) in enumerate(cells):
            img.paste(Image.fromarray(up(over(crop(a, box), bg), k)), (i * cw, y + 18))
            d.text((i * cw + 3, y + 2), title, fill=(0, 0, 0), font=font)
    save_png(img, out / f"{key}_layers.png")


def template_poses():
    m = mv.M["ilsa"]
    return [("ready", m["idle"][0]), ("wind-up", m["normal"][2 + mv.LEAD]), ("strike", m["normal"][5 + mv.LEAD]), ("crouch", m["crit"][2 + mv.LEAD]),
            ("leap", m["crit"][5 + mv.LEAD]), ("slash", m["crit"][7 + mv.LEAD]), ("dodge", m["dodge"][3]), ("hit", mv.hurt_poses(F(an=(100, .9)))[1]),
            ("thrown", mv.death_poses(F(), "thrown")[0]), ("kneel", mv.death_poses(F(), "crumple")[0])]


def templates(out, k=4):
    """One colour-coded mannequin sheet per body type: the six limb layers plus fists, in ten key poses (png, transparent background) and a JSON of joints."""
    out.mkdir(parents=True, exist_ok=True)
    overview = []
    font = ImageFont.truetype("arial.ttf", 13)
    for body in [b for b in core.BODIES if "." not in b]:          # the shared templates, not the per-character builds
        spec = dict(body=body, skin="fair", hair=("idris", "fair"), torso="slate",
                    arms=[(1.0, "slate")], legs=[(1.0, "slate")], hands="slate")
        frames, joints = [], []
        for name, pose in template_poses():
            p = mix(pose, w=None, wv=False, fx=[])
            _, info = pt.render(spec, p, 0, 0, dict(noshadow=True))
            frames.append(label_image([(n, px) for n, px in info["layers"] if n != "eyes"]))
            J = info["J"]
            joints.append(dict(pose=name, neck=J["neck"], pelvis=J["pelvis"], near_arm=J["an"], far_arm=J["af"], near_leg=J["ln"], far_leg=J["lf"]))
        box = union(frames)
        cw, ch = box[2] - box[0], box[3] - box[1]
        sheet = np.zeros((ch, cw * len(frames), 3), np.uint8)
        sheet[:] = KEY
        for i, f in enumerate(frames):
            sheet[:, i * cw:(i + 1) * cw] = over(crop(f, box), KEY)
        save_sheet(sheet, out / f"{body}_template.png")
        for j in joints:
            for key_, v in j.items():
                if isinstance(v, (list, tuple)):
                    j[key_] = [[a - box[0], b - box[1]] for a, b in v] if isinstance(v[0], (list, tuple)) else [v[0] - box[0], v[1] - box[1]]
        (out / f"{body}_template.json").write_text(json.dumps(dict(body=body, cell=[int(cw), int(ch)], proportions=core.BODIES[body], frames=joints),
                                                              indent=1, default=float), encoding="utf-8")
        overview.append((body, [over(crop(f, box), BG) for f in frames]))
    W = max(sum(f.shape[1] for f in fr) for _, fr in overview) * k
    H = sum(fr[0].shape[0] * k + 18 for _, fr in overview)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = 0
    for body, fr in overview:
        d.text((6, y + 2), f"{body}   ({', '.join(c['title'].split(' - ')[0] for c in bt_cast.CAST if c['body'].split('.')[0] == body)})", fill=(255, 226, 150), font=font)
        x = 0
        for f in fr:
            img.paste(Image.fromarray(up(f, k)), (x, y + 18))
            x += f.shape[1] * k
        y += fr[0].shape[0] * k + 18
    save_png(img, out / "templates_overview.png")
    print("templates:", len(overview), "body types ->", out)


# ------------------------------------------------------------------------------------------------------ checks
def check(key, rows, used, master):
    problems = []
    for label, fr, _ in rows:
        for i, f in enumerate(fr):
            op = f[..., 3] > 0
            p = np.pad(op, 1)
            n = sum(p[1 + dy:1 + dy + CH, 1 + dx:1 + dx + CW].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
            if (op & (n == 0)).sum():
                problems.append(f"{label} {i}: {(op & (n == 0)).sum()} stray pixels")
            if op[:, 0].any() or op[:, -1].any() or op[0].any() or op[-1].any():
                problems.append(f"{label} {i}: touches the canvas edge")
            if op[GROUND + 2:].any():
                problems.append(f"{label} {i}: {op[GROUND + 2:].sum()} pixels below the ground")
    off = used - master
    if off:
        problems.append(f"off-palette colours: {sorted(off)[:5]}")
    return problems


def contact(all_rows, out, k=4):
    """Key frames of every character side by side: idle, strike, critical payoff."""
    tiles = []
    for key, rows in all_rows:
        for lab, idx in (("idle", (0, 0)), ("strike", (1, 5)), ("critical", (2, 7))):
            tiles.append((key, lab, rows[idx[0]][1][idx[1]]))
    W, H = 164, 104
    cols = 9
    img = Image.new("RGB", (cols * W * k, ((len(tiles) + cols - 1) // cols) * H * k), BG)
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("arial.ttf", 14)
    for n, (key, lab, f) in enumerate(tiles):
        c = crop(f, (ANCHOR_X - 52, GROUND - 96, ANCHOR_X - 52 + W, GROUND - 96 + H))
        x, y = (n % cols) * W * k, (n // cols) * H * k
        img.paste(Image.fromarray(up(over(c, BG), k)), (x, y))
        d.text((x + 4, y + 2), f"{key} {lab}", fill=(255, 226, 150), font=font)
    save_png(img, out / "cast_contact.png")


def taller():
    """Optional proportions: about 3 to 4 pixels more height, same heads."""
    for name, B in core.BODIES.items():
        grow = 0.6 if name in ("youth", "elder") else 1.0
        for part, add in (("thigh", 1.3), ("shin", 1.5), ("torso", 1.0), ("uarm", 0.7), ("farm", 0.7)):
            B[part] += add * grow


def guard_inset():
    """The 1 px inset is part of the look: stop if rendering no longer applies it."""
    spec, pose = bt_cast.BY_KEY["darius"], mv.M["darius"]["idle"][0]
    slim_, wide = (len(pt.render(spec, pose, 0, 0, dict(noshadow=True, fat=f))[1]["canvas"]) for f in (False, True))
    if not slim_ < wide - 20:
        raise SystemExit(f"the slim pass is not being applied ({slim_} px against {wide} px without it)")


def main(argv):
    guard_inset()
    if "--tall" in argv:
        argv = [a for a in argv if a != "--tall"]
        if not argv or argv == ["--templates"]:
            raise SystemExit("--tall needs its own out_dir, so the standard sheets are not overwritten")
        taller()
    if argv and argv[0] == "--templates":
        templates(Path(argv[1]) if len(argv) > 1 else ROOT / "battle_templates")
        return
    out = Path(argv[0]) if argv else ROOT / "new_character" / "cast_v13"
    out.mkdir(parents=True, exist_ok=True)
    keys = argv[1:] or [c["key"] for c in bt_cast.CAST]
    master = master_colours()
    report, all_rows = [], []
    for key in keys:
        spec, rows = build_character(key)
        meta, used = pack(key, spec, rows, out)
        layer_sheet(key, spec, out)
        probs = check(key, rows, used, master)
        ys, _ = np.nonzero(rows[0][1][0][..., 3])
        report.append(f"{key:11s} body {spec['body']:9s} cell {meta['cell'][0]:3d}x{meta['cell'][1]:2d}  height {GROUND - ys.min():2d}  "
                      f"colours {len(used):2d}  {'OK' if not probs else '; '.join(probs[:4]) + (f' (+{len(probs) - 4})' if len(probs) > 4 else '')}")
        print(report[-1], flush=True)
        all_rows.append((key, rows))
    contact(all_rows, out)
    if len(keys) == len(bt_cast.CAST):
        (out / "sheet_gate.txt").write_text("\n".join(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
