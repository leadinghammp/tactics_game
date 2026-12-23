"""export_godot.py - write the game's data and art for the Godot project, which is the game.

    python export_godot.py [data|maps|sprites|battle|sounds ...]     (default: all; needs numpy and Pillow, not pygame)

../godot/data/campaign.json   rules, roster, classes, items, factions, chapters, crossroads, map layouts
../godot/maps/                one picture per layout (lossless WebP: the same pixels in 40% of the bytes)
../godot/sprites/             map units in their army colours
../godot/battle/              side-view battle art, only the frames that differ, packed
../godot/portraits/           faces
../godot/sounds/              the sound effects of ui_sfx.py as .wav

Everything comes from the modules here, so re-run it after changing them. godot_parity.py writes the
recorded games the Godot rules are tested against.
"""
import json
import shutil
import sys
import types
import wave
from dataclasses import asdict
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "asset_pipeline" / "map_sprites"))

import class_tree                                                       # noqa: E402
import combat                                                           # noqa: E402
import enemy_ai                                                         # noqa: E402
import items                                                            # noqa: E402
import units as unit_mod                                                # noqa: E402
import recolour as rc                                                   # noqa: E402
import belief_drift as bd                                               # noqa: E402
import houses as hz                                                     # noqa: E402
from campaign import atlas, battle, class_book, classes, crossroads, factions, gear, mapfile, render, roster, state, supports, terrain  # noqa: E402

OUT = HERE.parent / "godot"
SHEETS = HERE / "graphics" / "map_units"
ART = HERE / "graphics" / "new_character"
RIGBY = ART / "paint_proto" / "rigby"
TEAM_FACTION = {"player": "blue", "enemy": "red", "ally": "green", "neutral": "grey", "npc": "gold"}
ALIASES = {"cavalier_rider": "rider", "knight_warden": "warden"}
CELL_W, CELL_H = 200, 104
MOVES = ("stand", "attack", "critical", "dodge", "hurt", "death")

# The camp of the 28-chapter campaign. The class tree's own level gates (5 and 8) were lowered for the old
# five-chapter game; the design document's gates for a full-length game are 10 and 20.
PROMOTION_LEVELS = {1: gear.SEALS["master_seal"][2], 2: gear.SEALS["advanced_seal"][2]}
CAMP = dict(gold_start=500, gold_per_chapter=100, carry=state.CARRY,
            goods=["potion", "vulnerary", "elixir", "master_seal", "advanced_seal"],
            tomes=[])                                   # every tome now has its own iron-steel-silver line in gear.TIERS


def slug(name: str) -> str:
    return name.lower().replace("-", "_").replace(" ", "_")


def sheet_key(unit_class: str) -> str:
    s = ALIASES.get(slug(unit_class), slug(unit_class))
    return s if (SHEETS / f"{s}.png").exists() else "soldier"


# ── data ────────────────────────────────────────────────────────────────────
def item_table() -> dict:
    out = {}
    for iid, it in items.ITEMS.items():
        d = gear.combat_dict(iid)
        if d.get("type"):
            out[iid] = dict(d, cost=it.cost, range=list(d["range"]))
            del out[iid]["uses"]                       # weapons do not wear out in the campaign
            out[iid]["kind"] = class_book.kind_of(d)   # what a class must know to hold it (tomes by school)
        elif d.get("effect") == "heal":
            out[iid] = dict(d, cost=it.cost)
    for iid, (name, cost, at) in gear.SEALS.items():
        out[iid] = dict(item_id=iid, name=name, cost=cost, seal=True, at=at)   # at: recruits joining this high bring one
    return out


def class_data(table: dict) -> dict:
    return {k: dict(name=t.name, weapon=t.weapon, base=t.base, growth=t.growth, move=t.move, mounted=t.mounted,
                    sheet=sheet_key(t.name), armoured=t.name.lower() in gear.ARMOURED) for k, t in table.items()}


def variant_data(v) -> dict:
    d = asdict(v)
    d["text"] = battle.objective_line(v)
    d["rout_text"] = battle.objective_line(v, "rout")
    return d


