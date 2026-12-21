"""Audit of method F: measures the frames for inconsistencies instead of judging by eye."""
import json
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw

import common as cm
import kil
import method_e as e
import method_f as f

keys, packed, rgba = f.render()
part = (packed.astype(int) % 1000) // 100                          # which component shows at each pixel, before tidy
names = {f.SWORD: "sword", f.LEG_R: "leg_r", f.LEG_L: "leg_l", f.TORSO: "torso", f.HEAD: "head", f.ARM_L: "arm_l",
         f.ARM_R: "arm_r"}
pal = {tuple(int(round(c * 255)) for c in f.PAL[i]): i + 1 for i in range(len(f.PAL))}
letter = {v: k for k, v in f.L.items()}
idx = np.zeros(part.shape, int)
for n in range(len(keys)):
    for y, x in zip(*np.nonzero(rgba[n, ..., 3])):
        idx[n, y, x] = pal[tuple(int(v) for v in rgba[n, y, x, :3])]
K = {cm.key(*k): n for n, k in enumerate(keys)}
out = {}

# 1. rigid parts: head should be the same picture in every idle/walk frame of a facing, moved only by the bob
rigid = defaultdict(dict)
for fc in cm.FACINGS:
    for p in (f.HEAD, f.TORSO):
        ref = None
        for c, ff, i in keys:
            if ff != fc or c not in ("idle", "walk"):
                continue
            n = K[cm.key(c, ff, i)]
            m = part[n] == p
            ys, xs = np.nonzero(m)
            shape = (m[ys.min():, :], int(ys.min()))
            if ref is None:
                ref = m.sum()
            rigid[names[p]][f"{fc}:{c}{i}"] = int(m.sum()) - int(ref)
out["rigid_area_change_vs_first"] = {k: {kk: v for kk, v in d.items() if v} for k, d in rigid.items()}

# 2. colours each component shows from each side (idle frame)
cols = {}
for fc in cm.FACINGS:
    n = K[cm.key("idle", "down", 0)] if fc == "down" else K[cm.key("walk", fc, 1)]
    for p in (f.HEAD, f.TORSO, f.ARM_R, f.LEG_R):
        c = Counter(letter.get(v, "?") for v in idx[n][part[n] == p] if v)
        cols[f"{names[p]}:{fc}"] = "".join(f"{k}{v} " for k, v in c.most_common())
out["colours_by_side"] = cols

# 3. left must be the mirror of right in everything except the sword arm side
mir = {}
for c, fc, i in keys:
    if fc != "right":
        continue
    a, b = rgba[K[cm.key(c, "right", i)]], rgba[K[cm.key(c, "left", i)]][:, ::-1]
    mir[f"{c}{i}"] = int((a != b).any(-1).sum())
out["left_vs_mirrored_right_pixels"] = mir

# 4. feet and head top: ground line and bob
lines = {}
for c, fc, i in keys:
    n = K[cm.key(c, fc, i)]
    ys = np.nonzero(rgba[n, ..., 3].any(1))[0]
    hy = np.nonzero((part[n] == f.HEAD).any(1))[0]
    lines[cm.key(c, fc, i)] = (int(ys.max()), int(hy.min()))
out["bottom_and_head_top"] = {k: v for k, v in lines.items() if k.startswith(("idle", "walk"))}

# 5. horizontal drift of the head centre within a facing
drift = {}
for fc in cm.FACINGS:
    xs = []
    for c, ff, i in keys:
        if ff == fc:
            n = K[cm.key(c, ff, i)]
            hx = np.nonzero((part[n] == f.HEAD).any(0))[0]
            xs.append((hx.min() + hx.max()) / 2)
    drift[fc] = [min(xs), max(xs)]
out["head_centre_x_range"] = drift

