"""
Character Portrait Spritesheet Specification

This guide shows how to organize portrait spritesheets for use with the portrait system.
Follow these specifications when creating your character portrait assets.
"""

# ═══════════════════════════════════════════════════════════════════════════
# SPRITESHEET LAYOUT SPECIFICATION
# ═══════════════════════════════════════════════════════════════════════════

"""
CHARACTER PORTRAIT SPRITESHEET ORGANIZATION

Each character needs ONE spritesheet PNG file containing all their portraits.
Layout varies based on what emotions/poses you need.

RECOMMENDED SPRITESHEET STRUCTURE:
═════════════════════════════════════════════════════════════════════════════

For a typical character with 6 emotions in 3 portrait sizes:

┌─────────────────────────────────────────────────────────────────────┐
│                    CHARACTER_PORTRAITS.PNG (1024×1024)              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  HEAD PORTRAITS (64×64 px each, 6 emotions)                        │
│  ┌──────┬──────┬──────┬──────┬──────┬──────┐                       │
│  │  0,0 │ 64,0 │128,0 │192,0 │256,0 │320,0 │                       │
│  │Neutral Happy  Sad  Angry Shocked Thinking                       │
│  └──────┴──────┴──────┴──────┴──────┴──────┘                       │
│                                                                     │
│  HALF-BODY PORTRAITS (128×128 px each, 4 emotions)                 │
│  ┌────────────┬────────────┬────────────┬────────────┐             │
│  │   0,64     │  128,64    │  256,64    │  384,64    │             │
│  │ Neutral    │   Happy    │    Sad     │ Determined │             │
│  └────────────┴────────────┴────────────┴────────────┘             │
│                                                                     │
│  FULL-BODY PORTRAITS (256×256 px each, 3 poses)                    │
│  ┌──────────────────┬──────────────────┬──────────────────┐        │
│  │      0,192       │     256,192      │     512,192      │        │
│  │    Neutral       │      Happy       │     Fighting     │        │
│  └──────────────────┴──────────────────┴──────────────────┘        │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

EMOTIONS AVAILABLE:
  - neutral       (default, calm)
  - happy         (smiling, positive)
  - sad           (frowning, upset)
  - angry         (aggressive, furious)
  - shocked       (surprised, stunned)
  - thinking      (thoughtful, pondering)
  - confused      (uncertain, bewildered)
  - tired         (weary, exhausted)
  - scared        (afraid, nervous)
  - determined    (resolute, fierce)

PORTRAIT SIZES RECOMMENDED:
  - HEAD:       64×64 or 96×96    (for UI, menus, quick reference)
  - HALF_BODY:  128×128 or 160×160 (for cutscenes, conversations)
  - FULL_BODY:  256×256 or 320×320 (for dramatic scenes, character intro)

SPRITESHEET DIMENSIONS:
  - Total width should accommodate your emotion frames
  - Total height should accommodate all portrait types
  - Use power-of-2 dimensions for efficiency (512, 1024, 2048)

EXAMPLE FOR 6 EMOTIONS × 3 TYPES:
  Head (6):        6 × 64 = 384 px width
  Half (4):        4 × 128 = 512 px width
  Full (3):        3 × 256 = 768 px width
  Max width needed: 768 px (round to 1024)
  
  Height: 64 + 128 + 256 + padding = 512 px (round to 1024)
  Total: 1024×1024 PNG file

IMPORTANT NOTES:
  1. Leave 2-4 px padding between frames for safe subsurface extraction
  2. Use transparent backgrounds (PNG with alpha)
  3. Character should be centered in frame
  4. Head should be at frame center for head portraits
  5. Keep consistent lighting across all expressions
  6. Test portrait positioning in-game before finalizing spritesheet
"""

# ═══════════════════════════════════════════════════════════════════════════
# PYTHON SPRITESHEET DEFINITION EXAMPLE
# ═══════════════════════════════════════════════════════════════════════════

from character_portrait import (
    PortraitDefinition, PortraitFrame, PortraitEmotion, PortraitType
)

