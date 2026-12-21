# Cutscene System Integration Guide

Complete documentation of how the cutscene system integrates with story progression, how to trigger cutscenes, and how to create new ones.

---

## Overview

The cutscene system manages all narrative sequences in the tactics RPG:
- Story introductions (chapter starts)
- Character introductions (first recruitment)
- Dialogue exchanges (support conversations)
- Story revelations (family reveals, plot twists)
- Battle introductions/outros
- Chapter endings

**Key Components:**
- `cutscene_system.py` — Data structures and playback logic
- `story.py` — Story progression and cutscene triggers
- `support_conversations.py` — Character dialogue cutscenes
- `character_portrait.py` — Portrait rendering (UI-only, optional)

---

## Part 1: Cutscene Data Structures

### Cutscene Hierarchy

```
Cutscene (main container)
├── id: "ch1_invasion_begins"
├── title: "Invasion Begins"
├── scenes: [
│   ├── CutsceneScene (scene 1)
│   │   ├── scene_type: DIALOGUE
│   │   ├── dialogue: [DialogueLine, DialogueLine, ...]
│   │   ├── background: "darkwood_castle"
│   │   └── music: "tension_theme"
│   └── CutsceneScene (scene 2)
│       ├── scene_type: STORY
│       └── duration_ms: 3000
```

### DialogueLine Structure

```python
DialogueLine(
    speaker="Elena",                    # Character name
    text="The kingdom is under attack!",
    character_id=1,                     # Unit UID for portrait lookup
    portrait_type="half",               # "head", "half", "full"
    emotion="determined",               # Expression/emotion
    portrait_position=(400, 200),       # Screen position
    pause_ms=500,                       # Extra pause after line
    sound_effect=None,                  # Optional SFX
    actions=[]                          # Optional callbacks
)
```

### Cutscene Types

| Type | Purpose | Example |
|------|---------|---------|
| `DIALOGUE` | Character conversation | Support conversations, plot dialogue |
| `STORY` | Narration/cinematic | Chapter introductions, story beats |
| `BATTLE_INTRO` | Before battle | "Prepare yourselves!" before boss |
| `BATTLE_OUTRO` | After battle | "Victory is ours!" after winning |
| `CHARACTER` | Character introduction | "Meet Aria, the fire mage" |
| `CHAPTER_END` | Chapter conclusion | "Our struggle continues..." |

---

## Part 2: How Cutscenes Are Triggered

### Trigger Types

**1. Story Progression Triggers**
```python
# In story.py, when player reaches chapter/objective
if current_chapter == 1 and map_cleared:
    player.trigger_cutscene("ch1_ending_revelation")
```

**2. Character Recruitment Triggers**
```python
# When recruiting a new character
if recruited_char_id == 3:  # Lyra
    player.trigger_cutscene("ch2_lyra_recruitment")
```

**3. Support Conversation Triggers**
```python
# When two characters reach support rank
if elena_support_lyra >= SupportTier.C:
    player.trigger_cutscene("elena_lyra_c_rank_support")
```

**4. Story Event Triggers**
```python
# When specific condition occurs
if iris_family_revealed and victor_present:
    player.trigger_cutscene("ch5_iris_family_reveal")
```

**5. Timed/Automatic Triggers**
```python
# Auto-play after chapter completion
on_chapter_complete(chapter=5):
    player.trigger_cutscene("ch5_outro_kings_visit")
```

### Trigger Storage in Story

Cutscene triggers are defined in `story.py` as chapter story beats:

```python
CHAPTER_1_STORY = {
    "title": "Invasion Begins",
    "description": "The kingdom comes under attack",
    "beats": [
        {
            "name": "Opening",
            "type": "story",
            "cutscene": "ch1_opening",
            "triggers": "chapter_start",
            "optional": False,
        },
        {
            "name": "Character Introduction",
            "type": "dialogue",
            "cutscene": "ch1_marcus_meets_elena",
            "triggers": "after_first_map",
            "optional": True,
        },
        {
            "name": "Chapter Ending",
            "type": "story",
            "cutscene": "ch1_ending_revelation",
            "triggers": "chapter_clear",
            "optional": False,
        },
    ],
}
```

---

## Part 3: Creating a New Cutscene

### Step 1: Define the Cutscene in cutscene_system.py

```python
# At the module level in cutscene_system.py
CHAPTER_3_GARRETT_TRAITOR = Cutscene(
    id="ch3_garrett_traitor_reveal",
    title="The Traitor Revealed",
    scenes=[
        CutsceneScene(
            scene_type=CutsceneType.DIALOGUE,
            background="throne_room",
            music="dramatic_revelation",
            dialogue=[
                DialogueLine(
                    speaker="Garrett",
                    character_id=7,
                    text="I never wanted this... but my uncle's demands...",
                    portrait_type="half",
                    emotion="conflicted",
                    portrait_position=(400, 200),
                    pause_ms=1000,
                ),
                DialogueLine(
                    speaker="Elena",
                    character_id=1,
                    text="Garrett! You betrayed us?",
                    portrait_type="half",
                    emotion="shocked",
                    portrait_position=(100, 200),
                    pause_ms=500,
                ),
                DialogueLine(
                    speaker="NARRATOR",
                    text="Corwin, the noble traitor, steps from the shadows...",
                    portrait_type=None,
                    emotion=None,
                    pause_ms=2000,
                ),
            ],
        ),
        CutsceneScene(
            scene_type=CutsceneType.STORY,
            background="throne_room",
            duration_ms=3000,
        ),
    ],
    skippable=True,
    once_per_playthrough=True,
)

# Register in CUTSCENES dict
CUTSCENES = {
    "ch3_garrett_traitor_reveal": CHAPTER_3_GARRETT_TRAITOR,
    # ... other cutscenes
}
```

