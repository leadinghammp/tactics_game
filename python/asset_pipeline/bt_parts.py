#!/usr/bin/env python3
"""bt_parts.py - named body, hair, eye, mouth and stance types to build new characters from, and a preview sheet of them.

    python bt_parts.py [out.png]        default: graphics/new_character/cast_v13/parts_preview.png

The types come from a study of proportions and parts in reference packs (markdown/CHARACTER_REFERENCE_NOTES.md); every shape
here is drawn by us.  A new character picks BODY_TYPES[...] for its figure, a hair key, an eye and a mouth for bt_looks._f and a
stance from STANCES.  Nothing here changes the existing cast.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pngio import save_png                    # noqa: E402
import bt_core as core                        # noqa: E402
import bt_figures as figures                  # noqa: E402
import bt_looks as looks                      # noqa: E402

BODY_TYPES = {
    "feminine": figures._f(**figures.FEMININE),
    "masculine": figures._f(**figures.MASCULINE),
    "brute": figures.FIGURES["ragnar"],
    "strong woman": figures.FIGURES["brisa"],
    "athletic": figures.FIGURES["maren"],
    "tall and slim": figures.FIGURES["ysolde"],
    "lean": figures.FIGURES["corin"],
    "wiry": figures.FIGURES["tobias"],
    "old": figures.FIGURES["wilhelmina"],
}

# haircuts no current character wears (grids on the 18 x 22 head canvas of bt_heads)
HAIR_TYPES = {
    "topknot": dict(front=(3, 1, ["....aaa.......", "...abbbc......", "...abbbc......", "....tt........", "..aaabbbbbb...",
                                  ".abbbbbbbbbbc.", ".abbbcc...cbc.", ".abbc.........", ".dbc..........", ".dc..........."])),
    "round bun": dict(front=(1, 0, ["..aaaa..........", ".aabbbbc........", "aabbbbbbc.......", "abbbbbbbcaaaa...", "abbbbbbcabbbbb..",
                                    ".cbbbbcabbbbbbbc", "..ccccabbbbbbbbc", "....abbbbcc.cbbc", "....abbc......c.", "....abc.........",
                                    "....bc.........."])),
    "crowned bob": dict(front=(2, 0, ["......t..t..t..", "......tttttttt.", "....aabbbbbbbb.", "..aabbbbbbbbbbb.", ".aabbbbbbbbbbbbc",
                                      ".abbbbcccccccbbc", ".abbbc.......abc", ".abbbc.......abc", "..abbbc......abc",
                                      "..abbbbc.....bbc", "...abbbbc....bc.", "....cccc........"])),
    # tight rows over the crown (alternating tones make the partings), three short braids behind
    "braided rows": dict(front=(2, 2, ["......ada......", "....adadadada..", "...dadadadadada", "..adadadadadada", "..dadadadc.cada",
                                        ".adadad......d.", ".dadad.........", ".adad..........", "..da..........."]),
                         tails=[dict(kind="braid", at=(4.0, 8.0), length=12, width=1.5, rest=122, wave=0.8),
                                dict(kind="braid", at=(4.5, 10.0), length=13, width=1.5, rest=104, wave=0.7),
                                dict(kind="braid", at=(6.0, 11.0), length=9, width=1.3, rest=92, wave=0.6)]),
    # a high bun held by two gold pins and an accent ribbon, one lock left loose
    "ornamented bun": dict(front=(2, 0, ["..t.aaaa.......", "...tabbbba.....", "...abbbbbbt....", "....rrrrr.t....", "...aabbbbbbbb..",
                                          "..abbbbbabbbbb.", ".abbbbbbbbbbbbc", ".abbbcc..cbbbbc", ".abbc.......cc.", ".abc...........",
                                          "..bc..........."]),
                           tails=[dict(kind="lock", at=(4.0, 10.0), length=9, width=1.2, rest=96)]),
    "long sheet": dict(front=looks.HAIR["soraya"]["front"],
                       tails=[dict(kind="sheet", at=(5.0, 9.0), length=21, width=7.0)]),
}
# haircuts the cast already wears, by name
HAIR_WORN = {"high ponytail": "ilsa", "locs": "soraya", "side braid": "nerys", "low side bun": "tamsin", "pixie": "brisa",
             "bob": "maren", "quiff": "ysolde", "plait": "kaida", "mane": "ragnar", "curls": "darius", "waves": "varek", "shaggy": "tobias"}

EYE_TYPES = ("open", "doe", "winged", "narrow", "keen", "heavy", "wide", "calm", "crinkle", "bar", "round")
MOUTH_TYPES = ("small", "lips", "rouge", "line", "wide", "smirk", "smile", "frown", "pursed", "grin")

# ready stances, named for what they say about the person (copied from characters that use them)
STANCES = {"duellist": "ilsa", "hand on hip": "kaida", "at ease": "soraya", "guard, shield out": "darius", "spear upright": "brisa",
           "squat, weapon low": "ragnar", "low prowl": "tobias", "boy, hip cocked": "pip", "bow held high": "ysolde",
           "leaning on a staff": "wilhelmina"}


def _spec(key, body, hair="brisa", shape="oval", eye="open", mouth="small", female=False, colour="h_brown"):
    looks.FACES[key] = looks._f(shape, eye, "thin", "button", mouth)
    looks.HAIR[key] = HAIR_TYPES.get(hair) or looks.HAIR[HAIR_WORN.get(hair, hair)]
    if female and key not in looks.FEMALE:
        looks.FEMALE = looks.FEMALE + (key,)
    return dict(key=key, title=key, body=body, skin="tan", eyes="forest", hair=(key, colour), torso="slate",
                arms=[(0.6, "slate"), (1.0, "tan")], hands="tan", legs=[(0.7, "sand"), (1.0, "leather")], trim="sand", belt="leather",
                skirt=("tunic", "slate") if female else None, hem="sand")


def preview(out):
    from PIL import Image, ImageDraw, ImageFont
    import bt_paint as pt
    import bt_moves as mv
    font = ImageFont.truetype("arial.ttf", 14)
    base = core.F(0, 0, (102, .9), (74, .9), (100, .99), (78, .99), wv=False)
    base.update(lag_head=0, bob=0, rest=0, who="ilsa")

    def shot(spec, pose, w, h):
        frame, info = pt.render(spec, pose, 0.0, 0.0, dict(noshadow=False, noweapon=True))
        return Image.fromarray(frame), info

    def tile(frame, left, top, w, h, k, title):
        cell = Image.new("RGBA", (w, h), (62, 54, 80, 255))
        cell.alpha_composite(frame.crop((left, top, left + w, top + h)))
        big = cell.resize((w * k, h * k), Image.NEAREST).convert("RGB")
        ImageDraw.Draw(big).text((4, 2), title, fill=(255, 226, 150), font=font)
        return big

    def head_tile(spec, title, w=26, h=28, k=6):
        frame, info = shot(spec, base, w, h)
        cells = [q for n, px in info["layers"] if n == "head" for q in px]
        cx = (min(q[0] for q in cells) + max(q[0] for q in cells)) // 2
        cy = min(q[1] for q in cells)
        return tile(frame, cx - w // 2, cy - 8, w, h, k, title)

    rows = []
    row = []
    for name, f in BODY_TYPES.items():
        key = f"body.{name}"
        woman = name in ("feminine", "strong woman", "athletic", "tall and slim", "old")
        body = "knight." + key
        core.BODIES[body] = figures.build("knight", f)
        frame, _ = shot(_spec(key, body, "pixie" if woman else "waves", female=woman), base, 0, 0)
        row.append(tile(frame, core.ANCHOR_X - 20, core.GROUND - 66, 40, 70, 5, name))
    rows.append(("body types, same template", row))
    row = []
    for name, who in STANCES.items():
        import bt_cast
        spec = dict(bt_cast.BY_KEY[who])
        frame, _ = shot(spec, mv.M[who]["idle"][0], 0, 0)
        row.append(tile(frame, core.ANCHOR_X - 26, core.GROUND - 66, 56, 70, 4, name))
    rows.append(("stances (shown on the character that uses each)", row))
    row = [head_tile(_spec(f"hair.{n}", "lithe", n, female=n not in ("topknot", "braided rows", "mane", "curls", "waves", "shaggy")), n)
           for n in list(HAIR_TYPES) + list(HAIR_WORN)]
    rows.append((f"hair types (the first {len(HAIR_TYPES)} are not worn by anyone)", row[:9]))
    rows.append(("", row[9:]))
    rows.append(("eye types", [head_tile(_spec(f"eye.{n}", "lithe", "pixie", eye=n), n, 20, 22, 9) for n in EYE_TYPES]))
    rows.append(("mouth types", [head_tile(_spec(f"mouth.{n}", "lithe", "pixie", mouth=n), n, 20, 22, 9) for n in MOUTH_TYPES]))
    width = max(sum(t.width + 6 for t in r) for _, r in rows)
    height = sum(max(t.height for t in r) + (22 if title else 6) for title, r in rows)
    img = Image.new("RGB", (width, height), (30, 26, 44))
    d = ImageDraw.Draw(img)
    y = 0
    for title, r in rows:
        if title:
            d.text((4, y + 3), title, fill=(255, 255, 255), font=font)
            y += 22
        else:
            y += 6
        x = 0
        for t in r:
            img.paste(t, (x, y))
            x += t.width + 6
        y += max(t.height for t in r)
    save_png(img, out)
    print(img.size, "->", out)


if __name__ == "__main__":
    default = Path(__file__).resolve().parent.parent / "graphics" / "new_character" / "cast_v13" / "parts_preview.png"
    preview(Path(sys.argv[1]) if len(sys.argv) > 1 else default)
