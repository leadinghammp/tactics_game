#!/usr/bin/env python3
"""rig_pilot.py - a cast member rigged in Rigby2D, with animations authored from scratch on the rig.

    python rig_pilot.py [character]        (default ilsa)

1. The skeleton is built from the renderer's own joints; leg IK holds planted feet, so they cannot slide.
2. New animations are keyed with Rigby2D (its local MCP server) using easing curves, and Rigby plays them back.
3. Each frame's bone positions are drawn by the sprite renderer, so the pixels stay crisp instead of being rotated cut-outs.
The rig (with body-part images, openable in Rigby2D) is written to pixel_tools/rigs/tactics/<character>/, the sheets and
GIFs to graphics/new_character/rig_pilot/.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import threading
import queue
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bt_core as core                  # noqa: E402
import bt_cast                          # noqa: E402
import bt_paint as pt                   # noqa: E402
import bt_moves as mv                   # noqa: E402
import bt_build as bb                   # noqa: E402
import rig3d                            # noqa: E402
from pngio import save_png              # noqa: E402

TOOLS = HERE.parents[2] / "pixel_tools"
SERVER = TOOLS / "repos" / "rigby2d" / "src" / "mcp" / "server.js"
RIGS = TOOLS / "rigs"
OUT = HERE.parent / "graphics" / "new_character" / "rig_pilot"
FPS = 25


# ------------------------------------------------------------------------------------------------------ Rigby over MCP
class Rigby:
    def __init__(self):
        self.p = subprocess.Popen(["node", str(SERVER), "--root", str(RIGS)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL)
        self.q = queue.Queue()
        threading.Thread(target=lambda: [self.q.put(line) for line in self.p.stdout], daemon=True).start()
        self.n = 0
        self.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "pipeline", "version": "1"}})
        self.write({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def write(self, msg):
        self.p.stdin.write((json.dumps(msg) + "\n").encode())
        self.p.stdin.flush()

    def send(self, method, params):
        self.n += 1
        self.write({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        while True:
            m = json.loads(self.q.get(timeout=180))
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError(m["error"])
                return m["result"]

    def call(self, tool, **args):
        r = self.send("tools/call", {"name": tool, "arguments": args})
        text = "\n".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
        if r.get("isError"):
            raise RuntimeError(f"{tool}: {text[:1500]}")
        return text

    def close(self):
        self.p.terminate()


# ------------------------------------------------------------------------------------------------------ the skeleton
def to_rig(p):
    """Canvas pixels (y down) -> rig units (y up, origin under the figure)."""
    return (p[0] - core.ANCHOR_X, core.GROUND - p[1])


def heading(a, b):
    """World rotation in rig terms of the segment a -> b given in canvas pixels."""
    return math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))


def bind_pose(spec):
    b = core.BODIES[spec["body"]]
    return core.F(torso=-b["stoop"], head=0, an=(92, 0.98), af=(88, 0.98), ln=(95, 0.995), lf=(85, 0.995), w=75, expr="focus")


class Skeleton:
    def __init__(self, spec):
        J = core.solve(spec["body"], bind_pose(spec))
        self.J, self.B = J, J["B"]
        self.bones = [{"name": "root"}]
        self.world = {"root": ((0.0, 0.0), 0.0)}
        neck = J["neck"]
        self.add("hip", "root", to_rig(J["pelvis"]), 0.0)
        self.add("spine", "hip", to_rig(J["pelvis"]), heading(J["pelvis"], neck), math.dist(J["pelvis"], neck))
        self.add("head", "spine", to_rig(neck), 90.0, 12)
        for side, key in (("far", "af"), ("near", "an")):
            sh, el, hand = J[key]
            self.add(f"upperarm_{side}", "spine", to_rig(sh), heading(sh, el), math.dist(sh, el))
            self.add(f"forearm_{side}", f"upperarm_{side}", to_rig(el), heading(el, hand), math.dist(el, hand))
            self.add(f"hand_{side}", f"forearm_{side}", to_rig(hand), heading(el, hand), 3)
        self.add("weapon", "hand_near", to_rig(J["an"][2]), -75.0, 20)
        for side, key in (("far", "lf"), ("near", "ln")):
            hip, knee, ankle = J[key]
            self.add(f"thigh_{side}", "hip", to_rig(hip), heading(hip, knee), math.dist(hip, knee))
            self.add(f"shin_{side}", f"thigh_{side}", to_rig(knee), heading(knee, ankle), math.dist(knee, ankle))
            self.add(f"foot_{side}", "root", to_rig(ankle), 0.0, 4)          # the IK target the foot stands on

    def add(self, name, parent, at, rot, length=0.0):
        (px, py), pr = self.world[parent]
        dx, dy = at[0] - px, at[1] - py
        c, s = math.cos(math.radians(-pr)), math.sin(math.radians(-pr))
        self.world[name] = (at, rot)
        self.bones.append({"name": name, "parent": parent, "x": round(dx * c - dy * s, 3), "y": round(dx * s + dy * c, 3),
                           "rotation": round((rot - pr + 180) % 360 - 180, 3), "length": round(length, 3)})

    def local(self, name):
        return next(b for b in self.bones if b["name"] == name)


def part_images(spec, sk, folder):
    """Body parts cut from the renderer's own layers in the bind pose, so the rig can be seen and edited in Rigby2D."""
    _, info = pt.render(spec, bind_pose(spec), 0.0, 0.0, dict(noshadow=True, calm=0.0))
    layers = {}
    for name, px in info["layers"]:
        layers.setdefault(name, {}).update(px)
    J = sk.J

    def near_segment(p, a, b):
        ax, ay, bx, by = *a, *b
        vx, vy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((p[0] + .5 - ax) * vx + (p[1] + .5 - ay) * vy) / ((vx * vx + vy * vy) or 1)))
        return math.hypot(p[0] + .5 - ax - vx * t, p[1] + .5 - ay - vy * t)

    def split(px, a, b, c):
        upper = {p: v for p, v in px.items() if near_segment(p, a, b) <= near_segment(p, b, c)}
        return upper, {p: v for p, v in px.items() if p not in upper}

    parts = []                                                               # (slot, bone, pixels), back to front
    take = lambda *names: {p: v for n in names for p, v in layers.get(n, {}).items()}
    parts.append(("cape", "spine", take("cape")))
    parts.append(("hair_back", "head", take("hair_back")))
    for side, key, leg in (("far", "af", "lf"), ("near", "an", "ln")):
        arm = split(take(f"arm_{side}"), J[key][0], J[key][1], J[key][2])
        legs = split(take(f"leg_{side}"), J[leg][0], J[leg][1], J[leg][2])
        group = [(f"thigh_{side}", f"thigh_{side}", legs[0]), (f"shin_{side}", f"shin_{side}", legs[1]),
                 (f"upperarm_{side}", f"upperarm_{side}", arm[0]), (f"forearm_{side}", f"forearm_{side}", arm[1])]
        parts += group
        if side == "far":
            parts.append(("fist_far", "hand_far", take("fist_far")))
    parts += [("skirt", "hip", take("skirt")), ("torso", "spine", take("torso", "neck", "mantle")),
              ("head", "head", take("head", "hair", "eyes", "beard", "braid", "headgear", "earring"))]
    order = {n: i for i, n in enumerate(("cape", "hair_back", "upperarm_far", "forearm_far", "fist_far", "thigh_far", "shin_far",
                                         "thigh_near", "shin_near", "skirt", "torso", "head", "weapon", "upperarm_near",
                                         "forearm_near", "fist_near"))}
    parts += [("weapon", "weapon", take("weapon")), ("fist_near", "hand_near", take("fist_near"))]
    folder.mkdir(parents=True, exist_ok=True)
    slots, attach = [], {}
    for slot, bone, px in sorted(parts, key=lambda p: order.get(p[0], 99)):
        if not px:
            continue
        canvas, _ = pt.LAW.compose([(slot, px, True)])
        xs, ys = [p[0] for p in canvas], [p[1] for p in canvas]
        x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
        a = np.zeros((h, w, 4), np.uint8)
        for (x, y), c in canvas.items():
            a[y - y0, x - x0] = c + (255,)
        save_png(Image.fromarray(a), folder / f"{slot}.png")
        (bx, by), br = sk.world[bone]
        cx, cy = to_rig((x0 + w / 2.0, y0 + h / 2.0))
        c, s = math.cos(math.radians(-br)), math.sin(math.radians(-br))
        slots.append({"name": slot, "bone": bone, "attachment": slot})
        attach[slot] = {slot: {"x": round((cx - bx) * c - (cy - by) * s, 3), "y": round((cx - bx) * s + (cy - by) * c, 3),
                               "rotation": round(-br, 3), "width": w, "height": h}}
    return slots, attach


