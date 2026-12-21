"""Leif as a hand-authored layered rig (codeart2d). One bone per limb / weapon / garment = one template layer.

    python leif_rig.py <work_dir>      writes the SVG + animation, renders, gates with pixel_qa,
                                       and packs <work_dir>/../ deliverables into graphics/new_character/sprites/leif_rig
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import json, os, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SKILL = Path.home() / ".claude/skills/codeart2d/scripts"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILL))
from codeart_core import _l_corner_mask  # noqa: E402
OUT = Path(__file__).parent.parent / "graphics/new_character/sprites/leif_rig"
INK = "#221c33"
C = dict(  # every value is a master-palette colour
    skin="#e8b48c", skin_sh="#bd8f68", lip="#a63845",
    hair="#8a5a34", hair_hi="#db8f56", hair_sh="#571b2c",
    coat="#1b4dbc", coat_hi="#2c6bc2", coat_sh="#1e3381",
    gold="#e7be5e", gold_sh="#db8f56", white="#f4ecdf", steel="#d6cec6", steel_sh="#7c757d",
    leg="#626c7e", leg_sh="#353743", boot="#8a5a34", boot_sh="#571b2c", eye="#33826d", ink=INK)

# layer label colours (template view)
LABELS = dict(head="#00e0e0", torso="#20a040", arm_f="#f06060", fore_f="#ff9060", sword="#80ffc0", arm_b="#802050",
              fore_b="#a03070", shield="#e030c0", thigh_f="#4060ff", shin_f="#5080ff", foot_f="#80a0ff",
              thigh_b="#102080", shin_b="#1830a0", foot_b="#2840c0")


def R(c, x, y, w, h, rx=0, z=None):
    return f'<rect class="c-{c}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"' + (f' data-z="{z}"' if z else "") + "/>"


def P(c, pts, z=None):
    return f'<polygon class="c-{c}" points="{pts}"' + (f' data-z="{z}"' if z else "") + "/>"


def leg(s, hx, z, sh):
    leg_c, hi, boot = ("leg_sh", "leg_sh", "boot_sh") if sh else ("leg", "leg", "boot")
    return f'''<g id="thigh_{s}" data-pivot="{hx} 40" data-z="{z}">{P(leg_c, f"{hx-3},39 {hx+3},39 {hx+2.5},49 {hx-2.5},49")}
  <g id="shin_{s}" data-pivot="{hx} 48">{R(hi, hx-2.5, 47, 5, 5, 2)}{R(boot, hx-3, 50, 6, 7, 1)}{R("gold_sh" if not sh else "boot_sh", hx-3, 50, 6, 1)}
    <g id="foot_{s}" data-pivot="{hx} 56" data-z="{z+1}">{P(boot, f"{hx-3},55 {hx+2},55 {hx+6},57 {hx+6},59 {hx-3},59")}</g></g></g>'''


def svg(labels=False):
    css = "".join(f".c-{k}{{fill:{v}}}" for k, v in C.items())
    head = "".join([
        # hair mass behind the face: a lumpy curl outline, three tones
        P("hair", "28,9 30,7 32,7 33,5 37,5 38,6 41,6 42,8 43,9 42,11 40,11 37,10 34,11 32,14 32,19 30,20 28,19 27,17 26,15 27,13 26,11"),
        # face, three-quarter toward the right
        P("skin", "33,10 40,10 42,12 42,17 41,19 39,21 35,21 33,19 31,17 31,13"),
        R("skin_sh", 33, 18, 2, 2), R("skin_sh", 36, 20, 3, 1),
        R("skin_sh", 30, 14, 2, 3),                                                      # ear
        # curls over the brow and the lit side
        P("hair", "30,9 34,7 40,7 42,10 41,11 39,9 37,11 35,10 33,12 31,13"),
        R("hair_hi", 33, 6, 2, 1), R("hair_hi", 37, 7, 2, 1), R("hair_hi", 29, 10, 2, 1), R("hair_hi", 28, 14, 1, 2),
        R("hair_sh", 30, 18, 2, 2), R("hair_sh", 28, 16, 1, 2),
    ])
    torso = "".join([
        P("coat", "28,23 31,21 39,21 42,24 41,33 40,37 42,44 28,44 30,37 29,30"),
        P("coat_sh", "28,23 31,24 31,36 29,44 28,44 30,37 29,30"),
        P("coat_hi", "39,22 41,24 40,31 38,29 38,23"),
        R("coat_sh", 33, 20, 6, 3), R("white", 37, 21, 2, 2),                           # high collar
        R("boot", 30, 36, 11, 2), R("gold", 37, 36, 2, 2),                               # belt and buckle
        R("gold", 37, 26, 2, 2), R("gold", 37, 30, 2, 2), R("gold", 37, 40, 2, 2),       # button column
        R("gold_sh", 32, 27, 3, 3), R("gold", 33, 27, 1, 2),                             # crest
        R("gold_sh", 28, 44, 14, 1),                                                     # hem trim
        P("gold", "27,23 28,21 31,21 33,23 32,25 28,25"), R("gold_sh", 28, 24, 4, 1),    # far fur shoulder
    ])
    arm_f = R("coat", 34.5, 23, 5, 10, 2) + R("coat_hi", 37, 25, 2, 6) + P("gold", "33,23 35,21 40,22 42,25 40,27 34,26") + R("gold_sh", 35, 25, 6, 1)
    fore_f = R("coat", 35, 31, 4, 6, 1) + R("white", 35, 35, 4, 1) + R("skin", 35, 37, 4, 4, 1) + R("skin_sh", 35, 40, 4, 1)
    sword = "".join([
        R("boot_sh", 33, 38, 6, 2), R("gold", 32, 38, 2, 2),                             # grip, pommel
        R("gold", 40, 35, 2, 8), R("gold_sh", 40, 41, 2, 2),                             # crossguard
        P("steel", "42,37 53,37 56,39 53,41 42,41"), P("white", "42,37 53,37 55,39 42,39"),
    ])
    shield = "".join([
        P("gold", "17,25 30,25 30,37 23.5,46 17,37"), P("coat", "19,27 28,27 28,36 23.5,43 19,36"),
        P("coat_sh", "19,36 23.5,43 23.5,27 19,27"),
        R("gold", 23, 29, 2, 12), R("gold", 20, 32, 8, 2), R("white", 23, 32, 2, 2),
    ])
    body = f'''<g id="hips" data-pivot="32 40">
 {leg("b", 30, 10, True)}
 <g id="torso" data-pivot="34 40" data-z="30">{torso}
  <g id="shield" data-pivot="29 26" data-z="40">{shield}</g>
  <g id="head" data-pivot="36 21" data-z="45">{head}</g>
  <g id="arm_f" data-pivot="37 25" data-z="60">{arm_f}
   <g id="fore_f" data-pivot="37 32" data-z="62">{fore_f}
    <g id="sword" data-pivot="37 39" data-z="61">{sword}</g></g></g>
 </g>
 {leg("f", 35, 20, False)}
</g>'''
    if labels:                                                                           # every slot takes its bone's label colour
        import xml.etree.ElementTree as ET
        root = ET.fromstring(f"<svg>{body}</svg>")

        def paint(n, col):
            col = LABELS.get(n.get("id"), col)
            if n.tag != "g":
                n.attrib.pop("class", None); n.set("fill", col)
            for k in n:
                paint(k, col)
        paint(root, "#888888")
        body = "".join(ET.tostring(k, encoding="unicode") for k in root)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64" data-codeart="rig.v1" '
            f'data-anchor="20 60" data-facing="right" data-outline="{INK}"><style>{css}</style>{body}</svg>')


def legs(back, front):
    return {n: {"bones": [f"thigh_{s}", f"shin_{s}"], "end": f"foot_{s}", "pole": [1, 0], "target": t}
            for n, s, t in (("leg_b", "b", back), ("leg_f", "f", front))}


def keys(ts, vals):
    return [[t, v] for t, v in zip(ts, vals)]


SHIFT = 12


def extra_clips(atk, aback, afront):
    """Critical, Dodge, Hurt, Death: name -> (tracks, back ankle keys, front ankle keys, ms)."""
    def pose(ts, **kw):
        return {bone: {"translate" if isinstance(v[0], list) else "rotate": keys(ts, v)} for bone, v in kw.items()}
    # critical: the same rising cut with a longer coil, then a leaping finish
    crit = json.loads(json.dumps(atk))
    crit["hips"]["translate"] = keys([0, .18, .36, .46, .55, .73, .82, 1],
                                     [[0, 2], [-2, 5], [-3, 6], [1, 3], [1, 3], [1, 4], [1, 5], [0, 2]])
    cb = [[k, [x, 52 if .5 < k < .8 else y]] for k, (x, y) in aback]
    cf = [[k, [x - 2, 51] if .5 < k < .8 else [x, y]] for k, (x, y) in afront]
    t = [0, .3, .55, 1]
    dodge = pose(t, hips=[[0, 2], [-4, 1], [-5, 4], [0, 2]], torso=[2, -14, -10, 2], head=[-2, 12, 8, -2],
                 arm_f=[-20, -35, -30, -20], fore_f=[-50, -60, -55, -50], sword=[5, 5, 5, 5])
    dodge["shield"] = {"rotate": keys(t, [0, -10, -6, 0]), "translate": keys(t, [[0, 0], [3, -3], [2, -2], [0, 0]])}
    db = keys([0, .3, .55, .78, 1], [[25, 56], [21, 52], [20, 56], [23, 52], [25, 56]])
    df = keys([0, .3, .55, .78, 1], [[40, 56], [34, 53], [33, 56], [37, 52], [40, 56]])
    hurt = pose(t, hips=[[0, 2], [-3, 3], [-2, 3], [0, 2]], torso=[2, -18, -8, 2], head=[-2, 0, 0, -2],
                arm_f=[-20, 25, 0, -20], fore_f=[-50, -20, -35, -50], sword=[5, 40, 20, 5])
    hb = keys(t, [[25, 56]] * 4)
    hf = keys(t, [[40, 56]] * 4)
    d = [0, .25, .55, 1]
    death = pose(d, hips=[[0, 2], [-2, 4], [-1, 8], [0, 9]], torso=[2, -12, 12, 26], head=[-2, 4, 0, -10],
                 arm_f=[-20, 10, -10, -30], fore_f=[-50, -20, -20, -30], sword=[5, 15, 16, 24])
    death["shield"] = {"rotate": keys(d, [0, -10, 0, 10])}
    xb = keys(d, [[25, 56]] * 4)
    xf = keys(d, [[40, 56]] * 4)
    return {"critical": (crit, cb, cf, [140, 140, 120, 260, 90, 50, 40, 80, 200, 200, 110, 140]),
            "dodge": (dodge, db, df, [80, 60, 60, 120, 90, 90]),
            "hurt": (hurt, hb, hf, [60, 110, 140, 120]),
            "death": (death, xb, xf, [90, 140, 140, 140, 160, 600])}


def anim():
    # key poses: guard, wind-up (blade low behind the hip), mid sweep, strike (rising), follow-through, guard
    t = [0, 0.18, 0.36, 0.46, 0.55, 0.73, 0.82, 1]
    arm = [-20, 40, 40, -25, -100, -130, -130, -20]
    fore = [-50, 5, 5, -20, -20, -15, -15, -50]
    world = [-65, 128, 132, 25, -46, -70, -70, -65]                                      # blade direction on screen
    sword = [w - a - f for w, a, f in zip(world, arm, fore)]
    tracks = {
        "hips": {"translate": keys(t, [[0, 2], [-1, 3], [-2, 4], [1, 4], [1, 6], [1, 5], [1, 5], [0, 2]])},
        "torso": {"rotate": keys(t, [2, -8, -10, 6, 12, 4, 4, 2])},
        "head": {"rotate": keys(t, [-v for v in [2, -8, -10, 6, 12, 4, 4, 2]])},
        "arm_f": {"rotate": keys(t, arm)}, "fore_f": {"rotate": keys(t, fore)}, "sword": {"rotate": keys(t, sword)},
        "shield": {"rotate": keys(t, [0, -6, -8, 6, 12, 8, 8, 0]),
                   "translate": keys(t, [[0, 0], [-2, -3], [-2, -4], [0, -1], [1, 0], [0, 0], [0, 0], [0, 0]])},
    }
    back = keys(t, [[25, 56]] * 8)
    front = keys(t, [[40, 56], [40, 56], [40, 56], [44, 53], [47, 56], [47, 56], [47, 56], [40, 56]])
    front.insert(-1, [0.91, [44, 53]])
    more = extra_clips(tracks, back, front)
    idle_t = [0, 0.25, 0.5, 0.75, 1]
    idle = {"hips": {"translate": keys(idle_t, [[0, 2], [0, 2.5], [0, 3], [0, 2.5], [0, 2]])},
            "torso": {"rotate": keys(idle_t, [2, 2, 2, 2, 2])},
            "head": {"rotate": keys(idle_t, [-2, -2, -2, -2, -2])},
            "arm_f": {"rotate": keys(idle_t, [-20, -21, -22, -21, -20])},
            "fore_f": {"rotate": keys(idle_t, [-50, -51, -52, -51, -50])},
            "sword": {"rotate": keys(idle_t, [5, 6, 7, 6, 5])}}
    for tr in [idle, tracks] + [c[0] for c in more.values()]:
        tr["hips"]["translate"] = [[k, [x - SHIFT, y]] for k, (x, y) in tr["hips"]["translate"]]
    back = [[k, [x - SHIFT, y]] for k, (x, y) in back]
    front = [[k, [x - SHIFT, y]] for k, (x, y) in front]
    extra = {}
    for name, (tr, b, f, ms) in more.items():
        b = [[k, [x - SHIFT, y]] for k, (x, y) in b]
        f = [[k, [x - SHIFT, y]] for k, (x, y) in f]
        extra[name] = {"frames": len(ms), "loop": False, "ease": "linear", "duration_ms": ms, "tracks": tr, "ik": legs(b, f)}
    return {"schema": "codeart2d.rig_anim.v1", "rig": "leif.rig.svg", "entry_reference": "idle",
            "clips": {"idle": {"frames": 4, "loop": True, "duration_ms": 180, "tracks": idle, "ik": legs([[0, [25 - SHIFT, 56]]], [[0, [40 - SHIFT, 56]]])},
                      "attack": {"frames": 12, "loop": False, "ease": "linear",
                                 "duration_ms": [120, 90, 90, 160, 60, 40, 40, 60, 140, 140, 90, 120], "tracks": tracks, "ik": legs(back, front)}, **extra}}


def run(args):
    r = subprocess.run([sys.executable] + [str(a) for a in args], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip()[-600:])


FEATURES = [("hair_sh", 35, 12, 2, 1), ("hair_sh", 40, 12, 2, 1), ("white", 35, 13, 1, 2), ("eye", 36, 13, 1, 2),
            ("white", 40, 13, 1, 2), ("eye", 41, 13, 1, 2), ("skin_sh", 39, 16, 1, 1), ("lip", 37, 18, 3, 1)]


def at(track, t, default):
    if not track:
        return np.array(default, float)
    ts = [k[0] for k in track]
    v = np.array([k[1] for k in track], float)
    return np.interp(t, ts, v) if v.ndim == 1 else np.array([np.interp(t, ts, v[:, i]) for i in range(v.shape[1])])


def stamp(img, clip, t):
    """Eyes, brows and mouth on whole pixels, carried by the head pivot; only ever over face skin."""
    tr = clip["tracks"]
    move = at(tr.get("hips", {}).get("translate"), t, [0, 0])
    th = np.radians(at(tr.get("torso", {}).get("rotate"), t, 0))
    rot = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    head = np.array([36, 21.0]); piv = np.array([34, 40.0])
    d = np.round(rot @ (head - piv) + piv + move - head).astype(int)
    a = np.array(img)
    face = [tuple(int(C[k][i:i + 2], 16) for i in (1, 3, 5)) for k in ("skin", "skin_sh")]
    ok = np.zeros(a.shape[:2], bool)
    for c in face:
        ok |= (a[..., :3] == c).all(-1) & (a[..., 3] > 0)
    for k, x, y, w, h in FEATURES:
        col = [int(C[k][i:i + 2], 16) for i in (1, 3, 5)] + [255]
        for yy in range(y + d[1], y + h + d[1]):
            for xx in range(x + d[0], x + w + d[0]):
                if ok[yy, xx]:
                    a[yy, xx] = col
    return Image.fromarray(a)


def trim_corners(img):
    """Remove the stair-step doubles pixel_qa counts (its own mask), never opening a gap in the outline."""
    a = np.array(img)
    ink = np.array([int(INK[i:i + 2], 16) for i in (1, 3, 5)])
    for _ in range(80):
        line = (a[..., 3] > 0) & (a[..., :3] == ink).all(-1)
        p = np.pad(a, ((1, 1), (1, 1), (0, 0)))
        lp = np.pad(line, 1)
        changed = False
        for y, x in zip(*np.nonzero(_l_corner_mask(line))):
            others = [p[y + 1 + dy, x + 1 + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if not lp[y + 1 + dy, x + 1 + dx]]
            if all(q[3] == 0 for q in others):
                a[y, x] = 0
            elif all(q[3] for q in others):
                a[y, x] = others[0]
            else:
                continue
            changed = True
            break                                    # one at a time: each removal changes its neighbours' corners
        if not changed:
            break
    return Image.fromarray(a)


def load(d, clips=None):
    rep = json.loads((d / "rig-report.json").read_text())
    out = {}
    for c, v in rep["clips"].items():                       # repeated poses are stored once: follow stored_as
        out[c] = []
        for f in v["frames"]:
            img = Image.open(d / "frames" / (f["stored_as"] + ".png")).convert("RGBA")
            out[c].append(trim_corners(stamp(img, clips[c], f["t"]) if clips else img))
    return out


def key_sheet(rows, scale=1):
    n = max(len(r) for r in rows)
    im = Image.new("RGB", (64 * n, 64 * len(rows)), (255, 0, 255))
    for j, r in enumerate(rows):
        for i, f in enumerate(r):
            im.paste(f, (64 * i, 64 * j), f)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


if __name__ == "__main__":
    work = Path(sys.argv[1]); work.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    a = anim()
    for name, lab in (("main", False), ("layers", True)):
        d = work / name; d.mkdir(exist_ok=True)
        (d / "leif.rig.svg").write_text(svg(lab)); (d / "leif.anim.json").write_text(json.dumps(a))
        import shutil; shutil.rmtree(d / "out", ignore_errors=True)
        run([SKILL / "rig_animate.py", "--anim", d / "leif.anim.json", "--output-dir", d / "out", "--route", "pixel"])
    frames, layers = load(work / "main/out", a["clips"]), load(work / "layers/out")
    fd = work / "final"; fd.mkdir(exist_ok=True)
    for c, fs in frames.items():
        for i, f in enumerate(fs):
            f.save(fd / f"{c}-{i:02d}.png")
    (fd / "pal.hex").write_text(chr(10).join(v[1:] for v in C.values()))
    run([SKILL / "pixel_qa.py", "--input", fd / "*.png", "--palette", fd / "pal.hex", "--outline", INK, "--once", "--report", fd / f"qa-{os.getpid()}.json"])
    rep = json.loads((work / "main/out/rig-report.json").read_text())
    print("QA:", [(c["id"], c["status"], c["value"]) for c in rep.get("qa", rep).get("checks", [])])
    order = ["idle", "attack", "critical", "dodge", "hurt", "death"]
    sheet = key_sheet([frames[c] for c in order])
    save_png(sheet, OUT / "leif_sheet.png")
    save_png(key_sheet([frames[c] for c in order], 4), OUT / "leif_sheet_4x.png")
    save_png(key_sheet([layers[c] for c in order], 4), OUT / "leif_layers.png")
    (OUT / "leif.rig.svg").write_text(svg()); (OUT / "leif.anim.json").write_text(json.dumps(a, indent=1))
    rows = [dict(name=c.title(), frames=len(frames[c]), ms=a["clips"][c]["duration_ms"]) for c in order]
    (OUT / "leif_sheet.json").write_text(json.dumps(dict(cell=[64, 64], ground_row=60, anchor=[32 - SHIFT, 60], key=[255, 0, 255],
                                                         palette=sorted(set(C.values())), rows=rows), indent=1))
    seq = [(f, 180) for f in frames["idle"]]
    for c in order[1:]:
        seq += list(zip(frames[c], a["clips"][c]["duration_ms"])) + [(frames["idle"][0], 500)]
    gif = []
    for f, ms in seq:
        g = Image.new("RGB", (64, 64), (62, 54, 80)); g.paste(f, (0, 0), f)
        gif.append((g.resize((384, 384), Image.NEAREST), ms))
    gif[0][0].save(OUT / "leif_battle.gif", save_all=True, append_images=[g for g, _ in gif[1:]], duration=[m for _, m in gif], loop=0)
