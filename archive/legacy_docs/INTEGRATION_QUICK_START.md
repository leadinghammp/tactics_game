# Integration Quick Start Guide

This guide shows how to integrate the updated files and start the game.

---

## File Structure

```
python/
├── core/
│   ├── units.py                    # ✅ UPDATED: Unit definition + skills
│   ├── unit_classes.py              # ✅ Keep existing (already good)
│   ├── combat.py                    # ✅ UPDATED: Combat resolution
│   ├── map_engine.py                # ✅ UPDATED: Pathfinding & terrain
│   ├── save_state.py                # ✅ UPDATED: Persistence
│   ├── weather.py                   # 📝 TODO: Full implementation
│   ├── logistics.py                 # 📝 TODO: Supply system
│   ├── expedition.py                # 📝 TODO: Expedition system
│   └── diplomacy.py                 # 📝 TODO: Faction relations
├── ui/
│   ├── ui_constants.py              # ✅ UPDATED: Config & phases
│   ├── ui_panel.py                  # ✅ UPDATED: UI framework
│   ├── ui_logger.py                 # ✅ Keep existing
│   ├── ui_sfx.py                    # ✅ Keep existing (procedural audio)
│   ├── ui_combat_animator.py         # ✅ Keep existing (animation)
│   └── tactics_mode.py              # ✅ UPDATED: Main game loop
├── assets.py                        # ✅ Keep existing (asset registry)
├── combat_system.py                 # ⚠️  DEPRECATED: Merged into combat.py
└── pygame_launcher.py               # 📝 TODO: Entry point
```

---

## Setup Instructions

### 1. Copy Updated Files

```bash
# Replace these files with their _updated.py versions:
cp units_updated.py python/core/units.py
cp combat_updated.py python/core/combat.py
cp map_engine_updated.py python/core/map_engine.py
cp save_state_updated.py python/core/save_state.py
cp ui_constants_updated.py python/ui_constants.py
cp ui_panel_updated.py python/ui_panel.py
cp tactics_mode_updated.py python/tactics_mode.py
```

### 2. Install Dependencies

```bash
pip install pygame numpy
```

### 3. Create Entry Point

Create `pygame_launcher.py`:

```python
"""Main entry point for the game."""
import sys
from pathlib import Path

# Add source to path
sys.path.insert(0, str(Path(__file__).parent / "python"))

from ui.tactics_mode import TacticsGame

if __name__ == "__main__":
    game = TacticsGame(screen_w=1440, screen_h=900)
    game.run()
```

### 4. Run the Game

```bash
python pygame_launcher.py
```

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        PYGAME LAUNCHER                          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
            ┌────────────────────────┐
            │   TacticsGame Engine   │ (tactics_mode.py)
            │  ┌──────────────────┐  │
            │  │ Phase Manager    │  │
            │  │ Input Handler    │  │
            │  │ State Machine    │  │
            │  └──────────────────┘  │
            └────────────┬───────────┘
           ┌──────┬──────┴──────┬──────┐
           │      │             │      │
           ▼      ▼             ▼      ▼
        ┌──────┐ ┌──────┐   ┌──────┐ ┌──────┐
        │ MAP  │ │UNITS │   │COMBAT│ │ UI   │
        │ENGINE│ │      │   │      │ │PANEL │
        └──────┘ └──────┘   └──────┘ └──────┘
           │        │          │       │
           ▼        ▼          ▼       ▼
    ┌──────────────────────────────────────┐
    │  CORE GAME SYSTEMS                   │
    │  • Pathfinding (BFS)                 │
    │  • Unit Stats & Skills               │
    │  • Combat Resolution                 │
    │  • Text Rendering                    │
    └──────────────────────────────────────┘
           │        │          │       │
           ▼        ▼          ▼       ▼
    ┌──────────────────────────────────────┐
    │  PERSISTENCE & ASSETS                │
    │  • Save/Load (JSON)                  │
    │  • Sprite Registry                   │
    │  • Configuration                     │
    └──────────────────────────────────────┘
           │        │          │
           ▼        ▼          ▼
    ┌──────────────────────────────────────┐
    │  UTILITIES                           │
    │  • Audio (SFX synthesis)             │
    │  • Logging                           │
    │  • Color Palette                     │
    └──────────────────────────────────────┘
