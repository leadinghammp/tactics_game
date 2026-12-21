#!/usr/bin/env python3
"""face_decal.py - hand-placed facial features, stamped pixel-exact AFTER the re-stack (outline, despeckle and palette snap can no longer eat them).

Why: the puppet's eye/brow/mouth polygons are sub-pixel; rotation, snapping and despeckle dropped them in some frames. Here each character has an
authored pixel stamp (not a shared generic face), anchored to the puppet's own head geometry in each pose, so the features sit in the same place
relative to the head in every frame.

Stamp grid: rows of characters, origin 'o' is the pupil's top pixel (facing right, so +x is toward the nose). Codes map to colours per character.
  P pupil  W eye white (behind the pupil)  K lid / kohl line  B brow  M mouth dark  L lip  F freckle  C cheek  s skin (forces skin: a gap)
A stamp may differ per pose ("rest" / "key") for the mouth only: the head features stay put (consistency), the mouth acts.
"""
import numpy as np
from scipy import ndimage as ndi

import cast_puppets2 as cp

N4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])


def _mix(c, f, add=0):
    return tuple(int(max(0, min(255, v * f + add))) for v in c)


# --------------------------------------------------------------------------------------------------------- per-character faces
# Each one deliberately breaks a different "clean face" convention, so no two faces share a recipe (see anti_patterns.py, AP-06 / signatures).
FACES = {
    # Brisa: stern. Brow slants DOWN toward the nose (set jaw, frown), and a scar splits the brow (signature break: a gap in a clean stroke).
    "brisa": dict(
        eye=["B.BB.",
             "ssss.",
             "Wo.Q.",
             "SP.Q."],
        mouth={"rest": ["MM"], "key": ["MMM"]}, mouth_at=(1, 4),          # key: teeth-set grimace, one pixel wider
        cols=lambda pal: dict(Q=(30, 22, 24), P=(30, 22, 24), W=pal["white"], S=_mix(pal["skin"], 0.78), B=(74, 24, 18), M=(122, 48, 42),
                              s=pal["skin"])),
    # Soraya: kohl lid line with a wing past the eye, high calm brow, lips LIGHTER than her skin (signature break: mouth is not 'darker skin').
    "soraya": dict(
        eye=[".BB..",
             ".ssss",
             "KKK.K",
             ".Wo.Q",
             ".WP.Q"],
        mouth={"rest": ["LL"], "key": ["LML"]}, mouth_at=(0, 3), eye_dy=1,           # key: lips parted on the incantation
        cols=lambda pal: dict(Q=(16, 10, 18), P=(16, 10, 18), W=(246, 240, 230), K=(14, 8, 14), B=(52, 30, 36), L=(176, 92, 108), M=(40, 16, 22))),
    # Tobias: squint (1-row eye under a heavy lid: signature break of the 1x2 eye), arched brow kicked up at the front, smirk rising to the back,
    # a freckle pair under the eye (controlled noise: two pixels, never one).
    "tobias": dict(
        eye=[".....B",
             "...BB.",
             "..ssss",
             "..Wo.Q",
             "FF...."],
        mouth={"rest": ["M.", ".M"], "key": ["M..", ".MM"]}, mouth_at=(1, 3), eye_dy=1,
        cols=lambda pal: dict(Q=(20, 14, 12), P=(20, 14, 12), W=(232, 226, 214), K=(60, 34, 24), B=(160, 86, 44), M=(108, 52, 40),
                              F=(176, 112, 74))),
    # Pip: tall eye - a 2-px white column behind a 1x2 pupil (youth; the widest-open eye in the cast), low straight brow, open mouth, warm cheek.
    "pip": dict(
        eye=["..BBBB",
             "..ssss",
             "..Wo.Q",
             "..WP.Q",
             "......",
             "CC...."],
        mouth={"rest": ["M", "M"], "key": ["M", "M"]}, mouth_at=(0, 3), eye_dy=1,
        cols=lambda pal: dict(Q=(26, 22, 30), P=(26, 22, 30), W=(240, 236, 226), B=(92, 56, 26), M=(110, 52, 46), C=(232, 140, 128))),
}


def _parse(rows):
    """-> origin (ox, oy), list of (dx, dy, code). 'o' marks the origin and is itself a pupil pixel."""
    pts, origin = [], None
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == "o":
                origin = (x, y); ch = "P"
            if ch != ".":
                pts.append((x, y, ch))
    if origin is None:
        origin = (0, 0)
    return [(x - origin[0], y - origin[1], c) for x, y, c in pts]


