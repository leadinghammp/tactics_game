"""
Map validation and previews.

    python -m campaign.validate              check every layout in the atlas
    python -m campaign.validate a1_mill ...  check some
    python -m campaign.validate --preview    also write graphics/map_previews/<id>.png (8 px per tile)

A layout is checked against every chapter variant that uses it: an escort
variant needs exits and enough NPC tiles, a pinch's zones must hold slots,
and so on. Errors fail; warnings are design smells worth a look.
"""
from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

from campaign import atlas, mapfile, terrain

MIN_DEPLOY = 8
NPC_GAP = 6                      # defend / escort: no enemy slot this close to an NPC
NPC_REACH = {"escort": 6, "defend": 8}   # and the army this close
MIN_GAP = 5              # Manhattan tiles between the player deploy and the nearest enemy slot
PREVIEW_DIR = Path(__file__).resolve().parents[1] / "graphics" / "map_previews"

COLOURS = {
    ".": (112, 150, 76), ",": (170, 150, 80), "T": (46, 92, 52), "t": (96, 124, 64), "h": (140, 128, 86),
    "M": (96, 90, 96), "C": (70, 64, 74), "~": (40, 72, 130), "=": (90, 140, 170), "b": (150, 110, 70),
    ":": (180, 160, 120), "s": (190, 180, 150), "%": (72, 70, 50), "r": (120, 140, 90), "*": (230, 234, 240),
    "#": (60, 56, 66), "+": (140, 96, 60), "G": (120, 80, 50), "F": (170, 110, 100), "H": (196, 150, 84),
    "_": (150, 140, 130), "I": (90, 86, 96), "S": (170, 170, 190), "x": (120, 110, 100), "c": (220, 190, 60),
    "o": (100, 80, 60), "W": (24, 52, 34),
}
MARK_COLOURS = {
    "P": (80, 160, 255), "X": (255, 230, 60), "Z": (60, 255, 160), "n": (255, 255, 255), "a": (60, 220, 90),
    "B": (255, 40, 200), "m": (230, 50, 50), "r": (230, 120, 50), "k": (200, 40, 90), "c": (170, 60, 230),
    "h": (240, 160, 200), "g": (150, 30, 30),
}


def variants_using(layout_id: str) -> list:
    return [(ch, r, v) for ch in atlas.CHAPTERS for r, v in ch.variants.items() if v.layout == layout_id]


def reach(m: mapfile.MapData, starts) -> set:
    seen = set(starts)
    q = deque(starts)
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < m.w and 0 <= ny < m.h and (nx, ny) not in seen \
                    and terrain.passable(m.terrain[ny][nx]):
                seen.add((nx, ny))
                q.append((nx, ny))
    return seen


