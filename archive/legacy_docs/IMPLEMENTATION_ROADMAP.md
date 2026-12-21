# Implementation Roadmap: From 65% to 100%

## Executive Summary

**Current State**: Architecture and systems complete (65%)
**Remaining Work**: Content and AI (35%)
**Estimated Effort**: 8-12 weeks for small team, highly parallelizable

---

## Phase 1: Enemy AI (Week 1-2) - CRITICAL PATH

### Enemy Decision System
**Purpose**: Enable "outsmarting enemy" fun element

**What to Build**:
```
EnemyAI class:
  - Evaluate threats (which player units are dangerous)
  - Calculate target priority (who to attack)
  - Assess position safety (where to move)
  - Adapt to player strategy (change approach if losing)
  - Execute coordinated tactics (commander AI directs troops)
```

**Specific Tactics to Implement**:
1. **Threat Assessment**
   - Identify units that can damage this unit
   - Calculate damage taken if it moves here
   - Prioritize reducing threats

2. **Targeting Logic**
   - Attack weakest unit (glass cannon mage)
   - Attack healer first (disable support)
   - Attack unit with highest damage output
   - Focus unit already weak (secure kill)

3. **Positioning**
   - Use terrain defensively (move to forest)
   - Cluster for mutual defense
   - Create killzone (concentrate fire)
   - Spread to avoid AoE
   - Guard high-priority unit (protect healer)

4. **Adaptation**
   - If losing combat, attempt desperate move
   - If player heavily damaged you, target that unit next
   - If archer keeps critting, focus archer down
   - If you're outnumbered, regroup and defend

**Deliverables**:
- [ ] EnemyAI class with decision tree
- [ ] Threat calculation system
- [ ] Target prioritization algorithm
- [ ] Terrain-aware positioning
- [ ] Strategy adaptation

**Testing**:
- [ ] AI doesn't move into obvious death traps
- [ ] AI focuses reasonable targets
- [ ] AI uses terrain advantages
- [ ] AI doesn't feel scripted/predictable

---

## Phase 2: Character Roster (Week 1-2) - PARALLEL WITH PHASE 1

### Unit Definitions
**Purpose**: Make playable game with actual characters

**What to Create**:

1. **Character Definition File** (`core/character_roster.py`)
   ```
   For each of 15+ characters:
   - character_id (unique UID)
   - name, class, description
   - base stats (STR, MAG, SKL, SPD, LCK, DEF, RES)
   - growth rates per class
   - starting equipment
   - unique ability (optional)
   - portrait file path
   - recruitment chapter
   ```

2. **Starter Roster** (15 characters minimum)
   - 3 Cavaliers (male, female, noble)
   - 2 Paladins
   - 2 Archers
   - 2 Mages
   - 2 Clerics
   - 2 Rogues/Assassins
   - Pick up additional units as story progresses

3. **Class Definitions** (update `core/unit_classes.py`)
   - 19 classes as designed
   - Growth data per class
   - Base abilities per class
   - Promotion requirements

4. **Starting Equipment**
   - Iron Sword / Iron Lance / Iron Axe
   - Heal staff or basic magic tome
   - 1 special item per character (hint at personality)

**Deliverables**:
- [ ] CHARACTER_ROSTER.py with 15+ characters
- [ ] UNIT_CLASSES.py with growth data
- [ ] Equipment database
- [ ] Starting inventory per character

**Testing**:
- [ ] All characters loadable
- [ ] Stats make sense (healer is weak, tank is strong)
- [ ] No duplicate UID
- [ ] Growth rates create variety

---

## Phase 3: Map Design (Week 3-4) - CRITICAL PATH

### Chapter Maps
**Purpose**: Test all game systems, enable actual gameplay

**What to Create**:

1. **Map Framework** (update `core/map_engine.py`)
   - MapTemplate class
   - Terrain placement system
   - Enemy spawn points
   - Player spawn point
   - Objective definition
   - Victory/defeat conditions