def anchors(pup, pose):
    """Pupil top pixel and mouth pixel from the puppet's own geometry in this pose (sub-pixel centroids, rounded)."""
    parts = {q.name: q for q in cp.zsorted(pup, pose)}
    e = np.array(parts["eye near"].geo).mean(0)
    m = np.array(parts["mouth"].geo).mean(0)
    face = cp.mask_of(parts["face"])
    return (int(round(e[0] - 0.5)), int(round(e[1] - 1.0))), (int(round(m[0] - 0.5)), int(round(m[1] - 0.5))), face


def stamp(rgba, pup, pose, pose_name):
    """Draw the face. Returns (rgba, report dict with the pixel sets per feature for the anti-pattern gate)."""
    f = FACES[pup.name]
    cols = f["cols"](pup.palette)
    (ex, ey), _, face = anchors(pup, pose)
    ey += f.get("eye_dy", 0)
    al = rgba[..., 3] > 0
    occ = np.zeros((64, 64), bool)                                         # anything drawn in front of the head (bow, string, arrow, arm, shield)
    for q in cp.zsorted(pup, pose):
        if q.z > 53.5:
            m_ = cp.mask_of(q)
            occ |= ndi.binary_dilation(m_, N4) if q.kind == "line" else m_
    interior = face & ndi.binary_erosion(al, N4, border_value=0) & ~occ    # on skin, not on the outline, not under a prop
    out = rgba.copy()
    # clean slate: the stamp is the ONLY source of facial features - pixels the puppet's own eye/brow/mouth parts own become face skin
    # (with the 3/4 far eye, puppet features and stamp no longer coincide and doubled into a dark bar)
    _, _, order_, owner_ = cp.render(pup, pose)
    feat = np.zeros((64, 64), bool); face_own = np.zeros((64, 64), bool)
    for i_, q_ in enumerate(order_):
        if q_.name.startswith(("eye", "brow", "mouth")):
            feat |= owner_ == i_
        elif q_.name == "face":
            face_own |= owner_ == i_
    # the painting also paints its own eyes/brows into the face texture: near-black paint inside the face interior goes too
    Lf = out[..., :3].astype(float) @ np.array([0.299, 0.587, 0.114])
    dsk = np.sqrt(((out[..., :3].astype(float) - np.array(pup.palette["skin"], float)) ** 2).sum(-1))
    skin_ref = float(np.median(Lf[face_own & al & (dsk < 70)])) if (face_own & al & (dsk < 70)).any() else float(Lf[face_own & al].max())
    face_in = face_own & ndi.binary_erosion(al, N4, border_value=0) & ~occ
    feat |= face_in & (Lf < skin_ref - 60)
    src_ = face_own & al & ~feat & (Lf >= skin_ref - 60)
    if feat.any() and src_.any():
        _, (iy_, ix_) = ndi.distance_transform_edt(~src_, return_indices=True)
        out[..., :3][feat] = out[..., :3][iy_[feat], ix_[feat]]
    # skin clean: paint bleed (purple/blue casts from the costume) inside the face becomes the nearest skin tone
    tn = cp.tones(pup.palette["skin"])
    skin_tones = np.array([tn["hi"], tn["mid"], tn["sh"]], float)
    rgb = out[..., :3].astype(float)
    bleed = interior & (rgb[..., 2] > rgb[..., 1] + 15) & (rgb[..., 2] > 0.8 * rgb[..., 0]) & (rgb.sum(-1) < 600)
    if bleed.any():
        lum = rgb[bleed].mean(1, keepdims=True)
        pick = np.abs(skin_tones.mean(1)[None, :] - lum).argmin(1)
        out[..., :3][bleed] = skin_tones[pick].astype(np.uint8)
    rep = {"eye": [], "brow": [], "mouth": [], "extra": []}
    rep_chin = rep["extra"]
    rep["beard"] = any(q.name.startswith("beard") for q in cp.zsorted(pup, pose))      # a mouth on a beard reads as the beard's mouth
    eye_pts = _parse(f["eye"])
    for yy in {dy for dx, dy, c in eye_pts if c == "Q"}:                   # nose bridge: forced skin between pupil and far eye
        px_ = [dx for dx, dy, c in eye_pts if dy == yy and c == "P"]
        qx_ = [dx for dx, dy, c in eye_pts if dy == yy and c == "Q"]
        if px_ and qx_:
            taken_ = {(dx, dy) for dx, dy, c in eye_pts}
            eye_pts += [(dx, yy, "s") for dx in range(max(px_) + 1, min(qx_)) if (dx, yy) not in taken_]
    # shift the eye group back (toward the ear) until every pupil pixel is on face interior: never on the outline
    sh = next((s_ for s_ in (0, -1, 1, -2) if all(interior[ey + dy, ex + dx + s_] for dx, dy, c in eye_pts if c == "P")), 0)
    ex += sh
    mouth_pts = _parse(f["mouth"][pose_name])
    mx, my = ex + f["mouth_at"][0], ey + f["mouth_at"][1]            # authored offset from the pupil: same place on the head in every frame
    taken = {(ex + dx, ey + dy) for dx, dy, c in eye_pts if c != "s"}           # eye, brow, cheek, freckles
    near = lambda x, y: {(x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)} & taken
    cands = sorted(((dx, dy) for dx in range(-3, 2) for dy in (-2, -1, 0, 1)), key=lambda c: (abs(c[0]) + abs(c[1]) * 1.2, -c[1]))
    L = out[..., :3].astype(float) @ np.array([0.299, 0.587, 0.114])
    d_skin = np.sqrt(((out[..., :3].astype(float) - np.array(pup.palette["skin"], float)) ** 2).sum(-1))
    skin_l = float(np.median(L[interior & (d_skin < 70)])) if (interior & (d_skin < 70)).any() else float(L[interior].max())
    chin_ok = interior & np.roll(interior, -1, axis=0)                     # room for a skin pixel under the mouth before the chin outline
    ok = lambda sh, clear: all(chin_ok[my + dy + sh[1], mx + dx + sh[0]] and (not clear or not near(mx + dx + sh[0], my + dy + sh[1]))
                               for dx, dy, c in mouth_pts)
    sh = next((c for c in cands if ok(c, True)), None)
    if sh is None:                                                         # no spot clear of every mark: cheek / freckles yield first
        taken = {(ex + dx, ey + dy) for dx, dy, c in eye_pts if c not in "sCF"}
        sh = next((c for c in cands if ok(c, True)), None) or next((c for c in cands if ok(c, False)), (0, 0))
    mx += sh[0]; my += sh[1]
    mouth_px = {(mx + dx, my + dy) for dx, dy, c in mouth_pts}
    ring = {(x + a, y + b) for x, y in mouth_px for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))}
    eye_pts = [(dx, dy, c) for dx, dy, c in eye_pts if not (c in "CF" and (ex + dx, ey + dy) in ring)]   # cheek/freckles yield to the mouth
    # chin: one skin pixel under every lowest mouth pixel, so mouth + jaw shadow never stack into a beard (AP-18)
    lowest = {}
    for dx, dy, c in mouth_pts:
        lowest[dx] = max(lowest.get(dx, -99), dy)
    tn_ = cp.tones(pup.palette["skin"])
    for dx, dy in lowest.items():
        x, y = mx + dx, my + dy + 1
        if 0 <= y < 64 and interior[y, x] and not rep["beard"]:          # always: the master snap may darken it later (no hole in a beard)
            out[y, x, :3] = np.clip(tn_["mid"] * 0.9, 0, 255).astype(np.uint8)
            rep_chin.append((x, y, "k"))
    for group, pts, (ax, ay) in (("eye", eye_pts, (ex, ey)), ("mouth", mouth_pts, (mx, my))):
        for dx, dy, c in pts:
            x, y = ax + dx, ay + dy
            if 0 <= x < 64 and 0 <= y < 64 and occ[y, x]:
                rep.setdefault("hidden", set()).add(c)                     # hidden behind a part in front of the head: correct, not missing
                continue
            if not (0 <= x < 64 and 0 <= y < 64) or not al[y, x]:
                continue                                                   # depth: a feature never paints over a part in front of the face
            if (c in "CQwX" and not interior[y, x]) or (c == "F" and not (face[y, x] and al[y, x])):
                continue                                                   # far eye / cheek / freckles only on face skin, never on the outline
            if c == "s":
                out[y, x, :3] = pup.palette["skin"]
                rep["extra"].append((x, y, "s"))                           # forced skin: later passes (master snap) must keep it skin
                continue
            out[y, x, :3] = cols[c]
            key = {"P": "eye", "Q": "eye", "W": "eye", "K": "eye", "S": "eye", "B": "brow", "M": "mouth", "L": "mouth", "T": "mouth"}.get(c, "extra")
            rep[key].append((x, y, c))
    skin_c = np.clip(cp.tones(pup.palette["skin"])["mid"], 0, 255).astype(np.uint8)
    browset = {(x, y) for x, y, c in rep["brow"]}
    eyeset = {(x, y) for x, y, c in rep["eye"]}
    for x, y, c in rep["brow"]:
        if y - 1 >= 0 and (x, y - 1) not in browset and (x, y - 1) not in eyeset and al[y - 1, x] and not occ[y - 1, x] \
                and face[min(63, y + 1), x] and (y - 2 < 0 or al[y - 2, x]):
            out[y - 1, x, :3] = skin_c
            rep["extra"].append((x, y - 1, "s"))                              # forehead pixel: protected from despeckle, not a mark
    rep["anchor"], rep["mouth_anchor"] = (ex, ey), (mx, my)
    return out, rep


