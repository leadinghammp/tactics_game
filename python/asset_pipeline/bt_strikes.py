#!/usr/bin/env python3
"""bt_strikes.py - held strike and critical payoff of each character, reworked limb by limb.  Each entry is the change from the
authored pose: (character, row): (frame, {limb: (angle, reach), "w": weapon angle}).  Chosen from rendered candidates."""
from bt_core import mix

STRIKES = {
    ("brisa", "normal"): (5, {'af': (-48.0, 0.28), 'lf': (0.0, 0.08)}),
    ("brisa", "crit"): (7, {'an': (-12.0, 0.0), 'af': (-48.0, 0.05), 'lf': (0.0, 0.08), 'w': -18.0}),
    ("darius", "normal"): (5, {'an': (-24.0, 0.0), 'af': (-32.0, 0.28), 'w': -18.0}),
    ("darius", "crit"): (9, {'an': (-24.0, 0.0), 'af': (-32.0, 0.28), 'lf': (0.0, 0.08), 'w': -9.0}),
    ("leif", "normal"): (5, {'af': (32.0, 0.23)}),
    ("corin", "crit"): (7, {'an': (-12.0, 0.0), 'lf': (7.0, 0.08)}),
    ("kaida", "crit"): (6, {'an': (24.0, 0.0), 'af': (0.0, 0.08), 'lf': (-14.0, 0.0), 'w': 18.0}),
    ("ragnar", "normal"): (5, {'an': (-24.0, 0.0)}),
    ("ragnar", "crit"): (8, {'an': (-24.0, 0.0)}),
    ("halden", "crit"): (6, {'an': (24.0, 0.0), 'w': -9.0}),
    ("varek", "normal"): (5, {'an': (-12.0, 0.0), 'af': (-16.0, 0.0), 'lf': (7.0, 0.0)}),
    ("soraya", "normal"): (5, {'an': (24.0, 0.0)}),
    ("soraya", "crit"): (8, {'an': (12.0, 0.0), 'w': -18.0}),
    ("wilhelmina", "normal"): (5, {'an': (-12.0, -0.03), 'w': 18.0}),
    ("wilhelmina", "crit"): (6, {'an': (-24.0, -0.08), 'af': (32.0, 0.0), 'lf': (0.0, 0.08), 'w': 9.0}),
    ("tobias", "normal"): (5, {'an': (12.0, 0.0), 'af': (-32.0, 0.18)}),
    ("tobias", "crit"): (6, {'af': (-48.0, 0.0), 'lf': (7.0, 0.0)}),
}


def _angle_gap(a, b):
    return abs((b - a + 180.0) % 360.0 - 180.0)


def apply(who, name, row):
    """Move the strike frame, and the one or two frames that hold it, by the reviewed difference."""
    entry = STRIKES.get((who, name))
    if not entry:
        return
    i, delta = entry
    ref = row[i]
    held = [i]
    for j in (i + 1, i + 2):
        p = row[j] if j < len(row) - 1 else None
        if p and p["an"][0] != "fk" and _angle_gap(p["an"][0], ref["an"][0]) <= 22:
            held.append(j)
        else:
            break
    for j in held:
        p = row[j]
        change = {}
        for limb in ("an", "af", "lf"):
            if limb in delta and p[limb][0] != "fk":
                change[limb] = (round(p[limb][0] + delta[limb][0], 1), round(min(1.2, p[limb][1] + delta[limb][1]), 3))
        if "w" in delta and p["w"] is not None:
            change["w"] = p["w"] + delta["w"]
        row[j] = mix(p, **change)
