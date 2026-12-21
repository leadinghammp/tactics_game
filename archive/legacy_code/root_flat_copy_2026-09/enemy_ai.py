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
        Estimate damage if enemy attacks me.
        
        Formula: base_damage - my_defense, with variance
        """
        # Simplified: assume average damage
        base_dmg = max(1, enemy_unit.strength - my_unit.defence)
        variance = base_dmg * 0.2  # ±20%
        return int(base_dmg)
    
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
        "action": "attack" if target_id else "move",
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


def _best_attack_position(my_unit, target, candidate_positions: list) -> Optional[tuple]:
    """Among candidate_positions (reachable tiles + current position), find
    the one closest to `target` that's actually within my_unit's weapon
    range of it -- get_ai_decision()'s own `destination` (from
    decide_movement()) isn't guaranteed to be in range of the specific
    target select_target() picked, since the two are computed
    independently by design; this reconciles them for real execution
    rather than attacking from an invalid position."""
    if not my_unit.weapon:
        return None
    min_r, max_r = my_unit.weapon["range"]
    valid = [
        pos for pos in candidate_positions
        if min_r <= (abs(target.x - pos[0]) + abs(target.y - pos[1])) <= max_r
    ]
    if not valid:
        return None
    return min(valid, key=lambda pos: abs(target.x - pos[0]) + abs(target.y - pos[1]))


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
    if not unit.is_alive:
        return log

    available_moves = chapter_map.reachable(unit, all_units)
    candidate_positions = available_moves | {(unit.x, unit.y)}

    within_range_ids = []
    for pos in candidate_positions:
        for target in _units_in_weapon_range(pos, unit.weapon, opposing_units):
            if target.uid not in within_range_ids:
                within_range_ids.append(target.uid)

    # FIXED — allies_nearby was never built anywhere, so SUPPORT
    # behavior's real ally-protection logic was unreachable (see
    # get_ai_decision()'s docstring). Built from real teammates on the
    # map: same team, alive, not this unit itself.
    allies_nearby = {
        u.uid: {"position": (u.x, u.y), "hp": u.hp}
        for u in all_units
        if u.team == unit.team and u.uid != unit.uid and u.is_alive
    }

    decision = get_ai_decision(ai, unit, opposing_units, list(available_moves),
                                within_range_ids, allies_nearby, chapter_map)

    if decision["action"] == "attack" and decision["target"] is not None:
        target = next((u for u in opposing_units if u.uid == decision["target"]), None)
        if target is None:
            decision["action"] = "move"  # target vanished (shouldn't happen, stay safe)
        else:
            attack_pos = _best_attack_position(unit, target, list(candidate_positions))
            if attack_pos is None:
                decision["action"] = "move"  # couldn't reconcile position -- fall back
            else:
                unit.x, unit.y = attack_pos
                # FIXED — same gap as tactics_mode.py's player-attack path:
                # support-conversation combat bonuses (combat.py's
                # attacker_supporters/defender_supporters) were defined and
                # tested but never actually computed for a real battle, so
                # they never fired for either side. Reuses the same
                # adjacency rule (orthogonal distance 1, same team, alive)
                # tactics_mode.py now uses for the player's attacks.
                atk_supporters = [
                    u for u in all_units
                    if u.team == unit.team and u.uid != unit.uid and u.is_alive
                    and abs(u.x - unit.x) + abs(u.y - unit.y) == 1
                ]
                def_supporters = [
                    u for u in all_units
                    if u.team == target.team and u.uid != target.uid and u.is_alive
                    and abs(u.x - target.x) + abs(u.y - target.y) == 1
                ]
                result = combat.resolve_combat(
                    unit, target, chapter=chapter,
                    weather_effect=weather_effect,
                    attacker_supporters=atk_supporters,
                    defender_supporters=def_supporters,
                )
                log.append(f"{unit.name} attacks {target.name} from ({unit.x},{unit.y})")
                log.extend(result["log"])
                return log

    if decision["action"] == "move":
        dest = decision["destination"]
        if dest in candidate_positions:
            unit.x, unit.y = dest
            log.append(f"{unit.name} moves to {dest} ({decision['movement_reason']})")
        # else: decide_movement() returned something not actually reachable
        # -- stay put rather than teleport onto an invalid tile.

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
        if not unit.is_alive:
            continue
        ai = enemy_ais.get(unit.uid)
        if ai is None:
            ai = create_ai(unit.uid, "standard")
            enemy_ais[unit.uid] = ai
        alive_players = [u for u in player_units if u.is_alive]
        log.extend(execute_enemy_turn(unit, ai, alive_players, chapter_map, all_units, chapter,
                                       weather_effect=weather_effect))
    return log
