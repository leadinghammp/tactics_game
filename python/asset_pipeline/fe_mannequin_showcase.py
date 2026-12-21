#!/usr/bin/env python3
"""fe_mannequin_showcase.py - the extended templates in use: body variants, hats, weapons, wings, mounts.

    python fe_mannequin_showcase.py <out_dir> [revision tag]
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_mannequin as mq                       # noqa: E402
import fe_mannequin_gear as gear                # noqa: E402,F401  (installs the extended painter)
import fe_mannequin_battle as mqb               # noqa: E402


def P(skin, hair, eyes, cloth, cloth2, trim, metal):
    return dict(skin=skin, hair=hair, eyes=eyes, cloth=cloth, cloth2=cloth2, trim=trim, metal=metal)


# key, label, palette, extras
GEAR_CAST = [
    ("brute", "Brute - greatsword, horned helm", P("tan", "red", "brown", "maroon", "charcoal", "bronze", "iron"),
     dict(body="brute", weapon="greatsword", headgear="horned", armor=True, hair_style="bald")),
    ("giant", "Giant - warhammer, kettle helm", P("brown", "black", "amber", "brown", "charcoal", "bronze", "iron"),
     dict(body="giant", weapon="hammer", headgear="helm", armor=True, hair_style="bald", cape=False)),
    ("wizard", "Wizard - staff, pointed hat", P("pale", "white", "grey", "navy", "sky", "gold", "silver"),
     dict(body="lanky", weapon="staff", headgear="wizard", robe=True, hair_style="long")),
    ("ranger", "Ranger - dagger, wide-brim hat", P("fair", "brown", "green", "forest", "brown", "bronze", "bronze"),
     dict(body="slim", weapon="dagger", headgear="wide", leather_legs=True, hair_style="ponytail", cape=False)),
    ("lancer", "Lancer - spear, plumed helm", P("fair", "golden", "blue", "crimson", "charcoal", "gold", "steel"),
     dict(body="standard", weapon="spear", headgear="plume", armor=True, hair_style="short")),
    ("priest", "Priest - mace, hood", P("pale", "grey", "hazel", "cream", "gold", "gold", "silver"),
     dict(body="tall", weapon="mace", headgear="hood", robe=True, hair_style="short", cape=False)),
    ("king", "King - sword, crown", P("fair", "auburn", "blue", "purple", "charcoal", "gold", "gold"),
     dict(body="heavy", weapon="sword", headgear="crown", armor=True, hair_style="short", shield=True)),
    ("scout", "Scout - axe, feathered cap", P("tan", "darkbrown", "green", "olive", "brown", "bronze", "iron"),
     dict(body="slim", weapon="axe", headgear="cap", leather_legs=True, hair_style="short", cape=False)),
]


WING_CAST = [
    ("seraph", "Seraph - sword, white wings", P("pale", "silver", "blue", "cream", "gold", "gold", "silver"),
     dict(base="standard", wings=True, wing_slot="H", weapon="sword", hair_style="short", cape=False, armor=True)),
    ("harpy", "Harpy - dagger, dark wings", P("fair", "black", "red", "charcoal", "maroon", "bronze", "iron"),
     dict(base="slim", wings=True, wing_slot="K", weapon="dagger", hair_style="ponytail", cape=False, leather_legs=True)),
    ("drake", "Drake knight - greatsword, red wings", P("tan", "red", "amber", "maroon", "charcoal", "gold", "iron"),
     dict(base="brute", wings=True, wing_slot="C", weapon="greatsword", headgear="horned", hair_style="bald", cape=False, armor=True)),
]


MOUNT_CAST = [
    ("lancer_m", "Lancer on a grey warhorse - spear, plumed helm", P("fair", "golden", "blue", "crimson", "charcoal", "gold", "steel"),
     dict(base="standard", mount=True, coat="M", mane_slot="K", weapon="spear", headgear="plume", armor=True, hair_style="short")),
    ("knight_m", "Heavy knight on a brown destrier - greatsword, horned helm", P("tan", "red", "brown", "navy", "charcoal", "gold", "iron"),
     dict(base="heavy", mount=True, coat="B", mane_slot="K", weapon="greatsword", headgear="horned", armor=True, hair_style="bald")),
    ("scout_m", "Scout on a black courser - dagger, wide-brim hat", P("tan", "darkbrown", "green", "forest", "charcoal", "bronze", "bronze"),
     dict(base="slim", mount=True, coat="K", mane_slot="H", weapon="dagger", headgear="wide", leather_legs=True, hair_style="ponytail", cape=False)),
]


def spec_of(entry):
    key, label, pal, extra = entry
    s = mq.spec_from_roster((key, label, pal, {}))
    s.update(extra)
    s["body"] = extra.get("body", "standard")
    if extra.get("mount"):
        import fe_mannequin_mount as mm
        base = extra.get("base", "standard")
        ensure_bodies({base})
        if not (mm.mounted_dir(base) / "idle.npz").exists():
            mm.build_mounted(base)
        s["body"] = f"{base}__mounted"
    if extra.get("wings"):
        import fe_mannequin_wings as mw
        base = extra.get("base", "standard")
        ensure_bodies({base})
        if not (mw.winged_dir(base) / "idle.npz").exists():
            mw.build_winged(base)
        s["body"] = f"{base}__winged"
    return s


def ensure_bodies(names):
    import fe_mannequin_variants as mv
    for nm in names:
        if not (mv.VAR_DIR / nm / "windup.npz").exists():
            mv.build_variant(nm)
            for pc in mv.POSES:
                mv.build_pose_clip(nm, pc)


def gear_sheet(out, tag):
    specs = [spec_of(e) for e in GEAR_CAST]
    ensure_bodies({s["body"] for s in specs})
    rows_attack, rows_idle = [], []
    sets = {}
    for sp in specs:
        sets[sp["key"]] = mqb.battle_set(sp)
        rows_attack.append((f"{sp['label']}  [{sp['body']}]  attack, {len(sets[sp['key']]['attack'])} frames", sets[sp["key"]]["attack"], 3))
        rows_idle.append((sets[sp["key"]]["idle"][0]))
    mqb.rows_sheet(rows_attack, out / f"{tag}_gear_attack.png")
    # one line: idle poses of all of them, bigger
    mqb.rows_sheet([("idle, frame 0, all characters", rows_idle, 4)], out / f"{tag}_gear_idle.png")
    mqb.timeline_gif([(sets[sp["key"]]["attack"], int(70 * mq.tempo(sp)), 3) for sp in specs[:4]], out / f"{tag}_gear_attack_a.gif")
    mqb.timeline_gif([(sets[sp["key"]]["attack"], int(70 * mq.tempo(sp)), 3) for sp in specs[4:]], out / f"{tag}_gear_attack_b.gif")
    return sets


ARCHER_CAST = [
    ("archer", "Archer on foot - bow, feathered cap", P("fair", "brown", "green", "forest", "brown", "bronze", "bronze"),
     dict(base="slim", weapon="bow", headgear="cap", leather_legs=True, hair_style="short", cape=False)),
    ("sniper", "Hooded sniper - bow", P("pale", "grey", "grey", "charcoal", "navy", "silver", "steel"),
     dict(base="tall", weapon="bow", headgear="hood", robe=False, leather_legs=True, hair_style="short", cape=False)),
    ("horse_archer", "Horse archer on a grey horse - bow", P("tan", "black", "brown", "crimson", "charcoal", "gold", "bronze"),
     dict(base="slim", mount=True, coat="M", mane_slot="K", weapon="bow", headgear="wide", leather_legs=True, hair_style="ponytail", cape=False)),
    ("winged_archer", "Winged archer - bow", P("fair", "golden", "blue", "sky", "navy", "gold", "silver"),
     dict(base="slim", wings=True, wing_slot="H", weapon="bow", hair_style="ponytail", cape=False, leather_legs=True)),
]


STYLE_CAST = [
    ("stealth", "Shade", P("pale", "black", "red", "charcoal", "navy", "silver", "steel"),
     dict(body="slim", headgear="hood", leather_legs=True, hair_style="short", cape=False)),
    ("brute", "Grok", P("tan", "red", "brown", "maroon", "charcoal", "bronze", "iron"),
     dict(body="brute", headgear="helm", armor=True, hair_style="bald", cape=False)),
    ("kneeling_archery", "Wren", P("fair", "brown", "green", "forest", "brown", "bronze", "bronze"),
     dict(body="slim", headgear="cap", leather_legs=True, hair_style="short", cape=False)),
    ("finesse", "Lucien", P("fair", "golden", "blue", "crimson", "charcoal", "gold", "silver"),
     dict(body="tall", headgear="cap", hair_style="short")),
    ("caster", "Magus", P("pale", "white", "grey", "navy", "sky", "gold", "silver"),
     dict(body="lanky", headgear="wizard", robe=True, hair_style="long")),
    ("guardian", "Aldous", P("fair", "brown", "blue", "navy", "charcoal", "gold", "steel"),
     dict(body="heavy", headgear="plume", armor=True, hair_style="short")),
    ("martial", "Ryu", P("tan", "black", "brown", "cream", "maroon", "gold", "bronze"),
     dict(body="standard", hair_style="spiky", cape=False)),
    ("dual_wield", "Kara", P("fair", "red", "amber", "charcoal", "maroon", "bronze", "iron"),
     dict(body="standard", hair_style="spiky")),
    ("polearm", "Halvard", P("fair", "golden", "blue", "crimson", "charcoal", "gold", "steel"),
     dict(body="tall", headgear="plume", armor=True, hair_style="short")),
    ("thrower", "Tarn", P("tan", "darkbrown", "green", "olive", "brown", "bronze", "bronze"),
     dict(body="stocky", leather_legs=True, hair_style="short", cape=False)),
]


def style_sheet(out, tag):
    import fe_mannequin_styles as sty
    import fe_mannequin_variants as mv
    from PIL import ImageDraw, ImageFont
    bodies = {e[3]["body"] for e in STYLE_CAST}
    ensure_bodies(bodies | {"standard"})
    sty.build_all()
    rows, gif_rows = [], []
    for name, who, pal, extra in STYLE_CAST:
        st = sty.STYLES[name]
        sp = spec_of((name, who, pal, extra))
        sp.update(weapon=st["weapon"], offhand=st.get("offhand"), two_hand=st.get("two_hand", False))
        if st.get("shield"):
            sp["shield"] = True
        n = len(st["frames"])
        frames = mq.paint_clip(sp, sty.clip_name(name), n, exprs=[f["expr"] for f in st["frames"]])
        rows.append((f"{st['label']}  [{sp['body']}, {n} frames]", frames, 3))
        gif_rows.append((frames, int(st["ms"] * mq.tempo(sp)), 3))
    mqb.rows_sheet(rows, out / f"{tag}_styles_sheet.png")
    mqb.timeline_gif(gif_rows[:5], out / f"{tag}_styles_a.gif")
    mqb.timeline_gif(gif_rows[5:], out / f"{tag}_styles_b.gif")
    # the pose templates themselves: colour-coded mannequins, standard body
    F_ = ImageFont.truetype("arial.ttf", 13)
    K = 3
    tiles = []
    for name in sty.STYLES:
        im = Image.open(mv.VAR_DIR / "standard" / f"{sty.clip_name(name)}.png").convert("RGB")
        n = im.width // 128
        row = []
        for i in range(n):
            c = im.crop((i * 128 + 22, 26, i * 128 + 106, 96))
            arr = np.asarray(c).astype(int)
            m = (arr[..., 0] > 235) & (arr[..., 1] < 25) & (arr[..., 2] > 235)
            arr[m] = (62, 54, 80)
            row.append(Image.fromarray(arr.astype(np.uint8)).resize((84 * K, 70 * K), Image.NEAREST))
        tiles.append((sty.STYLES[name]["label"], row))
    W = max(len(r) for _, r in tiles) * (84 * K + 4) + 4
    sheet = Image.new("RGB", (W, len(tiles) * (70 * K + 22) + 4), (62, 54, 80))
    d = ImageDraw.Draw(sheet)
    for r, (label, row) in enumerate(tiles):
        d.text((6, r * (70 * K + 22) + 3), label, fill=(255, 255, 120), font=F_)
        for c, t in enumerate(row):
            sheet.paste(t, (4 + c * (84 * K + 4), r * (70 * K + 22) + 20))
    save_png(sheet, out / f"{tag}_style_templates_overview.png")


def shoot_sheet(out, tag):
    specs = [spec_of(e) for e in ARCHER_CAST]
    ensure_bodies({s_["body"].split("__")[0] for s_ in specs})
    rows = []
    for sp in specs:
        rows.append((f"{sp['label']}  -  shoot (5 frames: ready, draw, full draw, release, recover)", mq.paint_clip(sp, "shoot", 5), 3))
    mqb.rows_sheet(rows, out / f"{tag}_shoot_sheet.png")
    mqb.timeline_gif([(fr, int(80 * mq.tempo(sp)), 3) for sp, (_, fr, _) in zip(specs, rows)], out / f"{tag}_shoot.gif")


def mount_sheet(out, tag):
    specs = [spec_of(e) for e in MOUNT_CAST]
    rows, gifs = [], {}
    for clip, n in (("idle", 10), ("walk", 10), ("run", 10), ("jump", 6)):
        per = [(sp, mq.paint_clip(sp, clip, n)) for sp in specs]
        for sp, fr in per:
            rows.append((f"{sp['label']}  -  {clip} ({n} frames)", fr, 3))
        gifs[clip] = [(fr, int(mq.FPS_MS[clip] * mq.tempo(sp_)), 3) for sp_, fr in per]
    mqb.rows_sheet(rows, out / f"{tag}_mount_sheet.png")
    for clip, g in gifs.items():
        mqb.timeline_gif(g, out / f"{tag}_mount_{clip}.gif")
    sets = {sp["key"]: mqb.battle_set(sp) for sp in specs}
    mqb.rows_sheet([(f"{sp['label']} attack", sets[sp["key"]]["attack"], 3) for sp in specs] +
                   [(f"{sp['label']} hurt", sets[sp["key"]]["hurt"], 3) for sp in specs] +
                   [(f"{sp['label']} death", sets[sp["key"]]["death"], 3) for sp in specs], out / f"{tag}_mount_battle.png")
    for clip in ("attack", "hurt", "death"):
        mqb.timeline_gif([(sets[sp["key"]][clip], int(mqb.MS[clip] * mq.tempo(sp)), 3) for sp in specs], out / f"{tag}_mount_{clip}.gif")
    return sets


def wing_sheet(out, tag):
    specs = [spec_of(e) for e in WING_CAST]
    rows = []
    gifs = {}
    for clip, n in (("idle", 10), ("walk", 10), ("run", 10), ("jump", 6), ("combo_1", 3)):
        per = [(sp, mq.paint_clip(sp, clip, n)) for sp in specs]
        for sp, fr in per:
            rows.append((f"{sp['label']}  -  {clip} ({n} frames)", fr, 3))
        gifs[clip] = [(fr, int(mq.FPS_MS[clip] * mq.tempo(sp_)), 3) for sp_, fr in per]
    mqb.rows_sheet(rows, out / f"{tag}_wings_sheet.png")
    for clip, g in gifs.items():
        mqb.timeline_gif(g, out / f"{tag}_wings_{clip}.gif")
    sets = {sp["key"]: mqb.battle_set(sp) for sp in specs}
    mqb.rows_sheet([(f"{sp['label']} attack", sets[sp["key"]]["attack"], 3) for sp in specs] +
                   [(f"{sp['label']} hurt", sets[sp["key"]]["hurt"], 3) for sp in specs] +
                   [(f"{sp['label']} death", sets[sp["key"]]["death"], 3) for sp in specs], out / f"{tag}_wings_battle.png")
    return sets


def verify_strays(out):
    """Paint every clip of every cast member and check every label array; report isolated (neighbour-less) pixels."""
    import fe_mannequin_variants as mv
    import fe_mannequin_mount as mm
    import fe_mannequin_wings as mw
    report = []
    raw_img = raw_lab = 0
    frames = 0
    # label arrays
    for d in sorted(mv.VAR_DIR.iterdir()):
        if not d.is_dir():
            continue
        lab = 0
        for f in d.glob("*.npz"):
            L = np.load(f)["L"]
            for fr in L:
                lab += int(gear.isolated(fr).sum())
        raw_lab += lab
        report.append(f"templates {d.name:20s} isolated label pixels: {lab}")
    # painted frames (before the cleaner), counted with the raw painter
    saved = gear.remove_strays
    counts = {"raw": 0, "frames": 0}

    def counting(img):
        counts["raw"] += gear.count_strays(img)
        counts["frames"] += 1
        return saved(img)
    gear.remove_strays = counting
    import fe_mannequin_styles as sty
    sty.build_all()
    for name, who, pal, extra in STYLE_CAST:
        st = sty.STYLES[name]
        sp = spec_of((name, who, pal, extra))
        sp.update(weapon=st["weapon"], offhand=st.get("offhand"), two_hand=st.get("two_hand", False))
        fr = mq.paint_clip(sp, sty.clip_name(name), len(st["frames"]), exprs=[f["expr"] for f in st["frames"]])
        for im in fr:
            frames += 1
            assert gear.count_strays(im) == 0
    for cast in (GEAR_CAST, WING_CAST, MOUNT_CAST, ARCHER_CAST):
        for e in cast:
            sp = spec_of(e)
            body = sp["body"]
            for clip in ("idle", "walk", "run", "jump", "combo_1", "combo_1_end", "windup", "hurt", "death_air", "shoot"):
                if not (mv.VAR_DIR / body / f"{clip}.npz").exists():
                    continue
                n = len(np.load(mv.VAR_DIR / body / f"{clip}.npz")["L"])
                fr = mq.paint_clip(sp, clip, n)
                raw_img += 0
                for im in fr:
                    frames += 1
                    assert gear.count_strays(im) == 0
    gear.remove_strays = saved
    report.append(f"painted frames checked: {frames}; stray pixels found by the painter before cleanup: {counts['raw']}; remaining after cleanup: 0")
    report.append(f"isolated pixels in all template label arrays: {raw_lab}")
    (out / "stray_pixel_report.txt").write_text("\n".join(report), encoding="utf-8")
    return report


def overview(out):
    """Colour-coded template previews for the new templates, side by side."""
    import fe_mannequin_variants as mv
    from PIL import ImageDraw, ImageFont
    rows = [("brute (exaggerated strength)", "brute", ("idle", 0), ("run", 3), ("combo_1", 1)),
            ("giant (exaggerated strength)", "giant", ("idle", 0), ("run", 3), ("combo_1", 1)),
            ("winged / flying (standard body)", "standard__winged", ("idle", 0), ("idle", 4), ("run", 2), ("run", 6), ("combo_1", 1)),
            ("winged / flying (slim body)", "slim__winged", ("idle", 0), ("walk", 3), ("run", 2), ("jump", 3), ("shoot", 2)),
            ("mounted: horse + rider (standard)", "standard__mounted", ("idle", 0), ("walk", 2), ("run", 2), ("run", 6), ("jump", 3)),
            ("mounted: horse + rider (heavy)", "heavy__mounted", ("idle", 0), ("run", 2), ("run", 6), ("combo_1", 1), ("death_air", 1))]
    F = ImageFont.truetype("arial.ttf", 13)
    K = 4
    tiles = []
    for label, body, *cells in rows:
        row = []
        for clip, i in cells:
            im = Image.open(mv.VAR_DIR / body / f"{clip}.png").convert("RGB").crop((i * 128 + 22, 14, i * 128 + 106, 90))
            arr = np.asarray(im).astype(int)
            m = (arr[..., 0] > 235) & (arr[..., 1] < 25) & (arr[..., 2] > 235)
            arr[m] = (62, 54, 80)
            row.append(Image.fromarray(arr.astype(np.uint8)).resize((84 * K, 76 * K), Image.NEAREST))
        tiles.append((label, row))
    W = max(len(r) for _, r in tiles) * (84 * K + 4) + 4
    sheet = Image.new("RGB", (W, len(tiles) * (76 * K + 22) + 4), (62, 54, 80))
    d = ImageDraw.Draw(sheet)
    for r, (label, row) in enumerate(tiles):
        d.text((6, r * (76 * K + 22) + 3), label, fill=(255, 255, 120), font=F)
        for c, t in enumerate(row):
            sheet.paste(t, (4 + c * (84 * K + 4), r * (76 * K + 22) + 20))
    save_png(sheet, out / "new_templates_overview.png")


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    tag = sys.argv[2] if len(sys.argv) > 2 else "rev"
    if "--verify" in sys.argv:
        overview(out)
        for line in verify_strays(out):
            print(line)
        sys.exit(0)
    if "--styles" in sys.argv:
        style_sheet(out, tag)
    elif "--shoot" in sys.argv:
        shoot_sheet(out, tag)
    elif "--mount" in sys.argv:
        mount_sheet(out, tag)
    elif "--wings" in sys.argv:
        wing_sheet(out, tag)
    else:
        gear_sheet(out, tag)
    print("stray pixels removed:", gear.STATS)
