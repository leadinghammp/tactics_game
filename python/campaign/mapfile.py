"""
.map files: the campaign's map layouts as plain text (python/campaign/maps/<id>.map).

    # comments start with '#' (header lines only; inside grids '#' is wall)
    id: a1_mill
    size: 16 12
    zone farbank: 0 0 4 12          # x y w h, any number of zones
    terrain:
    ................                # h rows of w characters (campaign.terrain)
    ...
    marks:
    ................                # h rows of w characters, '.' = nothing
    ...

Mark characters
    P  player deploy tile               X  objective tile (seize / hold / defend)
    Z  exit tile (escape / escort)      n  NPC start (defend / escort)
    a  ally slot                        B  boss
    m  enemy melee    r  enemy ranged   k  enemy cavalry
    c  enemy caster   h  enemy healer   g  enemy guard (holds its tile)
    1-9 reinforcement group spawn points (group = digit)

An enemy slot inside a named zone is filled by whatever faction the chapter
variant gives that zone; outside every zone it takes the variant's `enemy`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from campaign import terrain

MAP_DIR = Path(__file__).resolve().parent / "maps"
MARKS = set("PXZnaBmrkchg123456789.")
ENEMY_ROLES = set("mrkchgB")


@dataclass
class MapData:
    id: str
    w: int
    h: int
    terrain: list                       # h strings of w terrain chars
    marks: list                         # h strings of w mark chars
    zones: dict = field(default_factory=dict)    # name -> (x, y, w, h)

    def cells(self, mark: str) -> list:
        return [(x, y) for y, row in enumerate(self.marks) for x, ch in enumerate(row) if ch == mark]

    def zone_of(self, x: int, y: int) -> str:
        for name, (zx, zy, zw, zh) in self.zones.items():
            if zx <= x < zx + zw and zy <= y < zy + zh:
                return name
        return ""

    def enemy_slots(self) -> list:
        return [(x, y, ch) for y, row in enumerate(self.marks) for x, ch in enumerate(row)
                if ch in ENEMY_ROLES]

    def reinforcements(self) -> dict:
        out = {}
        for y, row in enumerate(self.marks):
            for x, ch in enumerate(row):
                if ch.isdigit():
                    out.setdefault(int(ch), []).append((x, y))
        return out

    def key_grid(self) -> list:
        return [[terrain.BY_CHAR[c].key for c in row] for row in self.terrain]


class MapFormatError(ValueError):
    pass


def parse(text: str, name: str = "?") -> MapData:
    meta, zones, section = {}, {}, None
    grids = {"terrain": [], "marks": []}
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip() if section is None else raw.rstrip()
        if section is None and not line.strip():
            continue
        if line.strip() in ("terrain:", "marks:"):
            section = line.strip()[:-1]
            continue
        if section:
            if not line.strip():
                continue
            grids[section].append(line.strip())      # no comments inside grids: '#' is wall
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        if key.startswith("zone "):
            nums = [int(v) for v in val.split()]
            if len(nums) != 4:
                raise MapFormatError(f"{name}: zone needs x y w h")
            zones[key[5:].strip()] = tuple(nums)
        else:
            meta[key] = val.strip()
    if "id" not in meta or "size" not in meta:
        raise MapFormatError(f"{name}: id and size are required")
    w, h = (int(v) for v in meta["size"].split())
    m = MapData(meta["id"], w, h, grids["terrain"], grids["marks"], zones)
    if len(m.terrain) != h or any(len(r) != w for r in m.terrain):
        raise MapFormatError(f"{name}: terrain is not {w}x{h} "
                             f"(rows {len(m.terrain)}, widths {sorted({len(r) for r in m.terrain})})")
    if len(m.marks) != h or any(len(r) != w for r in m.marks):
        raise MapFormatError(f"{name}: marks is not {w}x{h} "
                             f"(rows {len(m.marks)}, widths {sorted({len(r) for r in m.marks})})")
    bad = {c for r in m.terrain for c in r} - set(terrain.BY_CHAR)
    if bad:
        raise MapFormatError(f"{name}: unknown terrain {sorted(bad)}")
    bad = {c for r in m.marks for c in r} - MARKS
    if bad:
        raise MapFormatError(f"{name}: unknown marks {sorted(bad)}")
    return m


def load(map_id: str) -> MapData:
    path = MAP_DIR / f"{map_id}.map"
    return parse(path.read_text(encoding="utf-8"), path.name)


def exists(map_id: str) -> bool:
    return (MAP_DIR / f"{map_id}.map").exists()


def dump(m: MapData) -> str:
    lines = [f"id: {m.id}", f"size: {m.w} {m.h}"]
    lines += [f"zone {k}: {' '.join(map(str, v))}" for k, v in m.zones.items()]
    lines += ["terrain:", *m.terrain, "marks:", *m.marks, ""]
    return "\n".join(lines)
