"""The vertical slice page: one campaign map with a blue army against a red one (recolour.py), the attack clash, a
battle between two of the cast, the class roster, the army colours and the rules, all from the game's own data.

  python slice.py   -> graphics/vertical_slice/index.html (one self-contained file, no outside requests)

Run classgen.py texture first; a class with no finished sheet falls back to its model-stage sheet.
"""
import base64
import io
import json
import sys
from collections import deque

import numpy as np
from PIL import Image

import class_specs as cs
import common as cm
import recolour as rc

PY = cm.PY
sys.path.insert(0, str(PY))
from campaign import battle, classes, gear, roster, terrain  # noqa: E402
import combat  # noqa: E402
import weapons  # noqa: E402
from class_tree import CLASS_TREE  # noqa: E402

OUT = PY / "graphics" / "vertical_slice"
CLS = cm.OUT / "classes"
RIG = PY / "graphics" / "new_character" / "paint_proto" / "rigby"
PORT = PY / "graphics" / "new_character" / "final6"
MAP = "a1_meadows"
TEAM_RIM = {"blue": (92, 152, 255), "red": (255, 84, 72), "npc": (236, 214, 120)}


def uri(a):
    buf = io.BytesIO()
    (a if isinstance(a, Image.Image) else Image.fromarray(a)).save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def sheet(key):
    final = CLS / key / f"{key}.png"
    folder = CLS / key if final.exists() else CLS / key / "F"
    a = np.array(Image.open(folder / f"{key}.png").convert("RGBA"))
    return a, json.loads((folder / f"{key}.json").read_text()), folder == CLS / key


def rim(a, colour):
    """the game's team rim: one pixel of team colour round the figure's own outline"""
    al = a[..., 3] > 0
    grow = al.copy()
    grow[1:] |= al[:-1]
    grow[:-1] |= al[1:]
    grow[:, 1:] |= al[:, :-1]
    grow[:, :-1] |= al[:, 1:]
    out = a.copy()
    out[grow & ~al] = (*colour, 255)
    return out


# ---------------------------------------------------------------- the map
def read_map(name):
    lines = (PY / "campaign" / "maps" / f"{name}.map").read_text().splitlines()
    t, m = lines.index("terrain:"), lines.index("marks:")
    head = [l[2:] for l in lines if l.startswith("# ")]
    return [l for l in lines[t + 1:m] if l], [l for l in lines[m + 1:m + 1 + (m - t - 1)] if l], head


def costs(grid, mounted=False):
    return [[(terrain.BY_CHAR[c].mount if mounted else terrain.BY_CHAR[c].foot) for c in row] for row in grid]


def reach(cost, start, move, blocked=()):
    h, w = len(cost), len(cost[0])
    best = {start: 0}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in blocked:
                c = best[(x, y)] + cost[ny][nx]
                if c <= move and c < best.get((nx, ny), 1e9):
                    best[(nx, ny)] = c
                    q.append((nx, ny))
    return best


def place(grid, marks):
    """blue on the deploy cells, red round the enemy marks, one red skirmisher where the Cavalier can reach it"""
    cost = costs(grid)
    walk = {(x, y) for y, row in enumerate(cost) for x, c in enumerate(row) if c < terrain.IMPASSABLE}
    deploy = sorted(((x, y) for y, row in enumerate(marks) for x, c in enumerate(row) if c == "P"),
                    key=lambda p: (-p[1], p[0]))
    enemy = [(x, y) for y, row in enumerate(marks) for x, c in enumerate(row) if c in "rmBXh" and (x, y) in walk]
    taken = set(deploy[:9])
    red = []
    for p in enemy:
        if p not in taken and all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 1 for q in red):
            red.append(p)
            taken.add(p)
    leif = deploy[0]
    near = reach(cost, leif, 6)
    skirm = sorted((p for p in walk - taken if 7 <= near.get(p, 99) <= 9 or
                    (p not in near and any((p[0] + dx, p[1] + dy) in near for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))))),
                   key=lambda p: (abs(p[0] - leif[0]) + abs(p[1] - leif[1]), p))
    red.insert(0, skirm[0])
    taken.add(skirm[0])
    cx = sum(p[0] for p in red) / len(red)
    cy = sum(p[1] for p in red) / len(red)
    spare = sorted(walk - taken, key=lambda p: ((p[0] - cx) ** 2 + (p[1] - cy) ** 2, p))
    while len(red) < 11:
        p = spare.pop(0)
        if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 1 for q in red):
            red.append(p)
    return deploy[:9], red[:11]


