# Story ↔ Mechanics Coherence Audit

Audited `story.py`, `level_scaling.py`, and cross-referenced against every other corrected file (`character_roster.py`, `skills.py`, `items.py`, `elements.py`, `weapons.py`) and the family-tree/class-design documents. Fixes are applied directly to `story.py` and `level_scaling.py` in this delivery.

---

## 1. BUG (not a coherence issue — code would have crashed)

**`LYRA_SYLVIE_RANK_1`** was constructed with the keyword `character_id_1=5` instead of `character_1_id=5`. That doesn't match a single field on the `SupportConversation` dataclass — it would raise `TypeError: unexpected keyword argument` the instant this file was imported and the object was actually constructed with strict validation, or silently fail to populate the right field otherwise. Fixed.

---

## 2. MECHANICS GAPS BETWEEN BOSSES AND THE REST OF THE GAME

`level_scaling.py`'s `BossDefinition` had no `weapon_type` or `element` field at all — bosses had a flavor-text `special_weapon` string ("Steel Lance," "Obsidian Blade") with zero structured tie to the melee pentagon or elemental chart that playable units now use. This meant a boss fight literally couldn't be typed for damage calculation the way a player unit fight could. Added both fields, populated for all five bosses.

`base_class` on every boss was still the pre-rename string (`"knight"`, `"swordmaster"`, `"paladin"`, `"mage"`) — never migrated when the class-name rename happened. Fixed with the same `class_required_legacy`-style pattern used everywhere else (`base_class_legacy` preserves the old string).

---

## 3. A REAL STORY/MECHANICS MISMATCH: RENNER'S WEAPON

**Captain Renner** (Chapter 1 boss, `base_class="knight"` → Man-at-Arms) was equipped with `special_weapon="Steel Lance"`. Man-at-Arms is an Axe class in the finalized design — a Knight-class boss wielding a Lance doesn't match his own class's weapon type. Changed his weapon to **"Steel Axe"** rather than changing his class, since "Man-at-Arms" fits an early garrison captain better than reclassifying him as a Templar just to justify a Lance.

---

## 4. CONFIRMED COHERENT — FLAGGED SO THEY DON'T GET "FIXED" BY ACCIDENT LATER

These looked like they might be issues at first glance but hold up under scrutiny, and were left alone or made explicit rather than altered:

- **Dark Mage Corvus's `special_ability="dark_bolt"`** already matched the exact skill_id of the Dark Bolt skill added to `skills.py` in the previous pass — this boss was always designed to use a skill that, until now, didn't actually exist as real data. Tagging him `element=Element.DARK` completes something the original file was already reaching for.
- **Commander Grey's "Blessed Lance" + `holy_protection`** despite being introduced as "(Traitor)" reads, at first, like a mismatch — a holy weapon on an enemy of the light-aligned kingdom. It isn't: Grey is Aethren nobility who betrayed to the Dark Imperium (Chapter 3, "Betrayal"), so a fallen Templar who still carries his order's blessed weapon is a *good* detail, not an error. Tagged `element=Element.LIGHT` explicitly rather than removed, and it lines up naturally with the "Black Rider" fallen-Templar promotion path from the class hierarchy — worth using as an explicit callback if Grey ever gets more scenes.
- **Warlord Thorne (Sword/Cavalier)** fits the family-tree detail that he's Dimitri's estranged former battle-brother — two swordsmen who used to fight on the same side.
- **Emperor Malachar staying a sword-wielding Cavalier rather than being reclassified as a mage.** He leads a dark-magic empire (the Imperium Doctrine, per `world_lore.py`) but his signature weapon was a physical blade with no elemental tie at all — the fix here wasn't to turn him into a Warlock, since final bosses in this genre are frequently warrior-emperors rather than casters, and doing so would step on Dark Mage Corvus's niche. Instead, `Element.DARK` was added to the Obsidian Blade itself — a legendary sword infused with the empire's power. Smaller fix, same payoff.
- **`family={}` on every `CharacterBackground`** in `story.py` — not a bug. None of the 21 roster characters are blood-related to each other by design (see the family-tree document — the interesting connections are all NPC-mediated). The two real roster-to-roster narrative links (Iris↔Victor, Aria↔Celeste) already live in `character_roster.py`'s `family_relationships`, which is the field mechanical unlocks would actually query — duplicating them into `story.py`'s `family` dict too would just be two sources of truth for the same fact.

---

## 5. FLAGGED, NOT CHANGED — JUDGMENT CALLS

- **Elena's `potential_romance=[2, 4, 12]`** includes both Marcus and Victor — two mentor-archetype characters, both notably older than her (Marcus: 15-year veteran who mentors her; Victor: "legendary warrior from past," explicitly a mentor figure to Marcus himself). Alongside Theron (a peer), this gives Elena two mentor-dynamic romance options and one peer option. That's either a deliberate "found family becomes something more" design choice or an oversight — it's not something I changed unilaterally since it's a relationship-content decision, but it's worth a second look given it appears twice with two different characters rather than once.
- **The chapter-count mismatch** flagged in the very first story analysis (this project's actual data caps at 5 chapters in `world_lore.py`/`level_scaling.py`, while `STORY_REVISION_NOTES.md` references a `story_sequences_expanded.py` going up to Chapter 8) is still unresolved — that file was never part of any upload, so there's nothing to reconcile it against directly. Still worth resolving before more chapter-specific content gets built on top of either assumption.

---

## 6. FILES UPDATED IN THIS DELIVERY

| File | Changes |
|---|---|
| `story.py` | Fixed the `character_id_1` keyword bug; header updated to document the deliberate empty `family` dicts |
| `level_scaling.py` | Added `weapon_type`/`element`/`base_class_legacy` to `BossDefinition`; migrated all 5 bosses' `base_class`; fixed Renner's weapon mismatch; tagged Grey (Light) and Corvus/Malachar (Dark) with elements |

Both were re-verified end-to-end alongside every previously corrected file (`skills.py`, `items.py`, `character_roster.py`, `elements.py`, `weapons.py`) — full cross-import test passes, including confirming Renner is now Axe/Man-at-Arms, Malachar carries Element.DARK, and the fixed support conversation loads without error.
