"""
Character Portrait Registry

Pre-defined portrait definitions for all playable characters.
Each character has head, half-body, and full-body portraits with various emotions.

Spritesheet paths follow convention: assets/portraits/{character_name}_portraits.png
"""

from character_portrait import (
    PortraitDefinition, PortraitFrame, PortraitEmotion
)


# ─── Emotion Frame Positions ───
# Standard layout: emotions arranged horizontally
# Update these if your spritesheet layout differs


def _make_frame(x: int, y: int, width: int, height: int, emotion: PortraitEmotion) -> PortraitFrame:
    """Helper to create portrait frame"""
    return PortraitFrame(x=x, y=y, width=width, height=height, emotion=emotion)


# ═══════════════════════════════════════════════════════════════════════════
# CHARACTER 1: ELENA (Cavalier)
# ═══════════════════════════════════════════════════════════════════════════

ELENA_PORTRAITS = PortraitDefinition(
    character_id=1,
    name="Elena",
    spritesheet_path="assets/portraits/elena_portraits.png",
    
    # HEAD PORTRAITS (64×64 px each, 6 emotions horizontally)
    head_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 0, 64, 64, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(64, 0, 64, 64, PortraitEmotion.HAPPY),
        PortraitEmotion.SAD: _make_frame(128, 0, 64, 64, PortraitEmotion.SAD),
        PortraitEmotion.ANGRY: _make_frame(192, 0, 64, 64, PortraitEmotion.ANGRY),
        PortraitEmotion.SHOCKED: _make_frame(256, 0, 64, 64, PortraitEmotion.SHOCKED),
        PortraitEmotion.THINKING: _make_frame(320, 0, 64, 64, PortraitEmotion.THINKING),
        PortraitEmotion.DETERMINED: _make_frame(384, 0, 64, 64, PortraitEmotion.DETERMINED),
    },
    
    # HALF-BODY PORTRAITS (128×128 px each, 4 emotions)
    half_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 64, 128, 128, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(128, 64, 128, 128, PortraitEmotion.HAPPY),
        PortraitEmotion.SAD: _make_frame(256, 64, 128, 128, PortraitEmotion.SAD),
        PortraitEmotion.DETERMINED: _make_frame(384, 64, 128, 128, PortraitEmotion.DETERMINED),
    },
    
    # FULL-BODY PORTRAITS (256×256 px each, 3 poses)
    full_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 192, 256, 256, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(256, 192, 256, 256, PortraitEmotion.HAPPY),
        PortraitEmotion.DETERMINED: _make_frame(512, 192, 256, 256, PortraitEmotion.DETERMINED),
    },
    
    name_bg_color=(60, 100, 180),
    text_color=(220, 240, 255),
)


# ═══════════════════════════════════════════════════════════════════════════
# CHARACTER 2: MARCUS (Templar)
# ═══════════════════════════════════════════════════════════════════════════

MARCUS_PORTRAITS = PortraitDefinition(
    character_id=2,
    name="Marcus",
    spritesheet_path="assets/portraits/marcus_portraits.png",
    
    head_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 0, 64, 64, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(64, 0, 64, 64, PortraitEmotion.HAPPY),
        PortraitEmotion.SAD: _make_frame(128, 0, 64, 64, PortraitEmotion.SAD),
        PortraitEmotion.ANGRY: _make_frame(192, 0, 64, 64, PortraitEmotion.ANGRY),
        PortraitEmotion.SHOCKED: _make_frame(256, 0, 64, 64, PortraitEmotion.SHOCKED),
        PortraitEmotion.DETERMINED: _make_frame(320, 0, 64, 64, PortraitEmotion.DETERMINED),
    },
    
    half_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 64, 128, 128, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(128, 64, 128, 128, PortraitEmotion.HAPPY),
        PortraitEmotion.THINKING: _make_frame(256, 64, 128, 128, PortraitEmotion.THINKING),
        PortraitEmotion.DETERMINED: _make_frame(384, 64, 128, 128, PortraitEmotion.DETERMINED),
    },
    
    full_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 192, 256, 256, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(256, 192, 256, 256, PortraitEmotion.HAPPY),
        PortraitEmotion.DETERMINED: _make_frame(512, 192, 256, 256, PortraitEmotion.DETERMINED),
    },
    
    name_bg_color=(150, 100, 60),
    text_color=(240, 220, 200),
)


