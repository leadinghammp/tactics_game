"""Method F: one clean 3D model per class, in the front sprite's design and colours, posed and seen from four sides.

The torso is complete under the arms, limbs are rounded tubes rooted inside it, and one sword is used everywhere.
"""
import time

import numpy as np

import common as cm
import finish
import kil
import method_e as e

L = dict(zip("sShHjbBnmMdgUwko", range(1, 17)))
# F's own 16 colours: the shared Cavalier palette with gold3 (never used on the map sprite) swapped for umber4, the
# dark brown that outlines hair and boots (umber3 'j' reads red against them).
PAL = kil.PAL.copy()
PAL[L["U"] - 1] = [int(cm.MASTER["umber"][4][i:i + 2], 16) / 255 for i in (1, 3, 5)]
SWORD, LEG_R, LEG_L, TORSO, HEAD, ARM_L, ARM_R = range(1, 8)
LIMBS = (LEG_R, LEG_L, ARM_L, ARM_R)                                    # the only parts tidy may clean
C = 15.5                                                                  # the turning axis, in x and in z

# ---- head and torso: front, back and profile drawings (profile: left = back, right = face)
def sym(*halves):
    """rows written as their left half (x up to the centre line), mirrored: every design is symmetric"""
    return [h + h[::-1] for h in halves]


# the source sprite's design, made symmetric: gold collar, gorget line, darker plate under it, the blue band, plate
# shading toward the sides, belt with a gold buckle, blue skirt. Light comes from above, so shading is symmetric too.
TORSO_FRONT = sym("dMmgg", "dmddd", "dMMMM", "dMmBB", "dmmmm", ".dMmm", ".dkMm", ".kkkg", ".nBBB", ".BBbB", ".nBnB")
TORSO_BACK = sym("dMmmm", "dmmmm", "dMmmm", "dMmmm", "dMMmm", ".dMMm", ".dkMM", ".kkkk", ".nBBB", ".BBBB", ".nBnB")
TORSO_SIDE = ["..MmmM..", ".MmmmM..", ".MbbbbM.", ".MmmmmM.", ".MmmmmM.", ".MmmmmM.", ".MMmmMM.", ".kkkkkk.",
              ".BBBBBB.", ".BBbbBB.", ".nBBBBn."]


def own(ch):
    """the letter's colour; only colours the front sprite really has (no silent substitutes)"""
    if L[ch] not in e.USED and ch != "U":                                # U: umber4, F's own darkest brown
        raise ValueError(f"colour {ch!r} is not in the front sprite")
    return L[ch]


def hull(front, back, side, top, x0, z0):
    vox = {}
    for j, row in enumerate(side):
        xs = [x0 + i for i, ch in enumerate(front[j]) if ch != "."]
        zs = [z0 + i for i, ch in enumerate(row) if ch != "."]
        for x in xs:
            edge = x in (xs[0], xs[-1])
            lo, hi = zs[0] + edge, zs[-1] - edge                          # rounded corners
            for z in range(lo, hi + 1):
                vox[(x, top + j, z)] = own(row[z - z0])
            vox[(x, top + j, lo)] = own(back[j][x - x0])
            vox[(x, top + j, hi)] = own(front[j][x - x0])
    for (x, y, z) in list(vox):                                          # a side view sees these: the side design
        if (x - 1, y, z) not in vox or (x + 1, y, z) not in vox:
            vox[(x, y, z)] = own(side[y - top][z - z0])
    return vox


# the head: per row the width (front sprite) and depth (profile); a rounded cross-section between them
HEAD_ROWS = {3: (13, 18, 13, 18), 4: (12, 19, 12, 19), 5: (11, 20, 11, 20), 6: (11, 20, 11, 20), 7: (11, 20, 11, 20),
             8: (11, 20, 11, 20), 9: (12, 19, 11, 20), 10: (12, 19, 12, 20), 11: (13, 18, 13, 19), 12: (14, 17, 14, 18)}
NOSE = [(15, 10, 21), (16, 10, 21)]


def is_hair(x, y, z):
    side = abs(x - 15.5) >= 3.5
    return y <= 8 or (y == 9 and side) or z <= 15                         # sideburns on the upper row only


# the hair seen from the front, rows 3-9 over x 11-20: crown highlight, bangs falling in strands, sideburn tips
HAIR_FRONT = dict(zip(range(3, 10), sym("..HHH", ".HHhh", "HHhHH", "HhHHh", "HhHhH", "jHjHH", ".j...")))


