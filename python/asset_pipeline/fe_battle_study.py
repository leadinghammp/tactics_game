#!/usr/bin/env python3
"""fe_battle_study.py - element boxes on FE battle sprites (study only; reference art stays local, never traced).

Every figure is normalised to face RIGHT (the source sheets face left; the cavalier crop already faces left too).
Boxes are (x0, y0, x1, y1) in the 1x crop, read by eye from 8-10x grid views. "near" = the side nearer the viewer,
"front" = the side toward the target (right). Writes:
  graphics/house_style/references/fe_battle_elements.png   (boxes drawn on each figure, labelled)
  graphics/house_style/references/fe_battle_anatomy_spec.json (boxes + derived ratios + common rules)
Usage: python fe_battle_study.py <crop_dir>   (crop_dir holds <name>_1x.png, mirrored to face right)
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "graphics" / "house_style" / "references"

COL = {"head": (255, 230, 0), "torso": (0, 220, 255), "front_arm": (60, 255, 60), "rear_arm": (30, 140, 30),
       "front_leg": (255, 120, 255), "rear_leg": (160, 60, 160), "weapon": (255, 60, 60), "shield": (255, 160, 0),
       "horse": (180, 120, 255), "robe": (0, 120, 255), "cape": (120, 200, 255), "shadow": (200, 200, 200)}

# class, weapon family, and element boxes (figure faces right)
FIG = {
    "soldier":     dict(cls="lance+shield", ground=48, boxes=dict(head=(11, 13, 23, 26), torso=(12, 23, 23, 35), shield=(4, 25, 17, 39),
                        front_arm=(21, 25, 29, 31), weapon=(25, 4, 29, 45), rear_leg=(12, 34, 19, 48), front_leg=(17, 34, 26, 46), shadow=(7, 44, 29, 49))),
    "halberdier":  dict(cls="lance+shield", ground=42, boxes=dict(head=(14, 7, 26, 18), torso=(14, 16, 28, 34), shield=(1, 13, 15, 38),
                        front_arm=(25, 18, 32, 30), weapon=(5, 3, 36, 39), rear_leg=(14, 33, 22, 42), front_leg=(21, 33, 30, 42), shadow=(8, 39, 34, 44))),
    "sentinel":    dict(cls="lance+shield", ground=48, boxes=dict(head=(14, 12, 25, 23), torso=(14, 20, 27, 38), shield=(6, 18, 19, 48),
                        front_arm=(25, 25, 32, 33), weapon=(30, 3, 34, 46), rear_leg=(15, 37, 22, 48), front_leg=(21, 37, 28, 48), shadow=(5, 44, 35, 50))),
    "knight":      dict(cls="armour lance+shield", ground=88, boxes=dict(head=(52, 8, 67, 30), torso=(44, 24, 84, 62), shield=(20, 22, 46, 72),
                        front_arm=(70, 30, 88, 52), weapon=(6, 32, 148, 70), rear_leg=(46, 58, 62, 90), front_leg=(62, 58, 82, 90), shadow=(30, 82, 100, 94))),
    "myrmidon":    dict(cls="sword", ground=34, boxes=dict(head=(22, 4, 35, 14), torso=(21, 10, 35, 24), rear_arm=(18, 15, 24, 24), front_arm=(34, 13, 41, 24),
                        weapon=(4, 21, 24, 39), rear_leg=(16, 22, 27, 34), front_leg=(29, 22, 42, 34), shadow=(8, 31, 43, 37))),
    "swordmaster": dict(cls="sword (long coat)", ground=34, boxes=dict(head=(14, 4, 23, 13), torso=(13, 10, 25, 22), robe=(13, 20, 26, 34), rear_arm=(13, 13, 17, 25),
                        front_arm=(21, 13, 26, 25), weapon=(3, 23, 17, 33), shadow=(10, 32, 27, 36))),
    "archer":      dict(cls="bow", ground=36, boxes=dict(head=(8, 4, 18, 14), torso=(8, 11, 18, 24), weapon=(5, 2, 26, 28), rear_arm=(5, 10, 12, 22),
                        front_arm=(14, 15, 27, 25), rear_leg=(7, 23, 13, 37), front_leg=(12, 23, 19, 37), shadow=(6, 34, 22, 38))),
    "sniper":      dict(cls="bow (great)", ground=52, boxes=dict(head=(9, 17, 21, 28), torso=(8, 26, 21, 40), weapon=(19, 4, 30, 52), front_arm=(19, 26, 29, 33),
                        rear_arm=(4, 29, 12, 35), rear_leg=(7, 39, 15, 52), front_leg=(13, 39, 22, 52), shadow=(6, 48, 24, 53))),
    "mage":        dict(cls="tome (cloaked)", ground=66, boxes=dict(head=(25, 4, 40, 24), torso=(20, 22, 44, 46), cape=(4, 28, 58, 54), front_arm=(42, 30, 50, 46),
                        rear_leg=(21, 46, 31, 66), front_leg=(31, 46, 43, 66), shadow=(10, 58, 54, 70))),
    "cleric":      dict(cls="staff (robed)", ground=72, boxes=dict(head=(24, 3, 40, 25), torso=(16, 22, 44, 50), robe=(14, 48, 48, 72), weapon=(44, 12, 52, 72),
                        front_arm=(42, 30, 50, 42), rear_arm=(8, 40, 20, 58), shadow=(10, 66, 58, 76))),
    "thief":       dict(cls="dagger (cloaked)", ground=70, boxes=dict(head=(17, 4, 33, 22), torso=(16, 18, 38, 46), weapon=(44, 22, 58, 40), front_arm=(36, 22, 48, 40),
                        cape=(8, 16, 22, 52), rear_leg=(16, 46, 28, 70), front_leg=(27, 46, 40, 70), shadow=(10, 64, 48, 72))),
    "fighter":     dict(cls="axe", ground=78, boxes=dict(head=(16, 16, 32, 34), weapon=(2, 2, 24, 20), torso=(8, 30, 36, 60), front_arm=(30, 24, 48, 40),
                        rear_arm=(4, 34, 16, 52), rear_leg=(10, 52, 22, 78), front_leg=(20, 52, 32, 78), shadow=(6, 72, 40, 82))),
    "cavalier":    dict(cls="lance (mounted)", ground=46, mirror=True, boxes=dict(horse=(2, 10, 58, 46), head=(26, 2, 37, 12), torso=(26, 10, 38, 26),
                        weapon=(14, 12, 66, 24), front_arm=(30, 14, 40, 24), shadow=(12, 42, 58, 50))),
}


# Depth stack per figure, BACK to FRONT: (element, tier, how it overlaps). Tiers:
#   background = behind the whole body; midground-far = far-side limbs/weapon behind the torso; midground = torso, head, near leg;
#   foreground = near arm and what it carries, over the torso; top = small pieces drawn over everything (fists on hafts, emblems, strings).
TIERS = ("background", "midground-far", "midground", "foreground", "top")
TIER_COL = {"background": (80, 140, 255), "midground-far": (60, 200, 200), "midground": (80, 230, 80), "foreground": (255, 120, 40), "top": (255, 40, 200)}
STACK = {
    "soldier": [("front_leg", "midground-far", "far leg peeks past the near leg"), ("front_arm", "midground-far", "far arm reaches round the body to the spear"),
                ("weapon", "midground-far", "spear stands beside the body, behind the far fist"), ("rear_leg", "midground", "near leg"),
                ("torso", "midground", "core"), ("head", "midground", "hood over the collar"),
                ("shield", "foreground", "round shield on the near arm covers the rear third of the torso and the top of the near leg")],
    "halberdier": [("front_leg", "midground-far", "far leg"), ("weapon", "midground-far", "spear crosses diagonally behind the far fist and in front of the far leg"),
                   ("rear_leg", "midground", "near leg"), ("torso", "midground", "core"), ("head", "midground", "hood"),
                   ("front_arm", "top", "far fist wraps the shaft in front of the chest"),
                   ("shield", "foreground", "tall oval shield covers the rear half of the body from shoulder to knee")],
    "sentinel": [("front_leg", "midground-far", "far leg"), ("weapon", "midground-far", "spear vertical beside the body"), ("front_arm", "top", "fist over the shaft"),
                 ("rear_leg", "midground", "near leg mostly hidden"), ("torso", "midground", "core, only the front strip shows"), ("head", "midground", "helmet"),
                 ("shield", "foreground", "tower shield covers most of the body: the biggest shape on the sprite")],
    "knight": [("weapon", "foreground", "lance held low ACROSS the front of the legs; its butt tucked behind the shield, its head forward past the feet"),
               ("front_leg", "midground-far", "far leg"), ("front_arm", "midground-far", "far arm holds the lance at the hip"),
               ("rear_leg", "midground", "near leg"), ("torso", "midground", "huge armoured torso"), ("head", "midground", "small helmeted head sunk into the shoulders"),
               ("shield", "foreground", "tower shield in front of the rear side, overlapping the torso edge")],
    "myrmidon": [("weapon", "background", "blade trails behind the rear leg toward the ground"), ("rear_arm", "midground-far", "sword arm drops behind the hip"),
                 ("front_leg", "midground", "far leg straddled forward"), ("rear_leg", "midground", "near leg straddled back"), ("torso", "midground", "core"),
                 ("head", "midground", "hair over the collar"), ("front_arm", "foreground", "open hand forward, in front of the chest edge")],
    "swordmaster": [("weapon", "background", "blade trails low behind"), ("rear_arm", "midground-far", "sword arm behind the coat"),
                    ("robe", "midground", "long coat column replaces the legs"), ("torso", "midground", "core"), ("head", "midground", "hair over the collar"),
                    ("front_arm", "foreground", "front arm hangs over the coat front")],
    "archer": [("rear_arm", "midground-far", "raised rear arm behind the head"), ("rear_leg", "midground", "near leg"), ("front_leg", "midground", "far leg"),
               ("torso", "midground", "core"), ("head", "midground", "hair"), ("weapon", "foreground", "bow diagonal across the front of the body"),
               ("front_arm", "top", "bow hand over the grip")],
    "sniper": [("rear_arm", "midground-far", "rear hand low behind the hip"), ("rear_leg", "midground", "near leg"), ("front_leg", "midground", "far leg"),
               ("torso", "midground", "core"), ("head", "midground", "hair"), ("front_arm", "foreground", "bow arm in front of the chest"),
               ("weapon", "top", "great bow in front of everything, taller than the figure")],
    "mage": [("cape", "background", "cloak spread wide behind the body into a triangle"), ("rear_leg", "midground", "legs short under the cloak"),
             ("front_leg", "midground", "far leg"), ("torso", "midground", "robe body over the cloak"), ("head", "midground", "hood"),
             ("front_arm", "foreground", "casting hand in front of the chest")],
    "cleric": [("rear_arm", "midground-far", "rear arm behind the robe"), ("weapon", "midground-far", "staff beside the body, behind the front hand"),
               ("robe", "midground", "robe trapezoid to the ground"), ("torso", "midground", "core"), ("head", "midground", "hood"),
               ("front_arm", "top", "front hand wraps the staff")],
    "thief": [("cape", "background", "cloak hangs behind the rear side"), ("front_leg", "midground", "far leg"), ("rear_leg", "midground", "near leg"),
              ("torso", "midground", "core"), ("head", "midground", "hat"), ("front_arm", "foreground", "dagger arm forward, over the torso edge"),
              ("weapon", "top", "short blade ahead of the fist")],
    "fighter": [("weapon", "background", "axe head behind the head, resting on the rear shoulder"), ("rear_arm", "midground-far", "rear arm behind the body"),
                ("front_leg", "midground", "far leg"), ("rear_leg", "midground", "near leg"), ("torso", "midground", "burly core"), ("head", "midground", "head over the haft"),
                ("front_arm", "foreground", "front fist forward")],
    "cavalier": [("weapon", "foreground", "lance lies across the horse's back in front of the horse body, trailing past the rump"), ("horse", "midground", "horse is the main mass, head on the target side"),
                 ("torso", "foreground", "rider sits on the horse's back"), ("head", "foreground", "rider head at the top"), ("front_arm", "top", "rein/lance hand")],
}


def flip(b, w):
    return (w - b[2], b[1], w - b[0], b[3])


def main(crop_dir):
    crop_dir = Path(crop_dir)
    K = 6
    dtiles = []
    tiles, spec = [], {"source": "FE GBA-era and fan battle sheets in graphics/references_1118 (r04, r09, r10)",
                       "convention": "normalised to face right; boxes (x0,y0,x1,y1) in 1x crop px; figure height = ground - head top", "figures": {}}
    for nm, f in FIG.items():
        im = Image.open(crop_dir / f"{nm}_1x.png").convert("RGB")
        bx = dict(f["boxes"])
        if f.get("mirror"):
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            bx = {k: flip(v, im.width) for k, v in bx.items()}
        big = im.resize((im.width * K, im.height * K), Image.NEAREST)
        d = ImageDraw.Draw(big)
        for k, (x0, y0, x1, y1) in bx.items():
            d.rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], outline=COL[k], width=2)
            d.text((x0 * K + 3, y0 * K + 2), k, fill=COL[k])
        lab = Image.new("RGB", (big.width, 18), (20, 20, 20))
        ImageDraw.Draw(lab).text((4, 3), f"{nm}  [{f['cls']}]", fill=(255, 255, 255))
        t = Image.new("RGB", (big.width, big.height + 18), (20, 20, 20))
        t.paste(lab, (0, 0)); t.paste(big, (0, 18))
        tiles.append(t)
        # derived ratios (everything relative to figure height H and torso width)
        top = min(b[1] for k, b in bx.items() if k not in ("weapon", "shadow"))
        H = f["ground"] - top
        hd, to = bx["head"], bx["torso"]
        r = {"figure_h": H, "head_h_frac": round((hd[3] - hd[1]) / H, 2), "torso_w_frac": round((to[2] - to[0]) / H, 2),
             "head_cx_vs_torso_cx": round(((hd[0] + hd[2]) / 2 - (to[0] + to[2]) / 2) / H, 2)}
        if "weapon" in bx:
            w = bx["weapon"]
            r["weapon_h_frac"] = round((w[3] - w[1]) / H, 2)
            r["weapon_w_frac"] = round((w[2] - w[0]) / H, 2)
            r["weapon_cx_vs_torso_cx"] = round(((w[0] + w[2]) / 2 - (to[0] + to[2]) / 2) / H, 2)
            r["weapon_top_above_head"] = w[1] < hd[1]
        if "shield" in bx:
            s = bx["shield"]
            r["shield_h_frac"] = round((s[3] - s[1]) / H, 2)
            r["shield_side"] = "rear" if (s[0] + s[2]) / 2 < (to[0] + to[2]) / 2 else "front"
        if "rear_leg" in bx and "front_leg" in bx:
            r["stance_w_over_torso_w"] = round((bx["front_leg"][2] - bx["rear_leg"][0]) / (to[2] - to[0]), 2)
        spec["figures"][nm] = {"class": f["cls"], "boxes": bx, "ratios": r,
                               "stack_back_to_front": [dict(element=e, tier=t, overlap=o) for e, t, o in STACK[nm]]}
        dimg = im.resize((im.width * K, im.height * K), Image.NEAREST)
        dd = ImageDraw.Draw(dimg)
        for e, t, o in STACK[nm]:
            if e in bx:
                x0, y0, x1, y1 = bx[e]
                dd.rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], outline=TIER_COL[t], width=2)
                dd.text((x0 * K + 3, y0 * K + 2), f"{e}: {t}", fill=TIER_COL[t])
        dt = Image.new("RGB", (dimg.width, dimg.height + 18), (20, 20, 20))
        ImageDraw.Draw(dt).text((4, 3), f"{nm}  depth", fill=(255, 255, 255))
        dt.paste(dimg, (0, 18))
        dtiles.append(dt)
    # sheet: 4 per row
    rows = [tiles[i:i + 4] for i in range(0, len(tiles), 4)]
    W = max(sum(t.width for t in r) + 12 * len(r) for r in rows)
    H = sum(max(t.height for t in r) + 12 for r in rows)
    sheet = Image.new("RGB", (W, H), (12, 12, 12))
    y = 0
    for r in rows:
        x = 0
        for t in r:
            sheet.paste(t, (x, y)); x += t.width + 12
        y += max(t.height for t in r) + 12
    save_png(sheet, ROOT / "fe_battle_elements.png")
    rows = [dtiles[i:i + 4] for i in range(0, len(dtiles), 4)]
    W = max(sum(t.width for t in r) + 12 * len(r) for r in rows)
    H = sum(max(t.height for t in r) + 12 for r in rows) + 24
    dsheet = Image.new("RGB", (W, H), (12, 12, 12))
    dl = ImageDraw.Draw(dsheet)
    x = 6
    for t in TIERS:
        dl.rectangle([x, 6, x + 14, 18], outline=TIER_COL[t], width=2); dl.text((x + 20, 7), t, fill=TIER_COL[t]); x += 150
    y = 24
    for r in rows:
        x = 0
        for t in r:
            dsheet.paste(t, (x, y)); x += t.width + 12
        y += max(t.height for t in r) + 12
    save_png(dsheet, ROOT / "fe_battle_depth.png")
    spec["tiers"] = {"background": "behind the whole body", "midground-far": "far-side limbs and weapon, behind the torso",
                     "midground": "torso, head, near leg (and robes/horse)", "foreground": "near arm and what it carries, over the torso",
                     "top": "small pieces over everything: fists on hafts, bow strings, emblems"}
    spec["common_rules"] = COMMON
    spec["class_signatures"] = SIGNATURES
    (ROOT / "fe_battle_anatomy_spec.json").write_text(json.dumps(spec, indent=1))
    for nm, v in spec["figures"].items():
        print(f"{nm:12s} {v['ratios']}")


COMMON = [
    "Head is large: 0.22-0.30 of figure height (about 1:3.5 to 1:4.5 bodies), set over the torso or slightly forward of it.",
    "Three-quarter view toward the target: both shoulders visible, the far (front) arm reaches toward the target, the near arm sits on the body's rear side.",
    "The weapon is never centred on the body: it sits in a front zone (vertical lance/staff/great bow held in the front hand, its top above the head) or trails in a rear-low zone (swords and the myrmidon's blade behind and toward the ground).",
    "Shields ride the NEAR arm on the REAR half of the body and overlap the torso; they scale with class (buckler 0.3, oval 0.5, tower 0.6 of height).",
    "Legs: a lance or bow user stands narrow and upright (stance about 1.0-1.3 x torso width); sword users either straddle wide and low (myrmidon about 1.8x) or hide the legs in a coat column.",
    "Robes and cloaks replace legs with one mass: a column (swordmaster coat), a trapezoid (cleric robe) or a triangle spread by the arms (mage cape).",
    "A flat dark ground shadow spans the stance (or the horse's legs); its width tracks the footprint, not the weapon.",
    "Mounted: the horse fills the lower half and most of the width, its head on the target side; the rider sits mid-back with the head at the top; the lance is held level at waist height and reaches past the horse's head.",
    "Armour scales the torso (knight torso is about 0.4 of height wide versus 0.25 for a soldier) while the head barely grows, so armour reads as bulk.",
]

SIGNATURES = {
    "lance+shield": "Upright, narrow stance; lance VERTICAL in the front hand (halberdier: diagonal, point low-forward); shield on the rear side covering a third to half of the body.",
    "armour": "Very wide torso and shoulders, short thick legs, tower shield on the rear side, lance held LOW and level, trailing.",
    "sword": "Open stance; blade held low in the rear hand, trailing back toward the ground; front hand empty and forward.",
    "bow": "Bow held upright in front of the body, often taller than the figure; body small behind it; rear hand low at rest.",
    "tome": "Cloak spread into a triangle by the arms; hooded head; casting hand forward; legs short under the cloak.",
    "staff": "Robe trapezoid to the ground; staff vertical in the front hand, its head at or above the head.",
    "dagger": "Cloaked or scarfed; slight hunch; short blade forward and low in the front hand; rear side covered by the cloak.",
    "axe": "Burly; axe head resting on the REAR shoulder above the head; front fist forward; thick legs.",
    "mounted": "Horse is the silhouette; rider small on top; lance level past the horse's head.",
}


if __name__ == "__main__":
    main(sys.argv[1])
