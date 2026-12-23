"""
One campaign battle: the bridge between CampaignState and the tactics engine (units.Unit, map_engine.ChapterMap,
combat.resolve_combat, enemy_ai.plan_enemy_turn).

    b = Battle(state)                     # this chapter's variant for the army's current route
    b.player / b.enemy / b.ally / b.npc / b.neutral   lists of units.Unit
    turn loop:  player acts (UI or b.autoplay_player())
                b.end_player_phase()      escapes, seize, support points
                b.ally_phase()            allied units act (headless)
                b.begin_enemy_phase()     reinforcements; returns the enemies to act, in order
                b.plan(unit)              one enemy's plan (flee / hold / attack / move)
                b.end_turn()              defend, hold, survive; turn += 1
    b.result is None while the battle runs, then "win" or "lose".
    b.outcome() -> campaign.state.Outcome

Teams: player, enemy, ally (fights the enemy, moved by the AI), npc (defend: stands still, enemies target it),
neutral (stands still; attacking one turns its whole faction hostile for the battle). Escort NPCs are on the
player team so the player moves them; they carry no weapon.

Rules where the design is silent (DECISION, listed in markdown/CAMPAIGN_BUILD_PLAN.md):
    - lost battle = every deployed lord fell, or the protected NPCs / tiles were lost. Nothing is committed;
      the save mode decides the restart.
    - reinforcement group d arrives at the start of the enemy phase of turn 1 + 2d; the last group stays home
      while its faction is at 25 strength or less.
    - 'g' guards and the boss hold their ground until an opponent is in reach.
    - escape: every living deployed lord and at least min(4, deployed units still alive) leave by the far exit.
    - hold: checked at the end of every turn from turn N on.
    - capture: the boss yields at 30% HP or less; killing it turns the objective into rout and no capture.
    - talk: the candidate fights for the enemy until a unit beside it talks (a lord, or the candidate's house).
"""
from __future__ import annotations

import heapq
import random
from collections import deque

import combat
import enemy_ai
import items
from map_engine import ChapterMap
from units import Unit

from campaign import atlas, classes, factions as fx, gear, mapfile, roster, skill_rules, supports as sp, terrain
from campaign.state import CampaignState, Outcome

BREAK_AT = 0.30
TALK_ROLES = "mkrc"


def enemy_level(chapter: int) -> int:
    """The line army's level for a chapter (player joins come in at roster.join_level = round(0.8 n))."""
    return max(1, round(0.72 * (chapter - 1)))


def _inventory(ids) -> list:
    out = []
    for i in ids:
        d = gear.combat_dict(i)
        if d is not None:
            out.append(d)
    return out


def make_unit(uid, name, t: classes.ClassT, team, x, y, level, stats, inv_ids) -> Unit:
    u = Unit(uid=uid, name=name, unit_class=t.name.lower() if team != "player" else t.name.lower(),
             team=team, x=x, y=y, level=level, hp=stats["hp"], max_hp=stats["hp"],
             strength=stats["strength"], magic=stats["magic"], skill=stats["skill"], speed=stats["speed"],
             luck=stats["luck"], defence=stats["defence"], resistance=stats["resistance"],
             inventory=_inventory(inv_ids), equipped=0)
    u.mounted = t.mounted
    u.armoured = t.name.lower() in gear.ARMOURED
    u.movement = t.move
    u.growths = classes.growth_percent(t)
    u.campaign_key = ""
    u.faction = ""
    u.role = ""
    u.hold = False
    u.fleeing = False
    u.escaped = False
    u.noncombat = False
    return u


def objective_line(v, objective: str | None = None) -> str:
    """The one-line objective the player is shown for a variant."""
    o = objective or v.objective
    if o == "defend" and not v.npcs:
        return f"Keep the enemy off the marked ground until the end of turn {v.turns}."
    return {"rout": "Defeat or drive off every enemy.",
            "seize": "A lord ends a turn on the marked ground.",
            "hold": f"Hold every marked tile at the end of turn {v.turns}.",
            "defend": f"Keep them safe until the end of turn {v.turns}.",
            "escort": "Bring them to the far exit.",
            "escape": "Every lord leaves by the far exit.",
            "survive": f"Hold out until the end of turn {v.turns}.",
            "capture": "Bring their commander to yield."}.get(o, o)


def clusters(tiles) -> list:
    """4-connected groups of tiles."""
    left, out = set(tiles), []
    while left:
        seed = left.pop()
        group, q = {seed}, deque([seed])
        while q:
            x, y = q.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in left:
                    left.discard(n)
                    group.add(n)
                    q.append(n)
        out.append(sorted(group))
    return sorted(out)