# Example: Elena's complete portrait definition
ELENA_PORTRAITS = PortraitDefinition(
    character_id=1,
    name="Elena",
    spritesheet_path="assets/portraits/elena_portraits.png",
    
    # HEAD PORTRAITS (64×64)
    head_portraits={
        PortraitEmotion.NEUTRAL: PortraitFrame(
            x=0, y=0, width=64, height=64, emotion=PortraitEmotion.NEUTRAL
        ),
        PortraitEmotion.HAPPY: PortraitFrame(
            x=64, y=0, width=64, height=64, emotion=PortraitEmotion.HAPPY
        ),
        PortraitEmotion.SAD: PortraitFrame(
            x=128, y=0, width=64, height=64, emotion=PortraitEmotion.SAD
        ),
        PortraitEmotion.ANGRY: PortraitFrame(
            x=192, y=0, width=64, height=64, emotion=PortraitEmotion.ANGRY
        ),
        PortraitEmotion.SHOCKED: PortraitFrame(
            x=256, y=0, width=64, height=64, emotion=PortraitEmotion.SHOCKED
        ),
        PortraitEmotion.THINKING: PortraitFrame(
            x=320, y=0, width=64, height=64, emotion=PortraitEmotion.THINKING
        ),
    },
    
    # HALF-BODY PORTRAITS (128×128)
    half_body_portraits={
        PortraitEmotion.NEUTRAL: PortraitFrame(
            x=0, y=64, width=128, height=128, emotion=PortraitEmotion.NEUTRAL
        ),
        PortraitEmotion.HAPPY: PortraitFrame(
            x=128, y=64, width=128, height=128, emotion=PortraitEmotion.HAPPY
        ),
        PortraitEmotion.SAD: PortraitFrame(
            x=256, y=64, width=128, height=128, emotion=PortraitEmotion.SAD
        ),
        PortraitEmotion.DETERMINED: PortraitFrame(
            x=384, y=64, width=128, height=128, emotion=PortraitEmotion.DETERMINED
        ),
    },
    
    # FULL-BODY PORTRAITS (256×256)
    full_body_portraits={
        PortraitEmotion.NEUTRAL: PortraitFrame(
            x=0, y=192, width=256, height=256, emotion=PortraitEmotion.NEUTRAL
        ),
        PortraitEmotion.HAPPY: PortraitFrame(
            x=256, y=192, width=256, height=256, emotion=PortraitEmotion.HAPPY
        ),
        PortraitEmotion.DETERMINED: PortraitFrame(
            x=512, y=192, width=256, height=256, emotion=PortraitEmotion.DETERMINED
        ),
    },
    
    # UI Colors
    name_bg_color=(60, 100, 180),   # Blue background for name
    text_color=(220, 240, 255),      # Light blue text
)

# ═══════════════════════════════════════════════════════════════════════════
# TOOL: Spritesheet Generator Template
# ═══════════════════════════════════════════════════════════════════════════

"""
When you have individual portrait images, use this approach to create spritesheets:

1. Using PIL/Pillow (Python):

    from PIL import Image
    
    # Create blank spritesheet (1024×1024, transparent)
    spritesheet = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
    
    # Load individual portraits
    head_neutral = Image.open('elena_head_neutral.png').resize((64, 64))
    head_happy = Image.open('elena_head_happy.png').resize((64, 64))
    # ... etc
    
    # Paste into spritesheet at correct coordinates
    spritesheet.paste(head_neutral, (0, 0), head_neutral)
    spritesheet.paste(head_happy, (64, 0), head_happy)
    # ... etc
    
    # Save
    spritesheet.save('elena_portraits.png')

2. Or use image tools:
   - Aseprite: Excellent for sprite organization
   - TexturePacker: Professional spritesheet generation
   - Free Online Tools: spritesheet.xyz, spritegen.com
   - GIMP: Manual but free option

3. Validation Checklist:
   - [ ] All emotions are present
   - [ ] Frame coordinates match specification
   - [ ] PNG has transparency (RGBA, not RGB)
   - [ ] No unwanted pixels outside frames
   - [ ] Consistent centering across expressions
   - [ ] File size < 500KB per character
"""

# ═══════════════════════════════════════════════════════════════════════════
# INTEGRATION PATTERN
# ═══════════════════════════════════════════════════════════════════════════