def campaign_data() -> dict:
    goods = item_table()
    weapons = {k: v for k, v in goods.items() if v.get("type")}
    layouts = {}
    for lay in atlas.LAYOUTS.values():
        md = mapfile.load(lay.id)
        layouts[lay.id] = dict(name=lay.name, biome=lay.biome, w=md.w, h=md.h, terrain=md.terrain, marks=md.marks,
                               zones={k: list(z) for k, z in md.zones.items()})
    ai = {b.value: enemy_ai.EnemyAI(0, b)._weights() for b in enemy_ai.AIBehavior}
    return dict(
        rules=dict(
            constitution=unit_mod.CONSTITUTION, double_gap=unit_mod.DOUBLE_SPEED_GAP, impassable=terrain.IMPASSABLE,
            terrain={t.char: dict(name=t.name, foot=t.foot, mount=t.mount, defence=t.defence, avoid=t.avoid, heal=t.heal)
                     for t in terrain.TABLE},
            triangle={f"{a}|{d}": combat.weapon_triangle_bonus(wa, wd)
                      for a, wa in weapons.items() for d, wd in weapons.items()},
            ai=ai, noncombat_hp=classes.NONCOMBAT_HP, stats=classes.STATS),
        items=goods, tiers=gear.TIERS, camp=CAMP,
        player_classes=class_data(classes.PLAYER), enemy_classes=class_data(classes.ENEMY),
        folk={k: sheet_key(k) for k in classes.NONCOMBAT_HP},
        class_tree={k: dict(c, level=PROMOTION_LEVELS.get(c["tier"], 1),
                               item=class_tree.CLASS_TREE[k].promotion_item or "")
                    for k, c in class_book.build().items()},
        skills=class_book.skill_table(), statuses=class_book.STATUS, kind_names=class_book.KIND_NAMES,
        roster=[dict(asdict(c), weight=c.weight, belief=c.belief()) for c in roster.CHARACTERS],
        houses={k: dict(name=n, home=home, lord=lord, line=succ) for k, (n, home, lord, succ) in state.HOUSES.items()},
        factions={k: asdict(f) for k, f in factions.FACTIONS.items()},
        bosses={k: asdict(b) for k, b in factions.BOSSES.items()},
        chapters=[dict(number=c.number, title=c.title, act=c.act, kind=c.kind,
                       variants={str(r): variant_data(v) for r, v in c.variants.items()}) for c in atlas.CHAPTERS],
        layouts=layouts, crossroads=[asdict(c) for c in crossroads.CROSSROADS],
        endings=[atlas.ENDINGS[i] for i in range(8)], sectors=atlas.SECTOR_NAMES,
        supports=dict(ranks=supports.RANKS, thresholds=supports.THRESHOLDS,
                      caps=[c or 0 for c in supports.PARTNER_CAP], death=supports.DEATH_SHIFT, pull=supports.PULL,
                      adjacent=supports.ADJACENT_TURN, same_target=supports.SAME_TARGET, cover=supports.COVER),
        belief=dict(act_shift_max=bd.ACT_SHIFT_MAX, act3_levels=bd.ACT3_LEVELS, act3_scoped=bd.ACT3_PLAN_SCOPED[0],
                    act3_steps=len(bd.ACT3_PLAN), dead_zone=bd.DEAD_ZONE, step=bd.SHIFT_STEP,
                    min_endings=bd.MIN_ENDINGS, react=bd.SCOPE_REACT, spill=bd.SCOPE_SPILL, boost=bd.SCOPE_BOOST,
                    unit_cap=bd.UNIT_SHIFT_CAP, recoil_belief=bd.RECOIL_BELIEF, recoil_chance=bd.RECOIL_CHANCE,
                    recoil_strength=bd.RECOIL_STRENGTH, flee_kill=state.FLEE_KILL_SHIFT,
                    boss_kill=state.BOSS_KILL_SHIFT, capture=state.CAPTURE_SHIFT, divided=state.DIVIDED_SHIFT,
                    allied_max=hz.ALLIED_MAX, wavering_max=hz.WAVERING_MAX, cutscene_range=roster.CUTSCENE_RANGE))


def write_data() -> None:
    p = OUT / "data" / "campaign.json"
    p.write_text(json.dumps(campaign_data(), ensure_ascii=False), encoding="utf-8")
    print(f"{p.name}: {p.stat().st_size / 1024:.0f} KB")


