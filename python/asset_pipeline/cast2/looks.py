"""cast2 looks: a short character spec -> a full design for body.build.

Material names are master families (or figure.VIRTUAL shade sets); "hair" and "skin" name the character's own.
Metals get rim highlights. Presets here are our own: builds, torsos, haircuts, weapons.
"""
from __future__ import annotations

from .figure import PALETTE, VIRTUAL

METALS = {"slate", "darkslate", "brass"}

# builds: leg and arm lengths, head, shoulder/chest/waist/hip widths (torso radii), depth, bust, limb thickness
BUILDS = {
    "lithe":     dict(hip_h=27.0, thigh=12.4, shin=11.8, trunk=17.0, uarm=9.2, farm=8.4, head=10.0, limb=1.0,
                      hip=4.5, waist=4.3, chest=4.9, shoulder=5.5, depth=3.4),
    "ranger":    dict(hip_h=27.2, thigh=12.5, shin=11.9, trunk=17.2, uarm=9.3, farm=8.5, head=10.0, limb=1.02,
                      hip=4.7, waist=4.3, chest=4.9, shoulder=5.6, depth=3.4),
    "vanguard":  dict(hip_h=27.5, thigh=12.6, shin=12.0, trunk=17.8, uarm=9.4, farm=8.6, head=10.0, limb=1.08,
                      hip=4.8, waist=4.6, chest=5.3, shoulder=6.0, depth=3.6),
    "knight":    dict(hip_h=28.0, thigh=12.8, shin=12.2, trunk=18.6, uarm=9.6, farm=8.8, head=10.0, limb=1.1,
                      hip=4.6, waist=4.8, chest=5.8, shoulder=6.6, depth=3.8),
    "prince":    dict(hip_h=27.6, thigh=12.7, shin=12.0, trunk=18.0, uarm=9.4, farm=8.6, head=9.9, limb=1.02,
                      hip=4.4, waist=4.4, chest=5.3, shoulder=6.0, depth=3.5),
    "bulwark":   dict(hip_h=27.0, thigh=12.6, shin=11.8, trunk=19.6, uarm=9.8, farm=9.2, head=10.2, limb=1.28,
                      hip=5.4, waist=5.8, chest=6.8, shoulder=7.6, depth=4.6),
    "berserker": dict(hip_h=28.0, thigh=13.0, shin=12.2, trunk=19.6, uarm=10.0, farm=9.2, head=10.4, limb=1.32,
                      hip=5.0, waist=5.4, chest=6.9, shoulder=7.8, depth=4.5),
    "veteran":   dict(hip_h=27.4, thigh=12.6, shin=12.0, trunk=18.4, uarm=9.5, farm=8.7, head=10.0, limb=1.12,
                      hip=4.8, waist=5.2, chest=5.9, shoulder=6.5, depth=4.0),
    "monk":      dict(hip_h=27.8, thigh=12.8, shin=12.2, trunk=18.4, uarm=9.6, farm=8.8, head=9.8, limb=1.12,
                      hip=4.6, waist=4.6, chest=5.8, shoulder=6.6, depth=3.8),
    "rogue":     dict(hip_h=27.8, thigh=12.8, shin=12.2, trunk=18.0, uarm=9.5, farm=8.7, head=9.9, limb=1.0,
                      hip=4.4, waist=4.3, chest=5.2, shoulder=6.0, depth=3.4),
    "robed":     dict(hip_h=27.0, thigh=12.3, shin=11.8, trunk=17.2, uarm=9.2, farm=8.4, head=10.0, limb=0.98,
                      hip=4.6, waist=4.2, chest=4.8, shoulder=5.4, depth=3.3),
    "elder":     dict(hip_h=25.6, thigh=11.8, shin=11.2, trunk=16.6, uarm=8.8, farm=8.2, head=10.0, limb=0.98,
                      hip=4.8, waist=4.8, chest=4.8, shoulder=5.0, depth=3.6),
    "youth":     dict(hip_h=24.8, thigh=11.2, shin=10.8, trunk=15.6, uarm=8.3, farm=7.7, head=9.7, limb=0.92,
                      hip=3.9, waist=3.9, chest=4.4, shoulder=5.0, depth=3.0),
}

