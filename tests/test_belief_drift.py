#!/usr/bin/env python3
"""Belief drift core: conservation, sectors, and the 4-ending floor invariant.
Run with: python3 tests/test_belief_drift.py"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))
import belief_drift as bd


def make_army(rng, n=14):
    st = bd.BeliefState()
    for i in range(n):
        q = [rng.random() + 0.05 for _ in range(4)]
        q[rng.randrange(4)] += 1.5
        st.add(i, 1.1 if i < 3 else 1.0, q, rng.uniform(0.2, 0.9))
    return st


def test_push_conserves_weight_and_axis():
    rng = random.Random(1)
    st = make_army(rng)
    for d in bd.DIRECTIONS:
        out = bd.pushed(st, d, 0.25)
        for q in out.qs:
            assert abs(sum(q) - 1.0) < 1e-9 and min(q) >= -1e-12
    x0, y0 = bd.net(st)
    x1, y1 = bd.net(bd.pushed(st, "mercy", 0.2))
    assert x1 > x0 and abs(y1 - y0) < 1e-9, "a Mercy push moves only x"
    x2, y2 = bd.net(bd.pushed(st, "duty", 0.2))
    assert y2 > y0 and abs(x2 - x0) < 1e-9, "a Duty push moves only y"


def test_sectors():
    assert bd.sector_of(1, 0) == 0 and bd.sector_of(1, 1) == 1 and bd.sector_of(0, 1) == 2
    assert bd.sector_of(-1, 1) == 3 and bd.sector_of(-1, 0) == 4 and bd.sector_of(-1, -1) == 5
    assert bd.sector_of(0, -1) == 6 and bd.sector_of(1, -1) == 7


def test_floor_never_breaks_in_acts_1_2():
    for seed in range(40):
        rng = random.Random(seed)
        st = make_army(rng)
        assert bd.floor_holds(st)
        for act, n in ((1, 4), (2, 6)):
            for _ in range(n):
                d = rng.choice(("mercy", "duty") if seed % 2 else bd.DIRECTIONS)
                st, _ = bd.apply_decision(st, d, 0.25, act)
                assert bd.floor_holds(st), f"seed {seed}: floor broke after a decision"
        assert len(bd.exact_reachable(st)) >= bd.MIN_ENDINGS, f"seed {seed}: exact reach below floor"


def test_restore_floor_repairs_events():
    rng = random.Random(5)
    st = make_army(rng, 12)
    for _ in range(8):
        st, _ = bd.apply_decision(st, "mercy", 0.25, 1, enforce=False)    # saturate on purpose
    assert not bd.floor_holds(st)
    st, nudged = bd.restore_floor(st)
    assert bd.floor_holds(st) and nudged > 0


def test_scoped_push_reaches_only_the_tagged():
    rng = random.Random(3)
    st = make_army(rng, 20)
    scope = bd.make_scope(st, rng, involved={0, 1, 2, 3})
    out = bd.scoped_pushed(st, "mercy", 0.2, scope)
    moved_tagged = sum(abs(a - b) for u in (0, 1, 2, 3) for a, b in zip(st.qs[u], out.qs[u]))
    moved_other = sum(abs(a - b) for u in range(4, 20) for a, b in zip(st.qs[u], out.qs[u])) / 16
    assert moved_tagged / 4 > 2 * moved_other > 0, "tagged characters move much more than the rest"
    for q in out.qs:
        assert abs(sum(q) - 1.0) < 1e-9 and min(q) >= -1e-12


def test_recoil_moves_opposers_the_other_way():
    st = bd.BeliefState()
    st.add(0, 1.0, [0.02, 0.9, 0.06, 0.02], 1.0)       # strongly Vengeance + Duty: opposes a Mercy push
    scope = bd.Scope(frozenset({0}), {0: 0.0})          # roll 0.0 -> always recoils
    out = bd.scoped_pushed(st, "mercy", 0.2, scope)
    assert bd.net(out)[0] < bd.net(st)[0], "an opposing character moved further from Mercy"
    calm = bd.Scope(frozenset({0}), {0: 0.99})
    assert bd.net(bd.scoped_pushed(st, "mercy", 0.2, calm))[0] > bd.net(st)[0]


def test_scoped_unit_shift_is_capped():
    st = bd.BeliefState()
    st.add(0, 1.0, [0.0, 1.0, 0.0, 0.0], 1.0)
    out = bd.scoped_pushed(st, "mercy", 0.25, bd.Scope(frozenset({0}), {0: 0.99}))
    moved = 1.0 - out.qs[0][1]
    assert moved <= bd.UNIT_SHIFT_CAP + 1e-9, moved


def test_scoped_floor_holds_in_acts_1_2():
    for seed in range(15):
        rng = random.Random(seed)
        st, _ = bd.restore_floor(make_army(rng), plan=bd.ACT3_PLAN_SCOPED)
        assert bd.floor_holds(st, plan=bd.ACT3_PLAN_SCOPED)
        for act, n in ((1, 4), (2, 6)):
            for _ in range(n):
                sc = bd.make_scope(st, rng)
                st, _ = bd.apply_decision(st, rng.choice(bd.DIRECTIONS), 0.25, act, scope=sc)
                assert bd.floor_holds(st, plan=bd.ACT3_PLAN_SCOPED), f"seed {seed}"


def test_authored_scope_named_then_most_invested():
    st = bd.BeliefState()
    st.add(0, 1.0, [0.25, 0.25, 0.25, 0.25], 0.5)      # named, indifferent
    st.add(1, 1.0, [0.05, 0.85, 0.05, 0.05], 0.5)      # strongly Vengeance: invested in Mercy/Vengeance
    st.add(2, 1.0, [0.45, 0.05, 0.05, 0.45], 0.5)      # strongly Mercy: invested
    for u in range(3, 10):
        st.add(u, 1.0, [0.3, 0.2, 0.2, 0.3], 0.5)      # mild
    sc = bd.authored_scope(st, named=[0, 99], direction="mercy", rng=random.Random(1), share=0.3)
    assert sc.involved == frozenset({0, 1, 2}), sc.involved   # 99 not in the army -> skipped


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