```

---

## Game Loop Flow

```
START
  │
  ├─ Initialize Pygame
  ├─ Load Assets
  ├─ Initialize Systems (Combat, SFX, etc.)
  │
  └─► MAIN LOOP (60 FPS)
        │
        ├─ Handle Input
        │   └─ Translate keys to game actions
        │
        ├─ Update Game State
        │   ├─ Combat animations
        │   ├─ Unit movement
        │   └─ Phase transitions
        │
        ├─ Render Frame
        │   ├─ Draw map
        │   ├─ Draw units
        │   ├─ Draw UI panels
        │   └─ Flip display
        │
        └─ Continue until Exit
              │
              ▼
           CLEANUP
             │
             ├─ Save game state
             ├─ Cleanup resources
             │
             └─ EXIT
```

---

## State Machine Diagram

```
                    ┌─────────┐
                    │  TITLE  │
                    └────┬────┘
                         │ Start Game
                         ▼
                 ┌───────────────┐
                 │ LEVEL_SELECT  │
                 └────┬──────────┘
                      │ Chapter Selected
                      ▼
                  ┌─────────────┐
                  │  IDLE       │ ◄──────────┐
                  └────┬────────┘            │
                       │                     │
         ┌─────────────┼─────────────┐       │
         │             │             │       │
      SELECT      STAT/BIO    INVENTORY    END_TURN
         │             │             │       │
         ▼             ▼             ▼       │
   ┌─────────────────────────────────────┐  │
   │ SELECTED (Movement Range Shown)     │  │
   └────┬────────────────────────────────┘  │
        │ Move to tile                       │
        ▼                                    │
   ┌─────────────────────────────────────┐  │
   │ MOVED (Attack Range Shown)          │  │
   └────┬────────────────────────────────┘  │
        │                                    │
     TARGET                            CANCEL
        │                                 │
        ▼                                 ▼
   ┌─────────────────────────────────────┐
   │ COMBAT_ANIM (Combat Sequence)       │
   └────┬────────────────────────────────┘
        │ Animation Complete
        └──────────────────────────────────┘
```

---

## Key Integration Points

### 1. Unit Creation

```python
from core.units import Unit, Supply

unit = Unit(
    uid=1,
    name="Elena",
    unit_class="Cavalier",
    team="player",
    x=0, y=0,
    level=1,
    hp=30, max_hp=30,
    strength=10, magic=5, skill=12,
    speed=11, luck=8, defence=7, resistance=5,
)
```

### 2. Combat Flow

```python
from core.combat import build_forecast, resolve_combat

# Get combat preview
forecast = build_forecast(attacker, defender, terrain_def=1, terrain_avo=0)
print(f"Hit: {forecast['hit']}%, Damage: {forecast['dmg']}")

# Execute combat
result = resolve_combat(attacker, defender, 1, 0, chapter=1)
print(f"Attacker alive: {result['attacker_alive']}")
```

### 3. Save/Load

```python
from core.save_state import SaveState

# Save
save = SaveState()
save.chapter = 1
save.roster = [unit1, unit2, unit3]
save.save(slot=0)

# Load
loaded = SaveState.load(slot=0)
print(f"Chapter: {loaded.chapter}")
```

### 4. Map & Pathfinding

```python
from core.map_engine import build_chapter

map = build_chapter(chapter_id=1)
reachable = map.reachable(unit, all_units)
attack_range = map.attack_range_from(reachable, rng_min=1, rng_max=1)
```

### 5. UI Panel

```python
from ui.ui_panel import StatPanel
from ui_constants import _tile

panel_rect = pygame.Rect(x, y, width, height)
stat_panel = StatPanel(panel_rect, font_sm, font_md, font_lg)
stat_panel.draw(unit, screen)
```

---

## Testing Minimal Game

Here's a minimal test script:

```python
"""Minimal game test."""
import pygame
from core.units import Unit
from core.combat import build_forecast, resolve_combat
from core.save_state import SaveState

# Create units
attacker = Unit(
    uid=1, name="Hero", unit_class="Hero", team="player",
    x=0, y=0, level=10, hp=30, max_hp=30,
    strength=15, magic=5, skill=13, speed=14, luck=10,
    defence=12, resistance=8, exp=50,
    inventory=[{"name": "Iron Sword", "type": "sword", "might": 5, "weight": 4, "hit": 90, "crit": 5, "range": (1, 1)}],
)
attacker.equipped = 0

