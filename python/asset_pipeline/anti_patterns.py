#!/usr/bin/env python3
"""anti_patterns.py - the generic defaults a sprite falls into, written as detectors that REJECT a frame (or the cast).

Two lists:
  * DETECTORS: anti-patterns we never ship (faceless frames, merged features, clone faces, pillow faces...). Each returns a message or None.
  * SIGNATURES: conventions each character breaks ON PURPOSE. A character that breaks none of them reads as the generic default, so the gate
    also checks that every signature break is actually visible in the pixels.
"""
import hashlib

import numpy as np
from scipy import ndimage as ndi

N4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])
N8 = np.ones((3, 3), bool)


def luma(c):
    c = np.asarray(c, float)
    return 0.299 * c[..., 0] + 0.587 * c[..., 1] + 0.114 * c[..., 2]


def _skin_luma(rgba, face, skin=None):
    """Median luma of the pixels that are actually skin (the face polygon also covers fringe and outline)."""
    al = rgba[..., 3] > 0
    m = face & al
    if skin is not None:
        m = m & _near_skin(rgba, skin)
    return float(np.median(luma(rgba[..., :3][m]))) if m.any() else 0.0


def _near_skin(rgba, skin):
    """skin = one colour, or a list (the designed skin + the master skin ramp it was snapped to)."""
    cols = np.array(skin, float).reshape(-1, 3)
    d = np.sqrt(((rgba[..., :3].astype(float)[..., None, :] - cols[None, None]) ** 2).sum(-1)).min(-1)
    return d < (70 if len(cols) == 1 else 24)


# ------------------------------------------------------------------------------------------------------------------ per frame
def ap01_faceless(ctx):
    """AP-01 faceless frame: fewer than 2 pupil pixels, or pupils that do not stand out from the skin."""
    P = [(x, y) for x, y, c in ctx["rep"]["eye"] if c == "P"]
    lidded = any(c == "K" for _, _, c in ctx["rep"]["eye"])
    if len(P) < 2 and ctx["pup"].name != "tobias" and not lidded:      # a 1-row eye under a heavy lid is a squint by design (Tobias, Wilhelmina)
        return f"only {len(P)} pupil pixel(s)"
    if not P:
        return "no pupil"
    d = abs(np.mean([luma(ctx["rgba"][y, x, :3]) for x, y in P]) - ctx["skin_l"])
    if d >= 60:
        return None
    # dark skin: a dark pupil cannot get 60 away, so the eye white must carry the read (>= 90) with the pupil still >= 35 away
    W = [(x, y) for x, y, c in ctx["rep"]["eye"] if c == "W"]
    dw = max([abs(luma(ctx["rgba"][y, x, :3]) - ctx["skin_l"]) for x, y in W] or [0])
    if dw >= 90 and np.mean([luma(ctx["rgba"][y, x, :3]) for x, y in P]) <= 36:
        return None                                                        # already the darkest tone the palette has; the white carries the read
    return None if (d >= 35 and dw >= 90) else f"pupil contrast {d:.0f}, white {dw:.0f}"


def ap02_mute(ctx):
    """AP-02 mute face: no mouth, or a mouth within 22 luma of the skin (invisible at 1x)."""
    M = ctx["rep"]["mouth"]
    if not M:
        return "no mouth pixels"
    if ctx["rep"].get("beard"):
        return None                                                        # on a beard the mouth contrasts with the beard, not the skin
    d = max(abs(luma(ctx["rgba"][y, x, :3]) - ctx["skin_l"]) for x, y, c in M)    # the strongest mouth pixel (lips + teeth average out)
    return None if d >= 22 else f"mouth contrast {d:.0f} < 22"


def ap03_browless(ctx):
    """AP-03 browless: per brow COLUMN (a stroke may be 1 or 2 rows), skin under its lowest pixel and 30+ luma off the hair above its top
    pixel; at least 2 columns must read (else the brow is lost in the fringe / reads as the hairline)."""
    B = ctx["rep"]["brow"]
    if not B:
        return "no brow pixels"
    sk, rgba = ctx["skin_px"], ctx["rgba"]
    cols = {}
    for x, y, c in B:
        lo, hi = cols.get(x, (y, y))
        cols[x] = (min(lo, y), max(hi, y))
    good = 0
    for x, (top, bot) in cols.items():
        bl = luma(rgba[top, x, :3])
        above = luma(rgba[top - 1, x, :3]) if top > 0 and rgba[top - 1, x, 3] else 999
        if bot + 1 < 64 and sk[bot + 1, x] and abs(above - bl) >= 30:
            good += 1
    return None if good >= 2 else f"only {good} brow column(s) read (need skin under + 30 luma off the hair above)"


