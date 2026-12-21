#!/usr/bin/env python3
"""rig_cast.py - every cast member rigged in Rigby2D and played back into sprite sheets (see rig_pilot for the method and
rig_moves for the animations).

    python rig_cast.py [out_dir] [character ...]       default: graphics/new_character/cast_v14, all 18

Each character starts from its own standing pose (including one saved in the pose editor).  Rows: Idle, Normal attack,
Critical, Dodge, Hurt, Death, in the same sheet + .json form as before.  Death and the white / red hit flashes are the
earlier ones.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path.home() / ".claude/skills/codeart2d/scripts"))
import bt_core as core                  # noqa: E402
import bt_cast                          # noqa: E402
import bt_paint as pt                   # noqa: E402
import rig3d                            # noqa: E402
import rig_travel                       # noqa: E402
import bt_moves as mv                   # noqa: E402
import bt_build as bb                   # noqa: E402
import rig_moves                        # noqa: E402
import rig_pilot as base                # noqa: E402
from pngio import save_png              # noqa: E402
try:
    from codeart_core import _l_corner_mask
except ImportError:
    _l_corner_mask = None

FPS = 25
SOURCE = None                       # set by rig_template: the template file the motions come from
ROOT = HERE.parent / "graphics" / "new_character"
NAMES = {"idle": "Idle", "normal": "Normal attack", "crit": "Critical", "dodge": "Dodge", "hurt": "Hurt", "death": "Death"}


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def ang(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


# ------------------------------------------------------------------------------------------------------ the standing pose
class Stand:
    """The character's own standing pose in the rig's terms: what a key leaves out."""

    def __init__(self, spec, sk):
        key = spec["key"]
        pose = pt.carried(spec, mv.M[key]["idle"][0])
        self.pose = pose
        J = core.solve(spec["body"], pose)
        if spec.get("weapon") not in pt.FAR_OFF or pose.get("one_hand"):
            J = pt.limb_rules(spec, J, pose, False)
        B = J["B"]
        self.stoop = core.BODIES[spec["body"]]["stoop"]
        self.lean = pose["torso"] + self.stoop
        self.head = pose["head"]
        self.hip = (J["pelvis"][0] - sk.J["pelvis"][0], sk.J["pelvis"][1] - J["pelvis"][1])
        self.an = (ang(J["an"][0], J["an"][1]), ang(J["an"][1], J["an"][2]))
        self.af = (ang(J["af"][0], J["af"][1]), ang(J["af"][1], J["af"][2]))
        self.fn = (J["ln"][2][0] - sk.J["ln"][2][0], 0.0)
        self.ff = (J["lf"][2][0] - sk.J["lf"][2][0], 0.0)
        kind = spec.get("weapon")
        self.w = pose["w"] if pose["w"] is not None else pt.CARRY.get(kind, 0)
        self.oa = pose["oa"] if pose["oa"] is not None else self.w + 25
        self.one_hand = bool(pose.get("one_hand"))
        self.post = bool(pose.get("post"))
        self.scale = (B["thigh"] + B["shin"]) / ILSA_LEG[0]


ILSA_LEG = [1.0]


def arm(spec, sk, lean, value):
    """A key's arm -> (upper, fore) screen directions.  ik(angle, reach) is solved on this body at this lean."""
    if value[0] != "ik":
        return value
    stoop = core.BODIES[spec["body"]]["stoop"]
    pose = core.F(torso=lean - stoop, an=(value[1], value[2]), af=(value[1], value[2]))
    J = core.solve(spec["body"], pose)
    return (ang(J["an"][0], J["an"][1]), ang(J["an"][1], J["an"][2]))


def bend_limit(a):
    """An elbow bends one way only: the forearm may not swing past straight (screen angles, facing right)."""
    return (a[0], a[0] + min(3.0, wrap(a[1] - a[0])))


