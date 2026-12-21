"""
difficulty.py - Difficulty scaling and game balance system

Handles:
- Difficulty modes (Easy, Normal, Hard, Lunatic)
- Enemy stat scaling based on difficulty
- Resource scarcity per difficulty
- Adaptive difficulty (suggests easier/harder modes)
- Challenge modifiers
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class GameDifficulty(Enum):
    """Game difficulty modes"""
    EASY = "easy"
    NORMAL = "normal"
    HARD = "hard"
    LUNATIC = "lunatic"


@dataclass
class DifficultySettings:
    """Complete difficulty configuration"""
    difficulty: GameDifficulty
    
    # Enemy scaling
    enemy_level_offset: int             # +0, +1, +2, +3 levels
    enemy_stat_multiplier: float        # 0.8x to 1.5x
    enemy_ai_aggression: float          # 0.7 to 1.3 aggression multiplier
    
    # Resource availability
    healing_items_per_chapter: int      # 5, 3, 2, 1
    shop_gold_multiplier: float         # 1.5x, 1.0x, 0.8x, 0.5x
    experience_multiplier: float        # 1.2x, 1.0x, 0.8x, 0.6x
    
    # Challenge modifiers
    enemy_reinforcements: bool          # Do waves appear?
    permadeath_mode: bool               # Permanent death instead of wounding
    fog_of_war: bool                    # Limited visibility
    turn_limit: bool                    # Timed objectives
    
    # Quality of life
    show_enemy_stats: bool              # Can see enemy HP/stats?
    unit_preview_range: bool            # See attack ranges before moving?
    pause_between_turns: bool           # Auto-pause for player input


# Difficulty presets
EASY_SETTINGS = DifficultySettings(
    difficulty=GameDifficulty.EASY,
    enemy_level_offset=0,
    enemy_stat_multiplier=0.8,
    enemy_ai_aggression=0.7,
    healing_items_per_chapter=8,
    shop_gold_multiplier=1.5,
    experience_multiplier=1.2,
    enemy_reinforcements=False,
    permadeath_mode=False,
    fog_of_war=False,
    turn_limit=False,
    show_enemy_stats=True,
    unit_preview_range=True,
    pause_between_turns=True,
)

NORMAL_SETTINGS = DifficultySettings(
    difficulty=GameDifficulty.NORMAL,
    enemy_level_offset=0,
    enemy_stat_multiplier=1.0,
    enemy_ai_aggression=1.0,
    healing_items_per_chapter=5,
    shop_gold_multiplier=1.0,
    experience_multiplier=1.0,
    enemy_reinforcements=True,
    permadeath_mode=False,
    fog_of_war=False,
    turn_limit=False,
    show_enemy_stats=True,
    unit_preview_range=True,
    pause_between_turns=True,
)

HARD_SETTINGS = DifficultySettings(
    difficulty=GameDifficulty.HARD,
    enemy_level_offset=2,
    enemy_stat_multiplier=1.2,
    enemy_ai_aggression=1.15,
    healing_items_per_chapter=3,
    shop_gold_multiplier=0.8,
    experience_multiplier=0.8,
    enemy_reinforcements=True,
    permadeath_mode=False,
    fog_of_war=False,
    turn_limit=True,
    show_enemy_stats=False,
    unit_preview_range=False,
    pause_between_turns=False,
)

LUNATIC_SETTINGS = DifficultySettings(
    difficulty=GameDifficulty.LUNATIC,
    enemy_level_offset=3,
    enemy_stat_multiplier=1.5,
    enemy_ai_aggression=1.3,
    healing_items_per_chapter=1,
    shop_gold_multiplier=0.5,
    experience_multiplier=0.6,
    enemy_reinforcements=True,
    permadeath_mode=True,
    fog_of_war=True,
    turn_limit=True,
    show_enemy_stats=False,
    unit_preview_range=False,
    pause_between_turns=False,
)

DIFFICULTY_SETTINGS = {
    GameDifficulty.EASY: EASY_SETTINGS,
    GameDifficulty.NORMAL: NORMAL_SETTINGS,
    GameDifficulty.HARD: HARD_SETTINGS,
    GameDifficulty.LUNATIC: LUNATIC_SETTINGS,
}


def get_settings(difficulty: GameDifficulty) -> DifficultySettings:
    """Get settings for difficulty level"""
    return DIFFICULTY_SETTINGS.get(difficulty, NORMAL_SETTINGS)


def scale_enemy_level(base_level: int, difficulty: GameDifficulty) -> int:
    """Scale enemy level based on difficulty"""
    settings = get_settings(difficulty)
    return max(1, base_level + settings.enemy_level_offset)


def scale_enemy_stats(stat_value: int, difficulty: GameDifficulty) -> int:
    """Scale individual enemy stat"""
    settings = get_settings(difficulty)
    scaled = stat_value * settings.enemy_stat_multiplier
    return int(scaled)


def scale_player_experience(base_exp: int, difficulty: GameDifficulty) -> int:
    """Scale experience gained"""
    settings = get_settings(difficulty)
    scaled = base_exp * settings.experience_multiplier
    return int(scaled)


class AdaptiveDifficultyTracker:
    """Tracks player performance and suggests difficulty adjustments"""
    
    def __init__(self, starting_difficulty: GameDifficulty):
        self.current_difficulty = starting_difficulty
        self.battle_history = []
        self.reload_count = 0
    
    def record_battle(self, won: bool, units_wounded: int):
        """Record battle outcome"""
        self.battle_history.append({
            "won": won,
            "units_wounded": units_wounded,
        })
    
    def should_suggest_easier(self) -> bool:
        """Check if difficulty is too hard"""
        if len(self.battle_history) < 3:
            return False
        
        recent = self.battle_history[-2:]
        losses = sum(1 for b in recent if not b["won"])
        return losses >= 2
    
    def should_suggest_harder(self) -> bool:
        """Check if difficulty is too easy"""
        if len(self.battle_history) < 5:
            return False
        
        recent = self.battle_history[-5:]
        all_won = all(b["won"] for b in recent)
        no_wounds = all(b["units_wounded"] == 0 for b in recent)
        return all_won and no_wounds