# ------------------------------------------------------------------------------------------------------ new animations
# Each key states the whole pose in plain terms.  hip: (forward, up) from the bind position.  lean: degrees forward.
# arms: (upper, fore) directions on screen, 0 forward, 90 down, -90 up.  w: blade direction.  feet: (forward, up) of each
# foot from its bind place.  ease: how the movement leaves this key.
def K(t, hip=(0, -1), lean=2, head=0, an=(70, 40), w=32, af=(112, 82), fn=(-3, 0), ff=(4, 0), ease="easeInOut"):
    return dict(t=t, hip=hip, lean=lean, head=head, an=an, w=w, af=af, fn=fn, ff=ff, ease=ease)


GUARD = dict()


def guard(t, **kw):
    return K(t, **dict(GUARD, **kw))


ANIMS = {
    "idle": dict(loop=True, keys=[
        guard(0.0), guard(0.8, hip=(0, -2.2), lean=3.5, head=-1.5, an=(73, 43), w=28, af=(114, 86)), guard(1.6)]),
    "normal": dict(keys=[
        guard(0.0),
        K(0.20, hip=(-3, -3), lean=-4, head=3, an=(122, 35), w=-6, af=(45, 12), fn=(-4, 0)),                  # gather
        K(0.36, hip=(-5, -4), lean=-8, head=5, an=(142, 18), w=-9, af=(30, -2), fn=(-4, 0), ease="easeIn"),   # coil, still easing
        K(0.44, hip=(1, -3), lean=6, head=0, an=(88, 8), w=-5, af=(80, 55), fn=(-5, 0), ff=(11, 4), ease="linear"),
        K(0.48, hip=(10, -8), lean=21, head=-9, an=(6, -2), w=-2, af=(168, 188), fn=(-6, 0), ff=(19, 0), ease="easeOut"),  # strike
        K(0.60, hip=(12, -9), lean=24, head=-8, an=(3, -6), w=-6, af=(174, 196), fn=(-6, 0), ff=(19, 0)),     # overshoot
        K(0.76, hip=(11, -8), lean=21, head=-7, an=(12, 3), w=4, af=(170, 190), fn=(-6, 0), ff=(19, 0)),      # settle
        K(0.92, hip=(6, -4), lean=10, head=-2, an=(52, 30), w=18, af=(132, 118), fn=(-5, 0), ff=(12, 3)),     # step back
        guard(1.16)],
        fx={0.48: ("cres", 13, -86, 38, 4.0, -6, 0), 0.52: ("cres", 13, -40, 44, 2.6, -6, 1), 0.56: ("arc", 13, -40, 44, 2.6, -6, 1)},
        sparks={0.52: ("fxhit", 0, 0, 0), 0.56: ("fxhit", 0, 0, 1)}),
    "crit": dict(keys=[
        guard(0.0),
        K(0.24, hip=(-4, -10), lean=14, head=-4, an=(125, 70), w=40, af=(60, 28), fn=(-6, 0), ff=(7, 0)),
        K(0.52, hip=(-6, -14), lean=19, head=-8, an=(160, 168), w=184, af=(28, -12), fn=(-7, 0), ff=(7, 0), ease="easeIn"),
        K(0.60, hip=(3, -5), lean=22, head=-8, an=(158, 150), w=176, af=(20, -5), fn=(-7, 0), ff=(14, 5), ease="linear"),
        K(0.72, hip=(18, 9), lean=24, head=-8, an=(150, 110), w=150, af=(15, -10), fn=(2, 11), ff=(28, 15), ease="easeOut"),
        K(0.84, hip=(31, 13), lean=12, head=0, an=(-70, -55), w=-62, af=(130, 150), fn=(18, 15), ff=(40, 17), ease="easeIn"),
        K(0.92, hip=(41, 1), lean=28, head=-10, an=(6, 2), w=6, af=(165, 190), fn=(28, 6), ff=(52, 2), ease="linear"),
        K(1.00, hip=(43, -13), lean=31, head=-12, an=(18, 16), w=20, af=(170, 195), fn=(28, 0), ff=(55, 0), ease="easeOut"),
        K(1.22, hip=(42, -11), lean=27, head=-9, an=(22, 14), w=14, af=(165, 188), fn=(28, 0), ff=(55, 0)),
        K(1.40, hip=(30, -2), lean=6, head=2, an=(-45, -82), w=-88, af=(120, 100), fn=(24, 3), ff=(36, 0)),   # flourish
        K(1.60, hip=(12, -3), lean=2, head=0, an=(40, 5), w=10, af=(118, 90), fn=(4, 4), ff=(18, 0)),
        guard(1.84)],
        fx={0.84: ("cres", 16, -170, -40, 4.2, -4, -2), 0.92: ("cres", 18, -60, 48, 4.6, -10, 1), 0.96: ("cres", 15, 8, 66, 3.0, -8, 2),
            1.00: ("arc", 15, 8, 66, 3.0, -8, 2), 1.40: ("cres", 13, -170, -80, 3.0, -2, -2)},
        sparks={0.96: ("fxcrit", 0, 0, 0), 1.00: ("fxcrit", 0, 0, 1)}),
    "dodge": dict(keys=[
        guard(0.0),
        K(0.10, hip=(-2, -6), lean=6, an=(66, 20), w=-10, af=(105, 70), ease="easeIn"),
        K(0.18, hip=(-8, 0), lean=-18, head=6, an=(52, 8), w=-24, af=(60, 30), fn=(-9, 0), ff=(-1, 5), ease="linear"),
        K(0.30, hip=(-18, 7), lean=-22, head=8, an=(45, 5), w=-30, af=(40, 10), fn=(-23, 9), ff=(-12, 11), ease="easeIn"),
        K(0.42, hip=(-23, -9), lean=-6, head=0, an=(60, 20), w=-10, af=(80, 50), fn=(-28, 0), ff=(-17, 0), ease="easeOut"),
        K(0.56, hip=(-22, -4), lean=-1, an=(66, 32), w=18, af=(104, 76), fn=(-28, 0), ff=(-17, 0)),
        K(0.70, hip=(-11, -2), lean=6, an=(70, 40), w=28, fn=(-17, 4), ff=(-4, 0)),
        guard(0.86)]),
    "hurt": dict(keys=[
        guard(0.0, ease="linear"),
        K(0.06, hip=(-4, -2), lean=-22, head=-18, an=(150, 105), w=120, af=(-25, -65), ease="easeOut"),
        K(0.18, hip=(-7, -5), lean=-18, head=-10, an=(130, 90), w=105, af=(10, -30), fn=(-9, 0), ff=(1, 0)),
        K(0.36, hip=(-5, -5), lean=-6, head=2, an=(90, 55), w=60, af=(80, 40), fn=(-9, 0), ff=(1, 0)),
        K(0.52, hip=(-2, -3), lean=0, an=(76, 44), w=40, fn=(-7, 0), ff=(3, 3)),
        guard(0.70)]),
}