def resolve(spec, sk, st, key):
    """A key with everything filled in, in canvas terms."""
    s = st.scale
    lean = st.lean + key.get("lean", 0)
    an = arm(spec, sk, lean, key["an"]) if "an" in key else (st.an[0] + key.get("darm", 0), st.an[1] + key.get("darm", 0))
    af = arm(spec, sk, lean, key["af"]) if "af" in key else st.af
    an, af = bend_limit(an), bend_limit(af)
    hx, hy = key.get("hip", (0, 0))
    foot = lambda name, at: (at[0] + key.get(name, (0, 0))[0] * s, at[1] + key.get(name, (0, 0))[1] * s)
    return dict(t=key["t"], ease=key["ease"], hip=(st.hip[0] + hx * s, st.hip[1] + hy * s), lean=lean, head=st.head + key.get("head", 0),
                an=an, af=af, w=key.get("w", st.w + key.get("dw", 0)), oa=key.get("oa", st.oa), fn=foot("fn", st.fn), ff=foot("ff", st.ff),
                one_hand=key.get("one_hand", st.one_hand), post=key.get("post", st.post), draw=key.get("draw", 0.0), arrow=key.get("arrow", False),
                roll=key.get("roll", 0.0), ghost=key.get("ghost", 0.0), c=dict({n: key[n] for n in rig3d.CHANNELS if n in key and n != "yaw"}, **key.get("c", {}), yaw=key.get("yaw", 0.0) + key.get("c", {}).get("yaw", 0.0) + BASE_YAW[0]))


BASE_YAW = [float(__import__("os").environ.get("RIG_BASE_YAW", "0"))]   # experiment: the whole figure turned (+ toward the camera, - away)


EASE = {"linear": lambda s: s, "easeIn": lambda s: s * s, "easeOut": lambda s: 1 - (1 - s) ** 2, "easeInOut": lambda s: s * s * (3 - 2 * s)}


def attach(k):
    """How much the feet travel with the body (0 planted on the ground, 1 carried by the hips)."""
    return k["attach"] if k.get("attach") is not None else min(1.0, abs(k.get("roll", 0.0)) / 30.0)


def lerp_key(a, b, s):
    """A key between a and b, s in 0..1 (angles take the short way round)."""
    mix = lambda x, y: x + (y - x) * s
    ang_ = lambda x, y: x + wrap(y - x) * s
    out = dict(a)
    out.update(hip=(mix(a["hip"][0], b["hip"][0]), mix(a["hip"][1], b["hip"][1])), lean=mix(a["lean"], b["lean"]), head=mix(a["head"], b["head"]),
               an=(ang_(a["an"][0], b["an"][0]), ang_(a["an"][1], b["an"][1])), af=(ang_(a["af"][0], b["af"][0]), ang_(a["af"][1], b["af"][1])),
               w=ang_(a["w"], b["w"]), oa=ang_(a["oa"], b["oa"]), fn=(mix(a["fn"][0], b["fn"][0]), mix(a["fn"][1], b["fn"][1])),
               ff=(mix(a["ff"][0], b["ff"][0]), mix(a["ff"][1], b["ff"][1])), roll=mix(a["roll"], b["roll"]),
               c={n: mix(a["c"].get(n, 0.0), b["c"].get(n, 0.0)) for n in set(a["c"]) | set(b["c"])},
               draw=mix(a["draw"], b["draw"]), ghost=mix(a.get("ghost", 0.0), b.get("ghost", 0.0)), attach=mix(attach(a), attach(b)))
    return out


def sample_key(keys, t):
    for a, b in zip(keys, keys[1:]):
        if a["t"] <= t <= b["t"]:
            s = (t - a["t"]) / ((b["t"] - a["t"]) or 1.0)
            m = lerp_key(a, b, EASE[a["ease"]](s))
            m.update(t=round(t, 4), ease="linear")
            return m
    return dict(keys[-1], t=round(t, 4))


def profile(points, s):
    """Smooth path through (share, value) points."""
    for (s0, v0), (s1, v1) in zip(points, points[1:]):
        if s0 <= s <= s1:
            u = (s - s0) / ((s1 - s0) or 1.0)
            return v0 + (v1 - v0) * u * u * (3 - 2 * u)
    return points[-1][1]


