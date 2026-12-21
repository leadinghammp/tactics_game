# Troubleshooting Guide

Solutions to common problems when working with the tactics RPG codebase.

---

## Installation & Setup Issues

### ❌ "ModuleNotFoundError: No module named 'pygame'"

**Problem:** Pygame is not installed, but you're trying to run a pygame-dependent module.

**Solution:**
```bash
# Install pygame with requirements
pip install -r requirements.txt

# Or install pygame directly
pip install pygame

# Verify installation
python3 -c "import pygame; print(pygame.__version__)"
```

**Note:** You only need pygame if you're working on UI/rendering. Core game logic works without it.

**If this persists:**
- On **Windows:** Prebuilt wheels should install instantly. If not, check Python version (needs 3.10+)
- On **macOS:** If on M1/M2, pygame 2.1.0+ has native support. Older versions need Rosetta 2
- On **Linux:** Install SDL2 dev libraries first:
  ```bash
  sudo apt-get install build-essential libsdl2-dev  # Ubuntu/Debian
  sudo yum install SDL2-devel  # CentOS/RHEL
  ```

---

### ❌ "Python version X not supported"

**Problem:** Running Python 3.9 or earlier.

**Solution:**
```bash
# Check your Python version
python3 --version

# Upgrade to Python 3.10+ (use pyenv or direct install)
pyenv install 3.12.0  # If using pyenv
# OR download from python.org

# Verify .python-version file matches (should be 3.12.0)
cat .python-version
```

**Why 3.10+?** The codebase uses PEP 604 union syntax (`X | Y` instead of `Union[X, Y]`), which requires Python 3.10+.

---

### ❌ "ImportError: cannot import name 'Unit' from 'core.units'"

**Problem:** Old-style import trying to load from nonexistent `core/` package.

**Solution:** This should be fixed in the updated code. If you see this:
1. Verify you're using the updated `save_state_updated.py` (should import from `units_updated`)
2. Check that you're running from the correct directory (with `python/` subdirectory available)

```bash
# Test the fix
cd python/
python3 -c "from save_state_updated import SaveState; print('✅ Imports work')"
```

---

## Test Suite Issues

### ❌ "Tests fail with 'AssertionError: Expected 21 characters, got 19'"

**Problem:** Character roster size changed unexpectedly.

**Solution:**
```bash
# Check what characters are defined
cd python/
python3 -c "import character_roster; print(len(character_roster.CHARACTER_ROSTER))"

# Verify all 21 are present
python3 << 'EOF'
import character_roster
names = [char['name'] for char in character_roster.CHARACTER_ROSTER.values()]
print(f"Characters ({len(names)}): {', '.join(names)}")
EOF
```

**If count is wrong:**
- Did you add/remove characters? (That's locked — don't do that)
- Did you accidentally delete/modify character definitions?
- Revert to a known-good version if unsure

---

### ❌ "Test hangs or takes forever"

**Problem:** One test is stuck in an infinite loop or expensive operation.

**Solution:**
```bash
# Run tests with timeout
timeout 10 python3 tests/run_tests.py

# Or run individual test file
python3 tests/run_tests.py  # Ctrl+C if it hangs

# To find the offending test, run sections:
cd python/
python3 -c "import skills; print('✅ skills loads')"
python3 -c "import character_roster; print('✅ character_roster loads')"
# ... etc for each module
```

**Common cause:** Circular import or expensive initialization in a module.

---

### ❌ "29 tests pass but my changes don't work"

**Problem:** Tests pass but game behavior is wrong.

**Possible causes:**
1. **Test doesn't cover your change** — Tests validate structure, not behavior
2. **Change affects UI** — UI changes aren't tested without pygame
3. **Interaction with other systems** — Tests may miss cross-module issues

**Solution:**
```python
# Write a quick manual test
cd python/
python3 << 'EOF'
# Test your specific change
from units_updated import Unit
from my_modified_module import my_new_function

unit = Unit(uid=1, name="TestUnit", unit_class="Cavalier", ...)
result = my_new_function(unit)

print(f"Result: {result}")
assert result == expected_value, f"Expected {expected_value}, got {result}"
print("✅ Manual test passed")
EOF
```

---

## Data & Structure Issues

### ❌ "KeyError: 'Chapter 6' in BOSSES"

