"""
Portrait System Integration Examples

Shows how to use character portraits in different game scenarios:
cutscenes, character profiles, dialogue, and combat sequences.
"""

# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 1: SHOWING PORTRAITS IN CUTSCENES
# ═══════════════════════════════════════════════════════════════════════════

def example_cutscene_dialogue(game):
    """
    Show character portraits in a cutscene dialogue sequence.
    
    Usage:
        example_cutscene_dialogue(game)
    """
    from cutscene_system import get_cutscene
    from character_portrait import PortraitType, PortraitEmotion
    
    # Load and play a cutscene
    cutscene = get_cutscene("chapter_1_intro")
    if cutscene:
        game.cutscene_player.load_cutscene(cutscene)
        game.phase = game.phase.CUTSCENE
    
    # In your game loop update():
    #   if game.phase == Phase.CUTSCENE:
    #       if game.input_confirm_pressed:
    #           game.cutscene_player.advance()
    #       game.cutscene_player.update()
    #
    # In your draw():
    #   game.cutscene_player.draw(screen)


# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 2: SHOWING PORTRAIT DURING COMBAT/ABILITY
# ═══════════════════════════════════════════════════════════════════════════

def show_ability_portrait(game, unit, ability_name):
    """
    Show character portrait when using special ability.
    Portrait persists until hidden.
    
    Usage:
        show_ability_portrait(game, unit, "Blade Storm")
    """
    from character_portrait import PortraitType, PortraitEmotion
    
    # Show portrait with determined emotion
    game.portrait_manager.show_portrait(
        character_id=unit.uid,
        portrait_type=PortraitType.HALF_BODY,
        emotion=PortraitEmotion.DETERMINED,
        position=(600, 150),  # Right side of screen
        scale=1.2,
    )
    
    # Play SFX
    game.sfx.play("ability_activate")
    
    # In dialogue/narrative:
    # f"{unit.name} activates {ability_name}!"
    
    # After ability completes, hide portrait
    # game.portrait_manager.hide_portrait(unit.uid)


def show_combat_reaction(game, unit, reaction_type):
    """
    Show unit reacting to combat situation.
    
    Usage:
        show_combat_reaction(game, attacker, "crit")
        show_combat_reaction(game, defender, "miss")
    """
    from character_portrait import PortraitEmotion
    
    emotion_map = {
        "crit": PortraitEmotion.DETERMINED,
        "miss": PortraitEmotion.SHOCKED,
        "evade": PortraitEmotion.HAPPY,
        "hit": PortraitEmotion.SHOCKED,
        "defeat": PortraitEmotion.SAD,
    }
    
    emotion = emotion_map.get(reaction_type, PortraitEmotion.NEUTRAL)
    
    game.portrait_manager.show_portrait(
        character_id=unit.uid,
        emotion=emotion,
        position=(100, 150),  # Left side
    )
    
    # Hide after delay
    # schedule_hide_portrait(unit.uid, delay_ms=2000)


# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 3: CHARACTER PROFILE SCREEN
# ═══════════════════════════════════════════════════════════════════════════

def show_character_profile(game, unit):
    """
    Display full character profile screen.
    
    Usage:
        show_character_profile(game, selected_unit)
    """
    from ui_constants import Phase
    
    # Set phase
    game.phase = Phase.STAT  # or custom PROFILE phase
    
    # In game.draw():
    #   if game.phase == Phase.STAT:
    #       game.profile_panel.draw(unit, screen)
    
    # In game.handle_input():
    #   if game.phase == Phase.STAT:
    #       if event.key == cancel_key:
    #           game.phase = Phase.IDLE


def cycle_character_tabs(game, unit, direction):
    """
    Cycle through profile tabs (Stats, Biography, Family, Supports).
    
    Usage:
        cycle_character_tabs(game, unit, "next")
        cycle_character_tabs(game, unit, "prev")
    """
    tabs = ["stats", "biography", "family", "supports"]
    current = game.profile_panel.current_tab
    idx = tabs.index(current)
    
    if direction == "next":
        idx = (idx + 1) % len(tabs)
    else:
        idx = (idx - 1) % len(tabs)
    
    game.profile_panel.current_tab = tabs[idx]
    game.sfx.play("menu_move")


# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 4: DIALOGUE WITH MULTIPLE CHARACTERS
# ═══════════════════════════════════════════════════════════════════════════

