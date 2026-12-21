#!/usr/bin/env python3
"""fe_battle_joints.py - how limbs CONNECT on FE battle sprites: joint points (read by eye on 14x grids), skeleton overlays, measured habits.

Study only: the reference crops stay local; nothing is traced. Joints are in 1x crop px, figure facing right. A joint marked hidden=True
is covered by a shield, cloak or the torso and is inferred (drawn hollow). Writes:
  graphics/house_style/references/fe_battle_joints.png      skeleton overlays + numbered notes
  graphics/house_style/references/fe_battle_joints.json     joints, measured habits, connection rules
Usage: python fe_battle_joints.py <crop_dir>
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "graphics" / "house_style" / "references"
HIDDEN = {"soldier": {"sh_n", "el_n", "hd_n"}, "halberdier": {"sh_n", "el_n", "hd_n"}, "sentinel": {"sh_n", "el_n", "hd_n"}}

J = {
    "myrmidon": dict(head=(29, 9), neck=(28, 12), sh_n=(24, 14), el_n=(21, 18), hd_n=(20, 21), sh_f=(33, 13), el_f=(37, 17), hd_f=(39, 21),
                     pelvis=(27, 21), hip_n=(25, 22), kn_n=(22, 28), an_n=(20, 32), hip_f=(30, 22), kn_f=(34, 28), an_f=(37, 32),
                     weapon=((20, 22), (5, 38))),
    "soldier": dict(head=(18, 21), neck=(18, 25), sh_n=(14, 26), el_n=(12, 29), hd_n=(11, 31), sh_f=(21, 26), el_f=(22, 28), hd_f=(27, 28),
                    pelvis=(17, 32), hip_n=(16, 33), kn_n=(16, 39), an_n=(13, 46), hip_f=(19, 33), kn_f=(20, 39), an_f=(21, 42),
                    weapon=((27, 4), (27, 46))),
    "sniper": dict(head=(14, 22), neck=(14, 26), sh_n=(11, 28), el_n=(9, 31), hd_n=(6, 32), sh_f=(19, 28), el_f=(21, 29), hd_f=(25, 29),
                   pelvis=(14, 38), hip_n=(12, 39), kn_n=(11, 43), an_n=(10, 46), hip_f=(17, 39), kn_f=(18, 44), an_f=(19, 49),
                   weapon=((20, 4), (21, 51))),
    "halberdier": dict(head=(19, 12), neck=(19, 17), sh_n=(15, 19), el_n=(13, 24), hd_n=(12, 28), sh_f=(23, 19), el_f=(24, 22), hd_f=(25, 23),
                       pelvis=(19, 32), hip_n=(17, 33), kn_n=(15, 37), an_n=(14, 41), hip_f=(21, 33), kn_f=(23, 36), an_f=(24, 39),
                       weapon=((6, 4), (40, 39))),
}

BONES = [("neck", "head"), ("neck", "pelvis"), ("sh_n", "sh_f"), ("hip_n", "hip_f"), ("sh_n", "el_n"), ("el_n", "hd_n"), ("sh_f", "el_f"), ("el_f", "hd_f"),
         ("hip_n", "kn_n"), ("kn_n", "an_n"), ("hip_f", "kn_f"), ("kn_f", "an_f")]

RULES = [
    "1 NEGATIVE-SPACE WINDOWS: elbows flare away from the torso and the legs split, so light shows between arm and body and between the legs "
    "(myrmidon A-frame arms, inverted-V legs). Limbs never hug the body.",
    "2 WEAPON CONTINUES A BODY LINE: the blade or haft runs parallel to a limb or the torso (myrmidon sword along the near leg, soldier spear along the "
    "body axis, halberdier spear along the torso diagonal). The weapon reads as an extension of the pose.",
    "3 HIDDEN JOINTS: shields, pauldrons, capelets, cuffs and boot tops sit exactly on shoulders, wrists and knees; the joint is implied, never drawn as a "
    "bend in a tube. The shield arm is usually invisible.",
    "4 FORESHORTENING: an arm reaching toward or away from the viewer is drawn short (halberdier far arm about 5 px shoulder to fist); "
    "segment lengths vary by pose, they are not constant.",
    "5 OVERSIZED HANDS: fists are 3-4 px blocks (gloves and bracers in a contrasting tone) placed where the weapon line crosses the body.",
    "6 STAGGERED FEET: the two feet sit on different ground rows (2-4 px apart) and point different ways; one foot is the depth anchor.",
    "7 SHORT LIMBS, BIG TRUNK: arms total 6-10 px and legs 8-12 px on a 30-35 px figure (about 0.25 H and 0.3 H); the head and torso carry the mass. "
    "Shoulder and hip lines stay level at rest (measured 0 deg on 3 of 4); only an action pose tilts them.",
    "8 HEAD STACKED ON THE NECK: the head sits straight over the neck (0-1 px forward); the hair, hood or helmet extends the silhouette toward the target.",
]


def ang(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def length(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def measure(j):
    lean = 90 + ang(j["pelvis"], j["neck"])                     # 0 = upright, + = toward the target
    sh_t, hp_t = ang(j["sh_n"], j["sh_f"]), ang(j["hip_n"], j["hip_f"])
    w0, w1 = j["weapon"]
    wa = ang(w0, w1) % 180
    lines = {"torso": ang(j["pelvis"], j["neck"]) % 180, "near_leg": ang(j["hip_n"], j["an_n"]) % 180, "far_leg": ang(j["hip_f"], j["an_f"]) % 180,
             "far_forearm": ang(j["el_f"], j["hd_f"]) % 180, "near_forearm": ang(j["el_n"], j["hd_n"]) % 180}
    diffs = {k: round(min(abs(wa - v), 180 - abs(wa - v)), 1) for k, v in lines.items()}
    best = min(diffs, key=diffs.get)
    mid_x = (j["sh_n"][0] + j["sh_f"][0]) / 2
    return {
        "lean_deg": round(lean, 1),
        "shoulder_tilt_deg": round(sh_t, 1), "hip_tilt_deg": round(hp_t, 1), "contrapposto": (sh_t * hp_t) < 0,
        "upper_arm_far": round(length(j["sh_f"], j["el_f"]), 1), "forearm_far": round(length(j["el_f"], j["hd_f"]), 1),
        "upper_arm_near": round(length(j["sh_n"], j["el_n"]), 1), "forearm_near": round(length(j["el_n"], j["hd_n"]), 1),
        "thigh_near": round(length(j["hip_n"], j["kn_n"]), 1), "shin_near": round(length(j["kn_n"], j["an_n"]), 1),
        "thigh_far": round(length(j["hip_f"], j["kn_f"]), 1), "shin_far": round(length(j["kn_f"], j["an_f"]), 1),
        "feet_stagger_px": j["an_n"][1] - j["an_f"][1], "feet_spread_px": j["an_f"][0] - j["an_n"][0],
        "elbow_flare_near_px": round(abs(j["el_n"][0] - mid_x) - abs(j["sh_n"][0] - mid_x), 1),
        "elbow_flare_far_px": round(abs(j["el_f"][0] - mid_x) - abs(j["sh_f"][0] - mid_x), 1),
        "weapon_parallel_to": best, "weapon_vs_that_line_deg": diffs[best],
        "head_forward_of_neck_px": j["head"][0] - j["neck"][0],
    }


def main(crop_dir):
    crop_dir = Path(crop_dir)
    K = 12
    tiles, out = [], {"rules": RULES, "figures": {}}
    for nm, j in J.items():
        im = Image.open(crop_dir / f"{nm}_1x.png").convert("RGB")
        big = im.resize((im.width * K, im.height * K), Image.NEAREST).convert("RGB")
        ov = Image.new("RGBA", big.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        P = lambda p: (p[0] * K + K / 2, p[1] * K + K / 2)
        hid = HIDDEN.get(nm, set())
        w0, w1 = j["weapon"]
        d.line([P(w0), P(w1)], fill=(255, 60, 60, 200), width=3)
        for a, b in BONES:
            col = (0, 255, 255, 230) if "_n" in a + b else (255, 255, 0, 230)
            if a in ("neck", "sh_n", "hip_n") and b in ("head", "pelvis", "sh_f", "hip_f"):
                col = (255, 255, 255, 230)
            d.line([P(j[a]), P(j[b])], fill=col, width=4)
        for k, p in j.items():
            if k == "weapon":
                continue
            r = 6
            if k in hid:
                d.ellipse([P(p)[0] - r, P(p)[1] - r, P(p)[0] + r, P(p)[1] + r], outline=(255, 255, 255, 255), width=2)
            else:
                d.ellipse([P(p)[0] - r, P(p)[1] - r, P(p)[0] + r, P(p)[1] + r], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
        # stagger guide: the two ground rows
        for an, col in (("an_n", (0, 255, 255, 160)), ("an_f", (255, 255, 0, 160))):
            y = P(j[an])[1]
            d.line([(0, y), (big.width, y)], fill=col, width=1)
        big = Image.alpha_composite(big.convert("RGBA"), ov).convert("RGB")
        m = measure(j)
        out["figures"][nm] = {"joints": {k: v for k, v in j.items()}, "hidden": sorted(hid), "measured": m}
        cap = Image.new("RGB", (big.width, 74), (20, 20, 20))
        cd = ImageDraw.Draw(cap)
        cd.text((4, 2), nm, fill=(255, 255, 255))
        cd.text((4, 16), f"lean {m['lean_deg']}  shoulders {m['shoulder_tilt_deg']} / hips {m['hip_tilt_deg']}  contrapposto {m['contrapposto']}", fill=(200, 200, 200))
        cd.text((4, 30), f"far arm {m['upper_arm_far']}+{m['forearm_far']}  near arm {m['upper_arm_near']}+{m['forearm_near']}  legs {m['thigh_near']}+{m['shin_near']}", fill=(200, 200, 200))
        cd.text((4, 44), f"feet stagger {m['feet_stagger_px']}px spread {m['feet_spread_px']}px  elbow flare n {m['elbow_flare_near_px']} f {m['elbow_flare_far_px']}", fill=(200, 200, 200))
        cd.text((4, 58), f"weapon parallel to {m['weapon_parallel_to']} ({m['weapon_vs_that_line_deg']} deg)", fill=(255, 120, 120))
        t = Image.new("RGB", (big.width, big.height + 74), (20, 20, 20))
        t.paste(big, (0, 0)); t.paste(cap, (0, big.height))
        tiles.append(t)
    W = sum(t.width for t in tiles) + 12 * len(tiles)
    H = max(t.height for t in tiles) + 16 * (len(RULES) + 1)
    sheet = Image.new("RGB", (W, H), (12, 12, 12))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0)); x += t.width + 12
    d = ImageDraw.Draw(sheet)
    y = max(t.height for t in tiles) + 6
    for r in RULES:
        d.text((6, y), r[:230], fill=(230, 230, 230)); y += 16
    save_png(sheet, ROOT / "fe_battle_joints.png")
    (ROOT / "fe_battle_joints.json").write_text(json.dumps(out, indent=1))
    for nm, v in out["figures"].items():
        print(nm, v["measured"])


if __name__ == "__main__":
    main(sys.argv[1])