def key_ops(sk, name, anim):
    """The Rigby edit operations that write one animation: rig values are offsets from the setup pose."""
    ops = [{"op": "add_animation", "name": name, "duration": anim["keys"][-1]["t"]}]
    base = {b["name"]: b for b in sk.bones}
    last = {}

    def rot(bone, t, local_target, ease):
        d = local_target - base[bone]["rotation"]
        prev = last.get(bone, 0.0)
        d = prev + (d - prev + 180.0) % 360.0 - 180.0                        # the short way round from the previous key
        last[bone] = d
        ops.append({"op": "set_bone_key", "animation": name, "bone": bone, "channel": "rotate", "time": t, "value": round(d, 2), "curve": ease})

    def move(bone, t, x, y, ease):
        ops.append({"op": "set_bone_key", "animation": name, "bone": bone, "channel": "translate", "time": t, "x": round(x, 2), "y": round(y, 2), "curve": ease})

    # a foot never drags: where it travels along the ground between two keys, it is lifted on the way
    keys = anim["keys"]
    for side, key in (("near", "fn"), ("far", "ff")):
        for i, k in enumerate(keys):
            move(f"foot_{side}", k["t"], k[key][0], k[key][1], "linear")
            if i + 1 < len(keys):
                a, b = k[key], keys[i + 1][key]
                far = abs(b[0] - a[0])
                if far > 2 and a[1] < 4 and b[1] < 4:
                    lift = max(4.5, min(7.0, far * 0.3))
                    for part in (0.3, 0.7):
                        move(f"foot_{side}", round(k["t"] + (keys[i + 1]["t"] - k["t"]) * part, 4), a[0] + (b[0] - a[0]) * (0.15 if part < 0.5 else 0.85), lift, "linear")
    for k in anim["keys"]:
        t, e = k["t"], k["ease"]
        spine = 90.0 - k["lean"]
        move("hip", t, k["hip"][0], k["hip"][1], e)
        rot("spine", t, spine, e)                                           # the hip does not turn: local = world
        rot("head", t, (90.0 - (k["lean"] + k["head"])) - spine, e)
        for side, key in (("near", "an"), ("far", "af")):
            upper, fore = -k[key][0], -k[key][1]
            rot(f"upperarm_{side}", t, upper - spine, e)
            rot(f"forearm_{side}", t, fore - upper, e)
        rot("weapon", t, -k["w"] - (-k["an"][1]), e)                        # the hand follows the forearm
    for t, e in anim.get("sparks", {}).items():
        ops.append({"op": "set_event_key", "animation": name, "event": "hit", "time": t, "int": e[3]})
    return ops


