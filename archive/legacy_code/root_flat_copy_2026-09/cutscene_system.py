"""
Cutscene system: dialogue sequences with character portraits, music, and branching.
Integrates with portrait manager for character display.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum

from character_portrait import PortraitManager, PortraitType, PortraitEmotion


class CutsceneType(Enum):
    """Cutscene classification"""
    DIALOGUE = "dialogue"           # Character talk
    STORY = "story"                 # Narration/cinematic
    BATTLE_INTRO = "battle_intro"   # Before battle
    BATTLE_OUTRO = "battle_outro"   # After battle
    CHARACTER = "character"         # Character introduction
    CHAPTER_END = "chapter_end"     # End of chapter


@dataclass
class DialogueLine:
    """Single line of dialogue"""
    speaker: str                    # Character name or "NARRATOR"
    text: str
    character_id: int | None = None # Unit UID (if not narrator)
    portrait_type: PortraitType = PortraitType.HALF_BODY
    emotion: PortraitEmotion = PortraitEmotion.NEUTRAL
    portrait_position: tuple[int, int] = (400, 200)  # Default right side
    pause_ms: int = 0               # Extra pause after line
    sound_effect: str | None = None # SFX to play (e.g., "dialogue_sfx")
    actions: list[callable] = field(default_factory=list)  # Functions to call


@dataclass
class CutsceneScene:
    """Single scene in a cutscene"""
    scene_type: CutsceneType
    dialogue: list[DialogueLine] | None = None
    background: str | None = None   # Background image key
    music: str | None = None        # BGM track
    duration_ms: int | None = None  # Auto-advance after X ms (for story)
    on_enter: Callable | None = None
    on_exit: Callable | None = None


@dataclass
class Cutscene:
    """Complete cutscene sequence"""
    id: str
    title: str
    scenes: list[CutsceneScene]
    skippable: bool = True
    once_per_playthrough: bool = False


class CutscenePlayer:
    """Manage cutscene playback with dialogue and portraits"""
    
    def __init__(self, portrait_manager: PortraitManager, sfx_engine=None, music_engine=None):
        self.portrait_mgr = portrait_manager
        self.sfx = sfx_engine
        self.music = music_engine
        
        self.current_cutscene: Cutscene | None = None
        self.scene_index: int = 0
        self.line_index: int = 0
        self.can_advance: bool = False
        self.advance_delay: int = 30  # frames before next line can advance
        
        self.done: bool = False
        self.skipped: bool = False

    def load_cutscene(self, cutscene: Cutscene) -> None:
        """Load a cutscene for playback"""
        self.current_cutscene = cutscene
        self.scene_index = 0
        self.line_index = 0
        self.can_advance = False
        self.done = False
        self.skipped = False
        
        # Clear any existing portraits
        self.portrait_mgr.clear_all()
        
        # Initialize first scene
        self._enter_scene()

    def _enter_scene(self) -> None:
        """Set up and enter a scene"""
        if not self.current_cutscene or self.scene_index >= len(self.current_cutscene.scenes):
            self.done = True
            return
        
        scene = self.current_cutscene.scenes[self.scene_index]
        self.line_index = 0
        
        # Call scene enter callback
        if scene.on_enter:
            scene.on_enter()
        
        # Set music
        if scene.music and self.music:
            self.music.play(scene.music, loop=True)
        
        # Start first line if dialogue
        if scene.dialogue:
            self._show_line()

    def _exit_scene(self) -> None:
        """Exit current scene"""
        if not self.current_cutscene:
            return
        
        scene = self.current_cutscene.scenes[self.scene_index]
        if scene.on_exit:
            scene.on_exit()
        
        # Clear portraits when exiting dialogue scenes
        if scene.scene_type == CutsceneType.DIALOGUE:
            self.portrait_mgr.clear_all()
        
        self.scene_index += 1
        self.can_advance = False

    def _show_line(self) -> None:
        """Display current dialogue line"""
        if not self.current_cutscene:
            return
        
        scene = self.current_cutscene.scenes[self.scene_index]
        if not scene.dialogue or self.line_index >= len(scene.dialogue):
            self._exit_scene()
            self._enter_scene()
            return
        
        line = scene.dialogue[self.line_index]
        
        # Show portrait if character specified
        if line.character_id is not None and line.character_id > 0:
            self.portrait_mgr.show_portrait(
                line.character_id,
                portrait_type=line.portrait_type,
                emotion=line.emotion,
                position=line.portrait_position,
            )
        
        # Play SFX if specified
        if line.sound_effect and self.sfx:
            self.sfx.play(line.sound_effect)
        
        # Execute any line actions
        for action in line.actions:
            try:
                action()
            except Exception as e:
                print(f"[Cutscene] Error executing action: {e}")
        
        # Can advance after minimum delay
        self.can_advance = False
        self.advance_delay = 30

    def advance(self) -> None:
        """Advance to next line or scene"""
        if not self.can_advance:
            return
        
        if not self.current_cutscene:
            return
        
        scene = self.current_cutscene.scenes[self.scene_index]
        
        # Get current line
        if scene.dialogue and self.line_index < len(scene.dialogue):
            line = scene.dialogue[self.line_index]
            
            # Move to next line
            self.line_index += 1
            
            # Show next line if available
            if self.line_index < len(scene.dialogue):
                self._show_line()
            else:
                # Scene complete, exit and enter next
                self._exit_scene()
                if not self.done:
                    self._enter_scene()

    def skip(self) -> None:
        """Skip entire cutscene"""
        if self.current_cutscene and self.current_cutscene.skippable:
            self.portrait_mgr.clear_all()
            self.done = True
            self.skipped = True

    def update(self) -> None:
        """Update cutscene state"""
        if self.done or not self.current_cutscene:
            return
        
        # Decrement advance delay
        if self.advance_delay > 0:
            self.advance_delay -= 1
        else:
            self.can_advance = True
        
        # Update portrait animations
        self.portrait_mgr.update()

    def draw(self, screen) -> None:
        """Render cutscene"""
        if not self.current_cutscene:
            return
        
        # Draw background (placeholder)
        screen.fill((20, 20, 30))  # Dark background
        
        # Draw scene info
        scene = self.current_cutscene.scenes[self.scene_index]
        
        # Draw dialogue box with text
        if scene.dialogue and self.line_index < len(scene.dialogue):
            line = scene.dialogue[self.line_index]
            self._draw_dialogue_box(screen, line)
        
        # Draw portraits
        self.portrait_mgr.draw(screen)

    def _draw_dialogue_box(self, screen, line) -> None:
        """Draw dialogue text box"""
        # Placeholder - implement with proper UI panel
        pass


# ─── Built-in Cutscenes ───

CUTSCENES: dict[str, Cutscene] = {
    "chapter_1_intro": Cutscene(
        id="chapter_1_intro",
        title="The Beginning",
        scenes=[
            CutsceneScene(
                scene_type=CutsceneType.STORY,
                background="castle_bg",
                music="theme_intro",
                duration_ms=3000,
            ),
            CutsceneScene(
                scene_type=CutsceneType.DIALOGUE,
                background="throne_room_bg",
                music="theme_story",
                dialogue=[
                    DialogueLine(
                        speaker="Elena",
                        character_id=1,
                        text="The kingdom is under attack. We must defend our home!",
                        portrait_type=PortraitType.HALF_BODY,
                        emotion=PortraitEmotion.DETERMINED,
                        portrait_position=(400, 200),
                        pause_ms=500,
                    ),
                    DialogueLine(
                        speaker="Marcus",
                        character_id=2,
                        text="My lady, our forces are ready. What are your orders?",
                        portrait_type=PortraitType.HALF_BODY,
                        emotion=PortraitEmotion.NEUTRAL,
                        portrait_position=(100, 200),
                        pause_ms=500,
                    ),
                ],
            ),
        ],
        skippable=True,
        once_per_playthrough=True,
    ),
}


def get_cutscene(cutscene_id: str) -> Cutscene | None:
    """Get cutscene by ID"""
    return CUTSCENES.get(cutscene_id)