2. **Map Data Files** (e.g., `maps/chapter_1.json`)
   ```json
   {
     "width": 15,
     "height": 10,
     "terrain": [[grass, grass, forest, ...], ...],
     "player_spawn": [7, 9],
     "enemies": [
       {"unit_id": "bandit_1", "pos": [2, 2], "class": "brigand"},
       {"unit_id": "knight_1", "pos": [3, 2], "class": "knight"}
     ],
     "objectives": {
       "victory": "defeat_all",
       "turns_limit": 15
     }
   }
   ```

3. **Chapter Designs** (at minimum):
   - Chapter 1: Tutorial, simple outnumbered (4v5)
   - Chapter 2: Terrain complexity
   - Chapter 3: Support synergy emphasis
   - Chapter 4: Boss battle
   - Chapter 5+: Escalating difficulty

4. **Objective Types**
   - [ ] Defeat All Enemies
   - [ ] Seize Fortress (reach tile)
   - [ ] Protect NPC (keep alive X turns)
   - [ ] Escape (reach exit tile)
   - [ ] Survive (last X turns)

**Design Principles**:
- Chapter 1: Tutorial mechanics one at a time
- Chapter 2-4: Introduce new mechanics per chapter
- Chapter 5+: Combine mechanics, test mastery
- Boss chapters: Emphasize positioning over stat checks

**Deliverables**:
- [ ] Map loader (updates map_engine.py)
- [ ] 5-8 chapter maps
- [ ] Enemy composition data
- [ ] Objective definitions
- [ ] Victory/defeat handling

**Testing**:
- [ ] Can spawn map and units
- [ ] Pathfinding works on terrain
- [ ] Combat can be resolved
- [ ] Battle ends when objective met
- [ ] Difficulty progression is smooth

---

## Phase 4: Story & Dialogues (Week 3-4) - PARALLEL WITH PHASE 3

### Narrative Content
**Purpose**: Enable character moments fun, create stakes for battles

**What to Create**:

