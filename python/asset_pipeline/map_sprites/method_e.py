"""Method E: the front sprite is the only source. Its components get depth, are posed in 3D and seen from four sides.

No image model, no repainting and no mirroring: every frame is the same voxels turned. Voxel axes: x screen right and
y down as in the front sprite, z toward the viewer. The turning axis is x = z = 15.5, so quarter turns are exact.
"""
import time

import numpy as np
from PIL import Image, ImageDraw

import common as cm
import finish
import kil

PAL = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in cm.palette_hex()]


def ix(family, step):
    return cm.palette_hex().index(cm.MASTER[family][step]) + 1


INK, HAIR, HAIR_DARK = ix("ink", 7), ix("umber", 1), ix("umber", 3)
MASTER = cm.to_cell(Image.open(cm.OUT / "B" / "masters" / "down_0.png"))[0]
FRONT = np.zeros((32, 32), int)
for y, x in zip(*np.nonzero(MASTER[..., 3])):
    FRONT[y, x] = PAL.index(tuple(int(v) for v in MASTER[y, x, :3])) + 1

# ---- the components, marked on the front sprite (dump_front.py prints it)
ORDER = ("sword", "head", "arm_r", "arm_l", "leg_r", "leg_l", "torso")   # earlier parts claim pixels first
DEPTH = dict(head=1.05, arm_r=1.1, arm_l=1.1, leg_r=1.2, leg_l=1.2, torso=0.85)     # half depth / half width
CAP = dict(head=5.0, arm_r=2.0, arm_l=2.0, leg_r=2.5, leg_l=2.5, torso=3.5)            # a wide row is not a deep one
SKIN = ix("skin_fair", 1)


def inside(poly):
    m = Image.new("L", (320, 320), 0)
    ImageDraw.Draw(m).polygon([(x * 10, y * 10) for x, y in poly], fill=255)
    return np.array(m)[5::10, 5::10] > 0