defender = Unit(
    uid=2, name="Bandit", unit_class="Thief", team="enemy",
    x=1, y=0, level=8, hp=20, max_hp=20,
    strength=10, magic=2, skill=14, speed=16, luck=5,
    defence=8, resistance=3, exp=0,
    inventory=[{"name": "Iron Knife", "type": "knife", "might": 3, "weight": 2, "hit": 85, "crit": 8, "range": (1, 1)}],
)
defender.equipped = 0

# Test combat
print("=== COMBAT TEST ===")
forecast = build_forecast(attacker, defender)
print(f"Forecast: Hit {forecast['hit']}%, Dmg {forecast['dmg']}, Crit {forecast['crit']}%")

result = resolve_combat(attacker, defender, 0, 0, chapter=1)
print(f"\nCombat Log:")
for line in result["log"]:
    print(f"  {line}")
print(f"\nAttacker alive: {result['attacker_alive']}")
print(f"Defender alive: {result['defender_alive']}")
print(f"EXP gained: {result['exp_attacker']}")

# Test save
print("\n=== SAVE TEST ===")
save = SaveState()
save.chapter = 1
save.turn = 5
save.roster = [attacker, defender]
if save.save(slot=0):
    print("Saved successfully")

loaded = SaveState.load(slot=0)
if loaded:
    print(f"Loaded: Chapter {loaded.chapter}, Turn {loaded.turn}")
    print(f"Units: {[u.name for u in loaded.roster]}")
```

---

## Debugging Commands

### View Unit Stats
```python
print(f"{unit.name}: Lv{unit.level} {unit.hp}/{unit.max_hp} HP")
print(f"ATK: {unit.effective_atk()}, DEF: {unit.effective_def()}, HIT: {unit.hit_rate()}%")
```

### View Map Info
```python
print(f"Map: {map.width}x{map.height}")
print(f"Objectives: {[obj.label for obj in map.objectives]}")
reachable = map.reachable(unit, all_units)
print(f"Reachable tiles: {len(reachable)}")
```

### View Save Files
```python
saves = SaveState.list_saves()
for s in saves:
    if s["exists"]:
        print(f"Slot {s['slot']}: Chapter {s['chapter']}, Turn {s['turn']}")
```

---

## Common Issues & Solutions

### Issue: Missing sprites
**Solution**: Sprites fallback to colored squares. Ensure `human_sprites.png` and `sample_tiles.png` exist in `assets/` directory.

### Issue: Audio not playing
**Solution**: `SFX` might be None. Check `ChiptuneEngine` initialization in `__init__`. Requires numpy.

### Issue: Save file corrupted
**Solution**: Delete `saves/save_N.json` and start new game. Old version files are not compatible without migration.

### Issue: Pathfinding too slow
**Solution**: Current BFS is O(n). For large maps (50+x50+), consider implementing A* with heuristic.

### Issue: Unit not moving
**Solution**: Check `unit.moved` flag and ensure destination is in `movement_tiles`.

---

## Next Development Priorities

**Week 1**: 
- [ ] Write unit tests for combat
- [ ] Create test map with 5 units
- [ ] Test save/load round-trip

**Week 2**:
- [ ] Implement main menu screen
- [ ] Add chapter select
- [ ] Implement enemy AI basic decisions

**Week 3**:
- [ ] Add map content (real chapters)
- [ ] Implement unit roster
- [ ] Create character portraits

**Week 4**:
- [ ] Add cutscene rendering
- [ ] Implement dialogue system
- [ ] Add support conversations

---

## Performance Profiling

Run this to profile frame times:

```python
import time

frame_times = []
for _ in range(300):
    start = time.perf_counter()
    
    game.update()
    game.draw()
    pygame.display.flip()
    
    frame_times.append(time.perf_counter() - start)

avg = sum(frame_times) / len(frame_times)
print(f"Average frame time: {avg*1000:.2f}ms ({1/avg:.1f} FPS)")
```

---

## Contact & Questions

For integration issues, refer to:
1. **Gap Analysis**: `ARCHITECTURE_GAP_ANALYSIS.md`
2. **Consolidated Architecture**: `GAME_DESIGN_DECISIONS.md's "Module Architecture" section`
3. **File Updates**: `MANIFEST.md` (supersedes the old FILE_UPDATES_SUMMARY.md)

