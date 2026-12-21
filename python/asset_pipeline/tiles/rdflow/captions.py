"""Captions for the nature tiles. Every object shares RENDER and every ground shares GROUND, which is what keeps
the set in one style. Palette locks name master-palette families; the tileset build remaps them per biome."""
import json
from pathlib import Path

MASTER = json.loads((Path(__file__).resolve().parents[3] / "graphics" / "master_palette.json").read_text())

FRAME = ("It stands upright, seen from a high three-quarter view from the front, centred in the frame and filling "
         "most of its height. The whole subject is visible with a clear margin on every side and nothing cut off. "
         "The background is transparent. ")
RENDER = ("A dark teal outline surrounds the silhouette. The shading is hard cel shading in four clear steps, with "
          "large chunky clusters of tone and no fine noise. Light comes from the upper left, so the upper left "
          "surfaces are brightest and the lower right surfaces fall into deep shadow. The palette is limited to a "
          "few deep teal greens, a fresh leaf green highlight and warm reddish browns.")
GROUND = ("The view looks straight down from above and the surface fills the whole frame edge to edge, evenly, with "
          "the same density in every corner and no single focal point, no border and no horizon. The rendering has "
          "no outline, soft low contrast shading in three or four close steps and small calm clusters of tone. "
          "Light comes from the upper left. ")


def palette_of(a):
    out = []
    for fam, idx in a["palette"]:
        out += [MASTER[fam][i] for i in idx]
    return out


ALL = range(5)
LEAFY = [("jade", ALL), ("umber", [1, 2, 3, 4]), ("ink", [7])]


def obj(subject, palette=LEAFY, render=RENDER, **kw):
    return dict(caption=f"{subject} {FRAME}{render}", palette=palette, **kw)


def ground(subject, palette, **kw):
    return dict(caption=f"{subject} {GROUND}", palette=palette, opaque=True, **kw)


ASSETS = {
    "oak": obj("A single broad old oak tree. The crown is wide and round, made of five or six big billowing lobes of "
               "leaves, deep teal green below and fresh leaf green on top, with dark gaps between the lobes. The crown "
               "takes up the upper three quarters of the tree. Below it a short thick trunk in warm reddish brown "
               "splits into two heavy boughs and widens into roots at the base."),
    "pine": obj("A single tall fir tree. Its crown is a narrow pointed cone built from six drooping tiers of needled "
                "boughs, each tier wider than the one above, fresh green along the top of each bough and deep teal "
                "shadow underneath. The boughs have jagged ragged tips. A very short reddish brown trunk shows below "
                "the lowest tier."),
    "bush": obj("A single low round bush of dense leaves, wider than it is tall. It is made of four or five bulging "
                "clumps of small leaves, fresh leaf green on top and deep teal green underneath, with a few dark "
                "hollows between the clumps. It sits flat on its base with no trunk showing."),
    "grass": ground("Short meadow grass covers the ground. Many small tufts of blades lean slightly to the right, "
                    "mid teal green with slightly lighter tips and slightly darker roots, packed closely so that "
                    "almost no soil shows.", [("jade", [0, 1, 2, 3])]),
}

STONE_RENDER = ("A dark outline surrounds the silhouette. The shading is hard cel shading in four clear steps, with "
                "large chunky facets of tone and no fine noise. Light comes from the upper left, so the upper left "
                "faces are brightest and the lower right faces fall into deep shadow. The palette is limited to a few "
                "cool blue greys from pale to nearly black.")
STONE = [("slate", ALL), ("ink", [7])]
SNOWY = [("slate", ALL), ("ink", [0, 1, 2, 7])]
REEDY = [("jade", ALL), ("gold", [1, 2, 3, 4]), ("umber", [3, 4]), ("ink", [7])]