def check(m: mapfile.MapData) -> tuple[list, list]:
    errs, warns = [], []
    lay = atlas.LAYOUTS.get(m.id)
    if lay is None:
        return [f"{m.id}: not in the atlas"], []
    if (m.w, m.h) != tuple(lay.size):
        errs.append(f"size {m.w}x{m.h}, atlas says {lay.size[0]}x{lay.size[1]}")
    if set(m.zones) != set(lay.zones):
        errs.append(f"zones {sorted(m.zones)}, atlas says {sorted(lay.zones)}")

    def tile(x, y):
        return m.terrain[y][x]

    # marks on impassable ground
    for y, row in enumerate(m.marks):
        for x, ch in enumerate(row):
            if ch != "." and not terrain.passable(tile(x, y)):
                errs.append(f"mark {ch} at {x},{y} on impassable {terrain.BY_CHAR[tile(x, y)].name}")

    deploy = m.cells("P")
    if len(deploy) < MIN_DEPLOY:
        errs.append(f"{len(deploy)} deploy tiles, need {MIN_DEPLOY}")
    enemies = m.enemy_slots()
    area = m.w * m.h
    lo, hi = max(5, area // 40), max(12, area // 12)
    if not lo <= len(enemies) <= hi:
        warns.append(f"{len(enemies)} enemy slots (expected {lo}-{hi} for {m.w}x{m.h})")

    if deploy:
        reachable = reach(m, deploy[:1])
        for name in ("P", "X", "Z", "n", "a", "B"):
            for c in m.cells(name):
                if c not in reachable:
                    errs.append(f"{name} at {c[0]},{c[1]} cut off from the deploy area")
        for x, y, ch in enemies:
            if (x, y) not in reachable:
                warns.append(f"enemy {ch} at {x},{y} cannot be reached on foot")
        gap = min((abs(x - px) + abs(y - py) for x, y, _ in enemies for px, py in deploy), default=99)
        if gap < MIN_GAP:
            warns.append(f"enemy slot only {gap} tiles from deploy")

    impass = sum(not terrain.passable(c) for r in m.terrain for c in r) / area
    if not 0.04 <= impass <= 0.5:
        warns.append(f"impassable share {impass:.0%}")
    kinds = {c for r in m.terrain for c in r}
    if len(kinds) < 4:
        warns.append(f"only {len(kinds)} terrain kinds")
    for x in range(m.w):
        for y in range(m.h):
            if tile(x, y) == "b" and not any(
                    0 <= x + dx < m.w and 0 <= y + dy < m.h and tile(x + dx, y + dy) in "~=%C"
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                warns.append(f"bridge at {x},{y} over nothing")

    exits = m.cells("Z")
    if any(not (x in (0, m.w - 1) or y in (0, m.h - 1)) for x, y in exits):
        warns.append("exit tile not on the map edge")

    for ch, r, v in variants_using(m.id):
        tag = f"ch{ch.number} r{r} {v.objective}"
        if v.objective in ("seize", "hold") and not m.cells("X"):
            errs.append(f"{tag}: no X tile")
        if v.objective in ("escort", "escape") and not exits:
            errs.append(f"{tag}: no Z exit")
        if v.objective == "capture" and not m.cells("B"):
            errs.append(f"{tag}: no boss tile B")
        if v.npcs and len(m.cells("n")) < len(v.npcs):
            errs.append(f"{tag}: {len(v.npcs)} NPCs, {len(m.cells('n'))} n tiles")
        if v.objective == "defend" and not v.npcs and not m.cells("X"):
            errs.append(f"{tag}: defend without NPCs needs X tiles")
        if v.objective in ("defend", "escort") and v.npcs:
            # The battle places NPCs on the first n tiles in reading order. They must be savable: no enemy
            # slot within NPC_GAP tiles, and the army close enough to reach them in its first move.
            used = m.cells("n")[:len(v.npcs)]
            zone_role = {z: role for z, _, role in v.sides}
            hostile = [(x, y) for x, y, _ in enemies if zone_role.get(m.zone_of(x, y), "enemy") == "enemy"]
            limit = NPC_REACH[v.objective]
            for nx, ny in used:
                near = min((abs(nx - x) + abs(ny - y) for x, y in hostile), default=99)
                if near < NPC_GAP:
                    errs.append(f"{tag}: NPC at {nx},{ny} has an enemy slot {near} tiles away (need {NPC_GAP}+)")
                home = min(abs(nx - x) + abs(ny - y) for x, y in deploy)
                if home > limit:
                    errs.append(f"{tag}: NPC at {nx},{ny} is {home} tiles from deploy (need {limit} or less)")
        if (v.ally or any(role == "ally" for _, _, role in v.sides)) and not (
                m.cells("a") or any(m.zone_of(x, y) for x, y, _ in enemies)):
            errs.append(f"{tag}: ally faction but no ally slots")
        for zone, fac, role in v.sides:
            if zone not in m.zones:
                continue
            inside = [s for s in enemies if m.zone_of(s[0], s[1]) == zone] + \
                     [c for c in m.cells("a") if m.zone_of(*c) == zone]
            if not inside:
                errs.append(f"{tag}: zone {zone} ({fac}) holds no slots")
            if role == "enemy":
                bad = [c for c in deploy if m.zone_of(*c) == zone]
                if bad:
                    warns.append(f"{tag}: deploy tiles inside enemy zone {zone}")
    return errs, warns


def preview(m: mapfile.MapData, scale: int = 8) -> Path:
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (m.w * scale, m.h * scale))
    d = ImageDraw.Draw(img)
    for y in range(m.h):
        for x in range(m.w):
            x0, y0 = x * scale, y * scale
            d.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill=COLOURS[m.terrain[y][x]])
            mk = m.marks[y][x]
            if mk != ".":
                col = MARK_COLOURS.get(mk, (255, 255, 255))
                q = scale // 4
                d.rectangle([x0 + q, y0 + q, x0 + scale - 1 - q, y0 + scale - 1 - q], fill=col)
    for name, (zx, zy, zw, zh) in m.zones.items():
        d.rectangle([zx * scale, zy * scale, (zx + zw) * scale - 1, (zy + zh) * scale - 1],
                    outline=(255, 255, 255))
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    out = PREVIEW_DIR / f"{m.id}.png"
    img.save(out)
    return out


def brief(layout_id: str) -> str:
    """Everything an author needs for one layout: the brief and what each variant asks of it."""
    lay = atlas.LAYOUTS[layout_id]
    out = [f"{lay.id}: {lay.name}  [{lay.biome}, {lay.size[0]}x{lay.size[1]}]",
           f"zones: {', '.join(lay.zones) or '(none)'}", "", lay.brief, "", "Variants on this map:"]
    for ch, r, v in variants_using(layout_id):
        side = "; ".join(f"zone {z} = {f} ({role})" for z, f, role in v.sides)
        bits = [f"objective={v.objective}", f"enemy={v.enemy}"]
        if v.ally:
            bits.append(f"ally={v.ally}")
        if v.turns:
            bits.append(f"turns={v.turns}")
        if v.npcs:
            bits.append(f"npcs={len(v.npcs)}x{v.npcs[0]}")
        if v.flags:
            bits.append("flags=" + ",".join(v.flags))
        if v.boss:
            bits.append(f"boss={v.boss}")
        out.append(f"  ch{ch.number} route {r}: {v.brief}")
        out.append(f"      {' '.join(bits)}" + (f"  sides: {side}" if side else ""))
    return "\n".join(out)


def main(argv) -> int:
    if "--brief" in argv:
        for mid in [a for a in argv if not a.startswith("--")]:
            print(brief(mid), "\n")
        return 0
    want_preview = "--preview" in argv
    ids = [a for a in argv if not a.startswith("--")] or list(atlas.LAYOUTS)
    missing, failed = [], 0
    for mid in ids:
        if not mapfile.exists(mid):
            missing.append(mid)
            continue
        try:
            m = mapfile.load(mid)
        except mapfile.MapFormatError as e:
            print(f"FAIL {mid}: {e}")
            failed += 1
            continue
        errs, warns = check(m)
        status = "FAIL" if errs else "ok  "
        failed += bool(errs)
        print(f"{status} {mid} ({m.w}x{m.h}, {len(m.enemy_slots())} enemy slots, {len(m.cells('P'))} deploy)")
        for e in errs:
            print(f"     error: {e}")
        for w in warns:
            print(f"     warn:  {w}")
        if want_preview:
            preview(m)
    if missing:
        print(f"missing ({len(missing)}): {' '.join(missing)}")
    print(f"{len(ids) - len(missing) - failed} ok, {failed} failed, {len(missing)} missing")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
