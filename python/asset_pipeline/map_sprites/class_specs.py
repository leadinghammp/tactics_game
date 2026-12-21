"""The 29 map-sprite classes (campaign/classes.py: 9 player classes, 11 enemy archetypes, 9 non-combatants).

Every class is built by classgen.py the way the Cavalier was (method F's 3D model, then RD Flow redraws painted back
on, method G). Each class has its own 16 colours from the master palette in fixed roles, so all the drawing code can
use the same letters:

    s S      skin, light and shade
    h H j    hair (or fur), light, base, dark
    E U      leather and wood, base and dark
    b B n    main cloth, light, base, dark
    m M d    metal, light, base, dark
    g        trim
    w o      white (eye whites, blade edges) and ink

Variety (user's rules): bodies, faces and builds differ per class; about half the women read clearly feminine
(slim, long hair) and about half the men clearly masculine (broad, beards); costume era medieval/fantasy, leaning to
knights and sorcery, with a touch of steampunk brass for the artificer.
"""
from dataclasses import dataclass, field

LETTERS = "sShHjEUbBnmMdgwo"

SKIN = dict(fair=(("skin_fair", 1), ("skin_fair", 2)), deep=(("skin_deep", 0), ("skin_deep", 1)),
            pale=(("skin_fair", 1), ("ink", 2)))
HAIR = dict(brown=(("umber", 0), ("umber", 1), ("umber", 3)), blond=(("gold", 1), ("gold", 2), ("umber", 1)),
            black=(("ink", 5), ("ink", 6), ("slate", 4)), red=(("ember", 0), ("ember", 1), ("ember", 3)),
            silver=(("ink", 1), ("ink", 2), ("ink", 4)), auburn=(("ember", 1), ("umber", 1), ("umber", 3)),
            dark=(("umber", 1), ("umber", 3), ("umber", 4)))
CLOTH = dict(blue=(("cerulean", 1), ("cerulean", 2), ("cerulean", 4)), white=(("ink", 0), ("ink", 1), ("ink", 3)),
             green=(("jade", 1), ("jade", 2), ("jade", 4)), red=(("ember", 1), ("ember", 2), ("ember", 4)),
             crimson=(("plum", 1), ("plum", 2), ("plum", 4)), purple=(("plum", 0), ("plum", 2), ("plum", 4)),
             teal=(("gale", 1), ("gale", 2), ("gale", 4)), grey=(("ink", 2), ("ink", 3), ("ink", 5)),
             charcoal=(("ink", 4), ("ink", 5), ("ink", 6)), orange=(("gold", 2), ("gold", 3), ("ember", 4)),
             brown=(("umber", 0), ("umber", 1), ("umber", 3)), pale=(("gale", 0), ("gale", 1), ("gale", 3)))
LEATHER = dict(brown=(("umber", 1), ("umber", 4)), dark=(("umber", 3), ("umber", 4)), black=(("ink", 6), ("ink", 7)))
METAL = dict(steel=(("slate", 0), ("slate", 1), ("slate", 3)), dark=(("slate", 1), ("slate", 2), ("slate", 4)),
             silver=(("gale", 1), ("slate", 0), ("slate", 2)), brass=(("gold", 1), ("gold", 2), ("umber", 3)))
TRIM = dict(gold=("gold", 1), red=("ember", 1), white=("ink", 0), green=("jade", 0), brass=("gold", 2))


@dataclass
class Spec:
    key: str                    # the in-game class key (campaign/classes.py)
    name: str
    group: str                  # player | enemy | npc
    look: str                   # who it is, for the RD Flow caption
    weapon: str = "none"        # sword lance bow tome staff dagger axe hammer stick shovel scroll none
    build: str = "standard"     # slim | standard | broad
    style: str = "short"        # hair: short long bun none
    head: str = "none"          # headgear: none hood helmet greathelm openhelm cap hat headband bandage goggles
    beard: bool = False
    torso: str = "plate"        # plate tabard leather tunic robe apron coat dress vest
    arms: str = "plate"         # plate mail cloth bare robe
    legs: str = "boots"         # boots greaves trousers robe
    skin: str = "fair"
    hair: str = "brown"
    cloth: str = "blue"
    leather: str = "brown"
    metal: str = "steel"
    trim: str = "gold"
    model: str = "person"       # person | rider | cart
    extras: tuple = field(default_factory=tuple)   # satchel, apron, belt_rope, cape

    def colours(self) -> dict:
        roles = dict(zip("sS", SKIN[self.skin]))
        roles.update(zip("hHj", HAIR[self.hair]))
        roles.update(zip("EU", LEATHER[self.leather]))
        roles.update(zip("bBn", CLOTH[self.cloth]))
        roles.update(zip("mMd", METAL[self.metal]))
        roles["g"] = TRIM[self.trim]
        roles["w"], roles["o"] = ("ink", 0), ("ink", 7)
        return roles