# ═══════════════════════════════════════════════════════════════════════════
# CHARACTER 3: ARIA (Yeoman)
# ═══════════════════════════════════════════════════════════════════════════

ARIA_PORTRAITS = PortraitDefinition(
    character_id=3,
    name="Aria",
    spritesheet_path="assets/portraits/aria_portraits.png",
    
    head_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 0, 64, 64, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(64, 0, 64, 64, PortraitEmotion.HAPPY),
        PortraitEmotion.SAD: _make_frame(128, 0, 64, 64, PortraitEmotion.SAD),
        PortraitEmotion.ANGRY: _make_frame(192, 0, 64, 64, PortraitEmotion.ANGRY),
        PortraitEmotion.SHOCKED: _make_frame(256, 0, 64, 64, PortraitEmotion.SHOCKED),
        PortraitEmotion.THINKING: _make_frame(320, 0, 64, 64, PortraitEmotion.THINKING),
    },
    
    half_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 64, 128, 128, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(128, 64, 128, 128, PortraitEmotion.HAPPY),
        PortraitEmotion.DETERMINED: _make_frame(256, 64, 128, 128, PortraitEmotion.DETERMINED),
        PortraitEmotion.SCARED: _make_frame(384, 64, 128, 128, PortraitEmotion.SCARED),
    },
    
    full_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 192, 256, 256, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(256, 192, 256, 256, PortraitEmotion.HAPPY),
        PortraitEmotion.DETERMINED: _make_frame(512, 192, 256, 256, PortraitEmotion.DETERMINED),
    },
    
    name_bg_color=(100, 140, 80),
    text_color=(220, 240, 200),
)


# ═══════════════════════════════════════════════════════════════════════════
# CHARACTER 4: THERON (Wizard/Mage)
# ═══════════════════════════════════════════════════════════════════════════

THERON_PORTRAITS = PortraitDefinition(
    character_id=4,
    name="Theron",
    spritesheet_path="assets/portraits/theron_portraits.png",
    
    head_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 0, 64, 64, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(64, 0, 64, 64, PortraitEmotion.HAPPY),
        PortraitEmotion.SAD: _make_frame(128, 0, 64, 64, PortraitEmotion.SAD),
        PortraitEmotion.ANGRY: _make_frame(192, 0, 64, 64, PortraitEmotion.ANGRY),
        PortraitEmotion.THINKING: _make_frame(256, 0, 64, 64, PortraitEmotion.THINKING),
        PortraitEmotion.DETERMINED: _make_frame(320, 0, 64, 64, PortraitEmotion.DETERMINED),
    },
    
    half_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 64, 128, 128, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(128, 64, 128, 128, PortraitEmotion.HAPPY),
        PortraitEmotion.THINKING: _make_frame(256, 64, 128, 128, PortraitEmotion.THINKING),
        PortraitEmotion.DETERMINED: _make_frame(384, 64, 128, 128, PortraitEmotion.DETERMINED),
    },
    
    full_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 192, 256, 256, PortraitEmotion.NEUTRAL),
        PortraitEmotion.THINKING: _make_frame(256, 192, 256, 256, PortraitEmotion.THINKING),
        PortraitEmotion.DETERMINED: _make_frame(512, 192, 256, 256, PortraitEmotion.DETERMINED),
    },
    
    name_bg_color=(120, 80, 160),
    text_color=(240, 220, 255),
)


# ═══════════════════════════════════════════════════════════════════════════
# CHARACTER 5: KAEL (Footpad/Assassin)
# ═══════════════════════════════════════════════════════════════════════════