def apply_overlays(keys, overlays):
    """Whole-body moves laid over the resolved keys: roll (a flip, legs and all), yaw (a turn toward or away), arc (a tilt that
    returns), bump (extra height) and tuck (legs drawn up).  Keys are made at every frame inside each window."""
    for ov in overlays or []:
        t0, t1 = ov["t0"], ov["t1"]
        times = sorted({round(t0 + i * 0.04, 4) for i in range(int((t1 - t0) / 0.04 + 1.5)) if t0 + i * 0.04 <= t1 + 1e-6} | {t0, t1})
        inside = [key for key in keys if t0 < key["t"] < t1]
        keys = [key for key in keys if not (t0 < key["t"] < t1)]
        for key in keys:
            if t0 - 1e-6 <= key["t"] < t1 - 1e-6:
                key["ease"] = "linear"
        pool = sorted(keys + inside, key=lambda q: q["t"])
        made = []
        for t in times:
            have = next((q for q in keys if abs(q["t"] - t) < 1e-6), None)
            made.append(dict(have) if have else sample_key(pool, t))
        made_az, run_state = [], {}
        for key in made:
            s = (key["t"] - t0) / (t1 - t0)
            if ov.get("roll"):
                key["roll"] = key.get("roll", 0.0) + ov["roll"] * (s * s * (3 - 2 * s) * 0.35 + s * 0.65)
                key["attach"] = min(1.0, s * 7, (1 - s) * 7)
            if ov.get("arc"):
                key["roll"] = key.get("roll", 0.0) + ov["arc"] * math.sin(math.pi * s)
            if ov.get("yaw"):
                key["c"]["yaw"] = key["c"].get("yaw", 0.0) + profile(ov["yaw"], s)
            if ov.get("plane"):                                                   # the swing plane: tilt about the forward axis, aim about the vertical
                tilt, aim = profile(ov["plane"]["tilt"], s), profile(ov["plane"]["aim"], s)
                prev = made_az[-1] if made_az else 0.0
                w_new, az = rig3d.tilt_dir(key["w"], tilt, aim, prev)
                made_az.append(az)
                d = wrap(w_new - key["w"])
                key["an"] = (key["an"][0] + d, key["an"][1] + d)
                key["w"] = w_new
                key["c"]["azw"] = key["c"].get("azw", 0.0) + az
                key["c"]["azn"] = key["c"].get("azn", 0.0) + az
            for name, points in (ov.get("space") or {}).items():                   # 3D channels: swing planes, twist, shield, steps
                key["c"][name] = key["c"].get(name, 0.0) + profile(points, s)
            arch = math.sin(math.pi * s)
            if ov.get("travel"):                                                  # the way across the gap (see rig_travel)
                rig_travel.apply(ov["travel"], key, run_state)
            if ov.get("bump"):
                key["hip"] = (key["hip"][0], key["hip"][1] + ov["bump"] * arch)
            if ov.get("tuck"):
                lift = ov["tuck"] * min(1.0, arch * 2.5)
                key["fn"] = (key["fn"][0], key["fn"][1] + lift)
                key["ff"] = (key["ff"][0], key["ff"][1] + lift)
            key["ease"] = "linear"
        keys = sorted([q for q in keys if q["t"] not in {m["t"] for m in made}] + made, key=lambda q: q["t"])
    return keys


def densify(keys, step=0.04):
    """Where the body rolls or turns, key every frame: Rigby joins keys in straight lines and a flip is an arc."""
    out = []
    for a, b in zip(keys, keys[1:]):
        out.append(a)
        if (abs(b["roll"] - a["roll"]) > 6 or a["roll"] or b["roll"] or any(abs(b["c"].get(n, 0.0) - a["c"].get(n, 0.0)) > 6 for n in set(a["c"]) | set(b["c"]))
                or abs(b["hip"][1] - a["hip"][1]) > 16 or abs(b["hip"][0] - a["hip"][0]) > 26):
            n = int((b["t"] - a["t"]) / step + 0.5)
            ease = EASE[a["ease"]]
            for i in range(1, n):
                s = i / n
                m = lerp_key(a, b, ease(s))
                m.update(t=round(a["t"] + (b["t"] - a["t"]) * s, 4), ease="linear")
                out.append(m)
            a["ease"] = "linear"
    out.append(keys[-1])
    return out