class Battle:
    def __init__(self, state: CampaignState, chapter: int | None = None, deploy: list | None = None,
                 level_bonus: int = 0, seed: int | None = None):
        self.st = state
        self.n = chapter or state.chapter
        self.ch = atlas.chapter(self.n)
        self.v = state.variant(self.n)
        self.md = mapfile.load(self.v.layout)
        self.rng = random.Random(seed if seed is not None else state.seed * 100 + self.n)
        self.map = ChapterMap(width=self.md.w, height=self.md.h, grid=self.md.key_grid(),
                              name=f"{self.n}. {self.ch.title}")
        self.turn = 1
        self.result: str | None = None
        self.reason = ""
        self.level_bonus = level_bonus
        self.player, self.enemy, self.ally, self.npc, self.neutral = [], [], [], [], []
        self.ais: dict[int, enemy_ai.EnemyAI] = {}
        self._uid = {"enemy": 1000, "ally": 2000, "npc": 3000, "neutral": 4000}
        self.boss: Unit | None = None
        self.captured = False
        self.killed, self.fled, self.flee_kills = {}, {}, {}
        self.boss_killer = ""
        self.talked: set = set()
        self.points: dict = {}
        self._targets_this_turn: dict = {}
        self.provoked: set = set()
        self.x_tiles = set(self.md.cells("X"))
        self.plunder = 0                       # gold taken by skills (Godot pays it out; Python has no gold)
        self._build_player(deploy)
        self._build_slots()
        self._build_npcs()
        self._build_talkers()
        self.exit = self._pick_exit()
        self.reinf = self._schedule()
        # the promoted classes' skills switch on only when someone on the field has one (campaign.skill_rules)
        combat.SKILL_BATTLE = self if any(getattr(u, "cskills", None) for u in self.player) else None

    # ─── setup ──────────────────────────────────────────────────────────────
    def _next_uid(self, team):
        self._uid[team] += 1
        return self._uid[team]

    def deploy_slots(self) -> list:
        return self.md.cells("P")

    def default_deploy(self) -> list:
        army = self.st.in_army()
        lords = [k for k in army if roster.BY_KEY[k].lord]
        rest = sorted((k for k in army if k not in lords), key=lambda k: -self.st.members[k].level)
        return (lords + rest)[:len(self.deploy_slots())]

    def _build_player(self, deploy):
        keys = deploy or self.default_deploy()
        slots = self.deploy_slots()
        for i, (k, (x, y)) in enumerate(zip(keys, slots)):
            self.player.append(self.player_unit(k, x, y))

    def player_unit(self, key, x, y) -> Unit:
        c = roster.BY_KEY[key]
        m = self.st.members.get(key)
        # the base class of the line held now, which may not be the first (State.reclass)
        t = classes.PLAYER[skill_rules.book()[m.cls]["line"] if m is not None and m.cls else c.cls]
        if m is None:      # a talk candidate fighting on the player side for the rest of the battle
            lvl = roster.join_level(self.n)
            stats, inv = classes.stats_at(t, lvl), [gear.weapon_for(t.weapon, self.n)]
        else:
            lvl, stats, inv = m.level, dict(m.stats), list(m.inventory)
        u = make_unit(roster.CHARACTERS.index(c) + 1, c.name, t, "player", x, y, lvl, stats, inv)
        if m is not None and m.cls and m.cls != c.cls:   # a promoted class moves, rides, grows and fights its own way
            skill_rules.dress(u, m.cls, self.md.terrain)
        u.exp = m.exp if m else 0
        u.campaign_key = key
        u.lord = c.lord
        u.portrait = c.portrait
        sup = self.st.supports
        u.support_bonus_fn = lambda me, ally: sup.bonuses(me.campaign_key, getattr(ally, "campaign_key", ""))
        return u

    def _side_of(self, x, y):
        zone = self.md.zone_of(x, y)
        for z, f, role in self.v.sides:
            if z == zone:
                return f, self.st.factions.role_for(f, role)
        return self.v.enemy, "enemy"

    def _spawn(self, faction, role_char, team, x, y, archetype=None, bonus=0, name=None) -> Unit:
        f = fx.FACTIONS[faction]
        arch = archetype or f.pack.get(role_char, "soldier")
        t = classes.ENEMY[arch]
        lvl = max(1, enemy_level(self.n) + self.st.factions.level_offset(faction) + self.level_bonus)
        u = make_unit(self._next_uid(team), name or f"{t.name.title()}", t, team, x, y, lvl,
                      classes.stats_at(t, lvl, bonus), [gear.weapon_for(t.weapon, self.n)])
        u.faction, u.role = faction, role_char
        u.hold = role_char in ("g", "B")
        bucket = {"enemy": self.enemy, "ally": self.ally, "neutral": self.neutral, "npc": self.npc}[team]
        bucket.append(u)
        if team in ("enemy", "ally"):
            beh = {"h": "support", "g": "defensive", "B": "defensive", "k": "aggressive"}.get(role_char, "standard")
            self.ais[u.uid] = enemy_ai.create_ai(u.uid, beh)
        return u

    def _build_slots(self):
        for x, y, ch in self.md.enemy_slots():
            fac, role = self._side_of(x, y)
            team = {"enemy": "enemy", "ally": "ally"}.get(role, "neutral")
            if ch == "B" and team == "enemy" and self.boss is None:
                b = fx.BOSSES.get(self.v.boss)
                if b:
                    self.boss = self._spawn(b.faction if b.faction in fx.FACTIONS else fac, "B", "enemy", x, y,
                                            b.archetype, b.bonus, b.name)
                else:
                    # Act 1's first captains are line soldiers: the starting army has no answer to armour yet.
                    arch = fx.FACTIONS[fac].pack["m"] if self.n < 5 else None
                    self.boss = self._spawn(fac, "B", "enemy", x, y, arch, bonus=1 if self.n < 5 else 2,
                                            name=f"Captain of {fx.FACTIONS[fac].name}")
                self.boss.is_boss = True
                continue
            self._spawn(fac, ch, team, x, y)
        ally_fac = self.v.ally or "crown"
        for i, (x, y) in enumerate(self.md.cells("a")):
            self._spawn(ally_fac, "mrhm"[i % 4], "ally", x, y)

    def _build_npcs(self):
        kinds = list(self.v.npcs)
        cells = self.md.cells("n")
        if not kinds:
            return
        escort = self.v.objective == "escort"
        for i, (x, y) in enumerate(cells[:len(kinds)]):
            kind = kinds[i]
            hp = classes.NONCOMBAT_HP.get(kind, 14)
            t = classes.ClassT(kind, "", (hp, 0, 0, 3, 4, 3, 2, 2), (0,) * 8, 4 if kind == "cart" else 5)
            team = "player" if escort else "npc"
            u = make_unit(self._next_uid("npc"), kind.title(), t, team, x, y, 1,
                          classes.stats_at(t, 1), [])
            u.noncombat = True
            u.campaign_key = ""
            u.role = "n"
            (self.player if escort else self.npc).append(u)

    def _build_talkers(self):
        """Talk candidates take the place of the enemy nearest the map's centre of enemy slots."""
        self.talk_units = {}
        cands = self.st.talk_candidates(self.st.route_key(self.n))
        pool = [u for u in self.enemy if u.role in TALK_ROLES and not u.is_boss]
        for key in cands:
            if not pool:
                break
            u = pool.pop(self.rng.randrange(len(pool)))
            c = roster.BY_KEY[key]
            t = classes.PLAYER[c.cls]
            lvl = roster.join_level(self.n)
            s = classes.stats_at(t, lvl)
            u.name, u.unit_class = c.name, t.name.lower()
            u.max_hp = u.hp = s["hp"]
            for k in ("strength", "magic", "skill", "speed", "luck", "defence", "resistance"):
                setattr(u, k, s[k])
            u.inventory, u.equipped = _inventory([gear.weapon_for(t.weapon, self.n)]), 0
            u.mounted, u.movement, u.level = t.mounted, t.move, lvl
            u.armoured = t.name.lower() in gear.ARMOURED
            u.talk_key = key
            self.talk_units[key] = u

    def _pick_exit(self):
        z = self.md.cells("Z")
        if not z:
            return set()
        groups = clusters(z)
        if self.v.objective == "escort" and self.md.cells("n"):
            starts = self.md.cells("n")
        else:
            starts = self.deploy_slots()
        cx = sum(p[0] for p in starts) / len(starts)
        cy = sum(p[1] for p in starts) / len(starts)
        far = max(groups, key=lambda g: min(abs(x - cx) + abs(y - cy) for x, y in g))
        return set(far)

    def _schedule(self) -> dict:
        groups = self.md.reinforcements()
        if not groups:
            return {}
        last = max(groups)
        out = {}
        for d, cells in sorted(groups.items()):
            if d == last and len(groups) > 1 and self.st.factions.drops_last_wave(self.v.enemy):
                continue
            out[1 + 2 * d] = [(x, y, "mrmk"[i % 4]) for i, (x, y) in enumerate(cells)]
        return out

    # ─── queries ────────────────────────────────────────────────────────────
    def all_units(self) -> list:
        return self.player + self.enemy + self.ally + self.npc + self.neutral

    def living(self, units) -> list:
        return [u for u in units if u.is_alive and u.hp > 0 and not u.escaped]

    def lords_on_field(self) -> list:
        return [u for u in self.living(self.player) if getattr(u, "lord", False)]

    def opponents(self, u) -> list:
        if u.team == "enemy":
            return self.living(self.player + self.ally + self.npc)
        if u.team in ("player", "ally"):
            return self.living(self.enemy)
        return []

    def can_talk(self, speaker, target) -> bool:
        key = getattr(target, "talk_key", "")
        if not key or target.team != "enemy" or speaker.team != "player" or speaker.noncombat:
            return False
        if abs(speaker.x - target.x) + abs(speaker.y - target.y) != 1:
            return False
        c = roster.BY_KEY[key]
        if not c.lord:
            return True
        sk = speaker.campaign_key
        return getattr(speaker, "lord", False) or (sk and roster.BY_KEY[sk].house == c.house)

    def talk(self, speaker, target) -> bool:
        if not self.can_talk(speaker, target):
            return False
        self.enemy.remove(target)
        self.ais.pop(target.uid, None)
        target.team = "player"
        target.campaign_key = target.talk_key
        target.lord = roster.BY_KEY[target.talk_key].lord
        target.moved = target.attacked = True
        sup = self.st.supports
        target.support_bonus_fn = lambda me, ally: sup.bonuses(me.campaign_key, getattr(ally, "campaign_key", ""))
        self.player.append(target)
        self.talked.add(target.talk_key)
        speaker.moved = speaker.attacked = True
        return True

    def visible(self) -> set | None:
        """Tiles the player can see under fog or night; None when the map is clear."""
        if "fog" not in self.v.flags and "night" not in self.v.flags:
            return None
        seen = set()
        lights = []
        if "night" in self.v.flags:
            lights = [(x, y) for y, row in enumerate(self.md.terrain) for x, c in enumerate(row) if c in "HF"]
        for ox, oy, r in [(u.x, u.y, 3) for u in self.living(self.player + self.ally)] + \
                         [(x, y, 1) for x, y in lights]:
            for dy in range(-r, r + 1):
                for dx in range(-(r - abs(dy)), r - abs(dy) + 1):
                    if self.map.in_bounds(ox + dx, oy + dy):
                        seen.add((ox + dx, oy + dy))
        return seen

    def terrain_at(self, x, y):
        t = self.map.ter(x, y)
        return (t.def_bonus, t.avo_bonus) if t else (0, 0)

    def adjacent(self, x, y, team, exclude=()):
        return [u for u in self.living(self.all_units()) if u.team == team and u not in exclude
                and abs(u.x - x) + abs(u.y - y) == 1]

    def objective_text(self) -> str:
        return objective_line(self.v, self.objective)

    # ─── combat bookkeeping ─────────────────────────────────────────────────
    def fight(self, attacker, defender, weather=None) -> dict:
        """Resolve one fight with supports and terrain, and record what it means for the campaign."""
        t_def, t_avo = self.terrain_at(defender.x, defender.y)
        a_def, a_avo = self.terrain_at(attacker.x, attacker.y)
        a_sup = self.adjacent(attacker.x, attacker.y, attacker.team, (attacker, defender))
        d_sup = self.adjacent(defender.x, defender.y, defender.team, (attacker, defender))
        was_fleeing = defender.fleeing
        res = combat.resolve_combat(attacker, defender, t_def, t_avo, chapter=self.n, weather_effect=weather,
                                    attacker_supporters=a_sup, defender_supporters=d_sup,
                                    atk_terrain_def=a_def, atk_terrain_avo=a_avo, ctx=combat.SKILL_BATTLE)
        self.after_fight(attacker, defender, res, was_fleeing, d_sup)
        if combat.SKILL_BATTLE is not None:
            skill_rules.after_fight(self, attacker, defender)
        return res

    def after_fight(self, attacker, defender, res, was_fleeing=False, d_sup=()):
        if defender.team == "neutral" and attacker.team == "player":
            self._provoke(defender.faction)
        for u, alive in ((defender, res["defender_alive"]), (attacker, res["attacker_alive"])):
            if alive:
                continue
            if u.team == "enemy":
                self.killed[u.faction] = self.killed.get(u.faction, 0) + 1
                killer = attacker if u is defender else defender
                if (u is defender and was_fleeing) and killer.campaign_key:
                    self.flee_kills[killer.campaign_key] = self.flee_kills.get(killer.campaign_key, 0) + 1
                if u is self.boss:
                    self.boss_killer = killer.campaign_key
                    if self.v.objective == "capture":
                        self.v_objective = "rout"
        # supports: two partners hitting the same foe this turn, and partners covering the one attacked
        if attacker.team == "player" and attacker.campaign_key:
            for other in sorted(self._targets_this_turn.get(defender.uid, ())):
                if other != attacker.campaign_key:
                    self._points(attacker.campaign_key, other, sp.SAME_TARGET)
            self._targets_this_turn.setdefault(defender.uid, set()).add(attacker.campaign_key)
        if defender.team == "player" and defender.campaign_key:
            for s in d_sup:
                if s.campaign_key:
                    self._points(defender.campaign_key, s.campaign_key, sp.COVER)
        if self.boss is defender and self.v.objective == "capture" and res["defender_alive"] \
                and defender.hp <= BREAK_AT * defender.max_hp:
            self.captured = True
            self.boss_killer = attacker.campaign_key if attacker.team == "player" else ""
            self._win("the commander yields")
        self.check_now()

    def _provoke(self, faction):
        if faction in self.provoked:
            return
        self.provoked.add(faction)
        self.st.factions.shift(faction, 0, -1)
        for u in list(self.neutral):
            if u.faction == faction:
                self.neutral.remove(u)
                u.team = "enemy"
                self.enemy.append(u)
                self.ais[u.uid] = enemy_ai.create_ai(u.uid, "standard")

    def _points(self, a, b, n):
        k = (a, b) if a < b else (b, a)
        self.points[k] = self.points.get(k, 0) + n

    # ─── phases ─────────────────────────────────────────────────────────────
    @property
    def objective(self) -> str:
        return getattr(self, "v_objective", self.v.objective)

    def _win(self, why):
        if self.result is None:
            self.result, self.reason = "win", why

    def _lose(self, why):
        if self.result is None:
            self.result, self.reason = "lose", why

    def check_now(self):
        """Checks that can end the battle at any moment."""
        if self.result:
            return
        deployed_lords = [u for u in self.player if getattr(u, "lord", False)]
        if deployed_lords and not any(u.is_alive and u.hp > 0 for u in deployed_lords):
            return self._lose("every lord on the field has fallen")
        if not self.living([u for u in self.player if not u.noncombat]) and \
                not any(u.escaped for u in self.player):
            return self._lose("the army is gone")
        o = self.objective
        if o in ("defend",) and self.v.npcs and not self.living(self.npc):
            return self._lose("the people you came to protect are dead")
        if o == "escort" and not self.living([u for u in self.player if u.noncombat]) \
                and not any(u.escaped for u in self.player if u.noncombat):
            return self._lose("nobody was brought out")
        if o in ("rout", "capture") and not self.living(self.enemy) and not self._waves_left():
            self._win("the field is clear")

    def _waves_left(self) -> bool:
        return any(t > self.turn for t in self.reinf)

    def end_player_phase(self):
        """Escapes, seize, and the support points for partners ending the phase side by side."""
        live = self.living(self.player)
        for u in live:
            if (u.x, u.y) in self.exit and self.objective in ("escape", "escort"):
                if self.objective == "escape" or u.noncombat:
                    u.escaped = True
        o = self.objective
        if o == "seize" and any((u.x, u.y) in self.x_tiles for u in self.lords_on_field()):
            self._win("the objective is taken")
        if o == "escape":
            lords = [u for u in self.player if getattr(u, "lord", False) and u.is_alive and u.hp > 0]
            gone = [u for u in self.player if u.escaped and not u.noncombat]
            # the dead cannot leave: count only those still standing or already out, or the battle could never end
            need = min(4, len([u for u in self.player if not u.noncombat and u.is_alive and u.hp > 0]))
            if lords and all(u.escaped for u in lords) and len(gone) >= need:
                self._win("the army is through")
        if o == "escort":
            ns = [u for u in self.player if u.noncombat]
            if ns and all(u.escaped or not u.is_alive for u in ns) and any(u.escaped for u in ns):
                self._win("they are through")
        keyed = [u for u in live if u.campaign_key and not u.escaped]
        for i, a in enumerate(keyed):
            for b in keyed[i + 1:]:
                if abs(a.x - b.x) + abs(a.y - b.y) == 1:
                    self._points(a.campaign_key, b.campaign_key, sp.ADJACENT_TURN)
        for u in self.player:
            u.moved = u.attacked = False
        self.check_now()

    def ally_phase(self, weather=None) -> list:
        log = []
        for u in self.living(self.ally):
            if self.result:
                break
            log += self.execute(u, self._ai_plan(u, self.ais[u.uid], weather), weather)
        return log

    def _ai_plan(self, u, ai, weather=None) -> dict:
        """The shared AI, except that a staff user mends friends and never swings the staff at anybody."""
        everyone = self.living(self.all_units())
        if not self._is_staff(u):
            return enemy_ai.plan_enemy_turn(u, ai, self.opponents(u), self.map, everyone, self.n, weather)
        spots = [(u.x, u.y)] if u.hold else sorted(self.map.reachable(u, everyone) | {(u.x, u.y)})
        best = None
        for a in everyone:
            if a is u or a.team != u.team or a.hp >= 0.7 * a.max_hp:
                continue
            for x, y in spots:
                d = abs(a.x - x) + abs(a.y - y)
                key = (a.hp / a.max_hp, -d, (x, y))
                if 1 <= d <= 2 and (best is None or key < best[0]):
                    best = (key, a, (x, y))
        plan = {"kind": "idle", "dest": None, "target": None, "atk_supporters": [], "def_supporters": [], "reason": ""}
        if best:
            return dict(plan, kind="heal", dest=best[2], target=best[1], reason="heal")
        return enemy_ai.plan_enemy_turn(u, ai, self.opponents(u), self.map, everyone, self.n, weather, attack=False)

    def _mend(self, units) -> None:
        """Forts and houses give back a share of HP to whoever starts a phase on them."""
        for u in self.living(units):
            heal = terrain.BY_CHAR[self.md.terrain[u.y][u.x]].heal
            if heal:
                u.hp = min(u.max_hp, u.hp + max(1, u.max_hp * heal // 100))
        if combat.SKILL_BATTLE is not None:            # ailments wear off, phase skills (campaign.skill_rules)
            for u in self.living(units):
                skill_rules.tick(self, u)

    def begin_enemy_phase(self) -> list:
        """Spawn this turn's reinforcements; returns the enemies to act, in order."""
        self._mend(self.enemy)
        for x, y, role in self.reinf.pop(self.turn, []):
            if any(u.x == x and u.y == y for u in self.living(self.all_units())):
                continue
            u = self._spawn(self.v.enemy, role, "enemy", x, y)
            u.moved = True          # they arrive; they act next turn
        self._targets_this_turn = {}
        return [u for u in self.living(self.enemy) if not u.moved]

    def plan(self, u, weather=None) -> dict:
        """One enemy's move: flee at the breakpoint, hold if a guard, else the shared AI."""
        idle = {"kind": "idle", "dest": None, "target": None, "atk_supporters": [], "def_supporters": [],
                "reason": ""}
        brk = "breakpoint" in self.v.flags and u is not self.boss
        if brk and u.hp <= BREAK_AT * u.max_hp and not getattr(u, "talk_key", ""):
            u.fleeing = True
        if u.fleeing:
            if self._on_edge(u.x, u.y):
                return dict(idle, kind="leave", reason="flees the field")
            moves = self.map.reachable(u, self.living(self.all_units())) | {(u.x, u.y)}
            dest = min(moves, key=lambda p: (self._edge_dist(*p), p))
            return dict(idle, kind="move", dest=dest, reason="flees") if dest != (u.x, u.y) else idle
        ai = self.ais.get(u.uid) or self.ais.setdefault(u.uid, enemy_ai.create_ai(u.uid, "standard"))
        p = self._ai_plan(u, ai, weather)
        if p["kind"] == "move" and u.hold and self.objective not in ("defend", "survive"):
            return idle
        return p

    def _on_edge(self, x, y):
        return x in (0, self.md.w - 1) or y in (0, self.md.h - 1)

    def _edge_dist(self, x, y):
        return min(x, y, self.md.w - 1 - x, self.md.h - 1 - y)

    def execute(self, u, plan, weather=None) -> list:
        """Carry out a plan instantly (headless, and the ally phase in the UI)."""
        if plan["kind"] == "idle":
            return []
        if plan["kind"] == "leave":
            u.escaped = True
            u.is_alive = False
            self.fled[u.faction] = self.fled.get(u.faction, 0) + 1
            self.check_now()
            return [f"{u.name} flees the field"]
        u.x, u.y = plan["dest"]
        log = []
        if plan["kind"] == "heal":
            t = plan["target"]
            t.hp = min(t.max_hp, t.hp + 10 + u.magic)
            return [f"{u.name} heals {t.name}"]
        if plan["kind"] == "attack" and plan["target"] is not None:
            t = plan["target"]
            if t.is_alive and t.hp > 0:
                res = self.fight(u, t, weather)
                log += res["log"]
                if t.team == "player":
                    combat.apply_exp(t, res["exp_defender"])
                if u.team == "player":
                    combat.apply_exp(u, res["exp_attacker"])
        return log

    def end_turn(self):
        """After the enemy phase: timed objectives, then the next turn."""
        o, n = self.objective, self.v.turns
        for u in self.enemy:
            u.moved = u.attacked = False
        if self.result is None and o == "defend" and self.x_tiles and not self.v.npcs:
            if any((u.x, u.y) in self.x_tiles for u in self.living(self.enemy)):
                self._lose("the line is broken")
        if self.result is None and n and self.turn >= n:
            if o in ("defend", "survive"):
                self._win("they held")
            elif o == "hold" and all(any(u.x == x and u.y == y for u in self.living(self.player))
                                     for x, y in self.x_tiles):
                self._win("the ground is held")
        self.check_now()
        self.turn += 1
        for side in (self.player, self.ally, self.npc):    # side by side, as Godot does
            self._mend(side)

    # ─── result ─────────────────────────────────────────────────────────────
    def outcome(self) -> Outcome:
        out = Outcome(won=self.result == "win", turns=self.turn, captured=self.captured)
        out.npcs_alive = all(u.is_alive for u in self.npc + [u for u in self.player if u.noncombat])
        for u in self.player:
            k = u.campaign_key
            if not k or k in self.talked and k not in self.st.members:
                continue
            if not u.is_alive or u.hp <= 0:
                out.dead.append(k)
                continue
            out.units[k] = dict(level=u.level, exp=u.exp,
                                stats=dict(hp=u.max_hp, strength=u.strength, magic=u.magic, skill=u.skill,
                                           speed=u.speed, luck=u.luck, defence=u.defence,
                                           resistance=u.resistance),
                                inventory=[d["item_id"] for d in u.inventory if d.get("item_id")])
        out.talked = {k for k in self.talked
                      if any(u.campaign_key == k and u.is_alive and u.hp > 0 for u in self.player)}
        out.killed, out.fled, out.flee_kills = dict(self.killed), dict(self.fled), dict(self.flee_kills)
        out.boss_killer = self.boss_killer
        out.support_points = [(a, b, p) for (a, b), p in self.points.items()]
        return out

    # ─── suspend ────────────────────────────────────────────────────────────
    _UNIT_FIELDS = ("uid", "name", "unit_class", "team", "x", "y", "level", "hp", "max_hp", "strength", "magic",
                    "skill", "speed", "luck", "defence", "resistance", "exp", "is_alive", "moved", "attacked",
                    "equipped", "status", "status_turns", "is_boss", "mounted", "armoured", "movement", "growths",
                    "campaign_key", "faction", "role", "hold", "fleeing", "escaped", "noncombat", "lord",
                    "talk_key", "portrait", "cls", "ailments")

    def snapshot(self) -> dict:
        """Everything needed to resume this battle mid-turn (suspend saves)."""
        units = []
        for u in self.all_units():
            d = {k: getattr(u, k, None) for k in self._UNIT_FIELDS}
            d["inventory"] = [[i.get("item_id"), i.get("uses")] for i in u.inventory]
            units.append(d)
        return dict(chapter=self.n, turn=self.turn, result=self.result, reason=self.reason,
                    captured=self.captured, killed=self.killed, fled=self.fled, flee_kills=self.flee_kills,
                    boss_killer=self.boss_killer, talked=sorted(self.talked), provoked=sorted(self.provoked),
                    points=[[a, b, p] for (a, b), p in self.points.items()],
                    reinf={str(k): v for k, v in self.reinf.items()},
                    objective=getattr(self, "v_objective", None),
                    boss=self.boss.uid if self.boss else None, units=units,
                    level_bonus=self.level_bonus, uid=self._uid)

    @classmethod
    def restore(cls, state: CampaignState, snap: dict) -> "Battle":
        b = cls(state, snap["chapter"], level_bonus=snap.get("level_bonus", 0))
        b.player, b.enemy, b.ally, b.npc, b.neutral = [], [], [], [], []
        b.ais = {}
        for d in snap["units"]:
            t = classes.ClassT(d["unit_class"], "", (1,) * 8, (0,) * 8, d["movement"] or 5, bool(d["mounted"]))
            u = make_unit(d["uid"], d["name"], t, d["team"], d["x"], d["y"], d["level"],
                          {k: d[k] for k in ("strength", "magic", "skill", "speed", "luck", "defence",
                                             "resistance")} | {"hp": d["max_hp"]}, [])
            for k in cls._UNIT_FIELDS:
                if d.get(k) is not None or k in ("status",):
                    setattr(u, k, d.get(k))
            inv = []
            for iid, uses in d["inventory"]:
                c = gear.combat_dict(iid) if iid else None
                if c is not None:
                    if uses is not None:
                        c["uses"] = uses
                    inv.append(c)
            u.inventory = inv
            if getattr(u, "cls", "") and skill_rules.book().get(u.cls, {}).get("tier"):
                skill_rules.dress(u, u.cls, b.md.terrain)       # skills, reach and paths of a promoted class
            if u.team == "player" and u.campaign_key:
                sup = state.supports
                u.support_bonus_fn = lambda me, ally: sup.bonuses(me.campaign_key, getattr(ally, "campaign_key", ""))
            {"player": b.player, "enemy": b.enemy, "ally": b.ally, "npc": b.npc,
             "neutral": b.neutral}[u.team].append(u)
            if u.team in ("enemy", "ally"):
                beh = {"h": "support", "g": "defensive", "B": "defensive", "k": "aggressive"}.get(u.role, "standard")
                b.ais[u.uid] = enemy_ai.create_ai(u.uid, beh)
            if snap["boss"] == u.uid:
                b.boss = u
        b.turn, b.result, b.reason, b.captured = snap["turn"], snap["result"], snap["reason"], snap["captured"]
        b.killed, b.fled, b.flee_kills = dict(snap["killed"]), dict(snap["fled"]), dict(snap["flee_kills"])
        b.boss_killer, b.talked, b.provoked = snap["boss_killer"], set(snap["talked"]), set(snap["provoked"])
        b.points = {(a, c): p for a, c, p in snap["points"]}
        b.reinf = {int(k): [tuple(x) for x in v] for k, v in snap["reinf"].items()}
        if snap["objective"]:
            b.v_objective = snap["objective"]
        b.talk_units = {u.talk_key: u for u in b.enemy if getattr(u, "talk_key", "")}
        b._uid = dict(snap["uid"])
        combat.SKILL_BATTLE = b if any(getattr(u, "cskills", None) for u in b.player) else None
        return b

    # ─── headless play ──────────────────────────────────────────────────────
    def _field(self, goals, mounted=False) -> dict:
        """Movement-cost distance to the nearest goal tile, ignoring units."""
        dist = {g: 0 for g in goals}
        heap = [(0, g) for g in goals]
        while heap:
            d, (x, y) = heapq.heappop(heap)
            if d > dist[(x, y)]:
                continue
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if not self.map.in_bounds(nx, ny):
                    continue
                c = terrain.cost(self.md.terrain[ny][nx], mounted)
                if c >= terrain.IMPASSABLE:
                    continue
                if d + c < dist.get((nx, ny), 1e9):
                    dist[(nx, ny)] = d + c
                    heapq.heappush(heap, (d + c, (nx, ny)))
        return dist

    def _goal_for(self, u):
        o = self.objective
        if o in ("escape",) or (o == "escort" and u.noncombat):
            return self.exit
        if o == "seize" and getattr(u, "lord", False):
            return self.x_tiles
        if o == "hold" and self.turn >= max(1, self.v.turns - 3):
            held = {(p.x, p.y) for p in self.living(self.player) if p is not u}
            free = self.x_tiles - held
            return free or None
        if o == "escort":
            ns = [p for p in self.living(self.player) if p.noncombat]
            return {(p.x, p.y) for p in ns} or None
        if o == "defend" and self.npc:
            return {(p.x, p.y) for p in self.living(self.npc)} or None
        return None

    def danger(self) -> dict:
        """Tile -> how many enemies could strike it next enemy phase (holders only reach what they stand by)."""
        out = {}
        everyone = self.living(self.all_units())
        for e in self.living(self.enemy):
            w = e.weapon
            if not w or w.get("type") == "staff":
                continue
            lo, hi = w.get("range", (1, 1))
            origins = {(e.x, e.y)} if e.hold else self.map.reachable(e, everyone) | {(e.x, e.y)}
            hit = set()
            for ox, oy in origins:
                for dy in range(-hi, hi + 1):
                    for dx in range(-(hi - abs(dy)), hi - abs(dy) + 1):
                        if lo <= abs(dx) + abs(dy):
                            hit.add((ox + dx, oy + dy))
            for t in hit:
                out[t] = out.get(t, 0) + 1
        return out

    def autoplay_player(self, weather=None) -> list:
        """A competent-enough stand-in for the player, used by the simulator."""
        log = []
        cache = {}
        danger = self.danger()
        order = sorted(self.living(self.player), key=lambda u: (u.noncombat, getattr(u, "lord", False),
                                                                 self._is_staff(u)))
        for u in order:
            if self.result or u.escaped or not u.is_alive:
                continue
            for e in self.living(self.enemy):
                if self.can_talk(u, e):
                    self.talk(u, e)
                    break
            if u.moved:
                continue
            if getattr(u, "cskills", None) and u.campaign_key:
                heal = self._switch(u)
                if heal:
                    log.append(heal)
                    continue
            if self._is_staff(u):
                heal = self._try_heal(u)
                if heal:
                    log.append(heal)
                    continue
            goal = self._goal_for(u)
            lord = getattr(u, "lord", False)
            careful = lord and u.hp < 0.5 * u.max_hp
            fighter = not u.noncombat and not self._is_staff(u) and not careful
            rushing = goal is not None and self.objective in ("escape", "seize") and lord
            if fighter and not rushing:
                ai = self.ais.setdefault(-u.uid, enemy_ai.create_ai(u.uid, "defensive" if lord else "standard"))
                p = enemy_ai.plan_enemy_turn(u, ai, self.opponents(u), self.map,
                                             self.living(self.all_units()), self.n, weather)
                if p["kind"] == "attack" and (not lord or danger.get(p["dest"], 0) <= 1):
                    log += self.execute(u, p, weather)
                    continue
                if goal is None:
                    foes = self.living(self.enemy)
                    hurtable = [e for e in foes
                                if combat.build_forecast(u, e, *self.terrain_at(e.x, e.y))["dmg"] > 0]
                    goal = {(e.x, e.y) for e in (hurtable or foes)} or None
            if goal is None:
                # staff users and the careful keep near the middle of the army
                others = [p for p in self.living(self.player) if p is not u and not p.noncombat]
                if not others:
                    continue
                cx = round(sum(p.x for p in others) / len(others))
                cy = round(sum(p.y for p in others) / len(others))
                goal = {(cx, cy)}
            key = (frozenset(goal), u.mounted)
            f = cache.get(key) or cache.setdefault(key, self._field(goal, u.mounted))
            moves = self.map.reachable(u, self.living(self.all_units())) | {(u.x, u.y)}
            weight = 8 if (lord or self._is_staff(u)) else 100 if u.noncombat else 2
            leaving = self.objective in ("escape", "escort") and goal is self.exit
            if not leaving and self.objective == "escort":
                moves = (moves - self.exit) or {(u.x, u.y)}      # keep the way out clear

            def cost(p):
                if leaving and p in self.exit:
                    return (-1, p)          # stepping out ends the danger
                return (f.get(p, 1e9) + weight * danger.get(p, 0), p)
            dest = min(moves, key=cost)
            u.x, u.y = dest
        return log

    @staticmethod
    def _is_staff(u) -> bool:
        w = u.weapon
        return bool(w) and w.get("type") == "staff"

    def _switch(self, u) -> str:
        """A promoted soldier with a staff and a weapon takes up the staff when someone needs mending, else the
        weapon (Godot's _auto_switch). Returns what it did, or "" to carry on with the weapon in hand."""
        usable = [w for w in u.inventory if skill_rules.usable(u, w)]
        staves = [w for w in usable if w["type"] == "staff"]
        arms = [w for w in usable if w["type"] != "staff"]
        if not staves or not arms:
            return ""
        held = list(u.inventory)
        u.inventory.remove(staves[0])
        u.inventory.insert(0, staves[0])
        plan = self._heal_plan(u)
        u.inventory[:] = held
        if plan:
            u.inventory.remove(staves[0])
            u.inventory.insert(0, staves[0])
            return self._heal(u, *plan)
        if self._is_staff(u):
            u.inventory.remove(arms[0])
            u.inventory.insert(0, arms[0])
        return ""

    def _heal_plan(self, u):
        """(patient, tile) for a staff user with skills: its whole reach, ailments too, from as far back as it may."""
        _, cleanse = skill_rules.heal_parts(u)
        lo, hi = u.weapon["range"]
        need = [a for a in self.living(self.player)
                if a is not u and (a.hp < 0.7 * a.max_hp or (cleanse and getattr(a, "ailments", None)))]
        need.sort(key=lambda a: a.hp / a.max_hp)
        for a in need:
            if lo <= abs(a.x - u.x) + abs(a.y - u.y) <= hi:
                return a, (u.x, u.y)
        spots = sorted(self.map.reachable(u, self.living(self.all_units())) | {(u.x, u.y)})
        for a in need:
            near = [p for p in spots if lo <= abs(a.x - p[0]) + abs(a.y - p[1]) <= hi]
            if near:
                return a, sorted(near, key=lambda p: -(abs(a.x - p[0]) + abs(a.y - p[1])))[0]
        return None

    def _heal(self, u, a, dest) -> str:
        u.x, u.y = dest
        plus, cleanse = skill_rules.heal_parts(u)
        a.hp = min(a.max_hp, a.hp + 10 + u.magic + plus)
        if cleanse:
            a.ailments = {}
        combat.apply_exp(u, 10)
        if u.campaign_key and a.campaign_key:
            self._points(u.campaign_key, a.campaign_key, sp.COVER)
        u.moved = True
        return f"{u.name} heals {a.name}"

    def _try_heal(self, u) -> str:
        if getattr(u, "cskills", None):
            plan = self._heal_plan(u)
            return self._heal(u, *plan) if plan else ""
        hurt = [a for a in self.adjacent(u.x, u.y, "player") if a.hp < 0.7 * a.max_hp]
        if not hurt:
            moves = self.map.reachable(u, self.living(self.all_units()))
            wounded = [a for a in self.living(self.player) if a is not u and a.hp < 0.7 * a.max_hp]
            for a in sorted(wounded, key=lambda a: a.hp / a.max_hp):
                spots = [(a.x + dx, a.y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                spots = [s for s in spots if s in moves]
                if spots:
                    u.x, u.y = spots[0]
                    hurt = [a]
                    break
        if not hurt:
            return ""
        a = min(hurt, key=lambda a: a.hp / a.max_hp)
        amt = 10 + u.magic
        a.hp = min(a.max_hp, a.hp + amt)
        combat.apply_exp(u, 10)
        if u.campaign_key and a.campaign_key:
            self._points(u.campaign_key, a.campaign_key, sp.COVER)
        u.moved = True
        return f"{u.name} heals {a.name}"

    def autoplay(self, max_turns: int = 40, weather=None) -> str:
        while self.result is None and self.turn <= max_turns:
            self.autoplay_player(weather)
            if self.result:
                break
            self.end_player_phase()
            if self.result:
                break
            self.ally_phase(weather)
            for u in self.begin_enemy_phase():
                if self.result:
                    break
                if u.is_alive and u.hp > 0:
                    self.execute(u, self.plan(u, weather), weather)
            if self.result:
                break
            self.end_turn()
        if self.result is None:
            self._lose("out of time")
        return self.result