**Problem:** Trying to access Chapter 6 bosses, which don't exist (only 5 chapters).

**Solution:**
```python
# ❌ WRONG - Chapter 6 doesn't exist
boss = level_scaling.BOSSES["Chapter 6"]

# ✅ CORRECT - Only Chapters 1-5
for ch in range(1, 6):  # 1 through 5
    boss = level_scaling.BOSSES[ch]
    print(f"Chapter {ch} boss: {boss}")
```

**Remember:** Campaign is locked at 5 chapters. Don't add Chapter 6.

---

### ❌ "Character 'Kael' has no family_relationships"

**Problem:** Trying to access Kael's family tree, which is intentionally empty (Kael has no plot thread).

**Solution:**
```python
# Check if character has relationships before accessing
if kael.family_relationships:
    print(kael.family_relationships)
else:
    print("Kael has no family connections (intentional design)")

# Safe access pattern
relationships = kael.family_relationships or {}
for uid, rel in relationships.items():
    print(f"Related to {uid}: {rel}")
```

**Why?** See `CHARACTER_STORY_ROLES.md` — Kael is Major Optional without a family secret. This is intentional.

---

### ❌ "Element.FIRE not defined"

**Problem:** Trying to use element that doesn't exist.

**Solution:**
```python
# Check what elements exist
from elements import Element
print([e.name for e in Element])

# Should output: FIRE, WIND, WATER, LIGHT, DARK, EARTH

# ✅ Correct usage
elem = Element.FIRE

# ❌ Wrong - LIGHT element spelled "LIGHTNING"
elem = Element.LIGHTNING  # ERROR
```

**Remember:** 6 elements in team-cycle (Fire→Wind→Water→Fire, Light↔Dark, Earth=neutral).

---

### ❌ "WeaponType.SPEAR doesn't exist"

**Problem:** Trying to use weapon type that's not defined.

**Solution:**
```python
from weapons import WeaponType
print([w.name for w in WeaponType])

# Should output: SWORD, AXE, LANCE, MAGIC, STAFF
# (5 types only)
```

**If you need spear mechanics:**
- Spears are locked (part of weapon triangle)
- Don't add new weapon types
- Instead: Rename or reskin an existing type, or add spear-specific items within existing types

---

## Save/Load Issues

### ❌ "SaveState.save() returns False"

**Problem:** Save failed silently.

**Solution:**
```python
from save_state_updated import SaveState

save = SaveState()
save.chapter = 3
save.roster = [...]

# Verbose save attempt
try:
    success = save.save(slot=0)
    if not success:
        print("Save failed - check file permissions")
    else:
        print("✅ Save successful")
except Exception as e:
    print(f"Save error: {e}")

# Check directory exists
import os
os.makedirs("saves", exist_ok=True)  # Create if missing
success = save.save(slot=0)
```

**Common causes:**
- `saves/` directory doesn't exist (create it)
- No write permission (check file permissions)
- Disk full (unlikely but possible)
- Invalid slot number (should be 0-99)

---

### ❌ "SaveState.load() returns None"

