#!/usr/bin/env python3
"""bt_figures.py - how strong, slight, feminine or masculine each character is built (version 9).

Each character gets its own copy of its body template in core.BODIES, named "<template>.<key>".  Half of the adult women are
distinctly feminine and half of the adult men distinctly masculine; the others are athletic, lean, soft or frail.  The child
keeps the plain template.  Numbers are multipliers on the template unless noted.
"""
import bt_core as core

# chest / waist / hips: widths; yoke: how broad the top of the trunk is (added to the 0.45 shoulder slope); shoulders: spread
# of the arm roots; arm / leg: limb thickness; tall: leg and trunk length; neck: throat radius in pixels (absolute);
# bust / pinch / flare: extra pixels pushed out at the chest, in at the waist, out at the hips; stoop: degrees added
PLAIN = dict(chest=1.0, waist=1.0, hips=1.0, yoke=0.0, shoulders=1.0, arm=1.0, leg=1.0, tall=1.0, neck=1.45,
             bust=0.0, pinch=0.0, flare=0.0, stoop=0)


def _f(**kw):
    return dict(PLAIN, **kw)


FEMININE = dict(chest=0.94, waist=0.68, hips=1.24, shoulders=0.80, arm=0.80, leg=0.98, neck=1.05, bust=1.6, pinch=0.9, flare=1.3)
MASCULINE = dict(chest=1.22, waist=0.96, hips=0.94, yoke=0.38, shoulders=1.30, arm=1.34, leg=1.16, neck=2.5)

FIGURES = {
    # women: distinctly feminine
    "ilsa": _f(**dict(FEMININE, tall=1.02, hips=1.28, flare=1.6, bust=1.6)),
    "kaida": _f(**dict(FEMININE, hips=1.30, bust=1.8, tall=1.03)),
    "soraya": _f(**dict(FEMININE, waist=0.70, shoulders=0.80, arm=0.78, bust=0.5)),
    "tamsin": _f(**dict(FEMININE, chest=1.0, waist=0.76, hips=1.26, arm=0.88)),
    "nerys": _f(**dict(FEMININE, arm=0.84, leg=0.94, hips=1.34, flare=2.6, bust=1.8)),
    # women: strong, athletic, tall and slim, old
    "brisa": _f(chest=1.08, waist=1.04, shoulders=1.08, yoke=0.08, arm=1.14, leg=1.10, neck=1.55),
    "maren": _f(chest=1.0, arm=1.03, leg=1.02, hips=0.98, neck=1.35),
    "ysolde": _f(chest=0.94, waist=0.92, arm=0.90, leg=0.93, tall=1.05, neck=1.2),
    "wilhelmina": _f(chest=1.0, waist=1.16, hips=1.06, shoulders=0.86, arm=0.88, leg=0.94, tall=0.96, neck=1.2, stoop=3),
    # men: distinctly masculine
    "ragnar": _f(**dict(MASCULINE, chest=1.30, shoulders=1.38, arm=1.22, leg=1.20, neck=2.4, tall=1.02)),
    "darius": _f(**dict(MASCULINE, waist=0.92, tall=1.02)),
    "halden": _f(**dict(MASCULINE, waist=1.10, hips=1.0, arm=1.24, leg=1.10, yoke=0.30, neck=2.3)),
    "varek": _f(**dict(MASCULINE, waist=0.90, arm=1.24, leg=1.08, yoke=0.30, neck=2.2)),
    # men: lean and wiry
    "leif": _f(chest=0.95, waist=0.93, shoulders=0.96, arm=0.92, leg=0.96, neck=1.4),
    "corin": _f(chest=0.97, waist=0.90, arm=0.95, tall=1.03, neck=1.5),
    "idris": _f(chest=1.10, waist=0.94, shoulders=1.10, arm=1.10, leg=1.02, tall=1.02, neck=1.7),
    "tobias": _f(chest=0.84, waist=0.84, shoulders=0.88, arm=0.78, leg=0.84, neck=1.15),
}


def build(base, f):
    B = core.BODIES[base]
    mul = lambda v, k: tuple(x * k for x in v)
    return dict(B, chest=B["chest"] * f["chest"], waist=B["waist"] * f["waist"], hips=B["hips"] * f["hips"],
                sh=mul(B["sh"], f["shoulders"]), arm_r=mul(B["arm_r"], f["arm"]), leg_r=mul(B["leg_r"], f["leg"]),
                fist=B["fist"] * (1.0 + (f["arm"] - 1.0) * 0.5), thigh=B["thigh"] * f["tall"], shin=B["shin"] * f["tall"],
                torso=B["torso"] * (1.0 + (f["tall"] - 1.0) * 0.5), stoop=B["stoop"] + f["stoop"],
                yoke=f["yoke"], neck=f["neck"], bust=f["bust"], pinch=f["pinch"], flare=f["flare"])


def apply(cast):
    """Point every character spec at its own body."""
    for spec in cast:
        f = FIGURES.get(spec["key"])
        if not f:
            continue
        base = spec["body"].split(".")[0]
        name = f"{base}.{spec['key']}"
        core.BODIES[name] = build(base, f)
        spec["body"] = name
