"""
enemy_ai.py - Complete enemy tactical AI system

Handles enemy unit decision-making including:
- Threat assessment (evaluating danger)
- Target selection (who to attack)
- Movement decisions (where to position)
- Tactical adaptation (changing strategy if losing)
- Commander coordination (group behavior)
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from enum import Enum
import random


class AIBehavior(Enum):
    """AI personality types"""
    STANDARD = "standard"       # Balanced offense/defense
    AGGRESSIVE = "aggressive"   # Prioritize damage
    DEFENSIVE = "defensive"     # Prioritize survival
    SUPPORT = "support"         # Help allies
    COMMANDER = "commander"     # Direct troops


class ThreatLevel(Enum):
    """How dangerous a unit is"""
    CRITICAL = 4       # Can one-shot this unit
    HIGH = 3           # Can deal heavy damage
    MEDIUM = 2         # Normal threat
    LOW = 1            # Weak threat
    NONE = 0           # No threat


@dataclass
class ThreatAssessment:
    """Unit threat evaluation"""
    target_unit_id: int
    threat_level: ThreatLevel
    damage_this_turn: int       # Expected damage if attacked
    damage_per_turn: int        # Sustained damage
    is_healer: bool
    is_ranged: bool
    distance_to_unit: int
    # FIXED — added so _move_toward() has an actual position to path
    # toward. Every _movement_*() method that calls _move_toward() was
    # passing target.target_unit_id (a bare int) where a (x, y) tuple
    # was expected -- a real, previously-dormant TypeError crash, never
    # triggered before because nothing anywhere called this AI system at
    # all until enemy turns were wired into tactics_mode.py's update().
    x: int
    y: int


@dataclass
class MovementDecision:
    """Chosen movement for unit"""
    destination: tuple[int, int]
    reason: str  # "attack", "defend", "support", "regroup"
    confidence: float  # 0.0-1.0


class EnemyAI:
    """
    Tactical AI for enemy units.
    
    Decision tree:
    1. Assess threats (what can hurt me?)
    2. Select target (who should I attack?)
    3. Calculate position (where should I move?)
    4. Adapt strategy (if losing, change approach)
    """
    
    def __init__(self, unit_id: int, ai_behavior: AIBehavior = AIBehavior.STANDARD):
        """Initialize AI for a unit"""
        self.unit_id = unit_id
        self.behavior = ai_behavior
        self.personality_aggression = self._aggression_from_behavior()
        self.memory = {}  # Track what happened last turn
    
    def _aggression_from_behavior(self) -> float:
        """Convert behavior to aggression multiplier (0.5-1.5)"""
        return {
            AIBehavior.STANDARD: 1.0,
            AIBehavior.AGGRESSIVE: 1.3,
            AIBehavior.DEFENSIVE: 0.7,
            AIBehavior.SUPPORT: 0.8,
            AIBehavior.COMMANDER: 1.0,
        }.get(self.behavior, 1.0)
    
    # ═══════════════════════════════════════════════════════════════════════
    # THREAT ASSESSMENT
    # ═══════════════════════════════════════════════════════════════════════
    
    def assess_threats(self, my_unit, all_enemy_units: list) -> list[ThreatAssessment]:
        """
        Evaluate all enemy units.
        Returns sorted list (highest threat first).
        """
        threats = []
        
        for enemy in all_enemy_units:
            if enemy.uid == my_unit.uid or not enemy.is_alive:
                continue
            
            # Calculate expected damage if I get hit
            expected_damage = self._calculate_expected_damage(my_unit, enemy)
            
            # Determine threat level
            threat_level = self._threat_level(my_unit, enemy, expected_damage)
            
            # Is unit a healer? (High priority to disable)
            is_healer = self._is_healer(enemy)
            
            # Is unit ranged? (Can attack from distance)
            is_ranged = self._is_ranged(enemy)
            
            # Distance to unit
            distance = self._calculate_distance(my_unit, enemy)
            
            threats.append(ThreatAssessment(
                target_unit_id=enemy.uid,
                threat_level=threat_level,
                damage_this_turn=expected_damage,
                damage_per_turn=expected_damage,  # Simplified
                is_healer=is_healer,
                is_ranged=is_ranged,
                distance_to_unit=distance,
                x=enemy.x,
                y=enemy.y,
            ))
        
        # Sort by threat (highest first)
        threats.sort(key=lambda t: (t.threat_level.value, -t.damage_this_turn), reverse=True)
        return threats
    
    def _calculate_expected_damage(self, my_unit, enemy_unit) -> int:
        """
        Most damage `enemy_unit` can deal me in one exchange, from the real
        combat forecast: weapon might, Magic for tomes, weapon triangle,
        statuses and doubling all count. 0 if it cannot hit me at all.
        (Was `strength - defence`, which ignored all of those.)
        """
        from combat import build_forecast
        fc = build_forecast(enemy_unit, my_unit)
        if fc["no_weapon"] or fc["hit"] <= 0:
            return 0
        return fc["dmg"] * (2 if fc["dbl"] else 1)

    # ═══════════════════════════════════════════════════════════════════════
    # ATTACK SCORING — which target, from which tile
    # ═══════════════════════════════════════════════════════════════════════

    def _weights(self) -> dict:
        """How much this personality values a kill, fears the counter, and
        wants good terrain to fight from."""
        return {
            AIBehavior.AGGRESSIVE: {"kill": 60, "caution": 0.4, "terrain": 0.3},
            AIBehavior.DEFENSIVE:  {"kill": 30, "caution": 1.6, "terrain": 1.2},
            AIBehavior.SUPPORT:    {"kill": 35, "caution": 1.2, "terrain": 0.8},
        }.get(self.behavior, {"kill": 40, "caution": 1.0, "terrain": 0.6})

    def score_attack(self, my_unit, target, pos: tuple, chapter_map=None,
                     all_units: list | None = None, weather_effect: dict | None = None) -> float:
        """Value of attacking `target` from tile `pos`, using the same
        forecast the player sees: expected damage dealt, chance to kill,
        expected damage and death risk from the counter, and the tile's
        defence/avoid. Higher is better."""
        from combat import build_forecast
        all_units = all_units or []
        ox, oy = my_unit.x, my_unit.y
        my_unit.x, my_unit.y = pos           # forecast as if standing on pos
        try:
            def terrain(x, y):
                t = chapter_map.ter(x, y) if chapter_map else None
                return (t.def_bonus, t.avo_bonus) if t else (0, 0)

            def adjacent(of):
                return [u for u in all_units
                        if u.team == of.team and u.uid != of.uid and u.is_alive and u.hp > 0
                        and abs(u.x - of.x) + abs(u.y - of.y) == 1]

            t_def, t_avo = terrain(target.x, target.y)
            a_def, a_avo = terrain(*pos)
            import combat
            fc = build_forecast(my_unit, target, t_def, t_avo, weather_effect,
                                adjacent(my_unit), adjacent(target), a_def, a_avo, combat.SKILL_BATTLE)
        finally:
            my_unit.x, my_unit.y = ox, oy

        if fc["no_weapon"]:
            return float("-inf")
        w = self._weights()
        strikes = (2 if fc["dbl"] else 1) + fc.get("times", 1) - 1     # a brave skill strikes the opening blow twice
        dealt = min(target.hp, _expected_damage(fc, strikes))
        p_kill = _kill_chance(fc["hit"], fc["dmg"], fc["crit"], strikes, target.hp)

        risk = 0.0
        if fc["can_counter"]:
            c = fc["counter"]
            c_strikes = 2 if c["dbl"] else 1
            survive = 1.0 - p_kill
            taken = min(my_unit.hp, _expected_damage(c, c_strikes)) * survive
            p_die = _kill_chance(c["hit"], c["dmg"], c["crit"], c_strikes, my_unit.hp) * survive
            risk = taken + 50 * p_die

        score = dealt + w["kill"] * p_kill - w["caution"] * risk
        score += w["terrain"] * (a_def * 2 + a_avo / 5)
        if self._is_healer(target):
            score += 8
        return score
    
    def _threat_level(self, my_unit, enemy_unit, expected_damage: int) -> ThreatLevel:
        """Categorize threat level"""
        # One-shot threat (damage > my HP)
        if expected_damage > my_unit.hp:
            return ThreatLevel.CRITICAL
        # Heavy damage (>50% HP)
        elif expected_damage > my_unit.hp * 0.5:
            return ThreatLevel.HIGH
        # Normal damage (>25% HP)
        elif expected_damage > my_unit.hp * 0.25:
            return ThreatLevel.MEDIUM
        # Light damage
        elif expected_damage > 0:
            return ThreatLevel.LOW
        else:
            return ThreatLevel.NONE
    
    def _is_healer(self, unit) -> bool:
        """Check if unit can heal"""
        # Includes both new (Chaplain/Savant/Templar) and legacy
        # (cleric/sage/paladin) names — player units use the new
        # historical class names now, but generic enemy mobs (see
        # maps.py) still use the old lowercase archetype strings.
        healer_classes = ["cleric", "sage", "paladin", "chaplain", "savant", "templar"]
        return unit.unit_class.lower() in healer_classes
    
    def _is_ranged(self, unit) -> bool:
        """Check if unit can attack from distance"""
        ranged_classes = ["archer", "mage", "sage", "yeoman", "thaumaturge", "savant"]
        return unit.unit_class.lower() in ranged_classes
    
    def _calculate_distance(self, unit1, unit2) -> int:
        """Manhattan distance between units"""
        return abs(unit1.x - unit2.x) + abs(unit1.y - unit2.y)
    
    # ═══════════════════════════════════════════════════════════════════════
    # TARGET SELECTION
    # ═══════════════════════════════════════════════════════════════════════
    
    def select_target(self, my_unit, threats: list[ThreatAssessment], 
                     within_range: list) -> Optional[int]:
        """
        Choose which enemy to attack.
        
        Priority:
        1. CRITICAL threat that I can reach
        2. Healer (disable support)
        3. Highest damage dealer
        4. Weakest unit (get a kill)
        """
        
        if not threats or not within_range:
            return None
        
        # Filter threats I can actually reach
        reachable_threats = [t for t in threats if t.target_unit_id in within_range]
        
        if not reachable_threats:
            return None
        
        # Priority 1: Critical threat I can reach
        for threat in reachable_threats:
            if threat.threat_level == ThreatLevel.CRITICAL:
                return threat.target_unit_id
        
        # Priority 2: Healer (disable enemy support)
        for threat in reachable_threats:
            if threat.is_healer:
                return threat.target_unit_id
        
        # Priority 3: High damage dealer
        for threat in reachable_threats:
            if threat.threat_level == ThreatLevel.HIGH:
                return threat.target_unit_id
        
        # Priority 4: Any threat (sorted by threat level)
        return reachable_threats[0].target_unit_id
    
    # ═══════════════════════════════════════════════════════════════════════
    # MOVEMENT DECISIONS
    # ═══════════════════════════════════════════════════════════════════════
    
    def decide_movement(self, my_unit, threats: list[ThreatAssessment],
                       available_moves: list[tuple[int, int]],
                       allies_nearby: dict, chapter_map=None) -> MovementDecision:
        """
        Decide where to move.
        
        Behavior varies by AI type:
        - AGGRESSIVE: Move toward highest threat
        - DEFENSIVE: Move to defensible terrain
        - SUPPORT: Move to protect vulnerable allies
        - COMMANDER: Move decisively toward the highest threat, same as
          AGGRESSIVE (FIXED — previously had no dedicated branch at all
          and silently fell through to STANDARD's fallback, which itself
          called the same random-tile placeholder DEFENSIVE used. This is
          still a placeholder, not real squad-coordination logic — that's
          a genuinely bigger feature, not attempted here — but it's a
          real, distinct choice now rather than an accidental omission.)
        - STANDARD: Balanced approach
        
        `chapter_map` is optional (kept backward-compatible with any
        caller that doesn't have map access) but needed for DEFENSIVE and
        STANDARD's fallback to actually consider real terrain rather than
        picking randomly — see _move_to_best_defense()'s docstring.
        """
        
        if not available_moves:
            return MovementDecision((my_unit.x, my_unit.y), "no_moves", 0.0)
        
        if self.behavior in (AIBehavior.AGGRESSIVE, AIBehavior.COMMANDER):
            return self._movement_aggressive(my_unit, threats, available_moves)
        elif self.behavior == AIBehavior.DEFENSIVE:
            return self._movement_defensive(my_unit, threats, available_moves, chapter_map)
        elif self.behavior == AIBehavior.SUPPORT:
            return self._movement_support(my_unit, threats, available_moves, allies_nearby)
        else:  # STANDARD
            return self._movement_balanced(my_unit, threats, available_moves, chapter_map)
    
    def _movement_aggressive(self, my_unit, threats: list[ThreatAssessment],
                            available_moves: list) -> MovementDecision:
        """Move toward strongest enemy"""
        if not threats:
            return MovementDecision(available_moves[0], "no_threats", 0.5)
        
        target = threats[0]  # Highest threat
        
        # Move toward target
        best_move = self._move_toward(
            (my_unit.x, my_unit.y),
            (target.x, target.y),
            available_moves
        )
        
        return MovementDecision(best_move, "attack", 0.9)
    
    def _movement_defensive(self, my_unit, threats: list[ThreatAssessment],
                           available_moves: list, chapter_map=None) -> MovementDecision:
        """Move to defensive terrain or away from threats"""
        # Find terrain with best defense
        best_move = self._move_to_best_defense(available_moves, chapter_map)
        
        return MovementDecision(best_move, "defend", 0.8)
    
    def _movement_support(self, my_unit, threats: list[ThreatAssessment],
                         available_moves: list, allies_nearby: dict) -> MovementDecision:
        """Move to protect vulnerable ally"""
        if not allies_nearby:
            return MovementDecision(available_moves[0], "regroup", 0.5)
        
        # Find weakest ally
        weakest_ally = min(
            allies_nearby.values(),
            key=lambda a: a.get("hp", 100)
        )
        
        # Move toward them
        best_move = self._move_toward(
            (my_unit.x, my_unit.y),
            weakest_ally.get("position"),
            available_moves
        )
        
        return MovementDecision(best_move, "support", 0.7)
    
    def _movement_balanced(self, my_unit, threats: list[ThreatAssessment],
                          available_moves: list, chapter_map=None) -> MovementDecision:
        """
        Balanced approach:
        - Move toward target if threat is critical
        - Move to defend if no good attack
        - Move to support if possible
        """
        
        # If critical threat, move toward it
        if threats and threats[0].threat_level == ThreatLevel.CRITICAL:
            target = threats[0]
            best_move = self._move_toward(
                (my_unit.x, my_unit.y),
                (target.x, target.y),
                available_moves
            )
            return MovementDecision(best_move, "critical_threat", 0.9)
        
        # Otherwise, move to good position
        best_move = self._move_to_best_defense(available_moves, chapter_map)
        return MovementDecision(best_move, "position", 0.6)
    
    def _move_toward(self, current_pos: tuple, target_pos: tuple,
                    available_moves: list) -> tuple:
        """Move one step closer to target"""
        if not available_moves:
            return current_pos
        
        # Find move that reduces distance most
        best_move = available_moves[0]
        best_distance = self._calculate_distance_tuple(best_move, target_pos)
        
        for move in available_moves:
            distance = self._calculate_distance_tuple(move, target_pos)
            if distance < best_distance:
                best_move = move
                best_distance = distance
        
        return best_move
    
    def _move_to_best_defense(self, available_moves: list, chapter_map=None) -> tuple:
        """
        Move to position with best defense.

        FIXED — was a literal placeholder (own comment said "Simplified:
        prefer positions with terrain bonus / TODO: Check terrain at each
        position") that just returned a uniformly random reachable tile,
        completely ignoring terrain. Confirmed via direct testing: this
        function is what both DEFENSIVE and STANDARD/COMMANDER's non-
        critical-threat fallback actually call, so "defensive" AI wasn't
        meaningfully different from random movement. map_engine.py's
        TerrainDef already has real def_bonus/avo_bonus fields (used
        elsewhere for combat terrain bonuses) — reused here rather than
        inventing a new scoring system. chapter_map is optional and
        defaults to the old random behavior if not provided, so this
        stays backward-compatible with any caller that doesn't have map
        access (there are none currently, but the signature change is
        additive, not breaking).
        """
        if chapter_map is None or not available_moves:
            return available_moves[random.randint(0, len(available_moves) - 1)]

        def terrain_score(pos):
            terrain = chapter_map.ter(*pos)
            if terrain is None:
                return -1
            return terrain.def_bonus + terrain.avo_bonus

        return max(available_moves, key=terrain_score)
    
    def _calculate_distance_tuple(self, pos1: tuple, pos2: tuple) -> int:
        """Distance between two (x, y) positions"""
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])
    
    # ═══════════════════════════════════════════════════════════════════════
    # STRATEGIC ADAPTATION
    # ═══════════════════════════════════════════════════════════════════════
    
    def adapt_strategy(self, my_unit, battle_state: dict) -> AIBehavior:
        """
        Change behavior if battle conditions change.
        
        - If losing heavily, switch to DEFENSIVE
        - If winning, switch to AGGRESSIVE
        - If low HP, DEFENSIVE
        - If high HP, AGGRESSIVE
        """
        
        team_hp_pct = battle_state.get("team_hp_percent", 0.5)
        my_hp_pct = my_unit.hp / max(my_unit.max_hp, 1)
        
        # If I'm critically wounded, get defensive
        if my_hp_pct < 0.3:
            return AIBehavior.DEFENSIVE
        
        # If team is losing, get defensive
        if team_hp_pct < 0.4:
            return AIBehavior.DEFENSIVE
        
        # If team is winning, press advantage
        if team_hp_pct > 0.7:
            return AIBehavior.AGGRESSIVE
        
        # Default to standard
        return AIBehavior.STANDARD
    
    def should_use_special_ability(self, my_unit, target_unit) -> bool:
        """
        Decide if special ability is worth using.
        
        Consider: cooldown, target value, HP cost
        """
        # Simplified: use ability if target is high value and ability available
        if target_unit.unit_class.lower() in ["cleric", "sage", "chaplain", "savant"]:
            return True  # High priority targets
        
        if target_unit.hp < my_unit.hp * 0.3:
            return True  # Low target can be finished
        
        return False
    
    # ═══════════════════════════════════════════════════════════════════════
    # COMMANDER AI (Coordinates groups)
    # ═══════════════════════════════════════════════════════════════════════
    
    def commander_directive(self, allied_units: list, enemy_units: list,
                           battle_state: dict) -> str:
        """
        As commander, issue directive to unit group.
        
        Returns: "attack", "defend", "regroup", "target_healer"
        """
        
        # Count healers (critical assets)
        enemy_healers = sum(
            1 for u in enemy_units
            if u.unit_class.lower() in ["cleric", "sage", "chaplain", "savant"]
        )
        
        if enemy_healers > 0:
            return "target_healer"
        
        # If outnumbered, regroup
        if len(allied_units) * 1.3 < len(enemy_units):
            return "regroup"
        
        # If ahead in numbers, attack
        if len(allied_units) > len(enemy_units) * 1.2:
            return "attack"
        
        # Otherwise, defend
        return "defend"


# ═══════════════════════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════

def create_ai(unit_id: int, behavior_string: str) -> EnemyAI:
    """Create AI from string behavior"""
    try:
        behavior = AIBehavior[behavior_string.upper()]
    except (KeyError, AttributeError):
        behavior = AIBehavior.STANDARD
    
    return EnemyAI(unit_id, behavior)


def get_ai_decision(ai: EnemyAI, my_unit, all_enemy_units: list,
                   available_moves: list, within_attack_range: list,
                   allies_nearby: dict = None, chapter_map=None) -> dict:
    """
    Complete AI turn decision.
    
    Returns dict with:
    - action: "move" or "attack"
    - target: unit_id to attack (if action=="attack")
    - destination: (x, y) to move to

    `allies_nearby`/`chapter_map` are optional, kept backward-compatible
    with any existing caller that only cares about targeting. FIXED —
    this used to always call decide_movement(..., {}) with a hardcoded
    empty dict, meaning SUPPORT behavior's real "move to protect the
    weakest ally" logic could never execute no matter what — it always
    took the empty-dict fallback branch instead. Confirmed via direct
    testing before this fix: a SUPPORT-behavior unit with real allies on
    the map still always returned reason="regroup", never "support".
    """
    
    # Step 1: Assess threats
    threats = ai.assess_threats(my_unit, all_enemy_units)
    
    # Step 2: Select target
    target_id = ai.select_target(my_unit, threats, within_attack_range)
    
    # Step 3: Decide movement
    movement = ai.decide_movement(my_unit, threats, available_moves,
                                   allies_nearby or {}, chapter_map)
    
    return {
        "action": "attack" if target_id is not None else "move",   # uid 0 is a valid target
        "target": target_id,
        "destination": movement.destination,
        "movement_reason": movement.reason,
    }


# ═══════════════════════════════════════════════════════════════════════════
# TURN EXECUTION — the missing piece connecting AI decisions to a real battle
# ═══════════════════════════════════════════════════════════════════════════
# FIXES a genuinely severe, previously-hidden bug: tactics_mode.py sets
# Phase.ENEMY when the player ends their turn, but nothing anywhere in the
# codebase ever handled that phase, and nothing anywhere called create_ai()/
# get_ai_decision() at all -- this whole file was completely unwired. The
# game would freeze in Phase.ENEMY indefinitely after the first player turn,
# regardless of how much AI logic existed here.


def _units_in_weapon_range(from_pos: tuple, weapon: dict, opposing_units: list) -> list:
    """Which opposing (alive) units are within `weapon`'s range of from_pos,
    using the same Manhattan-distance range check combat.py's own
    build_forecast()/resolve_combat() use for counter-attack eligibility --
    reused here rather than a second range-check formula."""
    if not weapon:
        return []
    min_r, max_r = weapon["range"]
    fx, fy = from_pos
    return [
        u for u in opposing_units
        if u.is_alive and min_r <= (abs(u.x - fx) + abs(u.y - fy)) <= max_r
    ]


def _expected_damage(fc: dict, strikes: int) -> float:
    """Average damage of `strikes` strikes with forecast numbers (crit = x3)."""
    return strikes * (fc["hit"] / 100) * fc["dmg"] * (1 + 2 * fc["crit"] / 100)


def _kill_chance(hit: int, dmg: int, crit: int, strikes: int, hp: int) -> float:
    """Chance that `strikes` strikes deal at least `hp` damage. Each strike
    misses, hits, or crits (x3); outcomes are enumerated exactly."""
    if dmg <= 0 or hp <= 0:
        return 1.0 if hp <= 0 else 0.0
    h, c = hit / 100, crit / 100
    outcomes = ((1 - h, 0), (h * (1 - c), dmg), (h * c, dmg * 3))
    dist = {0: 1.0}
    for _ in range(strikes):
        nxt: dict = {}
        for total, p in dist.items():
            for q, d in outcomes:
                if q > 0:
                    k = min(hp, total + d)
                    nxt[k] = nxt.get(k, 0.0) + p * q
        dist = nxt
    return dist.get(hp, 0.0)


def _best_attack(unit, ai: EnemyAI, opposing_units: list, candidate_positions,
                 chapter_map, all_units: list, weather_effect: dict | None = None):
    """Best (score, tile, target) over every tile the unit can reach and
    every target in range from it, scored with EnemyAI.score_attack().
    None if nothing is in range. Replaces the old rule of "the tile
    closest to the target", which walked 1-2 range casters into melee
    counters and ignored terrain."""
    if not unit.can_use_weapon():
        return None
    best = None
    for pos in sorted(candidate_positions):          # sorted: deterministic ties
        for target in _units_in_weapon_range(pos, unit.weapon, opposing_units):
            if target.hp <= 0:
                continue
            s = ai.score_attack(unit, target, pos, chapter_map, all_units, weather_effect)
            if best is None or s > best[0]:
                best = (s, pos, target)
    return best


def plan_enemy_turn(unit, ai: EnemyAI, opposing_units: list, chapter_map, all_units: list,
                    chapter: int = 1, weather_effect: dict | None = None, attack: bool = True) -> dict:
    """
    Decide one enemy unit's turn WITHOUT changing any unit: where it will
    stand, whether it will attack, and who. The game uses this to walk the
    unit tile by tile and to play the combat window before damage is applied;
    execute_enemy_turn() uses it to do everything instantly.

    Returns {"kind": "idle"|"move"|"attack", "dest": (x, y)|None, "target": Unit|None,
             "atk_supporters": [...], "def_supporters": [...], "reason": str}
    """
    plan = {"kind": "idle", "dest": None, "target": None,
            "atk_supporters": [], "def_supporters": [], "reason": ""}
    # A unit at 0 HP must never act, even if is_alive was not cleared.
    if not unit.is_alive or unit.hp <= 0:
        return plan

    available_moves = chapter_map.reachable(unit, all_units)
    candidate_positions = available_moves | {(unit.x, unit.y)}

    allies_nearby = {
        u.uid: {"position": (u.x, u.y), "hp": u.hp}
        for u in all_units
        if u.team == unit.team and u.uid != unit.uid and u.is_alive and u.hp > 0
    }

    # Attack choice: score every (tile, target) pair with the real forecast.
    # A DEFENSIVE unit declines fights that score below zero (it expects to
    # lose more than it gains); every other personality takes its best one.
    best = _best_attack(unit, ai, opposing_units, candidate_positions,
                        chapter_map, all_units, weather_effect) if attack else None
    if best is not None and (best[0] > 0 or ai.behavior != AIBehavior.DEFENSIVE):
        _, attack_pos, target = best

        def _adjacent(of, team):
            ox, oy = attack_pos if of is unit else (of.x, of.y)
            return [u for u in all_units
                    if u.team == team and u.uid != of.uid and u.uid != unit.uid
                    and u.is_alive and u.hp > 0
                    and abs(u.x - ox) + abs(u.y - oy) == 1]
        plan.update(kind="attack", dest=attack_pos, target=target,
                    atk_supporters=_adjacent(unit, unit.team),
                    def_supporters=_adjacent(target, target.team),
                    reason="attack")
        return plan

    # No attack worth taking: let the personality's movement logic decide.
    # (Empty target list, so get_ai_decision() only plans movement.)
    decision = get_ai_decision(ai, unit, opposing_units, sorted(available_moves),
                               [], allies_nearby, chapter_map)
    dest = decision["destination"]
    if dest in candidate_positions and dest != (unit.x, unit.y):
        plan.update(kind="move", dest=dest, reason=decision.get("movement_reason", ""))
    return plan


def execute_enemy_turn(unit, ai: EnemyAI, opposing_units: list,
                       chapter_map, all_units: list, chapter: int = 1,
                       weather_effect: dict | None = None) -> list[str]:
    """
    Run one unit's complete enemy-phase turn: assess, decide, move, and
    (if the decision was to attack) resolve real combat via
    combat.resolve_combat(). Returns a list of human-readable log lines,
    same convention as combat.py's own functions.

    Does not trigger the visual combat_animator tactics_mode.py uses for
    player-vs-enemy fights -- flagged here as a real, intentional
    simplification (enemy attacks resolve instantly, log-only), not a
    hidden gap, since building enemy-turn animation pacing is a
    presentation feature, not part of making enemy turns function at all.

    `chapter` defaults to 1 for backward compatibility, but callers
    should pass the real current chapter -- FIXED, this used to be
    silently omitted from the combat.resolve_combat() call below, which
    meant every unit that died to an enemy-initiated attack (as opposed
    to a player-initiated one) got chapter_fallen recorded as 1
    regardless of which chapter they actually died in, once
    chapter_fallen was wired up for real (see combat.py's fix).
    """
    import combat

    log = []
    plan = plan_enemy_turn(unit, ai, opposing_units, chapter_map, all_units, chapter,
                           weather_effect=weather_effect)
    if plan["kind"] == "idle":
        return log
    if plan["kind"] == "attack":
        target = plan["target"]
        unit.x, unit.y = plan["dest"]

        def terrain(x, y):
            t = chapter_map.ter(x, y)
            return (t.def_bonus, t.avo_bonus) if t else (0, 0)
        t_def, t_avo = terrain(target.x, target.y)
        a_def, a_avo = terrain(unit.x, unit.y)
        result = combat.resolve_combat(
            unit, target, t_def, t_avo, chapter=chapter,
            weather_effect=weather_effect,
            attacker_supporters=plan["atk_supporters"],
            defender_supporters=plan["def_supporters"],
            atk_terrain_def=a_def, atk_terrain_avo=a_avo,
        )
        log.append(f"{unit.name} attacks {target.name} from ({unit.x},{unit.y})")
        log.extend(result["log"])
        # The defending player unit earns EXP too (was computed, never applied).
        log.extend(combat.apply_exp(target, result["exp_defender"]))
    else:
        unit.x, unit.y = plan["dest"]
        log.append(f"{unit.name} moves to {plan['dest']} ({plan['reason']})")
    return log


def run_enemy_phase(enemy_units: list, enemy_ais: dict, player_units: list,
                    chapter_map, chapter: int = 1,
                    weather_effect: dict | None = None) -> list[str]:
    """
    Run every living enemy unit's turn once. `enemy_ais` maps uid -> EnemyAI
    (created once per unit at spawn time in tactics_mode.py, not recreated
    each turn, so each AI's .memory persists turn to turn as its own
    docstring says it should). Returns the combined log across all units,
    in turn order.

    `chapter` should be the real current chapter -- see
    execute_enemy_turn()'s docstring for why this matters now that
    chapter_fallen is actually recorded on death.

    `weather_effect` -- see weather.py; forwarded to every enemy attack so
    weather affects enemy-initiated combat exactly the same way it affects
    player-initiated combat (tactics_mode.py's own build_forecast()/
    resolve_combat() calls).
    """
    all_units = enemy_units + player_units
    log = []
    for unit in enemy_units:
        if not unit.is_alive or unit.hp <= 0:
            continue
        ai = enemy_ais.get(unit.uid)
        if ai is None:
            ai = create_ai(unit.uid, "standard")
            enemy_ais[unit.uid] = ai
        alive_players = [u for u in player_units if u.is_alive]
        log.extend(execute_enemy_turn(unit, ai, alive_players, chapter_map, all_units, chapter,
                                       weather_effect=weather_effect))
    return log