"""
In your main tactics_mode.py or initialization:

    from character_portrait import PortraitManager, get_portrait_manager
    from character_profile_panel import CharacterProfilePanel
    
    # In TacticsGame.__init__():
    self.portrait_manager = get_portrait_manager(self.assets)
    
    # Register custom character portraits
    self.portrait_manager.register_character(ELENA_PORTRAITS)
    self.portrait_manager.register_character(MARCUS_PORTRAITS)
    # ... more characters
    
    # Create profile panel
    profile_rect = pygame.Rect(0, 0, 800, 600)
    self.profile_panel = CharacterProfilePanel(
        profile_rect, self.fsm, self.fmd, self.flg, self.portrait_manager
    )
    
    # For cutscenes:
    from cutscene_system import CutscenePlayer
    self.cutscene_player = CutscenePlayer(
        self.portrait_manager, sfx_engine=SFX, music_engine=self.music
    )

Usage in game loop:
    
    # Show character portrait
    self.portrait_manager.show_portrait(
        character_id=1,
        portrait_type=PortraitType.HALF_BODY,
        emotion=PortraitEmotion.HAPPY,
        position=(400, 200),
    )
    
    # Change emotion mid-conversation
    self.portrait_manager.set_emotion(1, PortraitEmotion.SAD)
    
    # Hide when done
    self.portrait_manager.hide_portrait(1)
    
    # Render each frame
    self.portrait_manager.draw(screen)
"""

# ═══════════════════════════════════════════════════════════════════════════
# ARTIST GUIDELINES FOR PORTRAIT CREATION
# ═══════════════════════════════════════════════════════════════════════════

"""
CREATING CHARACTER PORTRAITS - ARTIST GUIDELINES

1. CONSISTENCY
   - Same art style for all expressions
   - Consistent proportions and color
   - Same lighting direction
   - Match pixel density if using pixel art

2. EXPRESSION QUALITY
   - Neutral: Calm, default state
   - Happy: Genuine smile, eyes crinkled
   - Sad: Downturned mouth, sad eyes
   - Angry: Furrowed brow, aggressive pose
   - Shocked: Wide eyes, open mouth
   - Thinking: Hand on chin, looking upward
   - Other emotions: Vary as needed

3. HEAD PORTRAIT SPECIFICS (64×64)
   - Focus on face
   - Head centered
   - Shoulders may be partially visible
   - Background should be transparent
   - Easy to scale up without quality loss

4. HALF-BODY SPECIFICS (128×128)
   - Show from shoulders up or waist up
   - Include arms if gesturing
   - Center vertically in frame
   - Allow space for emotion clarity

5. FULL-BODY SPECIFICS (256×256)
   - Show entire character
   - Include weapon/armor if relevant
   - Allow for dynamic poses
   - Keep readable at half size

6. COLOR & CONTRAST
   - Use character's base colors
   - Ensure readability on dark backgrounds
   - Add highlights for depth
   - Test on in-game background colors

7. FILE PREPARATION
   - Save as PNG with alpha channel (transparency)
   - Use 8-bit or 24-bit color
   - Keep file size reasonable (< 100KB per character)
   - Name files clearly (elena_head_happy.png, etc.)

8. ANIMATION CONSIDERATIONS
   - If planning animated expressions, keep 2-3 frames per emotion
   - Extend spritesheet width accordingly
   - Animate only subtle features (eyes blinking, mouth moving)
   - Keep animation FPS consistent with game
"""

# ═══════════════════════════════════════════════════════════════════════════
# TROUBLESHOOTING
# ═══════════════════════════════════════════════════════════════════════════

"""
COMMON ISSUES & SOLUTIONS

1. Portrait appears cropped/wrong area
   → Check x, y coordinates in PortraitFrame
   → Ensure width/height match actual frame size
   → Verify no padding issues in spritesheet

2. Portrait disappears when changing emotion
   → Emotion not defined in portrait_definitions
   → Add missing emotion frame to spritesheet
   → Register emotion in portrait definition

3. Spritesheet fails to load
   → Check file path is correct and file exists
   → Ensure PNG file is valid (open in image viewer)
   → Check file permissions
   → Use absolute path if relative path fails

4. Portraits look blurry when scaled
   → Use pygame.transform.scale (not smooth)
   → Consider larger base portrait sizes
   → For pixel art, use integer scaling factors

5. Multiple portraits visible when should be one
   → Call portrait_manager.clear_all() before showing new portrait
   → Or hide previous character explicitly: hide_portrait(old_id)
   → Check character_id is correct and unique

6. Performance issues with many portraits
   → Portrait manager caches automatically
   → Reduce animation frame count
   → Use smaller portrait sizes for less important characters
   → Clear cache when switching scenes: portrait_manager.clear_cache()
"""
