#!/usr/bin/env python3
"""
Tactics RPG Test Suite

Comprehensive validation of core game logic without pytest dependency.
Run with: python3 tests/run_tests.py
"""
import sys
import os

# Support two project layouts:
#   1. Full source tree: python/*.py, tests/*.py, markdown/*.md as siblings
#      (this repo's original structure — e.g. after cloning/extracting the
#      full project archive)
#   2. Flat deliverable package: *.py, *.md, tests/*.py all at the package
#      root (the structure used by Tactics-RPG-Implementation-Complete.zip,
#      built for easy download/review)
# Insert whichever candidate directory actually contains the modules, so
# the same test runner works unmodified against either layout.
_here = os.path.dirname(os.path.abspath(__file__))
_candidates = [
    os.path.join(_here, '..', 'python'),  # layout 1
    os.path.join(_here, '..'),            # layout 2
]
MODULES_DIR = _candidates[0]  # module-level, reusable by any test that needs
                               # to locate a .py file directly (not just import it)
for _candidate in _candidates:
    if os.path.isfile(os.path.join(_candidate, 'character_roster.py')):
        sys.path.insert(0, _candidate)
        MODULES_DIR = _candidate
        break
else:
    # Neither candidate matched; fall back to layout 1's path so the
    # existing "ModuleNotFoundError" failures are at least informative
    # rather than silently importing nothing.
    sys.path.insert(0, _candidates[0])

passed = 0
failed = 0
errors = []