ASSETS.update({
    "willow": obj("A single pollarded willow tree. A short squat knobbly trunk in warm reddish brown ends in a swollen "
                  "head, and from that head a heavy mop of long thin leafy withies arcs up and droops down on all sides "
                  "like a fountain, fresh leaf green on top and deep teal green in the hanging strands."),
    "apple": obj("A single small orchard apple tree. The crown is a compact dome of three or four leafy lobes, fresh "
                 "leaf green on top and deep teal underneath, dotted with a handful of round red apples. A slim crooked "
                 "trunk in warm reddish brown leans slightly to the left beneath it.",
                 palette=LEAFY + [("ember", [1, 2])]),
    "reeds": obj("A clump of tall marsh reeds and cattails. A fan of long narrow blades in teal green rises from one "
                 "base and spreads outward, and between the blades stand five straw gold stalks topped with fat oval "
                 "brown seed heads.", palette=REEDY),
    "boulders": obj("A loose cluster of four weathered boulders lying together on flat ground, one large and three "
                    "smaller, each a rounded angular lump of cool grey stone with cracked faces.", STONE, STONE_RENDER),
    "crag": obj("A tall jagged crag of bare rock with three sharp peaks, the middle peak highest. Steep broken faces "
                "of cool blue grey stone run down from each peak, split by dark gullies, and fallen blocks lie at its "
                "wide base.", STONE, STONE_RENDER),
    "snowcrag": obj("A tall jagged mountain crag with three sharp peaks, the middle peak highest. Bright white snow "
                    "caps each peak and runs down the gullies, and below the snow steep broken faces of cool blue grey "
                    "stone drop to a wide base.", SNOWY, STONE_RENDER),
    "menhir": obj("A single ancient standing stone, a tall narrow slab of rough grey rock leaning very slightly, with "
                  "a chipped top, a long crack down its face and two smaller stones at its foot.", STONE, STONE_RENDER),
    "hill": obj("A low grassy knoll, a smooth broad mound much wider than it is tall, covered in short grass that is "
                "fresh leaf green on its sunlit crown and deep teal green down its shaded right side, with a few tufts "
                "breaking the outline.", palette=[("jade", ALL), ("ink", [7])]),
    "field": ground("A ripe crop field with straight horizontal furrows. Rows of short golden wheat stalks run from the "
                    "left edge to the right edge, separated by thin darker orange lines of shaded soil.",
                    [("gold", [1, 2, 3])]),
    "road": ground("Packed earth of a country track. The surface is warm brown dirt with soft lighter dry patches and "
                   "scattered tiny pebbles, each with a small shadow.", [("umber", [0, 1, 2])]),
    "sand": ground("A beach of pale shingle. Small rounded pebbles of warm light grey lie packed closely on pale sand, "
                   "each with a slightly darker underside.", [("ink", [1, 2, 3, 4])]),
    "bog": ground("Wet peat bog. Dark reddish brown mud is broken by irregular soft clumps of lighter brown moss and "
                  "thin seams of darker wet earth.", [("umber", [1, 2, 3, 4])]),
    "snow": ground("Fresh snow on level ground. The surface is bright off white with broad shallow drifts marked by soft "
                   "pale grey curved shadows.", [("ink", [0, 1, 2])]),
    "water": ground("A close view of a lake surface covered all over with dozens of small identical wavelets. Each "
                    "wavelet is a short horizontal dash of lighter blue with a short dash of darker blue just beneath it, "
                    "and the dashes are scattered evenly in staggered rows over medium blue water, as dense at the top as "
                    "at the bottom, like a repeating pattern on cloth.", [("cerulean", [1, 2, 3])]),
    "shallows": ground("A close view of clear shallow water covered all over with a net of thin wavy lighter lines, like "
                       "sunlight rippling on the bed of a stream. The cells of the net are small and even, blue green "
                       "inside, as dense at the top as at the bottom, like a repeating pattern on cloth.",
                       [("cerulean", [0, 1, 2])]),
    "rockground": ground("Bare mountain bedrock. Flat irregular plates of cool blue grey stone fit together, separated "
                         "by thin darker cracks, with a little grit on their surfaces.", [("slate", [1, 2, 3])]),
})

WOOD_RENDER = ("A dark outline surrounds the silhouette. The shading is hard cel shading in four clear steps, with large "
               "chunky clusters of tone and no fine noise. Light comes from the upper left. The palette is limited to "
               "muted warm browns and cool greys.")
ASSETS["crates"] = obj("A small stack of medieval cargo: two square wooden crates made of brown planks, one on top of "
                       "the other, with a stout oak barrel bound by two grey iron hoops standing beside them on the right.",
                       [("umber", ALL), ("slate", [1, 2, 3]), ("ink", [7])], WOOD_RENDER)

# ─── structures ─────────────────────────────────────────────────────────────
MASONRY_RENDER = ("A dark outline surrounds the silhouette. The shading is hard cel shading in four clear steps, with "
                  "large chunky clusters of tone and no fine noise. Light comes from the upper left, so the left faces "
                  "are brighter and the right faces fall into shadow. ")
