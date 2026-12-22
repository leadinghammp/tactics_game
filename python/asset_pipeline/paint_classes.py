"""Painted side-view fighters for the classes: everyone in a battle who is not one of the named, painted people.

    python -S paint_classes.py [count] [key ...]     draw RD Flow master candidates (default: every class)

Keys are "class_" + the map sheet (campaign classes.py): 9 player classes (recruits without their own art use them),
11 enemy archetypes (enemies, allies, neutrals and the generic bosses) and 8 kinds of folk (the cart stays a vehicle).
Looks follow map_sprites/class_specs.py so the side view and the map agree. Every enemy archetype wears CRIMSON team
cloth: the game swaps that ramp for the green of allies or the grey of neutrals (export_godot team colours), so one
sheet serves every side.

SPECS are cast2-format roster entries (cast2/looks.design) for what the rig draws itself: weapon, shield, cape,
leg colours and limb bulk. The figure's look comes from the master; the hand-set cuts live in paint_chars.py.
"""
import sys
from pathlib import Path

from cast2.looks import design

TEAM_CLOTH = "crimson red"          # the words that make the swappable team colour in a caption


def _look(who, build, rest, his="his"):
    return (f"{who} with realistic adult body proportions: a small head, about one sixth of {his} height, {build} and "
            f"long legs that make up half of {his} height. {rest}")


def _woman(who, build, rest):
    return _look(who, build, rest, "her")


def arms(sleeve, bracer, glove, cuff=None):
    return dict(sleeve=sleeve, bracer=bracer, glove=glove, cuff=cuff)


def spec(key, build, weapon, legs, torso, skin="skin_fair", hair=("short", "umber"), arm=None, size=(1.0, 1.0),
         weapon_x=None, **kw):
    s = dict(key=key, title=key, build=build, skin=skin, hair=hair, torso=dict(mat=torso), legs=legs,
             arms=arm or arms(torso, "slate", "umber"), size=size, weapon=(weapon, weapon_x or {}))
    s.update(kw)
    return s


