#!/usr/bin/env python3
"""
launch_game.py - Run Tactics RPG from the project root.

Usage:
    python3 launch_game.py

Why this exists instead of just `cd python && python3 tactics_mode.py`:
tactics_mode.py's own imports (save_state.py's SAVE_DIR, assets.py's
asset paths) are resolved relative to the current working directory at
runtime, not relative to the file's own location (see PROJECT_LAYOUT.md's
note on this). Running tactics_mode.py directly from the project root
without changing directories first would have it looking for `saves/`
and `assets/` in the wrong place. This script does that `cd` for you so
it works no matter where you invoke it from.
"""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
PYTHON_DIR = os.path.join(PROJECT_ROOT, "python")

if not os.path.isdir(PYTHON_DIR):
    print(f"[launch_game] ERROR: expected a 'python' folder at {PYTHON_DIR}")
    print("[launch_game] See PROJECT_LAYOUT.md — this script must stay at the project root,")
    print("[launch_game] as a sibling of the 'python/' folder, not inside it.")
    sys.exit(1)

try:
    import pygame  # noqa: F401  (import check only; tactics_mode.py does the real import)
except ImportError:
    print("[launch_game] ERROR: pygame is not installed.")
    print("[launch_game] Run: pip install -r requirements.txt")
    sys.exit(1)

# Match how the game's own path-relative code (save_state.py's SAVE_DIR,
# assets.py's asset paths) expects to be run: from inside python/.
os.chdir(PYTHON_DIR)
sys.path.insert(0, PYTHON_DIR)

from tactics_mode import TacticsGame  # noqa: E402  (must follow sys.path/chdir setup above)

if __name__ == "__main__":
    game = TacticsGame()
    game.run()
