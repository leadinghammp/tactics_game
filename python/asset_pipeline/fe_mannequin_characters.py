#!/usr/bin/env python3
"""fe_mannequin_characters.py - one character for each combat-style template.

Every character has its own body variant, palette, hair, headgear, gear and resting expression, and is painted on the
template mannequin for its style plus the shared clips (idle, walk, template attack, hurt, death).

    python fe_mannequin_characters.py <out_dir>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_mannequin as mq                      # noqa: E402
import fe_mannequin_gear as gear               # noqa: E402,F401
import fe_mannequin_battle as mqb              # noqa: E402
import fe_mannequin_showcase as sc             # noqa: E402
import fe_mannequin_styles as sty              # noqa: E402

P = sc.P

CHARS = [
    dict(key="shade", name="Shade", title="Night Knife", style="stealth",
         palette=P("pale", "black", "teal", "charcoal", "navy", "silver", "steel"), temper="smirk",
         extra=dict(body="slim", headgear="hood", hair_style="short", leather_legs=True, cape=False),
         note="Slim and quick. Reverse-grip dagger, low prowl, strikes from behind."),
    dict(key="grok", name="Grok", title="Hammer of the Pass", style="brute",
         palette=P("tan", "red", "brown", "maroon", "maroon", "bronze", "iron"), temper="grumpy",
         extra=dict(body="brute", headgear="horned", hair_style="bald", leather_legs=True, cape=False),
         note="Exaggerated frame, two-hand warhammer. Bare arms and a cloth tunic so the silhouette stays readable."),
    dict(key="wren", name="Wren", title="Bramble Scout", style="kneeling_archery",
         palette=P("fair", "brown", "green", "forest", "forest", "bronze", "bronze"), temper="smirk",
         extra=dict(body="slim", headgear="cap", hair_style="short", leather_legs=True, cape=False),
         note="Kneels to shoot. Feathered cap, forest green, light and low to the ground."),
    dict(key="lucien", name="Lucien", title="Blade of the Court", style="finesse",
         palette=P("fair", "golden", "blue", "crimson", "charcoal", "gold", "silver"), temper="smirk",
         extra=dict(body="tall", headgear="cap", hair_style="short"),
         note="Tall duellist. Long lunge, off-hand raised for balance, crimson cape."),
    dict(key="isaura", name="Isaura", title="Storm Reader", style="caster",
         palette=P("brown", "white", "grey", "navy", "sky", "gold", "silver"), temper="calm",
         extra=dict(body="lanky", headgear="wizard", robe=True, hair_style="long"),
         note="Lanky caster in a long robe. Channels with both hands on the staff."),
    dict(key="aldous", name="Aldous", title="Wall of Greyhaven", style="guardian",
         palette=P("tan", "brown", "blue", "navy", "charcoal", "gold", "steel"), temper="stern",
         extra=dict(body="heavy", headgear="plume", armor=True, hair_style="short"),
         note="Heavy plate behind a round shield. Braces, bashes, stabs over the rim."),
    dict(key="ryu", name="Ryu", title="Open Palm", style="martial",
         palette=P("tan", "black", "brown", "cream", "maroon", "gold", "bronze"), temper="calm",
         extra=dict(body="standard", headgear="band", hair_style="spiky", cape=False),
         note="Unarmed. Headband, cream gi, punches and kicks stand on the rear leg."),
    dict(key="kara", name="Kara", title="Twin Fangs", style="dual_wield",
         palette=P("fair", "red", "amber", "charcoal", "maroon", "bronze", "iron"), temper="grumpy",
         extra=dict(body="lanky", hair_style="spiky"),
         note="Sword in one hand, dagger in the other, spins through the swing. Dark scarf."),
    dict(key="halvard", name="Halvard", title="Pike Captain", style="polearm",
         palette=P("fair", "golden", "blue", "crimson", "charcoal", "gold", "steel"), temper="stern",
         extra=dict(body="tall", headgear="plume", armor=True, hair_style="short"),
         note="Tall armoured captain. Long spear, two hands, thrust and sweep."),
    dict(key="tarn", name="Tarn", title="Javelin Runner", style="thrower",
         palette=P("tan", "darkbrown", "green", "olive", "olive", "bronze", "bronze"), temper="gentle",
         extra=dict(body="stocky", hair_style="short", leather_legs=True, cape=False),
         note="Stocky and fast. The javelin leaves the hand on release and flies on."),
]


def spec_for(ch):
    st = sty.STYLES[ch["style"]]
    sp = sc.spec_of((ch["key"], ch["name"], ch["palette"], ch["extra"]))
    sp.update(weapon=st["weapon"], offhand=st.get("offhand"), two_hand=st.get("two_hand", False), temper=ch["temper"])
    if st.get("shield"):
        sp["shield"] = True
    return sp


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    sc.ensure_bodies({c["extra"]["body"] for c in CHARS} | {"standard"})
    sty.build_all()
    roster, data, style_gifs = [], [], []
    for ch in CHARS:
        sp = spec_for(ch)
        st = sty.STYLES[ch["style"]]
        n = len(st["frames"])
        style = mq.paint_clip(sp, sty.clip_name(ch["style"]), n, exprs=[f["expr"] for f in st["frames"]])
        idle = mq.paint_clip(sp, "idle", 10, exprs=[None, None, None, None, None, "blink", None, None, None, None])
        walk = mq.paint_clip(sp, "walk", 10)
        bs = mqb.battle_set(sp)
        t = mq.tempo(sp)
        rows = [(f"{ch['name']} - {ch['title']}   [{st['label']}]   body: {sp['body']}   idle", idle, 3),
                ("walk", walk, 3), (f"style: {ch['style']}", style, 3), ("template attack", bs["attack"], 3),
                ("hurt", bs["hurt"], 3), ("death", bs["death"], 3)]
        mqb.rows_sheet(rows, out / f"char_{ch['key']}.png")
        mqb.timeline_gif([(style, int(st["ms"] * t), 4), (idle, int(100 * t), 4), (bs["attack"], int(70 * t), 4)], out / f"char_{ch['key']}.gif")
        roster.append((ch, idle[0], style))
        style_gifs.append((style, int(st["ms"] * t), 3))
        data.append(dict(key=ch["key"], name=ch["name"], title=ch["title"], style=ch["style"], body=sp["body"], weapon=sp.get("weapon"),
                         offhand=sp.get("offhand"), shield=bool(sp.get("shield")), headgear=sp.get("headgear"), hair=sp.get("hair_style"),
                         palette=ch["palette"], temper=ch["temper"], tempo=t, style_frames=n, note=ch["note"]))
    (out / "characters.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    # roster: standing portrait of each, with the style's key strike beside it
    rows = [(f"{ch['name']} - {ch['title']}   ({ch['style']})", [idle0] + style, 3) for ch, idle0, style in roster]
    mqb.rows_sheet(rows, out / "characters_roster.png")
    mqb.timeline_gif(style_gifs[:5], out / "characters_styles_a.gif")
    mqb.timeline_gif(style_gifs[5:], out / "characters_styles_b.gif")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "characters")
    print("characters built")
