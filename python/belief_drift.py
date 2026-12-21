"""
Belief drift core (pure Python, no numpy).

Every unit holds four quadrant weights that sum to 1, scaled by the unit's
weight (1.0 recruits, 1.1 lords). Quadrants, in order:

    0 = Mercy + Duty        (x+, y+)
    1 = Vengeance + Duty    (x-, y+)
    2 = Vengeance + Devotion(x-, y-)
    3 = Mercy + Devotion    (x+, y-)

Axes: x is Mercy (+) / Vengeance (-), y is Duty (+) / Devotion (-).

The army's net position is the weighted mean of the unit vectors. Its angle
falls into one of 8 equal 45 degree sectors (0 = E, 1 = Q1, 2 = N, 3 = Q2,
4 = W, 5 = Q3, 6 = S, 7 = Q4), one route/ending each.

A decision pushes every unit along one axis direction by `shift * yield`
(yield = 1 - stubbornness). The push moves weight between quadrants and
saturates at the weight that is available to move.

FLOOR INVARIANT: during Acts 1-2 no decision may leave the army in a state
from which the Act 3 crossroads, played best-case, can reach fewer than
`MIN_ENDINGS` sectors. `apply_decision` shrinks the push until that holds.
The reach test is a greedy search, so it only ever *under*-counts: when it
says "at least 4", at least 4 really are reachable.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

MIN_ENDINGS = 4
SECTORS = 8
DEAD_ZONE = 0.05                       # net length under this = divided army (sim: ~0.4 per run)

# Per-act shift limits (min, max, step) and crossroads counts.
ACT_CROSSROADS = (4, 6, 5)
ACT_SHIFT_MAX = (0.25, 0.25, 0.20)
SHIFT_STEP = 0.05
ACT3_LEVELS = (0.10, 0.20)   # agreed 2026-12-08: Act 3 crossroads shift 0.10-0.20

SX = (1.0, -1.0, -1.0, 1.0)
SY = (1.0, 1.0, -1.0, -1.0)
# direction -> (source quadrants, destination quadrants), paired so the other
# axis is untouched.
SRC = {
    "mercy": ((1, 2), (0, 3)),
    "vengeance": ((0, 3), (1, 2)),
    "duty": ((2, 3), (1, 0)),
    "devotion": ((0, 1), (3, 2)),
}
DIRECTIONS = tuple(SRC)


@dataclass
class BeliefState:
    """Parallel lists: one entry per unit currently in the army."""
    ids: list = field(default_factory=list)
    weights: list = field(default_factory=list)
    qs: list = field(default_factory=list)        # [q0, q1, q2, q3] per unit
    yields: list = field(default_factory=list)    # 1 - stubbornness

    def copy(self) -> "BeliefState":
        return BeliefState(list(self.ids), list(self.weights),
                           [list(q) for q in self.qs], list(self.yields))

    def add(self, uid, weight, q, yld) -> None:
        total = sum(q)
        self.ids.append(uid)
        self.weights.append(weight)
        self.qs.append([v / total for v in q])
        self.yields.append(yld)

    def remove(self, uid) -> None:
        i = self.ids.index(uid)
        for lst in (self.ids, self.weights, self.qs, self.yields):
            del lst[i]


def net(state: BeliefState) -> tuple[float, float]:
    x = y = tw = 0.0
    for w, q in zip(state.weights, state.qs):
        x += w * (q[0] - q[1] - q[2] + q[3])
        y += w * (q[0] + q[1] - q[2] - q[3])
        tw += w
    if tw <= 0:
        return 0.0, 0.0
    return x / tw, y / tw


def sector_of(x: float, y: float) -> int:
    ang = math.degrees(math.atan2(y, x)) % 360.0
    return int(((ang + 22.5) % 360.0) // 45.0)


def current_sector(state: BeliefState) -> int:
    return sector_of(*net(state))


def is_divided(state: BeliefState) -> bool:
    x, y = net(state)
    return math.hypot(x, y) < DEAD_ZONE


def _push_one(q, yld, direction: str, shift: float) -> None:
    """Move one unit's weights along `direction` by `shift * yld`."""
    s0, s1 = SRC[direction][0]
    d0, d1 = SRC[direction][1]
    avail = q[s0] + q[s1]
    if avail <= 1e-12:
        return
    f = min(shift * yld, avail) / avail
    t0 = q[s0] * f
    t1 = q[s1] * f
    q[s0] -= t0
    q[s1] -= t1
    q[d0] += t0
    q[d1] += t1