def strand(x, y, z):
    """light strands every 30 degrees round the head, measured from the back centre (the same on both sides)"""
    a = np.degrees(np.arctan2(abs(x - 15.5), 15.5 - z))
    return y >= 5 and (a + 15) % 30 < 6


def head_voxels():
    shape = set(NOSE)
    for y, (x0, x1, z0, z1) in HEAD_ROWS.items():
        xc, zc, rx, rz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0 + 1) / 2, (z1 - z0 + 1) / 2
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if abs((x - xc) / rx) ** 2.5 + abs((z - zc) / rz) ** 2.5 <= 1.0:
                    shape.add((x, y, z))
    lowest = {}
    for x, y, z in shape:
        if is_hair(x, y, z):
            lowest[x] = max(lowest.get(x, 0), y)
    vox = {}
    for x, y, z in shape:
        if not is_hair(x, y, z):
            vox[(x, y, z)] = own("s")
        elif y >= 11 and y == lowest[x]:
            vox[(x, y, z)] = own("j")                                    # the nape: a thin rim at the back
        else:                                                            # lit from above: the same from every side
            top = (x, y - 1, z) not in shape
            vox[(x, y, z)] = own("h") if top and abs(x - 15.5) + abs(z - 15.5) <= 3 else \
                own("h") if strand(x, y, z) else own("H")
    for y, row in HAIR_FRONT.items():                                    # the front face carries the front design
        for x, ch in enumerate(row, 11):
            zs = [z for (u, v, z) in shape if (u, v) == (x, y)]
            if ch != "." and zs and is_hair(x, y, max(zs)):
                vox[(x, y, max(zs))] = own(ch)
    return vox


HEAD_VOX = head_voxels()

TORSO_VOX = hull(TORSO_FRONT, TORSO_BACK, TORSO_SIDE, 12, 11, 12)
# eyes are features on the model, drawn where a view sees them (front: the front sprite's own eyes; side: one column)
FRONT_EYES = {(13, 9): "o", (14, 9): "o", (13, 10): "w", (14, 10): "o",
              (17, 9): "o", (18, 9): "o", (17, 10): "o", (18, 10): "w"}
BLINK = {(13, 9): "s", (14, 9): "s", (13, 10): "o", (14, 10): "o",
         (17, 9): "s", (18, 9): "s", (17, 10): "o", (18, 10): "o"}
GRID = np.stack(np.meshgrid(np.arange(32), np.arange(32), np.arange(32), indexing="ij"), -1).astype(float)  # x, y, z


HIP_Y = 22
# Optional texture (method_g: colours painted back from chosen RD Flow redraws) and labelling. TEX maps a model key to
# a colour: (part, (x, y, z)) for head and torso voxels, ("arm" | "leg", tenth along the limb), ("boot", row).
# LABELS, when a dict, records which model key each written voxel came from (flat index z * 1024 + y * 32 + x).
TEX = {}
LABELS = None


def mark(z, y, x, key):
    if LABELS is not None:
        LABELS[int(z) * 1024 + int(y) * 32 + int(x)] = key


def leaned(y, lean):
    """forward shift of a row: nothing at the hip, the whole lean at the shoulders and above"""
    return int(round(lean * min(1.0, max(0.0, (HIP_Y - y) / 10))))


def put(vol, vox, part, move=(0, 0, 0), lean=0):
    for (x, y, z), c in vox.items():
        zz, yy, xx = z + move[2] + leaned(y, lean), y + move[1], x + move[0]
        vol[zz, yy, xx] = TEX.get((part, (x, y, z)), c) + 100 * part
        mark(zz, yy, xx, (part, (x, y, z)))


def limb(vol, part, a, b, bands, radius, root_radius=None):
    """a rounded tube from joint a to end b. bands: (up to this share of the length, colour[, lit colour]); the lit
    colour, where given, is a strip down the front-left of the tube (light from the upper left)"""
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    t = np.clip(((GRID - a) @ ab) / (ab @ ab), 0, 1)
    off = GRID - (a + t[..., None] * ab)
    r = np.where(t < 0.25, root_radius or radius, radius)
    hit = (off ** 2).sum(-1) <= r ** 2
    low = 0.0
    lit = (off[..., 2] > 0.7) & (off[..., 0] < 0.2)
    for upto, colour, *bright in bands:
        band = hit & (t >= low) & (t <= upto)
        x, y, z = np.nonzero(band)
        vol[z, y, x] = own(colour) + 100 * part                          # the same colour from every side
        if bright:
            x, y, z = np.nonzero(band & lit)
            vol[z, y, x] = own(bright[0]) + 100 * part
        low = upto + 1e-9
    kind = "arm" if part in (ARM_L, ARM_R) else "leg"                     # both arms share one texture, both legs too
    tenth = np.rint(t * 10)
    for k in range(11):
        x, y, z = np.nonzero(hit & (tenth == k))
        if (kind, k) in TEX:
            vol[z, y, x] = TEX[(kind, k)] + 100 * part
        for q in zip(z, y, x):
            mark(*q, (kind, k))