# ------------------------------------------------------------------------------------------------------ writing the rig
def key_ops(sk, name, keys):
    ops = [{"op": "add_animation", "name": name, "duration": keys[-1]["t"]}]
    setup = {b["name"]: b for b in sk.bones}
    last = {}

    def rot(bone, t, local, ease):
        d = local - setup[bone]["rotation"]
        prev = last.get(bone, 0.0)
        d = prev + wrap(d - prev)
        last[bone] = d
        ops.append({"op": "set_bone_key", "animation": name, "bone": bone, "channel": "rotate", "time": t, "value": round(d, 2), "curve": ease})

    def move(bone, t, x, y, ease):
        ops.append({"op": "set_bone_key", "animation": name, "bone": bone, "channel": "translate", "time": t, "x": round(x, 2), "y": round(y, 2), "curve": ease})

    hip0 = (setup["hip"]["x"], setup["hip"]["y"])

    def foot_at(k, side, f):
        """Where the foot's IK target goes.  On the ground it stays where it was put; while the body rolls it is carried round
        with the body (hip-relative, turned by the roll), blended by k["attach"]."""
        x0, y0 = setup[f"foot_{side}"]["x"], setup[f"foot_{side}"]["y"]
        px, py = x0 + k[f][0], y0 + k[f][1]
        r = k.get("roll", 0.0)
        if r:
            w = attach(k)
            hx, hy = hip0[0] + k["hip"][0], hip0[1] + k["hip"][1]
            c, s_ = math.cos(math.radians(-r)), math.sin(math.radians(-r))
            dx, dy = px - hip0[0], py - hip0[1]                     # the foot as the body carries it: below the hip, turned about it
            bx, by = hx + dx * c - dy * s_, hy + dx * s_ + dy * c
            px, py = px + (bx - px) * w, py + (by - py) * w
        return px - x0, py - y0

    for side, f in (("near", "fn"), ("far", "ff")):                  # a foot that travels along the ground is lifted on the way
        for i, k in enumerate(keys):
            fx_, fy_ = foot_at(k, side, f)
            move(f"foot_{side}", k["t"], fx_, fy_, "linear")
            if i + 1 < len(keys) and not k.get("roll") and not keys[i + 1].get("roll") and not k.get("run"):
                a, b = k[f], keys[i + 1][f]
                far = abs(b[0] - a[0])
                if far > 2 and a[1] < 4 and b[1] < 4:
                    lift = max(4.5, min(7.0, far * 0.3))
                    for part, along in ((0.3, 0.15), (0.7, 0.85)):
                        move(f"foot_{side}", round(k["t"] + (keys[i + 1]["t"] - k["t"]) * part, 4), a[0] + (b[0] - a[0]) * along, lift, "linear")
    for k in keys:
        t, e = k["t"], k["ease"]
        spine = 90.0 - k["lean"]
        move("hip", t, k["hip"][0], k["hip"][1], e)
        rot("hip", t, -k.get("roll", 0.0), e)                          # the whole frame turns: legs, trunk, arms
        for n in rig3d.CHANNELS:                                       # the 3D channels, one helper bone each
            rot(rig3d.bone(n), t, k["c"].get(n, 0.0), e)
        rot("spine", t, spine, e)
        rot("head", t, (90.0 - (k["lean"] + k["head"])) - spine, e)
        for side, f in (("near", "an"), ("far", "af")):
            upper, fore = -k[f][0], -k[f][1]
            rot(f"upperarm_{side}", t, upper - spine, e)
            rot(f"forearm_{side}", t, fore - upper, e)
        rot("weapon", t, -k["w"] - (-k["an"][1]), e)
    return ops


def build_rig(rigby, spec, folder, anims, source=None):
    """Write the rig.  With `source` (the template file) the motions are copied from it with Rigby's retargeting, so what was
    authored in Rigby is what plays; the keys in `anims` then only supply what Rigby does not carry (effects, hand flags)."""
    sk = base.Skeleton(spec)
    st = Stand(spec, sk)
    slots, attach = base.part_images(spec, sk, folder / "images")
    path = folder / f"{spec['key']}.json"
    path.write_text(json.dumps({"skeleton": {"spine": "4.2.00", "images": "./images/"}, "bones": sk.bones, "slots": slots,
                                "skins": [{"name": "default", "attachments": attach}], "animations": {}}, indent=1), encoding="utf-8")
    ops = [{"op": "add_constraint", "type": "ik", "name": f"leg_{s}", "bones": [f"thigh_{s}", f"shin_{s}"], "target": f"foot_{s}",
            "settings": {"bendPositive": False}} for s in ("near", "far")]
    filled = {}
    for name, anim in anims.items():
        filled[name] = densify(apply_overlays([resolve(spec, sk, st, k) for k in anim["keys"]], anim.get("overlay")))
        if source is None:
            ops += key_ops(sk, name, filled[name])
    rigby.call("batch_edit", path=str(path), operations=ops)
    for name in (anims if source is not None else ()):
        rigby.call("retarget_animation", source=str(source), path=str(path), animation=f"{spec['key']}_{name}", name=name,
                   mode="relative", scale=1.0, replace=True)
    return sk, st, path, filled


