"""godot_parity.py - record whole campaigns played by these Python rules, for the Godot port to repeat.

    python godot_parity.py [seeds]        -> ../godot/tests/parity.json   (test data, never shipped)

A seed written with a p (7p) records a campaign in which the army promotes (promote_army), so the promoted classes'
skills (campaign/skill_rules.py) are compared too.

Both sides use the same small random generator (Dice here, dice.gd there), the computer plays both armies, and
every unit's place and HP is written down after every phase. The Godot test must reproduce every line.
"""
import json
import random
import sys
from pathlib import Path


class Dice:
    """Park-Miller generator; stands in for random.Random and for the module's own randint."""
    def __init__(self, seed=1):
        self.s = int(seed) % 2147483646 + 1

    def _next(self):
        self.s = self.s * 48271 % 2147483647
        return self.s

    def random(self):
        return self._next() / 2147483647.0

    def randrange(self, n):
        return self._next() % n

    def randint(self, a, b):
        return a + self._next() % (b - a + 1)

    def choice(self, seq):
        return seq[self.randrange(len(seq))]


random.Random = Dice

from campaign import gear, skill_rules                                 # noqa: E402
from campaign.battle import Battle                                     # noqa: E402
from campaign.state import CampaignState, Outcome                      # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "godot" / "tests" / "parity.json"


def look(b) -> str:
    return " ".join(f"{u.uid}:{u.x},{u.y},{u.hp},{u.level}" for u in b.all_units() if u.is_alive and not u.escaped)


def setup(b) -> list:
    return [[u.uid, u.name, u.team, u.x, u.y, u.level, u.max_hp, u.strength, u.magic, u.skill, u.speed, u.luck,
             u.defence, u.resistance, u.movement, u.weapon["item_id"] if u.weapon else ""] for u in b.all_units()]


def play(b, lines) -> str:
    while b.result is None and b.turn <= 25:
        b.autoplay_player()
        lines.append("p " + look(b))
        if b.result:
            break
        b.end_player_phase()
        if b.result:
            break
        b.ally_phase()
        for u in b.begin_enemy_phase():
            if b.result:
                break
            if u.is_alive and u.hp > 0:
                b.execute(u, b.plan(u))
        lines.append("e " + look(b))
        if b.result:
            break
        b.end_turn()
    if b.result is None:
        b._lose("out of time")
    return b.result


def promote_army(st, turn: int) -> list:
    """Before a chapter of a promoting run, everyone at a level gate takes a seal (unless carrying one) and one of
    their next classes, taken in turn (`turn`: the seed plus the promotions made so far) so every class gets its go
    and no dice are spent. From chapter 8 (18) anyone below level 10 (20) is lifted to it, so most of the army
    promotes twice. tests/parity_test.gd does the same."""
    book = skill_rules.book()
    done = []
    for k in st.in_army():
        m = st.members[k]
        options = [i for i, c in book.items() if c["parent"] == m.cls]
        if not options:
            continue
        pick = options[(turn + len(done)) % len(options)]
        seal = list(gear.SEALS)[book[pick]["tier"] - 1]
        need = gear.SEALS[seal][2]
        if m.level < need and st.chapter >= need - 2:     # lift the laggards, so most classes take the field
            m.level = need
        if m.level < need:
            continue
        if seal not in m.inventory:
            m.inventory.append(seal)
        if st.promote(k, pick):
            done.append([k, pick])
    return done


def summary(st) -> dict:
    x, y = st.net()
    return dict(army=st.in_army(), places={k: [round(v, 6) for v in st.unit_xy(k)] for k in st.belief.ids}, net=[round(x, 6), round(y, 6)], sector=st.sector(),
                stance={k: h.stance for k, h in st.houses.items()}, heads={k: h.head_uid for k, h in st.houses.items()},
                factions=st.factions.to_dict(), supports=st.supports.to_dict(), endings=st.endings_reachable(),
                members={k: [m.status, m.level, m.exp, list(m.stats.values()), m.inventory, m.cls] for k, m in st.members.items()})


def campaign(seed: int, promote: bool = False) -> dict:
    dice = Dice(seed)
    random.randint = dice.randint
    st = CampaignState.new("normal", seed)
    chapters = []
    ups = 0
    for n in range(1, 29):
        rec = dict(chapter=n, tries=[])
        if promote:
            rec["promoted"] = promote_army(st, seed + ups)
            ups += len(rec["promoted"])
        saved = json.dumps(st.to_dict())
        out = None
        for _ in range(2):
            b = Battle(st)
            t = dict(layout=b.v.layout, setup=setup(b), lines=[])
            t["result"] = play(b, t["lines"])
            t["reason"] = b.reason
            rec["tries"].append(t)
            if b.result == "win":
                out = b.outcome()
                break
        joined = st.finish_chapter(out or Outcome(won=True))
        rec["joined"] = joined
        chapters.append(rec)
        if st.game_over:
            break
        cr = st.crossroads()
        if cr:
            rec["chose"] = dice.choice(cr.options).id
            rec["landed"] = round(st.choose(rec["chose"]), 6)
        rec["divided"] = st.divided()
        if st.divided() and n < 28:
            rec["side"] = dice.choice(["a", "b", "third"])
            rec["gone"] = st.resolve_divided(rec["side"])
        rec["state"] = summary(st)
        if st.game_over or n == 28:
            break
        st.advance()
        st = CampaignState.from_dict(json.loads(json.dumps(st.to_dict())))
    return dict(seed=seed, chapters=chapters, promote=promote)


if __name__ == "__main__":
    seeds = sys.argv[1:] or ["1", "2", "3", "4"]
    runs = [campaign(int(s.rstrip("p")), s.endswith("p")) for s in seeds]
    OUT.write_text(json.dumps(runs), encoding="utf-8")
    for r in runs:
        t = [x for c in r["chapters"] for x in c["tries"]]
        ups = sum(len(c.get("promoted", [])) for c in r["chapters"])
        print(f"seed {r['seed']}{' promoting' if r['promote'] else ''}: {len(r['chapters'])} chapters, {len(t)} battles, {ups} promotions, "
              f"{sum(x['result'] == 'win' for x in t)} won, {sum(len(x['lines']) for x in t)} phases")
    print(OUT, f"{OUT.stat().st_size / 1e6:.1f} MB")