ASSETS.update({
    "house_tile": obj("A single small medieval village cottage. A steep roof of overlapping red clay tiles in neat rows "
                      "covers the upper half, with a ridge line along the top and deep shadow under the eaves. Below it "
                      "the walls are pale plaster crossed by dark brown timber beams, with an arched brown plank door in "
                      "the middle of the front and one small dark window beside it.",
                      [("ember", ALL), ("ink", [0, 1, 2, 3, 7]), ("umber", [1, 2, 3, 4])],
                      MASONRY_RENDER + "The palette is limited to brick reds, pale warm greys and dark browns."),
    "house_thatch": obj("A single small medieval peasant cottage. A thick shaggy roof of golden straw thatch covers the "
                        "upper half, rounded at the ridge and ragged along the eaves, with deep shadow beneath it. Below "
                        "it the walls are pale plaster crossed by dark brown timber beams, with a low brown plank door in "
                        "the middle of the front and one small dark window beside it.",
                        [("gold", ALL), ("ink", [0, 1, 2, 3, 7]), ("umber", [1, 2, 3, 4])],
                        MASONRY_RENDER + "The palette is limited to straw golds, pale warm greys and dark browns."),
    "fort": obj("A single squat medieval stone watchtower. Square crenellations line its flat top, the walls are built of "
                "large cool grey blocks in courses, a narrow dark arrow slit is cut high in the front and a heavy arched "
                "brown plank door stands in the middle at the bottom.",
                [("slate", ALL), ("ink", [7]), ("umber", [1, 2, 3, 4])],
                MASONRY_RENDER + "The palette is limited to cool blue greys and dark browns."),
    "door": obj("A single arched medieval door seen straight from the front. It is made of vertical brown oak planks, "
                "crossed by two dark grey iron strap hinges, with a round iron ring handle on the right side.",
                [("umber", ALL), ("slate", [1, 2, 3, 4]), ("ink", [7])], WOOD_RENDER),
    "gate": obj("A wide arched medieval castle gate seen straight from the front, wider than it is tall. Two closed leaves "
                "of heavy vertical brown oak planks meet in the middle, bound by horizontal grey iron bands studded with "
                "rivets.", [("umber", ALL), ("slate", [1, 2, 3, 4]), ("ink", [7])], WOOD_RENDER),
    "wall_face": dict(caption="A close view of the face of a castle wall seen straight from the front, filling the whole "
                      "frame edge to edge. It is built of rectangular cool grey stone blocks laid in even horizontal "
                      "courses, each course offset from the one below, separated by thin dark mortar lines. Each block is "
                      "slightly lighter along its top and left edge. The same blocks repeat evenly into every corner with "
                      "no border and no focal point, like a repeating pattern on cloth. Flat cel shading in three close "
                      "steps of blue grey.", palette=[("slate", [1, 2, 3, 4])], opaque=True),
    "wall_top": dict(caption="A close view straight down onto a floor of large square flagstones, filling the whole frame "
                     "edge to edge. The flagstones are pale cool grey, roughly equal in size, separated by thin darker "
                     "joints, each with a little wear. The same stones repeat evenly into every corner with no border and "
                     "no focal point, like a repeating pattern on cloth. Flat cel shading in three close steps of light "
                     "blue grey.", palette=[("slate", [0, 1, 2, 3])], opaque=True),
    "deck": dict(caption="A close view straight down onto a floor of old wooden planks, filling the whole frame edge to "
                 "edge. Long straight planks run vertically from the top edge to the bottom edge, side by side, all the "
                 "same width, separated by thin dark gaps, warm brown with a few darker grain lines and nail heads. The "
                 "planks repeat evenly across the frame with no border and no focal point, like a repeating pattern on "
                 "cloth. Flat cel shading in three close steps.", palette=[("umber", [0, 1, 2, 3, 4])], opaque=True),
})

# ─── v2: medieval fantasy with some realism. Weathered, irregular, muted; no round toy shapes. Later entries win. ──
REAL = ("A dark outline surrounds the silhouette. The drawing is realistic and weathered, with irregular natural shapes, "
        "broken edges and visible wear. The shading is painterly cel shading in four steps with deep shadows. Light comes "
        "from the upper left. The colours are muted and earthy. ")
EARTH = [("jade", [1, 2, 3, 4]), ("umber", ALL), ("slate", ALL), ("ink", [7])]
SURF = ("The same texture continues evenly into every corner with no border and no focal point, like a repeating pattern "
        "on cloth. Muted, weathered and realistic, shaded in three close steps.")


def surface(subject, palette):
    return dict(caption=f"A close view of {subject} It fills the whole frame edge to edge. {SURF}", palette=palette, opaque=True)


def prop(subject, palette=EARTH):
    return dict(caption=f"{subject} It is seen from a high three-quarter view from the front, centred in the frame. The whole "
                "subject is visible with a clear margin on every side and nothing cut off. The background is transparent. "
                + REAL, palette=palette)


