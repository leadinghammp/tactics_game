"""
Headless campaign playthroughs: no battles, random outcomes, crossroads picked by a strategy.

    python -m campaign.sim                 # 8 targets x 25 seeds, prints the ending table
    python -m campaign.sim --seeds 100

A strategy aims at one of the 8 endings: at each crossroads it picks the option whose push moves the army's
net vector closest to that ending's direction. Death odds and support points are rough stand-ins for battles.
"""
from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter

import belief_drift as bd

from campaign import atlas, crossroads as xr, roster
from campaign.state import CampaignState, Outcome

UNIT = {"mercy": (1, 0), "vengeance": (-1, 0), "duty": (0, 1), "devotion": (0, -1)}


def pick_option(st: CampaignState, cr: xr.Crossroads, target: int | None, rng) -> str:
    if target is None:
        return rng.choice(cr.options).id
    ang = math.radians(target * 45)
    want = (math.cos(ang), math.sin(ang))
    x, y = st.net()
    best = None
    for o in cr.options:
        dx, dy = UNIT[o.direction]
        nx, ny = x + dx * o.shift, y + dy * o.shift
        score = -math.hypot(nx - 0.6 * want[0], ny - 0.6 * want[1])
        if best is None or score > best[0]:
            best = (score, o.id)
    return best[1]


def fake_battle(st: CampaignState, rng, death_rate: float) -> Outcome:
    army = st.in_army()
    v = st.variant()
    out = Outcome(won=True, npcs_alive=rng.random() > 0.2, captured=v.objective == "capture" and rng.random() < .7,
                  turns=rng.randint(6, 16))
    for k in army:
        if rng.random() < death_rate:
            out.dead.append(k)
    deployed = rng.sample(army, min(len(army), 10))
    for _ in range(12):
        a, b = rng.sample(deployed, 2) if len(deployed) > 1 else (None, None)
        if a:
            out.support_points.append((a, b, rng.choice((3, 4, 5))))
    facs = {v.enemy} | {f for _, f, side in v.sides if side == "enemy"}
    brk = "breakpoint" in v.flags
    for f in facs:
        out.killed[f] = rng.randint(4, 10)
        if brk:
            out.fled[f] = rng.randint(0, 3)
    if brk and rng.random() < .5:
        out.flee_kills[rng.choice(deployed)] = 1
    out.talked = {k for k in st.talk_candidates(st.route_key()) if rng.random() < .6}
    if v.boss:
        out.boss_killer = rng.choice(deployed)
    return out


def play(seed: int, target: int | None, death_rate: float = 0.03, mode: str = "normal") -> dict:
    rng = random.Random(seed * 31 + (target or 0))
    st = CampaignState.new(mode, seed)
    layouts = []
    divided = 0
    for n in range(1, 29):
        st.chapter = n
        layouts.append(st.variant().layout)
        st.finish_chapter(fake_battle(st, rng, death_rate))
        if st.game_over:
            return dict(seed=seed, target=target, ending=None, over=n, reason=st.over_reason)
        cr = st.crossroads()
        if cr:
            st.choose(pick_option(st, cr, target, rng))
        if st.divided() and n < 28:
            divided += 1
            st.resolve_divided(rng.choice("ab") if rng.random() < .8 else "third")
            if not st.lords_available():
                return dict(seed=seed, target=target, ending=None, over=n, reason="divided")
        # the save must round-trip at every chapter boundary
        st = CampaignState.from_dict(json.loads(json.dumps(st.to_dict())))
    repeats = sum(c - 1 for c in Counter(layouts).values() if c > 1)
    return dict(seed=seed, target=target, ending=st.sector(), army=len(st.in_army()),
                dead=sum(1 for m in st.members.values() if m.status == "dead"),
                divided=divided, repeats=repeats, lords=len(st.lords_available()))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=25)
    ap.add_argument("--death", type=float, default=0.03)
    a = ap.parse_args(argv)
    hit = Counter()
    rows = []
    for t in list(range(8)) + [None]:
        ends = Counter()
        for s in range(a.seeds):
            r = play(s, t, a.death)
            rows.append(r)
            ends[r["ending"]] += 1
        if t is not None:
            hit[t] = ends[t]
        print(f"target {str(t):>4}: " + "  ".join(f"{k}:{v}" for k, v in sorted(ends.items(), key=str)))
    ok = [r for r in rows if r["ending"] is not None]
    print(f"reached their target: {sum(hit.values())}/{8 * a.seeds}; game overs {len(rows) - len(ok)}; "
          f"max map repeats {max(r['repeats'] for r in ok)}; mean army {sum(r['army'] for r in ok) / len(ok):.1f}; "
          f"mean dead {sum(r['dead'] for r in ok) / len(ok):.1f}; divided scenes/run "
          f"{sum(r['divided'] for r in ok) / len(ok):.2f}")
    missed = [t for t in range(8) if hit[t] == 0]
    if missed:
        print("ENDINGS NEVER REACHED BY THEIR STRATEGY:", missed)


if __name__ == "__main__":
    main()