# 6. loose pixels after tidy: a colour with no same colour among its 8 neighbours, outline excluded, by component
loose = Counter()
where = defaultdict(list)
for n, k in enumerate(keys):
    a = np.pad(idx[n], 1)
    for y, x in zip(*np.nonzero(idx[n])):
        v = idx[n, y, x]
        if v == f.L["o"]:
            continue
        nb = a[y:y + 3, x:x + 3].copy()
        nb[1, 1] = 0
        if not (nb == v).any():
            loose[names.get(part[n, y, x], "?") + ":" + letter.get(v, "?")] += 1
            where[names.get(part[n, y, x], "?")].append(cm.key(*k))
out["loose_pixels_by_part"] = dict(loose)

# 7. holes: transparent pixels enclosed by the figure
holes = {}
for n, k in enumerate(keys):
    m = rgba[n, ..., 3] > 0
    outside = np.zeros_like(m)
    stack = [(0, 0)]
    while stack:
        y, x = stack.pop()
        if 0 <= y < 32 and 0 <= x < 32 and not m[y, x] and not outside[y, x]:
            outside[y, x] = True
            stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    h = int((~m & ~outside).sum())
    if h:
        holes[cm.key(*k)] = h
out["enclosed_holes"] = holes

# 8. visible length of each limb, by facing, idle/walk only
lim = defaultdict(list)
for c, fc, i in keys:
    if c in ("idle", "walk"):
        n = K[cm.key(c, fc, i)]
        for p in (f.ARM_R, f.ARM_L, f.LEG_R, f.LEG_L, f.SWORD):
            lim[f"{names[p]}:{fc}"].append(int((part[n] == p).sum()))
out["visible_pixels_idle_walk"] = {k: [min(v), max(v)] for k, v in lim.items()}

# 9. the source sprite against the model's front
src = e.MASTER
mod = rgba[K["idle_down_0"]]
both = (src[..., 3] > 0) | (mod[..., 3] > 0)
out["front_vs_source"] = dict(same=round(float(((src == mod).all(-1) & both).sum() / both.sum()), 3),
                              source_px=int((src[..., 3] > 0).sum()), model_px=int((mod[..., 3] > 0).sum()))
out["frames_touching_cell_edge"] = [cm.key(*k) for n, k in enumerate(keys)
                                    if rgba[n, [0, -1], :, 3].any() or rgba[n, :, [0, -1], 3].any()]
out["sword_pixels_min"] = {cm.key(*k): int((part[n] == f.SWORD).sum()) for n, k in enumerate(keys)
                           if (part[n] == f.SWORD).sum() < 8}
# 12. symmetry: in front and back frames the head and torso mirror about x = 15.5 (only the sword and the
# posed arms may differ). Counts pixels of those parts whose mirror pixel has another colour.
rigid = (f.HEAD, f.TORSO)
asym = {}
for n, (clip, facing, i) in enumerate(keys):
    if facing in ("down", "up") and clip in ("idle", "walk"):
        m = np.isin(part[n], rigid) & np.isin(part[n][:, ::-1], rigid)
        a = rgba[n][..., :3]
        asym[cm.key(clip, facing, i)] = int(((a != a[:, ::-1]).any(-1) & m).sum())
out["asymmetric_rigid_pixels"] = asym
print(json.dumps(out, indent=1))

# enlarged heads: source, then idle from each side, and the back of the walk
show = [("source", src)] + [(fc, rgba[K[cm.key("idle", "down", 0)] if fc == "down" else K[cm.key("walk", fc, 1)]])
                            for fc in ("down", "right", "up", "left")]
show.insert(2, ("blink", rgba[K["idle_down_1"]]))
im = Image.new("RGBA", (len(show) * 200, 210), (90, 130, 80, 255))
d = ImageDraw.Draw(im)
for j, (name, a) in enumerate(show):
    im.alpha_composite(Image.fromarray(a[0:20, 6:26]).resize((200, 200), 0), (j * 200, 10))
    d.text((j * 200 + 4, 0), name, fill=(255, 255, 0, 255))
im.save(cm.OUT / "F" / "audit_heads.png")
