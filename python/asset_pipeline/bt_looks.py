#!/usr/bin/env python3
"""bt_looks.py - one face and one haircut per character.

Faces are built from parts: a head shape (jaw, chin, cheek shading), an eye style, brows, nose, mouth and marks, so no two
characters share the same combination. Haircuts are hand-placed grids on the 18 x 22 head canvas of bt_heads (face grid at (4, 5),
near eye at canvas x 8..9, y 9..11; keep that clear unless the cut is meant to cover it), plus optional moving parts that hang
off the head: tails, braids, locks and long sheets.

Letters in hair grids: a lit, b base, c shade, d deep, t gold tie, r accent tie. Letters in faces: 0 lit skin, 1 shade, 2 deeper,
3 deep, L lash, W eye white, I iris, B brow (dark hair), H brow (lit hair), K blush, P lip, Q lower lip, D mouth line, F freckle,
S scar, G gilt mark, V lid colour, C face paint.
"""
from __future__ import annotations

# ------------------------------------------------------------------------------------------------------ head shapes
# The face as it appears: 8 wide x 9 tall (10 for a long one), three-quarter view facing right, never cut down afterwards.
# Rows 0-2 are mostly under hair; the eyes sit on rows 4-5 and the mouth on row 7.
SHAPES = {
    "oval": ["..0000..", ".000000.", "00000000", "00000000", "10000000", "10000000", "10000000", ".1000000", "..11000."],
    "heart": ["..0000..", ".000000.", "00000000", "00000000", "10000000", "10000000", ".1000000", "..100000", "...110.."],
    "round": ["..0000..", ".000000.", "00000000", "00000000", "10000000", "10000000", "10000000", "10000000", ".111110."],
    "diamond": ["..0000..", ".000000.", ".0000000", "00000000", "10000000", "10000000", ".1000000", "..100000", "....10.."],
    "long": ["..0000..", ".000000.", ".0000000", ".0000000", "10000000", "10000000", "10000000", ".1000000", ".1000000", "..1110.."],
    "square": ["..0000..", ".000000.", "00000000", "00000000", "10000000", "10000000", "10000000", "11000000", ".1111110"],
    "broad": [".00000..", "0000000.", "00000000", "00000000", "10000000", "10000000", "11000000", "11000000", "..111111"],
    "child": ["........", "..0000..", ".000000.", "00000000", "10000000", "10000000", "10000000", ".1000000", "..11110."],
    "aged": ["..0000..", ".000000.", "00000000", "00011100", "10000000", "10000010", "10000000", ".1100100", "..11100."],
}

