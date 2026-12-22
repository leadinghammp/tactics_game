"""Painted side-view fighters for the named people who had none: 42 roster recruits and 4 named bosses.

    python -S paint_people.py [count] [key ...]      draw RD Flow master candidates (default: everyone not drawn yet)

Keys are the roster key (campaign/roster.py) or the boss key (campaign/factions.py BOSSES). Ludmila and Emeric are
bosses as well as recruits: their boss fights use their recruit art (fight_view matches the names). Each person
fights with the weapon of their class (paint_classes.py specs) in their own clothes; lords' relatives wear their
house colours. Captions say who they are from the roster bio; nobody here wears the crimson enemy team cloth as a
whole outfit, so allies do not read as the enemy.
"""
import sys

from cast2.looks import design
from paint_classes import _look, _woman, spec

# class -> what the rig draws for it (weapon, shield, robe), as in paint_classes
KIT = dict(
    cavalier=dict(weapon="sword", shield=dict(kind="round", mat="royal", trim="gold")),
    templar=dict(weapon="spear", shield=dict(kind="heater", mat="grey", trim="gold"),
                 weapon_x=dict(shaft="umber", head_mat="slate")),
    yeoman=dict(weapon="bow"),
    thaumaturge=dict(weapon="tome", weapon_x=dict(shaft="darkplum", head_mat="gold")),
    chaplain=dict(weapon="crossstaff", weapon_x=dict(shaft="umber", head_mat="gold")),
    footpad=dict(weapon="dagger"),
    man_at_arms=dict(weapon="battleaxe", weapon_x=dict(shaft="darkumber", head_mat="slate")),
    savant=dict(weapon="knotstaff", weapon_x=dict(shaft="umber", head_mat="gold")),
    artificer=dict(weapon="hammer", weapon_x=dict(shaft="darkumber", head_mat="slate")),
    # the bosses' archetypes
    mage=dict(weapon="tome", weapon_x=dict(shaft="darkumber", head_mat="gold")),
    knight=dict(weapon="spear", shield=dict(kind="kite", mat="darkslate", trim="slate"),
                weapon_x=dict(shaft="darkumber", head_mat="slate")),
    rider=dict(weapon="sword", shield=dict(kind="heater", mat="darkslate", trim="gold")),
)
ROBED = ("thaumaturge", "chaplain", "savant", "mage")


ERA = (" The clothes are those of a medieval town or castle, of hand-woven wool, linen and leather, cut and "
       "fastened in the medieval way.")


def person(key, cls, look, build, legs, torso, skin="skin_fair", hair=("short", "umber"), shield=None, robe=None,
           **kw):
    """one roster entry: the class kit with this person's colours; `shield` recolours the class shield"""
    kit = dict(KIT[cls])
    if shield and "shield" in kit:
        kit["shield"] = dict(kit["shield"], **shield)
    if cls in ROBED:
        kit["skirt"] = ("robe", robe or torso, "gold")
    weapon = kit.pop("weapon")
    look += ERA
    return key, cls, look, spec(key, build, weapon, legs, torso, skin=skin, hair=hair, **kit, **kw)


