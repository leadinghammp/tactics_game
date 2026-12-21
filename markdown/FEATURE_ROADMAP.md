# Essential Features Roadmap - Tactics: Fire & Wind

## Overview
Current completion: 95% (systems complete, content + polish needed)
Missing: Content authoring, visual assets, playtesting, balance tuning

This document identifies essential features still needed for a complete, shippable game.

---

## TIER 1: CRITICAL - Game is Not Playable Without These

### 1. **Chapter 4-5 Maps & Objectives** (HOURS: 20)
**Status**: Not started  
**Why Critical**: Game ends at Chapter 3 currently  
**What's Needed**:
- 2 additional chapter maps with escalating difficulty
- Boss encounter designs
- Story beats for conclusion
- Reinforcement wave patterns
- Victory/defeat condition clarity

**Dependencies**: Maps.py framework complete, just needs content  
**Deliverable**: 2 fully-designed chapters ready for testing

---

### 2. **Full Dialogue Script** (HOURS: 40)
**Status**: Framework only (story.py has structure, no actual dialogue)  
**Why Critical**: NPCs feel empty, no character development  
**What's Needed**:
- 50+ support conversations (rank 1-5 for key pairs)
- Pre-battle dialogue for key encounters
- Post-battle reactions
- Cutscene full scripts (not just outline)
- NPC barks during battle

**Key Conversations to Write**:
- Elena & Marcus (4 ranks - growing respect → romance option)
- Aria & Theron (3 ranks - bond over shared outsider status)
- Lyra & Sylvie (3 ranks - faith exploration)
- Kael & Marcus (tension, redemption arc)
- Vera & Garrett (former enemies to allies)

**Dependencies**: story.py framework complete  
**Deliverable**: 2,000+ lines of actual dialogue

---

### 3. **Playable Enemy Rosters** (HOURS: 15)
**Status**: Maps have placeholder enemy names  
**Why Critical**: Can't test combat without actual enemy definitions  
**What's Needed**:
- Enemy unit definitions (brigands, knights, mages, etc.)
- Enemy levels and stat distributions
- Enemy equipment (weapons, armor)
- Enemy AI personality assignments
- Enemy group compositions per chapter

**Example Enemy Types**:
- Brigands (weak, aggressive)
- Knights (strong, defensive)
- Mages (ranged magic)
- Clerics (healing enemies)
- Boss units (unique, powerful)

**Dependencies**: enemy_ai.py, units.py framework complete  
**Deliverable**: Enemy database with 20+ unit types

---

### 4. **Starting Inventory & Equipment** (HOURS: 8)
**Status**: Framework exists, no actual data  
**Why Critical**: Units can't equip weapons/armor  
**What's Needed**:
- Starting equipment for each playable character (Chapter 1)
- Equipment progression per chapter
- Shop inventory per chapter
- Item placement on maps (loot from defeating enemies)
- Equipment recommendations by class

**Dependencies**: items.py complete  
**Deliverable**: Equipment tables for all chapters

---

## TIER 2: IMPORTANT - Game Feels Incomplete Without These

### 5. **Unit Animations** (HOURS: 60)
**Status**: Framework exists (ui_combat_animator.py), no actual animations  
**Why Important**: Combat feels static and lifeless  
**What's Needed**:
- Unit movement animation (walk to destination)
- Attack animation (swing sword/cast spell)
- Hit reaction (enemy recoils when damaged)
- Death animation (unit falls or fades)
- Skill animation (special move visual effects)
- Combat text (damage numbers float up)

**Technical Requirements**:
- Sprite sheets for each unit (or procedural generation)
- Animation frame timing
- Particle effects for magic
- Screen shake for impacts

**Dependencies**: ui_combat_animator.py structure, sprite assets needed  
**Deliverable**: Smooth, responsive combat animations

---

### 6. **Visual Assets** (HOURS: 100+)
**Status**: Placeholder paths only  
**Why Important**: Game is unplayable without visuals  
**What's Needed**:
- Character portraits (15 characters × 3 sizes × 10 emotions = 450 images)
- Map tilesets (grass, forest, water, mountain, village, fort, etc.)
- Unit sprites (15 characters × 4 directions × 3-5 animation frames)
- UI backgrounds and panels
- Terrain overlays (defense bonus indicators)
- Status effect indicators (poison, freeze, etc.)

**Alternative**: Procedural/placeholder generation to test gameplay  
**Dependencies**: character_portrait.py, map_engine.py integration  
**Deliverable**: Complete visual pass or placeholder system

---

### 7. **Sound Design** (HOURS: 40)
**Status**: Framework exists (ui_sfx.py), no actual audio  
**Why Important**: Audio makes combat feel impactful  
**What's Needed**:
- Sound effects:
  - Sword/weapon hit (different for each type)
  - Magic spell (fire, wind, water, heal)
  - Button UI clicks
  - Level up chime
  - Victory fanfare
