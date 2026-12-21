# Base Camp — Design & Implementation Notes

## Why this exists

Three fully-built systems had no way for a player to actually use them:

| System | Backend status | Player access before this |
|---|---|---|
| Class promotion (`promotion.py`, `class_tree.py`) | Complete, correct | **None** — `apply_promotion()` was never called from anywhere |
| Equipment (`Unit.equipped`) | Works if set | **None** — nothing except spawn-time defaults ever set it |
| Support bonds (`support_conversations.py`) | Full written dialogue for every pair | **None** — nothing granted `support_points`, and nothing converted points into `support_tiers`, the field `combat.py`'s bonus lookup actually reads |

Base Camp is the hub that closes all three gaps at once, because they share
the same natural moment in play: **between missions**, looking at your
roster, deciding who to promote, what to equip, and who to check in with.

## Where it lives in the flow

```
Battle ends → Phase.VICTORY → confirm → Phase.BASE_CAMP → "leave" → next chapter
```

Previously, `Phase.VICTORY`'s confirm went straight to `start_chapter(next)`.
Base Camp is inserted between them. Nothing about chapter progression itself
changed — leaving camp (End Turn key) still calls the same `start_chapter()`.

## Screen structure (three levels)

1. **Roster** — every unit in `self.campaign_roster` (the dict that already
   persists units across chapters), listed with level and class.
   Confirm opens a unit; End Turn leaves camp.
2. **Unit** — four tabs for the selected unit, switched with Left/Right:
   - **Promote** — `base_camp.list_promotion_options()`: every reachable
     class, greyed out with the specific blocking reason (`"Requires level
     8"`, `"Requires item 'master_seal'"`) if not eligible yet. Confirm on
     an eligible option calls `base_camp.promote()`.
   - **Equip** — every inventory item with a weapon `type` (armor/
     accessories/consumables have none and are excluded — they aren't
     equippable in the `Unit.equipped` sense). Confirm swaps the active
     weapon.
   - **Bonds** — every party member this unit has a *designed* support
     with (i.e. an actual entry in `support_conversations.CONVERSATIONS`
     — not just "any other unit"), showing their current rank (C/B/A) and
     whether a new scene is available. Confirm on an available pair plays
     the next conversation.
   - **Shop** (added 2026-09-13) — `items.get_shop_inventory(chapter)`'s
     real per-chapter catalog, with prices in party gold (`TacticsGame.
     gold`, +100×chapter awarded on clearing a chapter). Confirm buys the
     item for the selected unit if affordable. See `shop.py`'s module
     docstring for why this was written fresh rather than reusing either
     of the two pre-existing, never-imported shop stubs (`rest_day.py`,
     `rest_system.py`).
3. **Dialogue** — a simple line-by-line reader for the conversation text
   itself (`SupportDialogueLine.speaker`/`.text`), confirm advances a line
   at a time, then returns to the Unit screen.

Rendering is deliberately plain text lists, matching the project's existing
minimal screens (title, difficulty-select, forecast) rather than a fully
art-directed panel — the goal here was closing the functional gap first.
Reskinning with real panel art/portraits is a natural follow-up, not a
blocker.

## The three gaps, and exactly how each is closed

### 1. Promotion
`promotion.py`'s `apply_promotion()` was correct but left two things to its
caller by design (per its own docstring: *"caller owns the actual inventory
list"*): removing the consumed promotion item, and updating
`Unit.promotion_level`/`Unit.promoted_class` (both real fields on `Unit`
that nothing wrote to). `base_camp.promote()` does both.

### 2. Equipment
Trivial once someone actually calls it: `base_camp.equip()` just validates
the target inventory slot is a weapon and sets `Unit.equipped`. The property
`Unit.weapon` (already read everywhere in `combat.py`) picks it up
immediately — no other change needed.

### 3. Bonds — the deepest gap, found while building this
This surfaced something worse than "no UI exists": **the support-bonus
pipeline itself was broken even after last session's fix.** That fix made
`resolve_combat()`/`build_forecast()` correctly *read* `Unit.support_tiers`
when populated — but nothing in the entire active codebase ever populated
`support_tiers`. `Unit.support_points` existed and was even displayed
(`character_profile_panel.py`'s Supports tab), but the only code that ever
*granted* points (`rest_day.py`'s `start_support_conversation()`) is itself
dead — never imported anywhere — and even if it were revived as-is, it uses
a 0–5 point-to-tier scale (`points // 100`, capped at 5) that doesn't match
`support_conversations.py`'s actual 3-rank system (C/B/A) that
`get_support_bonuses()` expects. Reusing it unmodified would have silently
mis-granted bonuses.

`base_camp.have_conversation()` is the real bridge: it grants points **and**
immediately writes the matching `SupportTier` into both units'
`support_tiers`, so a bond built at camp is usable in the very next battle.
A regression test (`test_base_camp_bonds_bridge_points_to_tiers`) confirms
the round trip end-to-end: trigger a conversation → tier is set → 
`combat.build_forecast()` actually changes.

## Deliberately out of scope for this pass

`rest_day.py` also defines `ShopItem`/`ForgeRecipe`/training activities —
a reasonable foundation for a later "Shop" and "Forge" tab, but not built
here; the ask was promotions, equipment, and bonds specifically, and
`rest_day.py`'s support-conversation method has the tier-scale bug
described above, so it shouldn't be revived as-is even for those other
activities without the same fix applied.

## Testing

`tactics_mode.py` is pygame-dependent and this environment has no network
access to install pygame, so the input/render wiring in `_process_base_camp_
input()`/`_draw_base_camp()` is verified by full-file AST syntax checks and
close comparison against the file's existing patterns (same caveat as the
prior difficulty-select/forecast-screen work) — not by actually running the
UI. The underlying logic in `base_camp.py` has no such limitation and is
fully covered by three new tests in `run_tests.py`:

- `test_base_camp_promotion_applies_stats_and_consumes_item`
- `test_base_camp_equip_swaps_active_weapon`
- `test_base_camp_bonds_bridge_points_to_tiers`

All 66 tests pass. Anyone with a local pygame install should smoke-test the
Victory → Base Camp → next-chapter flow before shipping.
