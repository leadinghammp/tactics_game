"""Joint-direction check (AP-30): elbows fold the hand toward the front (turn <= +10 deg), knees fold the shin backward (turn >= -10 deg),
measured from the puppet's own bone ends in screen space (y down) for a right-facing body."""
import math

import cast_puppets2 as cp

UPPER_ARM = ("upper arm", "sleeve upper")
FOREARM = ("forearm", "bracer", "sleeve forearm")
THIGH = ("thigh",)
SHIN = ("greave", "shin")


def _ang(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def turns(pup, pose):
    parts = {q.name: q for q in pup.build(pose) if hasattr(q.geo, "ends")}
    out = []
    for side in ("near", "far"):
        for kind, U, Lw in (("elbow", UPPER_ARM, FOREARM), ("knee", THIGH, SHIN)):
            u = next((q for n, q in parts.items() if n.startswith(side) and any(k in n for k in U)), None)
            l = next((q for n, q in parts.items() if n.startswith(side) and any(k in n for k in Lw) and not any(k in n for k in U)), None)
            if u is None or l is None:
                continue
            t = (_ang(*l.geo.ends) - _ang(*u.geo.ends) + 180) % 360 - 180
            out.append((f"{side} {kind}", round(t, 1)))
    return out


def bad_joints(pup, pose):
    bad = []
    for j, t in turns(pup, pose):
        if j.endswith("elbow") and not (-165 <= t <= 10):
            bad.append(f"{j} bends the wrong way ({t:+.0f} deg; elbows fold the hand toward the front)")
        if j.endswith("knee") and not (-10 <= t <= 165):
            bad.append(f"{j} bends the wrong way ({t:+.0f} deg; knees fold the shin backward)")
    return bad


def stretch(pup, poses):
    """AP-31: bone lengths (upper arm, forearm, thigh, shin) must stay within 10% of the rest pose across frames."""
    def lens(Q):
        return {q.name: math.dist(*q.geo.ends) for q in pup.build(Q) if hasattr(q.geo, "ends")
                and any(k in q.name for k in UPPER_ARM + FOREARM + THIGH + SHIN)}
    base = lens(poses["rest"])
    bad = []
    for pn, Q in poses.items():
        for n, l in lens(Q).items():
            if n in base and base[n] > 1 and abs(l / base[n] - 1) > 0.10:
                bad.append(f"{pn}: {n} {base[n]:.1f} -> {l:.1f} px")
    return bad


def floating_feet(pup, pose, ground=54.0):
    """AP-32: every foot reaches the ground rows (lowest point >= 54)."""
    bad = []
    for q in pup.build(pose):
        if q.name in ("near sabaton", "far sabaton", "near boot", "far boot", "toe"):
            y = max(p[1] for p in q.geo)
            if y < ground:
                bad.append(f"{q.name} floats ({y:.1f})")
    return bad