PEOPLE = [
    # ---- the named bosses (enemies)
    person("chancellor", "mage", _look("A tall gaunt old man, an imperial chancellor and sorcerer,", "a narrow waist, "
        "thin shoulders", "He has pale lined skin, a hooked nose, a short white beard and thin white hair under a black "
        "skullcap. He wears a long black robe to the ankles with gold trim, a high stiff purple collar, a heavy gold "
        "chain of office and wide black sleeves with purple cuffs."),
        "elder", ("ink", "ink", "ink"), "ink", hair=("short", "grey"), robe="ink"),
    person("regent", "knight", _look("A huge heavy adult man, a regent in armour,", "a thick waist, massive shoulders",
        "He has warm light brown skin, a heavy black beard streaked with grey and short black hair under a gold circlet. He wears "
        "gilded dark steel plate armour, a purple surcoat with a gold double eagle, a short purple cape and dark steel "
        "greaves."),
        "bulwark", ("darkslate", "darkslate", "darkslate"), "darkplum", skin="tan", hair=("crop", "charcoal"),
        size=(1.08, 1.12), shield=dict(kind="kite", mat="darkplum", trim="gold")),
    person("imperium_general", "rider", _woman("A tall strong adult woman, an imperial general,", "a narrow waist, "
        "broad shoulders, rounded hips", "She has warm light brown skin, dark eyes, a scar across one cheek and black hair in a "
        "tight braid. She wears scaled bronze lamellar armour over a purple tunic, a purple cloak pinned at the "
        "shoulder, bronze bracers, dark trousers and tall black riding boots."),
        "knight", ("charcoal", "ink", "ink"), "darkplum", skin="tan", hair=("braid", "charcoal"),
        shield=dict(kind="heater", mat="darkplum", trim="brass")),
    person("perpetua_voss", "knight", _woman("A stately older woman knight, a noble dame,", "a firm waist, square "
        "shoulders", "She has fair skin, cold grey eyes, thin lips and silver hair in a coiled braid. She wears polished "
        "steel plate armour over a long dark green surcoat with silver trim, a steel gorget and steel greaves."),
        "vanguard", ("slate", "slate", "darkslate"), "forest", hair=("bun", "grey"),
        shield=dict(kind="kite", mat="forest", trim="slate")),

    # ---- the recruits (allies), in roster order
    person("folkert", "footpad", _look("A lean young man, a toll clerk turned rogue,", "a narrow waist",
        "He has fair skin, a long face, sandy hair cut straight across and ink-stained fingers. He wears a brown "
        "leather jerkin over a mustard yellow shirt, a ledger pouch at his belt, grey trousers and soft brown boots."),
        "rogue", ("grey", "grey", "umber"), "umber", hair=("short", "gold")),
    person("imke", "man_at_arms", _woman("A strong broad adult woman, a cider presser,", "a solid waist, strong arms, "
        "rounded hips", "She has rosy fair skin, blue eyes and thick blond braids pinned up. She wears a padded "
        "green-brown gambeson with rolled sleeves, a leather apron, brown trousers and heavy wooden-soled boots."),
        "vanguard", ("umber", "umber", "darkumber"), "forest", hair=("braid", "gold")),
    person("anje", "chaplain", _woman("A plump round-faced young woman, a village singer and healer,", "a soft waist, "
        "rounded hips", "She has fair freckled skin, warm brown eyes and curly light brown hair under a white kerchief. "
        "She wears a long sage green robe to the ankles with a white collar and a cord belt."),
        "robed", ("forest", "forest", "umber"), "forest", hair=("bob", "umber")),
    person("evdokia", "savant", _woman("A tall slim adult woman, an imperial field surgeon,", "a narrow waist",
        "She has warm light brown skin, tired dark eyes and black hair in a low knot. She wears a long grey surgeon's robe to the "
        "ankles with a purple sash, a leather satchel of instruments and rolled grey sleeves."),
        "robed", ("grey", "grey", "umber"), "grey", skin="tan", hair=("lowtail", "charcoal")),
    person("ilse", "artificer", _woman("A wiry adult woman, a bridge sapper officer,", "a narrow waist, squared "
        "shoulders", "She has pale skin, sharp green eyes and short cropped red hair. She wears a navy blue officer's "
        "coat with brass buttons over a leather harness, brass goggles round her neck, grey trousers and black boots."),
        "lithe", ("grey", "grey", "ink"), "navy", hair=("crop", "ember")),
    person("dovid", "savant", _look("A thin middle-aged man, a river reckoner,", "a narrow waist",
        "He has fair skin, a long nose, small round spectacles and a short dark beard. He wears a long deep blue robe "
        "to the ankles with a brass pocket clock on a chain, a brown belt and a dark blue cap."),
        "robed", ("navy", "navy", "umber"), "navy", hair=("short", "charcoal"), robe="navy"),
    person("odile", "man_at_arms", _woman("A tall hard veteran woman, a mercenary captain,", "a firm waist, broad "
        "shoulders", "She has weathered tan skin, a scarred chin and grey-streaked dark hair tied back. She wears a "
        "patched brown leather brigandine, a faded blue sash, steel vambraces, dark trousers and battered boots."),
        "veteran", ("charcoal", "charcoal", "darkumber"), "umber", skin="tan", hair=("lowtail", "grey")),
    person("ysmay", "yeoman", _woman("A sturdy young woman, a hill farmer and archer,", "a firm waist, rounded hips",
        "She has ruddy fair skin, hazel eyes and thick wavy chestnut hair. She wears a russet wool tunic with a "
        "sheepskin vest, a tally stick at her belt, brown trousers and laced brown boots."),
        "ranger", ("umber", "umber", "darkumber"), "ember", hair=("long", "auburn")),
    person("aurel", "cavalier", _look("A slim young nobleman rider,", "a narrow waist",
        "He has fair skin, grey eyes and wavy black hair to his collar. He wears a dark green riding coat with silver "
        "trim over a steel breastplate, black riding gloves, grey breeches and tall black riding boots."),
        "prince", ("grey", "grey", "ink"), "forest", hair=("short", "charcoal"),
        shield=dict(mat="forest", trim="slate")),
    person("bence", "cavalier", _look("A stocky young man, a levy rider,", "a solid waist, broad shoulders",
        "He has tan skin, a broad face, a thick black moustache and short black hair. He wears a medieval "
        "fitted blue wool doublet with a row of cord loops, a short brown fur cap, red woollen hose and tall brown "
        "leather riding boots."),
        "knight", ("crimson", "crimson", "umber"), "royal", skin="tan", hair=("short", "charcoal")),
    person("iolo", "man_at_arms", _look("A big soot-smudged adult man, a charcoal burner,", "a thick waist, heavy "
        "arms", "He has fair skin streaked with soot, a wild black beard and shaggy black hair. He wears a sooty grey "
        "smock with a leather apron, brown wrappings on his forearms, dark trousers and wooden clogs."),
        "berserker", ("charcoal", "charcoal", "darkumber"), "grey", hair=("wild", "charcoal"), size=(1.04, 1.06)),
    person("ramonet", "yeoman", _look("A lanky middle-aged man, a granary watchman,", "a narrow waist, long arms",
        "He has warm brown skin, a long jaw, a short black-and-grey beard and a round brown felt hat. He wears a long "
        "faded russet-red wool coat with patched elbows, a rope belt with a lantern hook, brown hose and worn boots."),
        "ranger", ("umber", "umber", "darkumber"), "brass", skin="tan", hair=("short", "grey")),
    person("radko", "artificer", _look("A square-built adult man, a quarry foreman,", "a solid waist, square "
        "shoulders", "He has fair weathered skin, a broken nose, a neat brown beard and a close leather coif. He "
        "wears a dusty grey wool tunic to mid-thigh with a measuring rod on his belt, leather gloves, grey hose and "
        "heavy boots."),
        "veteran", ("grey", "grey", "darkumber"), "slate", hair=("crop", "umber")),
    person("goda", "man_at_arms", _woman("A tall rawboned woman, a turf cutter,", "a lean waist, long strong arms",
        "She has wind-reddened fair skin, pale blue eyes and straw blond hair in a single thick braid. She wears a "
        "peat-brown wool dress kilted up over grey leggings, a leather jerkin and mud-caked boots."),
        "ranger", ("grey", "grey", "darkumber"), "umber", hair=("braid", "gold"), size=(1.02, 1.08)),
    person("milica", "yeoman", _woman("A small wiry young woman, a mountain shepherd,", "a narrow waist",
        "She has tan skin, dark eyes and black hair under a white headscarf. She wears a thick white felt cloak "
        "with red embroidery over a black vest, a grey wool dress to the knee, leggings and soft leather shoes."),
        "lithe", ("charcoal", "charcoal", "umber"), "grey", skin="tan", hair=("long", "charcoal"), size=(0.96, 0.96)),
    person("pau", "footpad", _look("A tough sun-dark adult man, a coast wrecker,", "a lean waist, ropy arms",
        "He has deep tan skin, a hooked nose, a gold earring and salt-stiff black curls. He wears a sleeveless "
        "tarred blue jerkin, a red sash, rope-wrapped forearms, rolled grey trousers and bare feet in sandals."),
        "rogue", ("grey", "grey", "umber"), "navy", skin="skin_deep", hair=("messy", "charcoal")),
    person("osric", "chaplain", _look("A heavy bald adult man, a monk and tithe keeper,", "a round belly, a thick "
        "waist", "He has ruddy fair skin, a tonsured head with a fringe of brown hair and a double chin. He wears a "
        "long brown monk's habit to the ankles with a rope belt, a wooden cross and an account book at his hip."),
        "monk", ("umber", "umber", "darkumber"), "umber", hair=("shaved", "umber"), robe="umber"),
    person("wynn", "artificer", _woman("A strong broad-shouldered woman, a village smith,", "a firm waist, strong "
        "arms", "She has dark brown skin, a burn scar on one forearm and close-cropped black hair. She wears a heavy "
        "leather smith's apron over a sleeveless dark grey shirt, thick gauntlets, dark trousers and iron-toed boots."),
        "vanguard", ("charcoal", "charcoal", "darkumber"), "darkumber", skin="skin_dark", hair=("crop", "charcoal")),
    person("gwenllian", "thaumaturge", _woman("A thin pale young woman, a shrine keeper and seer,", "a narrow waist",
        "She has very pale skin, large grey eyes and very long black hair tied with knotted coloured rags. She wears "
        "a long undyed linen robe to the ankles hung with ribbons and rag charms, and a dark green shawl."),
        "robed", ("grey", "grey", "umber"), "grey", hair=("verylong", "charcoal"), robe="grey"),
    person("zdeno", "man_at_arms", _look("A thickset middle-aged man, a kiln-yard foreman,", "a thick waist, heavy "
        "shoulders", "He has fair skin, a red face, a bristly brown moustache and close brown hair. He is "
        "bareheaded and wears a scorched brick-red padded leather jerkin to mid-thigh with laced sides, heavy gloves, "
        "brown woollen hose and thick boots."),
        "berserker", ("umber", "umber", "darkumber"), "ember", hair=("crop", "umber")),
    person("jory", "chaplain", _look("A skinny boyish young man, a novice of a knightly order,", "a narrow waist",
        "He has fair freckled skin, big ears, a nervous face and short ginger hair. He wears a long grey novice robe "
        "to the ankles with a white tabard bearing a small black door sign, and a plain rope belt."),
        "youth", ("grey", "grey", "umber"), "grey", hair=("short", "ember"), size=(0.96, 0.98)),
    person("ludmila", "templar", _woman("A tall severe adult woman, a knight warden of a fortress,", "a firm waist, "
        "broad shoulders", "She has pale skin, steel grey eyes and dark hair in a tight crown braid. She wears grey "
        "plate armour over a black surcoat with a white door sign, a black half-cape and steel greaves."),
        "vanguard", ("slate", "slate", "darkslate"), "charcoal", hair=("braid", "charcoal"),
        shield=dict(mat="charcoal", trim="grey")),
    person("joan", "yeoman", _woman("A lean weathered woman, a harbour pilot,", "a narrow waist",
        "She has tan skin, crow's feet and sun-bleached brown hair in a short tail. She wears a navy wool sea coat "
        "with brass buttons, a striped scarf, a spyglass at her belt, grey breeches and tall sea boots."),
        "ranger", ("grey", "grey", "ink"), "navy", skin="tan", hair=("tail", "umber")),
    person("alfric", "footpad", _look("A scrawny wet-looking man, a fen eel catcher,", "a narrow waist, long thin "
        "arms", "He has sallow fair skin, a long chin, stringy pale hair and a patchy beard. He wears an oiled "
        "olive-green smock, eel-skin bracers, a reed basket on his back, rolled trousers and tall wading boots."),
        "rogue", ("forest", "forest", "darkumber"), "forest", hair=("messy", "grey")),
    person("emeric", "cavalier", _look("A proud tall nobleman, a lord of a held chair,", "a narrow waist, square "
        "shoulders", "He has fair skin, a sharp nose, a pointed grey-blond beard and swept-back grey-blond hair. He "
        "wears a dark green velvet doublet over a gilded breastplate, a short hunting cape, green hose and tall "
        "brown riding boots."),
        "prince", ("forest", "forest", "umber"), "forest", hair=("short", "gold"), shield=dict(mat="forest")),
    person("lorinc", "savant", _look("A heavy dignified older man, a country judge,", "a broad belly",
        "He has ruddy fair skin, bushy white eyebrows, a long white moustache and a bald crown. He wears a long "
        "black judge's robe to the ankles with a fur collar, a brass seal on a chain and a soft black cap."),
        "elder", ("ink", "ink", "ink"), "ink", hair=("shaved", "grey"), robe="ink"),
    person("nikifor", "templar", _look("A broad grizzled adult man, an imperial colonel,", "a solid waist, broad "
        "shoulders", "He has warm light brown skin, deep-set eyes, a cropped grey beard and close grey hair. He wears bronze "
        "lamellar armour over a dark purple tunic, an empty sword scabbard, bronze greaves and black boots."),
        "veteran", ("darkumber", "darkumber", "ink"), "darkplum", skin="tan", hair=("crop", "grey"),
        shield=dict(mat="darkplum", trim="brass")),
    person("ildi", "cavalier", _woman("A tall lean young woman, a levy captain,", "a narrow waist, rounded hips",
        "She has tan skin, dark eyes, a stern mouth and long black hair in a high tail. She wears a medieval "
        "fitted blue wool doublet with cord loops under a steel breastplate, red woollen hose and tall brown leather "
        "riding boots."),
        "lithe", ("crimson", "crimson", "umber"), "royal", skin="tan", hair=("tail", "charcoal")),
    person("hild", "yeoman", _woman("A compact hard-faced young woman, a village archer,", "a firm waist",
        "She has fair skin, a grim mouth and ash blond hair hacked short. She wears a grey hooded wool tunic with "
        "a blood-stained bandage on one arm, a brown leather belt, grey trousers and muddy boots."),
        "ranger", ("grey", "grey", "darkumber"), "grey", hair=("crop", "gold")),
    person("anthimos", "thaumaturge", _look("A soft-spoken middle-aged man, a deserter teacher and mage,", "a narrow "
        "waist", "He has warm light brown skin, gentle dark eyes, a trimmed black beard and receding black hair. He wears a "
        "long faded purple robe to the ankles with the imperial gold trim torn away, and a satchel of slates."),
        "robed", ("darkplum", "darkplum", "umber"), "darkplum", skin="tan", hair=("short", "charcoal")),
    person("peyrona", "chaplain", _woman("A tall rangy older woman, a hospice sister,", "a narrow waist",
        "She has weathered fair skin, lines round her eyes and a white wimple framing her face. She wears a long "
        "black habit to the ankles with a white apron, a ring of iron keys at her belt and rolled sleeves."),
        "robed", ("ink", "ink", "ink"), "ink", hair=("short", "grey"), robe="ink"),
    person("bozhena", "artificer", _woman("A strong stocky adult woman, a royal armourer,", "a solid waist, strong "
        "arms", "She has fair skin, a broad face, braided brown hair coiled at the nape and soot on her cheek. She "
        "wears a royal blue tabard with a gold crown badge over a mail shirt, a leather apron, heavy gloves and "
        "grey boots."),
        "vanguard", ("grey", "grey", "darkumber"), "royal", hair=("bun", "umber")),
    person("zoe", "yeoman", _woman("A slight young woman, a deserter imperial archer,", "a narrow waist",
        "She has warm light brown skin, large dark eyes and short black curls. She wears a faded purple tunic with the badges "
        "cut off, a bronze-studded leather vest, grey trousers and imperial sandal boots."),
        "lithe", ("grey", "grey", "umber"), "darkplum", skin="tan", hair=("bob", "charcoal"), size=(0.95, 0.97)),
    person("wenceslas", "savant", _look("A tall stooped thin man, a parish registrar and scribe,", "a narrow waist",
        "He has fair rosy skin, a long sad face, a clean shave and thin brown hair. He wears a long dark grey scholar's "
        "robe to the ankles with ink-stained cuffs, a quill case and a heavy register book under his arm."),
        "robed", ("charcoal", "charcoal", "ink"), "charcoal", hair=("short", "umber"), robe="charcoal"),
    person("amadea", "thaumaturge", _woman("A tall striking adult woman, a name-reader and mage,", "a narrow waist, "
        "rounded hips", "She has dark brown skin, bright amber eyes and long black locs bound with gold rings. She "
        "wears a long white robe to the ankles with a deep blue stole embroidered with gold names."),
        "robed", ("grey", "grey", "umber"), "grey", skin="skin_dark", hair=("verylong", "charcoal"), robe="grey"),
    person("aurelie", "thaumaturge", _woman("A graceful young noblewoman, a mage of a royal house,", "a narrow waist, "
        "rounded hips", "She has fair skin, green eyes and long wavy golden-brown hair with a thin gold circlet. She "
        "wears a long navy blue gown-robe to the ankles with gold trim and a gold-clasped short cape."),
        "robed", ("navy", "navy", "umber"), "navy", hair=("long", "gold"), robe="navy"),
    person("tjalda", "yeoman", _woman("A tall athletic young woman, a marcher archer,", "a narrow waist, broad "
        "shoulders", "She has fair skin, blue eyes and copper hair in a long braid. She wears a crimson and slate "
        "grey quartered tunic over a leather jerkin, grey trousers and brown boots."),
        "ranger", ("charcoal", "slate", "umber"), "crimson", hair=("braid", "ember")),
    person("radmila", "templar", _woman("A big strong adult woman, a fortress quartermaster knight,", "a thick waist, "
        "broad shoulders", "She has deep brown skin, a wide face, a gap-toothed grin and short black curls. She wears "
        "steel plate armour over a royal blue surcoat, a ring of keys and a tally slate at her belt, steel greaves."),
        "bulwark", ("darkslate", "slate", "darkslate"), "royal", skin="skin_deep", hair=("crop", "charcoal"),
        size=(1.04, 1.04), shield=dict(mat="royal", trim="slate")),
    person("rosalia", "footpad", _woman("A sharp-featured adult woman, a ship's purser,", "a narrow waist, rounded "
        "hips", "She has deep brown skin, shrewd eyes, gold earrings and black hair under a crimson scarf. She wears "
        "a fitted black coat with gold buttons, a coin purse and keys at her hip, dark breeches and short boots."),
        "lithe", ("charcoal", "charcoal", "ink"), "ink", skin="skin_deep", hair=("long", "charcoal")),
    person("bertrande", "chaplain", _woman("A plump motherly older woman, a cider house keeper and almoner,", "a "
        "round waist, rounded hips", "She has rosy fair skin, laugh lines and grey hair in a bun under a lace cap. She "
        "wears a long jade green robe to the ankles with gold trim, a white apron and a gold almoner's badge."),
        "robed", ("jade", "jade", "umber"), "jade", hair=("bun", "grey"), robe="jade"),
    person("darab", "savant", _look("A tall lean adult man, a river surveyor,", "a narrow waist",
        "He has dark brown skin, a neat black beard and a plum turban. He wears a long plum robe to the ankles with "
        "gold trim, a surveyor's brass compass and rolled charts at his belt."),
        "robed", ("plum", "plum", "darkplum"), "plum", skin="skin_dark", hair=("short", "charcoal"), robe="plum"),
    person("edith", "footpad", _woman("A small quick young woman, a fen boatwoman,", "a narrow waist",
        "She has tan freckled skin, bright eyes and dark hair in two short plaits. She wears a dark slate blue "
        "oilskin jerkin with navy trim, a knife belt, rolled grey trousers and tall wading boots."),
        "lithe", ("grey", "grey", "ink"), "darkslate", skin="tan", hair=("braid", "charcoal"), size=(0.95, 0.96)),
]

GROUP = {k: ("boss" if c in ("mage", "knight", "rider") else "recruit") for k, c, _, _ in PEOPLE}
LOOKS = {k: look for k, _, look, _ in PEOPLE}
CAST = {k: design(s) for k, _, _, s in PEOPLE}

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