ARM = ((0.22, "m"), (0.34, "g"), (0.62, "B"), (0.84, "H"), (1.0, "s"))
# legs after the chosen redraws, one band per visible row below the skirt (hip y 21.5 to ankle y 26): brown thigh,
# a dark knee band behind the gold knee cop, a light turned-down cuff, a dark red-brown boot shaft; the boot foot
# below is dark red-brown with the darkest brown sole
LEG = ((0.45, "H", "h"), (0.62, "j"), (0.8, "H", "h"), (1.0, "j", "H"))


def sword(vol, hand, d):
    """the one sword, after the chosen redraws: a blade three voxels wide (light edge, steel, shaded edge) and two
    thick, narrowing to a one-voxel point; a five-wide gold guard, a brown grip and a gold pommel"""
    d = np.array(d, float) / np.linalg.norm(d)
    u = np.cross(d, (0, 0, 1))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)

    def dot(p, ch):
        x, y, z = np.clip(np.floor(p + 0.5).astype(int), 0, 31)
        vol[z, y, x] = own(ch) + 100 * SWORD
        mark(z, y, x, ("sword",))

    for t in np.arange(1.5, 9.6, 0.25):
        for du in (-1, 0, 1):
            if t < 7.9 or (t < 8.7 and du < 1) or du == 0:                # the blade narrows to a point
                for dv in (0, 1):                                        # one corner of the edge catches the light
                    ch = "w" if (du, dv) == (-1, 0) else "M" if du == 1 else "m"
                    dot(hand + d * t + (u * du + v * dv) * 0.9, ch)
    for t in (-2, -1, 0, 1, 2):
        dot(hand + d * 1.2 + u * t * 0.9, "g")
    dot(hand - d * 0.6, "H")
    dot(hand - d * 1.5, "g")


# pose -> (sword hand direction from the shoulder, blade direction, lean forward)
POSE = dict(rest=((-0.45, 0.89, 0.1), (-0.4, 0.7, 0.6), 0),            # blade down and forward, readable from the side
            windup=((-0.75, -0.6, -0.25), (-0.2, -0.9, -0.4), -1),    # upright: stays inside the cell
            slash=((-0.45, 0.25, 0.86), (0.4, 0.6, 0.7), 2),
            follow=((-0.6, 0.6, 0.53), (0.45, 0.75, 0.5), 2),
            block=((-0.45, 0.05, 0.89), (0.55, -0.75, 0.37), 0),
            parry=((-0.85, -0.3, 0.45), (-0.3, -0.65, 0.7), 0),
            hurt=((-0.85, 0.5, -0.2), (-0.25, 0.9, -0.3), -2))         # blade hangs: stays inside the cell
ARM_LENGTH = 5.5


def motion(clip, i):
    """-> (bob, lean): the walk bobs; idle keeps the body still (frame 2 is a blink, ART_STYLE.md)"""
    return (-(i % 2) if clip == "walk" else 0), POSE.get(clip, POSE["rest"])[2]