def duration(path, name):
    """Length in seconds of an animation in the rig file: its last key."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))["animations"][name]
    return max([k.get("time", 0.0) for tl in data["bones"].values() for ch in tl.values() for k in ch] + [0.0])


# ------------------------------------------------------------------------------------------------------ playing it back
def between(keys, t, field):
    """A value Rigby does not carry (second weapon, bow draw), read straight from the keys."""
    for a, b in zip(keys, keys[1:]):
        if a["t"] <= t < b["t"]:
            s = (t - a["t"]) / (b["t"] - a["t"])
            if field in ("one_hand", "post", "arrow"):
                return a[field]
            if field == "oa":
                return a[field] + wrap(b[field] - a[field]) * s
            return a[field] + (b[field] - a[field]) * s
    return keys[-1][field]


def effects(spans, t):
    out = []
    for t0, t1, e, e1 in spans:
        if t0 - 1e-6 <= t < t1 - 1e-6:
            if e1:
                s = (t - t0) / (t1 - t0)
                e = tuple(x + (y - x) * s if isinstance(x, (int, float)) and isinstance(y, (int, float)) else x for x, y in zip(e, e1))
            if e[0] == "bolt":
                e = (e[0], e[1], e[2], int(round(e[3])), *e[4:])
            out.append(e)
    return out


def retrail(spans, keys):
    """Slash crescents follow the blade's projected path: where the blade was just before the blow and where it is just after."""
    def at(t):
        m = sample_key(keys, max(0.0, min(keys[-1]["t"], t)))
        return rig3d.blade_angle(m["w"], m["c"])
    out, group, n = [], -1.0, 0
    for t0, t1, e, e1 in spans:
        if e[0] in ("cres", "arc"):
            if t0 > group + 1e-6:
                s0 = at(t0 - 0.16)
                mids = [s0]
                for dt in (-0.04, 0.0, 0.04):
                    mids.append(mids[-1] + wrap(at(t0 + dt) - mids[-1]))
                a_start, a_end = s0, mids[-1]
                group, n = t0 + 0.1, 0
            e = list(e)
            if n == 0:
                e[2], e[3] = a_start, a_end
            else:
                e[2], e[3] = a_start * 0.4 + a_end * 0.6, a_end + (6 if a_end >= a_start else -6)
            n += 1
            e = tuple(e)
        out.append((t0, t1, e, e1))
    return out


def play(rigby, spec, sk, path, name, anim, keys):
    end = duration(path, name) if SOURCE else keys[-1]["t"]
    n = int(round(end * FPS)) + (0 if anim.get("loop") else 1)
    poses = []
    for i in range(n):
        t = min(end, i / FPS)
        tm = t * keys[-1]["t"] / end                        # effects and hand flags follow the motion if it was retimed
        bones = base.bones_at(rigby, path, name, t)
        p = base.pose_from(spec, sk, bones)
        one, post = between(keys, tm, "one_hand"), between(keys, tm, "post")
        p.update(fx=effects(retrail(anim.get("fx", []), keys), tm), one_hand=one, post=post, plant=False, wv=True,
                 draw=between(keys, tm, "draw") if spec.get("weapon") == "bow" else None, arrow=between(keys, tm, "arrow"),
                 ghost=between(keys, tm, "ghost"),
                 clones=bool(anim.get("clones")) and anim["clones"][0] - 1e-6 <= tm <= anim["clones"][1] + 1e-6,
                 oa=between(keys, tm, "oa") if spec.get("offhand") else None,
                 airborne=min(bones[f"foot_{s}"]["y"] for s in ("near", "far")) > sk.world["foot_near"][0][1] + 4)
        if (name == "hurt" and 0.04 <= t <= 0.34) or (name == "death" and 0.04 <= t <= 0.4):
            p["expr"] = "pain"
        if name in ("normal", "crit") and p["fx"]:
            p["expr"] = "shout" if spec.get("weapon") != "bow" else "focus"
        if name == "idle" and abs(t - end * 0.55) < 0.5 / FPS:
            p["expr"] = "blink"
        poses.append(p)
    ms = [int(1000 / FPS)] * n
    if name in ("normal", "crit") and not anim.get("loop"):                 # hold and snap: the anticipation waits, the blow stops the picture
        import rig_style
        wind, hit = rig_style.HOLD.get(spec["key"], rig_style.HOLD["default"])
        ts = anim.get("strike") or rig_style.strike_time(anim)
        for idx, v in ((int(round((ts - 0.2) * FPS)), wind), (int(round(ts * FPS)), hit)):
            if 0 < idx < n - 1:
                ms[idx] = max(ms[idx], v)
    return poses, ms