def push_in_place(state: BeliefState, direction: str, shift: float) -> None:
    for q, yld in zip(state.qs, state.yields):
        _push_one(q, yld, direction, shift)


def pushed(state: BeliefState, direction: str, shift: float) -> BeliefState:
    out = state.copy()
    push_in_place(out, direction, shift)
    return out


# --------------------------------------------------------------------------
# Scoped decisions (design: each crossroads is written with its own scope)
# --------------------------------------------------------------------------
# A decision does not land on everyone alike. The characters it is "about"
# (authored per crossroads) react fully; everyone else gets only a spillover.
# An affected character whose own belief opposes the push may recoil: they
# move the other way, at reduced strength.
SCOPE_REACT = 0.35          # default share tagged as directly affected (simulation only)
SCOPE_SPILL = 0.20          # share of the shift everyone else feels
SCOPE_BOOST = 2.0           # affected characters feel the shift times this ...
UNIT_SHIFT_CAP = 0.25       # ... but never more than this in one decision
RECOIL_BELIEF = 0.35        # opposing by at least this much on the push axis ...
RECOIL_CHANCE = 0.5         # ... recoils with this chance
RECOIL_STRENGTH = 0.5
ACT3_REACH_SCALE = 0.4      # conservative: scoped decisions move the net ~0.6x as far, but who is
                            # tagged is random in the sim; with authored scopes this can be exact
OPPOSITE = {"mercy": "vengeance", "vengeance": "mercy", "duty": "devotion", "devotion": "duty"}
_AXIS = {"mercy": (0, 1.0), "vengeance": (0, -1.0), "duty": (1, 1.0), "devotion": (1, -1.0)}
ACT3_PLAN_SCOPED = tuple(tuple(round(l * ACT3_REACH_SCALE, 4) for l in ACT3_LEVELS)
                         for _ in range(ACT_CROSSROADS[2]))


@dataclass
class Scope:
    involved: frozenset         # unit ids the decision is about
    rolls: dict                 # unit id -> number in [0, 1), decides recoil


def make_scope(state: BeliefState, rng, involved=None, share: float = SCOPE_REACT) -> Scope:
    """`involved` is the authored list; without it, a random share (simulation)."""
    if involved is None:
        involved = {u for u in state.ids if rng.random() < share}
    return Scope(frozenset(involved), {u: rng.random() for u in state.ids})


def authored_scope(state: BeliefState, named, direction: str, rng,
                   share: float = SCOPE_REACT) -> Scope:
    """Scope for a written crossroads: the characters and house members the
    author named (2-5, skipped if not in the army), then the characters most
    invested in the decision's axis, until about `share` of the army is
    tagged. Investment = how far a character sits along that axis, either way,
    so strong opposers are included (and may recoil)."""
    present = set(state.ids)
    involved = [u for u in named if u in present]
    target = max(len(involved), round(share * len(state.ids)))
    axis = _AXIS[direction][0]
    def invest(i):
        q = state.qs[i]
        c = (q[0] - q[1] - q[2] + q[3]) if axis == 0 else (q[0] + q[1] - q[2] - q[3])
        return round(abs(c), 9)          # equals stay equal after a save and load
    rest = sorted((i for i, u in enumerate(state.ids) if u not in involved), key=invest, reverse=True)
    for i in rest:
        if len(involved) >= target:
            break
        involved.append(state.ids[i])
    return make_scope(state, rng, involved=involved)


def scoped_pushed(state: BeliefState, direction: str, shift: float, scope: Scope) -> BeliefState:
    out = state.copy()
    axis, sign = _AXIS[direction]
    for i, uid in enumerate(out.ids):
        q = out.qs[i]
        if uid in scope.involved:
            amount = min(shift * SCOPE_BOOST, UNIT_SHIFT_CAP)
            d = direction
            c = (q[0] - q[1] - q[2] + q[3]) if axis == 0 else (q[0] + q[1] - q[2] - q[3])
            if c * sign < -RECOIL_BELIEF and scope.rolls.get(uid, 1.0) < RECOIL_CHANCE:
                d, amount = OPPOSITE[direction], amount * RECOIL_STRENGTH
        else:
            d, amount = direction, shift * SCOPE_SPILL
        _push_one(q, out.yields[i], d, amount)
    return out