# ------------------------------------------------------------------------------------------------------ features
# eyes: (near cells, far cells) relative to the near-eye top-left / far-eye top-left
EYES = {
    "open": ([(0, 0, "L"), (1, 0, "L"), (0, 1, "W"), (1, 1, "L")], [(0, 0, "L"), (0, 1, "L")]),
    "doe": ([(0, 0, "L"), (1, 0, "L"), (0, 1, "W"), (1, 1, "I")], [(0, 0, "L"), (0, 1, "L")]),
    "winged": ([(-1, -1, "L"), (0, 0, "L"), (1, 0, "L"), (0, 1, "W"), (1, 1, "L")], [(0, 0, "L"), (0, 1, "L")]),
    "narrow": ([(0, 1, "L"), (1, 1, "L")], [(0, 1, "L")]),
    "keen": ([(0, 0, "L"), (1, 0, "L"), (0, 1, "W"), (1, 1, "I")], [(0, 1, "L")]),
    "heavy": ([(0, 0, "2"), (1, 0, "2"), (0, 1, "L"), (1, 1, "L")], [(0, 0, "2"), (0, 1, "L")]),
    "wide": ([(0, -1, "L"), (1, -1, "L"), (0, 0, "W"), (1, 0, "I"), (0, 1, "W"), (1, 1, "I")], [(0, -1, "L"), (0, 0, "I"), (0, 1, "I")]),
    "calm": ([(-1, 1, "L"), (0, 1, "L"), (1, 1, "L")], [(0, 1, "L")]),
    "crinkle": ([(-1, 1, "L"), (0, 0, "L"), (1, 1, "L")], [(0, 0, "L")]),
    "bar": ([(0, 0, "L"), (1, 0, "L"), (1, 1, "I")], [(0, 0, "L"), (0, 1, "I")]),
    "round": ([(0, 0, "L"), (1, 0, "W"), (0, 1, "L"), (1, 1, "L")], [(0, 0, "L"), (0, 1, "L")]),
}
BROWS = {                                  # sit on the row just above the eye; drawn only where they do not touch the hair
    "none": ([], []),
    "thin": ([(0, -1, "B")], []),
    "flat": ([(-1, -1, "B"), (0, -1, "B")], []),
    "arched": ([(-1, -1, "B")], []),
    "stern": ([(-1, -1, "B"), (0, -1, "B")], [(0, -1, "B")]),
    "heavy": ([(-1, -1, "B"), (0, -1, "B"), (1, -1, "B")], [(0, -1, "B")]),
    "bushy": ([(-1, -1, "H"), (0, -1, "H"), (1, -1, "H")], [(0, -1, "H")]),
    "soft": ([(0, -1, "H")], []),
}
# noses and mouths relative to the nose / mouth anchors; a "0" at +1 sticks out of the profile
NOSES = {
    "dot": [],
    "button": [(0, 0, "1")],
    "long": [(1, -1, "0"), (1, 0, "0"), (0, 0, "1")],
    "broad": [(-1, 0, "1"), (0, 0, "1")],
    "strong": [(1, -1, "0"), (1, 0, "0")],
    "tip": [(1, 0, "0")],
}
MOUTHS = {
    "small": [(0, 0, "P")],
    "lips": [(-1, 0, "P"), (0, 0, "P")],
    "full": [(-1, 0, "P"), (0, 0, "P"), (1, 0, "Q")],
    "line": [(-1, 0, "D"), (0, 0, "D")],
    "wide": [(-2, 0, "D"), (-1, 0, "D"), (0, 0, "D")],
    "smirk": [(-1, 0, "D"), (0, 0, "D"), (1, -1, "D")],
    "smile": [(-2, -1, "D"), (-1, 0, "D"), (0, 0, "D")],
    "frown": [(-2, 1, "D"), (-1, 0, "D"), (0, 0, "D")],
    "pursed": [(0, 0, "P"), (1, 0, "P")],
    "grin": [(-2, -1, "D"), (-1, 0, "W"), (0, 0, "W"), (1, -1, "D")],      # teeth showing
    "rouge": [(-1, 0, "P"), (0, 0, "Q")],                                  # painted lips in two tones
}
# marks relative to the near-eye top-left
MARKS = {
    "blush": [(-1, 2, "K"), (0, 2, "K")],
    "freckles": [(-1, 2, "F"), (1, 2, "F")],
    "scar": [(1, -2, "S"), (1, -1, "S"), (1, 2, "S"), (1, 3, "S")],
    "wrinkles": [(-1, 1, "1"), (0, 3, "1")],
    "hollow": [(-1, 2, "1"), (0, 3, "1")],
    "gilt": [(-1, 2, "G")],
    "lids": [(-1, 0, "V")],
    "paint": [(-1, 2, "C"), (0, 2, "C"), (1, 2, "C")],
    "tired": [(0, 2, "1"), (1, 2, "1")],
    "mole": [(2, 3, "3")],
}


def _f(shape, eye, brow, nose, mouth, *marks, at=(3, 4), far=3, mouth_at=(5, 7), nose_at=(7, 6)):
    return dict(shape=shape, eye=eye, brow=brow, nose=nose, mouth=mouth, marks=marks, at=at, far=far, mouth_at=mouth_at, nose_at=nose_at)


