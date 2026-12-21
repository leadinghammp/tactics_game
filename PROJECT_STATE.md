# tactics_game — Current Git State

_Snapshot taken 2026-11-14 from the local clone. Remote state reflects the last fetch only, so it may be stale._

## Repo
- **Remote:** `origin` → github.com/leadinghammp/tactics_game
- **Checked-out branch:** `new_assets` (tracks `origin/new_assets`, not ahead or behind as of last fetch)
- **Other branches:** `main` (= `origin/main`, `0301a35 vertical slice`)
- **Stashes:** none

## Commit history (3 commits total)
| Hash | Date | Message |
|---|---|---|
| `5140c62` | 2026-06-11 | Working on fixing pixel alignment and zoom to tiles (HEAD, `new_assets`) |
| `0301a35` | 2026-06-09 | vertical slice (`main`) |
| `6dc1f8d` | 2026-06-09 | Initial commit |

## What git actually tracks (185 files)
- `python/graphics/` (163 files, sprite/asset art), `python/core/`, `python/generators/`, `python/asset_pipeline/`
- Top-level UI modules: `tactics_mode.py`, `ui_*.py`, `pygame_launcher.py`
- `README.md`, `LICENSE`, `.gitignore`

## Uncommitted changes
**8 modified tracked files** (about +2,434 / −1,322 lines):
`README.md`, `python/graphics/assets.py`, `tactics_mode.py` (largest, ~2,200 lines changed), `ui_combat_animator.py`, `ui_constants.py`, `ui_logger.py`, `ui_panel.py`, `ui_sfx.py`.
Git also warns that LF line endings will convert to CRLF on these files (Windows `autocrlf`), so part of the diff may be whitespace-only.

**109 untracked paths.** This is most of the game on disk:
- Core flat-layout modules: `combat.py`, `units.py`, `maps.py`, `map_engine.py`, `skills.py`, `items.py`, `story.py`, `base_camp.py`, `shop.py`, `enemy_ai.py`, etc.
- Tests: `tests/`, `run_tests.py`, `test_*.py`, `conftest.py`
- ~20 design/reference docs at the root, with a duplicate set in `markdown/`
- `archive/`, `combined_code.txt`, `context.md`, `requirements.txt`, `setup.py`

## Things worth knowing
- The remote has only a partial picture of the project. The graphics pipeline and a few UI files are committed, but the game logic, tests, and docs exist only in this working tree.
- Saves (`saves/*`) and `*.log` are gitignored. `tactics_input.log` exists locally and is correctly ignored.
- The docs README reports 62/62 core logic tests passing (not re-run for this snapshot).
- **Pending work:** pull the latest changes from the other (browser) Claude session. Nothing has been fetched or merged yet.

## Before pulling
Uncommitted edits to 8 files may conflict with incoming changes to the same files. Commit or stash first, ideally on a scratch branch, and fetch before deciding on a merge strategy.