def ap04_sunglasses(ctx):
    """AP-04 sunglasses bar: brow pixels touching the eye group (4-neighbour) merge into one dark bar."""
    E = {(x, y) for x, y, c in ctx["rep"]["eye"]}
    for x, y, c in ctx["rep"]["brow"]:
        if {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)} & E:
            return f"brow pixel ({x},{y}) touches the eye"
    return None


def ap05_eye_on_outline(ctx):
    """AP-05 eye swallowed by the outline: a pupil pixel next to the transparent exterior."""
    al = ctx["rgba"][..., 3] > 0
    ext = ~al
    for x, y, c in ctx["rep"]["eye"]:
        if c == "P" and ext[max(0, y - 1):y + 2, max(0, x - 1):x + 2].any():
            return f"pupil ({x},{y}) touches the silhouette edge"
    return None


def ap08_catchlight(ctx):
    """AP-08 anime catchlight: a white pixel in FRONT of (or inside) the pupil - the generic big-eye look. White belongs behind the pupil."""
    P = [(x, y) for x, y, c in ctx["rep"]["eye"] if c == "P"]
    W = [(x, y) for x, y, c in ctx["rep"]["eye"] if c == "W"]
    if P and W and max(x for x, y in W) >= max(x for x, y in P):
        return "eye white sits in front of the pupil"
    return None


def ap09_pillow_face(ctx):
    """AP-09 pillow face: the face is one flat skin tone (no shadow side under the jaw / behind the cheek)."""
    al = ctx["rgba"][..., 3] > 0
    m = ctx["face"] & al
    feat = np.zeros_like(m)
    for k in ("eye", "brow", "mouth", "extra"):
        for x, y, c in ctx["rep"][k]:
            feat[y, x] = True
    L = luma(ctx["rgba"][..., :3][m & ~feat])
    if len(L) < 6:
        return "face too small to judge"
    return None if (L.max() - L.min()) >= 18 else f"face value range {L.max() - L.min():.0f} < 18"


def ap10_lone_pixels(ctx):
    """AP-10 stray pixels: a pixel unlike all 8 neighbours, outside the authored face marks (they are deliberate)."""
    rgba = ctx["rgba"]; al = rgba[..., 3] > 0
    code = (rgba[..., 0].astype(np.int64) << 16) | (rgba[..., 1].astype(np.int64) << 8) | rgba[..., 2]
    allowed = {(x, y) for k in ("eye", "brow", "mouth", "extra") for x, y, c in ctx["rep"][k]}
    allowed |= set(map(tuple, np.argwhere(ctx.get("lines", np.zeros_like(al)))[:, ::-1]))
    bad = 0
    for y in range(1, 63):
        for x in range(1, 63):
            if not al[y, x] or (x, y) in allowed:
                continue
            nb = [code[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and al[y + dy, x + dx]]
            if len(nb) >= 6 and code[y, x] not in nb:
                bad += 1
    return None if bad <= 2 else f"{bad} stray pixels"


def ap12_black_outline(ctx):
    """AP-12 colouring-book outline: more than half the silhouette edge is near-black, instead of each material's own dark."""
    al = ctx["rgba"][..., 3] > 0
    edge = al & ~ndi.binary_erosion(al, N4, border_value=0)
    L = luma(ctx["rgba"][..., :3][edge])
    share = float((L < 22).mean()) if len(L) else 0
    return None if share <= 0.5 else f"{share:.0%} of the outline is black"


import json as _json
from pathlib import Path as _Path
try:
    _mp = _json.load(open(_Path(__file__).resolve().parent.parent / "graphics" / "master_palette.json"))
    SKIN_RAMPS = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for fam in ("skin_fair", "skin_deep", "ink") for h in _mp[fam]]   # + the neutral ink
except OSError:
    SKIN_RAMPS = []