ASSETS.update({
    "oak": obj("A single ancient gnarled oak tree. Its crown is broad, ragged and asymmetrical, made of many uneven sprays of "
               "dark leaves with jagged edges, with crooked bare boughs showing through gaps in the foliage. The trunk is "
               "thick, twisted and deeply furrowed, leaning slightly, with exposed roots gripping the ground.",
               render=REAL + "The palette is limited to dark muted greens and dark browns."),
    "bush": obj("A single low tangled bramble thicket, much wider than it is tall, with a ragged uneven outline. Thorny brown "
                "canes arch out of a mass of small dark leaves and a few dead twigs poke out at the sides.",
                render=REAL + "The palette is limited to dark muted greens and dark browns."),
    "hill": obj("A low rough hillock, much wider than it is tall, with a lumpy uneven outline. Coarse tussock grass covers it "
                "in clumps, a ledge of weathered grey rock breaks out of its right side and bare earth shows in patches.",
                palette=[("jade", ALL), ("slate", [1, 2, 3, 4]), ("umber", [2, 3, 4]), ("ink", [7])], render=REAL),
    "house_tile": obj("A single old medieval village house. A steep, slightly sagging roof of weathered clay tiles with a few "
                      "missing tiles covers the upper half, and a crooked stone chimney rises from it. The walls are stained "
                      "plaster crossed by dark timber beams above a foundation course of rough stone, with a heavy plank door "
                      "and one small shuttered window.",
                      [("ember", [1, 2, 3, 4]), ("ink", [1, 2, 3, 4, 7]), ("umber", [1, 2, 3, 4])], render=REAL),
    "house_thatch": obj("A single old medieval peasant cottage. A heavy roof of weathered straw thatch, darkened and patchy with "
                        "age and ragged along the eaves, covers the upper half. The walls are stained daub crossed by crooked "
                        "dark timbers above a course of rough fieldstone, with a low plank door and one small window.",
                        [("gold", [1, 2, 3, 4]), ("ink", [1, 2, 3, 4, 7]), ("umber", [1, 2, 3, 4])], render=REAL),
    "tuft": prop("A small clump of long coarse wild grass with a few dry seed stalks, blades splaying unevenly from one base.",
                 [("jade", ALL), ("umber", [0, 1]), ("ink", [7])]),
    "flowers": prop("A small loose patch of wildflowers, a few thin stems with narrow leaves and five or six tiny flower heads "
                    "in dull red and pale cream.", [("jade", [1, 2, 3, 4]), ("ember", [1, 2, 3]), ("ink", [0, 1, 7])]),
    "fern": prop("A small woodland fern, seven or eight arching toothed fronds spreading low from one crown.",
                 [("jade", ALL), ("ink", [7])]),
    "stump": prop("An old rotting tree stump with a split jagged top, peeling bark, moss on one side and spreading roots."),
    "log": prop("A fallen dead branch lying on its side, grey brown and bare, forked at one end with broken twigs."),
    "mushrooms": prop("A small cluster of five wild mushrooms of different heights with drooping dull red caps and pale stems.",
                      [("ember", [1, 2, 3, 4]), ("ink", [0, 1, 2, 7]), ("umber", [2, 3])]),
    "stones": prop("A scatter of six small fieldstones of different sizes half sunk in the earth, chipped and lichened.",
                   [("slate", ALL), ("jade", [2, 3]), ("ink", [7])]),
    "bones": prop("The remains of a fallen soldier long ago: a rusted dented iron helmet lying beside a skull and a few scattered "
                  "old bones, with a broken sword blade across them.",
                  [("ink", [0, 1, 2, 3, 7]), ("slate", [1, 2, 3, 4]), ("umber", [1, 2, 3])]),
    "pillar": prop("A single old stone column with a square base and a chipped square capital, cracked down the shaft, built of "
                   "weathered drums of stone, tall and narrow.", [("slate", ALL), ("ink", [7])]),
    "chest": prop("A closed medieval treasure chest of dark oak with a curved lid, bound with black iron straps and a brass lock "
                  "plate on the front.", [("umber", ALL), ("slate", [2, 3, 4]), ("gold", [1, 2]), ("ink", [7])]),
    "cliff": surface("a sheer natural cliff face seen straight from the front, made of layered weathered rock strata broken by "
                     "vertical cracks and small shadowed ledges, cool grey.", [("slate", [1, 2, 3, 4])]),
    "stairs": surface("a flight of worn stone steps seen straight from above, the steps running horizontally from the left edge "
                      "to the right edge, each step a lighter grey tread above a dark shadow line.", [("slate", [0, 1, 2, 3, 4])]),
    "floor": surface("an old castle floor seen straight from above, made of large irregular worn flagstones with dark joints, "
                     "hairline cracks and chipped corners.", [("slate", [0, 1, 2, 3])]),
    "cobble": surface("an old town street seen straight from above, paved with small rounded cobblestones packed tightly with "
                      "dark earth in the joints.", [("slate", [1, 2, 3, 4])]),
})

ASSETS["bush"] = obj("A single low wild shrub, wider than it is tall, thick with small dark green leaves in ragged uneven "
                     "clumps. The outline is broken by leafy sprigs sticking out at different heights and only one or two "
                     "thin brown stems show near the base.", [("jade", [1, 2, 3, 4]), ("umber", [2, 3]), ("ink", [7])],
                     render=REAL + "The palette is limited to dark muted greens.")
ASSETS["hill"] = prop("A low wide rocky outcrop, twice as wide as it is tall. Cracked slabs of weathered grey stone jut out "
                      "of the ground at a slant, with short dark tussock grass growing over their backs and in the cracks "
                      "between them.", [("slate", ALL), ("jade", [2, 3, 4]), ("ink", [7])])

# ─── v3: facing and variety ─────────────────────────────────────────────────
ASSETS["oak"] = obj("A single old oak tree in full summer leaf. One broad, dense, unbroken crown of dark leaves fills the upper "
                    "three quarters, with a ragged asymmetrical outline and clumps of lighter leaves on its upper left side. The "
                    "leaves completely hide all of the branches. Only below the crown is wood visible: a short, thick, furrowed "
                    "brown trunk with spreading roots.",
                    render=REAL + "The palette is limited to dark muted greens, with dark browns only in the trunk.")

_TILE_PAL = [("ember", [1, 2, 3, 4]), ("ink", [1, 2, 3, 4, 7]), ("umber", [1, 2, 3, 4])]
_THATCH_PAL = [("gold", [1, 2, 3, 4]), ("ink", [1, 2, 3, 4, 7]), ("umber", [1, 2, 3, 4])]
for _kind, _roof, _pal in (("tile", "weathered clay tiles", _TILE_PAL), ("thatch", "weathered straw thatch", _THATCH_PAL)):
    ASSETS[f"house_{_kind}_front"] = obj(
        f"A single old medieval cottage seen straight from the front and slightly from above, perfectly symmetrical in its "
        f"perspective, with no side wall visible. A roof of {_roof} fills the upper half, its long ridge running horizontally "
        "from left to right. The flat front wall below is stained plaster with dark timber beams on a course of rough stone, "
        "with a plank door in the middle and a small shuttered window on each side.", _pal, render=REAL)
    ASSETS[f"house_{_kind}_right"] = obj(
        f"A single old medieval cottage turned so that its front faces down and to the right. The gable end with the plank "
        f"door is on the right half of the building and the long side wall recedes up and away to the left. A steep roof of "
        f"{_roof} covers it. The walls are stained plaster with dark timber beams on a course of rough stone.", _pal, render=REAL)
    ASSETS[f"house_{_kind}_long"] = obj(
        f"A single long low medieval longhouse, much wider than it is tall, seen from the front and slightly from above. A "
        f"long roof of {_roof} runs the whole width, with a stone chimney near one end. The low front wall is stained plaster "
        "with a row of dark timber beams, one plank door off centre and two small shuttered windows.", _pal, render=REAL)