### Step 2: Register Trigger in story.py

```python
CHAPTER_3_STORY = {
    "title": "The Conspiracy",
    "description": "Plot threads come to light",
    "beats": [
        # ... existing beats ...
        {
            "name": "The Traitor Revealed",
            "type": "dialogue",
            "cutscene": "ch3_garrett_traitor_reveal",
            "triggers": "after_map_3_boss_defeat",
            "optional": False,
            "characters_present": [1, 7, 9],  # Elena, Garrett, Dimitri
        },
    ],
}
```

### Step 3: Trigger in Gameplay

```python
# In tactical_mode.py or game_loop.py
def on_map_completion(map_id: int, chapter: int):
    """Called when player completes a map"""
    
    if chapter == 3 and map_id == 3:
        # Map 3 of Chapter 3 is boss encounter
        if boss_defeated and garrett_present:
            cutscene_player.play_cutscene(
                cutscene_id="ch3_garrett_traitor_reveal",
                skip_allowed=True
            )
            
            # Update game state
            garrett.revealed_as_traitor = True
            story_flags["corwin_discovered"] = True
```

---

## Part 4: Cutscene Playback Flow

### Execution Order

```
1. Game checks trigger conditions
   └─→ Map completed, chapter reached, character recruited, etc.

2. Cutscene is queued
   └─→ Added to playback queue

3. CutscenePlayer.play_cutscene() called
   └─→ Initialize cutscene state
   └─→ Load background/music
   └─→ Display first scene

4. For each DialogueLine in scene:
   └─→ Load portrait (if character_id provided)
   └─→ Display emotion/expression
   └─→ Play sound effect (if provided)
   └─→ Display text
   └─→ Wait for player input or timer
   └─→ Execute on_line_complete actions
   └─→ Advance to next line

5. When scene complete:
   └─→ Execute scene.on_exit callback
   └─→ Fade out music
   └─→ Load next scene or end cutscene

6. When cutscene complete:
   └─→ Return to game
   └─→ Resume normal gameplay
   └─→ Mark cutscene as "seen"
```

### Player Interaction

```
Space/Enter: Advance to next line
Escape: Skip cutscene (if skippable=True)
Auto-advance: Happens if duration_ms set (for narration)
```

---

## Part 5: Integration with Story Progression

### Story State Machine

```
Chapter Start
    ↓
[OPENING CUTSCENE]
    ↓
Tactical Map 1
    ↓
[Optional Character Introduction]
    ↓
Tactical Map 2
    ↓
[Optional Plot Development]
    ↓
Tactical Map 3 (Boss)
    ↓
[Story Revelation Cutscene] ← Where plot threads resolve
    ↓
Chapter End
    ↓
[Chapter Ending Cutscene]
    ↓
Next Chapter
```

### Story Flags for Conditional Cutscenes

Track story state to enable conditional cutscenes:

```python
# In story.py
STORY_FLAGS = {
    # Chapter 3: Traitor subplot
    "garrett_recruited": False,         # Does player recruit Garrett?
    "corwin_discovered": False,         # Has traitor been revealed?
    "garrett_redeemed": False,          # Does player forgive Garrett?
    
    # Chapter 5: Family mysteries
    "iris_family_revealed": False,      # Does Victor reveal Iris's heritage?
    "victor_celeste_aria_present": False, # Are all three in party?
    "cole_senna_reunited": False,       # Have siblings been reunited?
}

# Conditional cutscene triggers
def should_play_iris_family_cutscene():
    return (
        STORY_FLAGS["iris_family_revealed"] and
        STORY_FLAGS["victor_present"] and
        chapter == 5
    )
```

---

## Part 6: Advanced Features

### Branching Dialogue

```python
DialogueLine(
    speaker="Celeste",
    character_id=8,
    text="Will you forgive me for what happened in Darkwood?",
    portrait_type="half",
    emotion="remorseful",
    actions=[
        lambda: show_dialogue_choice([
            ("I forgive you", "ch5_celeste_forgiven"),
            ("I cannot", "ch5_celeste_rejected"),
        ])
    ]
)
```

### Dynamic Dialogue

```python
# Dialogue changes based on story state
if STORY_FLAGS["cole_senna_reunited"]:
    text = "Brother and sister stand together at last."
else:
    text = "Cole looks for his sister in the crowd."
```

### Sound Effects & Music