def pose(clip, i):
    vol = np.zeros((32, 32, 32), np.float32)
    hand_dir, blade_dir, lean = POSE.get(clip, POSE["rest"])
    bob, lean = motion(clip, i)
    swing = (1, 0, -1, 0)[i] if clip == "walk" else 0
    if clip == "walk":
        stride, lift = ((3, -3), (0, 0), (-3, 3), (0, 0))[i], ((0, 1), (0, 2), (1, 0), (2, 0))[i]
    elif clip in ("idle",):
        stride, lift = (0, 0), (0, 0)
    else:
        stride, lift = (-2, 2), (0, 0)
    for part, x, s, up in ((LEG_R, 13.0, stride[0], lift[0]), (LEG_L, 18.0, stride[1], lift[1])):
        hip, ankle = np.array((x, 21.5 + bob, C)), np.array((x, 26.0 - up, C + s))
        limb(vol, part, hip, ankle, LEG, 1.7, 1.9)
        knee = hip + 0.5 * (ankle - hip) + (0, 0, 1.4)                   # the knee cop stands out at the front
        for q in np.argwhere(((GRID - knee) ** 2).sum(-1) <= 1.1 ** 2):
            vol[q[2], q[1], q[0]] = own("g") + 100 * part
            mark(q[2], q[1], q[0], ("knee", 0))
        zc = int(np.floor(C + s))
        for bx in (int(x) - 1, int(x), int(x) + 1):                     # a boot with a flat sole on row 28
            for by in (27 - up, 28 - up):
                for bz in range(zc - 1, zc + 3):
                    if not (by == 27 - up and bz == zc + 2):             # rounded toe
                        vol[bz, by, bx] = TEX.get(("boot", by - 27 + up), own("jU"[by - 27 + up])) + 100 * part
                        mark(bz, by, bx, ("boot", by - 27 + up))
    body = (0, bob, 0)
    put(vol, TORSO_VOX, TORSO, body, lean)
    put(vol, HEAD_VOX, HEAD, body, lean)
    shoulder = np.array((10.5, 14.5 + bob, C + leaned(14.5, lean)))
    d = np.array(hand_dir, float)
    hand = shoulder + ARM_LENGTH * d / np.linalg.norm(d)
    limb(vol, ARM_R, shoulder, hand, ARM, 1.6, 2.3)
    other = np.array(dict(block=(-0.25, 0.3, 0.92)).get(clip, (0.35, 0.94, 0.45 * swing)), float)
    shoulder_l = np.array((20.5, 14.5 + bob, C + leaned(14.5, lean)))
    limb(vol, ARM_L, shoulder_l, shoulder_l + ARM_LENGTH * other / np.linalg.norm(other), ARM, 1.6, 2.3)
    sword(vol, hand, blade_dir)
    return vol


# the side views are turned toward the viewer, not seen in profile (rig masters at 3/4, user's rule): degrees from
# facing the viewer, 90 would be a profile. The left view is the right view mirrored: the model is symmetric apart
# from the sword, so this only moves the sword to the near hand, where the body cannot hide it.
SIDE_TURN = 55


def turn_angle(facing):
    return np.radians(dict(right=SIDE_TURN, left=-SIDE_TURN)[facing])


def view(vol, facing):
    """-> (packed, source voxel per pixel, mirrored): what render() shows for this facing"""
    if facing == "left":
        packed, src = project(vol, "right")
        return packed[:, ::-1].copy(), src[:, ::-1].copy(), True
    return (*project(vol, facing), False)


