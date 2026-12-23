"""skill_rules.py - the skills of the promoted classes (class_book.py) in the Python rules.

A mirror of the skill code in godot/core/battle.gd, so the parity recorder (godot_parity.py) can play campaigns in
which the army promotes and Godot must repeat them blow by blow. Base classes and enemies have no skills; every
function here is a no-op for a unit without skills or ailments, which keeps the older recordings exactly as they were.

Units carry two attributes for this: `cskills` (skill ids) and `ailments` (ailment -> phases left). The names avoid
units.Unit's own older `status` and `skill_ids`.
"""
from __future__ import annotations

import random

from campaign import class_book as cb

PARTS = {k: parts for k, (_, _, parts) in cb.SKILLS.items()}
STATUS = cb.STATUS
_BOOK: dict | None = None


def book() -> dict:
    global _BOOK
    if _BOOK is None:
        _BOOK = cb.build()
    return _BOOK


def parts(skills, kind: str | None = None) -> list:
    """Every part of these skills, in order, each with its skill id under "skill"."""
    return [dict(p, skill=s) for s in skills or () for p in PARTS[s] if kind is None or p["kind"] == kind]


def skills_of(u) -> list:
    return getattr(u, "cskills", None) or []


def skilled(u, kind: str) -> bool:
    return bool(parts(skills_of(u), kind))


def matches(weapon: dict | None, want) -> bool:
    """Does a weapon match a skill's weapon: a kind, type or element, or a list of them (None matches all)."""
    if want is None:
        return True
    if not weapon:
        return False
    mine = {weapon.get("type"), cb.kind_of(weapon) if weapon.get("type") else "", weapon.get("element") or ""}
    return any(w in mine for w in ([want] if isinstance(want, str) else want))


def wields(u, want) -> bool:
    return matches(u.weapon, want)


def foe_teams(u) -> tuple:
    return ("player", "ally", "npc") if u.team == "enemy" else (("enemy",) if u.team in ("player", "ally") else ())


def _alive(u) -> bool:
    return u.is_alive and u.hp > 0 and not getattr(u, "escaped", False)


