"""
main_menu.py - Main menu and game launcher

Handles:
- Title screen
- New game / load game / settings
- Difficulty selection
- Chapter select
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class MenuState(Enum):
    """Menu screen states"""
    TITLE = "title"
    MAIN = "main"
    NEW_GAME = "new_game"
    LOAD_GAME = "load_game"
    DIFFICULTY = "difficulty"
    SETTINGS = "settings"
    CONTROLS = "controls"
    CHAPTER_SELECT = "chapter_select"
    QUIT = "quit"


@dataclass
class MenuOption:
    """Single menu item"""
    text: str
    action: str  # Function to call
    visible: bool = True
    enabled: bool = True


class MainMenu:
    """Main menu system"""
    
    def __init__(self):
        self.current_state = MenuState.TITLE
        self.selected_option = 0
        self.save_slots = {}  # {slot_number: save_data}
        self.selected_difficulty = None
        self.selected_chapter = 1
    
    # ═══════════════════════════════════════════════════════════════════════
    # MENU NAVIGATION
    # ═══════════════════════════════════════════════════════════════════════
    
    def get_menu_options(self) -> list[MenuOption]:
        """Get menu options for current state"""
        
        if self.current_state == MenuState.TITLE:
            return [
                MenuOption("Start Game", "new_game"),
                MenuOption("Load Game", "load_game"),
                MenuOption("Settings", "settings"),
                MenuOption("Quit", "quit"),
            ]
        
        elif self.current_state == MenuState.MAIN:
            return [
                MenuOption("Continue", "continue_game"),
                MenuOption("New Game", "new_game"),
                MenuOption("Load Game", "load_game"),
                MenuOption("Settings", "settings"),
                MenuOption("Credits", "credits"),
                MenuOption("Quit", "quit"),
            ]
        
        elif self.current_state == MenuState.NEW_GAME:
            return [
                MenuOption("Easy", "select_difficulty_easy"),
                MenuOption("Normal", "select_difficulty_normal"),
                MenuOption("Hard", "select_difficulty_hard"),
                MenuOption("Lunatic", "select_difficulty_lunatic"),
                MenuOption("Back", "back"),
            ]
        
        elif self.current_state == MenuState.LOAD_GAME:
            options = []
            for slot in range(3):
                save_data = self.save_slots.get(slot)
                if save_data:
                    text = f"Slot {slot+1}: {save_data['name']} - Ch. {save_data['chapter']}"
                else:
                    text = f"Slot {slot+1}: Empty"
                options.append(MenuOption(text, f"load_slot_{slot}"))
            options.append(MenuOption("Back", "back"))
            return options
        
        elif self.current_state == MenuState.SETTINGS:
            return [
                MenuOption("Audio", "audio_settings"),
                MenuOption("Video", "video_settings"),
                MenuOption("Controls", "controls_settings"),
                MenuOption("Language", "language_settings"),
                MenuOption("Back", "back"),
            ]
        
        elif self.current_state == MenuState.CHAPTER_SELECT:
            options = []
            for chapter in range(1, 6):  # Chapters 1-5
                options.append(MenuOption(f"Chapter {chapter}", f"start_chapter_{chapter}"))
            options.append(MenuOption("Back", "back"))
            return options
        
        return []
    
    def execute_action(self, action: str) -> Optional[str]:
        """Execute menu action and return next action"""
        
        # State navigation
        if action == "new_game":
            self.current_state = MenuState.DIFFICULTY
        elif action == "load_game":
            self.current_state = MenuState.LOAD_GAME
        elif action == "settings":
            self.current_state = MenuState.SETTINGS
        elif action == "back":
            self.current_state = MenuState.MAIN
        elif action == "quit":
            return "quit_game"
        
        # Difficulty selection
        elif action == "select_difficulty_easy":
            self.selected_difficulty = "easy"
            return "start_chapter_1"
        elif action == "select_difficulty_normal":
            self.selected_difficulty = "normal"
            return "start_chapter_1"
        elif action == "select_difficulty_hard":
            self.selected_difficulty = "hard"
            return "start_chapter_1"
        elif action == "select_difficulty_lunatic":
            self.selected_difficulty = "lunatic"
            return "start_chapter_1"
        
        # Chapter selection
        elif action.startswith("start_chapter_"):
            chapter = int(action.split("_")[-1])
            return f"load_chapter_{chapter}_{self.selected_difficulty}"
        
        # Load game
        elif action.startswith("load_slot_"):
            slot = int(action.split("_")[-1])
            save_data = self.save_slots.get(slot)
            if save_data:
                return f"load_save_slot_{slot}"
        
        return None
    
    # ═══════════════════════════════════════════════════════════════════════
    # GAME LAUNCHING
    # ═══════════════════════════════════════════════════════════════════════
    
    def new_game(self, difficulty: str) -> dict:
        """Create new game"""
        return {
            "action": "start_game",
            "chapter": 1,
            "difficulty": difficulty,
            "new_save": True,
        }
    
    def load_game(self, slot: int) -> Optional[dict]:
        """Load saved game"""
        save_data = self.save_slots.get(slot)
        if not save_data:
            return None
        
        return {
            "action": "load_game",
            "save_slot": slot,
            "chapter": save_data["chapter"],
            "difficulty": save_data["difficulty"],
            "new_save": False,
        }


# ═══════════════════════════════════════════════════════════════════════════
# MENU DIALOGUE STRINGS
# ═══════════════════════════════════════════════════════════════════════════

MENU_TEXT = {
    "title_screen": "Tactics: Fire & Wind",
    "subtitle": "A Tale of War and Courage",
    
    "difficulty_prompt": "Select Difficulty",
    "difficulty_easy": "Relaxed pacing. Focus on story.",
    "difficulty_normal": "Balanced challenge. Recommended.",
    "difficulty_hard": "Challenging. Limited resources.",
    "difficulty_lunatic": "Extreme difficulty. Masters only.",
    
    "load_game_prompt": "Select Save to Load",
    "no_saves": "No saves found.",
    
    "new_game_confirm": "Start new game on this difficulty?",
    "overwrite_save": "This will overwrite your existing save.",
    
    "settings": "Settings",
    "audio": "Audio",
    "video": "Video",
    "controls": "Controls",
    "language": "Language",
    
    "continue": "Continue",
    "new_game": "New Game",
    "load_game": "Load Game",
    "settings": "Settings",
    "quit": "Quit Game",
}


# ═══════════════════════════════════════════════════════════════════════════
# SAVE SLOT MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════

class SaveSlotManager:
    """Manage game save slots"""
    
    def __init__(self):
        self.slots = {}  # {slot_number: save_data}
    
    def get_slot_info(self, slot: int) -> Optional[dict]:
        """Get save info without loading full data"""
        return self.slots.get(slot)
    
    def has_save(self, slot: int) -> bool:
        """Check if slot has save"""
        return slot in self.slots
    
    def is_slot_empty(self, slot: int) -> bool:
        """Check if slot is empty"""
        return slot not in self.slots
    
    def get_available_slot(self) -> Optional[int]:
        """Get first available save slot"""
        for slot in range(3):
            if slot not in self.slots:
                return slot
        return None  # All slots full
    
    def get_save_summary(self, slot: int) -> str:
        """Get human-readable save summary"""
        if not self.has_save(slot):
            return f"Slot {slot+1}: Empty"
        
        save = self.slots[slot]
        return (f"Slot {slot+1}: {save.get('character_name', 'Unknown')} "
                f"- Chapter {save.get('chapter', 1)} "
                f"- {save.get('difficulty', 'Normal').capitalize()}")