SPECS = [
    # ---- player base classes (CLASS_SYSTEM.md); the Cavalier itself is method G's approved sheet
    Spec("cavalier", "Cavalier", "player", "young knight with short brown hair. A blue tunic with gold trim under a "
         "grey steel breastplate, brown boots, and a short straight steel sword", weapon="sword"),
    Spec("templar", "Templar", "player", "young holy knight with short blond hair. A white tabard with a red cross over "
         "grey steel plate armour, steel greaves, and a long lance with a steel tip", weapon="lance", build="broad",
         torso="tabard", arms="plate", legs="greaves", hair="blond", cloth="white", trim="red"),
    Spec("yeoman", "Yeoman", "player", "young woman archer with long auburn hair. A green tunic with a brown leather "
         "belt, green trousers, brown boots, and a wooden longbow", weapon="bow", build="slim", style="long",
         torso="tunic", arms="cloth", legs="boots", hair="auburn", cloth="green", trim="gold"),
    Spec("thaumaturge", "Thaumaturge", "player", "young fire mage with short black hair. A long red robe with gold "
         "trim and a gold sash, holding a dark red book with gold corners", weapon="tome", style="short",
         torso="robe", arms="robe", legs="robe", hair="black", cloth="red", trim="gold"),
    Spec("chaplain", "Chaplain", "player", "young woman healer with long blond hair. A long white robe with gold trim, "
         "holding a wooden staff topped with a gold ring", weapon="staff", build="slim", style="long", torso="robe",
         arms="robe", legs="robe", hair="blond", cloth="white", trim="gold"),
    Spec("footpad", "Footpad", "player", "young rogue in a dark purple hood, a brown leather jerkin, dark trousers, "
         "soft boots, and a short dagger", weapon="dagger", build="slim", head="hood", torso="leather", arms="cloth",
         legs="trousers", skin="deep", hair="dark", cloth="purple", leather="brown"),
    Spec("man_at_arms", "Man-at-Arms", "player", "burly bearded soldier in a round steel helmet, a green tabard over "
         "steel plate armour, steel greaves, holding a steel battle axe", weapon="axe", build="broad", head="helmet",
         beard=True, torso="tabard", arms="plate", legs="greaves", hair="brown", cloth="green", trim="gold"),
    Spec("savant", "Savant", "player", "young woman scholar with long silver hair. A long pale teal robe with gold "
         "trim, holding a wooden staff topped with a gold ring", weapon="staff", style="long", torso="robe",
         arms="robe", legs="robe", skin="deep", hair="silver", cloth="teal", trim="gold"),
    Spec("artificer", "Artificer", "player", "young woman smith with red hair in a bun and brass goggles on her "
         "forehead. A brown leather apron over a blue shirt, brown boots, holding a steel war hammer",
         weapon="hammer", head="goggles", style="bun", torso="apron", arms="cloth", legs="boots", hair="red", cloth="blue",
         metal="steel", trim="brass"),
    # ---- enemy archetypes: crimson and dark steel, so the opposing army reads as one force
    Spec("soldier", "Soldier", "enemy", "soldier in a round steel helmet, a dark red tabard over grey mail, brown "
         "boots, holding a spear", weapon="lance", head="helmet", torso="tabard", arms="mail", legs="boots",
         cloth="crimson", metal="dark", trim="gold"),
    Spec("fighter", "Fighter", "enemy", "burly bare-armed fighter with a shaved head, a short black beard and a red "
         "headband. A brown leather vest, dark trousers, holding a steel axe", weapon="axe", build="broad",
         head="headband", style="none", beard=True, torso="vest", arms="bare", legs="trousers", skin="deep", hair="black",
         cloth="red", leather="brown", trim="red"),
    Spec("knight", "Knight", "enemy", "heavy armoured knight in a full steel helmet with a narrow eye slit. Thick "
         "grey steel plate armour with dark red trim, holding a lance", weapon="lance", build="broad",
         head="greathelm", torso="plate", arms="plate", legs="greaves", cloth="crimson", metal="dark", trim="red"),
    Spec("archer", "Archer", "enemy", "woman archer in a dark red hood, a brown leather jerkin, dark trousers, "
         "holding a wooden bow", weapon="bow", build="slim", head="hood", torso="leather", arms="cloth",
         legs="trousers", cloth="crimson", leather="brown"),
    Spec("rider", "Rider", "enemy", "cavalry soldier riding a brown horse, wearing a round steel helmet and a dark red "
         "tabard, holding a sword", weapon="sword", head="helmet", torso="tabard", arms="mail", legs="boots",
         cloth="crimson", metal="dark", hair="brown", model="rider"),
    Spec("mage", "Mage", "enemy", "dark mage in a deep purple hooded robe with gold trim, holding a black book",
         weapon="tome", head="hood", torso="robe", arms="robe", legs="robe", skin="pale", cloth="purple",
         leather="black", trim="gold"),
    Spec("cleric", "Cleric", "enemy", "woman cleric with long black hair. A long grey robe with dark red trim, "
         "holding a wooden staff", weapon="staff", build="slim", style="long", torso="robe", arms="robe",
         legs="robe", hair="black", cloth="grey", trim="red"),
    Spec("thief", "Thief", "enemy", "thief in a dark grey hood and face mask, dark leather clothes, holding a dagger",
         weapon="dagger", build="slim", head="hood", torso="leather", arms="cloth", legs="trousers", skin="deep",
         cloth="charcoal", leather="dark"),
    Spec("sapper", "Sapper", "enemy", "sapper in a dented steel helmet, a brown leather coat, holding a heavy war "
         "hammer", weapon="hammer", head="helmet", torso="coat", arms="cloth", legs="boots", cloth="brown",
         metal="dark", trim="brass"),
    Spec("brigand", "Brigand", "enemy", "bearded brigand with wild brown hair and a red headband. A ragged orange "
         "tunic and brown trousers, holding an axe", weapon="axe", build="broad", head="headband", beard=True,
         torso="tunic", arms="bare", legs="trousers", hair="dark", cloth="orange", trim="red"),
    Spec("warden", "Warden", "enemy", "elite woman warden knight in a steel helmet with an open face, silver plate "
         "armour with gold trim and a dark green tabard, holding a lance", weapon="lance", head="openhelm",
         torso="tabard", arms="plate", legs="greaves", skin="deep", hair="black", cloth="green", metal="silver",
         trim="gold"),
    # ---- non-combatants: no weapons, plainer colours
    Spec("villager", "Villager", "npc", "village woman with brown hair in a bun. A plain green dress with a white "
         "apron, brown shoes", style="bun", build="slim", torso="dress", arms="cloth", legs="robe", hair="brown",
         cloth="green", trim="white", extras=("apron",)),
    Spec("courier", "Courier", "npc", "young courier in a brown cap, a light blue tunic, a leather satchel on the hip, "
         "brown boots", head="cap", build="slim", torso="tunic", arms="cloth", legs="boots", hair="blond",
         cloth="pale", extras=("satchel",)),
    Spec("wounded", "Wounded", "npc", "wounded man with a white bandage around his head, a torn grey tunic, limping",
         head="bandage", torso="tunic", arms="cloth", legs="trousers", skin="deep", hair="black", cloth="grey",
         trim="red"),
    Spec("cart", "Cart", "npc", "small wooden supply cart with two wheels, loaded with sacks under a pale canvas "
         "cover", model="cart", cloth="pale", leather="brown", metal="dark"),
    Spec("worker", "Worker", "npc", "labourer with short black hair and a stubbly beard, rolled sleeves, a brown "
         "leather apron, carrying a shovel", weapon="shovel", build="broad", beard=True,
         torso="apron", arms="bare", legs="trousers", hair="black", cloth="brown"),
    Spec("pilgrim", "Pilgrim", "npc", "pilgrim in a long pale grey hooded robe with a rope belt, holding a wooden "
         "walking stick", weapon="stick", head="hood", torso="robe", arms="robe", legs="robe", skin="deep",
         cloth="grey", trim="brass"),
    Spec("clerk", "Clerk", "npc", "clerk with neat black hair, a long dark coat with brass buttons, holding a rolled "
         "scroll", weapon="scroll", build="slim", torso="coat", arms="cloth", legs="boots",
         hair="black", cloth="charcoal", trim="brass"),
    Spec("envoy", "Envoy", "npc", "woman envoy in a wide-brimmed hat with a feather, a fine blue coat with gold trim, "
         "holding a sealed scroll", weapon="scroll", head="hat", style="long", build="slim", torso="coat", arms="cloth",
         legs="boots", hair="auburn", cloth="blue", trim="gold"),
    Spec("deserter", "Deserter", "npc", "deserter soldier with messy brown hair and stubble, a torn dark red tabard "
         "over rusty mail, no weapon", beard=True, torso="tabard", arms="mail", legs="boots",
         hair="brown", cloth="crimson", metal="dark", trim="gold"),
]
BY_KEY = {s.key: s for s in SPECS}