def box(x0, y0, x1, y1):
    return inside([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


REGION = dict(sword=inside([(7, 22), (11, 22), (11, 24), (9, 30), (3, 30), (3, 27)]),
              head=box(9, 2, 23, 12) | box(13, 12, 19, 13), arm_r=box(6, 14, 12, 23), arm_l=box(20, 14, 26, 24),
              leg_r=box(8, 23, 16, 30), leg_l=box(16, 23, 24, 30), torso=box(0, 0, 32, 32))


def masks():
    opaque = FRONT > 0
    pad = np.pad(opaque, 1)
    outer = (FRONT == INK) & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    body = opaque & ~outer                                              # the silhouette line is redrawn per view
    out = {}
    for name in ORDER:
        out[name] = body & REGION[name]
        body &= ~out[name]
    return out


MASKS = masks()


def solid(name):
    """-> {(x, y, z): colour} for one component: a rounded cross-section per row"""
    mask, k = MASKS[name], DEPTH[name]
    vox = {}
    for y in range(32):
        xs = np.nonzero(mask[y])[0]
        if not len(xs):
            continue
        fill = [x for x in xs if FRONT[y, x] != INK] or list(xs)
        cx, a = (xs.min() + xs.max()) / 2, (xs.max() - xs.min() + 1) / 2
        b = max(1.0, min(a * k, CAP[name]))
        for x in xs:
            depth = b * max(0.0, 1 - abs((x - cx) / a) ** 3) ** (1 / 3)        # fuller than a circle
            z0, z1 = int(np.ceil(15.5 - depth)), int(np.floor(15.5 + depth))
            row = [int(FRONT[y, f]) for f in fill]
            side = max(set(row), key=row.count)                          # the row's main colour, for sides and back
            for z in range(z0, z1 + 1):
                colour = side
                if name == "head":                                       # profile: hair behind, the face in front
                    colour = HAIR_DARK if y >= 11 else HAIR
                    if (y in (9, 10, 11, 12) and z >= 15) or (y in (7, 8) and z >= 17):
                        colour = SKIN
                    if y in (9, 10) and z == 18:
                        colour = INK                                     # the eye
                vox[(int(x), y, z)] = int(colour)
            if name != "head" and FRONT[y, x] != INK:
                vox[(int(x), y, z0)] = int(FRONT[y, x])                  # the back carries the same design
            vox[(int(x), y, z1)] = int(FRONT[y, x])                      # the front shell is the master itself
            if name.startswith("leg") and y >= 27:                       # boot toes
                for t in (z1 + 1, z1 + 2):
                    vox[(int(x), y, t)] = side
    return vox


# ---- the only extra drawing: a profile of the two components that carry the identity, in the front sprite's colours.
# Left is the back, right is the face. (first row, first z, rows)
LETTER = dict(zip("sShHjbBnmMdgGwko", range(1, 17)))
PROFILE = dict(
    head=(3, 11, ["..HHHHHH..", ".HHHHHHHH.", "HHHHHHHHHj", "HHHHHHHHHj", "HHHHHHjHHj",
                  "HHHHHjsssj", "jHHHjsswos", ".jHHssswos", "..jjsssssS", "....jssS.."]),
    torso=(12, 12, ["..MmmM..", ".gmMMmg.", ".gmmmMg.", ".oMMmmmo", ".oMmmmMo", ".oMMmMMo", ".onMMMMo",
                    ".GGgggGg", ".nBBBBBn", ".BBBbBBB", ".nBBBBBn"]))


USED = sorted(set(FRONT[FRONT > 0].tolist()))


def hull(name):
    """the front sprite gives width and the front and back faces; the profile gives depth and the sides"""
    top, z0, rows = PROFILE[name]
    vox = {}
    for j, row in enumerate(rows):
        y = top + j
        xs = np.nonzero(MASKS[name][y])[0]
        zs = [z0 + i for i, ch in enumerate(row) if ch != "."]
        if not len(xs) or not zs:
            continue
        for x in xs:
            edge = x in (xs.min(), xs.max())
            front = zs[-1] - (1 if edge and len(zs) > 3 else 0)          # rounded corners
            back = zs[0] + (1 if edge and len(zs) > 3 else 0)
            for z in range(back, front + 1):
                c = LETTER[row[z - z0]]
                if c not in USED:                                        # nothing the front sprite does not have
                    c = min(USED, key=lambda u: sum((a - b) ** 2 for a, b in zip(PAL[u - 1], PAL[c - 1])))
                vox[(int(x), y, z)] = c
            if name == "torso" and FRONT[y, x] != INK:
                vox[(int(x), y, back)] = int(FRONT[y, x])                # the back carries the same design
            vox[(int(x), y, front)] = int(FRONT[y, x])                  # the front face is the sprite itself
    return vox


SOLID = {n: hull(n) if n in PROFILE else solid(n) for n in DEPTH}
GRIP = np.array((9.0, 21.0, 16.0))
for y, x in zip(*np.nonzero(MASKS["sword"])):                           # the resting blade points down and forward
    reach = np.hypot(x - GRIP[0], y - GRIP[1])
    z = int(min(29, round(GRIP[2] + 0.7 * reach)))
    SOLID.setdefault("sword", {})[(int(x), int(y), z)] = int(FRONT[y, x])
    SOLID["sword"][(int(x), int(y), z - 1)] = int(FRONT[y, x])

PIVOT = dict(arm_r=(10.5, 15.0, 15.5), arm_l=(21.0, 15.0, 15.5), leg_r=(13.5, 23.0, 15.5), leg_l=(18.0, 23.0, 15.5))


def matrix(pitch=0.0, roll=0.0):
    """pitch swings a hanging limb forward and up; roll swings it sideways"""
    p, r = np.radians(pitch), np.radians(roll)
    mx = np.array(((1, 0, 0), (0, np.cos(p), -np.sin(p)), (0, np.sin(p), np.cos(p))))
    mz = np.array(((np.cos(r), -np.sin(r), 0), (np.sin(r), np.cos(r), 0), (0, 0, 1)))
    return mz @ mx


def place(vol, part, vox, pivot=(0, 0, 0), m=np.eye(3), move=(0, 0, 0)):
    """turn a component about its joint; each target voxel looks back into the source, so no holes open"""
    pts = np.array(list(vox), float)
    pv, mv = np.array(pivot, float), np.array(move, float)
    ends = (pts - pv) @ m.T + pv + mv
    lo = np.clip(np.floor(ends.min(0)).astype(int), 0, 31)
    hi = np.clip(np.ceil(ends.max(0)).astype(int), 0, 31)
    grid = np.stack(np.meshgrid(*[np.arange(a, b + 1) for a, b in zip(lo, hi)], indexing="ij"), -1).reshape(-1, 3)
    back = np.rint((grid - pv - mv) @ m + pv).astype(int)
    for (x, y, z), s in zip(grid, back):
        c = vox.get((int(s[0]), int(s[1]), int(s[2])))
        if c is not None:
            vol[z, y, x] = c + 100 * part


def blade(vol, hand, d, part=1):
    """a drawn blade from the hand along d, two voxels thick from any side, in the front sprite's own steel"""
    d = np.array(d, float) / np.linalg.norm(d)
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)

    def put(p, colour):
        x, y, z = (int(np.floor(c + 0.5)) for c in p)
        if 0 <= x < 32 and 0 <= y < 32 and 0 <= z < 32:
            vol[z, y, x] = colour + 100 * part

    for t in np.arange(1.5, 9.6, 0.4):
        for du, dv, colour in ((0, 0, ix("ink", 0)), (1, 0, ix("slate", 0)), (0, 1, ix("slate", 0)),
                               (1, 1, ix("slate", 1))):
            put(hand + d * t + u * du * 0.8 + v * dv * 0.8 * (t < 8.6), colour)
    for t in (-2, -1, 0, 1, 2):
        put(hand + d * 1.0 + u * t, ix("gold", 1))


# pose -> (sword arm pitch, sword arm roll, blade direction, body lean forward)
CLASH = dict(windup=(155, 0, (-0.25, -0.45, -0.86), -1), slash=(70, 0, (0.55, 0.45, 0.7), 2),
             follow=(35, -15, (0.75, 0.6, 0.3), 2), block=(75, 0, (1, -0.15, 0.2), 0),
             parry=(85, 35, (-0.55, -0.75, 0.35), 0), hurt=(-35, 30, (-0.8, 0.3, -0.45), -2))


def pose(clip, i):
    """the whole body for one pose, before it is turned -> volume [z, y, x]"""
    vol = np.zeros((32, 32, 32), np.float32)
    lean, bob = 0, 0
    legs = dict(leg_r=(0, 0), leg_l=(0, 0))                              # pitch, lift
    arms = dict(arm_r=(0, 0), arm_l=(0, 0))                              # pitch, roll
    direction = None
    if clip == "idle":
        bob = i
    if clip == "walk":
        legs = (dict(leg_r=(38, 0), leg_l=(-38, 1)), dict(leg_r=(0, 0), leg_l=(10, 2)),
                dict(leg_r=(-38, 1), leg_l=(38, 0)), dict(leg_r=(10, 2), leg_l=(0, 0)))[i]
        bob = -(i % 2)
        swing = (1, 0, -1, 0)[i]
        arms = dict(arm_r=(-18 * swing, 0), arm_l=(30 * swing, 0))
    if clip in CLASH:
        pitch, roll, direction, lean = CLASH[clip]
        arms["arm_r"] = (pitch, roll)
        arms["arm_l"] = (75 if clip == "block" else 15, 0)
        legs = dict(leg_r=(-22, 0), leg_l=(25, 0))
    body = np.array((0, bob, lean))
    for n, (pitch, lift) in legs.items():
        place(vol, 2 if n == "leg_r" else 3, SOLID[n], PIVOT[n], matrix(pitch), (0, -lift, 0))
    place(vol, 4, SOLID["torso"], move=body)
    place(vol, 5, SOLID["head"], move=body)
    place(vol, 6, SOLID["arm_l"], PIVOT["arm_l"], matrix(*arms["arm_l"]), body)
    m = matrix(*arms["arm_r"])
    place(vol, 7, SOLID["arm_r"], PIVOT["arm_r"], m, body)
    if direction is None:
        place(vol, 1, SOLID["sword"], PIVOT["arm_r"], m, body)
    else:
        hand = (GRIP - PIVOT["arm_r"]) @ m.T + PIVOT["arm_r"] + body
        blade(vol, hand, direction)
        if clip == "slash":                                              # the path of the tip, from the windup on
            for t in np.linspace(0, 0.85, 40):
                d = (1 - t) * np.array(CLASH["windup"][2]) + t * np.array(direction)
                d /= np.linalg.norm(d)
                for r in (9.5, 10.5) if t > 0.4 else (10,):
                    x, y, z = np.floor(hand + d * r + 0.5).astype(int)
                    if 0 <= x < 32 and 0 <= y < 32 and 0 <= z < 32:
                        vol[z, y, x] = ix("ink", 0) + 100
    return vol


def turn(vol, facing):
    """a quarter turn about the vertical axis; facing is where the character's front points on screen"""
    if facing == "down":
        return vol
    if facing == "up":
        return vol[::-1, :, ::-1]
    if facing == "right":                                                # screen x = z, depth = 31 - x
        return vol.transpose(2, 1, 0)[::-1, :, :]
    return vol.transpose(2, 1, 0)[:, :, ::-1]                            # left: screen x = 31 - z, depth = x


def main():
    t0 = time.time()
    keys = cm.frame_list()
    bodies = {}
    vols = np.stack([turn(bodies.setdefault((c, i), pose(c, i)), f) for c, f, i in keys])
    t1 = time.time()
    lines = [0.0 if f == "down" and c in ("idle", "walk") else 1.0 for c, f, i in keys]
    rgba = kil.MOD.view(np.ascontiguousarray(vols), np.array(lines, np.float32), kil.PAL, float(INK))
    frames = {cm.key(*f): kil.u8(rgba)[n] for n, f in enumerate(keys)}
    front = frames["idle_down_0"]
    either = (front[..., 3] > 0) | (MASTER[..., 3] > 0)
    match = float(((front == MASTER).all(-1) & either).sum() / either.sum())
    used = {tuple(c) for a in frames.values() for c in a[a[..., 3] > 0][:, :3]}
    source = {tuple(c) for c in MASTER[MASTER[..., 3] > 0][:, :3]}
    finish.write("E", frames, dict(build_seconds=round(time.time() - t0, 2), pose_seconds=round(t1 - t0, 2),
                                   front_matches_master=round(match, 3), colours_not_in_master=len(used - source)))
    finish.compare(("B", "D", "E"))


if __name__ == "__main__":
    main()