def death_and_flash(spec):
    """The white and red hit frames and the death row, as before."""
    m = mv.M[spec["key"]]
    guard = m["guard"]
    hp = mv.hurt_poses(guard)
    raw = [pt.render(spec, p, i * 0.9, 0.0, dict(noshadow=True, vel=(-3.5, 0.5)))[0] for i, p in enumerate(hp)]
    white = bb.burst(bb.with_shadow(spec, bb.flash(raw[0], "white"), hp[0]), 0)
    red = bb.burst(bb.with_shadow(spec, bb.flash(raw[1], "red"), hp[1]), 1)
    dp = mv.death_poses(guard, m["death"])
    air = bb.clip(spec, [hp[1]] + dp)[1:]
    ly, rest = bb.lying(spec, guard, m["death"])
    if rest:
        air = [bb.dropping(f, spec, p, rest, bb.falls(spec, p, rest, i)) for i, (f, p) in enumerate(zip(air, dp))]
    return white, red, [white, red, air[0], air[1], ly[0], ly[1], ly[1]]


def corners(info):
    if _l_corner_mask is None:
        return 0
    m = np.zeros((core.CH, core.CW), bool)
    for x, y in info["lines"]:
        if 0 <= x < core.CW and 0 <= y < core.CH:
            m[y, x] = True
    return int(_l_corner_mask(m).sum())


