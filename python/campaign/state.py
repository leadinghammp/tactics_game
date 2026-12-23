"""
CampaignState: everything that persists between battles in the belief-driven campaign.

    belief     belief_drift.BeliefState over the characters in the army (ids = roster keys)
    members    roster key -> Member (status, level, stats, inventory)
    houses     house key -> houses.House (stance follows its head; succession on a lord's death)
    factions   factions.FactionState
    supports   supports.Supports
    history    one entry per chapter played and per decision taken

Rules taken from GAME_DESIGN_DECISIONS.md (current design section). Choices made here where the design is
silent are marked DECISION and listed in markdown/CAMPAIGN_BUILD_PLAN.md.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, asdict

import belief_drift as bd
import houses as hz

from campaign import atlas, classes, crossroads as xr, factions as fx, gear, roster, supports as sp

FLEE_KILL_SHIFT = 0.02       # killing a fleeing enemy (breakpoint) -> killer toward Vengeance
BOSS_KILL_SHIFT = 0.04       # landing the boss kill (design: 0.05 at most) -> toward Vengeance
CAPTURE_SHIFT = 0.04         # taking a boss alive -> toward Mercy
DIVIDED_SHIFT = 0.10         # the side the player backs in a divided-army scene

DIR_OF_SECTOR = {0: (("mercy", 1.0),), 1: (("mercy", .5), ("duty", .5)), 2: (("duty", 1.0),),
                 3: (("vengeance", .5), ("duty", .5)), 4: (("vengeance", 1.0),),
                 5: (("vengeance", .5), ("devotion", .5)), 6: (("devotion", 1.0),),
                 7: (("mercy", .5), ("devotion", .5))}

# ─── houses (7, one per lord) ───────────────────────────────────────────────
# home sector, lord, and the authored succession after the lord: (key, offset, side). Successors who are
# roster characters can stand in the army; the others are NPCs (their offset decides the house's stance).
HOUSES = {
    "arden":   ("House Arden, the crown's cadet line", 2, "leif",
                (("aurelie", 1, -1), ("ottmar_arden", 2, 1))),
    "ashford": ("House Ashford of the eastern march", 4, "brisa",
                (("tjalda", 0, 1), ("folkmar_ashford", 0, 1))),
    "corve":   ("House Corve, Wardens of Greystone", 3, "darius",
                (("radmila", 0, 1), ("bogdan_corve", 1, 1))),
    "meridan": ("House Meridan of Brighthaven", 6, "kaida",
                (("rosalia", 0, 1), ("joan_meridan", 1, -1))),
    "quenby":  ("House Quenby of Thornwick", 7, "ilsa",
                (("bertrande", 0, 1), ("arnaut_quenby", 2, -1))),
    "ivel":    ("House Ivel, the river college", 0, "soraya",
                (("darab", 0, 1), ("shirin_ivel", 1, 1))),
    "merrin":  ("House Merrin of Shadowfen", 5, "varek",
                (("edith", 0, 1), ("wulfric_merrin", 1, -1))),
}


def quadrant_of(x: float, y: float) -> int:
    ang = math.degrees(math.atan2(y, x)) % 360.0
    return int(ang // 90) % 4


CARRY = 5                            # things one soldier carries (the Godot camp; export_godot writes it)


@dataclass
class Member:
    key: str
    status: str = "army"             # army | dead | defected
    level: int = 1
    exp: int = 0
    stats: dict = field(default_factory=dict)      # hp max + 7 combat stats
    inventory: list = field(default_factory=list)  # item ids
    joined: int = 1
    fallen: int | None = None
    cls: str = ""                    # class tree id (campaign.class_book); "" in saves from before promotion


@dataclass
class Outcome:
    """What a battle hands back to the campaign."""
    won: bool
    npcs_alive: bool = True
    captured: bool = False
    talked: set = field(default_factory=set)          # roster keys who agreed to join in battle
    dead: list = field(default_factory=list)          # roster keys of player characters who fell
    units: dict = field(default_factory=dict)         # key -> dict(level, exp, stats, inventory)
    killed: dict = field(default_factory=dict)        # faction -> count
    fled: dict = field(default_factory=dict)          # faction -> count
    flee_kills: dict = field(default_factory=dict)    # player key -> count of fleeing enemies killed
    boss_killer: str = ""
    support_points: list = field(default_factory=list)  # (a, b, points)
    turns: int = 0


class CampaignState:
    def __init__(self, mode: str = "normal", seed: int = 1):
        self.mode = mode
        self.seed = seed
        self.rng = random.Random(seed)
        self.chapter = 1
        self.belief = bd.BeliefState()
        self.members: dict[str, Member] = {}
        self.houses: dict[str, hz.House] = {}
        self.factions = fx.FactionState()
        self.supports = sp.Supports()
        self.history: list = []
        self.choices: dict[str, str] = {}             # crossroads id -> option id
        self.trails: dict[str, list] = {}             # key -> [(x, y), ...] last positions (sentiment screen)
        self.events: list = []                        # messages for the UI to show, drained by it
        self.game_over = False
        self.over_reason = ""

    # ─── setup ──────────────────────────────────────────────────────────────
    @classmethod
    def new(cls, mode: str = "normal", seed: int = 1) -> "CampaignState":
        st = cls(mode, seed)
        for key, (_, home, lord, succ) in HOUSES.items():
            c = roster.BY_KEY[lord]
            heir = [hz.Successor(uid=k, offset=o, side=s) for k, o, s in succ]
            h = hz.House(name=key, home_sector=home, head_uid=lord, head_sector=c.sector, successors=heir)
            h.start()
            st.houses[key] = h
        for c in roster.CHARACTERS:
            if any(j[2] == "start" for j in c.joins):
                st._add(c.key, 1, announce=False)
        return st

    # ─── queries ────────────────────────────────────────────────────────────
    def in_army(self) -> list:
        return [k for k, m in self.members.items() if m.status == "army"]

    def net(self) -> tuple:
        return bd.net(self.belief)

    def quadrant(self) -> int:
        return quadrant_of(*self.net())

    def sector(self) -> int:
        return bd.current_sector(self.belief)

    def divided(self) -> bool:
        return bd.is_divided(self.belief)

    def unit_xy(self, key: str) -> tuple:
        i = self.belief.ids.index(key)
        q = self.belief.qs[i]
        return (q[0] - q[1] - q[2] + q[3], q[0] + q[1] - q[2] - q[3])

    def lords_available(self) -> list:
        return [k for k in self.in_army() if roster.BY_KEY[k].lord]

    def route_key(self, chapter: int | None = None):
        n = chapter or self.chapter
        return atlas.route_key(n, self.quadrant(), self.sector())

    def variant(self, chapter: int | None = None) -> atlas.Variant:
        n = chapter or self.chapter
        return atlas.chapter(n).variants[self.route_key(n)]

    def endings_reachable(self) -> int:
        return bd.reachable_count(self.belief)

    # ─── membership ─────────────────────────────────────────────────────────
    def _snapshot(self) -> dict:
        return {k: self.unit_xy(k) for k in self.belief.ids}

    def _trail(self, before: dict) -> None:
        for k in self.belief.ids:
            if k in before:
                t = self.trails.setdefault(k, [])
                t.append(before[k])
                del t[:-4]

    def _floor(self) -> None:
        """Deaths and joins can't be refused; nudge the army until 4 endings are reachable (Acts 1-2)."""
        if atlas.chapter(min(self.chapter, 28)).act < 3 and self.belief.ids:
            self.belief, total = bd.restore_floor(self.belief)
            if total:
                self.history.append(("floor_nudge", self.chapter, round(total, 3)))

    def _add(self, key: str, chapter: int, announce: bool = True, how: str = "") -> None:
        c = roster.BY_KEY[key]
        t = classes.PLAYER[c.cls]
        lvl = 1 if chapter == 1 else roster.join_level(chapter)
        stats = classes.stats_at(t, lvl)
        for stat, n in c.tweak:
            stats[stat] = stats.get(stat, 0) + n
        self.members[key] = Member(key, "army", lvl, 0, stats, [gear.weapon_for(t.weapon, chapter), "vulnerary"] + gear.seals_for(lvl),
                                   chapter, cls=c.cls)
        self.belief.add(key, c.weight, c.belief(), 1.0 - c.stubborn)
        for h in self.houses.values():
            for s in h.successors:
                if s.uid == key:
                    s.in_army = True
        if announce:
            self.events.append(("join", key, how))
            self.history.append(("join", chapter, key, how))
            self._floor()

    # ─── promotion: the Godot camp's rule (core/state.gd promote), here for the parity recorder ─────────────
    def promote(self, key: str, cls_id: str) -> bool:
        """Promote a member into cls_id: the level gate, the seal used up, the stat bonus, and the weapon a class
        that changes weapons (or an elemental specialist) is handed."""
        from campaign import class_book, skill_rules
        book = skill_rules.book()
        m = self.members[key]
        c = book.get(cls_id)
        if c is None or c["parent"] != (m.cls or roster.BY_KEY[key].cls) or not c["tier"]:
            return False
        seal = list(gear.SEALS)[c["tier"] - 1]
        if m.level < gear.SEALS[seal][2] or seal not in m.inventory:
            return False
        m.inventory.remove(seal)
        m.cls = cls_id
        for stat, n in c["bonus"].items():
            m.stats[stat] += n
        self._arm(key)
        return True

    @staticmethod
    def path_bonus(cls_id: str) -> dict:
        """The stat bonuses a class carries: its own and those of the classes it was promoted from."""
        from campaign import skill_rules
        book, out = skill_rules.book(), {}
        while cls_id:
            c = book[cls_id]
            for stat, n in c["bonus"].items():
                out[stat] = out.get(stat, 0) + n
            cls_id = c["parent"]
        return out

    def reclass(self, key: str, cls_id: str) -> bool:
        """Any member into any class of the tree, with no level or seal: the stats lose the old class line's promotion
        bonuses and gain the new one's (never below 1 HP or 0), level and experience stay, and the member is handed a
        weapon of the new class if nothing carried fits. False for an unknown member or class."""
        from campaign import skill_rules
        m = self.members.get(key)
        if m is None or cls_id not in skill_rules.book():
            return False
        was, now = self.path_bonus(m.cls or roster.BY_KEY[key].cls), self.path_bonus(cls_id)
        for stat in m.stats:
            m.stats[stat] = max(1 if stat == "hp" else 0, m.stats[stat] - was.get(stat, 0) + now.get(stat, 0))
        m.cls = cls_id
        self._arm(key)
        self._make_room(key)
        return True

    def _make_room(self, key: str) -> None:
        """A reclass hands a weapon to a full pack: weapons the class cannot use go first, nothing else is dropped."""
        from campaign import class_book, skill_rules
        m = self.members[key]
        weapons = skill_rules.book()[m.cls]["weapons"]
        while len(m.inventory) > CARRY:
            at = next((i for i, x in enumerate(m.inventory) if (gear.combat_dict(x) or {}).get("type")
                       and class_book.kind_of(gear.combat_dict(x)) not in weapons), -1)
            if at < 0:
                break
            m.inventory.pop(at)

    def _arm(self, key: str) -> None:
        """After a class change: a class that swaps weapons, or an elemental specialist, is handed its weapon, and the
        weapon in hand is one the class can use."""
        from campaign import class_book, skill_rules
        m = self.members[key]
        c = skill_rules.book()[m.cls]

        def item(i):
            return gear.combat_dict(i) or {}

        def can(i):
            d = item(i)
            return bool(d.get("type")) and class_book.kind_of(d) in c["weapons"]
        element = c.get("element") or ""
        lacking = not any(can(i) for i in m.inventory)
        if element:                                          # a specialist wants its own element
            lacking = not any(item(i).get("element") == element for i in m.inventory)
        if lacking:                                          # a class that swaps weapons is handed its new one
            lines = [line for line in gear.TIERS if class_book.kind_of(item(line)) == c["weapons"][0]]
            own = [line for line in lines if item(line).get("element") == element]
            m.inventory.insert(0, gear.weapon_for((own or lines)[0], self.chapter))
        if not can(m.inventory[0]):
            at = next((i for i, x in enumerate(m.inventory) if can(x)), -1)
            if at >= 0:
                m.inventory.insert(0, m.inventory.pop(at))

    def join(self, key: str, how: str = "") -> bool:
        m = self.members.get(key)
        if m is not None and m.status != "defected":
            return False
        if m is not None:          # a defector returning
            m.status = "army"
            self.belief.add(key, roster.BY_KEY[key].weight, roster.BY_KEY[key].belief(),
                            1.0 - roster.BY_KEY[key].stubborn)
            self.events.append(("join", key, "returned"))
            self._floor()
            return True
        self._add(key, self.chapter, how=how)
        return True

    def defect(self, key: str) -> None:
        m = self.members[key]
        m.status = "defected"
        self.belief.remove(key)
        self.events.append(("defect", key))
        self.history.append(("defect", self.chapter, key))
        self._floor()

    def die(self, key: str) -> None:
        """A player character fell. Partners shift, houses pass on, the floor is restored."""
        m = self.members.get(key)
        if m is None or m.status != "army":
            return
        dead_sector = roster.BY_KEY[key].sector
        alive = set(self.in_army()) - {key}
        for partner in self.supports.partners(key, 1):
            if partner not in alive:
                continue
            r = self.supports.rank(key, partner)
            # DECISION: the survivor moves toward what the fallen partner believed.
            i = self.belief.ids.index(partner)
            for d, w in DIR_OF_SECTOR[dead_sector]:
                bd._push_one(self.belief.qs[i], self.belief.yields[i], d, sp.DEATH_SHIFT[r - 1] * w)
        m.status, m.fallen = "dead", self.chapter
        self.belief.remove(key)
        self.events.append(("death", key))
        self.history.append(("death", self.chapter, key))
        c = roster.BY_KEY[key]
        if c.lord and c.house in self.houses:
            h = self.houses[c.house]
            if h.head_uid == key:
                res = h.head_dies()
                self.events.append(("succession", c.house, h.head_uid, res))
        self._floor()
        if not self.lords_available():
            self.game_over = True
            self.over_reason = "no lord left"

    # ─── chapter flow ───────────────────────────────────────────────────────
    def missives(self) -> list:
        """Missive joins due this chapter: the character's house must be allied."""
        out = []
        for c, routes, how, need in roster.chances_in(self.chapter):
            if how != "missive" or c.key in self.members:
                continue
            h = self.houses.get(c.house)
            if h is not None and h.stance == "allied":
                out.append(c.key)
        return out

    def talk_candidates(self, route) -> list:
        """Characters who can be talked into joining during this chapter's battle."""
        out = []
        for c, routes, how, need in roster.chances_in(self.chapter):
            if how == "talk" and c.key not in self.members and (routes is None or route in routes):
                out.append(c.key)
        return out

    def finish_chapter(self, out: Outcome) -> list:
        """Apply a battle's result. Returns keys who joined. Call before the chapter's crossroads."""
        route = self.route_key()
        v = self.variant()
        for key in out.dead:
            self.die(key)
            if self.game_over:
                return []
        for key, data in out.units.items():
            m = self.members.get(key)
            if m and m.status == "army":
                m.level, m.exp = data.get("level", m.level), data.get("exp", m.exp)
                m.stats.update(data.get("stats", {}))
                m.inventory = list(data.get("inventory", m.inventory))
        for fac, n in out.killed.items():
            self.factions.battle_result(fac, n, out.fled.get(fac, 0))
        for fac, n in out.fled.items():
            if fac not in out.killed:
                self.factions.battle_result(fac, 0, n)
        for key, n in out.flee_kills.items():
            self._nudge(key, "vengeance", FLEE_KILL_SHIFT * n)
        if out.boss_killer:
            self._nudge(out.boss_killer, "mercy" if out.captured else "vengeance",
                        CAPTURE_SHIFT if out.captured else BOSS_KILL_SHIFT)
        for a, b, pts in out.support_points:
            r = self.supports.add(a, b, pts)
            if r:
                self.events.append(("support", a, b, sp.RANKS[r - 1]))
        joined = []
        if out.won:
            for key in sorted(out.talked):
                if self.join(key, "talk"):
                    joined.append(key)
            for c, routes, how, need in roster.chances_in(self.chapter):
                if c.key in self.members or (routes is not None and route not in routes):
                    continue
                ok = False
                if how == "variant":
                    ok = need != "npcs" or out.npcs_alive
                elif how == "capture":
                    ok = out.captured
                elif how == "cutscene":
                    d = hz.sector_distance(self.sector(), c.sector)
                    ok = d <= roster.CUTSCENE_RANGE and not (c.lord and self.chapter >= 20)
                if ok and self.join(c.key, how):
                    joined.append(c.key)
            for key in self.missives():
                if self.join(key, "missive"):
                    joined.append(key)
        self.history.append(("chapter", self.chapter, route, v.layout, v.objective, out.won, out.turns))
        return joined

    def _nudge(self, key: str, direction: str, amount: float) -> None:
        if key in self.belief.ids:
            i = self.belief.ids.index(key)
            bd._push_one(self.belief.qs[i], self.belief.yields[i], direction, amount)

    def crossroads(self) -> xr.Crossroads | None:
        c = xr.BY_CHAPTER.get(self.chapter)
        return c if c and c.id not in self.choices else None

    def _expand(self, named) -> list:
        out = []
        for n in named:
            if n.startswith("house:"):
                h = n[6:]
                out += [k for k in self.in_army() if roster.BY_KEY[k].house == h]
            else:
                out.append(n)
        return out

    def choose(self, option_id: str) -> float:
        """Apply a crossroads option. Returns the shift that actually landed (after the floor clamp)."""
        c = next(c for c in xr.CROSSROADS if any(o.id == option_id for o in c.options))
        o = next(o for o in c.options if o.id == option_id)
        act = atlas.chapter(c.after).act
        before = self._snapshot()
        scope = bd.authored_scope(self.belief, self._expand(c.named), o.direction, self.rng)
        self.belief, applied = bd.apply_decision(self.belief, o.direction, o.shift, act, scope=scope)
        for fac, dstr, dst in o.factions:
            self.factions.shift(fac, dstr, dst)
        self.choices[c.id] = option_id
        self.history.append(("crossroads", c.after, c.id, option_id, round(applied, 3)))
        for ch in roster.CHARACTERS:
            if ch.key not in self.members and any(j[2] == "crossroads" and j[3] == option_id for j in ch.joins):
                self.join(ch.key, "crossroads")
        self._company_pull()
        self._houses_step()
        self._trail(before)
        if act < 3:
            self._floor()
        return applied

    def _company_pull(self) -> None:
        alive = set(self.in_army())
        pulls = []
        for k in self.belief.ids:
            bp = self.supports.best_partner(k, alive)
            if bp:
                pulls.append((k, bp[0], sp.PULL[bp[1] - 1]))
        for k, p, amt in pulls:
            i, j = self.belief.ids.index(k), self.belief.ids.index(p)
            qi, qj = self.belief.qs[i], self.belief.qs[j]
            y = self.belief.yields[i]
            self.belief.qs[i] = [a + amt * y * (b - a) for a, b in zip(qi, qj)]

    def _houses_step(self) -> None:
        sec = self.sector()
        for key, h in self.houses.items():
            head = h.head_uid
            live = None
            if head in self.belief.ids:
                x, y = self.unit_xy(head)
                live = bd.sector_of(x, y)
            old = h.stance
            h.update(live, sec)
            if h.stance != old:
                self.events.append(("house", key, old, h.stance))

    def advance(self) -> None:
        """Next chapter. At an act's first chapter the army is re-armed with that act's weapon tier."""
        self.chapter += 1
        if self.chapter <= 28 and gear.tier(self.chapter) != gear.tier(self.chapter - 1):
            for m in self.members.values():
                m.inventory = gear.upgrade(m.inventory, self.chapter)
            self.events.append(("armoury", gear.tier(self.chapter)))

    # ─── divided army ───────────────────────────────────────────────────────
    def divided_scene(self) -> dict:
        """The scene for a divided army: the contested axis and who speaks for each side."""
        act = atlas.chapter(self.chapter).act
        best = None
        for axis, (pos, neg) in (("mercy", ("mercy", "vengeance")), ("duty", ("duty", "devotion"))):
            sides = {pos: [], neg: []}
            for k in self.belief.ids:
                x, y = self.unit_xy(k)
                c = x if axis == "mercy" else y
                w = self.belief.weights[self.belief.ids.index(k)] * abs(c)
                sides[pos if c > 0 else neg].append((w, k))
            for s in sides.values():
                s.sort(reverse=True)
            heat = sum(w for w, _ in sides[pos][:3]) + sum(w for w, _ in sides[neg][:3])
            if best is None or heat > best[0]:
                best = (heat, axis, sides)
        _, axis, sides = best
        pos, neg = ("mercy", "vengeance") if axis == "mercy" else ("duty", "devotion")
        other = ("duty", "devotion") if axis == "mercy" else ("mercy", "vengeance")
        return dict(act=act, axis=axis, a=pos, b=neg,
                    speaker_a=sides[pos][0][1] if sides[pos] else "",
                    speaker_b=sides[neg][0][1] if sides[neg] else "",
                    third=[k for _, k in sides[pos][2:3] + sides[neg][2:3]], third_dirs=other)

    def resolve_divided(self, choice: str) -> str:
        """choice: 'a', 'b' or 'third'. Returns who defected ('' if nobody)."""
        sc = self.divided_scene()
        before = self._snapshot()
        gone = ""
        if choice in ("a", "b"):
            d = sc["a"] if choice == "a" else sc["b"]
            scope = bd.authored_scope(self.belief, [sc["speaker_a"], sc["speaker_b"]], d, self.rng)
            self.belief, _ = bd.apply_decision(self.belief, d, DIVIDED_SHIFT, sc["act"], scope=scope)
        else:
            # The third way: the next voices pull along the other axis; one opposed speaker leaves alive.
            d = self.rng.choice(sc["third_dirs"])
            scope = bd.authored_scope(self.belief, sc["third"], d, self.rng)
            self.belief, _ = bd.apply_decision(self.belief, d, DIVIDED_SHIFT, sc["act"], scope=scope)
            cands = [k for k in (sc["speaker_a"], sc["speaker_b"]) if k]
            lords = self.lords_available()
            for k in cands:
                if roster.BY_KEY[k].lord and lords == [k]:
                    continue          # never the last lord: the next nearest weight goes instead
                gone = k
                break
            if not gone:
                rest = sorted((k for k in self.in_army() if k not in lords),
                              key=lambda k: -abs(self.unit_xy(k)[0 if sc["axis"] == "mercy" else 1]))
                gone = rest[0] if rest else ""
            if gone:
                self.defect(gone)
        self.history.append(("divided", self.chapter, sc["axis"], choice, gone))
        self._trail(before)
        return gone

    # ─── save data ──────────────────────────────────────────────────────────
    def to_dict(self) -> dict:
        return dict(
            version=1, mode=self.mode, seed=self.seed, chapter=self.chapter,
            belief=dict(ids=self.belief.ids, weights=self.belief.weights, qs=self.belief.qs,
                        yields=self.belief.yields),
            members={k: asdict(m) for k, m in self.members.items()},
            houses={k: dict(stance=h.stance, head=h.head_uid, head_sector=h.head_sector,
                            successors=[asdict(s) for s in h.successors]) for k, h in self.houses.items()},
            factions=self.factions.to_dict(), supports=self.supports.to_dict(),
            history=[list(e) for e in self.history], choices=self.choices,
            trails={k: [list(p) for p in v] for k, v in self.trails.items()},
            game_over=self.game_over, over_reason=self.over_reason)

    @classmethod
    def from_dict(cls, d: dict) -> "CampaignState":
        st = cls(d["mode"], d["seed"])
        st.rng = random.Random(d["seed"] * 1000 + d["chapter"])
        st.chapter = d["chapter"]
        b = d["belief"]
        st.belief = bd.BeliefState(list(b["ids"]), list(b["weights"]), [list(q) for q in b["qs"]],
                                   list(b["yields"]))
        st.members = {k: Member(**m) for k, m in d["members"].items()}
        for key, (_, home, lord, succ) in HOUSES.items():
            hd = d["houses"][key]
            st.houses[key] = hz.House(name=key, home_sector=home, head_uid=hd["head"],
                                      head_sector=hd["head_sector"], stance=hd["stance"],
                                      successors=[hz.Successor(**s) for s in hd["successors"]])
        st.factions = fx.FactionState.from_dict(d["factions"])
        st.supports = sp.Supports.from_dict(d["supports"])
        st.history = [tuple(e) for e in d["history"]]
        st.choices = dict(d["choices"])
        st.trails = {k: [tuple(p) for p in v] for k, v in d["trails"].items()}
        st.game_over, st.over_reason = d["game_over"], d["over_reason"]
        return st