# ─── v4: full re-audit. Species per biome, real stairs, wall materials, keep, banks. ──────────────────────────────
GREENS = [("jade", ALL), ("umber", [1, 2, 3, 4]), ("ink", [7])]
_CROWN = " The leaves completely hide the branches, and wood is visible only in the trunk below the crown."


def tree(subject, palette=GREENS):
    return obj(subject + _CROWN, palette, render=REAL)


ASSETS.update({
    "willow": tree("A single old weeping willow tree. One huge dense dome of drooping leafy curtains hangs from the top almost "
                   "to the ground, ragged along its lower hem, lighter on the upper left and dark inside. A short thick dark "
                   "trunk shows only at the very bottom, under the hem of the leaves."),
    "apple": tree("A single old orchard apple tree with a low, broad, uneven crown of dense dark leaves, flecked with a few small "
                  "dull red apples, on a short crooked brown trunk.", GREENS + [("ember", [2, 3])]),
    "pine": tree("A single tall wild spruce tree. A narrow dense spire of dark needled boughs in irregular drooping layers, "
                 "ragged at the edges and lighter along its left side, reaching almost to the ground over a very short trunk."),
    "birch": tree("A single silver birch tree with an airy oval crown of small leaves and a slender pale grey trunk marked with "
                  "short dark bands.", [("jade", ALL), ("ink", [0, 1, 2, 3, 7])]),
    "alder": obj("A single dying swamp alder tree. A grey brown leaning trunk splits into a few crooked broken boughs, mostly "
                 "bare, with ragged hanging clumps of dark moss and a little dark foliage at the tips, and roots arching out of "
                 "the ground.", GREENS, render=REAL),
    "hawthorn": tree("A single wind bent hawthorn tree with a dense flat topped crown of dark rust red autumn leaves swept to "
                     "the right, on a short twisted dark trunk.", [("umber", ALL), ("ember", [2, 3, 4]), ("ink", [7])]),
    "reeds": prop("A low wide bed of marsh reeds, much wider than it is tall: a dense ragged fringe of thin straw coloured and "
                  "dark green blades of different heights, with two or three small brown seed heads.",
                  [("jade", [1, 2, 3, 4]), ("gold", [1, 2, 3, 4]), ("umber", [2, 3, 4]), ("ink", [7])]),
    "crag": prop("A massive mountain crag, as wide as it is tall. One heavy off-centre summit with a long broken ridge falling "
                 "away from it, sheer fractured faces of grey rock, deep shadowed gullies and fallen scree at its wide base.",
                 [("slate", ALL), ("ink", [7])]),
    "snowcrag": prop("A massive mountain crag, as wide as it is tall. One heavy off-centre summit with a long broken ridge falling "
                     "away from it, snow lying thick on the ridge and in the gullies, dark fractured grey rock faces below and "
                     "scree at its wide base.", [("slate", ALL), ("ink", [0, 1, 2, 7])]),
    "stairs_front": prop("A straight flight of six wide stone steps seen from the front and slightly above, climbing away from "
                         "the viewer. Every step has a pale lit flat tread and a dark shadowed front riser below it, so the "
                         "steps form clear horizontal stripes of light and dark. A low stone side wall runs up each side of the "
                         "flight, on the left and on the right.", [("slate", ALL), ("ink", [1, 2, 7])]),
    "stairs_side": prop("A flight of six stone steps seen from the side and slightly above, climbing from the lower left corner "
                        "to the upper right corner. Its outline is a clear zigzag staircase shape. Every step has a pale lit flat "
                        "tread on top and a dark vertical riser, and solid grey masonry fills the space under the steps.",
                        [("slate", ALL), ("ink", [1, 2, 7])]),
    "keep_big": prop("A single large square medieval stone castle keep, broad and heavy. Crenellated battlements run round its "
                     "flat top, a square turret stands at each front corner, narrow arrow slits pierce the coursed grey walls and "
                     "a wide arched oak gate stands in the middle of the front at the bottom.",
                     [("slate", ALL), ("umber", [1, 2, 3, 4]), ("ink", [7])]),
    "wall_fieldstone": surface("the face of a farm wall seen straight from the front, built of rough irregular fieldstones of "
                               "many sizes fitted together with dark gaps between them.", [("slate", [1, 2, 3, 4])]),
    "wall_ashlar": surface("the face of a city wall seen straight from the front, built of large smooth rectangular stone blocks "
                           "in even courses with thin dark joints, water stained.", [("slate", [0, 1, 2, 3])]),
    "wall_palisade": surface("a timber palisade wall seen straight from the front, made of thick rough upright logs standing side "
                             "by side from the bottom edge to the top edge, each log rounded with a dark gap between it and the "
                             "next.", [("umber", ALL)]),
    "bank": surface("an eroded riverbank cut seen straight from the front, dark packed earth with embedded stones and thin hanging "
                    "roots.", [("umber", [1, 2, 3, 4]), ("slate", [2, 3])]),
})
ASSETS["reeds"] = prop("A loose irregular clump of tall marsh reeds. Separate thin stalks and narrow blades fan out unevenly from "
                       "one small base, with clear gaps of empty space between them and a ragged spiky top. Most are dull straw "
                       "coloured, some dark green, and two end in slim brown cattail heads.",
                       [("jade", [1, 2, 3, 4]), ("gold", [1, 2, 3, 4]), ("umber", [2, 3, 4]), ("ink", [7])])