FACES = {
    "brisa": _f("heart", "open", "thin", "button", "small"),
    "darius": _f("square", "keen", "none", "broad", "line"),
    "leif": _f("oval", "open", "thin", "dot", "smile"),
    "corin": _f("long", "bar", "none", "strong", "line"),
    "ilsa": _f("oval", "winged", "arched", "tip", "smirk"),
    "kaida": _f("diamond", "winged", "arched", "long", "rouge"),
    "ragnar": _f("broad", "keen", "heavy", "broad", "wide", "scar"),
    "halden": _f("square", "heavy", "bushy", "strong", "frown", "hollow"),
    "idris": _f("broad", "calm", "none", "broad", "smile"),
    "varek": _f("square", "keen", "stern", "tip", "smirk"),
    "soraya": _f("long", "doe", "thin", "dot", "rouge", "gilt"),
    "tamsin": _f("round", "doe", "none", "button", "rouge"),
    "wilhelmina": _f("aged", "crinkle", "soft", "long", "smile", "blush"),
    "nerys": _f("heart", "winged", "flat", "tip", "rouge"),
    "tobias": _f("diamond", "narrow", "stern", "tip", "smirk"),
    "pip": _f("child", "wide", "thin", "button", "smile", "freckles"),
    "maren": _f("round", "round", "arched", "button", "pursed", "blush"),
    "ysolde": _f("diamond", "keen", "arched", "tip", "small"),
}

# ------------------------------------------------------------------------------------------------------ beards
BEARDS = {
    "scruff": (4, 12, ["b.........", ".b.......c", "..c.c.c.c.", "...cccc..."]),
    "chinstrap": (4, 11, ["b.........", "bb........", ".bb.......", "..bbb..bbb", "....cccc.."]),
    "boxed": (4, 11, ["a.........", "ab........", "abbb...bbb", ".abbbbbbbc", "..cbbbbbc.", "....ccc..."]),
    "walrus": (4, 11, ["a.........", "a....aaaa.", "abb.a..baa", ".abbbc..bb", ".abbbbbbbc", "..cbbbbc..", "....ccc..."]),
    "braided": (4, 11, ["a.........", "ab........", "abbbbb..ab", ".abbbbbbbc", ".abbbbbbbc", "..cbbbbbc.", "....abbc..", "....tt.t..",
                        "....bc.c.."]),
    "goatee": (4, 13, ["......bb..", "..........", ".....abbc.", "......bc..", ".......c.."]),
}