def build_rig(rigby, spec, folder):
    sk = Skeleton(spec)
    slots, attach = part_images(spec, sk, folder / "images")
    path = folder / f"{spec['key']}.json"
    path.write_text(json.dumps({"skeleton": {"spine": "4.2.00", "images": "./images/"}, "bones": sk.bones, "slots": slots,
                                "skins": [{"name": "default", "attachments": attach}], "animations": {}}, indent=1), encoding="utf-8")
    ops = []
    for side in ("near", "far"):
        ops.append({"op": "add_constraint", "type": "ik", "name": f"leg_{side}", "bones": [f"thigh_{side}", f"shin_{side}"],
                    "target": f"foot_{side}", "settings": {"bendPositive": False}})
    for name, anim in ANIMS.items():
        ops += key_ops(sk, name, anim)
    rigby.call("batch_edit", path=str(path), operations=ops)
    return sk, path


# ------------------------------------------------------------------------------------------------------ playing it back
def bones_at(rigby, path, anim, t):
    data = json.loads(rigby.call("sample_pose", path=str(path), animation=anim, time=round(t, 4)))
    return {b["name"]: b for b in data["bones"]}


def knees_forward(rigby, path):
    """Whether the IK bends the knees the way a figure facing right bends them."""
    b = bones_at(rigby, path, "crit", 0.52)
    hip, knee, foot = b["thigh_near"], b["shin_near"], b["foot_near"]
    mid = hip["x"] + (foot["x"] - hip["x"]) * (hip["y"] - knee["y"]) / ((hip["y"] - foot["y"]) or 1)
    return knee["x"] > mid


