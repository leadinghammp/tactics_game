"""
Supports: five ranks between any two characters (GAME_DESIGN_DECISIONS.md section 11).

    rank   points   partners a unit may hold at this rank or above   belief shift if the partner dies
    E       20       any                                              0.05
    D       60       5                                                0.10
    C      120       4                                                0.15
    B      200       3                                                0.20
    A      300       2                                                0.25

Points (proposed in the design, built here): +3 for ending a player phase adjacent, +4 for attacking the same
enemy in the same turn, +5 for covering a partner (healing them, or standing adjacent when they are attacked).
Crossroads and scenes may add or remove points directly.

A pair whose next rank would break either unit's partner cap stops one point short of it.

In battle an adjacent partner gives, per rank (E=1 .. A=5): +2 hit, +2 avoid, +1 crit evade, and from rank C
+1 damage and +1 damage reduction.
"""
from __future__ import annotations

RANKS = ("E", "D", "C", "B", "A")
THRESHOLDS = (20, 60, 120, 200, 300)
PARTNER_CAP = (None, 5, 4, 3, 2)
DEATH_SHIFT = (0.05, 0.10, 0.15, 0.20, 0.25)
PULL = (0.005, 0.01, 0.015, 0.02, 0.025)         # company pull toward the best partner, per crossroads

ADJACENT_TURN = 3
SAME_TARGET = 4
COVER = 5


def pair(a: str, b: str) -> tuple:
    return (a, b) if a < b else (b, a)


def rank_of(points: int) -> int:
    """0 = no support, 1..5 = E..A."""
    r = 0
    for i, t in enumerate(THRESHOLDS):
        if points >= t:
            r = i + 1
    return r


class Supports:
    def __init__(self, points: dict | None = None):
        self.points = dict(points or {})

    def get(self, a: str, b: str) -> int:
        return self.points.get(pair(a, b), 0)

    def rank(self, a: str, b: str) -> int:
        return rank_of(self.get(a, b))

    def partners(self, a: str, at_least: int = 1) -> list:
        out = []
        for (x, y), p in self.points.items():
            if a in (x, y) and rank_of(p) >= at_least:
                out.append(y if x == a else x)
        return out

    def _cap_ok(self, unit: str, other: str, new_rank: int) -> bool:
        cap = PARTNER_CAP[new_rank - 1]
        if cap is None:
            return True
        held = [p for p in self.partners(unit, new_rank) if p != other]
        return len(held) < cap

    def add(self, a: str, b: str, amount: int) -> int | None:
        """Add points; returns the new rank (1-5) if the pair just ranked up, else None."""
        if a == b or amount == 0:
            return None
        k = pair(a, b)
        old = self.points.get(k, 0)
        new = max(0, old + amount)
        r_old, r_new = rank_of(old), rank_of(new)
        while r_new > r_old and not (self._cap_ok(a, b, r_new) and self._cap_ok(b, a, r_new)):
            new = THRESHOLDS[r_new - 1] - 1
            r_new = rank_of(new)
        self.points[k] = new
        return r_new if r_new > r_old else None

    def best_partner(self, a: str, alive) -> tuple | None:
        """(partner, rank) of the highest-ranked living partner, ties by points."""
        best = None
        for p in self.partners(a, 1):
            if p not in alive:
                continue
            key = (self.rank(a, p), self.get(a, p))
            if best is None or key > best[0]:
                best = (key, p)
        return (best[1], best[0][0]) if best else None

    def bonuses(self, a: str, b: str) -> list:
        """combat.py bonus tuples for `a` fighting next to partner `b`."""
        r = self.rank(a, b)
        if not r:
            return []
        out = [("accuracy", 2 * r), ("evasion", 2 * r), ("crit_defense", r)]
        if r >= 3:
            out += [("weapon_might", 1), ("defense", 1)]
        return out

    def to_dict(self) -> dict:
        return {f"{a}|{b}": p for (a, b), p in self.points.items()}

    @classmethod
    def from_dict(cls, d: dict) -> "Supports":
        return cls({tuple(k.split("|")): v for k, v in d.items()})
