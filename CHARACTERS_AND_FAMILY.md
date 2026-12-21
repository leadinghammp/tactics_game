<!-- This file merges the following original documents, concatenated in full -->
<!-- so no content was lost. See MAINTENANCE_LOG.md for why. Originals are -->
<!-- preserved unmodified in archive/legacy_docs/. -->


---

## 📄 Originally: `FAMILY_RELATIONSHIPS_GUIDE.md`

# Family Relationships System — Integration Guide

Complete documentation of how family/secret-connection data is stored, validated, and extended in the tactics RPG.

---

## Overview

There are **two separate, intentionally distinct** systems that both touch "family" in this codebase. Confusing them was the root of this gap — they solve different problems and are not meant to be merged.

| System | Location | Purpose | Populated? |
|--------|----------|---------|------------|
| **Narrative family_relationships** | `character_roster.py`, `CharacterRoster.family_relationships` | Story secrets/plot threads between roster characters | ✅ Yes (4 threads) |
| **Mechanical FamilyNode** | `units_updated.py`, `Unit.family` | Structural genealogy (parents/children/spouse/siblings) for a `Unit` instance at runtime, persisted in saves | ⚠️ Present in save schema but not pre-populated from story data |

**Rule of thumb:** If you're writing a story beat, plot secret, or "character A doesn't know character B is connected to them" — use `family_relationships` in `character_roster.py`. If you're building gameplay-facing genealogy mechanics (e.g. "give a support bonus to biological siblings," or a future family-tree UI screen) — that's what `Unit.family: FamilyNode` in `units_updated.py` is for. They are not currently wired together; a `Unit` created at runtime does not automatically inherit its roster character's `family_relationships`.

---

## Part 1: The Narrative System (`character_roster.py`)

### Data Format

```python
@dataclass
class CharacterRoster:
    ...
    family_relationships: dict = field(default_factory=dict)
    # Format: {character_id: "description string"}
```

- **Key:** `int` — the roster `character_id` of the *related* character (not the owner).
- **Value:** `str` — free-text description of the connection, written from the owning character's point of view.

### Naming Convention for Description Strings

By convention (not enforced by the type system, but checked by the validator as a warning), descriptions start with one of two prefixes:

| Prefix | Meaning |
|--------|---------|
| `"unknowing_connection: ..."` | The link exists in the story but at least one side doesn't know it yet (a secret waiting for a reveal scene) |
| `"known_connection: ..."` | The link has already been revealed in-story (update the prefix once the reveal cutscene fires) |

**Example — before and after a reveal:**

```python
# Before Chapter 5's reveal cutscene:
IRIS.family_relationships = {
    12: "unknowing_connection: Victor's guilt-driven backstory involves the "
        "death of Iris's father, Roland Ashgrove — Iris does not know this yet"
}

# After the cutscene plays and sets story_flags["iris_family_revealed"] = True,
# update (in code, at runtime, or as a follow-up data patch) to:
IRIS.family_relationships = {
    12: "known_connection: Victor's guilt-driven backstory involves the "
        "death of Iris's father, Roland Ashgrove — now revealed to Iris"
}
```

This is a manual/data-level convention today; there is no automatic mutation on cutscene trigger. If you want that behavior, see "Future Work" below.

### Bidirectionality Requirement

**Every entry must have a reciprocal entry on the other character.** If Aria's dict contains `{13: "..."}` (pointing at Celeste), then Celeste's dict must contain `{3: "..."}` (pointing back at Aria).

This does **not** mean the text has to be identical on both sides — often it shouldn't be, since the two characters may know different amounts about the connection. See the Cole/Senna example below, where Senna (the one hiding) already recognizes Cole, but Cole does not yet recognize her.

```python
# Cole's side — Cole has no idea Senna is his sister:
COLE.family_relationships = {
    15: "unknowing_connection: Senna is Cole's younger sister, missing since "
        "childhood and now operating under an assumed identity — Cole does "
        "not recognize her yet",
}

# Senna's side — Senna already knows, she's just not told him yet:
SENNA.family_relationships = {
    10: "unknowing_connection: Cole is Senna's older brother — she recognizes "
        "him but has not yet revealed her identity due to her assumed cover",
}
```