def pose_from(spec, sk, b):
    """Rig bones at one moment -> a pose for the sprite renderer."""
    stoop = core.BODIES[spec["body"]]["stoop"]
    lean = (90.0 - b["spine"]["rotation"] + 180.0) % 360.0 - 180.0         # any body angle: a flip or a fall turns it all the way round
    g = core.shape()["g"]
    L = sk.B["thigh"] + sk.B["shin"]
    px, py = core.ANCHOR_X + b["hip"]["x"], core.GROUND - b["hip"]["y"]
    wrap = lambda a: (a + 180.0) % 360.0 - 180.0
    limb = lambda a, c: ("fk", wrap(-b[a]["rotation"]), wrap(-b[c]["rotation"]))
    p = core.F(torso=lean - stoop, head=wrap((90.0 - b["head"]["rotation"]) - lean), an=(90, 1), af=(90, 1), w=wrap(-b["weapon"]["rotation"]),
               shift=((px - core.ANCHOR_X) / g, (py - (core.GROUND - (L * 0.93 + 2.0))) / g), plant=False, expr="focus")
    p.update(an=limb("upperarm_near", "forearm_near"), af=limb("upperarm_far", "forearm_far"),
             ln=limb("thigh_near", "shin_near"), lf=limb("thigh_far", "shin_far"), exact=True, one_hand=True)
    p["rest"] = p["torso"]
    m3 = {n: b[rig3d.bone(n)]["rotation"] for n in rig3d.CHANNELS if rig3d.bone(n) in b}
    if m3:
        p["m3"] = m3                                                     # the 3D channels the renderer lifts the flat pose with
    return p