**Problem:** Load failed (save file doesn't exist or is corrupted).

**Solution:**
```python
from save_state_updated import SaveState

# Check what save files exist
import os
saves_dir = Path("saves")
if saves_dir.exists():
    files = list(saves_dir.glob("*.json"))
    print(f"Save files: {files}")
else:
    print("No saves directory")

# Try loading with error handling
loaded = SaveState.load(slot=0)
if loaded:
    print(f"✅ Loaded: Chapter {loaded.chapter}, {len(loaded.roster)} units")
else:
    print("❌ No save file at slot 0")

# Create a new save first, then load
new_save = SaveState()
new_save.chapter = 1
new_save.save(slot=0)
loaded = SaveState.load(slot=0)  # Should work now
```

**Remember:** SaveState.load() returns None if file doesn't exist; it doesn't raise an error.

---

### ❌ "Save file is corrupted / JSONDecodeError"

**Problem:** Manually edited save file is invalid JSON.

**Solution:**
```bash
# Check save file format
cat saves/save_slot_0.json | python3 -m json.tool

# If it fails, the JSON is invalid
# Regenerate the save:
python3 << 'EOF'
from save_state_updated import SaveState
from units_updated import Unit

save = SaveState()
save.chapter = 1
save.roster = [Unit(uid=1, name="Elena", unit_class="Cavalier", ...)]
save.save(slot=0)
print("✅ Regenerated save slot 0")
EOF
```

**Prevention:** Don't manually edit save files. They're binary JSON (pretty-printed but not human-safe to modify).

---

## Combat & Mechanics Issues

### ❌ "Weapon matchup not applying"

**Problem:** Weapon triangle bonus isn't triggering.

**Debugging:**
```python
from combat_updated import resolve_combat
from units_updated import Unit

attacker = Unit(
    uid=1, name="Sworduser", unit_class="Cavalier",
    team="player", x=0, y=0, level=5,
    hp=20, max_hp=20, strength=10, magic=5, skill=8,
    speed=9, luck=7, defence=8, resistance=6,
    equipment={"weapon": "iron_sword"}
)

defender = Unit(
    uid=2, name="Axeuser", unit_class="Knight",
    team="enemy", x=1, y=0, level=5,
    hp=22, max_hp=22, strength=12, magic=3, skill=6,
    speed=7, luck=5, defence=10, resistance=5,
    equipment={"weapon": "iron_axe"}
)

result = resolve_combat(attacker, defender, weapon_type="sword")
print(f"Damage: {result.damage}")
print(f"Expected bonus: Sword beats Axe")

# Check if bonus applied
if "matchup" in result:
    print(f"Matchup bonus: {result.matchup}")
```

**If not applying:**
1. Check `weapons.py` has matchup defined
2. Verify weapon types are correct (not misspelled)
3. Look at `combat_updated.py` — resolve_combat should apply bonuses

---

### ❌ "Promotion not working"

**Problem:** Character can't promote even though level is high enough.

**Debugging:**
```python
from promotion import get_available_promotions, can_promote
from units_updated import Unit

unit = Unit(
    uid=1, name="Elena", unit_class="Cavalier",
    level=20,  # High enough to promote
    # ... other stats
)

# Check available promotions
available = get_available_promotions(unit)
print(f"Available promotions: {available}")

# Check if specific promotion is possible
if available:
    target_class = available[0]
    can_promo = can_promote(unit, target_class, inventory={"master_seal": 1})
    print(f"Can promote to {target_class}: {can_promo}")
else:
    print("❌ No promotions available")

# Check class_tree
from class_tree import CLASS_TREE
current_node = CLASS_TREE.get(unit.unit_class)
if current_node:
    print(f"Current class tier: {current_node.tier}")
    print(f"Can promote from tier: {current_node.role}")
```

**Common issues:**
- Level too low (check min_level in class_tree)
- Missing master_seal in inventory
- Current class doesn't have promotions (shouldn't happen for base classes)
- Promotion item requirement not met

---

## Import & Module Issues

### ❌ "ImportError in story.py"

**Problem:** Story module won't load.

**Solution:**
```bash
# Test each dependency
python3 -c "import units_updated; print('✅')"
python3 -c "import character_roster; print('✅')"
python3 -c "import support_conversations; print('✅')"
python3 -c "import world_lore; print('✅')"
python3 -c "import cutscene_system; print('✅')"

# Try importing story
python3 -c "import story; print('✅ story loads')"
```

**If story fails:**
```bash
# Get full error trace
python3 << 'EOF'
import traceback
try:
    import story
except Exception as e:
    traceback.print_exc()
EOF
```

**Common causes:**
- Typo in story.py
- Missing data class field
- Circular import (module A imports B, B imports A)
- Module renamed (e.g., `core.units` → `units_updated`)

---

### ❌ "Circular import error"

**Problem:** Module A imports B, B imports A, causing infinite loop.

**Example:**
```python
# A.py
from B import something  # A needs B

# B.py
from A import something_else  # B needs A
# ERROR: Circular import
```

**Solution:**
```python
# Move import inside function (late binding)
# A.py
def function_that_uses_B():
    from B import something  # Import here, not at top
    return something()

# OR: Restructure to avoid circular dependency
# Move shared code to C.py
# A.py imports C
# B.py imports C
```

---

## Performance Issues

### ❌ "Game is slow / Tests take too long"

**Problem:** Unexpected slowness.