def _dist(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ─── setting a promoted soldier up ─────────────────────────────────────────
def dress(u, cls: str, terrain_rows: list) -> None:
    """A promoted class moves, rides and grows its own way, and its reach skills lengthen its weapons."""
    c = book()[cls]
    u.cls = cls
    if not c["tier"]:
        return
    keys = ("hp", "str", "mag", "skl", "spd", "lck", "def", "res")
    u.movement = c["move"]
    u.mounted = c["mounted"]
    u.armoured = c["armoured"]
    u.growths = {k: int(round(g * 100)) for k, g in zip(keys, c["growth"])}
    u.cskills = list(c["skills"])
    for w in u.inventory:
        if "range" not in w:
            continue
        lo, hi = w["range"]
        for p in parts(u.cskills, "reach"):
            if matches(w, p["weapon"]):
                lo, hi = max(1, lo + p["lo"]), hi + p["hi"]
        w["range"] = (lo, hi)
    marks = "".join(p["marks"] for p in parts(u.cskills, "path"))
    u.easy_tiles = {(x, y) for y, row in enumerate(terrain_rows) for x, ch in enumerate(row) if ch in marks} \
        if marks else set()
    u.passes = skilled(u, "pass")


def move_bonus(u) -> int:
    """What ailments add to the move (Slowed: -2)."""
    return sum(STATUS[s].get("move", 0) for s in getattr(u, "ailments", None) or {})


# ─── numbers in a fight ────────────────────────────────────────────────────
def holds(b, p: dict, u, foe, opening: bool, at: tuple, gap: int) -> bool:
    """Does a part's condition hold for u fighting foe, u standing on `at`, `gap` tiles apart."""
    when = p.get("when", "any")
    if (when == "attack" and not opening) or (when == "defend" and opening):
        return False
    if "weapon" in p and not wields(u, p["weapon"]):
        return False
    if "at" in p and gap != p["at"]:
        return False
    vs = p.get("vs", "")
    if vs == "mounted" and not getattr(foe, "mounted", False):
        return False
    if vs == "armoured" and not getattr(foe, "armoured", False):
        return False
    if vs == "magic" and not (foe.weapon and foe.weapon.get("magic")):
        return False
    if vs == "hurt" and foe.hp * 2 > foe.max_hp:
        return False
    me = p.get("self", "")
    if me == "full" and u.hp < u.max_hp:
        return False
    if me == "hurt" and u.hp * 2 > u.max_hp:
        return False
    place = p.get("place", "")
    if place:
        avoid = b.terrain_at(*at)[1]
        if (place == "cover" and avoid <= 0) or (place == "open" and avoid > 0):
            return False
    near = p.get("near", "")
    if near:
        by = [a for a in getattr(b, u.team) if _alive(a) and a is not u and a is not foe
              and not getattr(a, "noncombat", False) and _dist((a.x, a.y), at) == 1]
        if (near == "ally" and not by) or (near == "alone" and by) or \
                (near == "lord" and not any(getattr(a, "lord", False) for a in by)):
            return False
    return True


def mods(b, u, foe, opening: bool, at: tuple, gap: int) -> dict:
    """What u's skills, its allies' auras and its ailments add to its numbers (keys as class_book.ADDS)."""
    out: dict = {}

    def add(d):
        for k, v in d.items():
            out[k] = out.get(k, 0) + v
    for p in parts(skills_of(u), "mod"):
        if holds(b, p, u, foe, opening, at, gap):
            add(p["add"])
    seen = set()
    for a in getattr(b, u.team):
        if a is u or not skills_of(a) or not a.is_alive or a.hp <= 0 or getattr(a, "escaped", False):
            continue
        for p in parts(a.cskills, "aura"):
            if p["skill"] not in seen and _dist((a.x, a.y), at) <= p["range"]:
                seen.add(p["skill"])                      # one banner of a kind counts once
                add(p["add"])
    for s in getattr(u, "ailments", None) or {}:
        add(STATUS[s].get("add", {}))
    return out


def brave(u) -> bool:
    return any(wields(u, p["weapon"]) for p in parts(skills_of(u), "brave"))


def blocks_counter(b, a, d, at: tuple, gap: int) -> bool:
    return any(holds(b, p, a, d, True, at, gap) for p in parts(skills_of(a), "nocounter"))


def _chance(u, p: dict) -> bool:
    return random.randint(1, 100) <= p.get("chance", 0) + int(p.get("per_skill", 0.0) * u.skill)


def roll(s, t, f: dict, events: list | None, actor: str) -> int:
    """One strike, the dice in Godot's order: hit, Luna, critical, Lethality, Pavise, then Sol and ailments."""
    if random.randint(1, 100) > f["hit"]:
        if events is not None:
            events.append({"actor": actor, "hit": False, "dmg": 0, "crit": False, "target_hp": t.hp,
                           "attacker_hp": s.hp, "lethal": False, "passive": None})
        return 0
    dmg = f["dmg"]
    used = []
    procs = [p for p in parts(skills_of(s), "proc") if p["on"] == "hit" and wields(s, p.get("weapon"))]
    for p in procs:
        if p["effect"] == "luna" and _chance(s, p):
            dmg += max(0, t.resistance if s.weapon.get("magic") else t.defence) // 2
            used.append(p["skill"])
    crit = random.randint(1, 100) <= f["crit"]
    if crit:
        dmg *= 3
    for p in procs:
        if p["effect"] == "lethal" and not t.is_boss and dmg < t.hp and _chance(s, p):
            dmg = t.hp
            crit = True
            used.append(p["skill"])
    for p in parts(skills_of(t), "proc"):
        if p["on"] == "struck" and p["effect"] == "pavise" and dmg > 0 and _chance(t, p):
            dmg //= 2
            used.append(p["skill"])
    dealt = min(dmg, t.hp)
    t.hp -= dealt
    for p in procs:
        if p["effect"] == "sol" and dealt > 0 and s.hp < s.max_hp and _chance(s, p):
            s.hp = min(s.max_hp, s.hp + dealt)
            used.append(p["skill"])
        elif p["effect"] in STATUS and t.hp > 0 and _chance(s, p):
            if getattr(t, "ailments", None) is None:
                t.ailments = {}
            t.ailments[p["effect"]] = STATUS[p["effect"]]["turns"]
            used.append(p["skill"])
    if events is not None:
        events.append({"actor": actor, "hit": True, "dmg": dealt, "crit": crit, "target_hp": t.hp,
                       "attacker_hp": s.hp, "lethal": t.hp <= 0, "passive": used[0] if used else None})
    return dealt


def strike_order(a, d, fc: dict) -> list:
    """The strikes of one exchange: a brave skill doubles the opening blow; Omen lets a hurt defender go first."""
    mine = (a, d, fc, "atk")
    opening = [mine] * fc.get("times", 1)
    theirs = [(d, a, fc["counter"], "dfd")] if fc["can_counter"] else []
    order = theirs + opening if theirs and d.hp * 2 <= d.max_hp and skilled(d, "vantage") else opening + theirs
    if fc["dbl"]:
        order.append(mine)
    if theirs and fc["counter"]["dbl"]:
        order += theirs
    return order


def after_fight(b, a, d) -> None:
    """Strength from a kill (Grave Pact) and the price of a pact (recoil). Gold from kills is Godot's camp only."""
    for me, foe in ((a, d), (d, a)):
        if me.hp <= 0 or foe.hp > 0 or not skills_of(me) or foe.team == me.team:
            continue
        for p in parts(me.cskills, "plunder"):
            if me.team == "player":
                b.plunder += p["gold"]
        for p in parts(me.cskills, "vigor"):
            me.hp = min(me.max_hp, me.hp + max(1, me.max_hp * p["pct"] // 100))
    if a.hp > 0:
        for p in parts(skills_of(a), "recoil"):
            a.hp = max(1, a.hp - p["amount"])


def exp_after_skills(u, amount: int) -> int:
    for p in parts(skills_of(u), "exp"):
        amount = int(amount * p["mult"])
    return amount


# ─── healing and the turn ──────────────────────────────────────────────────
def heal_parts(u) -> tuple:
    plus, cleanse = 0, False
    for p in parts(skills_of(u), "heal"):
        plus += p["plus"]
        cleanse = cleanse or p.get("cleanse", False)
    return plus, cleanse


def tick(b, u) -> None:
    """The start of u's phase: poison bites (never to death), ailments wear off, then its own phase skills."""
    ail = getattr(u, "ailments", None)
    if ail:
        for s in list(ail):
            info = STATUS[s]
            if "hp" in info and u.hp > 1:
                u.hp = max(1, u.hp - info["hp"])
            ail[s] -= 1
            if ail[s] <= 0:
                del ail[s]
    for p in parts(skills_of(u), "phase"):
        if p["effect"] == "renew":
            u.hp = min(u.max_hp, u.hp + max(1, u.max_hp * p["pct"] // 100))
        elif p["effect"] == "rally":
            for a in getattr(b, u.team):
                if _alive(a) and a is not u and _dist((a.x, a.y), (u.x, u.y)) == 1:
                    a.hp = min(a.max_hp, a.hp + p["amount"])
                    if p.get("cleanse", False):
                        a.ailments = {}


def usable(u, w: dict) -> bool:
    return bool(w.get("type")) and cb.kind_of(w) in book()[u.cls]["weapons"]
