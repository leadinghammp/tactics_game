#!/usr/bin/env python3
"""face_pass.py - one iteration: re-stack the chosen paintings, stamp the authored faces, run the anti-pattern gate.

    python face_pass.py <out_dir>          (paintings from graphics/new_character/cast_battle, seed 153 - the current winners)
Writes {ch}_rest/key.npy + transparent pngs, sheet.png (full frames 6x), faces.png (16x face crops), gate.txt. Exit code 1 if the gate fails.
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import anti_patterns as ap
import cast_puppets2 as cp
import face_decal as fd
import puppet_restack as pr

ROOT = Path(__file__).resolve().parent.parent / "graphics" / "new_character"
PICK = dict(brisa=153, soraya=153, tobias=153, pip=153)          # winners: graphics/new_character/cast_battle (paintings *_153_64.npy)
KEY = (255, 0, 255)


def line_mask(pup, pose):
    m = np.zeros((64, 64), bool)
    for q in cp.zsorted(pup, pose):
        if q.kind == "line":
            m |= cp.mask_of(q)
    return m


POSES = ("rest", "mid1", "mid2", "key")
MOUTH_OF = dict(rest="rest", mid1="rest", mid2="key", key="key")


_GRID_ARC = __import__("os").environ.get("GRID", "1") == "1"


def lerp_pose(A, B, t):
    """In-between pose for the consistency test: numbers and tuples interpolate, flags switch at the halfway point."""
    out = {}
    for k in set(A) | set(B):
        a, b = A.get(k, B.get(k)), B.get(k, A.get(k))
        if isinstance(a, bool) or isinstance(b, bool):
            if t >= 0.5:
                out[k] = B.get(k, A.get(k))
            elif k in A:
                out[k] = A[k]                                   # a flag only the key pose sets stays off until halfway
        elif isinstance(a, tuple):
            out[k] = tuple(x + (y - x) * t for x, y in zip(a, b))
        elif isinstance(a, (int, float)) and k.endswith("_ang") and _GRID_ARC:
            out[k] = a + (((b - a + 180) % 360) - 180) * t           # grid: weapon/staff angles take the short arc (150 -> -150 swings
                                                                     # round behind, not forward through 0 = a "straight thrust")
        elif isinstance(a, (int, float)):
            out[k] = a + (b - a) * t
        else:
            out[k] = b if t >= 0.5 else a
    return out


# authored in-between keys: a straight blend drags Soraya's staff hand back across her face; the swing arcs forward and up first
MID_OVERRIDES = {"soraya": {"mid1": dict(staff_hand=(43, 31), staff_ang=-98, grip_t=23), "mid2": dict(staff_hand=(42, 31), staff_ang=-103, grip_t=21)}}


def poses_of(pup):
    P_ = dict(rest=pup.rest, mid1=lerp_pose(pup.rest, pup.key, 1 / 3), mid2=lerp_pose(pup.rest, pup.key, 2 / 3), key=pup.key)
    for pn, ov in MID_OVERRIDES.get(pup.name, {}).items():
        P_[pn] = dict(P_[pn], **ov)
    return P_


CLEAN = __import__("os").environ.get("CLEAN", "1") == "1"         # 2026-11-25: the painted texture was the source of the choppy noise


def render_frame(pup, pose, tex, pal, mouth="rest"):
    """One finished frame from a pose: re-stack the painting, stamp face / emblem / finger creases, final despeckle.
    Returns (rgba, rep) - rep is the face report the gate reads. Shared by face_pass (stills) and cast_sheet (animation rows)."""
    a = cp.render(pup, pose)[0] if CLEAN else pr.restack(pup, pose, tex, pal)   # CLEAN: cel-shaded puppet geometry, no painted texture noise
    a, rep = fd.stamp(a, pup, pose, mouth)
    a, rep["emblem"] = fd.emblem(a, pup, pose, rep)
    a = fd.hands(a, pup, pose, rep)
    geo_eye = np.array([q for q in cp.zsorted(pup, pose) if q.name == "eye near"][0].geo).mean(0)
    rep["eye_shift"] = (rep["anchor"][0] - geo_eye[0], rep["anchor"][1] - geo_eye[1])
    # final despeckle: everything except the authored face marks and true 1-px lines (string, arrow) - scarf/lapel/hands included
    protect = np.zeros((64, 64), bool)
    for k in ("eye", "brow", "mouth", "extra"):
        for x, y, c in rep[k]:
            protect[y, x] = True
    for x, y, c in rep["mouth"]:                # the skin row under the mouth (else despeckle re-grows the goatee)
        protect[min(63, y + 1), x] = True
    if rep["emblem"]:                   # the authored charge is exact: keep despeckle off it
        parts_ = {q.name: q for q in cp.zsorted(pup, pose)}
        protect |= cp.mask_of(parts_["shield"])
    for q in cp.zsorted(pup, pose):
        if q.kind == "line" or (q.mat == "skin" and q.name not in ("face", "face ear", "neck")):   # strings, and tiny bare hands
            protect |= cp.mask_of(q)
    a[..., :3] = pr.despeckle(a[..., :3], (a[..., 3] > 0) & ~protect, passes=3, nbr=a[..., 3] > 0)
    return a, rep


def body_checks(pup, pn, pose, frame, rep, line_m):
    """Per-frame body gate (AP-00 depth, 19 prop on face, 20 skin, 21 floating hand, 22 flat hue, 23 clipped, 25 feet, 26 chest, 27 mitten,
    30 joints). Shared by face_pass (stills) and cast_sheet (animation rows). Returns [(scope, code, message)]."""
    fails = []
    _, _, order, owner = cp.render(pup, pose)
    # AP-23 clipped prop: the figure (orb, spear tip, bow) runs off the 64 px canvas
    a_ = frame[..., 3] > 0
    if a_[0].any() or a_[:, 0].any() or a_[:, 63].any():
        fails.append((f"{pup.name} {pn}", "AP-23 clipped prop", "figure touches the canvas edge"))
    else:
        parts_ = cp.zsorted(pup, pose)
        for q in parts_:
            pts = np.array([q.geo[0]] if q.kind == "ellipse" else q.geo, float).reshape(-1, 2)
            r_ = q.geo[1] if q.kind == "ellipse" else 0
            if (pts[:, 1] - r_).min() < 0 or (pts[:, 0] - r_).min() < 0 or (pts[:, 0] + r_).max() > 64:
                fails.append((f"{pup.name} {pn}", "AP-23 clipped prop", f"{q.name} extends past the canvas"))
    # AP-30 wrong-way joints (elbows fold the hand forward, knees fold the shin back)
    import joints_check as _jc
    for msg in _jc.bad_joints(pup, pose):
        fails.append((f"{pup.name} {pn}", "AP-30 joint direction", msg))
    bad = cp.audit(pup, pose, cp.AUDIT[pup.name])
    if bad:
        fails.append((f"{pup.name} {pn}", "AP-00 depth order", "; ".join(bad)))
    a = frame
    from scipy import ndimage as _ndi
    inner_al = _ndi.binary_erosion(a[..., 3] > 0, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]), border_value=0)
    stamped = np.zeros((64, 64), bool)
    for k in ("eye", "brow", "mouth", "extra"):
        for x_, y_, c_ in rep[k]:
            stamped[y_, x_] = True
    def lit(i):
        px = a[..., :3][(owner == i) & inner_al & ~stamped & ~line_m].astype(float)   # off the outline, not stamped, not under a string/arrow
        if len(px) < 2:
            return None
        L = px @ np.array([0.299, 0.587, 0.114])
        return np.median(px[L >= np.percentile(L, 60)], 0)
    # AP-21 floating hand: a visible hand/fist with no visible arm part of the same side touching it
    for i, q in enumerate(order):
        if not any(k in q.name for k in ("fist", "hand", "palm")):
            continue
        hv = owner == i
        if not hv.any():
            continue
        side = "near" if q.name.startswith("near") else "far"
        ring = _ndi.binary_dilation(hv) & ~hv
        arm = [j for j, r in enumerate(order) if r.name.startswith(side) and j != i and
               any(k in r.name for k in ("forearm", "bracer", "sleeve", "arm", "cuff", "palm", "hand"))]
        if not any((owner[ring] == j).any() for j in arm):
            fails.append((f"{pup.name} {pn}", "AP-21 floating hand", f"{q.name} has no {side} arm touching it"))
    # AP-22 flat-hue ramp: a skin part shaded with 2+ tones that all share one hue (grey shadows)
    import colorsys as _cs
    for i, q in enumerate(order):
        if q.mat != "skin" or q.name == "face ear":
            continue
        cols = {tuple(int(v) for v in c) for c in a[..., :3][(owner == i) & inner_al]}
        cols = [c for c in cols if sum(c) > 120]
        if len(cols) >= 2:
            hues = [_cs.rgb_to_hsv(*[v / 255 for v in c])[0] * 360 for c in cols]
            if max(hues) - min(hues) < 4:
                fails.append((f"{pup.name} {pn}", "AP-22 flat-hue ramp", f"{q.name} tones all at hue {hues[0]:.0f}"))
    # AP-27 mitten hands: every fist with 4+ interior pixels shows a finger crease
    for hn, cnt in rep.get("hands", {}).items():
        vis_n = int(((owner == next(i for i, q in enumerate(order) if q.name == hn)) & inner_al).sum())
        if vis_n >= 4 and cnt == 0:
            fails.append((f"{pup.name} {pn}", "AP-27 mitten hand", f"{hn}: no finger crease"))
    # AP-25 side-view feet: the near foot must be foreshortened (turned toward the viewer) and turned more than the far foot
    feet = {q.name.split()[0]: q for q in order if q.name in ("near sabaton", "far sabaton", "near boot", "far boot")}
    if "near" in feet:
        pts = np.array(feet["near"].geo); ext = pts.max(0) - pts.min(0)
        if ext[0] > 2.3 * ext[1]:
            fails.append((f"{pup.name} {pn}", "AP-25 side-view foot", f"near foot {ext[0]:.1f} x {ext[1]:.1f} (a profile wedge)"))
        if "far" in feet and "turned 35" not in feet["near"].note:
            fails.append((f"{pup.name} {pn}", "AP-25 side-view foot", "near foot not turned more than the far foot"))
    # AP-26 flat chest: a centre line (ridge / lacing / lapel) visible on the torso, front of centre
    cl = [i for i, q in enumerate(order) if q.name in ("chest ridge", "bodice lacing", "mantle clasp", "tunic laces", "lapel")]
    if not cl or sum(int((owner == i).sum()) for i in cl) < 2:
        fails.append((f"{pup.name} {pn}", "AP-26 flat chest", "no visible chest centre line (the torso reads as a side view)"))
    fi = next(i for i, q in enumerate(order) if q.name == "face")
    # AP-19 prop hugging the profile: a weapon part touching the face merges with its contour (the drawn bowstring at the cheek is the anchor)
    fv = _ndi.binary_dilation(owner == fi)
    for i, q in enumerate(order):
        if q.elem == "weapon" and (fv & (owner == i)).any() and not (q.name.startswith("string") and pose.get("draw")):
            fails.append((f"{pup.name} {pn}", "AP-19 prop on the profile", f"{q.name} touches the face ({int((fv & (owner == i)).sum())} px)"))
    ref = lit(fi)
    for i, q in enumerate(order):
        if q.mat == "skin" and q.name not in ("face", "face ear", "neck") and ref is not None:     # the neck is in shade by design
            c = lit(i)
            tol = 80 if q.name.startswith("far") else 50             # one highlight step is lighting; the far side also sits in shade
            if c is not None and np.abs(c - ref).max() > tol:
                fails.append((f"{pup.name} {pn}", "AP-20 skin mismatch", f"{q.name} {tuple(int(v) for v in c)} vs face {tuple(int(v) for v in ref)}"))
    return fails


def tile(a, bg=(62, 54, 80)):
    t = np.zeros((64, 64, 3), np.uint8); t[:] = bg
    m = a[..., 3] > 0; t[m] = a[..., :3][m]
    return t


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    frames, reps, faces, lines = {}, {}, {}, {}
    for pup in cp.CAST:
        ch, sd = pup.name, PICK[pup.name]
        if len(sys.argv) > 2:                                                   # face_pass.py <out> <paint_dir> <seed or ch:seed,...>
            picks = dict(x.split(":") for x in sys.argv[3].split(",")) if ":" in sys.argv[3] else {c.name: sys.argv[3] for c in cp.CAST}
            sd = picks[ch]
            painted = np.load(Path(sys.argv[2]) / f"{ch}_{sd}_64.npy")
        else:
            painted = np.load(ROOT / "cast_battle" / f"{ch}_{sd}_64.npy")
        tex, pal = pr.textures(pup, painted)
        frames[ch], reps[ch], faces[ch], lines[ch] = {}, {}, {}, {}
        for pn, pose in poses_of(pup).items():
            a, rep = render_frame(pup, pose, tex, pal, MOUTH_OF[pn])
            frames[ch][pn], reps[ch][pn] = a, rep
            faces[ch][pn] = fd.anchors(pup, pose)[2]
            lines[ch][pn] = line_mask(pup, pose)
            np.save(out / f"{ch}_{pn}.npy", a)
            j = np.zeros((64, 64, 3), np.uint8); j[:] = KEY
            m = a[..., 3] > 0; j[m] = a[..., :3][m]
            save_png(Image.fromarray(j), out / f"{ch}_{pn}.png")
    fails = ap.check_cast(frames, reps, faces, lines, {p.name: p.palette["skin"] for p in cp.CAST})
    # AP-29 proportion mismatch: one head size across the cast (+-0.3 px) and 3.0-3.6 heads tall (robe = 15.4 px of hidden legs)
    heads = {p_.name: p_.L["head"] for p_ in cp.CAST}
    med = float(np.median(list(heads.values())))
    for p_ in cp.CAST:
        L_ = p_.L
        torso = L_.get("torso", L_.get("spine_lo", 0) + L_.get("spine_hi", 0))
        legs = L_.get("thigh", 0) + L_.get("shin", 0) or 15.4
        tall = (2 * L_["head"] + 2.4 + torso + legs) / (2 * L_["head"])
        if abs(L_["head"] - med) > 0.3 or not (3.0 <= tall <= 3.6):
            fails.append((p_.name, "AP-29 proportion mismatch", f"head {L_['head']} (cast {med}), {tall:.2f} heads tall"))
    # AP-31 limb stretch / AP-32 floating feet
    import joints_check as _jc2
    for p_ in cp.CAST:
        for msg in _jc2.stretch(p_, poses_of(p_)):
            fails.append((p_.name, "AP-31 limb stretch", msg))
        for pn_, Q_ in poses_of(p_).items():
            for msg in _jc2.floating_feet(p_, Q_):
                fails.append((f"{p_.name} {pn_}", "AP-32 floating foot", msg))
    # AP-20 skin mismatch: every visible skin part's lit tone within 40 of the face's lit tone (painted skin vs puppet palette)
    for pup in cp.CAST:
        for pn in POSES:
            pose = poses_of(pup)[pn]
            fails += body_checks(pup, pn, pose, frames[pup.name][pn], reps[pup.name][pn], lines[pup.name][pn])
    txt = ["anti-pattern gate"] + ([f"FAIL {s:12s} {c:28s} {m}" for s, c, m in fails] or ["PASS: no anti-pattern tripped, every signature visible"])
    (out / "gate.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
    print("\n".join(txt))
    # sheets: one row per character, columns rest | mid1 | mid2 | key
    S = 5
    sheet = Image.new("RGB", (4 * (64 * S + 6), 4 * (64 * S + 6)), (14, 14, 14))
    Z, R = 18, 7
    TW, TH = 2 * R * Z + 6, 2 * R * Z + 22
    fs = Image.new("RGB", (4 * TW, 4 * TH), (14, 14, 14))
    for r_, ch in enumerate(frames):
        for c_, pn in enumerate(POSES):
            t = tile(frames[ch][pn])
            sheet.paste(Image.fromarray(t).resize((64 * S, 64 * S), Image.NEAREST), (c_ * (64 * S + 6), r_ * (64 * S + 6)))
            ex, ey = reps[ch][pn]["anchor"]
            c = np.zeros((2 * R, 2 * R, 3), np.uint8); c[:] = (62, 54, 80)
            y0, x0 = ey - R, ex - R
            c[max(0, -y0):, max(0, -x0):] = t[max(0, y0):y0 + 2 * R, max(0, x0):x0 + 2 * R][: 2 * R - max(0, -y0), : 2 * R - max(0, -x0)]
            im = Image.fromarray(c).resize((2 * R * Z, 2 * R * Z), Image.NEAREST)
            d = ImageDraw.Draw(im)
            for k in range(1, 2 * R):
                d.line([(k * Z, 0), (k * Z, im.height)], fill=(36, 36, 36)); d.line([(0, k * Z), (im.width, k * Z)], fill=(36, 36, 36))
            fs.paste(im, (c_ * TW, r_ * TH + 18))
            ImageDraw.Draw(fs).text((c_ * TW + 4, r_ * TH + 3), f"{ch} {pn}", fill=(255, 255, 0))
    save_png(sheet, out / "sheet.png")
    save_png(fs, out / "faces.png")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