def at_or_before(table, t, hold):
    """The entry keyed at time t, or one keyed no more than `hold` seconds before it."""
    for k in sorted(table, reverse=True):
        if k - 1e-6 <= t < k + hold - 1e-6:
            return table[k]
    return None


def play(rigby, spec, sk, path, name):
    """-> (poses, times in ms) at a steady FPS."""
    anim = ANIMS[name]
    end = anim["keys"][-1]["t"]
    n = int(round(end * FPS)) + (0 if anim.get("loop") else 1)
    poses = []
    for i in range(n):
        t = i / FPS
        p = pose_from(spec, sk, bones_at(rigby, path, name, t))
        fx = []
        for table in (anim.get("fx", {}), anim.get("sparks", {})):
            e = at_or_before(table, t, 1.0 / FPS)
            if e:
                fx.append(e)
        feet_low = min(bones_at(rigby, path, name, t)[f"foot_{s}"]["y"] for s in ("near", "far"))
        p["fx"] = fx
        p["plant"] = False
        p["airborne"] = feet_low > sk.world["foot_near"][0][1] + 4
        if name == "hurt" and 0.04 <= t <= 0.30:
            p["expr"] = "pain"
        if name in ("normal", "crit") and anim.get("fx") and min(anim["fx"]) <= t <= max(anim["fx"]):
            p["expr"] = "shout"
        poses.append(p)
    return poses, [int(1000 / FPS)] * n


def draw(spec, poses, loop):
    """Render the row with the usual cloth and hair motion."""
    posed = [core.mix(p, plant=not p["airborne"]) for p in poses]        # tells the cloth when the figure is in the air
    moving = bb.motion(spec, posed, loop, rate=FPS / 14.0)
    out = []
    for i, (p, (vel, lead, extra)) in enumerate(zip(poses, moving)):
        extra = {k: v for k, v in extra.items() if k in ("air_lift", "cape_state")}
        settle = 1.0 if loop else min(1.0, (len(poses) - 1 - i) / 6.0)       # cloth comes to rest before the row ends
        vel = (max(-1.5, vel[0]) * settle, max(-2.5, min(2.5, vel[1])) * settle)  # a hop back never throws it over the face
        if "air_lift" in extra:
            extra["air_lift"] = min(extra["air_lift"], 0.45) * settle
        phase = 2 * math.pi * i / len(poses) if loop else i * 0.5
        out.append(pt.render(spec, core.mix(p, lead=lead, **extra), phase, 0.0, dict(vel=vel, calm=0.55 if loop else 1.0))[0])
    return out