# ── pictures ────────────────────────────────────────────────────────────────
def write_maps() -> None:
    for lid in atlas.LAYOUTS:
        Image.fromarray(render.bake(mapfile.load(lid)), "RGB").save(OUT / "maps" / f"{lid}.webp", lossless=True, method=6, quality=100)
    print(f"{len(atlas.LAYOUTS)} maps")


def write_sprites() -> None:
    """Every team a class can fight on: roster classes as player, or enemy before they are talked round."""
    want = {(sheet_key(t.name), team) for t in classes.PLAYER.values() for team in ("player", "enemy")}
    want |= {(sheet_key(t.name), team) for t in classes.ENEMY.values() for team in ("enemy", "ally", "neutral")}
    want |= {(sheet_key(k), team) for k in classes.NONCOMBAT_HP for team in ("player", "npc")}
    want |= {(c["sheet"], "player") for c in class_book.build().values()}      # promoted classes' own sheets
    for key, team in sorted(want):
        a = rc.sheet(key, "game")
        save_webp(np.asarray(rc.recolour(a, key, faction=TEAM_FACTION[team])), OUT / "sprites" / f"{key}_{team}.webp")
        shutil.copy(SHEETS / f"{key}.json", OUT / "sprites" / f"{key}.json")
    print(f"{len(want)} unit sheets")


def save_webp(a: np.ndarray, path: Path) -> None:
    """The same pixels and transparency as lossless WebP: smaller than PNG, and the exe has to stay under 15 MB."""
    a = a.copy()
    a[a[..., 3] == 0] = 0
    Image.fromarray(a).save(path, lossless=True, method=6, quality=100, exact=True)


def save_small(a: np.ndarray, path: Path) -> None:
    """The same pixels, as a palette image when they fit in 256 colours."""
    a = a.copy()
    a[a[..., 3] == 0] = 0
    cols, idx = np.unique(a.reshape(-1, 4), axis=0, return_inverse=True)
    if len(cols) > 256:
        Image.fromarray(a).save(path, optimize=True)
        return
    im = Image.fromarray(idx.reshape(a.shape[:2]).astype(np.uint8), "P")
    im.putpalette(cols[:, :3].astype(np.uint8).tobytes())
    im.save(path, optimize=True, transparency=bytes(cols[:, 3].astype(np.uint8)))


TEAM_HUE = {"class_sapper": 0.035}      # a rust-red cloth sits just past crimson; its leather starts at 0.046


def team_swaps(stand: np.ndarray, hue_max: float = 0.025) -> dict:
    """the crimson team cloth of an enemy archetype (its colours in the standing frames: no spell or spark colours)
    -> the same shades in the map's ally teal-green and neutral grey, as exact colour swaps for the game"""
    import colorsys
    cols = np.unique(stand[stand[..., 3] > 0][:, :3], axis=0)
    src, ally, grey = [], [], []
    for r, g, b in cols.tolist():
        h, sat, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if sat < 0.42 or not 0.16 < v < 0.95 or hue_max < h < 0.9:          # crimson and red only, not skin or umber
            continue
        src.append([r, g, b])
        ally.append([round(c * 255) for c in colorsys.hsv_to_rgb(0.455, min(1.0, sat * 0.85), v * 0.92)])
        grey.append([round(c * 255) for c in colorsys.hsv_to_rgb(0.75, 0.06, v * 0.9)])
    return dict(src=src, ally=ally, neutral=grey)


