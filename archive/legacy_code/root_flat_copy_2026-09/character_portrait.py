"""
Character portrait system: manages character portraits for menus, cutscenes, 
and dialogue with expressions, poses, and smooth transitions.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum
import pygame


class PortraitType(Enum):
    """Portrait display types"""
    HEAD = "head"              # Face only (32×32 or 64×64)
    HALF_BODY = "half"         # Head and shoulders (128×128)
    FULL_BODY = "full"         # Entire character (256×256)


class PortraitEmotion(Enum):
    """Character emotions/expressions"""
    NEUTRAL = "neutral"
    HAPPY = "happy"
    SAD = "sad"
    ANGRY = "angry"
    SHOCKED = "shocked"
    THINKING = "thinking"
    CONFUSED = "confused"
    TIRED = "tired"
    SCARED = "scared"
    DETERMINED = "determined"


@dataclass
class PortraitFrame:
    """Single portrait frame from spritesheet"""
    x: int
    y: int
    width: int
    height: int
    emotion: PortraitEmotion


@dataclass
class PortraitDefinition:
    """Complete portrait definition for a character"""
    character_id: int          # Unit UID
    name: str
    spritesheet_path: str      # Path to portrait spritesheet
    
    # Portrait types available
    head_portraits: dict[PortraitEmotion, PortraitFrame] = field(default_factory=dict)
    half_body_portraits: dict[PortraitEmotion, PortraitFrame] = field(default_factory=dict)
    full_body_portraits: dict[PortraitEmotion, PortraitFrame] = field(default_factory=dict)
    
    # Color for name/dialogue background
    name_bg_color: tuple = (50, 50, 100)
    text_color: tuple = (220, 220, 220)


@dataclass
class ActivePortrait:
    """A portrait currently displayed on screen"""
    character_id: int
    name: str
    portrait_type: PortraitType
    emotion: PortraitEmotion
    position: tuple[int, int]  # (x, y) on screen
    alpha: int = 255
    scale: float = 1.0
    flip_horizontal: bool = False
    sprite: Optional[pygame.Surface] = None
    visible: bool = True


class PortraitManager:
    """
    Manages character portraits for display in UI, menus, and cutscenes.
    Handles loading, caching, state management, and rendering.
    """
    
    def __init__(self, assets):
        """Initialize portrait manager"""
        self.assets = assets
        self._portrait_defs: dict[int, PortraitDefinition] = {}
        self._active_portraits: dict[int, ActivePortrait] = {}
        self._portrait_sheets: dict[str, pygame.Surface] = {}
        self._cache: dict[str, pygame.Surface] = {}

    def register_character(self, definition: PortraitDefinition) -> None:
        """Register a character's portrait definition"""
        self._portrait_defs[definition.character_id] = definition
        self._load_spritesheet(definition.spritesheet_path)

    def _load_spritesheet(self, path: str) -> Optional[pygame.Surface]:
        """Load portrait spritesheet"""
        if path in self._portrait_sheets:
            return self._portrait_sheets[path]
        
        try:
            sheet = pygame.image.load(path).convert_alpha()
            self._portrait_sheets[path] = sheet
            print(f"[Portraits] Loaded: {path} ({sheet.get_width()}x{sheet.get_height()})")
            return sheet
        except Exception as e:
            print(f"[Portraits] ERROR loading {path}: {e}")
            return None

    def show_portrait(self, character_id: int, portrait_type: PortraitType = PortraitType.HALF_BODY,
                     emotion: PortraitEmotion = PortraitEmotion.NEUTRAL,
                     position: tuple[int, int] = (0, 0),
                     scale: float = 1.0, flip: bool = False) -> bool:
        """
        Display a character portrait on screen.
        
        Args:
            character_id: Unit UID
            portrait_type: HEAD, HALF_BODY, or FULL_BODY
            emotion: Character emotion/expression
            position: (x, y) screen position
            scale: Size multiplier
            flip: Flip horizontally
        
        Returns:
            True if portrait shown, False if character not found
        """
        if character_id not in self._portrait_defs:
            print(f"[Portraits] Character {character_id} not registered")
            return False
        
        definition = self._portrait_defs[character_id]
        
        # Get frame from appropriate type
        frames = None
        if portrait_type == PortraitType.HEAD:
            frames = definition.head_portraits
        elif portrait_type == PortraitType.HALF_BODY:
            frames = definition.half_body_portraits
        elif portrait_type == PortraitType.FULL_BODY:
            frames = definition.full_body_portraits
        
        if not frames or emotion not in frames:
            print(f"[Portraits] {definition.name}: No {portrait_type.value} for {emotion.value}")
            return False
        
        frame = frames[emotion]
        sheet = self._portrait_sheets.get(definition.spritesheet_path)
        if not sheet:
            print(f"[Portraits] Spritesheet not loaded: {definition.spritesheet_path}")
            return False
        
        # Extract portrait from sheet
        try:
            portrait_surface = sheet.subsurface(
                pygame.Rect(frame.x, frame.y, frame.width, frame.height)
            )
        except (ValueError, pygame.error) as e:
            print(f"[Portraits] Failed to extract {definition.name} portrait: {e}")
            return False
        
        # Create active portrait
        active = ActivePortrait(
            character_id=character_id,
            name=definition.name,
            portrait_type=portrait_type,
            emotion=emotion,
            position=position,
            scale=scale,
            flip_horizontal=flip,
            sprite=portrait_surface,
            visible=True,
        )
        
        self._active_portraits[character_id] = active
        return True

    def hide_portrait(self, character_id: int, fade_out: bool = False) -> bool:
        """
        Hide a character portrait.
        
        Args:
            character_id: Unit UID
            fade_out: If True, fade out over time instead of instant hide
        
        Returns:
            True if portrait was hidden, False if not active
        """
        if character_id not in self._active_portraits:
            return False
        
        if fade_out:
            self._active_portraits[character_id].visible = False
        else:
            del self._active_portraits[character_id]
        
        return True

    def set_emotion(self, character_id: int, emotion: PortraitEmotion) -> bool:
        """Change active portrait's emotion"""
        if character_id not in self._active_portraits:
            return False
        
        portrait = self._active_portraits[character_id]
        definition = self._portrait_defs[character_id]
        
        # Get frame for new emotion
        frames = None
        if portrait.portrait_type == PortraitType.HEAD:
            frames = definition.head_portraits
        elif portrait.portrait_type == PortraitType.HALF_BODY:
            frames = definition.half_body_portraits
        elif portrait.portrait_type == PortraitType.FULL_BODY:
            frames = definition.full_body_portraits
        
        if not frames or emotion not in frames:
            print(f"[Portraits] No emotion {emotion.value} available")
            return False
        
        frame = frames[emotion]
        sheet = self._portrait_sheets.get(definition.spritesheet_path)
        
        try:
            portrait.sprite = sheet.subsurface(
                pygame.Rect(frame.x, frame.y, frame.width, frame.height)
            )
            portrait.emotion = emotion
            return True
        except (ValueError, pygame.error):
            return False

    def set_position(self, character_id: int, position: tuple[int, int]) -> bool:
        """Change portrait screen position"""
        if character_id not in self._active_portraits:
            return False
        self._active_portraits[character_id].position = position
        return True

    def set_scale(self, character_id: int, scale: float) -> bool:
        """Change portrait scale"""
        if character_id not in self._active_portraits:
            return False
        self._active_portraits[character_id].scale = scale
        return True

    def set_alpha(self, character_id: int, alpha: int) -> bool:
        """Set portrait transparency (0-255)"""
        if character_id not in self._active_portraits:
            return False
        self._active_portraits[character_id].alpha = max(0, min(255, alpha))
        return True

    def flip(self, character_id: int, flip_h: bool) -> bool:
        """Flip portrait horizontally"""
        if character_id not in self._active_portraits:
            return False
        self._active_portraits[character_id].flip_horizontal = flip_h
        return True

    def get_active_portraits(self) -> list[int]:
        """Get list of active character IDs"""
        return [cid for cid, p in self._active_portraits.items() if p.visible]

    def clear_all(self) -> None:
        """Hide all portraits"""
        self._active_portraits.clear()

    def draw(self, screen: pygame.Surface) -> None:
        """Render all active portraits"""
        for character_id, portrait in self._active_portraits.items():
            if not portrait.visible or not portrait.sprite:
                continue
            
            # Scale sprite
            if portrait.scale != 1.0:
                new_w = int(portrait.sprite.get_width() * portrait.scale)
                new_h = int(portrait.sprite.get_height() * portrait.scale)
                sprite = pygame.transform.scale(portrait.sprite, (new_w, new_h))
            else:
                sprite = portrait.sprite
            
            # Flip if needed
            if portrait.flip_horizontal:
                sprite = pygame.transform.flip(sprite, True, False)
            
            # Set alpha
            if portrait.alpha < 255:
                sprite = sprite.copy()
                sprite.set_alpha(portrait.alpha)
            
            # Draw
            screen.blit(sprite, portrait.position)

    def update(self, delta_time: float = 1.0 / 60.0) -> None:
        """Update portrait state (for animations, fades, etc.)"""
        # Fade out effect could be implemented here
        # For now, just placeholder for future animation support
        pass