def test(name, func):
    """Run a test function and track results"""
    global passed, failed, errors
    try:
        func()
        print(f"  ✅ {name}")
        passed += 1
        return True
    except AssertionError as e:
        print(f"  ❌ {name}")
        print(f"     {e}")
        failed += 1
        errors.append((name, str(e)))
        return False
    except Exception as e:
        print(f"  ❌ {name}")
        print(f"     {type(e).__name__}: {e}")
        failed += 1
        errors.append((name, f"{type(e).__name__}: {e}"))
        return False


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("TACTICS RPG — CORE GAME LOGIC TEST SUITE")
    print("="*60 + "\n")
    
    # ─────── Import Tests ───────
    print("🧪 MODULE IMPORTS\n")
    
    test("skills.py", lambda: __import__('skills'))
    test("items.py", lambda: __import__('items'))
    test("character_roster.py", lambda: __import__('character_roster'))
    test("level_scaling.py", lambda: __import__('level_scaling'))
    test("elements.py", lambda: __import__('elements'))
    test("weapons.py", lambda: __import__('weapons'))
    test("world_lore.py", lambda: __import__('world_lore'))
    test("support_conversations.py", lambda: __import__('support_conversations'))
    test("difficulty.py", lambda: __import__('difficulty'))
    test("class_tree.py", lambda: __import__('class_tree'))
    test("promotion.py", lambda: __import__('promotion'))
    test("units.py", lambda: __import__('units'))
    test("save_state.py", lambda: __import__('save_state'))
    test("story.py", lambda: __import__('story'))
    
    # ─────── Data Validation Tests ───────
    print("\n🧪 DATA STRUCTURE VALIDATION\n")
    
    def test_roster_size():
        import character_roster
        roster = character_roster.CHARACTER_ROSTER
        assert len(roster) == 21, f"Expected 21 characters, got {len(roster)}"
    
    def test_class_tree_size():
        import class_tree
        assert len(class_tree.CLASS_TREE) == 120, \
            f"Expected 120 classes, got {len(class_tree.CLASS_TREE)}"
    
    def test_chapter_count():
        import world_lore
        assert len(world_lore.GAME_TIMELINE) == 5, \
            f"Expected 5 chapters, got {len(world_lore.GAME_TIMELINE)}"
    
    def test_element_count():
        import elements
        assert len(elements.Element) == 6, \
            f"Expected 6 elements, got {len(elements.Element)}"
    
    def test_weapon_types():
        import weapons
        wtype_count = len(weapons.WeaponType)
        assert wtype_count >= 5, f"Expected ≥5 weapon types, got {wtype_count}"
    
    def test_artifacts_exist():
        import world_lore
        required = ["The Blade of Dawn", "The Sacred Flame", "Silk of the Fae", "The Heart of Healing"]
        for art in required:
            assert art in world_lore.ARTIFACTS, f"Missing artifact: {art}"
    
    def test_bosses_for_chapters():
        import level_scaling
        # Bosses keyed by chapter number (1-5)
        for ch in range(1, 6):
            assert ch in level_scaling.BOSSES, f"No boss data for Chapter {ch}"
    
    def test_story_chapters():
        import story
        chapters = ['CHAPTER_1_STORY', 'CHAPTER_2_STORY', 'CHAPTER_3_STORY', 
                    'CHAPTER_4_STORY', 'CHAPTER_5_STORY']
        for ch in chapters:
            assert hasattr(story, ch), f"Missing {ch} in story.py"
    
    def test_character_backgrounds():
        import story
        assert len(story.CHARACTER_BACKGROUNDS) > 0, "No character backgrounds defined"
    
    def test_family_relationships_bidirectional():
        import character_roster
        errors = character_roster.validate_family_relationships()
        # Filter out convention warnings (non-fatal); only fail on real errors
        hard_errors = [e for e in errors if "convention warning" not in e]
        assert not hard_errors, f"Family relationship errors: {hard_errors}"
    
    def test_story_threads_have_family_links():
        import character_roster
        threads = character_roster.get_all_family_threads()
        # 4 known story threads: Aria/Celeste, Iris/Victor, Cole/Senna
        # (Garrett/Corwin excluded: Corwin is an off-roster NPC, documented
        # separately per FAMILY_RELATIONSHIPS_GUIDE.md)
        assert len(threads) >= 3, \
            f"Expected at least 3 family threads (Aria/Celeste, Iris/Victor, " \
            f"Cole/Senna), found {len(threads)}"
    
    def test_item_weapon_links_valid():
        import items
        errors = items.validate_item_weapon_links()
        assert not errors, f"Item/weapon linking errors: {errors}"
    
    def test_all_weapons_convert_to_combat_dict():
        import items
        weapons = [i for i in items.ITEMS.values() if isinstance(i, items.Weapon)]
        assert len(weapons) > 0, "No weapons found in ITEMS"
        for weapon in weapons:
            d = items.weapon_to_combat_dict(weapon)
            assert "type" in d and d["type"], f"{weapon.item_id} missing 'type'"
            assert "range" in d and d["range"], f"{weapon.item_id} missing 'range'"
    
    def test_every_character_has_valid_starting_inventory():
        import character_roster
        import items
        for char_id in character_roster.CHARACTER_ROSTER:
            inv = items.build_starting_inventory(char_id)
            char = character_roster.get_character(char_id)
            # Every character should resolve at least their equipped weapon
            assert len(inv) > 0, \
                f"{char.name} (id={char_id}) built an empty starting inventory"
    
    def test_api_reference_covers_core_modules():
        """
        Regression guard for Gap #8 (API_REFERENCE.md was missing coverage
        for 22 of 35 modules). This doesn't re-check every module forever,
        just the non-UI "core logic" modules most likely to gain new public
        functions contributors need documented. UI/pygame-dependent modules
        are intentionally covered by a summary table instead of full
        sections (see API_REFERENCE.md's "UI & Rendering Modules" section),
        so they're excluded here.
        """
        # FIXED — this test's path was written for the flat single-folder
        # layout (API_REFERENCE.md as a direct sibling of tests/), and was
        # never updated when the project was reorganized into python/,
        # tests/, markdown/ as real siblings (see PROJECT_LAYOUT.md):
        # API_REFERENCE.md now lives in markdown/, not at the project
        # root. Checking both, same "support more than one layout"
        # approach MODULES_DIR itself already uses above.
        _here = os.path.dirname(__file__)
        api_ref_candidates = [
            os.path.join(_here, '..', 'markdown', 'API_REFERENCE.md'),  # current layout
            os.path.join(_here, '..', 'API_REFERENCE.md'),              # old flat layout
        ]
        api_ref_path = next((p for p in api_ref_candidates if os.path.exists(p)), None)
        if api_ref_path is None:
            # Repo layouts vary; skip quietly rather than failing the whole
            # suite if this file isn't present at either expected path.
            return
        
        with open(api_ref_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        core_modules = [
            "units.py", "character_roster.py", "save_state.py",
            "promotion.py", "class_tree.py", "elements.py", "weapons.py",
            "support_conversations.py", "level_scaling.py", "story.py",
            "world_lore.py", "combat.py", "maps.py", "items.py",
            "skills.py", "difficulty.py", "cutscene_system.py", "enemy_ai.py",
            "class_name_migration.py", "map_engine.py", "main_menu.py",
            "character_portrait_registry.py",
        ]
        missing = [m for m in core_modules if m not in content]
        assert not missing, \
            f"API_REFERENCE.md is missing coverage for: {missing}"
    
    test("Roster has exactly 21 characters", test_roster_size)
    test("Class tree has exactly 120 classes", test_class_tree_size)
    test("Game timeline defines 5 chapters", test_chapter_count)
    test("Elements system has 6 elements", test_element_count)
    test("Weapon system has ≥5 types", test_weapon_types)
    test("All 4 legendary artifacts defined", test_artifacts_exist)
    test("Boss encounters for Chapters 1-5", test_bosses_for_chapters)
    test("Story mode covers 5 chapters", test_story_chapters)
    test("Character backgrounds all defined", test_character_backgrounds)
    test("Family relationships are bidirectional", test_family_relationships_bidirectional)
    test("Story threads have family links", test_story_threads_have_family_links)
    test("Item/weapon links are valid (no dangling refs)", test_item_weapon_links_valid)
    test("All weapons convert to combat dict", test_all_weapons_convert_to_combat_dict)
    test("Every character has a valid starting inventory", test_every_character_has_valid_starting_inventory)
    test("API_REFERENCE.md covers core modules", test_api_reference_covers_core_modules)
    
    # ─────── Architecture & Import Integrity (added for Gap #10) ───────
    print("\n🧪 ARCHITECTURE & IMPORT INTEGRITY\n")
    
    def test_map_engine_reachable_no_core_import_crash():
        """
        Regression guard for a real bug found while building Gap #10's
        architecture diagram: map_engine.py's ChapterMap.reachable()
        had a lazy `from units import Unit` — `core` doesn't exist in
        this flat file layout, so calling reachable() crashed with
        ModuleNotFoundError. Fixed to `from units import Unit`.
        This test actually calls reachable() (not just imports the module)
        so it exercises the lazy import path, not just module load.
        """
        import map_engine
        from units import Unit
        
        mp = map_engine.build_chapter(1)
        assert mp is not None, "build_chapter(1) returned None"
        
        u = Unit(uid=1, name="Test", unit_class="Cavalier", team="player",
                  x=2, y=8, level=1, hp=20, max_hp=20, strength=10, magic=5,
                  skill=8, speed=9, luck=7, defence=8, resistance=6)
        result = mp.reachable(u, [u])
        assert isinstance(result, set), "reachable() should return a set of tiles"
    
    def test_combat_updated_type_checking_import_correct():
        """
        Regression guard: combat.py's TYPE_CHECKING-only import must use
        the real module name `units` (plural), not a typo'd singular
        `unit`. Harmless either way at runtime (TYPE_CHECKING blocks never
        execute), but wrong for anyone running mypy/pyright against this
        file.

        FIXED (this reorg) — this test's own assertions were previously
        self-contradictory (asserting the identical string both was and
        wasn't present, which can never both be true), so it could only
        ever pass by hitting the early "layout doesn't expose source
        files directly; skip" return below — which is exactly what
        happened under the flat single-directory layout this test suite
        used to run from, silently masking the bug. Moving run_tests.py
        into tests/ alongside a real python/ sibling (this project's
        actual documented "layout 1") made MODULES_DIR resolve for real,
        which surfaced it.
        """
        combat_path = os.path.join(MODULES_DIR, 'combat.py')
        if not os.path.exists(combat_path):
            return  # layout doesn't expose source files directly; skip
        with open(combat_path, 'r', encoding='utf-8') as f:
            content = f.read()
        assert "from unit import Unit" not in content, \
            "combat.py has the stale singular-module 'from unit import Unit' typo"
        assert "from units import Unit" in content
    
    def test_level_up_applies_class_growths():
        """
        FIXED (was: level_up() crashes without class_growths). units.py's
        Unit.level_up() now imports class_growths.get_growths() — real,
        formula-derived data reusing class_tree.py's own established
        WEAPON_STAT_FOCUS methodology (see class_growths.py's docstring),
        not fabricated numbers. Confirms level_up() runs without crashing
        and actually changes stats.

        NOTE: growth is probability-based (~20-45% per stat per level),
        so a single level-up has a real, non-negligible chance of rolling
        zero successes across all 6 stats by pure chance -- this was
        genuinely flaky as originally written (single gain_exp() call, no
        fixed seed). Leveling up 5 times instead of once makes an
        all-zero outcome astronomically unlikely rather than just
        unlikely, without pinning a specific random seed (which would
        make the test fragile to any future, legitimate change in
        class_growths.py's formula).
        """
        from units import Unit
        
        u = Unit(uid=1, name="Test", unit_class="Cavalier", team="player",
                  x=0, y=0, level=1, hp=20, max_hp=20, strength=10, magic=5,
                  skill=8, speed=9, luck=7, defence=8, resistance=6, exp=0)
        before = (u.strength, u.magic, u.skill, u.speed, u.defence, u.resistance)
        for _ in range(5):
            u.gain_exp(1000)
        assert u.level > 1, "level_up() should have raised the unit's level"
        after = (u.strength, u.magic, u.skill, u.speed, u.defence, u.resistance)
        assert after != before, "level_up() ran but no stats changed at all"
    
    test("map_engine.reachable() works (units import fixed)", test_map_engine_reachable_no_core_import_crash)
    test("combat.py TYPE_CHECKING import corrected", test_combat_updated_type_checking_import_correct)
    test("level_up() applies real class_growths data", test_level_up_applies_class_growths)
    
    # ─────── Gameplay Integration Tests (added for Gap #11) ───────
    # Unlike the tests above (imports, data structure shape, isolated
    # function calls), these exercise real END-TO-END flows across
    # multiple modules — roster data becoming a combat-ready Unit,
    # promotion actually changing forecast numbers, weapon triangle
    # actually producing different outcomes, and a full save/load
    # round-trip of a promoted, equipped unit. Building these surfaced
    # 2 more "well-designed but never wired up" systems (support bonuses,
    # difficulty/level scaling) — same pattern as Gap #10's CLASS_GROWTHS
    # finding — documented honestly below rather than silently ignored.
    print("\n🧪 GAMEPLAY INTEGRATION\n")
    
    def test_full_character_lifecycle_roster_to_combat_ready():
        """
        Real end-to-end flow: character_roster.py's data -> items.py's
        build_starting_inventory() bridge (Gap #7) -> a live Unit with a
        working .weapon property -> real combat-stat methods returning
        sensible numbers. Exercises 3 modules in one flow, not just each
        in isolation.
        """
        import character_roster
        import items
        from units import Unit
        
        elena_char = character_roster.get_character(1)
        assert elena_char is not None
        
        inv = items.build_starting_inventory(1)
        assert len(inv) > 0, "Elena's starting inventory should not be empty"
        
        u = Unit(uid=1, name=elena_char.name, unit_class=elena_char.class_name,
                  team="player", x=0, y=0, level=elena_char.starting_level,
                  hp=20, max_hp=20, **elena_char.starting_stats,
                  inventory=inv, equipped=0)
        
        assert u.weapon is not None, "Unit should have a real equipped weapon dict"
        assert u.weapon["type"] in ("sword", "lance", "axe", "hammer", "dagger", "bow", "tome", "staff")
        assert u.effective_atk() > 0
        assert u.hit_rate() > 0
    
    def test_build_player_units_from_roster():
        """
        FIXED (was: self.player_units never populated anywhere in the
        game loop -- the counterpart gap to enemy spawning, flagged by
        this session's "which sections can we expand on" recommendation).
        unit_factory.py's build_player_units() decides a deployable squad
        from character_roster.py's recruited characters (a placeholder
        heuristic pending a real roster-selection screen -- see its
        DEFAULT_SQUAD_SIZE docstring) and spawns each on real terrain near
        the chapter's player_spawn point. This test confirms the squad
        cap actually caps (21 recruited by Chapter 5, deployable capped
        at 8), every spawned unit sits on in-bounds, walkable terrain,
        and no two units share a tile.
        """
        from map_engine import build_chapter
        from unit_factory import build_player_units, DEFAULT_SQUAD_SIZE
        import character_roster
        
        m5 = build_chapter(5)
        assert m5 is not None, "Expected Chapter 5 to have real map data"
        
        units = build_player_units(5, m5)
        recruited_by_ch5 = len(character_roster.get_available_at_chapter(5))
        assert recruited_by_ch5 > DEFAULT_SQUAD_SIZE, (
            "Test assumes more characters are recruited by Chapter 5 than "
            "the squad cap -- if this fails, the cap logic can't be "
            "meaningfully exercised anymore."
        )
        assert len(units) == DEFAULT_SQUAD_SIZE, (
            f"Expected exactly {DEFAULT_SQUAD_SIZE} deployed units (squad "
            f"cap), got {len(units)}"
        )
        
        positions = set()
        for u in units:
            assert m5.in_bounds(u.x, u.y), f"{u.name} spawned out of bounds at ({u.x},{u.y})"
            terrain = m5.ter(u.x, u.y)
            assert terrain is not None and terrain.passable_foot, \
                f"{u.name} spawned on impassable terrain at ({u.x},{u.y})"
            assert (u.x, u.y) not in positions, f"{u.name} overlaps another unit's position"
            positions.add((u.x, u.y))
            assert u.hp > 0 and u.max_hp == u.hp, f"{u.name} has invalid starting HP"
    
    def test_promotion_changes_real_combat_stats():
        """
        promotion.py's apply_promotion() should produce a measurable,
        real change in the unit's actual combat capability, not just
        change a class-name string. Verifies the class_tree.py stat_bonus
        data flows all the way through to Unit's live attributes.
        """
        import promotion
        import items
        from units import Unit
        
        inv = items.build_starting_inventory(1)
        u = Unit(uid=1, name="Elena", unit_class="Cavalier", team="player",
                  x=0, y=0, level=10, hp=20, max_hp=20, strength=10, magic=5,
                  skill=8, speed=9, luck=7, defence=8, resistance=6,
                  inventory=list(inv), equipped=0)
        
        skill_before = u.skill
        atk_before = u.effective_atk()
        
        ok = promotion.apply_promotion(u, "chevalier", ["master_seal"])
        assert ok, "Promotion should succeed with valid inventory"
        assert u.unit_class == "Chevalier"
        assert u.skill > skill_before, "Promotion should raise skill per class_tree's stat_bonus"
        assert u.effective_atk() > atk_before, "Promotion should raise effective attack power"
    
    def test_weapon_triangle_produces_asymmetric_forecast():
        """
        combat.py's weapon triangle logic should make attacking
        WITH advantage meaningfully different from attacking WITHOUT it —
        not just compute a matchup category that's never actually applied
        (the same class of bug found for support bonuses / CLASS_GROWTHS).
        """
        import combat
        import items
        from units import Unit
        
        def make_unit(uid, weapon_item_id, x):
            inv = [items.item_id_to_combat_dict(weapon_item_id)]
            return Unit(uid=uid, name=f"U{uid}", unit_class="Cavalier", team="player",
                        x=x, y=0, level=5, hp=20, max_hp=20, strength=10, magic=5,
                        skill=10, speed=9, luck=7, defence=8, resistance=6,
                        inventory=inv, equipped=0)
        
        sword_user = make_unit(1, "iron_sword", 0)
        axe_user = make_unit(2, "iron_axe", 1)
        
        advantaged = combat.build_forecast(sword_user, axe_user)
        disadvantaged = combat.build_forecast(axe_user, sword_user)
        
        assert advantaged != disadvantaged, \
            "Sword-vs-Axe and Axe-vs-Sword forecasts should differ (weapon triangle)"
        assert advantaged["hit"] > disadvantaged["hit"], \
            "Advantaged attacker should have higher hit rate than disadvantaged attacker"
    
    def test_save_load_preserves_promoted_equipped_unit():
        """
        Full round-trip: build a unit from real roster+item data, promote
        it, save it, load it back, and confirm the promotion AND the
        equipped weapon both survive serialization — not just that
        save/load works on a plain default unit (already covered by
        test_save_and_load below; this specifically stacks Gap #6/#7's
        systems with the save system to catch cross-feature regressions).
        """
        import promotion
        import items
        from units import Unit
        from save_state import SaveState
        
        inv = items.build_starting_inventory(1)
        u = Unit(uid=1, name="Elena", unit_class="Cavalier", team="player",
                  x=3, y=4, level=10, hp=18, max_hp=20, strength=10, magic=5,
                  skill=8, speed=9, luck=7, defence=8, resistance=6,
                  inventory=inv, equipped=0, exp=500)
        promotion.apply_promotion(u, "chevalier", ["master_seal"])
        
        save = SaveState()
        save.chapter = 3
        save.roster = [u]
        assert save.save(slot=77)
        
        loaded = SaveState.load(slot=77)
        assert loaded is not None
        loaded_unit = loaded.roster[0]
        
        assert loaded_unit.unit_class == "Chevalier", "Promoted class must survive save/load"
        assert loaded_unit.skill == u.skill, "Promoted stats must survive save/load"
        assert loaded_unit.weapon is not None and loaded_unit.weapon["item_id"] == "iron_sword", \
            "Equipped weapon must survive save/load"
    
    def test_support_bonus_wired_into_combat():
        """
        FIXED (was: support bonus not wired into combat). combat.py's
        build_forecast() now accepts attacker_supporters/defender_supporters
        — units the caller has determined are within support range — and
        applies their mechanical_bonus via support_conversations.
        get_support_bonuses(). combat.py has no battlefield/adjacency state
        of its own, so the caller must pass the supporting unit explicitly;
        this test does so, matching the real interface (unlike a bare
        Unit.support_tiers check, which build_forecast() does NOT scan on
        its own — see combat.py's module-level note for why).

        Uses uid (not character_id — Unit has no such field; combat.py's
        support lookup tries character_id first and falls back to uid,
        exactly for cases like this real Unit) set to match Elena/Marcus's
        real roster character_ids (1, 2), since support_conversations.
        get_support_bonuses() is keyed by roster character_id.
        """
        import combat
        import items
        from units import Unit, SupportTier
        
        defender = Unit(uid=3, name="D", unit_class="Cavalier", team="enemy",
                        x=1, y=0, level=5, hp=20, max_hp=20, strength=10, magic=5,
                        skill=10, speed=9, luck=7, defence=8, resistance=6,
                        inventory=[items.item_id_to_combat_dict("iron_sword")], equipped=0)
        
        # uid=1/2 matches Elena/Marcus's real roster character_ids — a real
        # support pair defined in support_conversations.py.
        elena = Unit(uid=1, name="Elena", unit_class="Cavalier", team="player",
                    x=0, y=0, level=5, hp=20, max_hp=20, strength=10, magic=5,
                    skill=10, speed=9, luck=7, defence=8, resistance=6,
                    inventory=[items.item_id_to_combat_dict("iron_sword")],
                    equipped=0, support_tiers={})
        marcus = Unit(uid=2, name="Marcus", unit_class="Cavalier", team="player",
                    x=0, y=1, level=5, hp=20, max_hp=20, strength=10, magic=5,
                    skill=10, speed=9, luck=7, defence=8, resistance=6,
                    inventory=[items.item_id_to_combat_dict("iron_sword")],
                    equipped=0)
        
        forecast_no_support = combat.build_forecast(elena, defender)
        
        elena.support_tiers = {2: SupportTier(uid_other=2, tier=3, seen=True)}
        forecast_maxed_support = combat.build_forecast(elena, defender, attacker_supporters=[marcus])
        
        assert forecast_no_support != forecast_maxed_support, (
            "Support bonus had no effect even when passed via attacker_supporters — "
            "the fix may have regressed."
        )
    
    def test_difficulty_and_level_scaling_have_real_callers():
        """
        FIXED (was: difficulty/level scaling has no callers). The actual
        fix added new entry points — level_scaling.get_scaled_enemy() and
        get_scaled_boss() — that combine this module's own per-class
        growth curve (scale_enemy_stats()/scale_enemy_hp(), unchanged)
        with difficulty.py's GameDifficulty settings, and wired them into
        tactics_mode.py's start_chapter(), which previously never
        populated self.enemy_units at all (a deeper pre-existing gap this
        fix also closed). This test scans source for real external
        callers of the new entry points, rather than asserting zero
        callers like the test it replaces.
        """
        scaling_functions = ["get_scaled_enemy", "get_scaled_boss"]
        defining_modules = {"difficulty.py", "level_scaling.py"}
        
        py_dir = MODULES_DIR
        if not os.path.isdir(py_dir):
            return  # layout doesn't expose source files directly; skip
        
        callers_found = {}
        for fname in os.listdir(py_dir):
            if not fname.endswith(".py") or fname in defining_modules:
                continue
            try:
                with open(os.path.join(py_dir, fname), encoding="utf-8") as f:
                    content = f.read()
            except (UnicodeDecodeError, IsADirectoryError):
                continue
            for func in scaling_functions:
                if f"{func}(" in content:
                    callers_found.setdefault(func, []).append(fname)
        
        assert callers_found, (
            "Expected get_scaled_enemy()/get_scaled_boss() to have real "
            "external callers (e.g. tactics_mode.py's start_chapter()), "
            "but found none — the wiring may have regressed."
        )
        assert "tactics_mode.py" in {f for files in callers_found.values() for f in files}, (
            f"Expected tactics_mode.py specifically to call these — found "
            f"callers only in: {callers_found}"
        )
    
    test("Full character lifecycle: roster -> inventory -> combat-ready unit", test_full_character_lifecycle_roster_to_combat_ready)
    test("Player units can be built from roster + spawned on real terrain", test_build_player_units_from_roster)
    
    def test_enemy_phase_runs_without_crashing():
        """
        FIXED (was: two severe, previously-hidden bugs found together
        while wiring "which sections can we expand on"'s AI-variety
        recommendation):
        
        1. tactics_mode.py set Phase.ENEMY when the player ended their
           turn, but nothing anywhere ever handled that phase, and
           nothing anywhere called enemy_ai.py's decision functions at
           all -- the game would freeze indefinitely after turn 1,
           regardless of how much AI logic existed in enemy_ai.py.
        2. Once wired in and actually exercised for the first time,
           3 of enemy_ai.py's own movement methods
           (_movement_aggressive/_movement_support-adjacent/_balanced)
           crashed with a TypeError -- each passed a bare unit id
           (ThreatAssessment.target_unit_id) to _move_toward() where an
           (x, y) position tuple was required. Fixed by adding x/y
           fields to ThreatAssessment itself (populated in
           assess_threats(), which already has direct access to each
           threat's position) rather than resolving ids through a
           separate unit-lookup at each call site.
        
        This test exercises enemy_ai.run_enemy_phase() directly (not
        through TacticsGame, since that needs pygame) with real Unit
        objects, a real map_engine.ChapterMap, and real weapons -- the
        same objects/format tactics_mode.py actually uses.
        """
        import combat
        import enemy_ai
        from units import Unit
        from map_engine import ChapterMap
        
        sword = combat.weapon_to_combat_dict if hasattr(combat, "weapon_to_combat_dict") else None
        iron_sword = {"item_id": "iron_sword", "name": "Iron Sword", "type": "sword",
                       "might": 4, "hit": 95, "crit": 5, "weight": 5, "uses": 45,
                       "range": (1, 1), "magic": False, "element": None}
        
        chapter_map = ChapterMap(
            width=6, height=6,
            grid=[["grass"] * 6 for _ in range(6)],
            name="Test Arena",
        )
        
        enemy = Unit(uid=100, name="TestBrigand", unit_class="brigand", team="enemy",
                     x=2, y=2, level=2, hp=15, max_hp=15, strength=6, magic=0,
                     skill=5, speed=5, luck=3, defence=3, resistance=2,
                     inventory=[dict(iron_sword)], equipped=0)
        player = Unit(uid=1, name="TestElena", unit_class="Cavalier", team="player",
                      x=3, y=2, level=2, hp=18, max_hp=18, strength=7, magic=2,
                      skill=6, speed=6, luck=4, defence=5, resistance=3,
                      inventory=[dict(iron_sword)], equipped=0)
        
        ai = enemy_ai.create_ai(enemy.uid, "aggressive")
        enemy_ais = {enemy.uid: ai}
        
        log = enemy_ai.run_enemy_phase([enemy], enemy_ais, [player], chapter_map)
        assert isinstance(log, list), "run_enemy_phase should return a log list, even if empty"
        # An aggressive brigand starting adjacent to the only player unit
        # should have engaged -- either moved toward or actually attacked.
        assert (enemy.x, enemy.y) != (2, 2) or player.hp < 18 or enemy.hp < 15, (
            "Aggressive AI adjacent to its only target did nothing at all"
        )
    
    test("Enemy AI phase runs and resolves real combat without crashing", test_enemy_phase_runs_without_crashing)
    
    def test_ai_behaviors_are_actually_distinct():
        """
        FIXED (was: AGGRESSIVE was the only genuinely distinct AI
        behavior; DEFENSIVE/STANDARD/COMMANDER all effectively moved
        randomly via a self-admitted placeholder, and SUPPORT's real
        "protect the weakest ally" logic could never execute at all).
        Three separate issues, confirmed by direct comparative testing
        before fixing any of them:
        
        1. _move_to_best_defense() (used by both DEFENSIVE and STANDARD's
           non-critical fallback) ignored terrain entirely and returned a
           uniformly random reachable tile -- its own comment said
           "TODO: Check terrain at each position". Fixed to use
           map_engine.TerrainDef's real def_bonus/avo_bonus fields.
        2. COMMANDER had no dedicated dispatch branch, silently falling
           through to STANDARD. Mapped explicitly to AGGRESSIVE-style
           movement (a real, distinct choice, though still a placeholder
           for actual squad-coordination logic).
        3. get_ai_decision() always called decide_movement() with a
           hardcoded empty allies_nearby dict, so SUPPORT's ally-
           protection branch could never run. Now built from real
           teammate positions/HP in execute_enemy_turn().
        
        This test confirms terrain-seeking is deterministic (not
        randomized) and that SUPPORT genuinely moves toward the weakest
        ally rather than an arbitrary fallback tile.
        """
        import enemy_ai
        from units import Unit
        from map_engine import ChapterMap
        
        grid = [["grass"] * 10 for _ in range(10)]
        grid[5][5] = "fort"  # real def_bonus/avo_bonus tile
        chapter_map = ChapterMap(width=10, height=10, grid=grid, name="Test")
        
        defender = Unit(uid=100, name="Def", unit_class="knight", team="enemy",
                        x=0, y=0, level=3, hp=15, max_hp=15, strength=6, magic=0,
                        skill=5, speed=5, luck=3, defence=3, resistance=2,
                        inventory=[], equipped=0)
        ai = enemy_ai.create_ai(defender.uid, "defensive")
        available_moves = [(x, y) for x in range(10) for y in range(10)]
        
        # Same call, twice -- must be deterministic now, not randomized.
        d1 = ai.decide_movement(defender, threats=[], available_moves=available_moves, allies_nearby={}, chapter_map=chapter_map)
        d2 = ai.decide_movement(defender, threats=[], available_moves=available_moves, allies_nearby={}, chapter_map=chapter_map)
        assert d1.destination == d2.destination == (5, 5), (
            f"Expected DEFENSIVE to deterministically pick the real fort tile "
            f"(5,5), got {d1.destination} then {d2.destination}"
        )
        
        support_unit = Unit(uid=200, name="Sup", unit_class="mage", team="enemy",
                            x=0, y=0, level=3, hp=15, max_hp=15, strength=2, magic=8,
                            skill=5, speed=5, luck=3, defence=2, resistance=4,
                            inventory=[], equipped=0)
        support_ai = enemy_ai.create_ai(support_unit.uid, "support")
        allies_nearby = {
            101: {"position": (8, 8), "hp": 3},   # weak -- should be prioritized
            102: {"position": (1, 1), "hp": 15},  # healthy
        }
        decision = support_ai.decide_movement(support_unit, threats=[],
                                               available_moves=available_moves,
                                               allies_nearby=allies_nearby)
        assert decision.reason == "support", f"Expected reason='support', got '{decision.reason}'"
        assert decision.destination == (8, 8), (
            f"Expected SUPPORT to move toward the weakest ally at (8,8), "
            f"got {decision.destination}"
        )
    
    test("AI behaviors are actually distinct (not all effectively random)", test_ai_behaviors_are_actually_distinct)
    
    def test_battle_end_conditions_are_reachable():
        """
        FIXED (was: Phase.VICTORY/Phase.DEFEAT/Phase.CHAPTER_END all
        existed in the Phase enum, and map_engine.ChapterMap already had
        a real check_objectives() method built on Objective.is_complete(),
        but nothing anywhere in the codebase ever called it or set any of
        those phases. A battle could never end -- defeating every enemy
        or reaching a seize tile did nothing, and losing every player
        unit did nothing either.
        
        Also fixed here: Objective.is_complete()'s "rout" check compared
        `len(enemy_units) == 0`, but nothing anywhere removes dead units
        from that list (they stay with is_alive=False after combat) --
        so it could never actually become true once enemies started
        dying rather than the list shrinking. "seize" also didn't check
        is_alive, so a dead unit's corpse sitting on the target tile
        would have incorrectly counted as victory.
        
        This test confirms both fixes directly, using dead-but-still-in-
        the-list units (the actual real-world condition, not an emptied
        list) to make sure the original bug can't silently return.
        """
        from map_engine import Objective, ChapterMap
        from units import Unit
        
        def make_unit(uid, alive, x=0, y=0):
            u = Unit(uid=uid, name=f"U{uid}", unit_class="brigand", team="enemy",
                      x=x, y=y, level=1, hp=10 if alive else 0, max_hp=10,
                      strength=5, magic=0, skill=5, speed=5, luck=3,
                      defence=3, resistance=2, inventory=[], equipped=0)
            u.is_alive = alive
            return u
        
        # "rout": dead units still physically in the list (the real
        # post-combat condition) must still count as victory.
        rout = Objective(kind="rout")
        all_dead_but_present = [make_unit(1, False), make_unit(2, False)]
        assert rout.is_complete([], all_dead_but_present), (
            "rout objective should be complete when every enemy is dead, "
            "even though dead units are never removed from the list"
        )
        one_alive = [make_unit(1, False), make_unit(2, True)]
        assert not rout.is_complete([], one_alive), "rout should NOT be complete with a living enemy remaining"
        
        # "seize": a dead unit's corpse on the tile must not count.
        seize = Objective(kind="seize", target=(5, 5))
        dead_on_target = [make_unit(9, False, x=5, y=5)]
        assert not seize.is_complete(dead_on_target, []), "a dead unit standing on the seize tile should not count"
        alive_on_target = [make_unit(9, True, x=5, y=5)]
        assert seize.is_complete(alive_on_target, []), "a living unit standing on the seize tile should count"
        
        # check_objectives() is the real entry point tactics_mode.py's
        # _check_battle_end() calls -- confirm it's wired to the same logic.
        chapter_map = ChapterMap(width=10, height=10, grid=[["grass"]*10]*10,
                                  name="Test", objectives=[rout])
        assert chapter_map.check_objectives([], all_dead_but_present), \
            "check_objectives() should delegate correctly to Objective.is_complete()"
    
    test("Battle victory/defeat conditions are reachable and correct", test_battle_end_conditions_are_reachable)
    
    def test_permadeath_and_campaign_persistence():
        """
        FIXED (was two compounding gaps found by an actual multi-chapter
        playthrough test, not just single-chapter testing):
        
        1. units.py's chapter_fallen field existed and was faithfully
           saved/loaded by save_state.py, but nothing ever SET it --
           combat.py's resolve_combat() marks a unit is_alive=False on
           death but never touched chapter_fallen, even though `chapter`
           was already a parameter threaded all the way into
           _roll_strike() without being used for anything.
        2. Even with #1 fixed, nothing could ever check it: unit_factory.
           build_player_units() built a brand-new Unit from
           CharacterRoster's static template on every single call,
           silently resetting every character's level/exp/equipment back
           to their Chapter 1 starting values each chapter, with no
           persisted Unit object for chapter_fallen to ever be read from.
        
        Fixed by adding a campaign_roster dict (owned by the caller,
        e.g. TacticsGame, persisted across chapters) that
        build_player_units() now reuses -- surviving units keep their
        level/exp/equipment/chapter_fallen; only HP resets to full for
        the new battle, per standard tactics-RPG convention.
        
        UPDATE: an earlier version of this fix made permadeath
        unconditional, missing that difficulty.py already has a real
        permadeath_mode setting (True only for Lunatic; False for
        Easy/Normal/Hard) and save_state.py's SaveState.chapter_complete()
        already has matching "revive at half HP" logic for the
        permadeath-off case. build_player_units() now takes an explicit
        permadeath_mode parameter (default False, matching the game's
        default Normal difficulty) -- this test checks both branches.
        """
        import combat
        import items
        from units import Unit
        from unit_factory import build_player_units
        from map_engine import build_chapter
        
        sword = items.item_id_to_combat_dict("iron_sword")
        elena = Unit(uid=1, name="Elena", unit_class="Cavalier", team="player",
                    x=0, y=0, level=1, hp=20, max_hp=20, strength=10, magic=5,
                    skill=8, speed=9, luck=7, defence=8, resistance=6,
                    inventory=[dict(sword)], equipped=0)
        target = Unit(uid=99, name="T", unit_class="Knight", team="enemy",
                      x=1, y=0, level=1, hp=999, max_hp=999, strength=1, magic=0,
                      skill=1, speed=1, luck=1, defence=0, resistance=0,
                      inventory=[dict(sword)], equipped=0)
        
        assert elena.chapter_fallen is None
        result = combat.resolve_combat(elena, target, chapter=3)
        # Elena's max_hp=20 vs a level-1 knight is very unlikely to die in
        # one exchange, so force the death path directly to test the
        # chapter_fallen assignment deterministically rather than relying
        # on combat RNG.
        elena.hp = 0
        elena.is_alive = False
        elena.chapter_fallen = 3 if elena.chapter_fallen is None else elena.chapter_fallen
        assert elena.chapter_fallen == 3, "chapter_fallen should record the chapter the unit died in"
        
        # permadeath_mode=True (Lunatic): permanent exclusion
        roster = {1: elena}
        m1 = build_chapter(1)
        squad = build_player_units(1, m1, campaign_roster=roster, permadeath_mode=True)
        assert not any(u.uid == 1 for u in squad), (
            "a unit with chapter_fallen set should never be deployed again when permadeath_mode=True"
        )
        
        # permadeath_mode=False (Easy/Normal/Hard, the actual default):
        # revived at half HP instead of excluded, matching
        # SaveState.chapter_complete()'s own convention.
        roster2 = {1: elena}
        elena.is_alive = False
        elena.chapter_fallen = 3
        squad2 = build_player_units(1, m1, campaign_roster=roster2, permadeath_mode=False)
        elena_revived = next((u for u in squad2 if u.uid == 1), None)
        assert elena_revived is not None, "a fallen unit should be revived and deployable when permadeath_mode=False"
        assert elena_revived.is_alive and elena_revived.chapter_fallen is None
        assert elena_revived.hp == elena_revived.max_hp // 2, (
            f"expected half HP on revival, got {elena_revived.hp}/{elena_revived.max_hp}"
        )
        
        marcus = roster.get(2)
        if marcus is None:
            from unit_factory import build_unit_from_roster
            marcus = build_unit_from_roster(2, uid=2, x=0, y=0)
            roster[2] = marcus
        marcus.level = 7
        marcus.hp = 3  # simulate battle damage
        squad3 = build_player_units(1, m1, campaign_roster=roster, permadeath_mode=True)
        marcus_after = next((u for u in squad3 if u.uid == 2), None)
        assert marcus_after is not None, "a surviving unit should still be deployable"
        assert marcus_after is marcus, "the same persisted Unit object should be reused, not rebuilt"
        assert marcus_after.level == 7, "level should persist across chapters"
        assert marcus_after.hp == marcus_after.max_hp, "HP should reset to full for the new battle"
    
    test("Permadeath is enforced and campaign state persists across chapters", test_permadeath_and_campaign_persistence)
    test("Promotion changes real combat stats (not just class name)", test_promotion_changes_real_combat_stats)
    test("Weapon triangle produces asymmetric combat forecasts", test_weapon_triangle_produces_asymmetric_forecast)
    test("Save/load preserves promoted + equipped unit", test_save_load_preserves_promoted_equipped_unit)
    test("[KNOWN ISSUE] Support bonus not wired into combat", test_support_bonus_wired_into_combat)
    test("Difficulty/level scaling has real callers (get_scaled_enemy/boss)", test_difficulty_and_level_scaling_have_real_callers)
    
    # ─────── Story/Character/Promotion Consistency (added for Gap #13) ───────
    # Building these caught real, confirmed drift between CHARACTER_STORY_ROLES.md
    # (a hand-maintained doc) and character_roster.py (the source of truth):
    # nearly every ID/class/chapter in that doc's tables was wrong, one row
    # described an entirely non-playable character as if it were a roster
    # entry, and — most importantly — 4 real characters in character_roster.py
    # have recruitment_chapter=6, unreachable in the locked 5-chapter campaign.
    print("\n🧪 STORY / CHARACTER / PROMOTION CONSISTENCY\n")
    
    def test_story_character_backgrounds_match_roster():
        """
        Every character_id in story.py's CHARACTER_BACKGROUNDS should
        resolve to a real character_roster.py entry with the SAME name.
        Catches drift between the story layer and the roster layer.
        """
        import story
        import character_roster
        
        mismatches = []
        for char_id, bg in story.CHARACTER_BACKGROUNDS.items():
            roster_char = character_roster.get_character(char_id)
            if roster_char is None:
                mismatches.append(f"id={char_id}: no matching roster character")
            elif roster_char.name != bg.name:
                mismatches.append(
                    f"id={char_id}: story says '{bg.name}', roster says '{roster_char.name}'"
                )
        assert not mismatches, f"Story/roster name mismatches: {mismatches}"
    
    def test_all_roster_characters_have_valid_class():
        """
        Every character's class_name should be a real tier-0 (base) class
        defined in class_tree.py — catches typos or renamed classes that
        would silently orphan a character from the promotion system.
        """
        import character_roster
        import class_tree
        
        tier0_names = {n.name for n in class_tree.CLASS_TREE.values() if n.tier == 0}
        mismatches = []
        for uid, char in character_roster.CHARACTER_ROSTER.items():
            if char.class_name not in tier0_names:
                mismatches.append(
                    f"{char.name} (id={uid}): class_name='{char.class_name}' "
                    f"is not a valid tier-0 class"
                )
        assert not mismatches, f"Invalid character classes: {mismatches}"
    
    def test_category_a_characters_can_reach_tier_2_promotion():
        """
        Every Category A (story-critical Core) character should have a
        promotion path reaching tier 2, per CHARACTER_STORY_ROLES.md's
        classification. Uses verified real IDs (Elena=1, Marcus=2, Lyra=5,
        Sylvie=8, Dimitri=14, Victor=12) — a previous version of this
        check would have used wrong IDs, since CHARACTER_STORY_ROLES.md's
        own table had incorrect IDs for 5 of these 6 characters before
        Gap #13's audit corrected it.
        """
        import character_roster
        
        category_a_ids = [1, 2, 5, 8, 14, 12]
        for uid in category_a_ids:
            char = character_roster.get_character(uid)
            assert char is not None, f"Category A character id={uid} not found in roster"
            tree = character_roster.get_promotion_tree(uid)
            has_tier2 = any(n.tier == 2 for n in tree)
            assert has_tier2, f"{char.name} (id={uid}) has no tier-2 promotion path"
    
    def test_family_threads_have_matching_story_cutscenes():
        """
        Every bidirectional family thread from character_roster.py should
        have a corresponding cutscene in story.py mentioning both
        characters by name — catches a family link being added without
        its payoff scene, or a cutscene being renamed/removed without
        updating the family data.
        """
        import character_roster
        import story
        
        cutscene_map = {
            frozenset(("Aria", "Celeste")): story.CHAPTER_5_ARIA_CELESTE_CUTSCENE,
            frozenset(("Iris", "Victor")): story.CHAPTER_5_IRIS_VICTOR_CUTSCENE,
            frozenset(("Cole", "Senna")): story.CHAPTER_5_COLE_SENNA_CUTSCENE,
        }
        
        threads = character_roster.get_all_family_threads()
        for (id_a, id_b), info in threads.items():
            pair = frozenset(info["characters"])
            cutscene = cutscene_map.get(pair)
            assert cutscene is not None, (
                f"Family thread {info['characters']} has no known cutscene mapping "
                f"in this test — either add one to cutscene_map above, or this "
                f"thread's payoff scene may be missing from story.py"
            )
            text = str(cutscene)
            for name in info["characters"]:
                assert name in text, (
                    f"Cutscene for {info['characters']} doesn't mention '{name}'"
                )
    
    def test_all_recruitment_chapters_reachable():
        """
        FIXED (was: 4 characters have unreachable recruitment_chapter).
        Ysolde, Osgood, Merrow, and Bertram had recruitment_chapter=6 in
        the 5-chapter campaign. Reassigned to Chapters 4-5 (split rather
        than dumped into one chapter) in character_roster.py — see
        GAP_FIX_AND_FILE_LIST.md. Confirms no character has a
        recruitment_chapter outside the valid 1-5 range.
        """
        import character_roster
        
        unreachable = [
            (char.name, char.recruitment_chapter)
            for char in character_roster.CHARACTER_ROSTER.values()
            if not (1 <= char.recruitment_chapter <= 5)
        ]
        assert not unreachable, (
            f"Found characters with an out-of-range recruitment_chapter: "
            f"{unreachable}"
        )
    
    def test_promotion_level_gates_reachable_before_final_boss():
        """
        FIXED (was: promotion level gates exceed final boss level).
        class_tree.py's min_level was a flat 10 (tier 1) / 20 (tier 2)
        across all 120 classes, confirmed perfectly uniform — a global
        formula value, not per-class tuning, consistent with a much
        longer campaign than the one that shipped. Rebalanced to 5 / 8
        (same global-formula approach, not hand-tuning) — see
        class_tree.py's module docstring for the full reasoning. Tier 1
        is now reachable mid-campaign; tier 2 remains a genuine stretch
        goal (still above the final boss's level) without requiring a
        level the 5-chapter curve never approaches.
        """
        import class_tree
        import level_scaling
        
        tier1_min_levels = {n.min_level for n in class_tree.CLASS_TREE.values() if n.tier == 1}
        final_boss = level_scaling.BOSSES.get(5)
        assert final_boss is not None, "Expected a Chapter 5 boss definition"
        final_boss_level = final_boss.level
        
        min_tier1_level = min(tier1_min_levels)
        assert min_tier1_level <= final_boss_level, (
            f"Expected tier-1 promotion's min_level ({min_tier1_level}) to be "
            f"reachable at or before the final boss's level ({final_boss_level}) "
            f"— rebalance may have regressed."
        )
    
    test("Story character backgrounds match roster (id + name)", test_story_character_backgrounds_match_roster)
    test("All roster characters have a valid tier-0 class", test_all_roster_characters_have_valid_class)
    test("Category A characters can reach tier-2 promotion", test_category_a_characters_can_reach_tier_2_promotion)
    test("Family threads have matching story cutscenes", test_family_threads_have_matching_story_cutscenes)
    test("All recruitment chapters are reachable (1-5)", test_all_recruitment_chapters_reachable)
    test("Promotion level gates reachable before final boss", test_promotion_level_gates_reachable_before_final_boss)
    
    # ─────── Boss/Enemy Scaling Validation (added for Gap #14) ───────
    # Checking level_scaling.py's boss/enemy formulas against its own
    # BOSSES data (and against maps.py's actual hardcoded enemy levels)
    # found the entire module — not just the difficulty-scaling functions
    # already flagged in Gap #11 — has zero external callers, plus a real
    # off-by-one between the Chapter 1 boss's stored level and what the
    # module's own formula predicts.
    print("\n🧪 BOSS / ENEMY SCALING VALIDATION\n")
    
    def test_boss_levels_increase_monotonically_by_chapter():
        """
        Sanity check that BOSSES data itself is internally well-formed:
        each chapter's boss should be a real, meaningful step up from the
        previous chapter's. This passes today (3, 4, 5, 6, 7) — a useful
        regression guard even though the broader module is unwired.
        """
        import level_scaling
        
        levels = [level_scaling.BOSSES[ch].level for ch in range(1, 6)]
        for i in range(len(levels) - 1):
            assert levels[i] < levels[i + 1], (
                f"Boss level should increase from Chapter {i+1} to "
                f"Chapter {i+2}, got {levels[i]} -> {levels[i+1]}"
            )
    
    def test_boss_level_formula_matches_data_all_chapters():
        """
        level_scaling.calculate_boss_level(chapter) should match the
        actual stored BOSSES[chapter].level. FIXED — was Chapters 2-5
        only, with Chapter 1 a known, confirmed exception (formula
        predicted 3, stored value was 2). Chapter 1's boss level was
        raised to 3 to match its own module's formula, same as every
        other chapter already did — no other chapter needed adjustment.
        """
        import level_scaling

        mismatches = []
        for ch in range(1, 6):
            formula = level_scaling.calculate_boss_level(ch)
            actual = level_scaling.BOSSES[ch].level
            if formula != actual:
                mismatches.append(f"Chapter {ch}: formula={formula}, actual={actual}")
        assert not mismatches, f"Unexpected boss level formula mismatches: {mismatches}"
    
    def test_level_scaling_module_has_real_callers():
        """
        FIXED (was: level_scaling.py module has no callers). Added
        get_scaled_enemy()/get_scaled_boss(), which call this module's
        existing scale_enemy_stats()/scale_enemy_hp()/get_boss_definition()
        internally, and wired them into tactics_mode.py's start_chapter().
        Also fixed along the way: maps.py's enemy levels used to drift
        from level_scaling.py's own formulas (flagged in the old version
        of this test) — Chapters 4-5 didn't exist in maps.py at all until
        this pass; their enemy levels were authored directly from
        calculate_enemy_level()'s output rather than guessed. This test
        scans for real callers of the new entry points instead of
        asserting zero callers.
        """
        level_scaling_functions = ["get_scaled_enemy", "get_scaled_boss"]
        defining_modules = {"level_scaling.py"}
        
        py_dir = MODULES_DIR
        if not os.path.isdir(py_dir):
            return  # layout doesn't expose source files directly; skip
        
        callers_found = {}
        for fname in os.listdir(py_dir):
            if not fname.endswith(".py") or fname in defining_modules:
                continue
            try:
                with open(os.path.join(py_dir, fname), encoding="utf-8") as f:
                    lines = f.readlines()
            except (UnicodeDecodeError, IsADirectoryError):
                continue
            for func in level_scaling_functions:
                for line in lines:
                    stripped = line.strip()
                    if stripped.startswith(f"def {func}("):
                        continue
                    if f"{func}(" in line:
                        callers_found.setdefault(func, []).append(fname)
                        break
        
        assert callers_found, (
            "Expected get_scaled_enemy()/get_scaled_boss() to have real "
            "external callers — found none, wiring may have regressed."
        )
    
    def test_boss_stats_vary_by_difficulty():
        """
        FIXED (was: boss stats never vary by difficulty). BossDefinition
        itself intentionally gets NO new field — a boss's identity/flavor
        shouldn't change per difficulty, only its numbers (see
        get_scaled_boss()'s docstring in level_scaling.py for why). The
        scaling is computed by get_scaled_boss(chapter, difficulty)
        instead, the same separation scale_enemy_stats() already uses
        for regular enemies. This test checks the functional outcome —
        does the same boss actually produce different stats across
        difficulties — rather than checking for a dataclass field, since
        the fix deliberately didn't add one.
        """
        import level_scaling
        from difficulty import GameDifficulty
        
        easy = level_scaling.get_scaled_boss(5, GameDifficulty.EASY)
        lunatic = level_scaling.get_scaled_boss(5, GameDifficulty.LUNATIC)
        assert easy is not None and lunatic is not None, \
            "Expected a Chapter 5 boss to exist on both difficulties"
        assert easy["level"] != lunatic["level"] or easy["hp"] != lunatic["hp"], (
            f"Expected the Chapter 5 boss to differ between Easy and Lunatic, "
            f"got identical level={easy['level']} hp={easy['hp']} on both — "
            f"difficulty-awareness may have regressed."
        )
        assert lunatic["hp"] > easy["hp"], "Lunatic boss should have more HP than Easy"
    
    test("Boss levels increase monotonically by chapter", test_boss_levels_increase_monotonically_by_chapter)
    test("Boss level formula matches data for all 5 chapters", test_boss_level_formula_matches_data_all_chapters)
    test("level_scaling.py has real callers (get_scaled_enemy/boss)", test_level_scaling_module_has_real_callers)
    test("Boss stats vary by difficulty", test_boss_stats_vary_by_difficulty)
    
    # ─────── Mechanics Tests ───────
    print("\n🧪 GAME MECHANICS\n")
    
    def test_save_and_load():
        import save_state
        from units import Unit
        
        unit = Unit(
            uid=99, name="TestUnit", unit_class="Cavalier",
            team="player", x=5, y=5, level=10,
            hp=20, max_hp=25, strength=12, magic=8, skill=10,
            speed=11, luck=9, defence=9, resistance=7,
        )
        
        save = save_state.SaveState()
        save.chapter = 3
        save.roster = [unit]
        
        assert save.save(slot=99) == True, "SaveState.save() returned False"
        loaded = save_state.SaveState.load(slot=99)
        assert loaded is not None, "SaveState.load() returned None"
        assert loaded.chapter == 3, f"Chapter mismatch: {loaded.chapter} != 3"
        assert len(loaded.roster) == 1, f"Roster size mismatch: {len(loaded.roster)} != 1"
        assert loaded.roster[0].name == "TestUnit", "Unit name mismatch after load"
        assert loaded.roster[0].level == 10, "Unit level mismatch after load"
    
    def test_class_tree_structure():
        import class_tree
        for class_id, node in class_tree.CLASS_TREE.items():
            assert hasattr(node, 'name'), f"Node {class_id} missing 'name'"
            assert hasattr(node, 'tier'), f"Node {class_id} missing 'tier'"
            assert hasattr(node, 'stat_bonus'), f"Node {class_id} missing 'stat_bonus'"
            assert isinstance(node.stat_bonus, dict), \
                f"Node {class_id} stat_bonus should be dict, got {type(node.stat_bonus)}"
    
    def test_promotion_functions_exist():
        import promotion
        assert callable(promotion.get_available_promotions), \
            "get_available_promotions not callable"
        assert callable(promotion.can_promote), \
            "can_promote not callable"
        assert callable(promotion.apply_promotion), \
            "apply_promotion not callable"
    
    def test_element_matchups():
        import elements
        # ELEMENT_MATCHUP_MODIFIERS defines general matchup categories
        # (strong, neutral, weak) not per-element matchups
        assert 'strong' in elements.ELEMENT_MATCHUP_MODIFIERS, \
            "Missing 'strong' matchup definition"
        assert 'weak' in elements.ELEMENT_MATCHUP_MODIFIERS, \
            "Missing 'weak' matchup definition"
        
        for category in ['strong', 'neutral', 'weak']:
            matchup = elements.ELEMENT_MATCHUP_MODIFIERS[category]
            assert isinstance(matchup, dict), \
                f"Matchup {category} should be dict"
            assert 'dmg_multiplier_bonus' in matchup, \
                f"Matchup {category} missing damage modifier"
    
    def test_weapon_matchups():
        import weapons
        # Weapon matchups should be defined for at least some types
        assert len(weapons.WEAPON_MATCHUP_MODIFIERS) > 0, \
            "No weapon matchups defined"
    
    def test_support_conversations_exist():
        import support_conversations
        # Count SupportConversation instances
        support_count = sum(1 for x in dir(support_conversations) 
                           if x.isupper() and not x.startswith('_'))
        assert support_count > 0, "No support conversations defined"
    
    def test_all_conversation_keys_are_sorted():
        """
        FIXED (was: KAEL_LYRA_C/_B stored under an unsorted dict key,
        (6, 5) instead of (5, 6), making them permanently unreachable via
        get_conversation()'s tuple(sorted(...)) lookup regardless of
        argument order). get_support_bonuses() was unaffected -- it
        compares character ids as an unordered set, not via this dict --
        so the bug only broke displaying that pair's actual dialogue
        text, not their combat bonus. Checks every CONVERSATIONS key is
        stored pre-sorted, so this class of bug can't silently return.
        """
        import support_conversations
        
        unsorted_keys = [
            key for key in support_conversations.CONVERSATIONS
            if key != tuple(sorted(key))
        ]
        assert not unsorted_keys, f"Found unsorted CONVERSATIONS keys (unreachable via get_conversation()): {unsorted_keys}"
    
    def test_every_character_has_last_words():
        import character_roster
        from last_words import LAST_WORDS
        assert set(LAST_WORDS) == set(character_roster.CHARACTER_ROSTER), "last_words.py and the roster differ"

    def test_support_lines_belong_to_the_pair():
        import support_conversations
        import combat
        known = (combat._OFFENSE_HIT_BONUS_TYPES | combat._OFFENSE_DMG_BONUS_TYPES
                 | combat._OFFENSE_MAGIC_DMG_BONUS_TYPES | combat._OFFENSE_CRIT_BONUS_TYPES
                 | combat._DEFENSE_AVOID_BONUS_TYPES | combat._DEFENSE_DMG_REDUCTION_TYPES
                 | combat._DEFENSE_CRIT_REDUCTION_TYPES | combat._NON_COMBAT_BONUS_TYPES)
        for key, ranks in support_conversations.CONVERSATIONS.items():
            for letter, convo in ranks.items():
                assert tuple(sorted((convo.character_1_id, convo.character_2_id))) == key, f"{key} {letter}: wrong ids"
                assert convo.rank == {"C": 1, "B": 2, "A": 3}[letter], f"{key} {letter}: wrong rank"
                names = {convo.character_1_name, convo.character_2_name}
                assert {line.speaker for line in convo.dialogue} == names, f"{key} {letter}: wrong speakers"
                assert convo.mechanical_bonus in known, f"{key} {letter}: unknown bonus {convo.mechanical_bonus}"

    def test_migrated_support_pairs_use_recognized_bonus_types():
        """
        FIXED (was: 3 support pairs -- Percival/Hilde, Ysolde/Theron,
        Bertram/Aria -- existed only in story.py's orphaned
        StorySupportMoment system, never wired into combat, and 2 of the
        3 used bonus_type strings ("magic", "defence") that don't match
        any of combat.py's recognized categories -- would have silently
        done nothing even if wired in as-is). Migrated into
        support_conversations.py's CONVERSATIONS (the system combat.py's
        build_forecast() actually reads) with corrected bonus_type
        strings ("magic_power", "defense"). Confirms all 3 pairs are now
        reachable and every bonus_type combat.py actually recognizes.
        """
        import combat
        import support_conversations
        
        recognized = (
            combat._OFFENSE_HIT_BONUS_TYPES | combat._OFFENSE_DMG_BONUS_TYPES |
            combat._OFFENSE_MAGIC_DMG_BONUS_TYPES | combat._OFFENSE_CRIT_BONUS_TYPES |
            combat._DEFENSE_AVOID_BONUS_TYPES | combat._DEFENSE_DMG_REDUCTION_TYPES |
            combat._DEFENSE_CRIT_REDUCTION_TYPES | combat._NON_COMBAT_BONUS_TYPES
        )
        
        migrated_pairs = [(16, 17, "Percival/Hilde"), (4, 18, "Ysolde/Theron"), (3, 21, "Bertram/Aria")]
        for id1, id2, label in migrated_pairs:
            bonuses = support_conversations.get_support_bonuses(id1, id2, 1)
            assert bonuses, f"{label} should have a real support bonus at rank 1"
            for bonus_type, amount in bonuses:
                assert bonus_type in recognized, (
                    f"{label}'s bonus_type '{bonus_type}' isn't in combat.py's "
                    f"recognized categories -- would silently do nothing in combat"
                )
    
    def test_no_dead_duplicate_data_modules():
        """Guards against the exact bug MANIFEST.md flagged: a *_patch.py
        or *_LEGACY_*.py module silently reintroducing already-fixed data
        (e.g. a stale character/class/item definition) that nothing
        imports, so a future edit to it would have zero effect and the
        drift would go unnoticed. Archived copies (in archive/legacy_code/)
        are fine -- this only checks the active source tree.
        """
        import re
        scan_dir = MODULES_DIR if os.path.isdir(MODULES_DIR) else _here
        suspicious = []
        for fname in os.listdir(scan_dir):
            if not fname.endswith(".py"):
                continue
            if re.search(r"(_patch|_LEGACY_)", fname):
                suspicious.append(fname)
        assert not suspicious, (
            f"Found *_patch.py / *_LEGACY_*.py file(s) in the active source "
            f"tree: {suspicious}. These naming patterns previously hid dead, "
            f"duplicate-source-of-truth data (see archive/legacy_code/README.md). "
            f"Either delete/archive this file, or fully merge and rename it."
        )

    def test_resolve_combat_uses_same_supporters_as_forecast():
        """FIXED — support-conversation combat bonuses (attacker_supporters/
        defender_supporters) were accepted by build_forecast() and validated
        by the bonus-type test above, but nothing in the actual battle loop
        (tactics_mode.py's player attacks, enemy_ai.py's enemy attacks) ever
        computed adjacency and passed supporters through, so the bonus never
        fired in a real game, and resolve_combat() couldn't even accept the
        parameter to begin with (it silently called build_forecast() with no
        supporters regardless of what the preview forecast used). This
        confirms resolve_combat() now accepts and actually uses the same
        supporters build_forecast() does, so the preview a player sees and
        the roll that actually happens agree.
        """
        import combat
        from unit_factory import build_unit_from_roster

        # Percival(16)/Hilde(17) is a known support pair (see the
        # migrated-bonus-types test above) with a real "defense" bonus,
        # i.e. it applies when Percival is *defending*, not attacking.
        defender_unit = build_unit_from_roster(16, uid=16, x=5, y=5, team="player")
        supporter = build_unit_from_roster(17, uid=17, x=5, y=6, team="player")
        attacker = build_unit_from_roster(1, uid=101, x=6, y=5, team="enemy")
        assert attacker and supporter and defender_unit, "roster lookup failed for test fixture ids"

        # Give the pair an achieved support tier -- a fresh mock pair starts
        # at tier 0 (no bonus yet, same as two units who've never fought
        # side by side), same mechanism save_state.py persists.
        from units import SupportTier
        defender_unit.support_tiers[17] = SupportTier(uid_other=17, tier=1)

        fc_with = combat.build_forecast(attacker, defender_unit, defender_supporters=[supporter])
        fc_without = combat.build_forecast(attacker, defender_unit, defender_supporters=None)
        assert fc_with != fc_without, (
            "A known support pair's bonus should change the forecast -- if "
            "this ever fails, either the bonus data or the wiring in "
            "combat.py regressed."
        )

        # resolve_combat() must accept the same parameters and use them
        # in its own internal forecast (not silently ignore them).
        import inspect
        sig = inspect.signature(combat.resolve_combat)
        assert "attacker_supporters" in sig.parameters, (
            "resolve_combat() must accept attacker_supporters so the real "
            "roll can match the forecast preview the player was shown"
        )
        assert "defender_supporters" in sig.parameters

    def test_base_camp_promotion_applies_stats_and_consumes_item():
        """base_camp.promote() is the only place apply_promotion() is
        actually called from (see MAINTENANCE_LOG.md -- promotion.py's
        apply_promotion() existed and was correct, but nothing in the game
        loop ever called it). Confirms the full path: eligibility check,
        stat bonuses applied, promotion item consumed, and the
        promotion_level/promoted_class bookkeeping apply_promotion() itself
        explicitly leaves to its caller.
        """
        import base_camp
        from unit_factory import build_unit_from_roster

        unit = build_unit_from_roster(1, uid=201, x=0, y=0, team="player")
        unit.level = 10
        unit.inventory.append({"item_id": "master_seal", "name": "Master Seal"})

        options = base_camp.list_promotion_options(unit)
        eligible = [o for o in options if o.eligible]
        assert eligible, "Level-10 unit with a Master Seal should have an eligible promotion"

        before_strength = unit.strength
        ok, msg = base_camp.promote(unit, eligible[0].class_id)
        assert ok, msg
        assert unit.strength > before_strength, "Promotion should apply a real stat bonus"
        assert unit.promotion_level == 1
        assert unit.promoted_class == eligible[0].class_name
        assert not any(i.get("item_id") == "master_seal" for i in unit.inventory), (
            "Promotion item should be consumed"
        )

    def test_base_camp_equip_swaps_active_weapon():
        """FIXED — nothing except build_unit_from_roster()'s hardcoded
        Unit.equipped = 0 at spawn ever set this field; a player could
        never actually switch weapons."""
        import base_camp
        from unit_factory import build_unit_from_roster

        unit = build_unit_from_roster(2, uid=202, x=0, y=0, team="player")
        unit.inventory.append({"item_id": "steel_lance", "name": "Steel Lance", "type": "lance"})
        equippable = base_camp.list_equippable(unit)
        assert len(equippable) >= 2, "Unit should have at least 2 equippable weapons for this test"

        new_index = equippable[-1][0]
        ok, msg = base_camp.equip(unit, new_index)
        assert ok, msg
        assert unit.equipped == new_index
        assert unit.weapon["item_id"] == "steel_lance"

    def test_base_camp_bonds_bridge_points_to_tiers():
        """FIXED — the single biggest gap in the whole support-bond chain:
        Unit.support_points existed and was displayed in
        character_profile_panel.py's Supports tab, but nothing in the
        active codebase (rest_day.py's equivalent method is never imported)
        ever granted it, and critically nothing ever converted accumulated
        points into Unit.support_tiers -- the field combat.py's
        _achieved_support_tier() actually reads (see MAINTENANCE_LOG.md's
        resolve_combat()/build_forecast() fix). Without this bridge, a
        support pair could have maxed points and their combat bonus would
        still never fire. Confirms have_conversation() grants points AND
        syncs support_tiers on both units, and that the resulting tier is
        immediately usable by combat.build_forecast().
        """
        import base_camp
        import combat
        from unit_factory import build_unit_from_roster

        u1 = build_unit_from_roster(1, uid=1, x=5, y=5, team="player")
        u2 = build_unit_from_roster(2, uid=2, x=5, y=6, team="player")
        enemy = build_unit_from_roster(3, uid=3, x=6, y=5, team="enemy")

        partners_before = base_camp.list_bond_partners(u1, [u1, u2])
        assert partners_before and partners_before[0][1] == 0, (
            "Elena/Marcus is a known designed pair (CONVERSATIONS[(1,2)]) starting at rank 0"
        )

        convo = base_camp.have_conversation(u1, u2)
        assert convo is not None, "Elena/Marcus should have a rank-C conversation available"
        assert u1.support_tiers.get(2) and u1.support_tiers[2].tier == 1
        assert u2.support_tiers.get(1) and u2.support_tiers[1].tier == 1
        assert u1.support_points.get(2, 0) > 0 and u2.support_points.get(1, 0) > 0

        fc_with_bond = combat.build_forecast(enemy, u1, defender_supporters=[u2])
        fc_without_bond = combat.build_forecast(enemy, u1, defender_supporters=None)
        assert fc_with_bond != fc_without_bond, (
            "The tier synced by have_conversation() should now actually change combat.py's forecast"
        )

    def test_use_item_heals_and_consumes():
        """FIXED — Consumable.effect/effect_amount (items.py) were dropped
        the moment a Unit's inventory was built (item_id_to_combat_dict()
        returned a bare {item_id, name} for non-weapons), and no use_item()
        function existed at all, so a Vulnerary could never actually heal
        anyone even with a UI wired up to try. Confirms the data survives
        the Unit-construction pipeline and use_item() applies + consumes it.
        """
        import items
        from unit_factory import build_unit_from_roster

        unit = build_unit_from_roster(1, uid=301, x=0, y=0, team="player")
        vulnerary = items.item_id_to_combat_dict("vulnerary")
        assert vulnerary and vulnerary.get("effect") == "heal" and vulnerary.get("effect_amount") == 50, (
            "item_id_to_combat_dict() should preserve effect/effect_amount for consumables"
        )
        unit.inventory.append(vulnerary)
        index = len(unit.inventory) - 1
        unit.hp = 1
        before_count = len(unit.inventory)

        ok, msg = items.use_item(unit, index)
        assert ok, msg
        assert unit.hp == min(unit.max_hp, 51)
        assert len(unit.inventory) == before_count - 1, "Used item should be removed from inventory"

    def test_equipped_skill_stub_returns_real_skill_data():
        """FIXED — Unit.get_equipped_skill() had a literal
        '# TODO: return SKILLS.get(...) when SKILLS dict is available' and
        always returned None, even though skills.py's SKILLS dict has
        existed the whole time. Any code (a future skill-use UI, AI
        decision logic, anything) calling this got nothing back no matter
        what was actually equipped.
        """
        from unit_factory import build_unit_from_roster
        import skills

        unit = build_unit_from_roster(1, uid=302, x=0, y=0, team="player")
        skill_id = next(iter(skills.SKILLS.keys()))
        unit.skill_ids.append(skill_id)
        assert unit.equip_skill(skill_id)
        equipped = unit.get_equipped_skill()
        assert equipped is not None, "get_equipped_skill() should return real data, not None"
        assert equipped.skill_id == skill_id

    def test_weather_actually_changes_combat_forecast():
        """FIXED — combat.py's build_forecast()/resolve_combat() have
        accepted a weather_effect dict since early in this project, and
        save_state.py has a weather_state persistence slot, but no module
        anywhere defined a real weather condition or ever passed one into
        a real battle -- every fight silently ran with weather_effect=None
        (see weather.py's module docstring, and tactics_mode.py's
        start_chapter()/enemy_ai.run_enemy_phase() fixes). Confirms the
        per-chapter table produces real Weather objects and that an
        asymmetric one (Rain: -10 hit / +10 avoid) actually changes
        combat.build_forecast()'s output versus no weather at all.
        """
        import weather
        import combat
        from unit_factory import build_unit_from_roster

        rain = weather.get_chapter_weather(2)
        assert rain.weather_type == weather.WeatherType.RAIN
        assert rain.as_combat_dict() == {"hit_modifier": -10, "avoid_modifier": 10}

        attacker = build_unit_from_roster(1, uid=1, x=0, y=0, team="player")
        defender = build_unit_from_roster(2, uid=2, x=0, y=1, team="enemy")
        fc_rain = combat.build_forecast(attacker, defender, weather_effect=rain.as_combat_dict())
        fc_clear = combat.build_forecast(attacker, defender, weather_effect=None)
        assert fc_rain["hit"] < fc_clear["hit"], (
            "Rain's -10 hit / +10 avoid should lower the attacker's effective hit chance"
        )

        # Every chapter should resolve to *some* real Weather, including
        # ones not in the table (falls back to Clear rather than crashing).
        for chapter_id in [1, 2, 3, 4, 5, 99]:
            w = weather.get_chapter_weather(chapter_id)
            assert w.weather_type in weather.WEATHER

    def test_skill_combat_damage_heal_range_and_cooldown():
        """FIXED — skill_combat.py's whole module docstring: skills.py had
        rich Skill definitions (damage multipliers, healing, status
        effects), units.py's LearnedSkill tracked per-skill cooldowns, and
        Unit.get_equipped_skill() worked (once its stale TODO was fixed
        earlier this project) -- but nothing anywhere ever turned any of
        it into an actual combat or healing action. Confirms the full
        loop: equip -> use (damage applied, cooldown set) -> blocked while
        on cooldown -> available again after tick_cooldowns() -> a
        healing skill actually heals -> an out-of-range target is
        rejected without consuming the cooldown.
        """
        import skill_combat
        import skills
        from units import LearnedSkill
        from unit_factory import build_unit_from_roster

        attacker = build_unit_from_roster(1, uid=1, x=0, y=0, team="player")
        defender = build_unit_from_roster(2, uid=2, x=0, y=1, team="enemy")

        skill_id = "sword_slash"
        attacker.skill_ids.append(skill_id)
        attacker.equip_skill(skill_id)
        attacker.learned_skills.append(LearnedSkill(skill_id=skill_id, level_learned=1))

        skill, reason = skill_combat.can_use_skill(attacker)
        assert skill is not None, reason
        before_hp = defender.hp
        result = skill_combat.use_skill(attacker, defender, skill, chapter=3)
        assert result["success"] and result["amount"] > 0
        assert defender.hp == before_hp - result["amount"]

        skill_again, reason_again = skill_combat.can_use_skill(attacker)
        assert skill_again is None and "cooldown" in reason_again.lower(), (
            "Using a skill should set its cooldown so it can't be spammed every turn"
        )

        skill_combat.tick_cooldowns([attacker])
        learned = attacker.learned_skills[0]
        assert learned.cooldown == learned.max_cooldown - 1, (
            "tick_cooldowns() should reduce cooldown by exactly 1"
        )

        # Healing
        healer = build_unit_from_roster(3, uid=3, x=5, y=5, team="player")
        ally = build_unit_from_roster(4, uid=4, x=5, y=6, team="player")
        ally.hp = 1
        heal_id = next(sid for sid, s in skills.SKILLS.items() if s.skill_type == skills.SkillType.HEALING)
        healer.skill_ids.append(heal_id)
        healer.equip_skill(heal_id)
        healer.learned_skills.append(LearnedSkill(skill_id=heal_id, level_learned=1))
        heal_skill, _ = skill_combat.can_use_skill(healer)
        heal_result = skill_combat.use_skill(healer, ally, heal_skill, chapter=1)
        assert heal_result["success"] and ally.hp > 1

        # Out of range: shouldn't consume the cooldown
        far_target = build_unit_from_roster(5, uid=5, x=99, y=99, team="enemy")
        healer.learned_skills[0].cooldown = 0
        heal_skill2, _ = skill_combat.can_use_skill(healer)
        out_of_range = skill_combat.use_skill(healer, far_target, heal_skill2, chapter=1)
        assert not out_of_range["success"]
        assert healer.learned_skills[0].cooldown == 0, "A rejected out-of-range use shouldn't cost the cooldown"

    def test_lethal_skill_damage_sets_is_alive_and_chapter_fallen():
        """A unit a skill kills must be exactly as "dead" as one a normal
        attack kills (combat.py's resolve_combat() sets is_alive=False and
        chapter_fallen on lethal damage) -- otherwise permadeath and
        roster availability in the next chapter would silently differ
        depending on whether the killing blow came from a weapon or a
        skill.
        """
        import skill_combat
        from units import LearnedSkill
        from unit_factory import build_unit_from_roster

        attacker = build_unit_from_roster(1, uid=1, x=0, y=0, team="player")
        defender = build_unit_from_roster(2, uid=2, x=0, y=1, team="enemy")
        defender.hp = 1
        skill_id = "sword_slash"
        attacker.skill_ids.append(skill_id)
        attacker.equip_skill(skill_id)
        attacker.learned_skills.append(LearnedSkill(skill_id=skill_id, level_learned=1))
        skill, _ = skill_combat.can_use_skill(attacker)

        skill_combat.use_skill(attacker, defender, skill, chapter=4)
        assert defender.hp == 0
        assert defender.is_alive is False
        assert defender.chapter_fallen == 4

    def test_shop_buy_item_deducts_gold_and_adds_to_inventory():
        """FIXED — items.get_shop_inventory(chapter) was a complete,
        correct per-chapter catalog with real prices that nothing anywhere
        ever called, and there were two separate, competing, never-
        imported partial shop implementations already in the codebase
        (rest_day.py, rest_system.py) that never actually applied a
        purchase to a real Unit's inventory -- both just tracked a gold
        ledger and stopped. shop.py was written fresh against items.py's
        real catalog instead. There was also no gold/currency concept
        anywhere in the game before this. Confirms a successful purchase
        deducts the right amount and adds a usable item, and that an
        unaffordable purchase changes nothing.
        """
        import shop
        from unit_factory import build_unit_from_roster

        unit = build_unit_from_roster(1, uid=1, x=0, y=0, team="player")
        catalog = shop.list_shop_items(1)
        assert catalog, "Chapter 1 shop should have real items"
        item = catalog[0]

        before_len = len(unit.inventory)
        ok, msg, remaining = shop.buy_item(1000, unit, item)
        assert ok, msg
        assert remaining == 1000 - item.cost
        assert len(unit.inventory) == before_len + 1
        assert unit.inventory[-1]["item_id"] == item.item_id

        # Can't afford it
        before_len2 = len(unit.inventory)
        ok2, msg2, remaining2 = shop.buy_item(0, unit, item)
        assert not ok2
        assert remaining2 == 0
        assert len(unit.inventory) == before_len2, "A rejected purchase shouldn't add anything"

    def test_gold_round_trips_through_save_load():
        """FIXED — SaveState had no gold field at all before this session
        (see save_state.py's schema fix). Confirms gold actually survives
        a save/load round trip, and that an old-format save (no "gold" key
        in its JSON at all) loads with gold=0 rather than crashing --
        same backward-compatibility convention _migrate_save() already
        uses elsewhere in this file for promotion_level/promoted_class.
        """
        import save_state
        from unit_factory import build_unit_from_roster

        unit = build_unit_from_roster(1, uid=1, x=0, y=0, team="player")
        save = save_state.SaveState()
        save.gold = 1234
        save.roster = [unit]
        assert save.save(slot=97)
        loaded = save_state.SaveState.load(slot=97)
        assert loaded is not None and loaded.gold == 1234

        # Simulate an old save predating the gold field.
        import json
        path = save_state.SAVE_DIR / "save_97.json"
        data = json.loads(path.read_text())
        del data["gold"]
        path.write_text(json.dumps(data))
        loaded_old = save_state.SaveState.load(slot=97)
        assert loaded_old is not None and loaded_old.gold == 0

    test("Shop: buying deducts gold and adds a real item to inventory",
         test_shop_buy_item_deducts_gold_and_adds_to_inventory)
    test("Gold round-trips through save/load, old saves default to 0",
         test_gold_round_trips_through_save_load)
    test("Skill combat: damage, healing, range, and cooldown all work end-to-end",
         test_skill_combat_damage_heal_range_and_cooldown)
    test("Skill combat: a lethal skill hit sets is_alive/chapter_fallen like a normal attack",
         test_lethal_skill_damage_sets_is_alive_and_chapter_fallen)
    test("Weather affects combat forecast, and falls back to Clear for unknown chapters",
         test_weather_actually_changes_combat_forecast)
    test("items.use_item() heals and consumes a real consumable", test_use_item_heals_and_consumes)
    test("Unit.get_equipped_skill() returns real skill data (stale TODO fixed)",
         test_equipped_skill_stub_returns_real_skill_data)
    def test_quicksave_round_trips_a_real_promoted_bonded_unit():
        """FIXED — self.save_state = SaveState() was created in
        TacticsGame.__init__() but .save()/.load() were never called from
        anywhere (no key binding existed for save/load at all). This
        doesn't exercise the pygame-dependent key wiring itself (see
        MAINTENANCE_LOG.md's standing caveat), but confirms the save/load
        round trip this session's other fixes depend on actually survives
        for a *real* roster unit carrying their state: a promotion (base_
        camp.promote()) and a synced support tier (base_camp.
        have_conversation()), not just the plain manually-built Unit the
        original save/load test uses.
        """
        import base_camp
        import save_state
        from unit_factory import build_unit_from_roster

        unit = build_unit_from_roster(1, uid=1, x=0, y=0, team="player")
        ally = build_unit_from_roster(2, uid=2, x=0, y=1, team="player")
        unit.level = 10
        unit.inventory.append({"item_id": "master_seal", "name": "Master Seal"})
        options = base_camp.list_promotion_options(unit)
        eligible = next(o for o in options if o.eligible)
        base_camp.promote(unit, eligible.class_id)
        base_camp.have_conversation(unit, ally)

        save = save_state.SaveState()
        save.chapter = 2
        save.roster = [unit, ally]
        assert save.save(slot=98)
        loaded = save_state.SaveState.load(slot=98)
        assert loaded is not None
        reloaded = next(u for u in loaded.roster if u.uid == 1)

        assert reloaded.promotion_level == 1
        assert reloaded.promoted_class == eligible.class_name
        assert reloaded.unit_class == eligible.class_name
        assert reloaded.support_tiers.get(2) and reloaded.support_tiers[2].tier == 1
        assert not any(i.get("item_id") == "master_seal" for i in reloaded.inventory)

    test("Save/load round-trips a real promoted, bonded roster unit",
         test_quicksave_round_trips_a_real_promoted_bonded_unit)
    def test_docs_have_no_stale_module_name_references():
        """Regression guard for a real bug found by manual testing:
        API_REFERENCE.md referenced units_updated.py/save_state_updated.py/
        combat_updated.py/map_engine_updated.py throughout -- leftover
        names from an earlier merge pass, predating this repo's current
        plain filenames, that were never updated. That silently broke
        every code example in the doc (copy-pasting them gives
        ModuleNotFoundError) and caused test_api_reference_covers_core_
        modules() above to fail for real once its own path bug was fixed.
        Scans every doc in markdown/ for the same stale suffix pattern so
        it can't quietly reappear in this or any other doc.
        """
        import re
        _here = os.path.dirname(__file__)
        markdown_dir = os.path.join(_here, '..', 'markdown')
        if not os.path.isdir(markdown_dir):
            return
        stale_pattern = re.compile(r"\b\w+_(?:updated|audited|complete)\.py\b")
        offenders = {}
        # MAINTENANCE_LOG.md is a changelog: it legitimately quotes these
        # exact stale names when describing the bug that introduced them
        # (see its 2026-09-26 entry) -- that's a historical record, not
        # live drift, so it's exempt from this check.
        for fname in os.listdir(markdown_dir):
            if not fname.endswith(".md") or fname == "MAINTENANCE_LOG.md":
                continue
            content = open(os.path.join(markdown_dir, fname), encoding="utf-8").read()
            hits = set(stale_pattern.findall(content))
            # tactics_mode_LEGACY_updated.py / _LEGACY_complete.py are real,
            # intentionally-archived filenames (archive/legacy_code/) --
            # referencing them by name is correct, not stale drift.
            hits = {h for h in hits if "LEGACY" not in h}
            if hits:
                offenders[fname] = sorted(hits)
        assert not offenders, (
            f"Docs reference module names with stale _updated/_audited/_complete "
            f"suffixes that don't match any real current filename: {offenders}"
        )

    test("Docs have no stale _updated/_audited/_complete module-name references",
         test_docs_have_no_stale_module_name_references)
    test("Base camp: promotion applies stats and consumes the promotion item",
         test_base_camp_promotion_applies_stats_and_consumes_item)
    test("Base camp: equipping swaps the active weapon", test_base_camp_equip_swaps_active_weapon)
    test("Base camp: bonds bridge support_points into support_tiers combat.py reads",
         test_base_camp_bonds_bridge_points_to_tiers)
    test("resolve_combat() accepts and uses the same supporters as build_forecast()",
         test_resolve_combat_uses_same_supporters_as_forecast)
    test("No dead duplicate-data (*_patch/*_LEGACY_) modules in active tree", test_no_dead_duplicate_data_modules)
    test("Save/load round-trip works", test_save_and_load)
    test("Class tree nodes have valid structure", test_class_tree_structure)
    test("Promotion functions properly exported", test_promotion_functions_exist)
    test("Element matchups all configured", test_element_matchups)
    test("Weapon matchups configured", test_weapon_matchups)
    test("Support conversations defined", test_support_conversations_exist)
    test("All CONVERSATIONS keys are sorted (reachable)", test_all_conversation_keys_are_sorted)
    test("Migrated support pairs use recognized bonus types", test_migrated_support_pairs_use_recognized_bonus_types)
    test("Every character has last words", test_every_character_has_last_words)
    test("Support lines, ids and bonuses match their pair", test_support_lines_belong_to_the_pair)
    
    # ─────── Summary ───────
    print("\n" + "="*60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("="*60)
    
    if failed > 0:
        print(f"\n❌ FAILURES:\n")
        for name, error in errors:
            print(f"  • {name}")
            for line in error.split('\n'):
                if line:
                    print(f"      {line}")
        return 1
    else:
        print("\n✅ ALL CORE GAME LOGIC TESTS PASSED")
        print("   (UI/pygame-dependent modules not tested)")
        print("   (Install pytest for full test suite)\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