def start_support_conversation(game, unit1_id, unit2_id):
    """
    Show support conversation between two units.
    Both portraits displayed simultaneously.
    
    Usage:
        start_support_conversation(game, elena.uid, marcus.uid)
    """
    from character_portrait import PortraitType, PortraitEmotion
    
    # Get units
    unit1 = game.get_unit(unit1_id)
    unit2 = game.get_unit(unit2_id)
    
    # Show both portraits
    game.portrait_manager.show_portrait(
        unit1.uid,
        portrait_type=PortraitType.HALF_BODY,
        emotion=PortraitEmotion.NEUTRAL,
        position=(100, 200),  # Left side
    )
    
    game.portrait_manager.show_portrait(
        unit2.uid,
        portrait_type=PortraitType.HALF_BODY,
        emotion=PortraitEmotion.NEUTRAL,
        position=(700, 200),  # Right side
        flip=True,  # Face toward center
    )
    
    # Play conversation music
    if game.music:
        game.music.play("theme_conversation")
    
    # Display dialogue lines alternating between characters
    # Implementation depends on your dialogue system


def change_emotion_during_dialogue(game, character_id, new_emotion):
    """
    Change character's emotion/expression during conversation.
    Smooth transition within same portrait type.
    
    Usage:
        change_emotion_during_dialogue(game, 1, PortraitEmotion.SAD)
    """
    game.portrait_manager.set_emotion(character_id, new_emotion)
    
    # Optional: Play subtle SFX for emotion change
    # game.sfx.play("emotion_change_subtle")


# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 5: CHARACTER SELECT MENU
# ═══════════════════════════════════════════════════════════════════════════

def draw_character_select_menu(game, screen):
    """
    Draw character selection menu with small portraits.
    
    Usage:
        In TacticsGame.draw():
            if game.phase == Phase.RECRUITMENT:
                draw_character_select_menu(game, screen)
    """
    from character_profile_panel import CharacterDetailsPanelSmall
    
    # Layout roster in grid
    roster = game.available_units  # Characters available to recruit
    cols, rows = 4, 2
    panel_w, panel_h = 220, 140
    
    for i, unit in enumerate(roster[:cols * rows]):
        col = i % cols
        row = i // cols
        
        x = 50 + col * (panel_w + 20)
        y = 100 + row * (panel_h + 20)
        
        panel_rect = pygame.Rect(x, y, panel_w, panel_h)
        panel = CharacterDetailsPanelSmall(
            panel_rect, game.fsm, game.fmd, game.flg, game.portrait_manager
        )
        panel.draw(unit, screen)
        
        # Highlight selected
        if unit.uid == game.selected_unit_id:
            pygame.draw.rect(screen, (255, 200, 0), panel_rect, 3)


# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 6: PORTRAIT TRANSITIONS
# ═══════════════════════════════════════════════════════════════════════════

def portrait_fade_transition(game, character_id, target_emotion, duration_frames=30):
    """
    Smooth transition between emotions using alpha blending.
    
    Usage:
        portrait_fade_transition(game, 1, PortraitEmotion.SAD, duration_frames=20)
    """
    class PortraitTransition:
        def __init__(self, char_id, target_emotion, duration):
            self.char_id = char_id
            self.target_emotion = target_emotion
            self.duration = duration
            self.elapsed = 0
        
        def update(self):
            self.elapsed += 1
            progress = self.elapsed / self.duration
            
            # Fade out current portrait
            current_alpha = int(255 * (1 - progress))
            game.portrait_manager.set_alpha(self.char_id, current_alpha)
            
            # At halfway point, switch emotion
            if progress >= 0.5 and self.elapsed == 1:
                game.portrait_manager.set_emotion(self.char_id, self.target_emotion)
            
            # Fade in new portrait
            if progress >= 0.5:
                new_alpha = int(255 * (progress - 0.5) * 2)
                game.portrait_manager.set_alpha(self.char_id, new_alpha)
            
            return self.elapsed >= self.duration
    
    # Create transition
    transition = PortraitTransition(character_id, target_emotion, duration_frames)
    
    # In update loop:
    # if transition.update():
    #     # Transition complete
    #     transition = None


def portrait_slide_transition(game, character_id, start_pos, end_pos, duration_frames=30):
    """
    Slide portrait from one position to another.
    
    Usage:
        portrait_slide_transition(game, 1, (0, 300), (400, 200), duration_frames=20)
    """
    class PortraitSlide:
        def __init__(self, char_id, start, end, duration):
            self.char_id = char_id
            self.start = start
            self.end = end
            self.duration = duration
            self.elapsed = 0
        
        def update(self):
            self.elapsed += 1
            progress = self.elapsed / self.duration
            
            # Linear interpolation
            x = int(self.start[0] + (self.end[0] - self.start[0]) * progress)
            y = int(self.start[1] + (self.end[1] - self.start[1]) * progress)
            
            game.portrait_manager.set_position(self.char_id, (x, y))
            
            return self.elapsed >= self.duration
    
    # Create transition
    slide = PortraitSlide(character_id, start_pos, end_pos, duration_frames)
    
    # In update loop:
    # if slide.update():
    #     # Slide complete


# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 7: LEVEL UP CUTSCENE
# ═══════════════════════════════════════════════════════════════════════════

def show_levelup_portrait(game, unit, old_level, new_level):
    """
    Display character portrait during level up sequence.
    
    Usage:
        show_levelup_portrait(game, unit, 5, 6)
    """
    from character_portrait import PortraitEmotion
    
    # Show happy/determined emotion
    game.portrait_manager.show_portrait(
        unit.uid,
        portrait_type=PortraitType.HALF_BODY,
        emotion=PortraitEmotion.HAPPY,
        position=(400, 150),
        scale=1.3,  # Slightly larger
    )
    
    # Play level up sound and animation
    game.sfx.play("level_up")
    
    # Display level up info
    # game.show_text(f"{unit.name} reached Level {new_level}!", x, y)
    # game.show_stat_gains(unit, old_level, new_level)
    
    # Auto-hide after delay
    # schedule_hide_portrait(unit.uid, delay_ms=3000)


# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 8: BOSS ENCOUNTER INTRO
# ═══════════════════════════════════════════════════════════════════════════

def show_boss_intro(game, boss_unit):
    """
    Dramatic boss introduction with full-body portrait.
    
    Usage:
        show_boss_intro(game, boss_unit)
    """
    from character_portrait import PortraitType, PortraitEmotion
    
    # Show dramatic full-body portrait
    game.portrait_manager.show_portrait(
        boss_unit.uid,
        portrait_type=PortraitType.FULL_BODY,
        emotion=PortraitEmotion.DETERMINED,
        position=(300, 100),
        scale=1.5,  # Extra large
    )
    
    # Play dramatic music
    if game.music:
        game.music.play("theme_boss_intro", loop=False)
    
    # Play intimidating SFX
    game.sfx.play("boss_appear")
    
    # Display boss info
    # game.show_text(f"BOSS: {boss_unit.name}", x, y, color=red)


# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 9: UNIT RECRUITMENT SCENE
# ═══════════════════════════════════════════════════════════════════════════

def show_recruitment_dialogue(game, recruit_unit, recruiter_unit):
    """
    Show two-character dialogue for recruitment.
    
    Usage:
        show_recruitment_dialogue(game, new_unit, conversation_partner)
    """
    from character_portrait import PortraitType, PortraitEmotion
    
    # Recruiter portrait
    game.portrait_manager.show_portrait(
        recruiter_unit.uid,
        portrait_type=PortraitType.HALF_BODY,
        emotion=PortraitEmotion.HAPPY,
        position=(150, 250),
    )
    
    # New recruit portrait (facing toward center)
    game.portrait_manager.show_portrait(
        recruit_unit.uid,
        portrait_type=PortraitType.HALF_BODY,
        emotion=PortraitEmotion.THINKING,
        position=(750, 250),
        flip=True,
    )
    
    # Dialogue sequence
    dialogue_lines = [
        f"{recruiter_unit.name}: Will you join our cause?",
        f"{recruit_unit.name}: I... I believe in this mission.",
        f"{recruit_unit.name} has joined the party!",
    ]
    
    # Play each line with emotion changes as needed
    for line in dialogue_lines:
        # game.show_dialogue(line)
        # await input
        pass
    
    # After dialogue, hide portraits
    game.portrait_manager.hide_portrait(recruiter_unit.uid)
    game.portrait_manager.hide_portrait(recruit_unit.uid)


# ═══════════════════════════════════════════════════════════════════════════
# EXAMPLE 10: CLEANUP - HIDE ALL PORTRAITS
# ═══════════════════════════════════════════════════════════════════════════

def cleanup_portraits(game):
    """
    Clear all active portraits (for chapter transitions, etc).
    
    Usage:
        cleanup_portraits(game)
    """
    game.portrait_manager.clear_all()
    game.sfx.play("cutscene_end")


# ═══════════════════════════════════════════════════════════════════════════
# USAGE IN GAME LOOP
# ═══════════════════════════════════════════════════════════════════════════

"""
In TacticsGame.update():
    
    if self.phase == Phase.CUTSCENE:
        if input_pressed(confirm):
            self.cutscene_player.advance()
        self.cutscene_player.update()
    
    # Update any active portrait transitions
    if hasattr(self, 'portrait_transition') and self.portrait_transition:
        if self.portrait_transition.update():
            self.portrait_transition = None

In TacticsGame.draw():
    
    if self.phase == Phase.CUTSCENE:
        self.cutscene_player.draw(screen)
    
    # Always draw active portraits
    self.portrait_manager.draw(screen)

When exiting phase with portraits:
    
    def _exit_cutscene_phase(self):
        self.portrait_manager.clear_all()
        self.phase = Phase.IDLE
"""