def project(vol, facing):
    """one posed model seen from one side -> (packed: depth * 1000 + value per pixel, 0 empty; source: the flat model
    index z * 1024 + y * 32 + x of the voxel each pixel shows, -1 empty). Front and back are exact quarter turns; the
    side views are ray cast through the turned model by the Kiln kernel ray."""
    if facing in ("down", "up"):
        packed = np.array(kil.MOD.nearest(np.ascontiguousarray(e.turn(vol, facing)[None], np.float32)))[0]
        where = e.turn(np.arange(32 ** 3).reshape(32, 32, 32), facing)
        yy, xx = np.indices((32, 32))
        src = np.where(packed > 0, where[np.maximum(packed // 1000 - 1, 0).astype(int), yy, xx], -1)
        return packed, src
    a = turn_angle(facing)
    cs, sn = float(np.cos(a)), float(np.sin(a))
    hit = np.array(kil.MOD.ray(np.ascontiguousarray(vol[None], np.float32), cs, sn))[0]
    k = hit - 1
    yy, xx = np.indices((32, 32))
    mx = np.floor(15.5 + (xx - 15.5) * cs - (k * 0.5 - 24.0) * sn + 0.5).astype(int).clip(0, 31)
    mz = np.floor(15.5 + (xx - 15.5) * sn + (k * 0.5 - 24.0) * cs + 0.5).astype(int).clip(0, 31)
    seen = hit > 0
    packed = np.where(seen, (np.floor(k / 2) + 1) * 1000 + vol[mz, yy, mx], 0).astype(np.float32)
    return packed, np.where(seen, mz * 1024 + yy * 32 + mx, -1)


FRONT_Z = {}
for (_x, _y, _z) in HEAD_VOX:
    FRONT_Z[(_x, _y)] = max(FRONT_Z.get((_x, _y), _z), _z)


def eyes(packed, keys):
    """write the eyes into the projected frames where the head itself is the visible part (left frames are drawn as
    right frames and mirrored afterwards)"""
    for n, (clip, facing, i) in enumerate(keys):
        bob, lean = motion(clip, i)
        facing = "right" if facing == "left" else facing
        if facing == "down":
            marks = {(x, y + bob): ch for (x, y), ch in (BLINK if clip == "idle" and i == 1 else FRONT_EYES).items()}
        elif facing in ("right", "left"):                                # the front eyes on the model, turned
            a = turn_angle(facing)
            marks = {}
            for (x, y), ch in FRONT_EYES.items():
                z = FRONT_Z[(x, y)] + leaned(y, lean)
                sx = int(np.floor(15.5 + (x - 15.5) * np.cos(a) + (z - 15.5) * np.sin(a) + 0.5))
                depth = np.floor(-(x - 15.5) * np.sin(a) + (z - 15.5) * np.cos(a) + 24.0) + 1
                v = int(packed[n, y + bob, sx])
                if abs(v // 1000 - depth) <= 1 and (sx, y + bob) not in marks:  # only where the eye is not hidden
                    marks[(sx, y + bob)] = ch
        else:
            marks = {}
        for (x, y), ch in marks.items():
            v = int(packed[n, y, x])
            if (v % 1000) // 100 == HEAD:
                packed[n, y, x] = v // 1000 * 1000 + 100 * HEAD + own(ch)
    return packed


def pieces(mask):
    """8-connected groups in a frame"""
    left, n = set(zip(*np.nonzero(mask))), 0
    while left:
        stack, n = [left.pop()], n + 1
        while stack:
            y, x = stack.pop()
            for v in (y - 1, y, y + 1):
                for u in (x - 1, x, x + 1):
                    if (v, u) in left:
                        left.remove((v, u))
                        stack.append((v, u))
    return n


# Line colour for each colour: one or two steps darker in the Cavalier's palette (ART_STYLE: outline = darkest step of
# the material it borders). Ink 'o' only where the palette has nothing darker; the eyes and the sword's outline are
# the emphasis and stay ink.
DARKER = {"s": "j", "S": "j", "h": "U", "H": "U", "j": "U", "U": "o", "b": "n", "B": "n", "n": "o", "m": "d",
          "M": "d", "d": "o", "g": "j", "w": "d", "k": "o", "o": "o"}
DARK = np.array([L[DARKER[c]] for c in sorted(L, key=L.get)], np.float32)


def render():
    """-> (frame keys, packed nearest voxels with eyes, RGBA frames): the only render path"""
    keys = cm.frame_list()
    bodies = {}
    packed = np.stack([project(bodies.setdefault((c, i), pose(c, i)), "right" if f == "left" else f)[0]
                       for c, f, i in keys]).astype(np.float32)
    packed = eyes(packed, keys)
    left = [n for n, k in enumerate(keys) if k[1] == "left"]
    packed[left] = packed[left][:, :, ::-1]                              # the left view: the right view mirrored
    return keys, packed, kil.u8(kil.MOD.tidy(packed, PAL, DARK, float(L["o"])))


def main():
    t0 = time.time()
    keys, packed, rgba = render()
    frames = {cm.key(*f): rgba[n] for n, f in enumerate(keys)}
    seen = (packed.astype(int) % 1000) // 100 == SWORD
    used = {tuple(c) for a in frames.values() for c in a[a[..., 3] > 0][:, :3]}
    allowed = {tuple(int(round(v * 255)) for v in c) for c in PAL}            # the source's colours plus umber4 for lines
    split = {k: pieces(a[..., 3] > 0) for k, a in frames.items()}
    finish.write("F", frames, dict(build_seconds=round(time.time() - t0, 2), colours_outside_palette=len(used - allowed),
                                   frames_in_pieces=[k for k, n in split.items() if n > 1],
                                   fewest_sword_pixels=int(seen.sum((1, 2)).min()),
                                   most_sword_pixels=int(seen.sum((1, 2)).max()),
                                   hidden_sword=[cm.key(*f) for n, f in enumerate(keys) if seen[n].sum() < 6]))
    finish.compare(("B", "E", "F"))


if __name__ == "__main__":
    main()