ASSETS["knoll"] = prop("A low smooth grassy hillock, three times as wide as it is tall. One gentle rounded rise of short turf, pale "
                       "green on the upper left where the light falls and dark green along the lower right slope, with a few "
                       "short blades of grass breaking its outline. It is covered in grass from edge to edge.",
                       [("jade", ALL), ("ink", [7])])

# colour drifts and floors: flat, walkable-looking surfaces that stop a map from being one colour
ASSETS.update({k: {**v, "n": 4} for k, v in {
    "rooftile": surface("an old roof seen straight from above, covered in overlapping rows of curved clay tiles in faded terracotta red "
                        "and russet, a few cracked or darkened.", [("ember", [0, 1, 2]), ("umber", [1, 2, 3, 4]), ("skin_deep", [2, 3])]),
    "brickpave": surface("an old town street seen straight from above, paved with worn clay bricks in herringbone, dusty orange and "
                         "brown with dark joints.", [("umber", [0, 1, 2, 3]), ("skin_deep", [0, 1, 2]), ("gold", [2])]),
    "boards": surface("an old timber floor seen straight from above, long worn oak boards in warm brown with dark gaps between them "
                      "and a few knots.", [("umber", [0, 1, 2, 3, 4]), ("skin_deep", [0, 1])]),
    "carpet": surface("an old woven wool carpet seen straight from above, deep faded crimson with a small repeating pattern of dull "
                      "gold diamonds.", [("ember", [2, 3, 4]), ("plum", [1, 2, 3]), ("gold", [1, 2])]),
    "heather": surface("moorland ground seen straight from above, low heather in bloom with many small purple and dusty pink "
                       "flowers over dark olive stems.", [("plum", [0, 1, 2, 3]), ("skin_fair", [2, 3]), ("jade", [3, 4])]),
    "meadow": surface("meadow ground seen straight from above, short green grass thickly scattered with small yellow, cream and "
                      "rose wildflowers.", [("jade", [0, 1, 2, 3]), ("gold", [0, 1, 2]), ("skin_fair", [2, 3])]),
    "leaves": surface("woodland ground seen straight from above, covered in fallen autumn leaves in rust orange, ochre and brown.",
                      [("ember", [0, 1]), ("gold", [1, 2, 3]), ("umber", [0, 1, 2, 3])]),
}.items()})

# set dressing: small things that stand against walls and houses on walkable tiles
_WOOD = [("umber", ALL), ("skin_deep", [0, 1]), ("slate", [2, 3, 4]), ("ink", [7])]
ASSETS.update({k: {**v, "n": 4} for k, v in {
    "barrels": prop("Two old oak barrels standing side by side, one a little shorter, warm brown staves bound with dark iron hoops.", _WOOD),
    "sacks": prop("A small heap of three full burlap grain sacks leaning on each other, ochre and tan cloth tied at the neck with cord.",
                  [("gold", [1, 2, 3, 4]), ("umber", ALL), ("ink", [7])]),
    "haybale": prop("A stack of two bound bales of golden straw, one on top of the other, with loose stalks sticking out.",
                    [("gold", ALL), ("umber", [1, 2, 3, 4]), ("ink", [7])]),
    "woodpile": prop("A low neat stack of split firewood logs, pale cut ends facing the viewer and dark bark on top.", _WOOD),
    "stall": prop("A small medieval market stall with a sagging striped awning in faded red and cream over a wooden counter piled "
                  "with apples and cabbages.", [("ember", [1, 2, 3]), ("ink", [0, 1, 7]), ("umber", ALL), ("jade", [0, 1, 2]), ("gold", [1, 2])]),
    "weaponrack": prop("A wooden weapon rack holding three spears upright and a round shield painted dull red leaning against it.",
                       [("umber", ALL), ("slate", ALL), ("ember", [2, 3, 4]), ("ink", [2, 7])]),
    "baskets": prop("Two wicker fish baskets and a coiled brown fishing net heaped beside them.",
                    [("gold", [1, 2, 3, 4]), ("umber", ALL), ("gale", [2, 3, 4]), ("ink", [7])]),
    "banner": prop("A single long cloth war banner hanging straight down from a short iron rod, deep crimson with a dull gold border "
                   "and a swallowtail bottom edge. It is seen flat from the front.",
                   [("ember", [2, 3, 4]), ("plum", [2, 3, 4]), ("gold", [1, 2, 3]), ("slate", [3, 4]), ("ink", [7])]),
}.items()})

# ground cover: small plants and stones scattered over walkable ground (campaign/flavour.py)
LOW = ("It sits low on the ground, seen from a high three-quarter view from the front, centred in the frame and filling "
       "most of its width. The whole subject is visible with a clear margin on every side and nothing cut off. "
       "The background is transparent. A dark teal outline surrounds the silhouette. The shading is hard cel shading "
       "in three clear steps with chunky clusters of tone. Light comes from the upper left.")