Both directions exist (satisfying the bidirectionality check), but the *content* correctly reflects that this is not a symmetric secret.

### Off-Roster Relatives

Some story relatives are **not playable characters** and therefore have no `character_id` to use as a dict key. The clearest example is **Garrett's uncle Corwin**, the Chapter 3 noble traitor — he's an NPC/antagonist, not in `CHARACTER_ROSTER`.

**Convention:** Off-roster relationships are **not** represented in `family_relationships` (which is roster-to-roster only). Instead, document them in:
1. The character's `background` field (free text, already exists on `CharacterRoster`)
2. `story.py`'s chapter beat data, where the NPC and the reveal are defined

```python
GARRETT = CharacterRoster(
    ...
    background="Garrett's uncle Corwin, a trusted noble advisor, secretly "
               "sold information to the invading forces. Garrett is torn "
               "between loyalty to family and duty to the kingdom.",
    # No family_relationships entry — Corwin is not a playable character.
)
```

Do not invent a fake negative or sentinel `character_id` for off-roster NPCs; that would break `get_family_connections()` and `validate_family_relationships()`, which assume every key resolves to a real roster character.

---

## Part 2: Current Family Threads (Complete Reference)

As of this fix, all 4 known story-thread pairs have bidirectional entries:

| Characters | IDs | Status | Description Summary |
|------------|-----|--------|---------------------|
| Aria ↔ Celeste | 3 ↔ 13 | `unknowing_connection` | Celeste's magic caused the Darkwood fire that killed Aria's family; neither has confronted this yet |
| Iris ↔ Victor | 11 ↔ 12 | `unknowing_connection` | Victor's guilt ties to the death of Iris's father, Roland Ashgrove |
| Cole ↔ Senna | 10 ↔ 15 | `unknowing_connection` (asymmetric) | Siblings separated in childhood; Senna already recognizes Cole, he does not yet recognize her |
| Garrett ↔ Corwin | 7 ↔ *(off-roster)* | Documented in `background` only | Corwin is an NPC, not in `family_relationships` — see Off-Roster Relatives above |