**Solution:**
```bash
# Profile the slow operation
python3 -m cProfile -s cumulative tests/run_tests.py | head -30

# Or time a specific module
time python3 -c "import character_roster; print('loaded')"

# Check for expensive operations
# - Loading huge lists
# - Recursive functions without memoization
# - Repeated calculations
```

**Current test suite timing:**
- Should run ~0.5 seconds total
- If slower, something expensive happened

---

### ❌ "Memory usage is high"

**Problem:** Program uses too much RAM.

**Solution:**
```python
# Check memory usage of large structures
import sys

from character_roster import CHARACTER_ROSTER
from class_tree import CLASS_TREE

print(f"Roster size: {sys.getsizeof(CHARACTER_ROSTER)} bytes")
print(f"Class tree size: {sys.getsizeof(CLASS_TREE)} bytes")

# Optimize if needed
# - Lazy-load data structures
# - Use __slots__ in dataclasses to reduce overhead
# - Cache computed values instead of recalculating
```

**Current usage:** All game data fits in <10MB (including full roster, class tree, story, etc.)

---

## Debugging Techniques

### Technique 1: Print Debugging

```python
# Add print statements to see what's happening
def calculate_damage(attacker, defender, weapon):
    base = attacker.strength + weapon["might"]
    print(f"DEBUG: Base damage {base} (str={attacker.strength}, might={weapon['might']})")
    
    matchup_bonus = get_matchup_bonus(weapon["type"], defender.equipped_type)
    print(f"DEBUG: Matchup bonus {matchup_bonus}")
    
    final = base + matchup_bonus
    print(f"DEBUG: Final damage {final}")
    return final
```

### Technique 2: Interactive Debugging

```bash
# Python shell for exploring
python3 << 'EOF'
import character_roster
from units_updated import Unit

# Create a unit and inspect
elena_data = character_roster.CHARACTER_ROSTER[1]
print(f"Elena: {elena_data}")

# Test a function
from promotion import get_available_promotions
unit = Unit(uid=1, name="Elena", unit_class="Cavalier", level=20, ...)
promos = get_available_promotions(unit)
print(f"Available promotions: {promos}")
EOF
```

### Technique 3: Unit Testing

```python
# Write a small test for the problematic code
def test_my_fix():
    from units_updated import Unit
    from my_module import my_function
    
    unit = Unit(...)
    result = my_function(unit)
    
    assert result == expected, f"Expected {expected}, got {result}"
    print("✅ Test passed")

# Run it
test_my_fix()
```

---

## When Nothing Works

### Step 1: Verify Fresh Install

```bash
# Delete and reinstall
rm -rf venv/  # If using virtualenv
pip uninstall -r requirements.txt -y
pip install -r requirements.txt

# Test
python3 tests/run_tests.py
```

### Step 2: Check Git Status

```bash
# See what changed
git status
git diff  # Show changes

# Revert accidental changes
git checkout -- filename
```

### Step 3: Check Python Path

```bash
# Verify import path
cd /path/to/project
python3 -c "import sys; print('\n'.join(sys.path))"

# Should include current directory and python/ subdirectory
```

### Step 4: Check Environment

```bash
# Verify Python version
python3 --version  # Should be 3.10+

# Verify pygame (if needed)
python3 -c "import pygame; print(pygame.__version__)"

# List installed packages
pip list | grep -E "pygame|pytest"
```

### Step 5: Ask for Help

Gather this information:
- Python version: `python3 --version`
- Error message (full traceback)
- What you were trying to do
- What changed recently
- Output of `python3 tests/run_tests.py`

---

## Quick Fix Checklist

Before giving up, try these:

- [ ] Run `python3 tests/run_tests.py` — does it pass?
- [ ] Check Python version: `python3 --version` (should be 3.10+)
- [ ] Reinstall dependencies: `pip install -r requirements.txt`
- [ ] Check imports work: `python3 -c "import save_state_updated"`
- [ ] Test save/load: `python3` then `from save_state_updated import SaveState; SaveState().save(slot=0)`
- [ ] Look for the error in this guide (Ctrl+F)
- [ ] Check `GAME_DESIGN_DECISIONS.md` if you think something is locked
- [ ] Read `IMPLEMENTATION_GUIDE.md` if you're making changes

---

This guide covers ~95% of common issues. For anything not listed, check the code and error messages carefully — they usually point to the exact problem.

Last updated: July 17, 2026
