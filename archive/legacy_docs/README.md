# Archived docs — historical record, not instructions

Nothing here was deleted. Everything is either (a) fully merged into a
current living doc at the project root, or (b) a one-time audit/status
snapshot whose findings are now resolved in the code (verified against the
current codebase and `run_tests.py`, not just assumed). If you're deciding
what to do next, **read the root-level docs, not these** — these are what
produced the current state, kept for provenance.

## Merged in full into a living doc (zero content lost, just relocated)

| Archived file | Now lives in |
|---|---|
| `CLASS_HIERARCHY_V3_CONSISTENT_PATTERNS.md`, `CLASS_NAMES_HISTORICAL_RENAME.md`, `FULL_TYPE_COVERAGE_AND_NEW_CHARACTERS.md` | `CLASS_SYSTEM.md` |
| `CLASS_HIERARCHY_FULL_TREE.md`, `CLASS_PROMOTIONS_AND_WEAPON_SYSTEM.md` | Superseded by the above per their own text (`CLASS_HIERARCHY_V3...` opens with "Supersedes `CLASS_HIERARCHY_FULL_TREE.md`"; `CLASS_NAMES_HISTORICAL_RENAME.md` opens with "Supersedes `CLASS_PROMOTIONS_AND_WEAPON_SYSTEM.md`"). Kept here for history only. |
| `PORTRAIT_SYSTEM_SUMMARY.md`, `PORTRAIT_SPRITESHEET_GUIDE.md`, `PORTRAIT_INTEGRATION_CHECKLIST.md`, `PORTRAIT_INTEGRATION_EXAMPLES.md` | `PORTRAIT_SYSTEM.md` |
| `FUN_VS_FRICTION_DESIGN_FRAMEWORK.md`, `TACTICS_GAME_FRICTION_ANALYSIS.md`, `UNAVOIDABLE_FRICTION_ANALYSIS.md` | `DESIGN_FRAMEWORK.md` |
| `FAMILY_RELATIONSHIPS_GUIDE.md`, `SIDE_CHARACTERS_AND_FAMILY_TREE.md` | `CHARACTERS_AND_FAMILY.md` |
| `IMPLEMENTATION_GUIDE.md`, `INTEGRATION_QUICK_START.md` | `DEVELOPER_GUIDE.md` |

## One-time audits/status snapshots — findings now resolved in code

These documents were written *during* development to find and track problems.
Every issue in them that we spot-checked against the current codebase and
`run_tests.py` (62/62 passing) turned out to already be fixed. They're kept
as a record of *how* the game reached its current state, not as a list of
open work:

`AUDIT_AND_ARCHITECTURE.md`, `AUDIT_REPORT.md`, `AUDIT_STORY_VS_MECHANICS.md`,
`ARCHITECTURE_GAP_ANALYSIS.md`, `BACKEND_OPERATIONS_ANALYSIS.md`,
`GAP_ANALYSIS.md`, `GAPS_EXECUTIVE_SUMMARY.txt`, `IMPLEMENTATION_COMPLETE.md`,
`IMPLEMENTATION_ROADMAP.md`, `PROGRESS_TRACKER.md`, `MANIFEST.md`,
`TACTICS_MODE_AUDIT.md`, `STORY_ANALYSIS_AND_IMPROVEMENTS.md`,
`COMPETITIVE_ANALYSIS_AND_UNIQUE_FEATURES.md`

**One exception with a still-open, real item:** `PERFORMANCE_AUDIT.md` flags
an O(n) unit-position lookup. That's carried forward as an open item in
`../../CURRENT_IMPLEMENTATION_STATUS.md` rather than left buried in a
1,300-line archived doc — read the full audit here if you want the original
profiling detail behind that one line item.

## Superseded onboarding docs

`00_START_HERE.txt`, `DOCUMENTATION_REFERENCE.md`, and `INDEX.md` are
replaced by the new root-level `README.md` (start here) and `INDEX.md`
(rewritten as a short pointer to the current, smaller doc set — not a
duplicate index of the old one).

---
See `../../MAINTENANCE_LOG.md` for the full reasoning behind this pass,
including the archived *code* (not just docs) in `../legacy_code/`.
