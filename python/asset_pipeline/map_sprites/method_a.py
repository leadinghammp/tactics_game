"""Method A: layered templates. Body pieces are drawn once here; a class would swap colours, head and weapon.

Left is the mirror of right. Layers: behind (weapon arm when it is behind), body, front (weapon arm), effect.
"""
import math
import time

import numpy as np

import common as cm
import finish
import kil

t0 = time.time()
# letters -> index into the 16 colours of common.COLOURS
IX = dict(zip("sShHjbBnmMdgGwko", range(1, 17)))

HEAD = dict(
    down=["...hhhhhh...", "..hhhhhhHH..", ".hhhHHHHHHH.", ".HHHHHHHHHj.", ".HHsHHssHHj.",
          ".HsssssssHj.", ".HsosssosSj.", ".jssssssSSj.", "..jssSSSSj..", "....SSSS...."],
    right=["...hhhhh....", "..hhhhhHH...", ".hhhHHHHHH..", ".HHHHHHHHH..", ".HHHHHHsHs..",
           ".HHHHjssss..", ".jHHHsssos..", ".jjHjsssss..", "..jj.sSSS...", ".....SS....."],
    up=["...hhhhhh...", "..hhhhhhHH..", ".hhhHHHHHHH.", ".HHHHHHHHHj.", ".HHHHHHHHHj.",
        ".HHHHjHHHjj.", ".jHHHHHHHjj.", ".jjHHHHHjjj.", "..sjjjjjjs..", "....SSSS...."])
TORSO = dict(
    down=["..bGmmmmGb..", ".bbBMmmMBbn.", ".BBMwmmMdBn.", "..nMmmMMdn..", "..GGGggGGG..",
          "..bBBgBBBn..", ".bBBBgBBBBn.", ".nnBBnnBBnn."],
    right=["...bGmmm....", "...bBmmmm...", "...BMmwmd...", "...nMMmMd...", "...GGgGGG...",
           "...bBBBBn...", "..bBBBBBBn..", "..nnBBBnnn.."],
    up=["..bGmmmmGb..", ".bbBmmmmBbn.", ".BBmmMMmdBn.", "..nMMMMMdn..", "..GGGGGGGG..",
        "..bBBnBBBn..", ".bBBBnBBBBn.", ".nnBBnnBBnn."])


def stamp(layer, rows, x, y):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= y + j < 32 and 0 <= x + i < 32:
                layer[y + j, x + i] = IX[ch]


def dot(layer, x, y, ch):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < 32 and 0 <= y < 32:
        layer[y, x] = IX[ch]


def line(layer, a, b, ch, wide=1):
    n = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
    flat = abs(b[0] - a[0]) > abs(b[1] - a[1])
    for k in range(n + 1):
        x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
        for w in range(wide):
            dot(layer, x + (0 if flat else w), y + (w if flat else 0), ch)


def front_legs(layer, step, bob):
    """down and up views: two straight legs, the trailing one lifted"""
    for x, lift in ((13, step[0]), (17, step[1])):
        top, foot = 23 + bob, 29 - lift
        for y in range(top, foot + 1):
            ch = "d" if y < top + 2 else "H"
            dot(layer, x, y, ch)
            dot(layer, x + 1, y, "j" if ch == "H" and x > 15 else ch)
        dot(layer, x - 1 if x < 15 else x + 2, foot, "j")
        dot(layer, x, foot, "j")


def side_legs(layer, near, far, bob):
    """side view: hip to foot, the far leg darker; near/far are the foot's (dx, lift)"""
    for (dx, lift), dark in ((far, True), (near, False)):
        hip, foot = (14.5, 23 + bob), (14.5 + dx, 28 - lift)
        knee = ((hip[0] + foot[0]) / 2 + 0.5, (hip[1] + foot[1]) / 2)
        line(layer, hip, knee, "k" if dark else "d", 2)
        line(layer, knee, foot, "j" if dark else "H", 2)
        line(layer, (foot[0], foot[1] + 1), (foot[0] + 1.6, foot[1] + 1), "j", 1)


def arm(layer, shoulder, hand, angle, length):
    """sleeve, gauntlet, then the sword: angle in degrees on screen, 0 right, 90 down"""
    mid = ((shoulder[0] + hand[0]) / 2, (shoulder[1] + hand[1]) / 2)
    line(layer, shoulder, mid, "B", 2)
    line(layer, mid, hand, "M", 2)
    dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    root = (hand[0] + dx * 1.5, hand[1] + dy * 1.5)
    tip = (hand[0] + dx * (length + 1), hand[1] + dy * (length + 1))
    line(layer, root, (tip[0] - dx, tip[1] - dy), "M", 2)
    line(layer, root, tip, "w", 1)
    line(layer, (root[0] - dy * 2, root[1] + dx * 2), (root[0] + dy * 2, root[1] - dx * 2), "g", 1)
    for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        dot(layer, hand[0] + ox, hand[1] + oy, "s" if oy == 0 else "S")
    dot(layer, hand[0] - dx, hand[1] - dy, "G")