# --------------------------------------------------------------------------------------------------------- authored emblems
# Anti-pattern: the default heraldic cross (the prompt's "gold cross" smeared into a blob). Brisa's charge is her own: a rondel over a
# downward chevron, light from the upper right (right arm lit, left arm shaded).
EMBLEMS = {
    "brisa": dict(part="shield", boss="shield boss", stripe="shield rim",
                  rows=["..gHG..",
                        ".......",
                        "g.....G",
                        "gg...GG",
                        ".gg.GG.",
                        "..gGG..",
                        "...G..."],
                  origin=(3, 2),                          # (col,row) of the stamp that sits on the boss centre
                  cols=dict(G=(222, 178, 74), H=(250, 222, 140), g=(166, 120, 50))),
}


def emblem(rgba, pup, pose, rep=None):
    """Clear the painted stripe/blob on the shield field and stamp the authored charge. Returns (rgba, pixel count)."""
    e = EMBLEMS.get(pup.name)
    if e is None:
        return rgba, 0
    parts = {q.name: q for q in cp.zsorted(pup, pose)}
    al = rgba[..., 3] > 0
    field = cp.mask_of(parts[e["part"]]) & ndi.binary_erosion(al, N4, border_value=0)
    field &= ndi.binary_erosion(cp.mask_of(parts[e["part"]]), N4, border_value=0)
    out = rgba.copy()
    rgb = out[..., :3].astype(int)
    crimson = field & (rgb[..., 0] > rgb[..., 1] * 2) & (rgb[..., 0] > rgb[..., 2] * 2)        # the painted red field
    clear = field & ~crimson                                                                     # gold blob + olive stripe
    if clear.any() and crimson.any():
        _, (iy, ix) = ndi.distance_transform_edt(~crimson, return_indices=True)
        out[..., :3][clear] = out[..., :3][iy[clear], ix[clear]]
    (bx, by), _, _ = parts[e["boss"]].geo
    ox, oy = e["origin"]
    n = 0
    for r, row in enumerate(e["rows"]):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = int(round(bx - 0.5)) + c - ox, int(round(by - 0.5)) + r - oy
            if 0 <= x < 64 and 0 <= y < 64 and field[y, x]:
                out[y, x, :3] = e["cols"][ch]; n += 1
                if rep is not None:
                    rep["extra"].append((x, y, "E"))
    return out, n