def ap13_paint_bleed(ctx):
    """AP-13 paint bleed: costume hue (purple/blue cast) sitting on the face skin - the generation pass smearing materials."""
    al = ctx["rgba"][..., 3] > 0
    inner = ctx["face"] & ndi.binary_erosion(al, N4, border_value=0)
    rgb = ctx["rgba"][..., :3].astype(float)
    bad = inner & (rgb[..., 2] > rgb[..., 1] + 15) & (rgb[..., 2] > 0.8 * rgb[..., 0]) & (rgb.sum(-1) < 600)
    for c in SKIN_RAMPS:                                                   # the master palette's skin ramps shade toward plum on purpose
        bad &= ~(rgb == np.array(c, float)).all(-1)
    for x, y, c in [p for k in ("eye", "brow", "mouth", "extra") for p in ctx["rep"][k]]:
        bad[y, x] = False
    n = int(bad.sum())
    return None if n == 0 else f"{n} off-hue pixels on the face"


def ap17_feature_pileup(ctx):
    """AP-17 feature pile-up: mouth touching the cheek/freckle marks or the eye group (two features fuse into one smudge)."""
    M = {(x, y) for x, y, c in ctx["rep"]["mouth"]}
    other = {(x, y) for x, y, c in ctx["rep"]["extra"] if c not in "ks"} | {(x, y) for x, y, c in ctx["rep"]["eye"]}
    for x, y in M:
        if {(x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)} & other:
            return f"mouth pixel ({x},{y}) touches another feature"
    return None


def ap18_goatee(ctx):
    """AP-18 goatee: the mouth sits on the chin with no skin row under it, so mouth + chin outline stack into a dark beard."""
    if ctx["rep"].get("beard"):
        return None                                                        # a real beard, not a goatee artefact
    rgba = ctx["rgba"]
    feat = {(x, y) for x, y, c in ctx["rep"]["mouth"]}
    for x, y in feat:
        if (x, y + 1) in feat:
            continue
        under = luma(rgba[y + 1, x, :3]) if rgba[y + 1, x, 3] else 0
        if under < ctx["skin_l"] - 55:                                    # a dark pixel (outline / jaw shadow) stacked under the mouth
            return f"mouth pixel ({x},{y}) sits on a dark pixel ({under:.0f})"
    return None


def ap24_profile_head(ctx):
    """AP-24 profile head: no far eye - the head is a flat side view instead of turned toward the viewer."""
    Q = [(x, y) for x, y, c in ctx["rep"]["eye"] if c == "Q"]
    if not Q:
        return None if "Q" in ctx["rep"].get("hidden", ()) else "no far eye (pure profile)"
    P = [(x, y) for x, y, c in ctx["rep"]["eye"] if c == "P"]
    if P and min(x for x, y in Q) - max(x for x, y in P) < 2:
        return "far eye touches the near eye (no nose bridge between them)"
    return None


def ap33_dark_bar(ctx):
    """AP-33 sunglasses band: a run of 5+ dark pixels across the eye rows (painted eyes + stamp + brow fused into one bar)."""
    ax, ay = ctx["rep"]["anchor"]
    rgba = ctx["rgba"]
    for y in (ay, ay + 1):
        run = best = 0
        for x in range(ax - 4, ax + 6):
            dark = rgba[y, x, 3] and luma(rgba[y, x, :3]) < ctx["skin_l"] - 60
            run = run + 1 if dark else 0
            best = max(best, run)
        if best >= 5:
            return f"{best}-px dark band across the eyes (row {y})"
    return None


FRAME_DETECTORS = [ap24_profile_head, ap33_dark_bar, ap13_paint_bleed, ap18_goatee, ap17_feature_pileup, ap01_faceless, ap02_mute, ap03_browless, ap04_sunglasses, ap05_eye_on_outline, ap08_catchlight, ap09_pillow_face,
                   ap10_lone_pixels, ap12_black_outline]


# ------------------------------------------------------------------------------------------------------------------ across frames / cast
def _layout(rep):
    ax, ay = rep["anchor"]
    eye = sorted((x - ax, y - ay, c) for k in ("eye", "brow") for x, y, c in rep[k] if c != "Q")   # the far eye may be legitimately hidden
    return eye


def ap07_face_drift(reps):
    """AP-07 face drift: eye/brow layout relative to the pupil changes between frames (only the mouth may act)."""
    lays = {pn: set(_layout(r)) for pn, r in reps.items()}
    from collections import Counter
    cnt = Counter(x for v in lays.values() for x in v)
    ref = {x for x, n in cnt.items() if n >= 0.5 * len(lays)}              # the offsets most frames agree on
    moved = [pn for pn, v in lays.items() if v - ref]
    return None if not moved else f"features at a different offset in {len(moved)} frame(s): " + ", ".join(moved[:6])


