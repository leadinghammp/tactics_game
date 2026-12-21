#!/usr/bin/env python3
"""bt_poses.py - poses saved by hand in the pose editor (pose_editor.py), kept in poses.json beside this file.

    stance   {character: pose}                the standing first frame and idle loop of one character
    frames   {character: {row: {frame: pose}}} single frames of idle / normal / crit / dodge
    library  {name: pose}                     common poses to start from, on any character

A saved pose holds only the editable keys.  Hand-saved poses win over everything the scripts set.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

PATH = Path(__file__).resolve().parent / "poses.json"
LIMBS = ("an", "af", "ln", "lf")
ANGLES = ("torso", "head", "w", "oa")
FLAGS = ("plant", "post", "one_hand", "exact")           # exact: posed by hand, limbs are not nudged clear of the body
KEYS = LIMBS + ANGLES + FLAGS + ("shift",)
ROWS = ("idle", "normal", "crit", "dodge")


def _number(v, low=-720.0, high=720.0):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"not a number: {v!r}")
    return max(low, min(high, round(float(v), 3)))


def clean(pose):
    """The editable part of a pose, checked, with tuples where the pipeline expects them.  Raises ValueError."""
    if not isinstance(pose, dict):
        raise ValueError("a pose is an object")
    out = {}
    for k, v in pose.items():
        if k not in KEYS or (v is None and k not in ("w", "oa")):
            continue
        if k in LIMBS:
            if not isinstance(v, (list, tuple)) or len(v) not in (2, 3):
                raise ValueError(f"{k}: expected (angle, reach) or ('fk', upper, lower)")
            if v[0] == "fk" and len(v) == 3:
                out[k] = ("fk", _number(v[1]), _number(v[2]))
            elif len(v) == 2:
                out[k] = (_number(v[0]), _number(v[1], 0.1, 1.25))
            else:
                raise ValueError(f"{k}: expected (angle, reach) or ('fk', upper, lower)")
        elif k == "shift":
            out[k] = (_number(v[0], -60, 60), _number(v[1], -60, 60))
        elif k in FLAGS:
            out[k] = bool(v)
        else:
            out[k] = None if v is None else _number(v)
    return out


def load():
    data = {"stance": {}, "frames": {}, "library": {}}
    try:
        raw = json.loads(PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return data
    for who, pose in raw.get("stance", {}).items():
        data["stance"][who] = clean(pose)
    for who, rows in raw.get("frames", {}).items():
        data["frames"][who] = {row: {str(int(i)): clean(p) for i, p in frames.items()} for row, frames in rows.items() if row in ROWS}
    for name, pose in raw.get("library", {}).items():
        data["library"][name] = clean(pose)
    return data


def save(data):
    """Write the whole file in one step, keeping the previous version as poses.json.bak."""
    tmp = PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    if PATH.exists():
        os.replace(PATH, PATH.with_suffix(".json.bak"))
    os.replace(tmp, PATH)