def low(subject, palette):
    return dict(caption=f"{subject} {LOW}", palette=palette, n=4)


GREEN = [("jade", ALL), ("ink", [7])]
ASSETS.update({
    "buttercups": low("A small clump of wild buttercups. Six or seven round bright yellow flower heads stand on short "
                      "stems above a low cushion of fresh green leaves with deep teal shadows.", GREEN + [("gold", ALL)]),
    "daisies": low("A small clump of wild daisies. Five or six flowers with pale cream white petals and golden centres "
                   "nod on short stems over a low tuft of green leaves.", GREEN + [("gold", [2, 3, 4]), ("skin_fair", [3, 4])]),
    "cornflowers": low("A small clump of wild cornflowers. Five ragged bright blue flower heads stand on thin stems "
                       "over narrow grey green leaves.", GREEN + [("cerulean", ALL)]),
    "tuft": low("A single tussock of long wild grass. Many arching blades fan out from one base, fresh leaf green at "
                "the tips and deep teal at the root, with two or three pale golden seed heads.", GREEN + [("gold", [2, 3, 4])]),
    "fern": low("A single woodland fern. Five broad feathery fronds arch outward from one centre, fresh leaf green on "
                "top and deep teal underneath.", GREEN + [("umber", [2, 3])]),
    "boulder": low("A small group of three weathered fieldstones, one large and two small, rounded and lichened, pale "
                   "grey on top and deep blue grey below, with a little green grass growing against them.",
                   [("slate", ALL), ("jade", [1, 2, 3]), ("ink", [7])]),
    "berrybush": low("A single low round bramble bush made of bulging clumps of leaves, fresh leaf green on top and deep "
                     "teal underneath, dotted with a few small dark berries.", GREEN + [("plum", [0, 1, 2])]),
})

# ─── v5: materials for landforms bigger than a tile. Code decides the shape and where the light falls; these are the pixels. ──
_LIT = ("a sunlit mountainside seen from above, bare rock scored all over by many short rough diagonal ridges and gullies "
        "running from the upper right down to the lower left, pale on each ridge with a thin darker line in each gully.")
_SHADE = ("a mountainside in deep shadow seen from above, dark rock scored all over by many short rough diagonal ridges and "
          "gullies running from the upper left down to the lower right, only a little lighter on each ridge.")
ASSETS.update({
    "rock_lit": {**surface(_LIT, [("slate", [0, 1, 2])]), "n": 6},
    "rock_shade": {**surface(_SHADE, [("slate", [2, 3, 4])]), "n": 6},
    "rock_lit_warm": {**surface(_LIT, [("umber", [0, 1, 2]), ("gold", [3])]), "n": 6},
    "rock_shade_warm": {**surface(_SHADE, [("umber", [2, 3, 4])]), "n": 6},
    "snow_lit": {**surface("a sunlit snowfield on a steep mountainside seen from above, bright snow with many short soft diagonal "
                           "wind ridges running from the upper right down to the lower left.", [("ink", [0, 1])]), "n": 6},
    "snow_shade": {**surface("a snowfield on a steep mountainside lying in shadow, seen from above, cool blue snow with many short "
                             "soft diagonal wind ridges running from the upper left down to the lower right.", [("gale", [0, 1, 2]), ("slate", [1])]), "n": 6},
})
ASSETS.update({
    "slope_lit": {**surface("the sunlit side of a grassy hill seen from above, short coarse grass combed into many soft diagonal "
                            "clumps running from the upper right down to the lower left.", [("jade", [0, 1, 2])]), "n": 4},
    "slope_shade": {**surface("the shaded side of a grassy hill seen from above, dark short coarse grass combed into many soft diagonal "
                              "clumps running from the upper left down to the lower right.", [("jade", [2, 3, 4])]), "n": 4},
    "flagstone": {**surface("an old floor seen straight from above, paved with large rectangular flagstones laid in staggered horizontal "
                            "rows, each stone a slightly different shade of buff, tan, rose brown or blue grey, with thin dark mortar "
                            "joints and worn chipped corners.",
                            [("ink", [2, 3, 4, 6]), ("umber", [0, 1]), ("slate", [1, 2]), ("skin_deep", [0, 1])]), "n": 6},
    "cobble_mixed": {**surface("a town street seen straight from above, paved with small rounded cobblestones packed tightly, the stones "
                               "a mix of tan, brown, grey and blue grey, with dark earth in the joints.",
                               [("ink", [2, 3, 4, 6]), ("umber", [0, 1, 4]), ("slate", [1, 2])]), "n": 6},
    "curtain": {**prop("A long straight stretch of medieval castle curtain wall seen straight from the front, much wider than it is "
                       "tall. Square crenellations line the whole top edge and below them the wall is built of cool grey stone "
                       "blocks in even courses with two narrow dark arrow slits.", [("slate", ALL), ("ink", [7])]), "n": 6},
    "torch": {**prop("A single burning medieval wall torch. A short dark iron bracket holds a wooden haft wrapped at the top, and "
                     "a tall bright flame rises from it, pale yellow in the middle, gold around that and orange red at the tips.",
                     [("gold", ALL), ("ember", [0, 1, 2]), ("umber", [2, 3, 4]), ("ink", [6, 7])]), "n": 4},
})
ASSETS["flagstone"] = {**surface("a floor seen straight from above, paved with only twelve big square flagstones in three rows, each stone "
                                 "filling a large part of the frame, flat and smooth, outlined by one thin dark mortar line. Each stone is "
                                 "a single plain colour with a lighter top edge: some tan, some warm grey, one or two blue grey.",
                                 [("ink", [2, 3, 4, 6]), ("umber", [0]), ("slate", [1])]), "n": 6}
