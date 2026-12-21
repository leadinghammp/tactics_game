"""
Noble houses and their stance toward the army.

Each of the seven lords belongs to a house with a home sector on the belief
square (one of the 8 sectors of belief_drift). A house is allied, wavering or
hostile depending on how far its head's own belief direction sits from the
house's home sector, in sectors (0-4).

    distance <= ALLIED_MAX            -> allied
    distance <= WAVERING_MAX          -> wavering
    otherwise                         -> hostile

A stance moves one step per crossroads toward the stance its head's distance
calls for, so a house is never flipped in a single choice. At the start a
house takes the stance its head's offset calls for directly.

When a head dies the next successor in the house's fixed order takes over. A
successor already in the army inherits with the house allied. Any other
successor is an NPC: the house takes the stance of the successor's authored
offset.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import belief_drift as bd

STANCES = ("allied", "wavering", "hostile")
ALLIED_MAX = 1
WAVERING_MAX = 2


def sector_distance(a: int, b: int) -> int:
    d = abs(a - b) % bd.SECTORS
    return min(d, bd.SECTORS - d)


def unit_sector(q) -> int:
    """Sector of one unit's own belief vector."""
    x = q[0] - q[1] - q[2] + q[3]
    y = q[0] + q[1] - q[2] - q[3]
    return bd.sector_of(x, y)


def stance_for_distance(dist: int, allied_max: int = ALLIED_MAX,
                        wavering_max: int = WAVERING_MAX) -> str:
    if dist <= allied_max:
        return "allied"
    if dist <= wavering_max:
        return "wavering"
    return "hostile"


def step_toward(current: str, target: str) -> str:
    i, j = STANCES.index(current), STANCES.index(target)
    if i == j:
        return current
    return STANCES[i + (1 if j > i else -1)]


@dataclass
class Successor:
    uid: int
    offset: int                 # authored sectors away from the house's home sector
    side: int = 1               # +1 / -1: which way round the ring the offset points
    in_army: bool = False


@dataclass
class House:
    name: str
    home_sector: int
    head_uid: int | None
    head_sector: int            # head's own sector (live value when the head is in the army)
    stance: str = "allied"
    successors: list = field(default_factory=list)
    allied_max: int = ALLIED_MAX
    wavering_max: int = WAVERING_MAX
    army_gap: int | None = None     # army this many sectors from home (or more): house leans one step harder
    army_sector: int | None = None

    def distance(self) -> int:
        d = sector_distance(self.head_sector, self.home_sector)
        if (self.army_gap is not None and self.army_sector is not None
                and sector_distance(self.army_sector, self.home_sector) >= self.army_gap):
            d += 1
        return d

    def target(self) -> str:
        return stance_for_distance(self.distance(), self.allied_max, self.wavering_max)

    def start(self) -> None:
        self.stance = self.target()

    def update(self, head_sector: int | None = None, army_sector: int | None = None) -> str:
        """One crossroads passes. Pass the head's live sector when the head is
        in the army; omit it for an NPC head, whose belief is fixed. The army's
        net sector is optional and only matters when `army_gap` is set."""
        if head_sector is not None:
            self.head_sector = head_sector
        self.army_sector = army_sector
        self.stance = step_toward(self.stance, self.target())
        return self.stance

    def head_dies(self) -> str | None:
        """Hand the house to the next successor. Returns 'inherited',
        'recomputed', or None when the line has ended."""
        if not self.successors:
            self.head_uid = None
            return None
        nxt = self.successors.pop(0)
        self.head_uid = nxt.uid
        self.head_sector = (self.home_sector + nxt.side * nxt.offset) % bd.SECTORS
        if nxt.in_army:
            self.stance = "allied"
            return "inherited"
        self.stance = self.target()
        return "recomputed"