1. **Character Profiles** (`character_bios.txt` or data file)
   - Background (where they're from)
   - Motivation (why they fight)
   - Secret (hidden past)
   - Personality (brave, cautious, wise, etc.)

2. **Chapter Stories**
   - Chapter 1: War breaks out, army mobilizes
   - Chapter 2: First real battle, early victory
   - Chapter 3: Discover enemy is targeting civilians
   - Chapter 4: Reveal commander's treachery
   - Chapter 5+: Climactic confrontations

3. **Support Conversations** (5-10 key conversations)
   - Elena & Marcus: Trust and duty
   - Aria & Theron: Elemental opposites
   - Lyra & Everyone: Healing and faith
   - High-tier conversations unlock special story scenes

4. **Pre-Battle Dialogue**
   - Optional: Character-specific dialogue before key battles
   - Sets up stakes ("This is personal")
   - Foreshadows enemy abilities

5. **Cutscenes** (5-10 key story moments)
   - Game start (intro)
   - End of each chapter
   - Story revelations
   - Character development

**Deliverables**:
- [ ] CHARACTER_BIOS.txt (backgrounds, motivations)
- [ ] CHAPTER_STORIES.txt (story beats per chapter)
- [ ] SUPPORT_CONVERSATIONS.txt (dialogue scripts)
- [ ] CUTSCENE_SCRIPTS.txt (key scenes)

**Integration**:
- [ ] Cutscene system displays properly
- [ ] Portrait emotions match story mood
- [ ] Dialogue triggers at right moments
- [ ] Story choices affect gameplay (optional)

---

## Phase 5: Skill System (Week 2-3) - MEDIUM PRIORITY

### Complete Skill Definitions
**Purpose**: Enable skill progression fun, discovery fun

**What to Create**:

1. **SKILLS Dictionary** (`core/skills.py`)
   ```python
   SKILLS = {
       "sword_slash": {
           "name": "Sword Slash",
           "class": "cavalier",
           "unlock": "level_5",
           "type": "physical",
           "dmg_formula": "STR × 1.2",
           "accuracy": 100,
           "cooldown": 0,
           "description": "Basic sword attack"
       },
       "blade_storm": {
           "name": "Blade Storm",
           "class": "cavalier",
           "unlock": "level_15",
           "type": "physical",
           "targets": "all_adjacent",
           "dmg_formula": "STR × 0.8",
           "accuracy": 95,
           "cooldown": 3,
           "description": "Attack all adjacent squares"
       },
       # ... 50+ more skills
   }
   ```

2. **Skill Unlock Conditions**
   - Level-based (Lv 5, Lv 10, Lv 15)
   - Fusion-based (fire + wind = storm)
   - Usage-based (use sword 20 times = unlock)
   - Class-based (cavalier only)

3. **Skill Balance**
   - Weak skills early-game (3-5 damage)
   - Strong skills late-game (15-25 damage)
   - Utility skills (debuffs, buffs, healing)
   - Ultimate skills (high cooldown, high impact)

4. **Skill Interactions**
   - Fire + Wind = Storm (fusion)
   - Physical skill on high-def enemy = weak
   - Magic skill on high-res enemy = weak
   - Status skills create ongoing effects

**Deliverables**:
- [ ] SKILLS dict with 50+ abilities
- [ ] Unlock conditions per skill
- [ ] Balance pass (damage/cooldown)
- [ ] Skill fusion recipes (10+ combinations)

**Testing**:
- [ ] Skills unlock properly
- [ ] Damage calculations correct
- [ ] Cooldowns work
- [ ] Fusions trigger correctly

---

## Phase 6: Resource System (Week 2) - LOWER PRIORITY

### Supply & Item Management
**Purpose**: Enable resource tension fun

**What to Create**:

1. **Healing Items**
   - Potion: Heal 20 HP (common)
   - Elixir: Heal 50 HP (rare)
   - Revive Herb: Resurrect fainted unit (very rare)
   - Antidote: Remove poison

2. **Stat Boosters** (limited use)
   - Strength Draught (+3 STR for battle)
   - Magic Scroll (+3 MAG for battle)
   - Fleet-Foot Dust (+3 SPD for battle)

3. **Supply Tracking**
   ```python
   Unit.inventory = {
       "potion": 2,
       "elixir": 1,
       "antidote": 0,
   }
   # Deplete when used
   ```

4. **Rest Day System**
   ```python
   # Between chapters:
   - Rest (recover HP/status)
   - Buy items (limited gold)
   - Forge equipment (improve weapons)
   - Support conversations (build relationships)
   ```

**Deliverables**:
- [ ] Item definitions (name, effect, rarity)
- [ ] Inventory system
- [ ] Item usage in battles
- [ ] Shop system
- [ ] Rest day UI

---

## Phase 7: Difficulty Scaling (Week 1) - LOWER PRIORITY

### Difficulty Options
**Purpose**: Enable players to choose their friction level

**What to Create**:

1. **Difficulty Settings**
   - Easy: Enemies -2 levels, +50% healing items
   - Normal: Enemies baseline, baseline items
   - Hard: Enemies +2 levels, -50% healing items, permadeath optional
   - Lunatic: Enemies +3 levels, -75% items, adaptive tactics, permadeath

2. **Scaling Formula**
   ```python
   enemy_level = base_level + difficulty_offset
   enemy_stats = apply_multiplier(base_stats, difficulty_multiplier)
   # Easy: 0.8x, Normal: 1.0x, Hard: 1.2x, Lunatic: 1.5x
   ```

3. **Dynamic Adjustments**
   - If player loses consecutive battles, offer lower difficulty
   - If player dominates, suggest higher difficulty
   - Scaling not jarring (don't jump 5 levels mid-chapter)

**Deliverables**:
- [ ] Difficulty enum
- [ ] Scaling multipliers
- [ ] UI difficulty select screen
- [ ] Difficulty persistence (save preference)

---

## Phase 8: Polish & Balancing (Week 4-5) - FINAL PHASE

### Gameplay Testing & Iteration

**Balance Pass**:
- [ ] Unit stat curves (no unit is always best)
- [ ] Skill damage (no skill trivializes content)
- [ ] Resource scarcity (healing tension maintained)
- [ ] Difficulty curve (smooth progression)

**Bug Fixes**:
- [ ] Combat calculations correct
- [ ] UI displays properly
- [ ] Saves/loads without corruption
- [ ] No softlocks or crashes

**User Experience**:
- [ ] Tutorial clear (new players understand)
- [ ] Difficulty manageable (not unfair)
- [ ] Pacing good (not boring, not rushed)
- [ ] Feedback clear (player knows what happened)

**Performance**:
- [ ] 60 FPS consistently
- [ ] Load times < 5 seconds
- [ ] No memory leaks
- [ ] Scales to 20+ units on screen

---

## Implementation Order (Critical Path)

```
Week 1:
  Day 1-3: Enemy AI system
  Day 1-3: Character roster (parallel)

Week 2:
  Day 1-3: Map loader + basic maps
  Day 1-2: Skill definitions
  Day 1-2: Resource system

Week 3:
  Day 1-3: Story & dialogues
  Day 3-5: Map polish (objective variety)
  Day 3-5: Difficulty scaling

Week 4:
  Day 1-5: Balance pass
  Day 1-5: Bug fixes
  Day 1-5: Polish

Total: 4 weeks (minimum viable game)
Total: 8 weeks (feature complete)
```

---

## Parallelizable Work

These can be done simultaneously:
- Enemy AI + Character roster (Week 1)
- Story writing + Map design (Week 3)
- Skill definitions + Resource system (Week 2)
- Balance pass + Bug fixes (Week 4)

**With 3-4 developers**:
- Dev 1: Enemy AI
- Dev 2: Character & Story content
- Dev 3: Maps & Objectives
- Dev 4: Balance & Polish

**Completion: 4-6 weeks**

---

## Completion Criteria

**Playable Game**:
- [ ] Can load Chapter 1
- [ ] Can move units and attack
- [ ] Battle completes and advances chapter
- [ ] All 5 chapters completable
- [ ] Game doesn't crash

**Content Complete**:
- [ ] 15+ playable characters
- [ ] 5+ chapters with stories
- [ ] 50+ skills
- [ ] 10+ maps with objectives
- [ ] Boss battles feel meaningful

**Systems Working**:
- [ ] Difficulty scaling
- [ ] Resource scarcity
- [ ] Support relationships
- [ ] Skill progression
- [ ] Save/load system

**Minimum Fun Factor**:
- [ ] Can outsmart enemy AI
- [ ] Character growth feels rewarding
- [ ] Story creates investment
- [ ] Tactical choices matter
- [ ] Not repetitive

---

## Summary

**From 65% → 100% requires:**

| Component | Effort | Duration | Priority |
|---|---|---|---|
| Enemy AI | High | 2 weeks | CRITICAL |
| Character Roster | Medium | 1 week | CRITICAL |
| Map Design | High | 2 weeks | CRITICAL |
| Story/Dialogue | Medium | 2 weeks | HIGH |
| Skill System | Medium | 1 week | HIGH |
| Resource System | Low | 1 week | MEDIUM |
| Difficulty Scaling | Low | 1 week | MEDIUM |
| Balance/Polish | High | 2 weeks | FINAL |

**Minimum playable**: 4 weeks  
**Feature complete**: 8 weeks  
**Fully polished**: 12 weeks

**With current architecture, remaining work is implementation, not redesign.**