- Background music:
  - Title theme
  - Chapter themes (3+ variations)
  - Boss battle theme
  - Victory music
  - Defeat music

**Technical**: 
- Audio library (FMOD or simple pygame mixer)
- Volume controls
- Audio channel management

**Dependencies**: ui_sfx.py framework complete  
**Deliverable**: Complete audio library or placeholder audio

---

### 8. **Save File Compatibility** (HOURS: 10)
**Status**: Framework complete, needs testing  
**Why Important**: Players will lose progress if saves corrupt  
**What's Needed**:
- Test save/load cycle for all game states
- Version migration testing (v1 → v2)
- Save file corruption detection
- Save file validation (check data integrity)
- Auto-save on chapter completion
- Multiple save slot confirmation (don't overwrite)

**Dependencies**: save_state.py complete  
**Deliverable**: Robust save system with error handling

---

## TIER 3: DESIRABLE - Game is Better With These

### 9. **Procedural Map Variation** (HOURS: 25)
**Status**: Not started  
**Why Desirable**: Increases replayability  
**What's Needed**:
- Random enemy placement within zones
- Random reinforcement timing
- Randomized shop inventory
- Random weather effects
- Optional roguelike endless mode

**Dependencies**: map_engine.py, enemy_ai.py  
**Deliverable**: Procedural chapter generation system

---

### 10. **Unit Customization UI** (HOURS: 20)
**Status**: Logic exists, no UI  
**Why Desirable**: Players want to optimize units  
**What's Needed**:
- Stat distribution UI (where to add bonus points)
- Skill loadout UI (choose which 5 skills to equip)
- Equipment screen (preview armor/weapon effects)
- Class change menu (respec system)
- Growth prediction (show what stats will be at next level)

**Dependencies**: ui_panel.py, units.py  
**Deliverable**: Complete customization interface

---

### 11. **Achievements/Challenges** (HOURS: 15)
**Status**: Not started  
**Why Desirable**: Gives replayability goals  
**What's Needed**:
- Chapter challenges ("Beat chapter in 10 turns")
- Character challenges ("Level up unit to 20")
- Gameplay challenges ("Don't use healer")
- Difficulty challenges ("Beat game on Lunatic")
- Unlock rewards (alternate dialogue, bonus missions)

**Dependencies**: Straightforward to add to existing system  
**Deliverable**: Challenge system with 20+ challenges

---

### 12. **Tutorial/Learning Curve** (HOURS: 30)
**Status**: Not started  
**Why Desirable**: New players get lost without guidance  
**What's Needed**:
- Interactive tutorials (first 2 chapters)
- UI tooltips (explain every mechanic)
- Glossary (define tactics terms)
- Difficulty tips ("This difficulty features X")
- Strategy guide (basic tactics advice)

**Dependencies**: ui_panel.py, tutoria framework  
**Deliverable**: Progressive learning system

---

### 13. **Accessibility Features** (HOURS: 20)
**Status**: Not started  
**Why Desirable**: Includes more players  
**What's Needed**:
- Colorblind mode (different terrain colors)
- Text size adjustment
- Font selection (dyslexia-friendly option)
- Difficulty customization (mix and match modes)
- Auto-pause between turns
- Controller support (in addition to keyboard/mouse)

**Dependencies**: UI framework, input system  
**Deliverable**: Accessible experience for all players

---

## TIER 4: POLISH - Quality of Life

### 14. **Unit Tests** (HOURS: 40)
**Status**: 0% coverage  
**Why Important**: Prevents bugs in future changes  
**What's Needed**:
- Combat calculation tests
- Pathfinding tests
- Save/load tests
- AI decision tests
- Skill fusion tests

**Target**: 50%+ code coverage  
**Deliverable**: Test suite with basic coverage

---

### 15. **Performance Optimization** (HOURS: 15)
**Status**: Not profiled yet  
**Why Important**: Game should run smoothly on older systems  
**What's Needed**:
- Profile code for bottlenecks
- Optimize pathfinding (cache paths)
- Optimize rendering (batch sprites)
- Optimize AI (update less frequently)
- Memory profiling (no leaks)

**Target**: 60 FPS on mid-range hardware  
**Deliverable**: Optimized game that maintains 60 FPS

---

### 16. **Balance Tuning** (HOURS: 30)
**Status**: Not done (systems allow it, no data)  
**Why Important**: Game should be fair and challenging  
**What's Needed**:
- Damage curve tuning (not too weak/strong)
- Experience requirements (not grinding too much)
- Enemy scaling (each difficulty feels different)
- Skill balancing (no overpowered skills)
- Resource balance (healing amounts, item costs)

**Process**:
- Playtest each chapter
- Record win/loss rates
- Adjust difficulty accordingly
- Iterate until balanced

**Deliverable**: Tuned game with smooth difficulty curve

---

### 17. **Localization Framework** (HOURS: 20)
**Status**: All text hardcoded  
**Why Important**: Enables translation to other languages  
**What's Needed**:
- Extract all text to translation file
- Support multiple languages
- Language selection in settings
- Font support for non-English characters
- Date/number formatting per locale

**Deliverable**: Translatable game with English + 1 other language

---

## Implementation Priority Matrix

| Feature | Critical | Important | Desirable | Hours | Blocker |
|---------|----------|-----------|-----------|-------|---------|
| **Ch 4-5 Maps** | ✅ | | | 20 | Game ends early |
| **Full Dialogue** | ✅ | | | 40 | Story incomplete |
| **Enemy Rosters** | ✅ | | | 15 | Can't test combat |
| **Starting Equip** | ✅ | | | 8 | Units can't equip |
| **Unit Animations** | | ✅ | | 60 | Combat feels dead |
| **Visual Assets** | | ✅ | | 100+ | Game invisible |
| **Sound Design** | | ✅ | | 40 | No audio feedback |
| **Save Compat** | | ✅ | | 10 | Saves corrupt |
| **Proc. Maps** | | | ✅ | 25 | Replayability |
| **Customization UI** | | | ✅ | 20 | Optimization |
| **Achievements** | | | ✅ | 15 | Engagement |
| **Tutorial** | | | ✅ | 30 | Learning curve |
| **Accessibility** | | | ✅ | 20 | Inclusion |
| **Unit Tests** | | | ✅ | 40 | Stability |
| **Optimization** | | | ✅ | 15 | Performance |
| **Balance Tuning** | | ✅ | | 30 | Fairness |
| **Localization** | | | ✅ | 20 | Translation |

---

## Recommended Development Order

### **Minimum Viable Product (2-3 weeks):**
1. Chapter 4-5 maps (20 hrs)
2. Dialogue script (40 hrs)
3. Enemy rosters (15 hrs)
4. Equipment tables (8 hrs)
5. Balance tuning (30 hrs)
6. Save system testing (10 hrs)

**Total: 123 hours (~3 weeks for 1 person)**

Result: Playable, complete game

---

### **Complete Product (4-6 weeks):**
Add to MVP:
1. Unit animations (60 hrs)
2. Visual assets or procedural generation (50 hrs)
3. Sound design (40 hrs)
4. Tutorial (30 hrs)
5. Unit tests (40 hrs)

**Total: 220 hours additional (~5 weeks)**

Result: Polished, shippable game

---

### **Enhanced Product (8-10 weeks):**
Add to Complete:
1. Accessibility (20 hrs)
2. Procedural maps (25 hrs)
3. Customization UI (20 hrs)
4. Achievements (15 hrs)
5. Optimization (15 hrs)
6. Localization (20 hrs)
7. Polish & bug fixes (50 hrs)

**Total: 165 hours additional (~4 weeks)**

Result: Feature-rich, accessible game

---

## Known Issues to Address

### **Gameplay Balance**
- [ ] Skill damage curves not tested (might be too weak/strong)
- [ ] Enemy AI aggression might need tuning per difficulty
- [ ] Resource scarcity might be too generous/stingy
- [ ] Support bonuses might be too powerful

### **Technical Debt**
- [ ] No error handling for missing sprites/sounds
- [ ] AI pathfinding not optimized (can be slow)
- [ ] Combat calculations could be clearer
- [ ] Save format could be compressed

### **Content Gaps**
- [ ] Boss encounters not specially designed
- [ ] Late-game difficulty not verified
- [ ] Skill fusion recipes not balanced
- [ ] Character motivations need deepening

---

## Success Metrics

**A successful launch requires:**
- ✅ All 5 chapters playable from start to finish
- ✅ All dialogue written and integrated
- ✅ Combat feels fair and challenging
- ✅ No game-breaking bugs
- ✅ Runs at 60 FPS on target hardware
- ✅ Players can complete game in 15-20 hours
- ✅ At least one playthrough without excessive frustration

**A great game additionally requires:**
- ✅ Multiple difficulty modes feel distinct
- ✅ Character relationships feel meaningful
- ✅ Tactics feel rewarding (outsmarting enemies)
- ✅ Replayability (different team compositions work)
- ✅ Story compels replay (want to see different supports)
- ✅ Achievements give goals beyond story

---

## Timeline Estimate

| Phase | Duration | Team Size | Deliverable |
|-------|----------|-----------|-------------|
| **MVP** | 2-3 weeks | 1-2 people | Playable game |
| **Complete** | 4-6 weeks | 2-3 people | Shippable game |
| **Enhanced** | 8-10 weeks | 3-4 people | Feature-complete game |

**Total development time from current state: 8-10 weeks for small team**

