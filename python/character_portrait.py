"""
Character portrait system: manages character portraits for menus, cutscenes, 
and dialogue with expressions, poses, and smooth transitions.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum
import pygame

from ui_font import PixelFont
import ui_skin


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
        # Sheets that could not be loaded. Characters whose sheet is in here
        # get a generated placeholder instead of art (see _placeholder()).
        self._missing_sheets: set[str] = set()
        self._warned: set = set()

    def register_character(self, definition: PortraitDefinition) -> None:
        """Register a character's portrait definition"""
        self._portrait_defs[definition.character_id] = definition
        self._load_spritesheet(definition.spritesheet_path)

    def _load_spritesheet(self, path: str) -> Optional[pygame.Surface]:
        """Load portrait spritesheet"""
        if path in self._portrait_sheets:
            return self._portrait_sheets[path]
        
        if path in self._missing_sheets:
            return None
        
        try:
            sheet = pygame.image.load(path).convert_alpha()
            self._portrait_sheets[path] = sheet
            print(f"[Portraits] Loaded: {path} ({sheet.get_width()}x{sheet.get_height()})")
            return sheet
        except Exception as e:
            # Portrait art is optional: remember the miss, say so once for
            # the whole run (not once per character or per frame), and let
            # show_portrait() draw a placeholder.
            self._missing_sheets.add(path)
            self._warn_once(
                "missing_art",
                f"[Portraits] WARNING: portrait art not found (first miss: {path}: {e}); "
                "using placeholder portraits. Further misses are not reported.",
            )
            return None

    def _warn_once(self, key, message: str) -> None:
        """Print `message` the first time `key` is seen, then stay quiet."""
        if key not in self._warned:
            self._warned.add(key)
            print(message)

    def _placeholder(self, definition: PortraitDefinition, width: int, height: int) -> pygame.Surface:
        """Stand-in for missing art: the character's initial on a heraldic shield."""
        key = f"ph_{definition.character_id}_{width}x{height}"
        if key in self._cache:
            return self._cache[key]

        # painted at half size and doubled, like the rest of the interface
        w, h = max(8, width // 2), max(8, height // 2)
        small = pygame.Surface((w, h), pygame.SRCALPHA)
        base = definition.name_bg_color
        small.fill((*[int(c * 0.38) for c in base], 255))
        gold = ui_skin.P["gold"]
        side, top = int(w * 0.18), int(h * 0.14)
        outline = [(side, top), (w - side - 1, top), (w - side - 1, int(h * 0.56)),
                   (w // 2, h - top - 1), (side, int(h * 0.56))]
        pygame.draw.polygon(small, tuple(base), outline)
        pygame.draw.polygon(small, gold[1], outline, max(1, w // 32))
        pygame.draw.line(small, tuple(min(255, c + 45) for c in base),
                         (side + 3, top + 3), (w - side - 4, top + 3))

        initial = (definition.name or "?")[0].upper()
        letter, _ = PixelFont(12).render(initial, definition.text_color)
        k = max(1, int(h * 0.42) // 7)
        letter = pygame.transform.scale(letter, (letter.get_width() * k, letter.get_height() * k))
        small.blit(letter, ((w - letter.get_width() + k) // 2, int(h * 0.42) - 7 * k // 2))

        surf = pygame.transform.scale(small, (width, height))
        self._cache[key] = surf
        return surf

    def shield(self, character_id: int, name: str, size: int = 128) -> pygame.Surface:
        """A heraldic stand-in for someone with no portrait definition at all."""
        definition = PortraitDefinition(
            character_id=character_id, name=name, spritesheet_path="",
            head_portraits={}, half_body_portraits={}, full_body_portraits={},
            name_bg_color=(90, 74, 110), text_color=(240, 230, 210))
        return self._placeholder(definition, size, size)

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
            # Generic units (enemies, recruits) have no portrait definition.
            # Callers ask every frame, so report each id only once.
            self._warn_once(("unregistered", character_id),
                            f"[Portraits] Character {character_id} has no portrait definition")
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
            self._warn_once(("no_frame", character_id, portrait_type, emotion),
                            f"[Portraits] {definition.name}: No {portrait_type.value} for {emotion.value}")
            return False
        
        frame = frames[emotion]
        sheet = self._portrait_sheets.get(definition.spritesheet_path)
        if not sheet:
            # Art missing (already reported once at load): draw a stand-in
            # of the size the real frame would have had.
            portrait_surface = self._placeholder(definition, frame.width, frame.height)
        else:
            # Extract portrait from sheet
            try:
                portrait_surface = sheet.subsurface(
                    pygame.Rect(frame.x, frame.y, frame.width, frame.height)
                )
            except (ValueError, pygame.error) as e:
                self._warn_once(("extract", character_id, portrait_type, emotion),
                                f"[Portraits] Failed to extract {definition.name} portrait: {e}")
                portrait_surface = self._placeholder(definition, frame.width, frame.height)
        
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
            self._warn_once(("no_emotion", character_id, portrait.portrait_type, emotion),
                            f"[Portraits] No emotion {emotion.value} available")
            return False
        
        frame = frames[emotion]
        sheet = self._portrait_sheets.get(definition.spritesheet_path)
        if not sheet:
            # Art missing: the placeholder has no expressions, keep it.
            portrait.sprite = self._placeholder(definition, frame.width, frame.height)
            portrait.emotion = emotion
            return True

        try:
            portrait.sprite = sheet.subsurface(
                pygame.Rect(frame.x, frame.y, frame.width, frame.height)
            )
            portrait.emotion = emotion
            return True
        except (ValueError, pygame.error):
            return False

    def get_portrait_surface(self, character_id: int,
                             portrait_type: PortraitType = PortraitType.HEAD,
                             emotion: PortraitEmotion = PortraitEmotion.NEUTRAL) -> Optional[pygame.Surface]:
        """
        Portrait image for drawing directly (e.g. inside a panel), without
        registering an on-screen "active" portrait. Returns the placeholder
        when the art is missing, or None for characters with no definition.
        """
        definition = self._portrait_defs.get(character_id)
        if definition is None:
            return None
        frames = {
            PortraitType.HEAD: definition.head_portraits,
            PortraitType.HALF_BODY: definition.half_body_portraits,
            PortraitType.FULL_BODY: definition.full_body_portraits,
        }.get(portrait_type) or {}
        frame = frames.get(emotion) or frames.get(PortraitEmotion.NEUTRAL)
        if frame is None:
            return None
        sheet = self._portrait_sheets.get(definition.spritesheet_path)
        if sheet:
            try:
                return sheet.subsurface(pygame.Rect(frame.x, frame.y, frame.width, frame.height))
            except (ValueError, pygame.error):
                pass
        return self._placeholder(definition, frame.width, frame.height)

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