# haircuts: rings behind the head (back) and over the crown (cap) as (t along the head, depth radius, side radius, offset)
CAP = [(0.7, 4.7, 4.2, -0.3), (0.86, 4.3, 3.9, -0.2), (1.05, 2.3, 2.3, -0.4)]
CROP_CAP = [(0.74, 4.4, 3.9, -0.3), (0.9, 3.9, 3.5, -0.2), (1.03, 2.0, 2.0, -0.4)]
BIG_CAP = [(0.66, 5.0, 4.6, -0.4), (0.86, 4.9, 4.4, -0.3), (1.1, 2.8, 2.8, -0.5)]
SHORT = [(0.3, 2.6, 3.4, -2.6), (0.55, 4.0, 4.2, -1.8), (0.8, 4.1, 4.0, -1.0), (1.02, 2.4, 2.4, -0.6)]
CROP = [(0.42, 2.8, 3.6, -1.6), (0.72, 3.9, 3.9, -0.9), (1.0, 2.3, 2.3, -0.6)]
BOB = [(0.1, 2.8, 4.4, -1.8), (0.4, 4.2, 4.7, -1.5), (0.75, 4.3, 4.3, -0.9), (1.02, 2.4, 2.4, -0.6)]
LONG = [(-0.5, 2.0, 3.4, -2.4), (-0.1, 2.8, 4.2, -2.6), (0.3, 3.4, 4.4, -2.4), (0.55, 4.2, 4.4, -1.8), (0.8, 4.2, 4.1, -1.0),
        (1.02, 2.4, 2.4, -0.6)]
VERY_LONG = [(-1.25, 1.6, 3.0, -2.8), (-0.7, 2.4, 3.8, -2.8)] + LONG[1:]
WILD = [(-0.6, 2.4, 4.2, -2.6), (-0.1, 3.4, 5.2, -2.8), (0.35, 4.4, 5.4, -2.4), (0.65, 5.0, 5.0, -1.6), (0.92, 4.6, 4.4, -0.8),
        (1.12, 2.6, 2.6, -0.6)]

HAIR = {
    "tail":     dict(back=SHORT, cap=CAP, tail=True),
    "lowtail":  dict(back=SHORT, cap=CAP, tail=True, tail_at=0.62, tail_len=9.0, tail_w=0.9),
    "braid":    dict(back=SHORT, cap=CAP, tail=True, tail_at=0.7, tail_len=13.0, tail_w=0.85, braid=True),
    "crop":     dict(back=CROP, cap=CROP_CAP),
    "short":    dict(back=SHORT, cap=CAP),
    "bob":      dict(back=BOB, cap=CAP),
    "long":     dict(back=LONG, cap=CAP),
    "verylong": dict(back=VERY_LONG, cap=CAP),
    "wild":     dict(back=WILD, cap=BIG_CAP),
    "bun":      dict(back=CROP, cap=CAP, bun=True),
    "shaved":   dict(back=None, cap=None),
    "messy":    dict(back=SHORT, cap=BIG_CAP),
}

WEAPONS = {
    "rapier":     dict(kind="blade", length=24, guard_kind="swept"),
    "sword":      dict(kind="blade", length=19, guard_w=2),
    "longsword":  dict(kind="blade", length=25, guard_w=3, grip_len=4, two_hand=True),
    "cutlass":    dict(kind="blade", length=17, curve=1.8, guard_kind="swept", guard_w=1),
    "dagger":     dict(kind="blade", length=8, width=1, guard_w=1, grip_len=2),
    "spear":      dict(kind="pole", length=26, back=10, head="spear", two_hand=True, hand2=-9),
    "halberd":    dict(kind="pole", length=24, back=10, head="halberd", two_hand=True, hand2=8),
    "battleaxe":  dict(kind="pole", length=15, back=5, head="axe", two_hand=True, hand2=5),
    "qstaff":     dict(kind="pole", length=15, back=15, head=None, two_hand=True, hand2=7),
    "staff":      dict(kind="pole", length=15, back=10, head="orb"),
    "crossstaff": dict(kind="pole", length=15, back=10, head="cross"),
    "knotstaff":  dict(kind="pole", length=14, back=10, head="knot"),
    "bow":        dict(kind="bow", length=22),
}

