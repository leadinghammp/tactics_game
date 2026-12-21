#!/usr/bin/env python3
"""fe_darius_sheet.py - battle spritesheet for Darius Okoro, heavy knight (portrait: final6/m_darius).

Built from his portrait: deep skin, short black hair, brown eyes, steel plate, royal blue cape, sword and shield on the heavy body.
The poses reuse the Ilsa timing structure (Normal / Critical / Dodge + Idle, Hurt, Death) but are re-authored for weight: shorter lunges,
slower frames, a longer hold on the strike, and a dodge that is a short backstep behind the shield.

    python fe_darius_sheet.py <out_dir>
"""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_ilsa_sheet as il                     # noqa: E402
import fe_mannequin as mq                      # noqa: E402
import fe_mannequin_gear as gear               # noqa: E402
import fe_mannequin_battle as mqb              # noqa: E402
import fe_mannequin_showcase as sc             # noqa: E402
import fe_mannequin_styles as sty              # noqa: E402

DARIUS = dict(key="darius", name="Darius Okoro", title="Heavy Knight", temper="calm",
              palette=sc.P("deep", "darkbrown", "brown", "navy", "charcoal", "silver", "iron"),
              extra=dict(body="heavy", weapon="sword", armor=True, hair_style="short", shield=True))


def heavy(frames, lunge=0.7):
    """Weight: shorten every lunge/hop shift, keep poses grounded (plant) except the crit leap, which becomes a heavy stride."""
    out = copy.deepcopy(frames)
    for f in out:
        sx, sy = f["shift"]
        f["shift"] = (int(round(sx * lunge)), int(round(sy * lunge)))
    return out


NORMAL = heavy(il.NORMAL)
CRIT = heavy(il.CRIT, 0.6)
for f in CRIT:
    f["plant"] = True
DODGE = heavy(il.DODGE, 0.6)
for f in DODGE:
    f["plant"] = True

STYLES = {
    "darius_normal": dict(label="Normal attack", weapon="sword", ms=85, frames=NORMAL),
    "darius_crit": dict(label="Critical", weapon="sword", ms=85, frames=CRIT),
    "darius_dodge": dict(label="Dodge", weapon="sword", ms=95, frames=DODGE),
}
FX = {"darius_normal": il.NORMAL_FX, "darius_crit": il.CRIT_FX, "darius_dodge": il.DODGE_FX}


def fx_hook(px, L, ctx, spec):
    cl = ctx["clip"]
    if not cl.startswith("style_darius") or "_hand" not in ctx or ctx["_hand"] is None:
        return px
    arcs = FX.get(cl[len("style_"):])
    a = arcs[ctx["idx"]] if arcs else None
    if not a:
        return px
    r0, a0, a1, wd, dx, dy = a
    hx, hy = ctx["_hand"]
    cx, cy = hx + dx, hy + dy
    t0, t1 = math.radians(a0), math.radians(a1)
    for yy in range(int(cy - r0 - wd - 2), int(cy + r0 + wd + 3)):
        for xx in range(int(cx - r0 - wd - 2), int(cx + r0 + wd + 3)):
            r = math.hypot(xx - cx, yy - cy)
            th = math.atan2(yy - cy, xx - cx)
            while th < t0 - math.pi:
                th += 2 * math.pi
            while th > t0 + math.pi:
                th -= 2 * math.pi
            t = (th - t0) / (t1 - t0)
            if not 0.0 <= t <= 1.0:
                continue
            w = wd * math.sin(math.pi * t) ** 0.8
            off = r - r0
            if -0.55 * w <= off <= 0.45 * w and w >= 0.6 and (xx, yy) not in px:
                px[(xx, yy)] = ("W", 3 if abs(off) < 0.35 * w else 2)
    return px


def install():
    for name, st in STYLES.items():
        sty.STYLES[name] = st
    sty.register()
    if fx_hook not in gear.HOOKS:
        gear.HOOKS.append(fx_hook)


def build(out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    install()
    sc.ensure_bodies({"heavy"})
    for nm in STYLES:
        sty.build_style("heavy", nm)
    sp = sc.spec_of((DARIUS["key"], DARIUS["name"], DARIUS["palette"], DARIUS["extra"]))
    sp.update(weapon="sword", temper=DARIUS["temper"], offhand=None, two_hand=False)
    sets = mqb.battle_set(sp)
    rows = [("Idle", sets["idle"], 110),
            ("Normal attack", il.clip_frames(sp, "darius_normal"), 85),
            ("Critical", il.clip_frames(sp, "darius_crit"), 85),
            ("Dodge", il.clip_frames(sp, "darius_dodge"), 95),
            ("Hurt", sets["hurt"], 85),
            ("Death", sets["death"], 95)]
    return sp, rows


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "darius")
    sp, rows = build(out)
    sheet, meta = il.pack(rows, out / "darius_spritesheet.png", out / "darius_spritesheet.json")
    il.preview(rows, out / "darius_sheet_preview_3x.png")
    t = mq.tempo(sp)
    mqb.timeline_gif([(fr, int(ms * t), 4) for _, fr, ms in rows[:5]], out / "darius_battle.gif")
    print("cell", meta["cell"], "strays", sum(il.count_strays(fr) for _, fr, _ in rows))