def pack_fighter(key: str, team: bool = False) -> None:
    sheet = np.array(Image.open(RIGBY / f"{key}_rigby_sheet.png").convert("RGBA"))
    cells, seen, moves = [], {}, {}
    for r, move in enumerate(MOVES):
        order, reach = [], []
        for c in range(sheet.shape[1] // CELL_W):
            f = sheet[r * CELL_H:(r + 1) * CELL_H, c * CELL_W:(c + 1) * CELL_W]
            if not f[..., 3].any():
                break
            ys, xs = np.nonzero(f[..., 3])
            box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
            k = (box, f[box[1]:box[3], box[0]:box[2]].tobytes())
            if k not in seen:
                seen[k] = len(cells)
                cells.append((box, f[box[1]:box[3], box[0]:box[2]]))
            order.append(seen[k])
            reach.append(int(box[2]))
        far = max(reach)
        moves[move] = dict(frames=order, hit=next(i for i, v in enumerate(reach) if v >= far - 4))
    width, x, y, row_h, rects = 1024, 0, 0, 0, [None] * len(cells)
    for i in sorted(range(len(cells)), key=lambda i: -cells[i][1].shape[0]):
        h, w = cells[i][1].shape[:2]
        if x + w > width:
            x, y, row_h = 0, y + row_h, 0
        rects[i] = [x, y, w, h, int(cells[i][0][0]), int(cells[i][0][1])]
        x, row_h = x + w, max(row_h, h)
    page = np.zeros((y + row_h, width, 4), np.uint8)
    for (px, py, w, h, _, _), (_, f) in zip(rects, cells):
        page[py:py + h, px:px + w] = f
    save_webp(page, OUT / "battle" / f"{key}.webp")
    info = dict(cells=rects, moves=moves)
    if team:
        info["team"] = team_swaps(sheet[:CELL_H], TEAM_HUE.get(key, 0.025))
    (OUT / "battle" / f"{key}.json").write_text(json.dumps(info))


def write_battle() -> None:
    n = 0
    for c in roster.CHARACTERS:
        if not c.portrait:
            continue
        key = c.portrait.split("_")[-1]
        face = next(p for p in (ART / "final6" / f"{s}{key}_144x120.png" for s in ("m_", "f_", "")) if p.exists())
        save_small(np.array(Image.open(face).convert("RGBA")), OUT / "portraits" / f"{c.key}.png")
        pack_fighter(key)
        if key != c.key:
            raise SystemExit(f"{c.key}: art is called {key}")
        n += 1
    # the classes (paint_classes.py): everyone without art of their own; enemy archetypes change colour by team
    enemy = {"class_" + sheet_key(t.name) for t in classes.ENEMY.values()}
    made = sorted(p.name[:-len("_rigby_sheet.png")] for p in RIGBY.glob("class_*_rigby_sheet.png"))
    for key in made:
        pack_fighter(key, team=key in enemy)
    # the named people painted later (paint_people.py): recruits without portraits and the named bosses
    people = [k for k in [c.key for c in roster.CHARACTERS if not c.portrait] + list(factions.BOSSES)
              if (RIGBY / f"{k}_rigby_sheet.png").exists()]
    for key in people:
        pack_fighter(key)
    # the promoted classes (paint_promoted.py): players only, so no team colours
    promoted = sorted(p.name[:-len("_rigby_sheet.png")] for p in RIGBY.glob("promo_*_rigby_sheet.png"))
    for key in promoted:
        pack_fighter(key)
    size = sum(p.stat().st_size for d in ("battle", "portraits") for p in (OUT / d).iterdir())
    print(f"{n} painted fighters and portraits, {len(people)} more people, {len(made)} classes, "
          f"{len(promoted)} promoted classes: {size / 1048576:.1f} MB")


# ── sound ───────────────────────────────────────────────────────────────────
def write_sounds() -> None:
    """Run ui_sfx.py's own synthesis with a stand-in for pygame that keeps the samples."""
    fake = types.ModuleType("pygame")
    fake.mixer = types.SimpleNamespace(get_init=lambda: (44100, -16, 1), init=lambda: None, Sound=object)
    fake.sndarray = types.SimpleNamespace(make_sound=lambda a: a)
    real, sys.modules["pygame"] = sys.modules.get("pygame"), fake
    try:
        import ui_sfx
        lib = ui_sfx.ChiptuneEngine()._sounds
    finally:
        del sys.modules["pygame"]
        if real:
            sys.modules["pygame"] = real
    for name, a in lib.items():
        with wave.open(str(OUT / "sounds" / f"{name}.wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes(np.asarray(a, "<i2").tobytes())
    print(f"{len(lib)} sounds")


PARTS = dict(data=write_data, maps=write_maps, sprites=write_sprites, battle=write_battle, sounds=write_sounds)

if __name__ == "__main__":
    for sub in ("data", "maps", "sprites", "battle", "portraits", "sounds"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    for part in sys.argv[1:] or PARTS:
        PARTS[part]()