# --------------------------------------------------------------------------
# Reachability (conservative greedy)
# --------------------------------------------------------------------------

def _angle_error(x: float, y: float, target: int) -> float:
    ang = math.degrees(math.atan2(y, x)) % 360.0
    d = abs(ang - target * 45.0) % 360.0
    return min(d, 360.0 - d)


def _greedy_reaches(state: BeliefState, plan: tuple, target: int) -> bool:
    """True if a greedy walk lands in sector `target` after every crossroads
    in `plan` (each entry is the tuple of shift levels allowed that step)."""
    cur = state.copy()
    for levels in plan:
        best = None
        best_err = 1e9
        for d in DIRECTIONS:
            for s in levels:
                trial = pushed(cur, d, s)
                x, y = net(trial)
                err = _angle_error(x, y, target)
                if err < best_err:
                    best_err, best = err, trial
        cur = best
    return current_sector(cur) == target


ACT3_PLAN = tuple(ACT3_LEVELS for _ in range(ACT_CROSSROADS[2]))


def reachable_count(state: BeliefState, plan: tuple = ACT3_PLAN,
                    stop_at: int | None = None) -> int:
    """Number of sectors (certainly) reachable by the plan. Targets are tried
    nearest-first so `stop_at` can end the search early."""
    here = current_sector(state)
    order = [here]
    for off in range(1, 5):
        order.append((here + off) % SECTORS)
        if off != 4:
            order.append((here - off) % SECTORS)
    found = 0
    for k in order:
        if _greedy_reaches(state, plan, k):
            found += 1
            if stop_at is not None and found >= stop_at:
                return found
    return found


def exact_reachable(state: BeliefState, plan: tuple = ACT3_PLAN) -> set:
    """Brute force over every option sequence (8 options per step)."""
    layer = [state]
    for levels in plan:
        nxt = []
        for st in layer:
            for d in DIRECTIONS:
                for s in levels:
                    nxt.append(pushed(st, d, s))
        layer = nxt
    return {current_sector(st) for st in layer}


def floor_holds(state: BeliefState, need: int = MIN_ENDINGS, plan: tuple = ACT3_PLAN) -> bool:
    return reachable_count(state, plan, stop_at=need) >= need


# --------------------------------------------------------------------------
# Decisions
# --------------------------------------------------------------------------

def apply_decision(state: BeliefState, direction: str, shift: float,
                   act: int, enforce: bool = True, need: int = MIN_ENDINGS,
                   scope: Scope | None = None):
    """Apply one crossroads decision. Returns (new_state, applied_shift).

    With a `scope`, only the tagged characters react fully (see scoped_pushed)
    and the floor is judged with the weaker scoped Act 3 plan. In Acts 1-2 the
    push is shrunk, in SHIFT_STEP steps, until the floor invariant holds (zero
    push always does if the state already satisfied it)."""
    cap = ACT_SHIFT_MAX[act - 1]
    shift = min(shift, cap)
    plan = ACT3_PLAN if scope is None else ACT3_PLAN_SCOPED
    push = (lambda st, sh: pushed(st, direction, sh)) if scope is None else            (lambda st, sh: scoped_pushed(st, direction, sh, scope))
    if act == 3 or not enforce:
        return push(state, shift), shift
    s = shift
    while s > 1e-9:
        trial = push(state, s)
        if floor_holds(trial, need, plan):
            return trial, s
        s = round(s - SHIFT_STEP, 6)
    return state, 0.0


def restore_floor(state: BeliefState, need: int = MIN_ENDINGS,
                  max_nudges: int = 40, plan: tuple = ACT3_PLAN) -> tuple[BeliefState, float]:
    """After an unavoidable event (a death, a joining unit) the floor may fail.
    Nudge the whole army, SHIFT_STEP at a time, in whichever direction most
    raises the reachable count (ties: the one that shrinks the net vector),
    until it holds. Returns (state, total_shift_applied). Narratively: the
    army wavers after the loss."""
    total = 0.0
    cur = state
    for _ in range(max_nudges):
        if floor_holds(cur, need, plan):
            return cur, total
        best = None
        best_key = None
        for d in DIRECTIONS:
            trial = pushed(cur, d, SHIFT_STEP)
            key = (reachable_count(trial, plan), -math.hypot(*net(trial)))
            if best_key is None or key > best_key:
                best_key, best = key, trial
        cur = best
        total += SHIFT_STEP
    return cur, total