```python
DialogueLine(
    speaker="Elena",
    text="Draw your weapons!",
    sound_effect="battle_cry",  # Plays SFX
    portrait_type="half",
    emotion="determined",
)

# Music persists across scene
CutsceneScene(
    scene_type=CutsceneType.STORY,
    music="epic_finale",         # Plays throughout scene
    duration_ms=4000,
)
```

### Callbacks & Actions

```python
def on_revelation(character_id: int):
    """Called when family secret is revealed"""
    character = get_character(character_id)
    character.secret_revealed = True
    message_log.add(f"{character.name}'s secret is revealed!")

DialogueLine(
    speaker="Victor",
    text="Iris... you're the King's daughter.",
    actions=[
        lambda: on_revelation(11),  # Iris's UID
        lambda: play_sound_effect("dramatic_chord"),
    ]
)
```

---

## Part 7: Example: Complete Chapter 5 Story Thread

### Setup

```python
# In cutscene_system.py
CHAPTER_5_IRIS_REVELATION = Cutscene(
    id="ch5_iris_family_reveal",
    title="The Hidden Daughter",
    scenes=[
        CutsceneScene(
            scene_type=CutsceneType.DIALOGUE,
            background="royal_throne_room",
            music="revelation_theme",
            dialogue=[
                DialogueLine(
                    speaker="Victor",
                    character_id=23,
                    text="There is something you must know, Iris.",
                    portrait_type="half",
                    emotion="serious",
                    portrait_position=(100, 200),
                ),
                DialogueLine(
                    speaker="Iris",
                    character_id=11,
                    text="What is it, Victor?",
                    portrait_type="half",
                    emotion="curious",
                    portrait_position=(400, 200),
                ),
                DialogueLine(
                    speaker="Victor",
                    character_id=23,
                    text="Your father... he was King Edmund.",
                    portrait_type="half",
                    emotion="determined",
                    actions=[
                        lambda: on_iris_revelation(),
                        lambda: play_sound("dramatic_chord"),
                    ]
                ),
                DialogueLine(
                    speaker="Iris",
                    character_id=11,
                    text="What?! But how...?",
                    portrait_type="half",
                    emotion="shocked",
                    pause_ms=1000,
                ),
                DialogueLine(
                    speaker="NARRATOR",
                    text="Iris's world shatters as the truth comes to light.",
                    pause_ms=2000,
                ),
            ],
        ),
    ],
    skippable=False,
    once_per_playthrough=True,
)
```

### Story Integration

```python
# In story.py
CHAPTER_5_STORY = {
    "title": "The Final Battle",
    "beats": [
        {
            "name": "The Hidden Daughter",
            "cutscene": "ch5_iris_family_reveal",
            "triggers": ["iris_recruited", "victor_recruited", "chapter_5_reached"],
            "optional": False,
            "dependencies": ["victor_alive", "iris_alive"],
        },
        {
            "name": "Cole and Senna's Reunion",
            "cutscene": "ch5_cole_senna_reunion",
            "triggers": "both_siblings_recruited",
            "optional": True,
        },
    ],
}
```

### Trigger Implementation

```python
# In game_loop.py or tactics_mode.py
def on_chapter_5_start():
    """Execute Chapter 5 opening sequence"""
    
    # Check prerequisites
    if (iris_recruited and victor_recruited and 
        not story_flags["iris_family_revealed"]):
        
        # Play cutscene
        cutscene_player.play_cutscene("ch5_iris_family_reveal")
        
        # Update state
        story_flags["iris_family_revealed"] = True
        iris.secret_revealed = True
```

---

## Part 8: Cutscene Checklist for Contributors

### Before Creating a Cutscene

- [ ] Define what story beat this cutscene represents
- [ ] Check if character should be recruited first
- [ ] Determine when it plays (after which map/event)
- [ ] List all characters present in the scene
- [ ] Check family relationships affected
- [ ] Plan dialogue length (aim for 30 seconds - 2 minutes)
- [ ] Choose background and music
- [ ] Test with portraits (if pygame available)
- [ ] Verify skip/retry flow

### After Creating a Cutscene

- [ ] Register in CUTSCENES dict in cutscene_system.py
- [ ] Add trigger to story.py chapter beats
- [ ] Add trigger logic to game_loop.py
- [ ] Test that cutscene plays at right time
- [ ] Test that story flags update correctly
- [ ] Test skip functionality
- [ ] Verify character portraits display correctly
- [ ] Test with and without pygame installed
- [ ] Document the cutscene trigger conditions

---

## Summary

The cutscene system provides:
- **Data Structures:** Cutscene, CutsceneScene, DialogueLine for story data
- **Playback:** CutscenePlayer handles rendering and user interaction
- **Integration:** Story beats in story.py define when cutscenes play
- **Triggers:** Multiple trigger types (chapter start, recruitment, plot, etc.)
- **Flexibility:** Conditional cutscenes, branching dialogue, sound effects, callbacks

To add a new cutscene:
1. Define it in cutscene_system.py
2. Register trigger in story.py
3. Implement trigger logic in game_loop.py
4. Test playback and state updates

---

Last updated: July 20, 2026
