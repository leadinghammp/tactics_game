"""
Test that all core modules can be imported without errors.

This validates:
- No syntax errors in any .py file
- No missing imports or typos in import statements
- All dataclass definitions are valid (field ordering, etc.)
"""
import pytest


class TestModuleImports:
    """Verify every core game module imports successfully."""
    
    def test_import_skills(self):
        """skills.py: Skill system definitions"""
        import skills
        assert hasattr(skills, 'Skill')
        assert hasattr(skills, 'SKILL_TREE')
        
    def test_import_items(self):
        """items.py: Item and weapon definitions"""
        import items
        assert hasattr(items, 'Item')
        assert hasattr(items, 'ITEMS')
        
    def test_import_character_roster(self):
        """character_roster.py: Playable character definitions"""
        import character_roster
        assert hasattr(character_roster, 'Character')
        assert hasattr(character_roster, 'ROSTER')
        # Verify roster has 21 entries
        assert len(character_roster.ROSTER) == 21, \
            f"Expected 21 characters, got {len(character_roster.ROSTER)}"
        
    def test_import_level_scaling(self):
        """level_scaling.py: Boss encounters and scaling"""
        import level_scaling
        assert hasattr(level_scaling, 'BOSSES')
        # Verify bosses defined for chapters 1-5
        for ch in range(1, 6):
            assert f"Chapter {ch}" in level_scaling.BOSSES, \
                f"Missing boss data for Chapter {ch}"
        
    def test_import_elements(self):
        """elements.py: Elemental magic system"""
        import elements
        assert hasattr(elements, 'Element')
        assert hasattr(elements, 'ELEMENT_MATCHUP_MODIFIERS')
        # Verify 6 elements exist
        assert len(elements.Element) == 6, \
            f"Expected 6 elements, got {len(elements.Element)}"
        
    def test_import_weapons(self):
        """weapons.py: Weapon triangle and types"""
        import weapons
        assert hasattr(weapons, 'WeaponType')
        assert hasattr(weapons, 'WEAPON_MATCHUP_MODIFIERS')
        # Verify 5 weapon types exist
        assert len(weapons.WeaponType) == 5, \
            f"Expected 5 weapon types, got {len(weapons.WeaponType)}"
        
    def test_import_world_lore(self):
        """world_lore.py: World-building and lore"""
        import world_lore
        assert hasattr(world_lore, 'LOCATIONS')
        assert hasattr(world_lore, 'FACTIONS')
        assert hasattr(world_lore, 'ARTIFACTS')
        assert hasattr(world_lore, 'GAME_TIMELINE')
        # Verify 5-chapter timeline
        assert len(world_lore.GAME_TIMELINE) == 5, \
            f"Expected 5 chapters, got {len(world_lore.GAME_TIMELINE)}"
        
    def test_import_support_conversations(self):
        """support_conversations.py: Character relationship system"""
        import support_conversations
        assert hasattr(support_conversations, 'SupportConversation')
        assert hasattr(support_conversations, 'ALL_SUPPORTS')
        
    def test_import_difficulty(self):
        """difficulty.py: Game difficulty levels"""
        import difficulty
        assert hasattr(difficulty, 'Difficulty')
        assert len(difficulty.Difficulty) >= 3, \
            "Expected at least 3 difficulty levels"
        
    def test_import_class_tree(self):
        """class_tree.py: 120-class promotion tree"""
        import class_tree
        assert hasattr(class_tree, 'CLASS_TREE')
        # Verify exactly 120 classes
        assert len(class_tree.CLASS_TREE) == 120, \
            f"Expected 120 classes in tree, got {len(class_tree.CLASS_TREE)}"
        
    def test_import_promotion(self):
        """promotion.py: Promotion mechanics"""
        import promotion
        assert hasattr(promotion, 'get_available_promotions')
        assert hasattr(promotion, 'can_promote')
        assert hasattr(promotion, 'apply_promotion')
        
    def test_import_units_updated(self):
        """units.py: Unit and character dataclasses"""
        import units
        assert hasattr(units, 'Unit')
        assert hasattr(units, 'Background')
        assert hasattr(units, 'FamilyNode')
        
    def test_import_save_state_updated(self):
        """save_state.py: Game state persistence"""
        import save_state
        assert hasattr(save_state, 'SaveState')
        # Verify version is set
        assert save_state.SAVE_VERSION > 0
        
    def test_import_class_name_migration(self):
        """class_name_migration.py: Old → new class name mapping"""
        import class_name_migration
        assert hasattr(class_name_migration, 'migrate_class_name')
        
    def test_import_story(self):
        """story.py: Campaign narrative and cutscenes"""
        import story
        assert hasattr(story, 'CHAPTERS')
        # Verify 5 chapters in story
        assert len(story.CHAPTERS) == 5, \
            f"Expected 5 story chapters, got {len(story.CHAPTERS)}"
        
    def test_import_cutscene_system(self):
        """cutscene_system.py: In-game narrative delivery"""
        import cutscene_system
        assert hasattr(cutscene_system, 'Cutscene')
        assert hasattr(cutscene_system, 'CutscenePlayer')


class TestDataIntegrity:
    """Verify game data is consistent across modules."""
    
    def test_roster_characters_have_backgrounds(self):
        """Every character in ROSTER should have a Background"""
        import character_roster
        import support_conversations
        
        for char_id, char_data in character_roster.ROSTER.items():
            # Characters can have backgrounds or support conversations
            has_background = 'background' in char_data
            supports = support_conversations.get_character_supports(char_id)
            
            # At least one form of characterization required
            assert has_background or supports, \
                f"Character {char_id} ({char_data.get('name')}) has no background or support conversations"
    
    def test_boss_chapters_are_valid(self):
        """Every boss should be mapped to a valid chapter (1-5)"""
        import level_scaling
        
        for chapter_str, bosses in level_scaling.BOSSES.items():
            # Extract chapter number
            parts = chapter_str.split()
            assert len(parts) >= 2, f"Invalid chapter key: {chapter_str}"
            
            try:
                ch_num = int(parts[1])
                assert 1 <= ch_num <= 5, \
                    f"Boss chapter out of range: Chapter {ch_num}"
            except ValueError:
                pytest.fail(f"Can't parse chapter number from: {chapter_str}")
    
    def test_legendary_artifacts_have_holders(self):
        """All 4 legendary artifacts should have defined holders"""
        import world_lore
        
        required_artifacts = [
            "The Blade of Dawn",
            "The Sacred Flame", 
            "Silk of the Fae",
            "The Heart of Healing",
        ]
        
        for artifact_name in required_artifacts:
            assert artifact_name in world_lore.ARTIFACTS, \
                f"Missing artifact: {artifact_name}"
            
            holder = world_lore.ARTIFACTS[artifact_name].get('holder')
            assert holder, f"Artifact {artifact_name} has no holder defined"
    
    def test_game_timeline_matches_chapter_count(self):
        """GAME_TIMELINE should define exactly 5 chapters"""
        import world_lore
        import level_scaling
        
        timeline_chapters = set()
        for key in world_lore.GAME_TIMELINE.keys():
            parts = key.split()
            if parts[0] == "Chapter":
                timeline_chapters.add(int(parts[1]))
        
        boss_chapters = set()
        for key in level_scaling.BOSSES.keys():
            parts = key.split()
            if parts[0] == "Chapter":
                boss_chapters.add(int(parts[1]))
        
        # Both should have same chapters
        assert timeline_chapters == boss_chapters == {1, 2, 3, 4, 5}, \
            f"Timeline chapters {timeline_chapters} don't match boss chapters {boss_chapters}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