def main(argv):
    key = argv[0] if argv else "ilsa"
    spec = dict(bt_cast.BY_KEY[key])
    spec["colours"] = bb.colour_map(spec, mv.M[key])
    folder = RIGS / "tactics" / key
    folder.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rigby = Rigby()
    try:
        sk, path = build_rig(rigby, spec, folder)
        print("rig:", path, "| knees bend forward:", knees_forward(rigby, path))
        print(rigby.call("validate_project", path=str(path))[:600])
        print(rigby.call("lint_animations", path=str(path), fps=FPS, jump_threshold=16, rotation_threshold=75)[:1500])
        rows = []
        for name in ANIMS:
            poses, ms = play(rigby, spec, sk, path, name)
            rows.append((name, draw(spec, poses, ANIMS[name].get("loop", False)), ms, poses))
        sheets = folder / "export"
        sheets.mkdir(exist_ok=True)
        print(rigby.call("export_sprite_sheet", input=str(path), output_folder=str(sheets), name=f"{key}_cutout", fps=FPS, overwrite=True,
                         loop=False)[:400])
    finally:
        rigby.close()
    # ---- one sheet of true-size cells, one row per animation
    union = np.zeros((core.CH, core.CW), bool)
    for _, frames, _, _ in rows:
        for f in frames:
            union |= f[..., 3] > 0
    ys, xs = np.nonzero(union)
    box = tuple(int(v) for v in (max(0, xs.min() - 2), max(0, ys.min() - 2), min(core.CW, xs.max() + 3), min(core.CH, ys.max() + 3)))
    cw, ch = box[2] - box[0], box[3] - box[1]
    widest = max(len(f) for _, f, _, _ in rows)
    sheet = Image.new("RGBA", (cw * widest, ch * len(rows)), (255, 0, 255, 0))
    meta = {"character": key, "cell": [cw, ch], "anchor": [core.ANCHOR_X - box[0], core.GROUND - box[1]], "rows": []}
    for r, (name, frames, ms, _) in enumerate(rows):
        for i, f in enumerate(frames):
            sheet.paste(Image.fromarray(f).crop(box), (i * cw, r * ch))
        meta["rows"].append({"name": name, "row": r, "frames": len(frames), "ms": ms})
    save_png(sheet, OUT / f"{key}_sheet.png")
    (OUT / f"{key}_sheet.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    # ---- a playable preview with the real frame times
    bg = (62, 54, 80)
    ims, times = [], []
    idle = rows[0]
    for name, frames, ms, _ in rows:
        seq = list(zip(frames, ms)) * (2 if name == "idle" else 1)
        if name != "idle":
            seq.append((idle[1][0], 400))
        for f, t in seq:
            tile = Image.new("RGBA", (cw, ch), bg + (255,))
            tile.alpha_composite(Image.fromarray(f).crop(box))
            ims.append(tile.convert("RGB").resize((cw * 4, ch * 4), Image.NEAREST))
            times.append(t)
    ims[0].save(OUT / f"{key}_preview.gif", save_all=True, append_images=ims[1:], duration=times, loop=0, disposal=1)
    colours = {tuple(int(v) for v in c) for _, frames, _, _ in rows for f in frames for c in np.unique(f[f[..., 3] > 0][:, :3], axis=0)}
    faults = bb.check(key, [(n, f, ms) for n, f, ms, _ in rows], colours, bb.master_colours())
    print("sheet gate:", faults or "pass")
    # how evenly the joints move, and whether a foot that stands ever slides
    def joints(p):
        J = core.solve(spec["body"], p)
        return [J["pelvis"], J["neck"], J["an"][2], J["af"][2], J["ln"][2], J["lf"][2]]
    for name, _, _, poses in rows:
        pts = [joints(p) for p in poses]
        speed = [max(math.dist(a, b) for a, b in zip(x, y)) for x, y in zip(pts, pts[1:])]
        change = sum(abs(b - a) for a, b in zip(speed, speed[1:])) / max(1, len(speed) - 1)
        slides = sum(1 for x, y, p, q in zip(pts, pts[1:], poses, poses[1:]) for j in (4, 5)
                     if not p["airborne"] and not q["airborne"] and x[j][1] >= core.GROUND - 3.5 and y[j][1] >= core.GROUND - 3.5 and abs(x[j][0] - y[j][0]) > 2.5)
        print(f"  {name:7s} frames {len(poses):2d}  mean change of speed {change:.2f} px  fastest step {max(speed):4.1f} px  planted-foot slides {slides}")
    print("frames:", {name: len(f) for name, f, _, _ in rows}, "| cell", (cw, ch), "| colours", len(colours),
          "| off master palette:", len(colours - set(bb.master_colours())))


if __name__ == "__main__":
    main(sys.argv[1:])