def swoosh(layer, centre, r, a0, a1):
    for k in range(int(abs(a1 - a0) / 4) + 1):
        a = math.radians(a0 + (a1 - a0) * k / (abs(a1 - a0) / 4))
        for d, ch in ((0, "w"), (-1, "w" if k % 2 else "m")):
            dot(layer, centre[0] + (r + d) * math.cos(a), centre[1] + (r + d) * math.sin(a), ch)


# per facing: pose -> (hand, blade angle, blade length, behind body?, body dx, body dy, swoosh)
SHOULDER = dict(down=(11, 18), right=(15, 18), up=(20, 18))
POSES = dict(
    down=dict(rest=((8, 22), 110, 6, False, 0, 0, None),
              windup=((7, 15), -100, 10, False, 0, -1, None),
              slash=((14, 22), 55, 8, False, 0, 1, ((15, 19), 11, 170, 40)),
              follow=((19, 23), 30, 7, False, 1, 1, None),
              block=((9, 20), -8, 14, False, 0, 0, None),
              parry=((7, 18), -125, 9, False, -1, 0, None),
              hurt=((5, 19), 165, 4, False, 0, -2, None)),
    right=dict(rest=((18, 22), 55, 7, False, 0, 0, None),
               windup=((10, 14), -130, 9, True, -1, 0, None),
               slash=((21, 20), 5, 8, False, 2, 0, ((17, 18), 12, -100, 30)),
               follow=((20, 23), 45, 7, False, 2, 1, None),
               block=((21, 21), -80, 11, False, 0, 0, None),
               parry=((21, 17), -45, 9, False, 0, 0, None),
               hurt=((9, 20), 155, 7, True, -2, 0, None)),
    up=dict(rest=((22, 22), 70, 6, False, 0, 0, None),
            windup=((23, 17), -75, 10, False, 0, 1, None),
            slash=((18, 12), -125, 8, True, 0, -1, ((17, 15), 11, 10, -130)),
            follow=((12, 14), -160, 8, True, -1, -1, None),
            block=((23, 9), 180, 13, False, 0, 0, None),
            parry=((24, 17), -55, 8, False, 1, 0, None),
            hurt=((24, 19), 30, 5, False, 0, 1, None)))


def frame(clip, facing, i):
    """-> 4 layers (behind, body, front, effect)"""
    L = np.zeros((4, 32, 32), np.float32)
    mirror = facing == "left"
    view = "right" if mirror else facing
    pose = POSES[view]["rest" if clip in ("idle", "walk") else clip]
    hand, angle, length, behind, bx, by, fx = pose
    bob, swing = 0, 0
    if clip == "idle":
        by = i
    if clip == "walk":
        bob = by = -(i % 2)
        swing = (1, 0, -1, 0)[i]
    body = L[1]
    if view == "right":
        near, far = ((4, 0), (-4, 0)) if clip == "walk" and i == 0 else \
                    ((-4, 0), (4, 0)) if clip == "walk" and i == 2 else \
                    ((0, 0), (-1, 2)) if clip == "walk" and i == 1 else \
                    ((-1, 2), (0, 0)) if clip == "walk" else \
                    ((3, 0), (-4, 0)) if clip != "idle" else ((1, 0), (-2, 0))
        side_legs(body, near, far, min(bob, 0))
    else:
        step = (0, 2) if clip == "walk" and i == 0 else (2, 0) if clip == "walk" and i == 2 else (0, 0)
        front_legs(body, step, bob)
    stamp(body, TORSO[view], 10 + bx, 16 + by)
    stamp(body, HEAD[view], 10 + bx + (1 if view == "right" and clip != "hurt" else 0),
          7 + by + (1 if clip == "idle" and i else 0) * 0)
    sh = (SHOULDER[view][0] + bx, SHOULDER[view][1] + by)
    at = (hand[0] + (swing if view == "right" else 0), hand[1] + by + (0 if view == "right" else swing))
    arm(L[0 if behind else 2], sh, at, angle, length)
    if view != "right":                        # the free arm, hanging or braced on the blade when blocking
        other = 31 - SHOULDER[view][0] + bx
        end = (hand[0] + (9 if view == "down" else -9), hand[1] + by) if clip == "block" else (other + (2 if other > 15 else -2), 22 + by - swing)
        line(body, (other, 18 + by), end, "B", 2)
        line(body, (end[0], end[1]), (end[0], end[1] + 1), "s", 2)
    if fx:
        swoosh(L[3], *fx)
    L[:, [0, -1], :] = 0                       # a one-pixel margin, so no frame touches its neighbour
    L[:, :, [0, -1]] = 0
    return L[:, :, ::-1].copy() if mirror else L


keys = cm.frame_list()
stack = np.stack([frame(*f) for f in keys])
tk = time.perf_counter()
rgba = kil.compose(stack, [1, 1, 1, 0], IX["o"])
first = time.perf_counter() - tk
kil.compose(stack, [1, 1, 1, 0], IX["o"])
tk = time.perf_counter()
kil.compose(stack, [1, 1, 1, 0], IX["o"])
warm = time.perf_counter() - tk
finish.write("A", {cm.key(*f): rgba[n] for n, f in enumerate(keys)},
             dict(build_seconds=round(time.time() - t0, 2), kiln_first_ms=round(first * 1000, 1),
                  kiln_warm_ms=round(warm * 1000, 2)))