# ------------------------------------------------------------------------------------------------------ haircuts
# key: front = (x, y, rows) over the face; back = (x, y, rows) behind the head and body; tails = moving parts
HAIR = {
    # high ponytail with a gold tie and a loose strand: the reference cut
    "ilsa": dict(
        front=(2, 2, ["..............", "......aaaa....", "..aaaabbbbbb..", ".abbabbbbbbbbc", "abbttbbbbbbbc.", ".bbttbbbccbbc.",
                      "..bbbbcc....c.", "..bbbc......c.", "...bc.......b.", "...c........c."]),
        tails=[dict(kind="tail", at=(4.5, 6.5), length=13, width=2.4, rest=128, wave=1.6, phase=0.8)]),
    # side-swept pixie: long slanting fringe, cropped nape
    "brisa": dict(
        front=(2, 2, [".......aaa....", ".....aaabbbb..", "...aaabbbbbbb.", "..aabbbbbbabbb.", "..abbbbbbabbbbbc", ".abbbbbbccbbbbbc",
                      ".abbbcc..ccbbbc", ".abbc.......cbc", "aabbc.........c", "ab.cb..........", "b...c.........."])),
    # round volume, tight curls
    "darius": dict(
        front=(2, 0, [".....aa.aa.....", "...aabbabbaa...", "..abbcbbbcbbaa.", ".abbbbbbbbbbbbb", ".abcbbbcbbbcbbc", "aabbbbbbbbbbbbc",
                      "abbbcbbc....cbc", "abcbbbc......c.", "bbbbbc.........", "cbcbc..........", ".bbc...........", "..c............"])),
    # curly top held by a plaited band
    "leif": dict(
        front=(1, 1, ["......aa.aa......", "...aaabbabbaaa...", "..abbcbbbcbbbbaa.", ".aabbbbcbbbbcbbbc", ".abbcbbbbbbbbbbbc",
                      "abddaddaddaddaddc", "aabbbbbccbccbbcbc", "abcbbcc.....cbbc.", "abbbc.........bc.", "bcbbc..........c.",
                      "abbbc............", "bcbcbc...........", "abbcbc...........", ".cbcb............", "..c.c............"])),
    # short side parting, tight at the sides
    "corin": dict(
        front=(3, 2, [".............", ".....aaaaa...", "...aaabbbbbb.", "..abbbbbabbbb.", ".abbbbbabbbbbc", ".abbbbccccbbbc",
                      ".ddbbc.....cc.", ".ddbc.........", "..dc..........", "...d.........."])),
    # swept back off the brow into a heavy plait over the near shoulder
    "kaida": dict(
        front=(2, 1, ["......aaaaa....", "....aaabbbbbb..", "...aabbbbbbbbb.", "..aabbbbbbbbbbb", ".abbbccbbbbbbbc", ".abbbbbccbbbbbc",
                      "abbbbbc....cbbc", "abbbbc.......bc", "abbbc.........c", "abbbc.........c", ".bbbc........b.", ".bbc.........c.",
                      "..cc..........."]),
        tails=[dict(kind="braid", at=(4.0, 9.5), length=17, width=2.5, rest=110, wave=1.5, tie="gold")]),
    # wild mane: a high crown combed back in separate strands, jagged ends, a loose hank flying behind
    "ragnar": dict(
        front=(0, 0, ["..................", "........aaaa......", "......aaaabbbab...", "....aaabbbbbbbbbc.", "...aabbcccbbbcccb.", "..aabbcbbbccc..cc.",
                      ".aabbcbbbbc.......", ".abbcbbccc........", "aabcbbcbbc........", "abbcbccbbc........", "abcbbcbcbc........", "abcbcbbcc.........",
                      ".bcbbcbc..........", "..c.bc.c..........", "....c............."]),
        tails=[dict(kind="tail", at=(3.0, 9.5), length=13, width=2.8, rest=140, wave=1.9, phase=0.2, fork=True)]),
    # slicked back and thinning, long sideburns into the beard
    "halden": dict(
        front=(3, 3, ["....aaaaa....", "..aaabbbbbb..", ".aabbcbbbbb..", ".abbbbcbc....", ".abcbc.......", ".bbbb........",
                      ".cbbc........", "..cbb........", "...cb........"])),
    "idris": dict(front=(3, 3, [])),
    # wavy, parted in the middle, to the shoulder
    "varek": dict(
        front=(1, 2, ["......aaa.aaa...", "....aabbbabbbba.", "...abbbbcbbbbbbb", "..aabccbbbcbbbbc", "..abbbbcbc.ccbbc", ".abbcbcbc.....bc",
                      ".abbbbc.......c.", "aabcbbc.........", "abbbcb..........", "abbcbbc.........", ".abbbcc.........", "..cbbc..........",
                      "...cc..........."]),
        tails=[dict(kind="tail", at=(4.5, 11.0), length=9, width=2.8, rest=126, wave=1.3, phase=0.4, fork=True)]),
    # white locs: separate twisted lengths down the back and one over the shoulder
    "soraya": dict(
        front=(3, 2, ["......aaa.....", "....aaabaaa...", "...aabbbabbaa.", "..aabbbaaabbbb.", "..abbbac..cbbbc", ".abbbac...cbbc.",
                      ".abbac....cbbc.", ".abbc......bb..", ".abbc.....cbc..", ".abbc.....cb...", ".abc......c....", ".abc..........."]),
        tails=[dict(kind="braid", at=(4.0, 8.0), length=19, width=1.7, rest=116, wave=0.9),
               dict(kind="braid", at=(5.0, 10.0), length=20, width=1.7, rest=98, wave=0.7),
               dict(kind="braid", at=(6.5, 11.0), length=14, width=1.4, rest=90, wave=0.6),
               dict(kind="braid", at=(5.5, 13.0), length=10, width=1.1, rest=80, wave=0.8, front=True, tie="gold")]),
    # parted and drawn back under a band into a low side bun with a gold pin, one ringlet below it
    "tamsin": dict(
        front=(0, 0, ["................", "................", "................", ".......aaaaa....", ".....aabbbbbbb..",
                      "....abbbbabbbbb.", "...abbbbbabbbbbc", "...abbbbbcc.cbbc", "..aabbbc......c.", ".aabbbbc........",
                      "aabbcbbc........", "abbtbbbc........", "abbbbbc.........", ".cbbbc..........", "..ccc...........",
                      "................"]),
        tails=[dict(kind="lock", at=(3.0, 13.0), length=7, width=1.2, rest=100)]),
    "wilhelmina": dict(
        front=(4, 5, ["....aaaa..", "..aabbbbb.", ".abbc..cbb", ".bc......c", ".b........"]),
        tails=[dict(kind="braid", at=(5.0, 13.0), length=9, width=1.6, rest=88, front=True, tie="moss"),
               dict(kind="braid", at=(13.0, 14.0), length=7, width=1.4, rest=84, front=True, tie="moss")]),
    # a thick side braid tied in teal, a band across the brow
    "nerys": dict(
        front=(2, 2, ["......aaaa.....", "....aabbbbbb...", "...abbbbcbbbbb.", "..abbbcbbbbbbbb", "..rrrrrrrrrrrrr", ".abbbc..ccbbbc.",
                      "abbbc......cbc.", "abbc.......cb..", "abc.........b..", ".bc.........c..", ".c.............", "..............."]),
        tails=[dict(kind="braid", at=(4.0, 12.5), length=10, width=1.8, rest=110, wave=1.0, phase=1.6, front=True, tie="teal")]),
    # shaggy, the long fringe falling over the far eye
    "tobias": dict(
        front=(1, 1, ["..........a.......", ".....a..aaab..a...", "..a..aaaabbbaab...", "...aaabbbbbbbbbbb.", "..aabbbbbabbbbbbbb", "a.abbbbbabbbbbbbbc",
                      ".aaabbbcbbbbcbbbbc", "..abbbc.cbbbc.cbbc", "aaabbc......cbbbc.", ".abbc........cbc..", "..abcbc.......c...", "aabc.bc...........",
                      "..bc..c...........", ".c.c..............", "..................."])),
    # a big tousled mop with a cowlick
    "pip": dict(
        front=(1, 0, [".........a.......", "........ab.......", "....a..aab..a....", "...aaaaabbaaaa.a.", "..aabbbbbbbbbbaa.", ".aabbbbabbbbabbbb",
                      ".abbbbbbbbbbbbbbc", "aabbcbbbacbbbcbbc", "abbbc.cbc..cb.cb.", ".abc.......c...c.", ".bbc.............", "..cb.............",
                      "...c............."])),
    # blunt bob with a straight fringe, flaring at the chin
    "maren": dict(
        front=(2, 2, [".....aaaaa.....", "...aaabbbbbb...", "..aabbbbbbbbbb.", ".aabbbbbbbbbbbb", ".aabbbbbbbbbbbbc", ".abbbbbbbbbbbbbc",
                      ".abbbbccccccccbc", ".abbbc.......abc", ".abbbc.......abc", "..abbbc......abc", "..abbbbc.....bbc", "...abbbbc....bc.",
                      "....abbbbc..bc..", ".....cbbbbc.c...", ".......cccc....."])),
    # tall swept quiff, close sides, one long lock by the cheek
    "ysolde": dict(
        front=(3, 0, ["........aaa..", "......aaaaaa.", "....aaabbbbba", "...aabbbbbbbb", "..aabbbbbbccc", "..abbbbbbcc..", ".abbbbccccc..",
                      ".ccbbc.......", ".cccbc.......", ".cccbc.......", "..ccc........", "..cc........."])),
}


VEILED = ("tobias",)                       # a fringe that is meant to fall over the far side of the face
OPEN_PROFILE = ("soraya", "wilhelmina", "tamsin", "kaida")      # nothing hangs over the front of the face
BRISTLING = ("pip", "tobias", "darius", "leif", "ragnar", "brisa")     # curls, spikes and cowlicks keep their points
FEMALE = ("brisa", "ilsa", "kaida", "soraya", "tamsin", "wilhelmina", "nerys", "maren", "ysolde")