KAEL_PORTRAITS = PortraitDefinition(
    character_id=5,
    name="Kael",
    spritesheet_path="assets/portraits/kael_portraits.png",
    
    head_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 0, 64, 64, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(64, 0, 64, 64, PortraitEmotion.HAPPY),
        PortraitEmotion.SAD: _make_frame(128, 0, 64, 64, PortraitEmotion.SAD),
        PortraitEmotion.ANGRY: _make_frame(192, 0, 64, 64, PortraitEmotion.ANGRY),
        PortraitEmotion.SHOCKED: _make_frame(256, 0, 64, 64, PortraitEmotion.SHOCKED),
        PortraitEmotion.DETERMINED: _make_frame(320, 0, 64, 64, PortraitEmotion.DETERMINED),
    },
    
    half_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 64, 128, 128, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(128, 64, 128, 128, PortraitEmotion.HAPPY),
        PortraitEmotion.ANGRY: _make_frame(256, 64, 128, 128, PortraitEmotion.ANGRY),
        PortraitEmotion.DETERMINED: _make_frame(384, 64, 128, 128, PortraitEmotion.DETERMINED),
    },
    
    full_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 192, 256, 256, PortraitEmotion.NEUTRAL),
        PortraitEmotion.ANGRY: _make_frame(256, 192, 256, 256, PortraitEmotion.ANGRY),
        PortraitEmotion.DETERMINED: _make_frame(512, 192, 256, 256, PortraitEmotion.DETERMINED),
    },
    
    name_bg_color=(60, 60, 100),
    text_color=(220, 220, 220),
)


# ═══════════════════════════════════════════════════════════════════════════
# CHARACTER 6: LYRA (Chaplain/Healer)
# ═══════════════════════════════════════════════════════════════════════════

LYRA_PORTRAITS = PortraitDefinition(
    character_id=6,
    name="Lyra",
    spritesheet_path="assets/portraits/lyra_portraits.png",
    
    head_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 0, 64, 64, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(64, 0, 64, 64, PortraitEmotion.HAPPY),
        PortraitEmotion.SAD: _make_frame(128, 0, 64, 64, PortraitEmotion.SAD),
        PortraitEmotion.SHOCKED: _make_frame(192, 0, 64, 64, PortraitEmotion.SHOCKED),
        PortraitEmotion.THINKING: _make_frame(256, 0, 64, 64, PortraitEmotion.THINKING),
        PortraitEmotion.DETERMINED: _make_frame(320, 0, 64, 64, PortraitEmotion.DETERMINED),
    },
    
    half_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 64, 128, 128, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(128, 64, 128, 128, PortraitEmotion.HAPPY),
        PortraitEmotion.SAD: _make_frame(256, 64, 128, 128, PortraitEmotion.SAD),
        PortraitEmotion.DETERMINED: _make_frame(384, 64, 128, 128, PortraitEmotion.DETERMINED),
    },
    
    full_body_portraits={
        PortraitEmotion.NEUTRAL: _make_frame(0, 192, 256, 256, PortraitEmotion.NEUTRAL),
        PortraitEmotion.HAPPY: _make_frame(256, 192, 256, 256, PortraitEmotion.HAPPY),
        PortraitEmotion.DETERMINED: _make_frame(512, 192, 256, 256, PortraitEmotion.DETERMINED),
    },
    
    name_bg_color=(150, 100, 150),
    text_color=(240, 220, 240),
)


# ═══════════════════════════════════════════════════════════════════════════
# PORTRAIT REGISTRY
# ═══════════════════════════════════════════════════════════════════════════

PORTRAIT_REGISTRY = {
    1: ELENA_PORTRAITS,
    2: MARCUS_PORTRAITS,
    3: ARIA_PORTRAITS,
    4: THERON_PORTRAITS,
    5: KAEL_PORTRAITS,
    6: LYRA_PORTRAITS,
}


def register_all_portraits(portrait_manager) -> None:
    """
    Register all character portraits with portrait manager.
    
    Usage:
        from character_portrait_registry import register_all_portraits
        register_all_portraits(game.portrait_manager)
    """
    for definition in PORTRAIT_REGISTRY.values():
        portrait_manager.register_character(definition)


def get_character_portrait_definition(character_id: int) -> PortraitDefinition | None:
    """Get portrait definition for a character by ID"""
    return PORTRAIT_REGISTRY.get(character_id)


def get_all_character_ids() -> list[int]:
    """Get list of all registered character IDs"""
    return sorted(PORTRAIT_REGISTRY.keys())


def get_all_character_names() -> dict[int, str]:
    """Get mapping of character IDs to names"""
    return {cid: def_.name for cid, def_ in PORTRAIT_REGISTRY.items()}
