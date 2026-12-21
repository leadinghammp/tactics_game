#!/usr/bin/env python3
"""bt_stance.py - the ready stance of each character, limb by limb: near and far arm (angle, reach), weapon angle, near and
far leg.  Chosen from rendered candidates (scratch search, 2026-11-29); the comment says what decided it."""
import bt_poses

STANCE = {
    # spear held upright beside the raised shield, chest and face clear
    "brisa": dict(an=(27, 0.81), af=(-27, 0.82), ln=(116, 0.97), lf=(63, 1.0), torso=9, w=-93),
    # sword lowered point-first in front of him, shield square: he does not give ground
    "darius": dict(an=(54, 0.89), af=(13, 0.91), ln=(110, 0.97), lf=(71, 1.0), torso=3, w=57),
    # blade held back and up; the sword arm separates from the coat
    "leif": dict(an=(122, 0.9), af=(10, 0.98), ln=(96.0, 0.99), lf=(70.0, 0.97), w=205, torso=0),
    # point raised toward the enemy, both hands out in front of the chest so the armour and face read
    "corin": dict(an=(20, 0.8), af=(45, 0.7), ln=(113, 0.93), lf=(60, 0.95), torso=11, w=-48),
    # off hand low in front, under the rapier arm
    "ilsa": dict(an=(24, 0.9), af=(62, 0.98), ln=(109.7, 0.945), lf=(75.2, 0.92), w=-24),
    # raised cutlass, off hand on the hip, a long front leg
    "kaida": dict(an=(-12, 0.94), af=(138, 0.44), ln=(106, 0.99), lf=(58, 0.96), w=-65, torso=-8),
    # axe head up in front of the knee, both arms and both legs read
    "ragnar": dict(an=(60, 0.9), af=(25, 0.85), ln=(120, 0.98), lf=(59, 0.975), w=-25),
    # halberd upright in the near hand, off hand lower in front
    "halden": dict(an=(14, 1.04), af=(72, 0.92), ln=(103.0, 0.97), lf=(70.0, 0.975), w=-90, idle_one_hand=True),
    # staff slanted in front, the free hand drawn back behind him, weight easy
    "idris": dict(an=(30, 0.9), af=(145, 0.95), ln=(108, 0.98), lf=(77, 0.98), torso=5, w=-80, idle_one_hand=True),
    # casting hand raised so the spell hand reads
    "varek": dict(an=(114, 0.95), af=(-10, 0.68), ln=(113.9, 0.995), lf=(76.1, 0.938), w=44),
    # staff slanted forward, away from the face and hair
    "soraya": dict(an=(35, 0.96), af=(118, 0.6), ln=(97.0, 0.98), lf=(75.0, 0.95), w=-58, torso=-9),
    # staff leaning forward with the off hand low in front
    "tamsin": dict(an=(-6, 0.88), af=(36, 0.8), ln=(100.0, 0.99), lf=(84.0, 0.95), w=-56, torso=-2),
    # her weight on the staff, the knot clear of the hood
    "wilhelmina": dict(an=(26, 1.05), af=(35, 0.68), ln=(101, 0.95), lf=(84, 0.96), torso=18, w=-81),
    # reversed knife back and low, lead knife forward, wide grounded legs
    "nerys": dict(an=(143, 0.84), af=(39, 0.76), ln=(126.5, 0.995), lf=(60.4, 0.92), w=146),
    # off arm back for balance (it was fully hidden), a grounded prowl
    "tobias": dict(an=(34, 0.95), af=(180, 0.95), ln=(125.5, 0.995), lf=(55.9, 0.978), w=-18),
    # weight on one leg, a hand on his hip, the bow swung low: more nerve than patience
    "pip": dict(an=(97, 0.51), af=(52, 1.0), ln=(93, 0.96), lf=(60, 0.84), torso=-5, w=45),
    # a hunter's crouch, the bow low and forward, ready to come up
    "maren": dict(an=(150, 0.8), af=(5, 0.99), ln=(120, 0.8), lf=(62, 0.75), torso=8, w=20),
    # tall and cool, the bow held high before her, feet close
    "ysolde": dict(an=(159, 0.9), af=(-40, 1.05), ln=(94, 0.98), lf=(82, 0.99), torso=-5, w=-15),
}

