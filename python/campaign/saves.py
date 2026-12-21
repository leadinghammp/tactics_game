"""
Campaign saves in the three agreed modes (GAME_DESIGN_DECISIONS.md section 13).

                    Normal                         Hardcore                         Iron
chapter autosaves   one file per completed chapter only the start of this chapter   as Hardcore
mid-battle          save allowed                   suspend only                     suspend only
on game over        load any save                  restart from the chapter start   read-only summary, run ends

Layout, one folder per run under saves/campaign/<run>/:
    start.json            the start of the current chapter (all modes)
    ch07.json ...         Normal only: the state after each completed chapter, all kept
    battle.json           Normal only: a manual mid-battle save
    suspend.json          a suspended battle; loading it deletes it (Hardcore, Iron), so it is not a checkpoint
    summary.json          Iron after a game over: the run with its route revealed; the run is closed
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from campaign import atlas, roster
from campaign.state import CampaignState

ROOT = Path(__file__).resolve().parents[1] / "saves" / "campaign"
MODES = ("normal", "hardcore", "iron")


class RunClosed(Exception):
    """An Iron run that ended: it can be read, not continued."""


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _read(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


class Run:
    def __init__(self, name: str, root: Path = ROOT):
        self.name = name
        self.dir = root / name

    @classmethod
    def new(cls, state: CampaignState, root: Path = ROOT) -> "Run":
        name = time.strftime("run_%Y%m%d_%H%M%S")
        r = cls(name, root)
        n = 1
        while r.dir.exists():
            n += 1
            r = cls(f"{name}_{n}", root)
        r.dir.mkdir(parents=True)
        _write(r.dir / "run.json", dict(mode=state.mode, seed=state.seed, created=time.time(), closed=False))
        r.chapter_start(state)
        return r

    @staticmethod
    def all(root: Path = ROOT) -> list:
        if not root.exists():
            return []
        return sorted((Run(p.name, root) for p in root.iterdir() if (p / "run.json").exists()),
                      key=lambda r: r.dir.stat().st_mtime, reverse=True)

    # ─── info ───────────────────────────────────────────────────────────────
    @property
    def meta(self) -> dict:
        return _read(self.dir / "run.json") or {}

    @property
    def mode(self) -> str:
        return self.meta.get("mode", "normal")

    @property
    def closed(self) -> bool:
        return bool(self.meta.get("closed"))

    def chapter_saves(self) -> list:
        return sorted(p.stem for p in self.dir.glob("ch*.json"))

    def describe(self) -> str:
        st = _read(self.dir / "start.json")
        ch = st["chapter"] if st else "?"
        tag = " (ended)" if self.closed else " (suspended battle)" if (self.dir / "suspend.json").exists() else ""
        return f"{self.name}: {self.mode}, chapter {ch}{tag}"

    # ─── writing ────────────────────────────────────────────────────────────
    def _guard(self):
        if self.closed:
            raise RunClosed(self.name)

    def chapter_start(self, state: CampaignState) -> None:
        """Called when a chapter begins (after the previous one's crossroads)."""
        self._guard()
        _write(self.dir / "start.json", state.to_dict())

    def chapter_done(self, state: CampaignState) -> None:
        """Called after a won chapter has been applied. Normal keeps every one of these."""
        self._guard()
        if self.mode == "normal":
            _write(self.dir / f"ch{state.chapter:02d}.json", state.to_dict())

    def save_battle(self, state: CampaignState, battle) -> None:
        """Normal only: a mid-battle save that stays until overwritten."""
        self._guard()
        if self.mode != "normal":
            raise PermissionError("mid-battle saves are Normal only; use suspend")
        _write(self.dir / "battle.json", dict(state=state.to_dict(), battle=battle.snapshot()))

    def suspend(self, state: CampaignState, battle) -> None:
        self._guard()
        _write(self.dir / "suspend.json", dict(state=state.to_dict(), battle=battle.snapshot()))

    # ─── reading ────────────────────────────────────────────────────────────
    def resume(self):
        """(state, battle snapshot or None): a suspended battle if there is one, else the chapter start.
        Outside Normal the suspend file is used up by reading it."""
        self._guard()
        sus = self.dir / "suspend.json"
        if sus.exists():
            d = _read(sus)
            if self.mode != "normal":
                sus.unlink()
            return CampaignState.from_dict(d["state"]), d["battle"]
        return self.restart()

    def restart(self):
        self._guard()
        return CampaignState.from_dict(_read(self.dir / "start.json")), None

    def load(self, which: str):
        """Normal: 'start', 'battle' or a chapter save name such as 'ch07'."""
        self._guard()
        if self.mode != "normal" and which != "start":
            raise PermissionError(f"{self.mode} runs only restart from the chapter start")
        d = _read(self.dir / f"{which}.json")
        if d is None:
            raise FileNotFoundError(which)
        if "battle" in d:
            return CampaignState.from_dict(d["state"]), d["battle"]
        return CampaignState.from_dict(d), None

    # ─── game over ──────────────────────────────────────────────────────────
    def game_over(self, state: CampaignState, why: str) -> dict:
        """What the mode allows now. Iron writes the summary and closes the run."""
        (self.dir / "suspend.json").unlink(missing_ok=True)
        if self.mode == "normal":
            return dict(action="choose", saves=["start"] + self.chapter_saves()
                        + (["battle"] if (self.dir / "battle.json").exists() else []))
        if self.mode == "hardcore":
            return dict(action="restart")
        summary = self.summary(state, why)
        _write(self.dir / "summary.json", summary)
        meta = self.meta
        meta["closed"] = True
        _write(self.dir / "run.json", meta)
        return dict(action="ended", summary=summary)

    @staticmethod
    def summary(state: CampaignState, why: str) -> dict:
        """The read-only account of an Iron run, route revealed."""
        x, y = state.net()
        chapters = [h for h in state.history if h[0] == "chapter"]
        return dict(
            ended_in=state.chapter, reason=why, mode=state.mode,
            route=[dict(chapter=h[1], route=str(h[2]), map=h[3], objective=h[4], won=h[5]) for h in chapters],
            sector=atlas.SECTOR_NAMES[state.sector()], net=[round(x, 3), round(y, 3)],
            choices=dict(state.choices),
            fallen=[roster.BY_KEY[k].name for k, m in state.members.items() if m.status == "dead"],
            army=[roster.BY_KEY[k].name for k in state.in_army()])