ASSETS["cobble_mixed"] = {**surface("a street seen straight from above, paved with big smooth round cobblestones, about six stones across "
                                    "the frame, each one a clear rounded lump with a lighter top left side, separated by dark earth joints. "
                                    "Warm grey, tan and brown stones.", [("ink", [2, 3, 4, 6]), ("umber", [0, 1])]), "n": 6}
# materials for features that span tiles (campaign.landforms)
ASSETS.update({
    "floor_stone": {**surface("a castle floor seen straight from above, paved with big irregular rectangular flagstones of different sizes, all "
                              "nearly the same warm grey, smooth and worn, separated by thin darker joints, with a few hairline cracks.",
                              [("ink", [2, 3, 4]), ("slate", [1, 2])]), "n": 6},
    "walltop": {**surface("the top of a thick old stone wall seen straight from above, capped with big rough capstones of uneven size fitted "
                          "closely together, pale grey with darker joints and a little grit.", [("slate", [0, 1, 2, 3])]), "n": 6},
    "wallface": {**surface("the face of an old stone wall seen straight from the front, built of chunky rough cut blocks in five horizontal "
                           "courses, the blocks of uneven length, each with a lighter top edge and a dark shadowed joint beneath it.",
                           [("slate", [0, 1, 2, 3, 4])]), "n": 6},
    "reedbed": {**surface("a dense marsh reedbed seen from high above, packed with soft tufts of tall reeds leaning the same way, olive green "
                          "and straw coloured blades with dark shadow between the tufts.",
                          [("jade", [1, 2, 3, 4]), ("gold", [1, 2, 3]), ("umber", [3, 4])]), "n": 6},
    "crop_wheat": {**surface("a ripe wheat field seen from high above, about eight thick straight horizontal rows of golden grain running from "
                             "the left edge to the right edge, each row lit along its top with a dark furrow beneath it.",
                             [("gold", [0, 1, 2, 3, 4])]), "n": 4},
    "crop_green": {**surface("a field of young green crops seen from high above, about eight straight horizontal rows of small leafy plants "
                             "running from the left edge to the right edge, with brown soil showing in the furrows between the rows.",
                             [("jade", [0, 1, 2, 3]), ("umber", [2, 3])]), "n": 4},
    "crop_plough": {**surface("a freshly ploughed field seen from high above, about eight straight horizontal ridges of turned brown earth "
                              "running from the left edge to the right edge, each ridge lit along its top with a dark furrow beneath it.",
                              [("umber", [0, 1, 2, 3, 4])]), "n": 4},
    "dirt": {**surface("a packed earth road seen straight from above, warm brown dirt with soft lighter dry patches, shallow scuffs and a "
                       "scattering of small grey pebbles.", [("umber", [0, 1, 2, 3]), ("ink", [3, 4])]), "n": 6},
    "ford": {**surface("clear shallow river water seen straight from above, blue green water running over many rounded grey and tan stones "
                       "on the bed, with short pale ripples curling around the stones.",
                       [("cerulean", [0, 1, 2, 3]), ("slate", [1, 2]), ("umber", [1, 2])]), "n": 6},
    "peat": {**surface("a peat bog seen from high above, dark brown mud with irregular pools of still black water and soft cushions of olive "
                       "and ochre moss.", [("umber", [1, 2, 3, 4]), ("jade", [2, 3]), ("gold", [3]), ("ink", [6, 7])]), "n": 6},
    "rubbleheap": {**prop("A low wide heap of broken masonry. Cracked grey building blocks of different sizes lie piled on each other with loose "
                          "stones spilling from the sides and one splintered brown beam leaning out of the top.",
                          [("slate", [0, 1, 2, 3, 4]), ("umber", [1, 2, 3]), ("ink", [7])]), "n": 6},
})
# obstacles that belong to their place
ASSETS.update({
    "cart": {**prop("A sturdy two wheeled wooden farm cart seen from the side and slightly above, with a plank bed, one large spoked wheel, "
                    "two shafts resting on the ground and a few sacks heaped in the back.", [("umber", [0, 1, 2, 3, 4]), ("skin_deep", [1, 2]), ("ink", [3, 7])]), "n": 4},
    "bookcase": {**prop("A tall heavy wooden bookcase seen straight from the front, with four shelves crowded with thick bound registers in "
                        "faded red, green and brown, and a few loose scrolls.", [("umber", [0, 1, 2, 3, 4]), ("ember", [2, 3]), ("jade", [2, 3]), ("gold", [2]), ("ink", [7])]), "n": 4},
    "peatstack": {**prop("A neat domed stack of cut peat turves, dark brown rectangular bricks laid in overlapping rows, with a few loose "
                         "turves and tufts of dry grass at the foot.", [("umber", [1, 2, 3, 4]), ("gold", [3]), ("ink", [7])]), "n": 4},
})
