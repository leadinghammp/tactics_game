#!/usr/bin/env python3
"""bt_style.py - the render law (ART_STYLE.md v0.3): four tones per material (highlight rim, base, shade band, line), light from the
top left, highlight rims on hair, metal and blades only, cast shadows between layers, coloured lines with ink kept for the shadow
side of the silhouette, no lone pixels of a tone, and a colour budget per character.

Layers hand over either a fixed colour (r, g, b) - faces, buckles, authored detail - or a material request mat(name, bias), whose
tone comes from the shape of the layer here.
"""
from __future__ import annotations

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (-1, 1), (1, -1), (-1, -1))

SKINS = ("pale", "fair", "tan", "brownskin", "deepskin")
METALS = ("steel", "silver", "darksteel", "bluesteel", "ice", "gold", "brass")


def hx(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


INK = hx("#221C33")
# the darkest shade of each material that is still its own colour (master palette); ink only where nothing darker exists
LINE = {
    "pale": "#774352", "fair": "#774352", "tan": "#5E2337", "brownskin": "#42183D", "deepskin": "#42183D",
    "royal": "#1E3381", "navy": "#1E3381", "teal": "#1F4148", "forest": "#1F4148", "moss": "#1F4148", "green": "#1F4148",
    "crimson": "#5E2337", "red": "#571B2C", "rust": "#571B2C", "leather": "#571B2C", "darkleather": "#42183D", "wood": "#571B2C",
    "hide": "#42183D", "sand": "#864130", "saffron": "#864130", "gold": "#864130", "brass": "#7F292D", "cream": "#7C757D",
    "white": "#5E5764", "sky": "#465862", "ice": "#465862", "plum": "#42183D", "violet": "#42183D", "charcoal": "#353743",
    "slate": "#353743", "steel": "#353743", "silver": "#4C5163", "darksteel": "#353743", "bluesteel": "#353743",
    "h_copper": "#7F292D", "h_auburn": "#571B2C", "h_brown": "#571B2C", "h_darkred": "#42183D", "h_chestnut": "#571B2C",
    "h_black": "#221C33", "h_blond": "#864130", "h_teal": "#1F4148", "h_white": "#5E5764", "h_ice": "#7C757D", "h_grey": "#5E5764",
    "h_red": "#7F292D", "fx": "#9A9395", "dust": "#7C757D", "fx_gold": "#A63845", "fx_arcane": "#6C2059", "fx_blue": "#1E3381",
    "fx_ice": "#465862", "fx_green": "#1F4148",
}


def mat(name, bias=0, form=None):
    """A material request.  form: the tone step already known from the shape's own cross-section (-1 lit, 0 base, 1 shade);
    without it the law reads the shade from the edges of the layer."""
    return (name, bias) if form is None else (name, bias, form)


def is_mat(v):
    return isinstance(v[0], str)


def form(v, lit=0.42, dark=-0.22):
    """Tone step across a rounded form: v runs from -1 (away from the light) to 1 (toward it)."""
    return -1 if v > lit else (1 if v < dark else 0)


def luma(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


class Law:
    def __init__(self, ramps):
        self.M = ramps
        self.line_of = {}
        self.darker = {}
        self.deep = {}
        self.line_of[INK] = INK
        for i in range(4):                      # a colour belongs to the material in which it is the lightest tone
            for name, ramp in ramps.items():
                c = ramp[i]
                self.line_of.setdefault(c, hx(LINE.get(name, "#221C33")))
                self.deep.setdefault(c, ramp[-1])
        for ramp in ramps.values():
            for i, c in enumerate(ramp):
                self.darker.setdefault(c, ramp[min(len(ramp) - 1, max(i + 1, 1))])
        self.soft = {}                      # the lighter outline used on the side that faces the light
        self.soft[INK] = INK
        for i in range(4):
            for name, ramp in ramps.items():
                c = ramp[i]
                clear = luma(c) - luma(ramp[-1]) > 34 and ramp[-1] != INK
                self.soft.setdefault(c, ramp[-1] if clear else hx(LINE.get(name, "#221C33")))
        self.lines = {INK} | {hx(v) for v in LINE.values()} | set(self.soft.values())

    # -------------------------------------------------------------------------------------------- tones from shape
    def shade_layer(self, px):
        """px {p: colour | mat} -> {p: colour}. Shade band on the lower and right edge, highlight rim on the upper left edge
        of shiny materials; a tone that ends up on a single pixel returns to base."""
        mask = px
        thick = len(mask) > 44
        broad = len(mask) > 60
        tone = {}
        for (x, y), v in px.items():
            if not is_mat(v):
                continue
            if len(v) == 3:                                         # the shape knows its own light and shade
                name, bias, step = v
                base = 0 if name in SKINS else 1
                tone[(x, y)] = max(0, min(3, base + step + bias))
                continue
            name, bias = v

            def out(dx, dy):
                return (x + dx, y + dy) not in mask
            shade = out(1, 0) or out(0, 1) or (thick and out(1, 1))
            deep_band = shade or (broad and name not in SKINS and out(2, 0))
            rim = not deep_band and (out(0, -1) or out(-1, -1))
            if name in SKINS:
                t = 1 if shade else 0
            elif name in METALS or name.startswith("h_"):
                t = 0 if rim else (2 if deep_band else 1)
            else:                                                   # cloth and leather: a lit rim only on broad forms
                t = 2 if deep_band else (0 if broad and rim and out(0, -1) else 1)
            tone[(x, y)] = max(0, min(3, t + bias))
        flat = {}
        for p, t in tone.items():                                      # clusters only: a lone tone goes back to base
            name, bias = px[p][0], px[p][1]
            base = 0 if name in SKINS else 1
            if not name.startswith("h_"):
                base = max(0, min(3, base + bias))
            if t != base and not any(tone.get((p[0] + dx, p[1] + dy)) == t and px[(p[0] + dx, p[1] + dy)][0] == name for dx, dy in N8):
                t = base
            flat[p] = t
        out_ = {}
        for p, v in px.items():
            if is_mat(v):
                out_[p] = self.M[v[0]][flat[p]]
            else:
                out_[p] = v
        return out_

    # -------------------------------------------------------------------------------------------- stacking
    def compose(self, layers):
        """[(name, {p: colour | mat}, ring)] back to front -> (canvas {p: colour}, set of line pixels)."""
        canvas, owner, order, lines, outer = {}, {}, {}, set(), set()
        shaped = set()                                      # pixels whose tone came from a shape, not placed by hand
        casters = ("head", "beard", "arm_near", "shield")
        receivers = ("torso", "skirt", "mantle", "cape", "fur", "scarf")
        for i, (name, px, ring) in enumerate(layers):
            asked = {p for p, v in px.items() if is_mat(v)}
            px = self.shade_layer(px)
            if name in casters:                                        # a soft shadow on whatever lies just below this layer
                for (x, y) in px:
                    for q in ((x, y + 2), (x + 1, y + 2)):
                        if q in canvas and q not in px and q not in lines and order.get(q, -1) >= 0 and owner[q] in receivers:
                            canvas[q] = self.darker.get(canvas[q], canvas[q])
                            order[q] = -1
            if name == "skirt":                                        # the hem throws a band of shadow on the legs
                for (x, y) in px:
                    for q in ((x, y + 1), (x, y + 2), (x, y + 3)):
                        if q in canvas and q not in px and q not in lines and order.get(q, -1) >= 0 and owner[q].startswith("leg"):
                            canvas[q] = self.darker.get(canvas[q], canvas[q])
                            order[q] = -1
            if ring:
                strong = name.startswith(("arm", "head", "weapon", "shield", "bow", "fist", "offhand"))
                for p, c in px.items():
                    for dx, dy in N4:
                        q = (p[0] + dx, p[1] + dy)
                        if q in px:
                            continue
                        if q not in canvas:                             # the silhouette: one dark ink, all the way round
                            canvas[q] = INK
                            owner[q], order[q] = name, i
                            lines.add(q)
                            outer.add(q)
                        elif ring != "outer" and q not in lines and owner[q] != name:
                            under = canvas[q]
                            # inside the figure a line only where the two forms would otherwise merge
                            if abs(luma(c) - luma(under)) < (62 if strong else 34):
                                tint = self.line_of.get(c, INK)
                                if luma(under) - luma(tint) < 22:        # no contrast left against what lies below: ink
                                    tint = INK
                                canvas[q] = tint
                                lines.add(q)
                                order[q] = -1
            for p, c in px.items():
                canvas[p] = c
                owner[p], order[p] = name, i
                lines.discard(p)
                outer.discard(p)
                if p in asked and name not in UNTIDIED:
                    shaped.add(p)
                else:
                    shaped.discard(p)
        crisp(canvas, lines)
        tidy(canvas, lines, owner, shaped)
        self.tint(canvas, outer & lines)
        return canvas, lines

    def tint(self, canvas, outer):
        """Colour every silhouette pixel from the figure pixel it borders: that material's darkest own shade underneath and
        behind, a lighter shade of it on the side facing the light (above or to the left of the form)."""
        new = {}
        for x, y in outer:
            near = []
            for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):         # the neighbour below or to the right: we are on the lit side
                q = (x + dx, y + dy)
                if q in canvas and q not in outer:
                    near.append((dx + dy < 0, canvas[q]))
            if not near:
                continue
            shaded_side = [c for s, c in near if s]
            if shaded_side:                                            # under or behind a form: the darkest of its shades
                c = min(shaded_side, key=luma)
                new[(x, y)] = self.line_of.get(c, c if c in self.lines else INK)
            else:
                c = min((c for _, c in near), key=luma)
                new[(x, y)] = self.soft.get(c, c if c in self.lines else INK)
        canvas.update(new)


UNTIDIED = ("weapon", "offhand", "bow", "shield", "head", "eyes")          # small drawn objects keep every pixel


def tidy(canvas, lines, owner, shaped):
    """Clean clusters: a shaded pixel whose colour none of its four neighbours shares joins the commonest colour of its own
    layer beside it (two passes, so a diagonal chain of single pixels collapses too)."""
    for _ in range(2):
        swaps = {}
        for p in sorted(shaped):
            if p not in canvas or p in lines:
                continue
            c = canvas[p]
            near = [(p[0] + dx, p[1] + dy) for dx, dy in N4]
            if any(canvas.get(q) == c for q in near):
                continue
            same = [canvas[q] for q in near if q in canvas and q not in lines and owner.get(q) == owner.get(p) and q not in swaps]
            if not same:
                continue
            best = max(set(same), key=lambda k: (same.count(k), k))
            swaps[p] = best
        canvas.update(swaps)


def crisp(canvas, lines):
    """Pixel-perfect lines: drop a line pixel that only doubles a stair step (it joins one horizontal and one vertical line
    neighbour and the diagonal between them is not line), as long as that never lays a fill pixel bare. One at a time, because
    each removal changes its neighbours."""
    for _ in range(5):
        changed = False
        for p in sorted(lines, key=lambda k: (k[1], k[0])):
            if p not in lines:
                continue
            x, y = p
            n = [d for d in N4 if (x + d[0], y + d[1]) in lines]
            if len(n) != 2 or n[0][0] == n[1][0] or n[0][1] == n[1][1] or (x + n[0][0] + n[1][0], y + n[0][1] + n[1][1]) in lines:
                continue
            rest = [canvas.get((x + d[0], y + d[1])) for d in N4 if d not in n]
            if all(c is None for c in rest):
                del canvas[p]
            elif all(c is not None for c in rest):
                canvas[p] = rest[0]
            else:
                continue
            lines.discard(p)
            changed = True
        if not changed:
            return


# ------------------------------------------------------------------------------------------------------ clean straight lines
STEPS = [(1, 0), (4, 1), (3, 1), (2, 1), (3, 2), (1, 1), (2, 3), (1, 2), (1, 3), (1, 4), (0, 1)]
ALL_STEPS = sorted({(sx * a, sy * b) for a, b in STEPS for sx in (1, -1) for sy in (1, -1)})


def snap_step(deg):
    """The clean slope closest to an angle: runs of equal length, so a blade never wobbles."""
    import math
    t = math.radians(deg)
    return max(ALL_STEPS, key=lambda s: (s[0] * math.cos(t) + s[1] * math.sin(t)) / math.hypot(*s))


def step_angle(step):
    import math
    return math.degrees(math.atan2(step[1], step[0]))


def run(origin, step, a, b):
    """Pixels of a straight clean line from distance a to distance b (measured along the line) from origin."""
    import math
    dx, dy = step
    major = max(abs(dx), abs(dy))
    minor = min(abs(dx), abs(dy))
    k = major / math.hypot(dx, dy)
    ox, oy = int(math.floor(origin[0])), int(math.floor(origin[1]))
    out = []
    for i in range(int(round(a * k)), int(round(b * k)) + 1):
        j = (abs(i) * minor + major // 2) // major * (1 if i >= 0 else -1)
        if abs(dx) >= abs(dy):
            out.append((ox + i * (1 if dx > 0 else -1), oy + j * (1 if dy > 0 else -1 if dy < 0 else 0)))
        else:
            out.append((ox + j * (1 if dx > 0 else -1 if dx < 0 else 0), oy + i * (1 if dy > 0 else -1)))
    return out


def side(step):
    """One-pixel offset toward the shadow side of a line."""
    return (0, 1) if abs(step[0]) >= abs(step[1]) else (1, 0)


def budget(frames, limit, protect):
    """Merge the least used colours into their nearest neighbour until the figure uses at most `limit` colours.
    frames: list of canvases {p: colour}. Returns the colour map applied."""
    from collections import Counter
    use = Counter()
    for c in frames:
        use.update(c.values())

    def dist(a, b):
        r = (a[0] + b[0]) / 2.0
        d = [a[i] - b[i] for i in range(3)]
        return (2 + r / 256) * d[0] ** 2 + 4 * d[1] ** 2 + (2 + (255 - r) / 256) * d[2] ** 2
    table = {}
    while len(use) > limit:
        cands = [c for c in use if c not in protect]
        if not cands:
            break
        _, src, dst = min((use[c] ** 0.6 * dist(c, o), c, o) for c in cands for o in use if o != c)
        use[dst] += use.pop(src)
        for k, v in list(table.items()):
            if v == src:
                table[k] = dst
        table[src] = dst
    return table
