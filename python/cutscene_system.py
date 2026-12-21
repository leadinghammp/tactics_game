"""
Cutscene system: dialogue sequences with character portraits, music, and branching.
Integrates with portrait manager for character display.
"""
from __future__ import annotations
from dataclasses import dataclass, field, replace
from typing import Optional, Callable
from enum import Enum

import pygame

from character_portrait import PortraitManager, PortraitType, PortraitEmotion
from ui_font import PixelFont
from ui_panel import wrap_text
import ui_backdrops
import ui_skin
import character_roster
import story

_SCENERY = {"castle_bg": "castle", "throne_room_bg": "hall", "camp_bg": "camp"}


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
        # Frames left before a no-dialogue (story) scene auto-advances (bug #2).
        self._scene_frames_left: int | None = None

        self.done: bool = False
        self.skipped: bool = False
        # FIXED — _draw_dialogue_box() below was a literal "pass" stub
        # from the original project ("Placeholder - implement with proper
        # UI panel"), so every cutscene has always rendered as just a
        # flat dark fill with no text at all -- silently, since nothing
        # in the whole codebase ever actually entered Phase.CUTSCENE
        # until this project wired that up (see tactics_mode.py's
        # start_chapter()). These are created lazily/cached rather than
        # per-frame, matching pygame.freetype's own recommended usage.
        self._font_speaker = PixelFont(18)
        self._font_body = PixelFont(18, shadow=False)
        self._font_hint = PixelFont(14)
        self._tick = 0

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
        self._scene_frames_left = None

        # Call scene enter callback
        if scene.on_enter:
            scene.on_enter()
        
        # Set music
        if scene.music and self.music:
            self.music.play(scene.music, loop=True)
        
        # Start first line if dialogue
        if scene.dialogue:
            self._show_line()
        elif scene.duration_ms is not None:
            # Story scene with no dialogue: auto-advance after duration_ms.
            # Converted to frames at 60fps, matching the game loop's tick rate.
            self._scene_frames_left = max(1, scene.duration_ms * 60 // 1000)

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
        self._scene_frames_left = None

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

        # Story scene with no dialogue: confirm skips it (bug #2).
        if not scene.dialogue:
            self._exit_scene()
            if not self.done:
                self._enter_scene()
            return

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

        # Auto-advance a no-dialogue scene once its duration has elapsed (bug #2).
        if self._scene_frames_left is not None:
            self._scene_frames_left -= 1
            if self._scene_frames_left <= 0:
                self._exit_scene()
                if not self.done:
                    self._enter_scene()
                if self.done:
                    return

        # Update portrait animations
        self.portrait_mgr.update()

    def draw(self, screen) -> None:
        """Render cutscene"""
        if not self.current_cutscene or self.scene_index >= len(self.current_cutscene.scenes):
            return
        self._tick += 1
        scene = self.current_cutscene.scenes[self.scene_index]
        ui_backdrops.draw(screen, _SCENERY.get(scene.background, "hall"), self._tick)

        if scene.dialogue and self.line_index < len(scene.dialogue):
            line = scene.dialogue[self.line_index]
            self._draw_portrait(screen, line)
            self._draw_dialogue_box(screen, line)
        else:
            # An establishing shot: the chapter's name over the scenery.
            sw = screen.get_width()
            ui_backdrops.big_title(screen, self.current_cutscene.title.upper(), sw // 2, 90, 8)

        sw, sh = screen.get_size()
        hint_y = sh - 34
        x = ui_skin.key_hint(screen, self._font_hint, sw - 340, hint_y, "Z", "Continue")
        if self.current_cutscene.skippable:
            ui_skin.key_hint(screen, self._font_hint, x, hint_y, "X", "Skip scene")

    def _draw_portrait(self, screen, line) -> None:
        """The speaker's picture in a gilt frame above the dialogue box."""
        if line.character_id is None or line.character_id <= 0:
            return
        picture = self.portrait_mgr.get_portrait_surface(line.character_id, line.portrait_type, line.emotion)
        if picture is None:
            picture = self.portrait_mgr.shield(line.character_id, line.speaker)
        side = 256
        sw, sh = screen.get_size()
        x = 90 if line.portrait_position[0] < sw // 3 else sw - 90 - side
        face = pygame.Rect(x, sh - 250 - side - 30, side, side)
        ui_skin.portrait_frame(screen, face)
        screen.blit(pygame.transform.scale(picture, face.size), face.topleft)

    def _draw_dialogue_box(self, screen, line) -> None:
        """A parchment along the foot of the screen with the speaker on a ribbon."""
        sw, sh = screen.get_size()
        box = pygame.Rect(60, sh - 232, sw - 120, 184)
        ui_skin.parchment(screen, box)
        if line.speaker:  # narration has no name ribbon
            name_w = max(220, self._font_speaker.get_rect(line.speaker).width + 90)
            name_x = box.x + 30
            ui_skin.ribbon(screen, (name_x, box.y - 24, name_w, 46), "cerulean")
            self._font_speaker.render_to(
                screen, (name_x + (name_w - self._font_speaker.get_rect(line.speaker).width) // 2, box.y - 11),
                line.speaker, fgcolor=ui_skin.TEXT)
        y = box.y + 48
        for wrapped in self._wrap_text(line.text, box.width - 80)[:4]:
            self._font_body.render_to(screen, (box.x + 40, y), wrapped, fgcolor=ui_skin.PARCHMENT_INK)
            y += 30
        if self.can_advance:
            ui_skin.sword_pointer(screen, box.right - 70, box.bottom - 30 + (self._tick // 20) % 2 * 2)

    def _wrap_text(self, text: str, max_width: int) -> list[str]:
        """Greedy word-wrap using the body font's own measured width, so
        long dialogue lines don't run off the edge of the box."""
        return wrap_text(self._font_body, text, max_width)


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


# ─── Chapter openings (2 to 5) ───
# The game loads "chapter_N_intro" by itself. The reveal scenes are the ones
# written in story.py.

_EMOTIONS = {"shocked": PortraitEmotion.SHOCKED, "stunned": PortraitEmotion.SHOCKED,
             "devastated": PortraitEmotion.SAD, "ashamed": PortraitEmotion.SAD,
             "hurt": PortraitEmotion.SAD, "resolute": PortraitEmotion.DETERMINED,
             "resolved": PortraitEmotion.DETERMINED}
_SPEAKERS = {char.name: uid for uid, char in character_roster.CHARACTER_ROSTER.items()}


def _line(speaker: str, text: str, emotion: str = "neutral") -> DialogueLine:
    """One line. An empty speaker is narration. Elena stands on the right."""
    return DialogueLine(
        speaker=speaker,
        character_id=_SPEAKERS.get(speaker),
        text=text,
        emotion=_EMOTIONS.get(emotion, PortraitEmotion.NEUTRAL),
        portrait_position=(900, 200) if speaker == "Elena" else (100, 200),
    )


def _talk(*lines: tuple) -> CutsceneScene:
    return CutsceneScene(scene_type=CutsceneType.DIALOGUE, background="camp_bg",
                         dialogue=[_line(*entry) for entry in lines])


def _reveal(data: dict) -> CutsceneScene:
    return _talk(*((s.get("character", ""), s["text"], s.get("emotion", "neutral"))
                   for s in data["scenes"]))


def _opening(chapter: int, title: str, *scenes: CutsceneScene) -> Cutscene:
    card = CutsceneScene(scene_type=CutsceneType.STORY, background="castle_bg",
                         duration_ms=3000)
    return Cutscene(id=f"chapter_{chapter}_intro", title=title,
                    scenes=[card, *scenes], once_per_playthrough=True)


for _cutscene in (
    _opening(2, "Reinforcements",
        _talk(("Kael", "Before you reach for that sword, hear me out. There's a column on the east road, twice the size of the one you just beat."),
              ("Elena", "And how would you know that?"),
              ("Kael", "I go where soldiers don't look. I counted their cook fires."),
              ("Elena", "Then show us where. If you're telling the truth, there's a place for you here.", "resolute"),
              ("Kael", "And if I'm lying?"),
              ("Elena", "Then you'll be standing right next to me when they arrive.")),
        _talk(("Garrett", "My lady, my name is Garrett. My family sent me with a shield, and I know how to stand behind it."),
              ("Elena", "Stand beside us instead. They're stronger this time, so we'll have to hold together.", "resolute"))),
    _opening(3, "Betrayal",
        _talk(("Vera", "Hold your fire. I am Vera. Until this morning I rode for the Imperium."),
              ("Elena", "And what changed this morning?"),
              ("Vera", "They ordered us to ride down the refugees on the river road. I would not.", "resolute"),
              ("Elena", "Then help us get them out.")),
        _reveal(story.CHAPTER_3_TRAITOR_REVEAL_CUTSCENE),
        _talk(("Elena", "Whoever sold them out, those people are still on the road. We get them out. All of them.", "resolute"))),
    _opening(4, "Crimson Plains",
        _talk(("Elena", "No forest. No walls. Nothing out there but grass and steel."),
              ("Dimitri", "Then we make a wall of ourselves. Dimitri, at your service. I've held worse ground than this."),
              ("Elena", "When?"),
              ("Dimitri", "...Give me a moment. I'm sure I have."),
              ("Elena", "Stay close, hold the line, and nobody fights alone.", "resolute"))),
    _opening(5, "Greystone",
        _talk(("Elena", "I've heard your name. I was told you were dead."),
              ("Victor", "Some days I thought so too. You'll want someone who knows where that keep is weak."),
              ("Elena", "Why come back now?"),
              ("Victor", "The last time I left something unfinished, other people paid for it."),
              ("Elena", "Greystone stands between us and the end of this war. Whatever's been left unsaid, say it tonight.", "resolute")),
        _reveal(story.CHAPTER_5_ARIA_CELESTE_CUTSCENE),
        _reveal(story.CHAPTER_5_IRIS_VICTOR_CUTSCENE),
        _reveal(story.CHAPTER_5_COLE_SENNA_CUTSCENE),
        _talk(("Elena", "We go at first light.", "resolute"))),
):
    CUTSCENES[_cutscene.id] = _cutscene


def without(cutscene: Cutscene, absent: set[int]) -> Cutscene:
    """The cutscene minus every scene in which someone absent speaks."""
    if not absent:
        return cutscene
    return replace(cutscene, scenes=[
        scene for scene in cutscene.scenes
        if not any(line.character_id in absent for line in scene.dialogue or [])])


def get_cutscene(cutscene_id: str) -> Cutscene | None:
    """Get cutscene by ID"""
    return CUTSCENES.get(cutscene_id)
