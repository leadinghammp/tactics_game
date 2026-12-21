#!/usr/bin/env python3
"""fe_mannequin_alts.py - an alternate version of each of the ten characters.

An alternate keeps the person (face, hair, skin, name stem) but changes the job: a different weapon, combat style, or a
different rig (flying, mounted). Alternates that keep the parent's body share its pose data (idle, walk, windup, hurt, death
and the template attack) - only their own combat clip differs. Alternates on a new rig (winged or mounted) own every clip.

The sharing is measured, not declared: each clip's label array is compared with the parent's, and the matrix is written out.

    python fe_mannequin_alts.py <out_dir>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_mannequin as mq                      # noqa: E402
import fe_mannequin_gear as gear               # noqa: E402,F401
import fe_mannequin_battle as mqb              # noqa: E402
import fe_mannequin_showcase as sc             # noqa: E402
import fe_mannequin_styles as sty              # noqa: E402
import fe_mannequin_characters as chars        # noqa: E402
import fe_mannequin_variants as mv             # noqa: E402

P = sc.P
BY_KEY = {c["key"]: c for c in chars.CHARS}

# parent, key, name, title, style (None = rig clips only), weapon, palette changes, extra changes, note
ALTS = [
    dict(parent="shade", key="shade_archer", name="Shade", title="Veil Archer", style="kneeling_archery", weapon="bow",
         pal=dict(cloth="forest", cloth2="charcoal"), extra=dict(headgear="hood"),
         note="Same slim thief, now with a bow. Keeps the walk, idle, hurt and death; swaps the prowl for a kneeling shot."),
    dict(parent="grok", key="grok_breaker", name="Grok", title="Blade-Breaker", style="polearm", weapon="greatsword",
         pal=dict(cloth="brown", cloth2="charcoal", metal="steel"), extra=dict(headgear="helm", armor=True),
         note="Same frame, plate and a greatsword instead of the hammer. Swaps the overhead smash for the long thrust and sweep."),
    dict(parent="wren", key="wren_sky", name="Wren", title="Skyscout", style=None, weapon="bow",
         pal=dict(cloth="sky", cloth2="forest"), extra=dict(wings=True, base="slim", wing_slot="H", headgear="cap"),
         note="Wren with feathered wings. Flying idle, walk, run, jump and a hovering shot; no kneeling."),
    dict(parent="lucien", key="lucien_rider", name="Lucien", title="Court Rider", style=None, weapon="sword",
         pal=dict(), extra=dict(mount=True, base="tall", coat="M", mane_slot="H"),
         note="Lucien mounted on a silver-grey charger. Rider and horse clips replace the duelling poses."),
    dict(parent="isaura", key="isaura_blade", name="Isaura", title="Spellblade", style="finesse", weapon="sword",
         pal=dict(cloth="purple", cloth2="navy"), extra=dict(headgear=None),
         note="The caster drops the staff for a rapier. Same robe and body, so idle, walk, hurt, death are shared."),
    dict(parent="aldous", key="aldous_warden", name="Aldous", title="Mace Warden", style="brute", weapon="mace",
         pal=dict(cloth="maroon", cloth2="charcoal"), extra=dict(headgear="helm"),
         note="Drops the shield and swings a mace with the brute smash. Rig clips are shared with Aldous."),
    dict(parent="ryu", key="ryu_pilgrim", name="Ryu", title="Staff Pilgrim", style="polearm", weapon="staff",
         pal=dict(cloth="cream", cloth2="maroon"), extra=dict(headgear=None, hair_style="spiky"),
         note="The monk picks up a long staff and uses the polearm poses. Walk, idle, hurt, death are shared."),
    dict(parent="kara", key="kara_shadow", name="Kara", title="Shadow Fang", style="stealth", weapon="dagger", offhand=None,
         pal=dict(cloth="charcoal", cloth2="maroon"), extra=dict(headgear="hood"),
         note="Kara swaps twin blades for one dagger and the stealth prowl."),
    dict(parent="halvard", key="halvard_lancer", name="Halvard", title="Mounted Lancer", style=None, weapon="spear",
         pal=dict(), extra=dict(mount=True, base="tall", coat="B", mane_slot="K"),
         note="The captain on a brown warhorse. Mount clips replace the footwork poses."),
    dict(parent="tarn", key="tarn_brawler", name="Tarn", title="Pass Brawler", style="martial", weapon=None, offhand=None,
         pal=dict(cloth="olive", cloth2="brown"), extra=dict(headgear="band"),
         note="Stocky, unarmed, headband. Shares the rig clips with Tarn; the javelin throw becomes a punch and kick."),
]


def parent_spec(parent):
    return chars.spec_for(BY_KEY[parent])


def alt_spec(a):
    pc = BY_KEY[a["parent"]]
    pal = {**pc["palette"], **a["pal"]}
    extra = {**pc["extra"], **a["extra"]}
    if extra.get("headgear") is None:
        extra.pop("headgear", None)
    sp = sc.spec_of((a["key"], a["name"], pal, extra))
    st = sty.STYLES.get(a["style"]) if a["style"] else None
    sp.update(temper=pc["temper"], weapon=a["weapon"], offhand=a.get("offhand", st.get("offhand") if st else None),
              two_hand=bool(st.get("two_hand")) if st else False)
    if st and st.get("shield"):
        sp["shield"] = True
    if extra.get("mount") or extra.get("wings"):
        sp["shield"] = False
    return sp


RIG = ["idle", "walk", "windup", "combo_1", "combo_1_end", "hurt", "death_air"]
RIG_EXTRA = ["run", "jump"]          # only the winged and mounted rigs animate these


def kit(body, style):
    """The clips a character actually uses: the shared rig clips, run/jump on flying or mounted rigs, and its own style clip."""
    ks = list(RIG)
    if "__" in body:
        ks += RIG_EXTRA + (["shoot"] if "__winged" in body else [])
    if style:
        ks.append(sty.clip_name(style))
    return ks


def sharing(parent_body, parent_style, alt_body, alt_style):
    """Compare the two kits clip by clip on the stored label arrays: identical = shared, different or new = own."""
    pk, ak = kit(parent_body, parent_style), kit(alt_body, alt_style)
    shared, own, dropped = [], [], []
    for c in ak:
        pf, af = mv.VAR_DIR / parent_body / f"{c}.npz", mv.VAR_DIR / alt_body / f"{c}.npz"
        if c in pk and pf.exists() and af.exists():
            Lp, La = np.load(pf)["L"], np.load(af)["L"]
            (shared if Lp.shape == La.shape and np.array_equal(Lp, La) else own).append(c)
        else:
            own.append(c)
    dropped = [c for c in pk if c not in ak]
    return shared, own, dropped


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    sc.ensure_bodies({c["extra"]["body"] for c in chars.CHARS} | {"standard"})
    sty.build_all()
    data, pairs, gifs = [], [], []
    for a in ALTS:
        pc = BY_KEY[a["parent"]]
        psp, asp = parent_spec(a["parent"]), alt_spec(a)
        shared, own, dropped = sharing(psp["body"], pc["style"], asp["body"], a["style"])
        pst = sty.STYLES[pc["style"]]
        t = mq.tempo(asp)
        rig_alt = "__" in asp["body"]
        idle = mq.paint_clip(asp, "idle", 10, exprs=[None] * 5 + ["blink"] + [None] * 4)
        walk = mq.paint_clip(asp, "walk", 10)
        bs = mqb.battle_set(asp)
        rows = [(f"{a['name']} - {a['title']}   (alt of {pc['title']})   body: {asp['body']}   idle", idle, 3), ("walk", walk, 3)]
        if rig_alt:
            for clip, n in (("run", 10), ("jump", 6)):
                rows.append((clip, mq.paint_clip(asp, clip, n), 3))
        style = None
        if a["style"]:
            st = sty.STYLES[a["style"]]
            style = mq.paint_clip(asp, sty.clip_name(a["style"]), len(st["frames"]), exprs=[f["expr"] for f in st["frames"]])
            rows.append((f"style: {a['style']}", style, 3))
        rows += [("template attack", bs["attack"], 3), ("hurt", bs["hurt"], 3), ("death", bs["death"], 3)]
        mqb.rows_sheet(rows, out / f"alt_{a['key']}.png")
        gl = [(idle, int(100 * t), 4), (bs["attack"], int(70 * t), 4)]
        if style:
            gl.insert(0, (style, int(sty.STYLES[a["style"]]["ms"] * t), 4))
        mqb.timeline_gif(gl, out / f"alt_{a['key']}.gif")
        pidle = mq.paint_clip(psp, "idle", 10)
        pstyle = mq.paint_clip(psp, sty.clip_name(pc["style"]), len(pst["frames"]), exprs=[f["expr"] for f in pst["frames"]])
        pairs.append((f"{pc['name']} - {pc['title']} ({pc['style']})   vs   {a['title']} ({a['style'] or asp['body'].split('__')[-1]})",
                      [pidle[0], pstyle[len(pstyle) // 2], idle[0]] + ([style[len(style) // 2]] if style else [bs["attack"][3]]), 3))
        gifs.append(gl[0])
        data.append(dict(key=a["key"], parent=a["parent"], name=a["name"], title=a["title"], body=asp["body"], parent_body=psp["body"],
                         style=a["style"], parent_style=pc["style"], weapon=asp.get("weapon"), parent_weapon=psp.get("weapon"),
                         shared_clips=shared, own_clips=own, parent_only_clips=dropped,
                         shared_count=len(shared), total_alt_clips=len(shared) + len(own), note=a["note"]))
    (out / "alts.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    mqb.rows_sheet(pairs, out / "alts_roster.png")
    lines = ["ALTERNATE CHARACTERS - which animations are shared with the parent (measured on label arrays)", ""]
    for d in data:
        lines.append(f"{d['key']:15s} parent {d['parent']:8s} body {d['body']}")
        lines.append(f"   shared : {', '.join(d['shared_clips']) or '-'}")
        lines.append(f"   own    : {', '.join(d['own_clips']) or '-'}")
        lines.append(f"   parent-only (alt has no equivalent): {', '.join(d['parent_only_clips']) or '-'}")
    (out / "alts_matrix.txt").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "alts")
    print("alts built")