# ─── Built-in Portrait Registry ───

PORTRAIT_REGISTRY: dict[int, PortraitDefinition] = {}


def register_builtin_portraits() -> None:
    """Register default character portraits"""
    
    # Example: Elena (unit_id=1)
    elena_def = PortraitDefinition(
        character_id=1,
        name="Elena",
        spritesheet_path="assets/portraits/elena_portraits.png",
        head_portraits={
            PortraitEmotion.NEUTRAL: PortraitFrame(0, 0, 64, 64, PortraitEmotion.NEUTRAL),
            PortraitEmotion.HAPPY: PortraitFrame(64, 0, 64, 64, PortraitEmotion.HAPPY),
            PortraitEmotion.SAD: PortraitFrame(128, 0, 64, 64, PortraitEmotion.SAD),
            PortraitEmotion.ANGRY: PortraitFrame(192, 0, 64, 64, PortraitEmotion.ANGRY),
            PortraitEmotion.SHOCKED: PortraitFrame(256, 0, 64, 64, PortraitEmotion.SHOCKED),
            PortraitEmotion.THINKING: PortraitFrame(320, 0, 64, 64, PortraitEmotion.THINKING),
        },
        half_body_portraits={
            PortraitEmotion.NEUTRAL: PortraitFrame(0, 64, 128, 128, PortraitEmotion.NEUTRAL),
            PortraitEmotion.HAPPY: PortraitFrame(128, 64, 128, 128, PortraitEmotion.HAPPY),
            PortraitEmotion.SAD: PortraitFrame(256, 64, 128, 128, PortraitEmotion.SAD),
            PortraitEmotion.DETERMINED: PortraitFrame(384, 64, 128, 128, PortraitEmotion.DETERMINED),
        },
        full_body_portraits={
            PortraitEmotion.NEUTRAL: PortraitFrame(0, 192, 256, 256, PortraitEmotion.NEUTRAL),
            PortraitEmotion.HAPPY: PortraitFrame(256, 192, 256, 256, PortraitEmotion.HAPPY),
            # FIXED — was keyed PortraitEmotion.FIGHTING, which doesn't
            # exist as an enum member (crashed on import). The frame's own
            # `emotion` field already correctly said DETERMINED, and
            # half_body_portraits above already uses DETERMINED for the
            # same emotion at a different sprite-sheet offset — the dict
            # key just hadn't been updated to match.
            PortraitEmotion.DETERMINED: PortraitFrame(512, 192, 256, 256, PortraitEmotion.DETERMINED),
        },
        name_bg_color=(60, 100, 180),
        text_color=(220, 240, 255),
    )
    PORTRAIT_REGISTRY[1] = elena_def
    
    # Add more characters as needed...


def get_portrait_manager(assets) -> PortraitManager:
    """Create and initialize portrait manager with built-in portraits"""
    manager = PortraitManager(assets)
    register_builtin_portraits()
    for definition in PORTRAIT_REGISTRY.values():
        manager.register_character(definition)
    return manager
