# Tactics RPG — Project Layout

This archive uses the project's actual, original directory structure —
**not** the flat single-folder layout earlier deliverables in this
conversation used. If you have your own launcher, database module, or
content generators sitting in a parent folder expecting a `python/`
subdirectory (as `run_tests.py`'s own layout-detection comment documents),
extract this archive directly into that parent folder so `python/`,
`tests/`, and `markdown/` land as siblings of your existing files.

```
(extract here)
├── python/            All game source modules + saves/
│   ├── tactics_mode.py    ← the actual entry point (TacticsGame().run())
│   ├── combat.py
│   ├── ... (40 modules total)
│   └── saves/             save_77.json, save_99.json (sample saves)
├── tests/             Test suite only — no game modules live here
│   ├── run_tests.py       ← run with: python3 tests/run_tests.py
│   ├── conftest.py
│   ├── test_imports.py
│   └── test_mechanics.py
├── markdown/          All design docs, guides, and status reports (.md/.txt)
├── archive/           Superseded code/docs, kept for history — see its
│   │                    own README files for what was merged where
│   ├── legacy_code/
│   └── legacy_docs/
├── setup.py
└── requirements.txt
```

## Running the game

```
cd python
python3 tactics_mode.py
```

(needs `pip install pygame` first — see `requirements.txt`)

## Running the tests

```
cd tests
python3 run_tests.py
```

`run_tests.py` auto-detects whether it's sitting next to a `python/`
sibling (this layout) or directly alongside the modules (the flat layout
some earlier deliverables used) — no changes needed either way.

## About `pygame_launcher.py` / `db_manager.py` / a `generators/` folder

None of these exist anywhere in the project archive this was built from
(`Tactics-RPG-Merged__7_.zip`) — confirmed by an exhaustive search,
including every historical/archived file. If you have those from an
earlier version of this project, they should sit as your own files
alongside `python/`, `tests/`, and `markdown/` (or `generators/` may go
*inside* `python/`, based on the path in the original error message). This
archive can't recreate them since they were never part of any upload —
if you share what's in them, they can be properly wired in rather than
guessed at.

## Note on `saves/`

`python/save_state.py` resolves `saves/` relative to the current working
directory at runtime, not relative to its own file location. Run the game
from inside `python/` (as shown above) so it finds `python/saves/`
correctly; running it from elsewhere will look for (and create) a `saves/`
folder wherever you launched it from instead.
