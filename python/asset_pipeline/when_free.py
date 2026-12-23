#!/usr/bin/env python3
"""when_free.py - run a painting command only while no game is running, within a card-time budget.

    python when_free.py <budget_seconds> <state.json> -- <command ...>

Every 15 s it looks for a game: a running program whose file lies under a Steam library's steamapps\\common, an Epic
Games or Riot Games folder, or a folder called Games. While one runs, the command is stopped (it is started again
later and skips what it already made). A file when_free.pause beside this script pauses it the same way. Time with the card at 30% or more is added up in state.json; at the budget the command is stopped
for good. Exit 0 when the command finishes, 3 when the budget runs out.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

GAME_DIRS = ("\\steamapps\\common\\", "\\epic games\\", "\\riot games\\", "\\games\\")
LISTING = ("powershell", "-NoProfile", "-Command",
           "Get-Process | Where-Object Path | ForEach-Object { $_.Path }")


PAUSE = Path(__file__).with_name("when_free.pause")     # this file present: paused as if a game ran


def game() -> str:
    if PAUSE.exists():
        return "pause file " + PAUSE.name
    try:
        out = subprocess.run(LISTING, capture_output=True, text=True, timeout=30).stdout
    except Exception:
        return ""
    for line in out.splitlines():
        if any(d in line.lower() for d in GAME_DIRS):
            return line.strip()
    return ""


def card_busy() -> bool:
    """the card is working (30% or more): only then does the time count against the budget"""
    try:
        out = subprocess.run(("nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"),
                             capture_output=True, text=True, timeout=20).stdout
        return int(out.split()[0]) >= 30
    except Exception:
        return True                                   # cannot tell: count it


def say(text: str) -> None:
    print(time.strftime("%H:%M:%S ") + text, flush=True)


def main() -> int:
    budget, state = float(sys.argv[1]), Path(sys.argv[2])
    cmd = sys.argv[sys.argv.index("--") + 1:]
    used = json.loads(state.read_text())["used"] if state.exists() else 0.0
    proc, since, waiting = None, 0.0, ""
    while True:
        playing = game()
        now = time.time()
        if proc is not None:
            if card_busy():                           # waiting on memory or loading does not use the card
                used += now - since
            since = now
            state.write_text(json.dumps({"used": round(used)}))
            if proc.poll() is not None:
                say(f"command finished (exit {proc.returncode}), {used / 60:.0f} min of card time used")
                return proc.returncode
            if used >= budget:
                proc.kill()
                proc.wait()
                say(f"budget of {budget / 60:.0f} min used up: stopped")
                return 3
            if playing:
                proc.kill()
                proc.wait()
                proc = None
                say(f"game running ({playing}): painting paused")
        elif not playing:
            if used >= budget:
                say("budget already used up")
                return 3
            say(f"no game running: painting ({used / 60:.0f} of {budget / 60:.0f} min used)")
            proc = subprocess.Popen(cmd)                  # normal priority: below normal starves behind busy CPU jobs
            since = time.time()
        elif playing != waiting:
            say(f"waiting: {playing}")
        waiting = playing
        time.sleep(15)


if __name__ == "__main__":
    sys.exit(main())