# (key, look, spec) -- group: player, enemy, folk
CLASSES = [
    # ---- player classes: recruits who have no painted art of their own fight in these
    ("class_cavalier", "player", _look("A slim young man knight", "a narrow waist",
        "He has fair skin, brown eyes and short brown hair. He wears a royal blue tunic with gold trim under a grey "
        "steel breastplate, a brown belt, one steel shoulder guard, blue sleeves with steel bracers, dark grey trousers "
        "and brown knee high boots."),
     spec("class_cavalier", "prince", "sword", ("charcoal", "slate", "umber"), "royal",
          shield=dict(kind="round", mat="royal", trim="gold"))),
    ("class_templar", "player", _look("A broad shouldered adult man, a holy knight,", "a firm waist, wide shoulders",
        "He has fair skin, blue eyes, short blond hair and a square jaw. He wears a long white tabard with a red cross "
        "over grey steel plate armour, big steel shoulder guards, steel arm plates and steel greaves over dark boots."),
     spec("class_templar", "knight", "spear", ("slate", "slate", "darkslate"), "grey", hair=("short", "gold"),
          size=(1.04, 1.06), shield=dict(kind="heater", mat="grey", trim="ember"),
          weapon_x=dict(shaft="umber", head_mat="slate"))),
    ("class_yeoman", "player", _woman("A slim adult woman archer", "a narrow waist, rounded hips",
        "She has fair skin, green eyes, red lips and long auburn hair down her back. She wears a forest green tunic with "
        "a brown leather belt and a brown chest strap, green sleeves with brown bracers, green trousers, brown knee high "
        "boots and a brown arrow quiver on her back."),
     spec("class_yeoman", "ranger", "bow", ("forest", "forest", "umber"), "forest", hair=("long", "auburn"))),
    ("class_thaumaturge", "player", _look("A lean young man, a fire mage,", "a narrow waist",
        "He has tan skin, dark eyes and short black hair. He wears a long red robe to the ankles with gold trim, a "
        "wide gold sash, a dark red shoulder mantle and wide red sleeves with gold cuffs."),
     spec("class_thaumaturge", "robed", "tome", ("ember", "ember", "darkumber"), "ember", skin="tan",
          hair=("short", "charcoal"), skirt=("robe", "ember", "gold"), weapon_x=dict(shaft="darkplum", head_mat="gold"))),
    ("class_chaplain", "player", _woman("A slim young woman healer", "a narrow waist",
        "She has fair skin, blue eyes and long straight blond hair. She wears a long white robe to the ankles with gold "
        "trim, a gold belt, a pale blue shoulder mantle and wide white sleeves."),
     spec("class_chaplain", "robed", "crossstaff", ("grey", "grey", "umber"), "grey", hair=("long", "gold"),
          skirt=("robe", "grey", "gold"), weapon_x=dict(shaft="umber", head_mat="gold"))),
    ("class_footpad", "player", _look("A lean wiry young man, a rogue,", "a narrow waist, long arms",
        "He has deep brown skin, dark eyes and a dark purple hood over short black hair. He wears a brown leather "
        "jerkin with a chest strap, dark purple sleeves with brown wrist wraps, a short dark purple cloak, dark grey "
        "trousers and soft dark boots."),
     spec("class_footpad", "rogue", "dagger", ("charcoal", "charcoal", "darkumber"), "umber", skin="skin_deep",
          hair=("short", "charcoal"))),
    ("class_man_at_arms", "player", _look("A burly broad shouldered adult man, a soldier,", "a thick waist, wide heavy "
        "shoulders", "He has fair skin, a full brown beard and a round steel helmet. He wears a forest green tabard over "
        "steel plate armour, steel shoulder guards, steel arm plates, a brown belt and steel greaves over brown boots."),
     spec("class_man_at_arms", "berserker", "battleaxe", ("slate", "slate", "umber"), "forest", size=(1.04, 1.08),
          weapon_x=dict(shaft="darkumber", head_mat="slate"))),
    ("class_savant", "player", _woman("A tall slender adult woman scholar", "a narrow waist, rounded hips",
        "She has deep brown skin, grey eyes, plum lips and very long straight silver hair. She wears a long pale teal "
        "robe to the ankles with gold trim, a gold belt, a dark teal shoulder mantle and wide teal sleeves."),
     spec("class_savant", "robed", "knotstaff", ("teal", "teal", "umber"), "teal", skin="skin_deep",
          hair=("verylong", "grey"), skirt=("robe", "teal", "gold"), weapon_x=dict(shaft="umber", head_mat="gold"))),
    ("class_artificer", "player", _woman("A sturdy adult woman smith", "a firm waist, strong arms",
        "She has fair skin, freckles and copper red hair tied in a bun, with brass goggles on her forehead. She wears a "
        "brown leather apron over a blue shirt, rolled blue sleeves with brown gloves, a brass buckled belt, grey "
        "trousers and brown boots."),
     spec("class_artificer", "vanguard", "hammer", ("grey", "grey", "umber"), "cerulean", hair=("bun", "ember"),
          weapon_x=dict(shaft="darkumber", head_mat="slate"))),

    # ---- enemy archetypes: crimson team cloth on every one
    ("class_soldier", "enemy", _look("An adult man, a foot soldier,", "a firm waist",
        f"He has fair skin, a short brown beard and a round dark steel helmet. He wears a {TEAM_CLOTH} tabard over "
        "grey chain mail, a brown belt, grey mail sleeves, dark grey trousers and brown boots."),
     spec("class_soldier", "knight", "spear", ("charcoal", "slate", "umber"), "crimson",
          shield=dict(kind="round", mat="crimson", trim="gold"), weapon_x=dict(shaft="umber", head_mat="slate"))),
    ("class_fighter", "enemy", _look("A burly muscular adult man, a fighter,", "massive shoulders, thick bare arms",
        f"He has deep brown skin, a shaved head, a short black beard and a {TEAM_CLOTH} headband. He wears a brown "
        f"leather vest, a {TEAM_CLOTH} waist sash, bare arms with steel arm guards, dark trousers and heavy brown boots."),
     spec("class_fighter", "berserker", "battleaxe", ("charcoal", "charcoal", "umber"), "darkumber",
          skin="skin_deep", hair=("shaved", "charcoal"), size=(1.06, 1.08),
          weapon_x=dict(shaft="darkumber", head_mat="slate"))),
    ("class_knight", "enemy", _look("A huge heavily armoured knight", "a thick waist, very wide shoulders",
        f"The face is hidden by a full dark steel helmet with a narrow eye slit. He wears thick dark steel plate armour "
        f"with a {TEAM_CLOTH} tabard, huge rounded steel shoulder guards, steel gauntlets and heavy steel greaves."),
     spec("class_knight", "bulwark", "spear", ("darkslate", "darkslate", "darkslate"), "darkslate", size=(1.06, 1.12),
          shield=dict(kind="kite", mat="crimson", trim="slate"), weapon_x=dict(shaft="darkumber", head_mat="slate"))),
    ("class_archer", "enemy", _woman("A slim adult woman archer", "a narrow waist",
        f"She has fair skin, grey eyes and a {TEAM_CLOTH} hood over long black hair. She wears a brown leather "
        f"jerkin, a {TEAM_CLOTH} short cape, dark sleeves with brown bracers, dark trousers, brown boots and a brown "
        "arrow quiver on her back."),
     spec("class_archer", "ranger", "bow", ("charcoal", "charcoal", "umber"), "umber", hair=("long", "charcoal"))),
    ("class_rider", "enemy", _look("A tall adult man, a cavalry officer,", "broad shoulders, a lean waist",
        f"He has tan skin, a black moustache and a round dark steel helmet with a cheek guard. He wears a {TEAM_CLOTH} "
        "tabard over grey chain mail, a brown belt, mail sleeves with steel gauntlets, dark trousers and tall black "
        "riding boots."),
     spec("class_rider", "knight", "sword", ("charcoal", "ink", "ink"), "crimson", skin="tan",
          shield=dict(kind="heater", mat="crimson", trim="gold"))),
    ("class_mage", "enemy", _woman("A tall slender adult woman, a dark mage,", "a narrow waist",
        f"She has pale skin, violet eyes, dark lips and a deep purple hood over long black hair. She wears a long deep "
        f"purple robe to the ankles with gold trim, a {TEAM_CLOTH} sash and wide purple sleeves."),
     spec("class_mage", "robed", "tome", ("darkplum", "darkplum", "ink"), "darkplum", hair=("long", "charcoal"),
          skirt=("robe", "darkplum", "gold"), weapon_x=dict(shaft="darkumber", head_mat="gold"))),
    ("class_cleric", "enemy", _woman("A slim adult woman cleric", "a narrow waist, rounded hips",
        f"She has tan skin, brown eyes and long black hair. She wears a long grey robe to the ankles with a {TEAM_CLOTH}"
        f" shoulder mantle, a {TEAM_CLOTH} belt and wide grey sleeves."),
     spec("class_cleric", "robed", "staff", ("grey", "grey", "umber"), "grey", skin="tan", hair=("long", "charcoal"),
          skirt=("robe", "grey", "crimson"), weapon_x=dict(shaft="umber", head_mat="gold"))),
    ("class_thief", "enemy", _look("A lean wiry adult man, a thief,", "a narrow waist, long arms",
        f"He has fair skin, narrow eyes, a dark grey hood and a dark face mask over the nose. He wears dark charcoal "
        f"leather clothes with a {TEAM_CLOTH} scarf, a brown chest strap, dark sleeves with wrist wraps, dark trousers "
        "and soft black boots."),
     spec("class_thief", "rogue", "dagger", ("charcoal", "charcoal", "ink"), "charcoal")),
    ("class_sapper", "enemy", _look("A stocky adult man, a sapper,", "a solid waist, square shoulders",
        f"He has fair skin, stubble and a medieval grey mail coif over his head. He wears a {TEAM_CLOTH} hooded "
        f"shoulder cape, a knee-length quilted brown gambeson with a wide belt and a leather tool pouch, brown "
        f"sleeves with thick gloves, grey hose and heavy dark boots."),
     spec("class_sapper", "veteran", "hammer", ("grey", "grey", "darkumber"), "umber", skirt=("coat", "umber", "brass"),
          weapon_x=dict(shaft="darkumber", head_mat="slate"))),
    ("class_brigand", "enemy", _look("A huge broad adult man, a brigand,", "massive shoulders, a thick waist",
        f"He has fair weathered skin, wild shaggy brown hair, a big brown beard and a {TEAM_CLOTH} headband. He wears a "
        f"ragged {TEAM_CLOTH} tunic, a brown leather belt, bare arms with leather arm wraps, brown trousers and worn "
        "boots."),
     spec("class_brigand", "berserker", "battleaxe", ("umber", "umber", "darkumber"), "crimson", hair=("wild", "umber"),
          size=(1.06, 1.1), weapon_x=dict(shaft="umber", head_mat="slate"))),
    ("class_warden", "enemy", _woman("A tall strong adult woman, an elite warden knight,", "a firm waist",
        f"She has deep brown skin, dark eyes, red lips and an open faced silver steel helmet. She wears polished silver "
        f"plate armour with gold trim, a long {TEAM_CLOTH} tabard, silver shoulder guards, steel arm plates and silver "
        "greaves."),
     spec("class_warden", "vanguard", "halberd", ("slate", "slate", "slate"), "slate", skin="skin_deep",
          hair=("crop", "charcoal"), size=(1.04, 1.0), weapon_x=dict(shaft="darkumber", head_mat="slate"))),

    # ---- folk: they cannot strike, so only standing, dodging, being hurt and falling are seen
    ("class_villager", "folk", _woman("A slim adult village woman", "a narrow waist",
        "She has fair skin, brown eyes and brown hair in a bun. She wears a plain green dress to the ankles with a white "
        "apron, a brown belt, rolled sleeves and brown shoes."),
     spec("class_villager", "robed", "none", ("forest", "forest", "umber"), "forest", hair=("bun", "umber"),
          skirt=("robe", "forest", "grey"))),
    ("class_courier", "folk", _look("A slim young man, a courier,", "a narrow waist",
        "He has fair skin, blond hair and a brown cap. He wears a light blue tunic with a brown belt, a brown leather "
        "satchel on the hip, light blue sleeves, grey trousers and brown boots."),
     spec("class_courier", "lithe", "none", ("grey", "grey", "umber"), "gale", hair=("short", "gold"))),
    ("class_wounded", "folk", _look("A thin adult man, wounded,", "a narrow waist",
        "He has deep brown skin, short black hair and a white bandage round his head. He wears a torn grey tunic with "
        "a red stain, a rope belt, grey sleeves, brown trousers and worn boots."),
     spec("class_wounded", "rogue", "none", ("umber", "umber", "darkumber"), "grey", skin="skin_deep",
          hair=("crop", "charcoal"))),
    ("class_worker", "folk", _look("A broad strong adult man, a labourer,", "wide shoulders, a solid waist",
        "He has fair skin, short black hair and a stubbly beard. He wears a brown leather apron over a cream shirt "
        "with rolled sleeves, bare forearms, brown trousers and heavy boots."),
     spec("class_worker", "veteran", "none", ("umber", "umber", "darkumber"), "umber", hair=("crop", "charcoal"))),
    ("class_pilgrim", "folk", _woman("A slim adult woman pilgrim", "a narrow waist",
        "She has deep brown skin and dark eyes under the hood of a long pale grey hooded robe to the ankles, with a "
        "rope belt, a brass pendant and wide grey sleeves."),
     spec("class_pilgrim", "robed", "none", ("grey", "grey", "umber"), "grey", skin="skin_deep",
          skirt=("robe", "grey", "brass"))),
    ("class_clerk", "folk", _look("A slim adult man, a clerk,", "a narrow waist",
        "He has fair skin, neat black hair and small round spectacles. He wears a long charcoal coat with brass "
        "buttons, a white collar, charcoal sleeves, dark trousers and black boots."),
     spec("class_clerk", "lithe", "none", ("charcoal", "charcoal", "ink"), "charcoal", hair=("short", "charcoal"),
          skirt=("coat", "charcoal", "brass"))),
    ("class_envoy", "folk", _woman("A tall elegant adult woman envoy", "a narrow waist, rounded hips",
        "She has fair skin, green eyes, red lips, long auburn hair and a wide brimmed blue hat with a white feather. She "
        "wears a fine royal blue coat with gold trim, a gold sash, blue sleeves with white cuffs, cream trousers and "
        "tall brown boots."),
     spec("class_envoy", "lithe", "none", ("grey", "grey", "umber"), "royal", hair=("long", "auburn"),
          skirt=("coat", "royal", "gold"))),
    ("class_deserter", "folk", _look("A tired adult man, a deserter,", "a lean waist",
        "He has fair skin, messy brown hair and stubble. He wears a torn dark red tabard over rusty chain mail, a "
        "brown belt, mail sleeves, dark trousers and muddy boots."),
     spec("class_deserter", "knight", "none", ("charcoal", "charcoal", "umber"), "crimson", hair=("messy", "umber"))),
]

GROUP = {k: g for k, g, _, _ in CLASSES}
LOOKS = {k: look for k, _, look, _ in CLASSES}
CAST = {k: design(s) for k, _, _, s in CLASSES}

if __name__ == "__main__":
    try:
        import scipy  # noqa: F401
    except ImportError:                    # drawing candidates never uses it; character.py only imports it at the top
        import types
        sys.modules["scipy"] = types.SimpleNamespace(ndimage=None)
    import paint_draw
    args = sys.argv[1:]
    count = int(args.pop(0)) if args and args[0].isdigit() else 8
    paint_draw.ch.CHARACTERS = paint_draw.OUT
    for key in args or LOOKS:
        if (paint_draw.OUT / key / "candidates.png").exists() and not args:
            continue                                                     # already drawn: rerun by naming it
        print(key, paint_draw.ch.draw_candidates(key, LOOKS[key], "none", count=count, seed=1), flush=True)
