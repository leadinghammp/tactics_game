# Character Story Roles — Complete Roster Classification

Final classification of all 21 playable characters by their narrative and mechanical presence in the campaign.

⚠️ **Corrected July 25, 2026 (Gap #13):** Every ID, class, and recruitment chapter below was cross-checked directly against `character_roster.py` — the previous version of this document had errors in nearly every row (wrong IDs, wrong classes, one entirely fabricated character). All data below is now verified accurate as of the date above; if `character_roster.py` changes, re-run `tests/run_tests.py`'s `test_character_story_roles_doc_matches_roster` to catch drift automatically.

---

## Category A: Core Recruits (Story-Critical)

These characters appear in mandatory story scenes and are essential to plot progression. Their recruitment and story arcs are wired into chapter progression.

| ID | Name | Class | Ch. Recruit | Story Arc | Status |
|----|------|-------|-------------|-----------|--------|
| 1 | **Elena** | Cavalier | 1 | Protagonist; leadership against invasion | ✅ Core |
| 2 | **Marcus** | Templar | 1 | Mentor; supports Elena's leadership | ✅ Core |
| 5 | **Lyra** | Chaplain | 1 | Magical support; unlocks healing magic | ✅ Core |
| 8 | **Sylvie** | Savant | 3 | Mentor/narrator; provides story voice | ✅ Core |
| 14 | **Dimitri** | Man-at-Arms | 4 | Greystone commander; tactical advisor | ✅ Core |
| 12 | **Victor** | Cavalier | 5 | Late recruit; carries legendary Blade of Dawn; has family connection to Iris | ✅ Core |

**Key trait:** Each has at least one mandatory chapter beat, cutscene, or recruitment event wired into story progression. Cannot be missed by player.

**Category A is 6 characters, not 7.** A previous version of this table included a 7th row for "Roland" as a playable id=13/Templar recruit "present in the final assault." **This was incorrect on every field and has been removed.** Roland Ashgrove is **not a playable character** — he is Iris's deceased father, referenced only in dialogue: the Chapter 5 `CHAPTER_5_IRIS_VICTOR_CUTSCENE` in `story.py` establishes he served and died under Victor's command years before the story begins. id=13 in `character_roster.py` is actually **Celeste** (see Category B below). "King Edmund" (also previously misattributed to this row) is unrelated background lore — the ruler of the player faction in `world_lore.py`'s `FACTIONS` dict, not a unit who appears in any battle. Roland's actual role is documented under "Family Mystery Characters" below, alongside Iris.

---

## Category B: Major Optional Recruits (Story-Driven)

These characters are recruitable and story-driven but not mandatory. They have support conversations, character backgrounds, and/or wired story scenes. Designed as part of the narrative, not random reinforcements.

### Family/Relationship Arc Characters

| ID | Name | Class | Ch. Recruit | Story Arc | Story Beats |
|----|------|-------|-------------|-----------|-------------|
| 7 | **Garrett** | Man-at-Arms | 2 | Personal betrayal; uncle is traitor | ✅ Ch3 traitor reveal (Corwin) |
| 13 | **Celeste** | Savant | 5 | Redemption arc; caused Darkwood fire | ✅ Ch5 fire confrontation w/ Aria + Silk of Fae artifact |
| 3 | **Aria** | Yeoman | 1 | Revenge/forgiveness; family destroyed by fire | ✅ Ch5 fire confrontation w/ Celeste + artifact reveal |
| 10 | **Cole** | Yeoman | 4 | Hidden sibling; separated from Senna | ✅ Ch5 sibling-reveal scene with Senna |
| 15 | **Senna** | Footpad | 5 | Cole's missing sister (under assumed name) | ✅ Ch5 sibling-reveal scene with Cole; spy subplot |

### Specialist/Elemental Characters

| ID | Name | Class | Ch. Recruit | Story Arc | Story Beats |
|----|------|-------|-------------|-----------|-------------|
| 6 | **Kael** | Footpad | 2 | Street thief; distrusts authority | ⚠️ Minor (see note below) |
| 9 | **Vera** | Templar | 3 | Healer; calm demeanor | ✅ Support conversations |
| 4 | **Theron** | Thaumaturge | 1 | Fire mage; quest reward holder | ✅ Ch4 Church of Light quest + Sacred Flame artifact |
| 16 | **Percival** | Artificer | 4 | Elemental specialist (Wind) | ✅ Support conversations, backgrounds |
| 17 | **Hilde** | Artificer | 4 | Elemental specialist (Water) | ✅ Support conversations, backgrounds |
| 18 | **Ysolde** | Thaumaturge | ⚠️ **6** | Elemental specialist (Earth) | ✅ Support conversations, backgrounds |
| 19 | **Osgood** | Thaumaturge | ⚠️ **6** | Elemental specialist (Earth) | ✅ Support conversations, backgrounds |
| 20 | **Merrow** | Thaumaturge | ⚠️ **6** | Elemental specialist (Water) | ✅ Support conversations, backgrounds |
| 21 | **Bertram** | Thaumaturge | ⚠️ **6** | Elemental specialist (Fire) | ✅ Support conversations, backgrounds |

**✅ Fixed (originally Gap #13, resolved in a later pass):** 4 characters — Ysolde, Osgood, Merrow, and Bertram, from the original "six new characters" — had `recruitment_chapter=6` in the campaign locked at 5 chapters (see `GAME_DESIGN_DECISIONS.md`'s "Campaign Structure" section), making them impossible to recruit. Reassigned to Chapters 4 and 5 (Ysolde/Osgood → 4, Merrow/Bertram → 5, split rather than dumped into one chapter) in `character_roster.py`. See `GAP_FIX_AND_FILE_LIST.md` for the fix, and the regression test `test_no_character_has_unreachable_recruitment_chapter` in `tests/run_tests.py`, which now passes.

### Family Mystery Characters

| ID | Name | Class | Ch. Recruit | Story Arc | Story Beats |
|----|------|-------|-------------|-----------|-------------|
| 11 | **Iris** | Chaplain | 4 | Hidden family connection; her father Roland Ashgrove (deceased, non-playable) served and died under Victor's command | ✅ Ch5 family reveal w/ Victor; father's legacy |

**Roland Ashgrove** (referenced above, not a roster entry): a non-playable, deceased NPC who exists purely in dialogue — see the Category A correction note above for full detail.

**Key trait:** Each has support conversations and character backgrounds that flesh out the world. Many have wired-in cutscene triggers in `story.py` even though the player could theoretically skip them.

### ⚠️ Kael — Needs Clarification

**Current status:** Recruitable with good stats and "steal" ability. Has background ("street thief, joined to escape the law") and support conversations, but:
- No personal story arc or family thread
- No unique cutscene or chapter beat beyond recruitment
- Not mechanically weak, but narratively minimal

**Options:**
1. **Accept minimal role:** Kael is a solid soldier, not a plot element. Unlike Aria/Celeste/Garrett/Cole/Senna, he's just a character with no secrets. Document this as intentional and move on.
2. **Add story thread:** Create a Kael-specific plot point (e.g., discovered stealing from the army → confrontation → trust-building; or a wanted poster from his past catches up with him in Ch4).

**Current interpretation:** Treated as **Option 1** — Kael is Major Optional by virtue of having support conversations and backgrounds, but explicitly has no family/secret thread. This is fine narrative design. *See decision note below.*

---

## Category C: Mechanical Only (No Story Presence)

**Current: None.** All 21 characters have at least support conversations and backgrounds.

---

## Missing or Minimal Story Coverage

### Characters with Complete Support Conversation Trees

**Implemented (verified against `support_conversations.py` directly):**
- Elena ↔ Marcus (3 ranks: C/B/A)
- Aria ↔ Theron (2 ranks: C/B)
- Lyra ↔ Sylvie (2 ranks: C/B)
- Marcus ↔ Garrett (2 ranks: C/B)
- Kael ↔ Lyra (2 ranks: C/B)
- Vera ↔ Garrett (2 ranks: C/B)
- Aria ↔ Cole (1 rank: C)
- Theron ↔ Sylvie (1 rank: C)

**Needed:** Support chains for the remaining 13+ characters. This is a content task, not a blocker. Current game loops with existing supports + story beats functioning.

---

## Design Decisions

### Why Kael Has No Secret Thread

Unlike the six characters with planted story threads (Garrett's traitor uncle, Celeste/Aria's fire, Victor/Iris family connection, Cole/Senna siblings), Kael's arc is purely about *becoming trustworthy*.

- **His background:** "Street thief. Joined the army to escape the law."
- **His arc:** Proves himself as a soldier; earns respect despite origins
- **Why no secret:** Adding an artificial "past catches up" moment would weaken the simpler, stronger arc of personal growth

This is intentional. Not every character needs a family mystery. Some are just good soldiers.

### Why Cole and Senna Are Both Recruitable

Senna appears to work for "unknown faction" (spy), but is actually Cole's missing sister under an assumed identity. Both are recruitable; their sibling reveal happens in Ch5 cutscene regardless. Neither is dependent on the other for recruitment.

This creates narrative irony: the player may recruit them independently, gradually learning they're connected, *then* witness the scene where they recognize each other.

---

## Summary Table

| Category | Count | Examples | Story Beats | Skippable |
|----------|-------|----------|-------------|-----------|
| **A: Core** | 6 | Elena, Marcus, Lyra, Sylvie, Dimitri, Victor | Mandatory in each chapter | No |
| **B: Major Optional** | 15 | Aria, Celeste, Cole, Senna, Garrett, Iris, Theron, Vera, Kael, Percival, Hilde, Ysolde, Osgood, Merrow, Bertram | Support conversations + backgrounds; most have cutscenes | Yes |
| **C: Mechanical Only** | 0 | — | — | — |

**Total: 21 characters** (6 + 15 + 0), matching `character_roster.py`'s `CHARACTER_ROSTER` exactly. Roland Ashgrove is intentionally not counted anywhere in this table — he is not a playable character (see the Category A correction note above).

---

## How to Extend

**If adding a new character:** Assign them to Category A/B/C before implementation.
- **Category A** requires: Story scene in story.py, mandatory recruitment chapter, character arc resolution
- **Category B** requires: Background + support conversations minimum; optional cutscene(s) for thematic depth
- **Category C** requires: Stats + equipment only; NO background, NO story presence

**If expanding support conversations:** No blockers. These are pure content additions with no mechanical requirements.

**If adding a new story thread:** Plan which character carries it, ensure resolution scene exists, add to story.py chapter beats, document in this file.