# ---------------------------------------------------------------- battle strips (4x in the files, 96 x 90 art)
def strip(name, move):
    a = np.array(Image.open(RIG / f"strip_{name}_{move}.png").convert("RGBA"))
    bg = a[2, 200, :3].copy()
    frames = []
    for r in range(a.shape[0] // 360):
        for c in range(a.shape[1] // 384):
            cell = a[r * 360 + 2:(r + 1) * 360:4, c * 384 + 2:(c + 1) * 384:4].copy()
            cell[(cell[..., :3] == bg).all(-1)] = 0
            cell[:12, :14] = 0                                            # the frame number label
            if cell[..., 3].any():
                frames.append(cell)
    return frames


def strip_uri(frames):
    return uri(np.concatenate(frames, 1)), len(frames)


def reach_x(frames):
    return max(int(np.nonzero(f[..., 3].any(0))[0].max()) for f in frames)


def centre_x(frame):
    xs = np.nonzero(frame[..., 3].any(0))[0]
    return int((xs.min() + xs.max()) // 2)


def hit_frame(frames):
    return int(np.argmax([np.nonzero(f[..., 3].any(0))[0].max() for f in frames]))


# ---------------------------------------------------------------- game numbers
def unit(key, name, level, x, chapter=3):
    t = classes.PLAYER[key]
    return battle.make_unit(name.lower(), name, t, "player", x, 0, level, classes.stats_at(t, level),
                            [gear.weapon_for(t.weapon, chapter)])


def forecast():
    leif, darius = unit("cavalier", "Leif", 5, 0), unit("cavalier", "Darius", 6, 1)            # side by side
    fc = combat.build_forecast(leif, darius)
    side = lambda u, f: dict(name=u.name, hp=u.max_hp, weapon=u.inventory[0]["name"] if u.inventory else "",
                            hit=f.get("hit", 0), dmg=f.get("dmg", 0), crit=f.get("crit", 0), dbl=bool(f.get("dbl")))
    return side(leif, fc), side(darius, fc["counter"])


def portrait(key):
    for p in (PORT / f"m_{key}_144x120.png", PORT / f"f_{key}_144x120.png"):
        if p.exists():
            return uri(Image.open(p).convert("RGBA"))
    return ""


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    grid, marks, head = read_map(MAP)
    blue_at, red_at = place(grid, marks)
    first = {}
    for c in roster.CHARACTERS:
        first.setdefault(c.cls, c)
    skins = ["fair", "tan", "light", "deep"]
    sheets, units = {}, []
    finished = 0

    def add_sheet(key, faction, skin, team):
        nonlocal finished
        tag = f"{key}:{faction}:{skin}:{team}"
        if tag not in sheets:
            a, at, done = sheet(key)
            finished += done
            a = rc.recolour(a, key, faction, skin) if (faction or skin) else a
            sheets[tag] = dict(src=uri(rim(a, TEAM_RIM[team]) if team else a), at=at)
        return tag

    players = [s for s in cs.SPECS if s.group == "player"]
    for n, (spec, (x, y)) in enumerate(zip(players, blue_at)):
        c = first.get(spec.key)
        skin = None if spec.key == "cavalier" else skins[n % 4]
        t = classes.PLAYER[spec.key]
        units.append(dict(team="blue", key=spec.key, cls=spec.name, name=c.name if c else spec.name, x=x, y=y,
                          hp=classes.stats_at(t, 5)["hp"], move=t.move, weapon=spec.weapon,
                          sheet=add_sheet(spec.key, "blue", skin, "blue"), face=portrait(c.key) if c else ""))
    foes = [s for s in cs.SPECS if s.group == "enemy"]
    foes = [cs.BY_KEY["thief"]] + [s for s in foes if s.key != "thief"]
    for n, (spec, (x, y)) in enumerate(zip(foes, red_at)):
        t = classes.ENEMY[spec.key]
        units.append(dict(team="red", key=spec.key, cls=spec.name, name=f"Corve {spec.name.lower()}", x=x, y=y,
                          hp=classes.stats_at(t, 4)["hp"], move=t.move, weapon=spec.weapon,
                          sheet=add_sheet(spec.key, "red", skins[(n + 1) % 4], "red"), face=""))
    # roster, army colours, walk cycles: plain class sheets and recolours
    plain = {s.key: add_sheet(s.key, None, None, None) for s in cs.SPECS}
    army = {}
    for fac in rc.FACTIONS:
        for sk in [None] + list(rc.SKINS):
            a, at, _ = sheet("soldier")
            x, y, w, h = at["idle_down_0"]
            army[f"{fac}:{sk or 'class'}"] = uri(rc.recolour(a, "soldier", fac, sk)[y:y + h, x:x + w])
    two = {}
    for fac in ("blue", "red"):
        row = []
        for s in cs.SPECS:
            a, at, _ = sheet(s.key)
            x, y, w, h = at["idle_down_0"]
            row.append(rc.recolour(a, s.key, fac, None)[y:y + h, x:x + w])
        two[fac] = uri(np.concatenate(row, 1))

    # battle panel
    moves = ("stand", "attack", "hurt", "dodge")
    strips = {n: {m: strip(n, m) for m in moves} for n in ("leif", "darius")}
    lreach = reach_x(strips["leif"]["attack"])
    dreach = reach_x(strips["darius"]["attack"])
    dc, lc = centre_x(strips["darius"]["stand"][0]), centre_x(strips["leif"]["stand"][0])
    # they stand apart and the attacker dashes across (the game's run-in): the blade ends past the foe's centre
    dx = 84
    fight = dict(dx=dx, lhit=hit_frame(strips["leif"]["attack"]), dhit=hit_frame(strips["darius"]["attack"]),
                 strips={n: {m: dict(zip(("src", "n"), strip_uri(f))) for m, f in d.items()} for n, d in strips.items()},
                 ladv=int(dx + 95 - dc - lreach + 8), dadv=int(dx + 95 - dreach - lc + 8))
    lf, df = forecast()
    fight.update(left=lf, right=df, lface=portrait("leif"), rface=portrait("darius"))

    # rules and numbers
    terr = [dict(name=t.name, foot=t.foot, mount=t.mount, defence=t.defence, avoid=t.avoid, heal=t.heal)
            for t in terrain.TABLE if any(t.char in row for row in grid)]
    allterr = [dict(name=t.name, foot=t.foot, mount=t.mount, defence=t.defence, avoid=t.avoid, heal=t.heal)
               for t in terrain.TABLE]
    maps = sorted(p.stem for p in (PY / "campaign" / "maps").glob("*.map"))
    acts = {}
    for m in maps:
        acts[m.split("_")[0]] = acts.get(m.split("_")[0], 0) + 1
    chart = [w.value for w in weapons.WEAPON_CHART]
    objectives = []
    for o in ("rout", "seize", "hold", "defend", "escort", "escape", "survive", "capture"):
        v = type("V", (), dict(objective=o, npcs=["villager"], turns=12))()
        objectives.append(dict(key=o, text=battle.objective_line(v)))
    roster_rows = []
    for s in cs.SPECS:
        t = classes.PLAYER.get(s.key) or classes.ENEMY.get(s.key)
        roster_rows.append(dict(key=s.key, name=s.name, group=s.group, weapon=s.weapon if s.weapon != "none" else "",
                                move=t.move if t else (4 if s.key == "cart" else 5),
                                hp=classes.stats_at(t, 1)["hp"] if t else classes.NONCOMBAT_HP.get(s.key, 14),
                                mounted=bool(t and t.mounted), sheet=plain[s.key]))
    data = dict(
        map=dict(src=uri(Image.open(PY / "graphics" / "map_renders" / f"{MAP}.png").convert("RGB")), grid=grid,
                 w=len(grid[0]), h=len(grid), title=head[0].split(".")[0] if head else MAP, note=" ".join(head)),
        terrain={t.char: dict(name=t.name, foot=t.foot, mount=t.mount, defence=t.defence, avoid=t.avoid)
                 for t in terrain.TABLE},
        units=units, sheets=sheets, army=army, two=two, roster=roster_rows, fight=fight, terr=terr,
        allterr=allterr, chart=chart, objectives=objectives,
        counts=dict(maps=len(maps), acts=acts, cast=len(roster.CHARACTERS), classes=len(CLASS_TREE),
                    base=len(classes.PLAYER), enemy=len(classes.ENEMY), npc=len(classes.NONCOMBAT_HP),
                    finished=sum(1 for s in cs.SPECS if (CLS / s.key / f"{s.key}.png").exists())),
        factions=list(rc.FACTIONS), skins=list(rc.SKINS))
    html = (cm.HERE / "slice_template.html").read_text(encoding="utf-8")
    html = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    (OUT / "index.html").write_text(html, encoding="utf-8")
    print(OUT / "index.html", f"{len(html) / 1e6:.1f} MB", "units", len(units), "sheets", len(sheets),
          "finished classes", data["counts"]["finished"])


if __name__ == "__main__":
    build()