**Note on Gap history:** Prior to this fix, only 2 of these links were populated at all (Aria→Celeste and Iris→Victor), and both were **one-directional** (Celeste and Victor's own dicts were empty). Cole/Senna had no entries despite being documented as a story thread in `CHARACTER_STORY_ROLES.md`. All three roster-representable threads are now bidirectional and consistent.

---

## Part 3: API Reference

### `get_character(character_id: int) -> Optional[CharacterRoster]`
Existing function; unchanged. Use to resolve an ID to a character.

### `get_family_connections(character_id: int) -> list[dict]`

Resolve a single character's `family_relationships` into readable records with names filled in.

```python
import character_roster as cr

connections = cr.get_family_connections(3)  # Aria
# [{'related_id': 13, 'related_name': 'Celeste',
#   'description': "unknowing_connection: Celeste's magic caused...",
#   'revealed': False}]
```

Returns `[]` if the character doesn't exist or has no relationships.

### `validate_family_relationships() -> list[str]`

Validates the **entire roster** for:
1. **Bidirectionality** — every A→B implies B→A
2. **Dangling references** — every `related_id` must exist in `CHARACTER_ROSTER`
3. **Self-references** — a character cannot list itself
4. **Naming convention** — description should start with `unknowing_connection:` or `known_connection:` (warning-level only, not a hard failure)

```python
errors = cr.validate_family_relationships()
if errors:
    for e in errors:
        print(f"⚠️  {e}")
else:
    print("✅ Family relationships are consistent")
```

Run this any time you add or modify a `family_relationships` entry.

### `get_all_family_threads() -> dict[tuple[int, int], dict]`

Get every unique bidirectional pair in the roster, deduplicated (an A↔B link appears once, not as both A→B and B→A).

```python
threads = cr.get_all_family_threads()
for (id_a, id_b), info in threads.items():
    print(f"{info['characters']}: revealed={info['revealed']}")
```

Useful for building a "family tree" debug screen, or for story/QA tooling that wants to check which secrets have and haven't been revealed yet.

---

## Part 4: Adding a New Family Thread

Follow this checklist when adding a new story-driven family connection:

1. **Decide both character IDs** — both must be real `CHARACTER_ROSTER` entries. If one side is an NPC not in the roster, use the Off-Roster convention instead (Part 1).

2. **Write both directions.** Add a `family_relationships` entry to *both* characters' `CharacterRoster(...)` definitions, each pointing at the other's ID.

3. **Use the naming convention.** Start each description with `"unknowing_connection: "` if this is a still-secret plot thread, or `"known_connection: "` if it's already public knowledge at the point the character is introduced.

4. **Consider asymmetry.** It's fine (and often more interesting) for the two sides to know different amounts. Bidirectionality means *both dicts reference each other*, not that the text must match.

5. **Validate.** Run `validate_family_relationships()` (or `python3 tests/run_tests.py`, which now includes this check) before committing.

6. **Wire the reveal scene.** If this is a secret meant to be revealed in a chapter cutscene, follow `CUTSCENE_INTEGRATION_GUIDE.md` to create the reveal scene, and update the `family_relationships` prefix to `known_connection:` as part of (or immediately after) that story beat.

### Example: Adding a New Thread

```python
# Step 1-2: Both sides, in character_roster.py

SOME_CHARACTER = CharacterRoster(
    ...
    family_relationships={
        99: "unknowing_connection: <description from this character's POV>",
    },
)

OTHER_CHARACTER = CharacterRoster(
    ...
    family_relationships={
        42: "unknowing_connection: <description from this character's POV>",
    },
)

# Step 5: Validate
# $ python3 tests/run_tests.py
# ✅ Family relationships are bidirectional
```

---

## Part 5: Relationship to the Mechanical `FamilyNode` System

`units_updated.py` defines a separate, structural dataclass:

```python
@dataclass
class FamilyNode:
    uid: int
    parent_uids: list[int] = field(default_factory=list)
    child_uids: list[int] = field(default_factory=list)
    spouse_uid: int | None = None
    siblings: list[int] = field(default_factory=list)
```

This is attached to every `Unit` instance (`Unit.family: FamilyNode`) and is fully serialized/deserialized in `save_state_updated.py` (`_unit_to_dict` / `_unit_from_dict`). It exists to support **gameplay mechanics** built on family ties — for example, a future "siblings gain bonus support points" system, or a genealogy screen showing a runtime unit's blood relations.

**As of this writing, `FamilyNode` is never pre-populated from the narrative `family_relationships` data.** A freshly created `Unit` for Cole and a freshly created `Unit` for Senna will each have an empty, default `FamilyNode(uid=0)` even though `character_roster.py` already knows they're siblings. This is not a bug to "fix" blindly — it's a deliberate boundary between story data (which lives at design-time, in `character_roster.py`) and runtime unit state (which lives in `units_updated.py`/save files). But it does mean:

- Don't assume `unit.family.siblings` reflects story relationships — it won't, unless something explicitly populates it.
- If a future feature wants mechanical siblings to match story siblings, that bridging code doesn't exist yet and would need to be written (e.g., when a `Unit` is instantiated from a `CharacterRoster` entry, walk `family_relationships` and populate `FamilyNode.siblings` for any reciprocal entries tagged with a sibling relationship).

### Future Work (Not Implemented)

If you want to bridge these two systems, the natural integration point is wherever `Unit` objects are first created from `CHARACTER_ROSTER` (character recruitment / new-game roster setup). At that point you could inspect `family_relationships` values for keywords (e.g. `"sibling"`, `"brother"`, `"sister"`) and populate `FamilyNode.siblings` accordingly. This is out of scope for this fix — flagging it here so it isn't rediscovered as a "mystery gap" later.

---

## Part 6: Testing

Two tests were added to `tests/run_tests.py` covering this system:

```python
test("Family relationships are bidirectional", test_family_relationships_bidirectional)
test("Story threads have family links", test_story_threads_have_family_links)
```

- The first calls `validate_family_relationships()` and fails on any hard error (dangling reference, self-reference, or missing reciprocal — convention warnings are non-fatal).
- The second confirms at least 3 roster-representable family threads exist (Aria/Celeste, Iris/Victor, Cole/Senna).

Run with:

```bash
python3 tests/run_tests.py
```

---

## Summary

- **Two systems, two purposes:** narrative `family_relationships` (story secrets) vs. mechanical `FamilyNode` (runtime genealogy) — don't conflate them.
- **Format:** `dict[int, str]`, keyed by related character's roster ID, valued with a description starting `unknowing_connection:` or `known_connection:`.
- **Bidirectionality is required** (both sides reference each other), but the description text can be asymmetric.
- **Off-roster NPCs** (like Corwin) go in `background`/`story.py`, not in `family_relationships`.
- **New helpers:** `get_family_connections()`, `validate_family_relationships()`, `get_all_family_threads()` in `character_roster.py`.
- **Data fix applied:** Celeste, Victor, Cole, and Senna now all have the reciprocal entries they were missing.
- **Tests added:** bidirectionality and thread-coverage checks now run as part of the standard test suite.

Last updated: July 21, 2026

---

## 📄 Originally: `SIDE_CHARACTERS_AND_FAMILY_TREE.md`

# Name Uniqueness Fix + Side Character Roster + Family Tree

---

## 1. NAME UNIQUENESS AUDIT

Checked every named boss against every named playable/recruitable character.

**One collision found:**
- Ch1 boss `"Captain Marcus of Ashford"` vs. ally `Marcus` (Paladin)

**Fix:**
- Rename Ch1 boss to **"Captain Renner of Ashford"**
- (Avoided "Ashworth," "Bramwell," "Corwin," and "Roland" as replacement names since those are now used below for Garrett's and Victor's family — see roster.)

**Everything else is already unique** — bosses (Renner, Warlord Thorne, Commander Grey, Dark Mage Corvus, Emperor Malachar), King Edmund, and all 15 playable/recruit characters (Elena, Marcus, Aria, Theron, Lyra, Kael, Garrett, Sylvie, Vera, Cole, Iris, Victor, Celeste, Dimitri, Senna) don't overlap. No further changes needed there.

**New names introduced below were also cross-checked against this full list — no collisions.**

---

## 2. DESIGN APPROACH

Every playable character already has a `secret` field in `story.py`. Most of those secrets imply an off-screen relative or connection (a dead brother, a missing sister, a traitorous uncle) that was never given a name or statted out. Rather than inventing unrelated new relatives, this roster **names the people the story already implied**, then uses a few of them to quietly connect two *different* characters' secrets — which is where the actual tension comes from.

**Deliberately NOT everyone is related.** Lyra, Kael, and Sylvie's family lines are left without blood connections to the rest of the cast (Sylvie is linked professionally, as a teacher, not by blood) — see the "Deliberately Independent" section at the end. A web where every character turns out to be someone's secret cousin would flatten the tension instead of raising it.

---

## 3. SIDE CHARACTER ROSTER (for future use)

| Name | Connection | Status | Story Hook |
|---|---|---|---|
| **Lord Aldric Rosewood** | Elena's father | Deceased (First War) | Already referenced in ELENA_MARCUS_B support conversation ("Your father was a good man... He died protecting others") — now has a name for future flashback/cutscene use |
| **Rowan Rosewood** | Elena's older brother | Deceased (before campaign start) | His death is Elena's stated `secret` motivation; currently unnamed and unseen. Usable in a Ch1 or Ch2 flashback to sharpen why *this* war, not the last one, is the one she can't lose |
| **Tomas Reyes** | Marcus's son | Deceased (soldier, killed in action years before the campaign) | Explains Marcus's hidden battle-scar pain as grief, not just old wounds. Also recontextualizes why he mentors Garrett so protectively — Garrett is roughly the age Tomas was |
| **Sir Bramwell Ashworth** | Garrett's father | Alive, serving at the northern gate | Already implied in the Ch6/Ch7 revision-note scenes ("held the northern gate with valor"); now formally named and can recur |
| **Lord Corwin Ashworth** | Garrett's uncle (Bramwell's brother) | Antagonist — secretly aiding the Dark Imperium | Fills the existing but never-cast "traitor in nobility" beat already planned for Chapter 3 ("Betrayal"). Makes Garrett's `secret` ("family has enemy sympathizers") the literal Chapter 3 twist instead of vague background flavor |
| **Emeric Vashtar** | Vera's younger brother | Alive, still serving the Dark Imperium (low-ranking officer, non-boss) | Gives Vera's defection a standing cost — she can be ordered against her own brother in a future skirmish, raising the stakes of her `potential_romance` arcs with Garrett or Dimitri |
| **Roland Ashgrove** | Victor's dead protégé (also, secretly, Iris's father) | Deceased (died under Victor's command, years before the campaign) | Delivers on Victor's `secret` ("responsible for deaths of many soldiers") with a name and a face — and quietly makes Iris the daughter of one of the men Victor got killed. Iris doesn't know yet. Strong slow-burn reveal for whenever Iris is promoted from optional recruit to featured character |
| **"Corvus"** *(already exists as Ch4 boss "Dark Mage Corvus")* | Theron's estranged older brother | Antagonist, current final-boss-adjacent fight in Ch4 | No new name needed — just a connective retcon. He left the academy for forbidden Imperium magic; this is *why* Theron's `secret` (going blind) matters more — his brother's forbidden magic and his own academy magic came from the same source, and his blindness could be framed as the price the "safe" path also extracts |
| **Sylvie** *(already exists as ally)* | Former teacher to both Theron and Corvus | Ally | No new character — just a retcon linking her existing `secret` ("knows more about the enemy than she reveals") to a name and a reason: she taught the man who became Dark Mage Corvus, and has been quietly protecting Theron from the same path ever since |
| **Wren Larkspur** | Aria's mother | Deceased (Darkwood fire, 7 years ago) | Named per the Aria/Celeste connection recommended in the prior story analysis |
| **Tamsin Larkspur** | Aria's father | Deceased (Darkwood fire, 7 years ago) | Same event as above |
| **Finn Larkspur** | Aria's younger brother | Deceased (Darkwood fire, 7 years ago) | Same event as above — having a specific younger sibling (not just "family," generically) raises the stakes of Aria ever discovering Celeste caused it |
| **Senna** *(already exists as optional recruit)* | Cole's missing sister, using an assumed name | Alive, currently working for an undefined third party (per her existing `secret`) | No new character — retcon that resolves two loose threads at once: Cole's stated motivation ("searching for his missing sister") and Senna's otherwise-unused "works for someone other than the kingdom" secret. Recommended to keep hidden until Senna is actually featured in story content, not just the roster file |
| **Princess Rosalind of Aethren** | King Edmund's daughter and heir | Alive, not yet introduced | Deliberately **not** connected to any current cast member. Reserved for post-war political material — a legitimate hereditary heir arriving after Elena has spent the whole war *becoming* a leader is a natural late-game or sequel tension without needing another secret family reveal |

---

## 4. FAMILY TREE

```
                    ┌─────────────────────┐
                    │  KING EDMUND         │  (ruler, Kingdom of Aethren)
                    │                       │
                    └──────────┬────────────┘
                               │
                    ┌──────────▼────────────┐
                    │ Princess Rosalind      │  (heir — independent thread,
                    │                        │   not connected to core cast)
                    └────────────────────────┘


   Lord Aldric Rosewood (†)              Sir Bramwell Ashworth (alive)
            │                                    │
   ┌────────┴────────┐                  ┌────────┴────────┐
   │                 │                  │                 │
Rowan Rosewood (†)  ELENA          GARRETT            Lord Corwin Ashworth
(older brother)   (protagonist)   (nephew of Corwin)   (Bramwell's brother —
                                                          secret Imperium
                                                          collaborator)


Roland Ashgrove (†) ─────────┐
 (Victor's protégé,          │
  killed under his command)  │
        │                    │
     IRIS                 VICTOR
  (daughter, does not      (guilt-driven mentor;
   yet know the link)        does not yet know
                              Iris is Roland's
                              daughter)


Tomas Reyes (†) ─── son of ─── MARCUS
 (soldier, KIA years          (hides grief as old
  before campaign)             battle-scar pain;
                                mentors Garrett as
                                a surrogate)


Wren Larkspur (†) ─┐
Tamsin Larkspur (†)─┼── parents/sibling of ── ARIA
Finn Larkspur (†) ──┘   (all killed in the
                         Darkwood fire —
                         secretly caused by)
                                                CELESTE
                                          (does not know Aria
                                           is connected to the
                                           village she destroyed)


COLE ──── searching for ────  SENNA
(believes sister missing)     (alive, living under an assumed
                                name, working for a third party —
                                neither has reconnected yet)


Emeric Vashtar (alive, Imperium officer)
        │
   younger brother of
        │
      VERA
 (defected from the Imperium;
  Emeric still serves — future
  battlefield tension if they
  ever face each other)


Warlord Thorne (Ch2 boss) ─── former battle-brother of ─── DIMITRI
 (now leads Imperium forces;                                 (mentor-archetype
  old friendship soured by                                    commander; secret
  the war)                                                     "knows enemy
                                                                 leadership
                                                                 personally")


"Dark Mage Corvus" (Ch4 boss) ─── older brother of ─── THERON
 (left the academy for                                  (hides encroaching
  forbidden Imperium magic)                              blindness; shares
        │                                                 a teacher with
        └──────────── both taught by ────────────────── SYLVIE
                                                          (withholds what she
                                                           knows about the
                                                           enemy — she trained
                                                           the man Corvus
                                                           became)
```

---

## 5. DELIBERATELY INDEPENDENT (no blood-family connections added)

To avoid the "everyone is secretly related" problem, these characters are left without new family ties:

- **Lyra** — her tension is internal (doubt in her faith), not familial; adding a relative would dilute a well-established personal arc
- **Kael** — his found-family theme (stealing for orphans still on the streets) works better as *chosen* family than blood family; naming a specific sibling would undercut the "orphan, alone" identity that defines him
- **Sylvie** — connected to Theron and Corvus *professionally* (as their shared teacher), deliberately not by blood, so she reads as an institution-level bridge between the two brothers rather than another biological relative
- **Celeste** — connected to Aria only through the Darkwood event, not by blood; her arc is about consequence and guilt, not kinship
- **Princess Rosalind** — reserved as a genuinely new thread for future content, unconnected to existing secrets, so not every future plot beat has to run through the same eleven families

---

## 6. IMPLEMENTATION NOTES

- All new names above are placeholder-safe: none collide with existing bosses, allies, locations (`world_lore.py`), or item names (`items.py`, `skills.py`).
- Recommend adding these as a new `SIDE_CHARACTERS` dict in `story.py` (or a new `family_roster.py`) with fields: `name`, `connected_to` (character_id), `relationship`, `status` ("alive"/"deceased"), `reveal_chapter` (nullable — several of these are meant to stay hidden until a specific story beat), so they're available to reference from cutscenes without being canonized as playable units yet.
- Two of these (Corvus, Warlord Thorne) are retcons onto *existing* bosses rather than new characters — no new stat blocks needed, just added `family` dict entries and a reveal line of dialogue when the party fights them.