# --------------------------------------------------------------------------------------------------------- turned hands
def hands(rgba, pup, pose, rep):
    """A fist seen at 3/4 shows the back of the hand: a 1-px finger crease across it, perpendicular to the forearm, just past the middle.
    Anti-pattern: the 'mitten' blob. Drawn only on the fist's own visible interior pixels (depth-safe), in a hue-shifted shadow of its colour."""
    import puppet_restack as pr
    _, _, order, owner = cp.render(pup, pose)
    al = rgba[..., 3] > 0
    inner = ndi.binary_erosion(al, N4, border_value=0)
    out = rgba.copy()
    rep.setdefault("hands", {})
    for i, q in enumerate(order):
        if not any(k in q.name for k in ("fist", "hand")) or q.kind != "poly":
            continue
        vis = (owner == i) & inner
        side = "near" if q.name.startswith("near") else "far"
        arm = next((r for r in order if r.name.startswith(side) and ("forearm" in r.name or "bracer" in r.name or "sleeve forearm" in r.name)), None)
        if vis.sum() < 4 or arm is None:
            rep["hands"][q.name] = 0
            continue
        c = np.array(q.geo).mean(0)
        a0 = np.array(arm.geo).mean(0)
        d = c - a0; d /= max(1e-6, np.linalg.norm(d))
        ys, xs = np.nonzero(vis)
        proj = (xs + 0.5 - c[0]) * d[0] + (ys + 0.5 - c[1]) * d[1]
        crease = np.abs(proj - 0.4) <= 0.55
        if not crease.any():
            crease = np.abs(proj - 0.4) <= np.sort(np.abs(proj - 0.4))[min(1, len(proj) - 1)] + 1e-6
        n = 0
        for x, y in zip(xs[crease], ys[crease]):
            out[y, x, :3] = np.clip(pr.ramp(tuple(int(v) for v in rgba[y, x, :3]))["sh"] * 0.92, 0, 255).astype(np.uint8)
            rep["extra"].append((int(x), int(y), "h")); n += 1
        rep["hands"][q.name] = n
    return out
