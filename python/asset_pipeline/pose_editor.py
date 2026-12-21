#!/usr/bin/env python3
"""pose_editor.py - drag the joints of any cast member and save poses the sprite pipeline then uses.

    python pose_editor.py [--port 8765] [--no-browser]

Opens a page on this computer only (127.0.0.1).  The sprite shown is the real render, so what you pose is what gets built.
Saved poses go to poses.json (see bt_poses).  Rebuild the sheets afterwards with `python bt_build.py`.  Stop with Ctrl+C.
"""
from __future__ import annotations

import base64
import importlib
import io
import json
import math
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from PIL import Image                      # noqa: E402
import bt_core as core                     # noqa: E402
import bt_cast                             # noqa: E402
import bt_paint as pt                      # noqa: E402
import bt_poses as poses                   # noqa: E402
import bt_stance                           # noqa: E402
import bt_moves as mv                      # noqa: E402
import bt_build as bb                      # noqa: E402

LEFT, RIGHT, UP, DOWN = 64, 76, 104, 8     # the window of the work canvas shown, around the anchor
COLOURS = {}                               # character -> colour budget map, computed once


def reload_poses():
    importlib.reload(bt_stance)
    importlib.reload(mv)


def spec_of(who):
    if who not in bt_cast.BY_KEY:
        raise ValueError("unknown character")
    if who not in COLOURS:
        COLOURS[who] = bb.colour_map(bt_cast.BY_KEY[who], mv.M[who])
    return dict(bt_cast.BY_KEY[who], colours=COLOURS[who])


def base_pose(who, row, frame):
    if row not in poses.ROWS:
        raise ValueError("unknown row")
    rows = mv.M[who][row]
    return rows[max(0, min(len(rows) - 1, int(frame)))]


def full_pose(who, row, frame, edit):
    return core.mix(base_pose(who, row, frame), **dict({"fx": []}, **poses.clean(edit or {})))


def draw(who, pose):
    """-> what the page needs to show one pose: the picture and where every handle sits on it."""
    spec = spec_of(who)
    rgba, info = pt.render(spec, pose, 0.0, 0.0, dict(vel=(0.0, 0.0), calm=0.55))
    ox, oy = core.ANCHOR_X - LEFT, core.GROUND - UP
    img = Image.fromarray(bb.crop(rgba, (ox, oy, core.ANCHOR_X + RIGHT, core.GROUND + DOWN)))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    J = info["J"]
    at = lambda p: [round(p[0] - ox, 2), round(p[1] - oy, 2)]
    neck = J.get("neck_joint", J["neck"])
    joints = {"pelvis": at(J["pelvis"]), "neck": at(neck), "head": at(core.add(neck, core.vec(J["head_angle"] - 90, 14)))}
    for k, a, b, c in (("an", "an_shoulder", "an_elbow", "an_hand"), ("af", "af_shoulder", "af_elbow", "af_hand"),
                       ("ln", "ln_hip", "ln_knee", "ln_foot"), ("lf", "lf_hip", "lf_knee", "lf_foot")):
        joints[a], joints[b], joints[c] = (at(p) for p in J[k])
    if spec.get("weapon") and spec["weapon"] != "bow" and pose["wv"]:
        joints["weapon"] = at(info["tip"])
    elif spec.get("weapon") == "bow":
        angle = pose["w"] if pose["w"] is not None else 0
        joints["weapon"] = at(core.add(J["af"][2], core.vec(angle, 14)))
    if spec.get("offhand") and pose["wv"]:
        angle = pose["oa"] if pose["oa"] is not None else (pose["w"] or 0) + 25
        joints["offweapon"] = at(core.add(J["af"][2], core.vec(angle, 12)))
    edit = {k: pose.get(k) for k in poses.KEYS}
    for k in poses.FLAGS:
        edit[k] = bool(pose.get(k))
    two = spec["weapon"] in pt.FAR_OFF and not pose.get("one_hand")
    return dict(png="data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), size=img.size, ground=UP, joints=joints,
                pose=edit, J=J, two_handed=two, shield=bool(spec.get("shield")), weapon=spec["weapon"])