# which clip family each weapon fights with
FIGHT = {"rapier": "thrust", "spear": "thrust", "sword": "slash", "longsword": "slash", "cutlass": "slash", "dagger": "slash",
         "halberd": "chop", "battleaxe": "chop", "qstaff": "slash", "staff": "cast", "crossstaff": "cast", "knotstaff": "cast",
         "bow": "shoot"}


def torso_rings(b, mat, low=None, belt=None, yoke=None):
    low, belt, yoke = low or mat, belt or mat, yoke or mat
    d = b["depth"]
    return [(0.1, d * 1.03, b["hip"], low), (0.18, d * 0.94, b["waist"], belt), (0.28, d * 0.85, b["waist"] * 0.9, mat),
            (0.62, d, b["chest"], mat), (0.86, d * 0.85, b["shoulder"], yoke), (1.0, 1.6, 2.0, yoke)]


def design(s):
    """s: a roster entry (see roster.py) -> a design dict for body.build"""
    b = dict(BUILDS[s["build"]], **s.get("body", {}))
    # the character's own size on top of the build: (height, width) scales
    hs, ws = s.get("size", (1.0, 1.0))
    for k in ("hip_h", "thigh", "shin", "trunk", "uarm", "farm"):
        b[k] *= hs
    b["head"] *= 1 + (hs - 1) * 0.35                                  # heads change less than limbs
    for k in ("hip", "waist", "chest", "shoulder", "depth"):
        b[k] *= ws
    b["limb"] *= 1 + (ws - 1) * 0.8
    mats = {f: (f, f in METALS) for f in list(PALETTE) + list(VIRTUAL)}
    mats["skin"] = (s["skin"], False)
    hair_style, hair_fam = s["hair"]
    mats["hair"] = (hair_fam, True)
    H = dict(HAIR[hair_style], mat="hair", **s.get("hair_x", {}))
    body = dict(hip_h=b["hip_h"], hip_w=b["hip"] * 0.58, thigh=b["thigh"], shin=b["shin"], foot=5.0, trunk=b["trunk"],
                sh_w=b["shoulder"] - 0.6, uarm=b["uarm"], farm=b["farm"], head=b["head"], limb=b["limb"],
                hips=b["hip"] / 4.5, neck=b.get("neck", 1.0 + (b["limb"] - 1.0) * 0.8))
    t = s["torso"]
    face = dict(iris=s.get("iris", "umber"), **s.get("face", {}))
    d = dict(key=s["key"], title=s["title"], body=body, materials=mats, skin="skin", face=face, hair=H,
             jaw=s.get("jaw", 1.0),
             torso=dict(bust=s.get("bust", 0.0), seam=t.get("seam"),
                        rings=torso_rings(b, t["mat"], t.get("low"), t.get("belt"), t.get("yoke"))),
             legs=dict(trousers=s["legs"][0], shin=s["legs"][1], boots=s["legs"][2],
                       knee=s["legs"][3] if len(s["legs"]) > 3 else s["legs"][1]),
             arms=dict(s["arms"]),
             detail=dict(s.get("detail", {})),
             trim_mat=s.get("trim", "gold"))
    if s.get("skirt"):
        kind, mat, hem = s["skirt"][:3]
        reach = {"tunic": 0.46, "coat": 0.72, "robe": 0.86}[kind]
        d["skirt"] = dict(kind=kind, mat=mat, hem=hem, reach=s.get("skirt_reach", reach),
                          split=s["skirt"][3] if len(s["skirt"]) > 3 else None)
    for k in ("cape", "pauldron", "pauldron_trim", "mantle", "collar", "collar_fur", "scarf_tail", "quiver", "shield",
              "hood", "headgear", "neck_mat", "offhand", "fx"):
        if k in s:
            d[k] = s[k]
    w = dict(WEAPONS[s["weapon"][0]], **s["weapon"][1])
    w.setdefault("blade", "slate")
    w.setdefault("guard", "gold")
    w.setdefault("grip", "umber")
    w.setdefault("shaft", "umber")
    d["weapon"] = w
    d["fight"] = s.get("fight", FIGHT[s["weapon"][0]])
    d["weapon_name"] = s["weapon"][0]
    d["body_kind"] = s["build"]
    d["arms_style"] = dict(dict(far="guard", ext=0.0, rest=None, point="straight"), **s.get("arms_style", {}))
    d["far_busy"] = bool(w.get("two_hand") or w["kind"] == "bow" or s.get("offhand"))
    return d