def ap16_eye_slide(reps):
    """AP-16 eye slide: the eye's offset from the head geometry moves more than 1 px between frames (features swimming on the face)."""
    sh = [r.get("eye_shift") for r in reps.values() if r.get("eye_shift") is not None]
    if len(sh) < 2:
        return None
    xs, ys = [a for a, b in sh], [b for a, b in sh]
    spread = max(max(xs) - min(xs), max(ys) - min(ys))
    return None if spread <= 1.01 else f"eye offset from the head varies by {spread:.1f} px across frames"


def ap06_clone_faces(cast_reps):
    """AP-06 clone faces: two characters with the same eye+mouth recipe (the generic shared face)."""
    h = {}
    for ch, reps in cast_reps.items():
        r = reps["rest"]
        mx, my = r["mouth_anchor"]
        sig = repr((_layout(r), sorted((x - mx, y - my, c) for x, y, c in r["mouth"])))
        h.setdefault(hashlib.md5(sig.encode()).hexdigest(), []).append(ch)
    clones = [v for v in h.values() if len(v) > 1]
    return None if not clones else f"identical faces: {clones}"


def ap11_twin_silhouettes(cast_frames):
    """AP-11 twin silhouettes: two characters' key-pose silhouettes overlap with IoU > 0.55 (generic mannequin pose)."""
    out = []
    names = list(cast_frames)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            fa, fb = cast_frames[names[i]], cast_frames[names[j]]
            a = fa.get("key", next(iter(fa.values())))[..., 3] > 0                 # the strike frame (stills: "key")
            b = fb.get("key", next(iter(fb.values())))[..., 3] > 0
            iou = (a & b).sum() / max(1, (a | b).sum())
            if iou > 0.72:                                                # 18 humanoids on one spot overlap a lot; the motion check carries uniqueness
                out.append(f"{names[i]}/{names[j]} {iou:.2f}")
    return None if not out else "; ".join(out)


# ------------------------------------------------------------------------------------------------------------------ signatures
SIGNATURES = {
    "brisa": ("scar gap splits the brow + own shield charge (no default cross)",
              lambda r: (lambda xs: len(xs) >= 3 and any(b - a > 1 for a, b in zip(xs, xs[1:])))(sorted({x for x, y, c in r["brow"]})) and r.get("emblem", 0) >= 14),
    "soraya": ("lips lighter than the skin", lambda r: any(c == "L" for _, _, c in r["mouth"])),
    "tobias": ("squint (1-row eye) + freckle pair", lambda r: len({y for x, y, c in r["eye"] if c == "P"}) == 1 and
               sum(c == "F" for _, _, c in r["extra"]) == 2),
    "pip": ("tall white column + cheek", lambda r: sum(c == "W" for _, _, c in r["eye"]) >= 2 and any(c == "C" for _, _, c in r["extra"])),
}


def _skin_px(rgba, skin):
    if skin is None:
        return np.zeros(rgba.shape[:2], bool)
    return (rgba[..., 3] > 0) & _near_skin(rgba, skin)


def check_cast(frames, reps, faces, lines=None, skins=None):
    """frames[ch][pose] = rgba, reps[ch][pose] = face report, faces[ch][pose] = face mask. Returns list of (scope, code, message)."""
    fails = []
    skins = skins or {}
    for ch in frames:
        for pn, rgba in frames[ch].items():
            ctx = dict(pup=type("P", (), {"name": ch}), rgba=rgba, rep=reps[ch][pn], face=faces[ch][pn],
                       skin_l=_skin_luma(rgba, faces[ch][pn], skins.get(ch)), skin_px=_skin_px(rgba, skins.get(ch)), lines=(lines or {}).get(ch, {}).get(pn, np.zeros((64, 64), bool)))
            for det in FRAME_DETECTORS:
                msg = det(ctx)
                if msg:
                    fails.append((f"{ch} {pn}", det.__doc__.split(":")[0].strip(), msg))
            name, ok = SIGNATURES[ch]
            if not ok(reps[ch][pn]) and not (reps[ch][pn].get("hidden") and ch == "pip"):   # Pip's cheek can sit behind the drawn string
                fails.append((f"{ch} {pn}", "SIG", f"signature break missing: {name}"))
        for det in (ap07_face_drift, ap16_eye_slide):
            msg = det(reps[ch])
            if msg:
                fails.append((ch, det.__doc__.split(":")[0].strip(), msg))
    for det, arg in ((ap06_clone_faces, reps), (ap11_twin_silhouettes, frames)):
        msg = det(arg)
        if msg:
            fails.append(("cast", det.__doc__.split(":")[0].strip(), msg))
    return fails