def angle_to(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def drag(who, pose, handle, x, y):
    """The pose after dragging one handle to (x, y) on the shown picture."""
    now = draw(who, pose)
    J, p = now["J"], (x + core.ANCHOR_X - LEFT, y + core.GROUND - UP)
    B = J["B"]
    new = {}
    limb = handle.split("_")[0]
    if handle in ("an_hand", "af_hand", "ln_foot", "lf_foot"):
        root = J[limb][0]
        length = B["uarm"] + B["farm"] if limb[0] == "a" else B["thigh"] + B["shin"]
        most = core.STRETCH if limb[0] == "a" else 1.0
        new[limb] = (angle_to(root, p), max(0.2, min(most, math.dist(root, p) / length)))
    elif handle in ("an_elbow", "af_elbow", "ln_knee", "lf_knee"):
        root, mid, end = J[limb]
        new[limb] = ("fk", angle_to(root, p), angle_to(mid, end))
    elif handle == "neck":
        new["torso"] = max(-80.0, min(80.0, angle_to(J["pelvis"], p) + 90 - B["stoop"]))
    elif handle == "head":
        new["head"] = max(-90.0, min(90.0, angle_to(J.get("neck_joint", J["neck"]), p) + 90 - J["lean"]))
    elif handle == "pelvis":
        g = core.shape()["g"]
        sx, sy = pose["shift"]
        new["shift"] = (sx + (p[0] - J["pelvis"][0]) / g, sy + (p[1] - J["pelvis"][1]) / g)
    elif handle == "weapon":
        hand = J["af"][2] if now["weapon"] == "bow" else J["an"][2]
        new["w"] = angle_to(hand, p)
    elif handle == "offweapon":
        new["oa"] = angle_to(J["af"][2], p)
    else:
        raise ValueError("unknown handle")
    if limb in ("an", "af"):
        new["exact"] = True
    return core.mix(pose, fx=[], **poses.clean(new))


def answer(who, row, frame, pose):
    out = draw(who, pose)
    del out["J"]
    return out


def meta():
    data = poses.load()
    return dict(characters=[{"key": c["key"], "title": c["title"]} for c in bt_cast.CAST],
                rows={r: len(mv.M[bt_cast.CAST[0]["key"]][r]) for r in poses.ROWS}, library=sorted(data["library"]),
                stances=sorted(data["stance"]), frames={w: {r: sorted(f, key=int) for r, f in v.items()} for w, v in data["frames"].items()},
                file=str(poses.PATH))


def save(body):
    kind, who = body.get("kind"), body.get("char")
    data = poses.load()
    name = str(body.get("name", "")).strip()[:40]
    if kind in ("stance", "frame", "reset_stance", "reset_frame") and who not in bt_cast.BY_KEY:
        raise ValueError("unknown character")
    if kind in ("library", "delete_library") and not name:
        raise ValueError("give the pose a name")
    row, frame = body.get("row"), str(int(body.get("frame", 0)))
    if kind == "stance":
        data["stance"][who] = poses.clean(body["pose"])
    elif kind == "frame":
        if row not in poses.ROWS:
            raise ValueError("unknown row")
        data["frames"].setdefault(who, {}).setdefault(row, {})[frame] = poses.clean(body["pose"])
    elif kind == "library":
        # a common pose is the body only: no weapon habits or position that belong to one character
        data["library"][name] = {k: v for k, v in poses.clean(body["pose"]).items() if k not in ("shift", "post", "one_hand", "exact")}
    elif kind == "delete_library":
        data["library"].pop(name, None)
    elif kind == "reset_stance":
        data["stance"].pop(who, None)
    elif kind == "reset_frame":
        data["frames"].get(who, {}).get(row, {}).pop(frame, None)
    else:
        raise ValueError("unknown action")
    poses.save(data)
    reload_poses()
    if who in COLOURS:
        del COLOURS[who]
    return meta()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def handle(self):
        try:
            super().handle()
        except ConnectionError:                      # the page was closed or reloaded mid-answer
            pass

    def local(self):
        """Only this computer's own page: refuses other Host names and cross-site requests."""
        port = self.server.server_address[1]
        hosts = (f"127.0.0.1:{port}", f"localhost:{port}")
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in tuple("http://" + h for h in hosts))

    def send(self, code, body, kind="application/json"):
        raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def run(self, work):
        if not self.local():
            return self.send(403, {"error": "this editor only answers its own page"})
        try:
            self.send(200, work())
        except (ValueError, KeyError, TypeError, IndexError) as e:
            self.send(400, {"error": str(e)})
        except ConnectionError:
            raise
        except Exception as e:                                     # keep the server alive and say what broke
            self.send(500, {"error": f"{type(e).__name__}: {e}"})

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/":
            if not self.local():
                return self.send(403, {"error": "this editor only answers its own page"})
            return self.send(200, (HERE / "pose_editor.html").read_bytes(), "text/html")
        if url.path == "/api/meta":
            return self.run(meta)
        if url.path == "/api/pose":
            return self.run(lambda: answer(q["char"], q["row"], q["frame"], full_pose(q["char"], q["row"], q["frame"], {})))
        if url.path == "/api/library":
            return self.run(lambda: poses.load()["library"][q["name"]])
        self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.send(415, {"error": "json only"})
        size = int(self.headers.get("Content-Length", 0))
        if size > 100_000:
            return self.send(413, {"error": "too large"})
        try:
            body = json.loads(self.rfile.read(size))
        except ValueError:
            return self.send(400, {"error": "bad json"})
        if self.path == "/api/render":
            return self.run(lambda: answer(body["char"], body["row"], body["frame"],
                                           full_pose(body["char"], body["row"], body["frame"], body["pose"])))
        if self.path == "/api/drag":
            def work():
                pose = full_pose(body["char"], body["row"], body["frame"], body["pose"])
                pose = drag(body["char"], pose, body["handle"], float(body["x"]), float(body["y"]))
                return answer(body["char"], body["row"], body["frame"], pose)
            return self.run(work)
        if self.path == "/api/save":
            return self.run(lambda: save(body))
        self.send(404, {"error": "not found"})


def main(argv):
    port = int(argv[argv.index("--port") + 1]) if "--port" in argv else 8765
    server = HTTPServer(("127.0.0.1", port), Handler)           # one request at a time: the renderer keeps module state
    url = f"http://127.0.0.1:{port}/"
    print(f"Pose editor at {url}   (poses are saved to {poses.PATH})   Ctrl+C to stop", flush=True)
    if "--no-browser" not in argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main(sys.argv[1:])