# action frames where the off arm or the weapon was hidden: the smallest change that shows it (character, row, frame)
FRAMES = {
    "ilsa": {
        "normal": {1: dict(af=(-148, 0.8)), 2: dict(af=(-110, 0.8)), 3: dict(af=(-100, 0.8)), 4: dict(af=(-124, 0.98)), 8: dict(af=(-148, 0.92))},
        "crit": {1: dict(af=(-136, 0.8)), 2: dict(af=(-136, 0.92)), 3: dict(af=(-100, 0.8)), 8: dict(af=(-160, 0.92)), 10: dict(af=(-88, 0.8)), 11: dict(af=(-124, 0.92)), 12: dict(af=(-136, 0.92))},
        "dodge": {1: dict(af=(-100, 0.8)), 4: dict(af=(-100, 0.92))},
    },
    "kaida": {
        "normal": {6: dict(af=(-212, 0.7)), 7: dict(af=(-212, 0.7))},
        "crit": {9: dict(af=(-186, 0.7)), 10: dict(af=(-198, 0.7)), 12: dict(af=(127, 0.8))},
    },
    "varek": {
        "normal": {4: dict(af=(52, 0.7)), 5: dict(af=(56.0, 0.75))},
        "crit": {6: dict(af=(78, 0.8))},
    },
    "soraya": {
        "normal": {7: dict(af=(-8, 0.98))},
        "crit": {6: dict(af=(-136, 1.0)), 10: dict(af=(16, 0.98)), 11: dict(af=(18, 0.98))},
        "dodge": {4: dict(torso=-10)},                       # two degrees more lean keeps the landing outline clean
    },
    "tamsin": {
        "dodge": {2: dict(af=(24, 0.98)), 3: dict(af=(24, 0.98)), 4: dict(af=(24, 0.98))},
    },
    "wilhelmina": {
        "normal": {1: dict(af=(50, 0.62)), 2: dict(af=(48, 0.75)), 3: dict(af=(52, 0.8)), 4: dict(af=(18, 0.8))},
        "crit": {5: dict(af=(-54, 0.98))},
    },
    "nerys": {
        "normal": {4: dict(af=(152, 0.8))},
        "dodge": {3: dict(af=(27, 0.76))},
    },
    "tobias": {
        "crit": {2: dict(af=(184, 0.98)), 4: dict(af=(203.5, 0.8)), 8: dict(af=(174, 0.8))},
    },
}

# The standing pose: the first frame and the idle loop, the pose seen most.  Upright and at ease, nothing mid-swing; polearms
# and staves stand on the ground (post=True), shields are carried against the body.  Action frames keep the combat stance.
_STAND = dict(torso=1, head=1, ln=(99, 0.995), lf=(79, 0.995), shift=(0, 0), plant=True, expr="focus")


def _rest(**kw):
    return dict(_STAND, **kw)


REST = {
    "brisa": _rest(an=(118, 0.86), af=(48, 0.5), w=-90, post=True),
    "darius": _rest(an=(78, 0.9), af=(58, 0.46), w=66, torso=2, ln=(101, 0.995), lf=(77, 0.995)),
    "leif": _rest(an=(96, 0.93), af=(55, 0.46), w=58, torso=-2, head=0),
    "corin": _rest(an=(60, 0.6), af=(55, 0.66), w=70),
    "ilsa": _rest(an=(66, 0.86), af=(122, 0.9), w=38, ln=(101, 0.995), lf=(77, 0.99)),
    "kaida": _rest(an=(62, 0.88), af=(138, 0.44), w=34, torso=-3, ln=(96, 0.995), lf=(74, 0.985)),
    "ragnar": _rest(an=(52, 0.84), af=(112, 0.9), w=74, ln=(104, 0.99), lf=(74, 0.99), idle_one_hand=True),
    "halden": _rest(an=(20, 0.92), af=(104, 0.92), w=-90, post=True, torso=0),
    "idris": _rest(an=(18, 0.9), af=(108, 0.93), w=-90, post=True, torso=0),
    "varek": _rest(an=(98, 0.92), af=(70, 0.72), w=62),
    "soraya": _rest(an=(14, 0.94), af=(100, 0.86), w=-90, post=True, torso=-2, ln=(95, 0.995), lf=(82, 0.995)),
    "tamsin": _rest(an=(14, 0.94), af=(64, 0.62), w=-90, post=True, torso=0, ln=(95, 0.995), lf=(82, 0.995)),
    "wilhelmina": _rest(an=(14, 0.96), af=(60, 0.6), w=-90, post=True, torso=10, ln=(96, 0.98), lf=(80, 0.98)),
    "nerys": _rest(an=(98, 0.9), af=(64, 0.84), w=76, oa=108),
    "tobias": _rest(an=(72, 0.88), af=(108, 0.92), w=62, torso=3),
    "pip": _rest(an=(97, 0.51), af=(62, 0.9), w=-8, torso=-3, ln=(94, 0.99), lf=(72, 0.97)),
    "maren": _rest(an=(100, 0.9), af=(34, 0.95), w=4),
    "ysolde": _rest(an=(98, 0.92), af=(30, 0.95), w=2, torso=-2, ln=(94, 0.995), lf=(83, 0.995)),
}

# poses saved by hand in the pose editor win over the ones above
SAVED = bt_poses.load()
for _who, _pose in SAVED["stance"].items():
    REST[_who] = dict(REST.get(_who, _STAND), **_pose)
    if "one_hand" in _pose:
        REST[_who]["idle_one_hand"] = _pose["one_hand"]