def draw(spec, poses, loop):
    posed = [core.mix(p, plant=not p["airborne"]) for p in poses]
    moving = bb.motion(spec, posed, loop, rate=FPS / 14.0)
    frames, infos = [], []
    for i, (p, (vel, lead, extra)) in enumerate(zip(poses, moving)):
        extra = {k: v for k, v in extra.items() if k in ("air_lift", "cape_state")}
        settle = 1.0 if loop else min(1.0, (len(poses) - 1 - i) / 6.0)
        vel = (max(-1.5, vel[0]) * settle, max(-2.5, min(2.5, vel[1])) * settle)
        if "air_lift" in extra:
            extra["air_lift"] = min(extra["air_lift"], 0.45) * settle
        phase = 2 * math.pi * i / len(poses) if loop else i * 0.5
        for lean in (0, -2, 2, -3, 3):                       # a ragged outline is cured by leaning a hair differently
            a, info = pt.render(spec, core.mix(p, lead=lead, torso=p["torso"] + lean, **extra), phase, 0.0, dict(vel=vel, calm=0.55 if loop else 1.0))
            if corners(info) <= 10:
                break
        frames.append(a)
        infos.append(info)
    src = [f.copy() for f in frames]
    for i, p in enumerate(poses):                                 # a dash leaves its afterimages: older frames, dithered, behind the figure
        if p.get("ghost", 0.0) > 0.5 or p.get("clones"):
            fig = frames[i].copy()
            yy, xx = np.mgrid[0:fig.shape[0], 0:fig.shape[1]]
            copies = [] if not p.get("ghost", 0.0) > 0.5 else [(src[i - back], col, stripes) for back, col, stripes in
                                                               ((3, pt.M["fx"][2], False), (6, pt.M["fx"][3], True)) if i - back >= 0]
            if p.get("clones"):                                   # copies of herself standing round the blow, shifted, as dithered shapes
                for k, (dx, dy) in enumerate(((-22, 0), (16, -8), (-8, -16))):
                    copies.append((np.roll(np.roll(src[i], dy, axis=0), dx, axis=1), pt.M["fx"][2 + (k % 2)], k % 2 == 1))
            for img, col, stripes in copies:
                pat = (yy % 2 == 0) if stripes else (((xx + yy) % 2) == 0)       # near copy a checker, far copy thin stripes
                m = (img[..., 3] > 0) & pat & (fig[..., 3] == 0)
                fig[m] = (*[int(c) for c in col[:3]], 255)
            for _ in range(2):                                    # no stray specks: a ghost pixel with nothing beside it goes
                op = fig[..., 3] > 0
                pad = np.pad(op, 1)
                n = sum(pad[1 + dy:1 + dy + op.shape[0], 1 + dx:1 + dx + op.shape[1]].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
                fig[op & (n == 0)] = 0
            frames[i] = fig
    return frames, infos


def measure(spec, rows):
    """Planted-foot slides, the worst outline corner count and loose pieces over the new rows."""
    slides, worst, loose = 0, 0, 0
    for name, frames, ms, poses, infos in rows:
        pts = [[core.solve(spec["body"], p)[k][2] for k in ("ln", "lf")] for p in poses]
        slides += sum(1 for x, y, p, q in zip(pts, pts[1:], poses, poses[1:]) for j in (0, 1)
                      if not p["airborne"] and not q["airborne"] and min(x[j][1], y[j][1]) >= core.GROUND - 3.5 and abs(x[j][0] - y[j][0]) > 2.5)
        for info in infos:
            worst = max(worst, corners(info))
            loose += len([c for c in pt._pieces(info["canvas"]) if len(c) > 3]) > 1
    return slides, worst, loose


def pack(key, rows, out):
    union = np.zeros((core.CH, core.CW), bool)
    for _, frames, _ in rows:
        for f in frames:
            union |= f[..., 3] > 0
    ys, xs = np.nonzero(union)
    box = tuple(int(v) for v in (max(0, xs.min() - 2), max(0, ys.min() - 2), min(core.CW, xs.max() + 3), min(core.CH, ys.max() + 3)))
    cw, ch = box[2] - box[0], box[3] - box[1]
    widest = max(len(f) for _, f, _ in rows)
    sheet = Image.new("RGBA", (cw * widest, ch * len(rows)), (255, 0, 255, 0))
    meta = {"character": key, "cell": [cw, ch], "anchor": [core.ANCHOR_X - box[0], core.GROUND - box[1]], "rows": []}
    for r, (name, frames, ms) in enumerate(rows):
        for i, f in enumerate(frames):
            sheet.paste(Image.fromarray(f).crop(box), (i * cw, r * ch))
        meta["rows"].append({"name": name, "row": r, "frames": len(frames), "ms": ms})
    save_png(sheet, out / f"{key}_sheet.png")
    (out / f"{key}_sheet.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    bg = (62, 54, 80)
    ims, times = [], []
    idle = rows[0][1][0]
    for name, frames, ms in rows:
        seq = list(zip(frames, ms))
        if name != "Idle":
            seq.append((frames[-1] if name == "Death" else idle, 500))
        for f, t in seq:
            tile = Image.new("RGBA", (cw, ch), bg + (255,))
            tile.alpha_composite(Image.fromarray(f).crop(box))
            ims.append(tile.convert("RGB").resize((cw * 3, ch * 3), Image.NEAREST))
            times.append(t)
    ims[0].save(out / f"{key}_battle.gif", save_all=True, append_images=ims[1:], duration=times, loop=0, disposal=1)
    return (cw, ch)


def one(rigby, key, out):
    spec = dict(bt_cast.BY_KEY[key])
    spec["colours"] = bb.colour_map(spec, mv.M[key])
    ILSA_LEG[0] = sum(core.solve(bt_cast.BY_KEY["ilsa"]["body"], core.F())["B"][k] for k in ("thigh", "shin"))
    folder = base.RIGS / "tactics" / key
    folder.mkdir(parents=True, exist_ok=True)
    anims = rig_moves.animations(key)
    sk, st, path, filled = build_rig(rigby, spec, folder, anims, SOURCE)
    rows = []
    for name, anim in anims.items():
        poses, ms = play(rigby, spec, sk, path, name, anim, filled[name])
        frames, infos = draw(spec, poses, anim.get("loop", False))
        rows.append((NAMES[name], frames, ms, poses, infos))
    slides, worst, loose = measure(spec, rows)
    reach = {}                                                                  # the farthest the figure gets from its anchor, per attack
    import rig_style
    for name, _, _, _, infos in rows:
        if name in ("Normal attack", "Critical"):
            nm = "normal" if name == "Normal attack" else "crit"
            lo, hi = 0, len(infos)
            if rig_style.STYLE.get(key, {}).get(nm, {}).get("through"):          # a run-through carries on past the enemy: look at the blow only
                ts = anims[nm].get("strike") or rig_style.strike_time(anims[nm])
                lo, hi = max(0, int(round((ts - 0.08) * FPS))), int(round((ts + 0.04) * FPS)) + 1
            reach[nm] = max((x - core.ANCHOR_X for info in infos[lo:hi] for (x, y) in info["canvas"]), default=0)
    (out / f"{key}_reach.json").write_text(json.dumps(reach), encoding="utf-8")
    import rig_audit
    audit = [rig_audit.line(key, name, rig_audit.audit_row(spec, name, poses, infos)) for name, _, _, poses, infos in rows]
    (out / f"{key}_audit.txt").write_text("\n".join(audit) + "\n", encoding="utf-8")
    white, red, death = death_and_flash(spec)
    sheet_rows = [(n, f, ms) for n, f, ms, _, _ in rows]
    h = next(i for i, r in enumerate(sheet_rows) if r[0] == "Hurt")
    n, f, ms = sheet_rows[h]
    sheet_rows[h] = (n, [white, red] + f[1:], [60, 70] + ms[1:])                # the flash frames open the hurt row
    cell = pack(key, sheet_rows, out)
    used = {tuple(int(v) for v in c) for _, frames, _ in sheet_rows for fr in frames for c in np.unique(fr[fr[..., 3] > 0][:, :3], axis=0)}
    figure = set()
    for row in rows:
        for info in row[4]:
            figure |= set(info["canvas"].values())
    faults = bb.check(key, sheet_rows, used, bb.master_colours())
    line = (f"{key:11s} gate {'pass' if not faults else '; '.join(faults[:3])} | figure colours {len(figure):2d} | slides {slides:2d} | corners {worst:2d} | "
            f"loose-piece frames {loose:2d} | cell {cell[0]}x{cell[1]} | frames " + "/".join(str(len(r[1])) for r in sheet_rows))
    print(line, flush=True)
    return line, sheet_rows, cell


def showcase(built, out):
    """The whole cast at once, one gif per row, with the real frame times."""
    bg = (62, 54, 80)
    import rig_style
    W, H, LEFT, COLS = rig_style.PITCH, 112, 55, 4                # tiles are one pitch wide; the enemy is halfway between two characters
    ENEMY_X = rig_style.PITCH // 2
    for name, label in (("Idle", "idle"), ("Normal attack", "attack"), ("Critical", "critical"), ("Dodge", "dodge")):
        clips = []
        for key, cell, rows in built:
            frames, ms = next((f, m) for n, f, m in rows if n == name)
            tiles = []
            left = LEFT + 55 if name == "Dodge" else LEFT                   # a dodge goes backward: show more room behind
            for a in list(frames) + ([] if name == "Idle" else [rows[0][1][0]]):
                t = Image.new("RGBA", (W, H), bg + (255,))
                if name in ("Normal attack", "Critical"):                  # a stand-in enemy at the halfway point
                    dm = ImageDraw.Draw(t)
                    ex, gy = left + ENEMY_X, H - 6
                    dm.ellipse((ex - 16, gy - 3, ex + 16, gy + 3), fill=(44, 38, 58))             # a body-sized dummy: 22 px across, 36 px tall
                    dm.rectangle((ex - 11, gy - 36, ex + 11, gy - 2), fill=(96, 70, 84))
                    dm.ellipse((ex - 7, gy - 48, ex + 7, gy - 34), fill=(120, 90, 100))
                t.alpha_composite(Image.fromarray(bb.crop(a, (core.ANCHOR_X - left, core.GROUND - H + 6, core.ANCHOR_X - left + W, core.GROUND + 6))))
                tiles.append(t.convert("RGB"))
            times = list(ms) + ([] if name == "Idle" else [500])
            clips.append((tiles, np.cumsum(times)))
        total = int(max(c[1][-1] for c in clips)) if name != "Idle" else 4800
        if name != "Idle":                                       # everyone waits standing until the slowest is done
            for _, ends in clips:
                ends[-1] = total
        shown = []
        for t in range(0, total, 40):
            now = tuple(int(np.searchsorted(ends, t % int(ends[-1]), side="right")) for _, ends in clips)
            if shown and shown[-1][0] == now:
                shown[-1][1] += 40
            else:
                shown.append([now, 40])
        ims = []
        for now, _ in shown:
            img = Image.new("RGB", (W * COLS, H * ((len(clips) + COLS - 1) // COLS)), bg)
            for n, (tiles, _) in enumerate(clips):
                img.paste(tiles[min(now[n], len(tiles) - 1)], ((n % COLS) * W, (n // COLS) * H))
            ims.append(img.resize((img.width * 2, img.height * 2), Image.NEAREST))
        ims[0].save(out / f"cast_{label}.gif", save_all=True, append_images=ims[1:], duration=[ms for _, ms in shown], loop=0, disposal=1)
        print(f"cast_{label}.gif", len(ims), "frames")


def main(argv):
    out = Path(argv[0]) if argv else ROOT / "cast_v14"
    keys = argv[1:] or [c["key"] for c in bt_cast.CAST]
    out.mkdir(parents=True, exist_ok=True)
    rigby = base.Rigby()
    report, built = [], []
    try:
        for key in keys:
            try:
                line, rows, cell = one(rigby, key, out)
                report.append(line)
                built.append((key, cell, rows))
            except Exception as e:                              # one broken character must not stop the others
                report.append(f"{key:11s} FAILED: {type(e).__name__}: {e}")
                print(report[-1], flush=True)
    finally:
        rigby.close()
    if len(keys) == len(bt_cast.CAST):
        showcase(built, out)
        (out / "rig_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
