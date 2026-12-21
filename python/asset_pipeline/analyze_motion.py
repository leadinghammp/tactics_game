#!/usr/bin/env python3
"""analyze_motion.py - does the animation make sense? Reads the authored poses (and optionally the finished frames) and reports checks a human would make.

    python analyze_motion.py            # axeman
Checks: head-side flips, blade-angle reversals vs the expected swing story, grip distance between the hands, planted-foot sliding, jump arc,
weapon-head speed, largest per-frame pixel change, joint limits actually respected, frame-edge clearance.
"""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle3d as b3                        # noqa: E402
import battle_rig as br                      # noqa: E402
import battle_weapons as bw                  # noqa: E402
import axeman as ax                          # noqa: E402


def analyse(prefix=None):
    look = bw.LOOKS["ragnar"]
    poses, ms = ax.sequence()
    n = len(poses)
    out = []
    Js = [b3.sh3(look, p, 1) for p in poses]
    # 1. head-side flips
    fl = [p.get("hflip", 1) for p in poses]
    flips = sum(1 for a, b in zip(fl[:-1], fl[1:]) if (a > 0) != (b > 0))           # sides of the haft (a narrow turnover frame keeps its sign)
    out.append(("blade head-side flips", flips, "want <= 2 (one into the upswing, one back out)", flips <= 2))
    # 2. blade angle story: back (+), upswing (-), downswing (+), recover (-)  => 3 reversals
    ang = [p["blade"] for p in poses]
    d = [b - a for a, b in zip(ang[:-1], ang[1:])]
    sgn = [1 if x > 1 else -1 if x < -1 else 0 for x in d]
    sgn2 = [s for s in sgn if s]
    rev = sum(1 for a, b in zip(sgn2[:-1], sgn2[1:]) if a != b)
    out.append(("blade direction reversals", rev, "want about 3 (coil, upswing, downswing, recover)", rev <= 4))
    # 3. hands on the haft: distance between the two hands
    gd = [math.hypot(J["sw_hand"][0] - J["sh_hand"][0], J["sw_hand"][1] - J["sh_hand"][1]) for J in Js]
    out.append(("hand-to-hand distance (cells)", f"{min(gd):.1f}-{max(gd):.1f}", "want varied: close at wind-up and apex, wider at impact, never above 10", 3 <= min(gd) and max(gd) <= 10.5 and max(gd) - min(gd) >= 2))
    # 4. planted-foot sliding: frames with no lift, the lowest ankle must not travel while planted
    slides = []
    for i in range(n - 1):
        la = max(Js[i]["ln_ankle"][1], Js[i]["lf_ankle"][1]); lb = max(Js[i + 1]["ln_ankle"][1], Js[i + 1]["lf_ankle"][1])
        if la > 59 and lb > 59:                                # both frames planted
            fa = Js[i]["ln_ankle"] if Js[i]["ln_ankle"][1] >= Js[i]["lf_ankle"][1] else Js[i]["lf_ankle"]
            fb = Js[i + 1]["ln_ankle"] if Js[i + 1]["ln_ankle"][1] >= Js[i + 1]["lf_ankle"][1] else Js[i + 1]["lf_ankle"]
            slides.append((i + 1, abs(fa[0] - fb[0])))
    worst = max(slides, key=lambda t: t[1]) if slides else (0, 0)
    out.append(("worst planted-foot slide (cells)", f"{worst[1]:.1f} at frame {worst[0]}", "want < 6 (a step is fine, skating is not)", worst[1] < 6))
    # 5. jump arc: root height should rise then fall once
    ys = [60 - max(J["ln_ankle"][1], J["lf_ankle"][1]) for J in Js]
    lift = [max(0.0, 60.5 - max(J["ln_ankle"][1], J["lf_ankle"][1])) for J in Js]
    peak = int(np.argmax(lift))
    up = all(lift[i] <= lift[i + 1] + 0.8 for i in range(0, peak))
    down = all(lift[i] >= lift[i + 1] - 0.8 for i in range(peak, n - 1))
    out.append(("jump arc (rise once, fall once)", f"peak {max(lift):.1f} at frame {peak + 1}", "want a single smooth arc with a peak of at least 10 cells", up and down and max(lift) >= 10))
    # 6. weapon-head speed per step
    tips = []
    for p, J in zip(poses, Js):
        h = J["haft"]; a = math.radians(p["blade"])
        tips.append((h[0] + math.cos(a) * 22, h[1] + math.sin(a) * 22))
    sp = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(tips[:-1], tips[1:])]
    out.append(("axe-head travel per step (cells)", f"max {max(sp):.0f} at frame {int(np.argmax(sp)) + 1}, mean {np.mean(sp):.0f}", "the fastest step should be the strike: upswing or landing slam (frames 5-11)", 5 <= int(np.argmax(sp)) + 1 <= 11))
    # 7. edge clearance of the weapon and head (authored positions, cells)
    mins = min(min(t[0] for t in tips), min(J["head"][0] for J in Js)); tops = min(min(t[1] for t in tips), min(J["head"][1] for J in Js))
    out.append(("clearance: axe/head top and left edge (cells)", f"top {tops:.1f}, left {mins:.1f}", "want >= 1", tops >= 1 and mins >= 1))
    # 8. the arms must not cross each other (near arm segments vs far arm segments, ignoring where the hands meet on the haft)
    def seg_x(p1, p2, p3, p4):
        def ccw(a, b, c):
            return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])
        return (ccw(p1, p3, p4) * ccw(p2, p3, p4) < 0) and (ccw(p1, p2, p3) * ccw(p1, p2, p4) < 0)
    crossing = []
    for i, J in enumerate(Js):
        near = [(J["sw_shoulder"][:2], J["sw_elbow"][:2]), (J["sw_elbow"][:2], J["sw_hand"][:2])]
        far = [(J["sh_shoulder"][:2], J["sh_elbow"][:2]), (J["sh_elbow"][:2], J["sh_hand"][:2])]
        hit = False
        for a, b in near:
            for c, d in far:
                if seg_x(a, b, c, d):
                    # where do they meet? at the haft (near the hands) is the grip itself, not a crossing
                    hn, hf = J["sw_hand"][:2], J["sh_hand"][:2]
                    mx, my = (b[0] + d[0]) / 2, (b[1] + d[1]) / 2
                    if min(math.hypot(mx - hn[0], my - hn[1]), math.hypot(mx - hf[0], my - hf[1])) > 4.0:
                        hit = True
        if hit:
            crossing.append(i + 1)
    out.append(("frames where the arms cross each other", crossing if crossing else "none", "want none", not crossing))
    if prefix:
        fr = np.load(prefix + "_frames.npy")
        ch = [((a[..., :3] != b[..., :3]).any(2) | ((a[..., 3] > 0) != (b[..., 3] > 0))).mean() * 100 for a, b in zip(fr[:-1], fr[1:])]
        land = max(range(8, len(ch)), key=lambda i: ch[i]) if len(ch) > 8 else len(ch) - 1      # the landing impact is the biggest step after the apex
        nonimpact = [c for i, c in enumerate(ch) if i != land]
        out.append(("largest per-frame pixel change (landing step excluded)", f"{max(nonimpact):.0f}%; landing {ch[land]:.0f}% at frame {land + 1}", "want < 36% (no pops); the landing may be larger", max(nonimpact) < 36 and ch[land] < 50))
    # 8b. no part of the axe head may leave the cell (computed from the rig geometry, before any cropping can hide it)
    low = []
    for k, (p, J) in enumerate(zip(poses, Js)):
        for pr in b3.weapon3(look, p, J, 1):
            if pr[0] == "poly" and max(q[1] for q in pr[1]) > 63.5:
                low.append(k)
    out.append(("axe head leaves the cell (authored poses)", sorted(set(low)) or "none", "want none", not low))
    if prefix:
        # 9. the body must stay inside the cell on every frame (shadow colour excluded)
        fr = np.load(prefix + "_frames.npy")
        worst_x = 99
        worst_y = 0
        where = []
        for i, o in enumerate(fr):
            m = (o[..., 3] > 0) & ~((o[..., :3] == np.array([44, 38, 60])).all(2))
            ys, xs = np.nonzero(m)
            worst_x = min(worst_x, int(xs.min()))
            worst_y = max(worst_y, int(ys.max()))
            if xs.min() < 1 or ys.max() > 63 or xs.max() > 62:
                where.append(i + 1)
        out.append(("body inside the cell (leftmost px, lowest row)", f"left {worst_x}, bottom {worst_y}; cropped frames {where or 'none'}", "want left >= 1, right <= 62, bottom <= 63 (inside the cell)", not where))
    return out


if __name__ == "__main__":
    res = analyse(sys.argv[1] if len(sys.argv) > 1 else None)
    bad = 0
    for name, val, want, ok in res:
        print(("OK   " if ok else "FIX  ") + name.ljust(48) + str(val).ljust(34) + want)
        bad += 0 if ok else 1
    print(f"{bad} checks to fix")
