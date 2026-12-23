"""
class_book.py - every class of the campaign, built out: what each of the 120 classes is, carries, moves like,
grows into, and can do.

class_tree.py keeps the shape of the tree (9 base lines, 3 first promotions each, 3 second promotions each, the
four elemental specialists under Conjuror) and the formula stat bonuses. This module adds what the game needs to
make each class play differently:

    weapons   what it can hold. Tomes are split into three schools: anima (fire, wind, water, earth), dark and
              light. Every other kind is the weapon type itself (sword, lance, axe, bow, dagger, hammer, staff).
    move, mounted, armoured
              mounted units pay the mounted terrain costs; armoured units take hammers' armour-breaking blows.
    growth    the eight level-up chances, as fractions, after promotion
    bonus     stats gained on promotion (class_tree's formula bonus plus HP)
    skills    the class's own skill; a second promotion keeps its first promotion's skill as well
    sheet     the map sprite
    text      one line for the camp screen

Base classes are left exactly as campaign.classes.PLAYER has them and have no skills, so every rule here lives on
promoted classes only. Godot plays the skills (core/battle.gd); campaign/skill_rules.py mirrors them in the Python
rules, and the parity recorder's promoting runs (godot_parity.py 7p ...) check that both sides agree.

SKILLS is the catalogue. A skill is a list of parts, each one of a small number of kinds the Godot battle rules
read (godot/core/battle.gd):

    mod       numbers in a fight while conditions hold. Conditions: when (attack, defend, any), weapon (kind,
              type or element of the weapon in hand; a list means any of them), vs (mounted, armoured, magic,
              hurt), self (full, hurt), place (cover = ground with avoid, open), near (ally, alone, lord),
              at (distance). Adds: hit, avoid, crit, dodge (crit avoid), dmg, prot (damage taken), def, res,
              aspd (attack speed), luck.
    aura      the same adds, given to allies within `range` tiles (not to the unit itself)
    brave     its opening blow is struck twice when it starts the fight with this weapon
    vantage   when attacked at half HP or less, strikes first
    counter   strikes back at 1 or 2 tiles, whatever the weapon
    nocounter when it starts the fight from `place`, the foe cannot strike back
    reach     the weapon's range changes by lo and hi
    proc      on its own hit (on=hit) or when hit (on=struck), a chance of flat + per_skill x Skill percent:
              lethal (the blow kills; not bosses), luna (half the foe's defence or resistance ignored),
              sol (heals the damage dealt), pavise (damage halved), or an ailment (poison, weaken, hex, slow)
    phase     at the start of its side's phase: renew (pct of its own HP), rally (amount to allies within 1;
              cleanse ends their ailments)
    heal      staff heals restore `plus` more; cleanse ends the patient's ailments
    path      these terrain marks cost 1 to cross
    pass      moves through enemy units
    plunder   gold for every enemy it defeats
    vigor     heals pct of its HP after defeating an enemy
    recoil    loses `amount` HP (never below 1) after every fight it starts
    exp       experience multiplied by `mult`
    items     potions, vulneraries and elixirs it uses heal `plus` more
    alms      gold when a chapter is won while it is in the army
    bargain   the camp shop sells for `pct` percent less while it is in the army
    versatile the weapon triangle never counts against it
"""
from __future__ import annotations

import class_tree
from campaign import classes

STAT_KEYS = ("hp", "strength", "magic", "skill", "speed", "luck", "defence", "resistance")
FOCUS = class_tree.WEAPON_STAT_FOCUS
FOCUS.setdefault("anima", ["magic", "skill"])
FOCUS.setdefault("dark", ["magic", "skill"])
FOCUS.setdefault("light", ["magic", "skill"])
KINDS = ("sword", "lance", "axe", "bow", "dagger", "hammer", "anima", "dark", "light", "staff")
KIND_NAMES = {"sword": "swords", "lance": "lances", "axe": "axes", "bow": "bows", "dagger": "daggers",
              "hammer": "hammers", "anima": "anima tomes", "dark": "dark tomes", "light": "light tomes",
              "staff": "staves"}
SCHOOL = {"fire": "anima", "wind": "anima", "water": "anima", "earth": "anima", "dark": "dark", "light": "light"}
ROUGH = "Tthrs*x"        # forest, brush, hill, reeds, shingle, snow, rubble: checked against the terrain table

# ailments: what they do and how many of the afflicted unit's phases they last
STATUS = {
    "poison": dict(name="Poisoned", turns=3, hp=3, text="loses 3 HP at the start of each of its phases"),
    "weaken": dict(name="Weakened", turns=2, add=dict(**{"def": -3, "res": -3}), text="-3 defence and resistance"),
    "hex": dict(name="Hexed", turns=2, add=dict(hit=-15, avoid=-15), text="-15 hit and avoid"),
    "slow": dict(name="Slowed", turns=2, move=-2, add=dict(aspd=-3), text="-2 move and -3 attack speed"),
}


def _mod(add, **when):
    return dict(kind="mod", add=add, **when)


SKILLS = {
    # ── cavalier line ──
    "duelists_eye": ("Duelist's Eye", "+10 hit and +10 crit with swords.",
                     [_mod(dict(hit=10, crit=10), weapon="sword")]),
    "twin_cut": ("Twin Cut", "Its opening blow in a fight it starts is struck twice, with swords.",
                 [dict(kind="brave", weapon="sword")]),
    "light_horse": ("Light Horse", "+15 avoid on open ground.", [_mod(dict(avoid=15), place="open")]),
    "command": ("Command", "Allies within 2 tiles gain +10 hit and +1 damage.",
                [dict(kind="aura", range=2, add=dict(hit=10, dmg=1))]),
    "charge": ("Charge", "+3 damage when it starts the fight.", [_mod(dict(dmg=3), when="attack")]),
    "skewer": ("Skewer", "+15 crit and +10 hit with lances when it starts the fight.",
               [_mod(dict(crit=15, hit=10), when="attack", weapon="lance")]),
    "caracole": ("Caracole", "+15 hit and +2 damage when striking from 2 tiles away.",
                 [_mod(dict(hit=15, dmg=2), at=2)]),
    "rally_horn": ("Rally Horn", "At the start of each phase, allies beside it recover 5 HP.",
                   [dict(kind="phase", effect="rally", amount=5)]),
    "wayfarer": ("Wayfarer", "Rough ground (forest, brush, hills, reeds, shingle, snow, rubble) costs 1 move.", [dict(kind="path", marks=ROUGH)]),
    "valor": ("Valor", "+3 damage and +10 hit while at full HP.", [_mod(dict(dmg=3, hit=10), self="full")]),
    "ride_down": ("Ride Down", "+2 damage and +10 crit against foes at half HP or less.",
                  [_mod(dict(dmg=2, crit=10), vs="hurt")]),
    "bulwark": ("Bulwark", "Allies within 2 tiles take 2 less damage.",
                [dict(kind="aura", range=2, add=dict(prot=2))]),
    # ── templar line ──
    "warding_faith": ("Warding Faith", "+4 resistance.", [_mod({"res": 4})]),
    "sanctified": ("Sanctified", "Recovers 20% of its HP at the start of each of its phases.",
                   [dict(kind="phase", effect="renew", pct=20)]),
    "arrest": ("Arrest", "Half of its hits slow the foe (-2 move, -3 attack speed).",
               [dict(kind="proc", on="hit", chance=50, effect="slow")]),
    "lay_on_hands": ("Lay on Hands", "Staff heals restore 5 more HP and end the patient's ailments.",
                     [dict(kind="heal", plus=5, cleanse=True)]),
    "dread_charge": ("Dread Charge", "+2 damage and +10 crit when it starts the fight.",
                     [_mod(dict(dmg=2, crit=10), when="attack")]),
    "raid": ("Raid", "+4 damage against foes at half HP or less; each foe it defeats brings 100 gold.",
             [_mod(dict(dmg=4), vs="hurt"), dict(kind="plunder", gold=100)]),
    "versatile": ("Versatile", "The weapon triangle never counts against it.", [dict(kind="versatile")]),
    "penance": ("Penance", "Skill % chance that a hit heals it by the damage dealt.",
                [dict(kind="proc", on="hit", per_skill=1.0, effect="sol")]),
    "shield_wall": ("Shield Wall", "Allies beside it take 2 less damage.",
                    [dict(kind="aura", range=1, add=dict(prot=2))]),
    "unbreakable": ("Unbreakable", "When attacked: +4 defence and +2 damage.",
                    [_mod({"def": 4, "dmg": 2}, when="defend")]),
    "iron_skin": ("Iron Skin", "Takes 2 less damage from every blow.", [_mod(dict(prot=2))]),
    "stewardship": ("Stewardship", "Allies within 2 tiles gain +10 avoid and +5 crit avoid.",
                    [dict(kind="aura", range=2, add=dict(avoid=10, dodge=5))]),
    # ── yeoman line ──
    "longshot": ("Longshot", "Bows reach 3 tiles.", [dict(kind="reach", weapon="bow", lo=0, hi=1)]),
    "deadeye": ("Deadeye", "+15 hit, +2 damage and +15 crit with bows.",
                [_mod(dict(hit=15, dmg=2, crit=15), weapon="bow")]),
    "close_quarters": ("Close Quarters", "Bows can strike a foe standing beside it.",
                       [dict(kind="reach", weapon="bow", lo=-1, hi=0)]),
    "herb_lore": ("Herb Lore", "Forests and brush cost 1 move; at the start of each phase allies beside it "
                  "recover 5 HP.", [dict(kind="path", marks="Tt"), dict(kind="phase", effect="rally", amount=5)]),
    "stalker": ("Stalker", "+15 avoid on ground that gives cover.", [_mod(dict(avoid=15), place="cover")]),
    "waylay": ("Waylay", "+5 damage when it starts the fight from cover.",
               [_mod(dict(dmg=5), when="attack", place="cover")]),
    "stand_and_deliver": ("Stand and Deliver", "Each foe it defeats brings 150 gold.",
                          [dict(kind="plunder", gold=150)]),
    "black_market": ("Black Market", "While it is in the army the shop sells for 25% less; each foe it defeats "
                     "brings 50 gold.", [dict(kind="bargain", pct=25), dict(kind="plunder", gold=50)]),
    "skirmisher": ("Skirmisher", "+10 hit and +10 avoid when striking from 2 tiles away.",
                   [_mod(dict(hit=10, avoid=10), at=2)]),
    "swift_shot": ("Swift Shot", "+4 attack speed and +2 damage with bows.", [_mod(dict(aspd=4, dmg=2), weapon="bow")]),
    "vault": ("Vault", "Moves through enemy lines.", [dict(kind="pass")]),
    "hawks_eye": ("Hawk's Eye", "Allies within 2 tiles gain +10 hit and +5 crit.",
                  [dict(kind="aura", range=2, add=dict(hit=10, crit=5))]),
    # ── thaumaturge line ──
    "spellcraft": ("Spellcraft", "+2 damage with tomes.", [_mod(dict(dmg=2), weapon=["anima", "dark", "light"])]),
    "convergence": ("Convergence", "+10 hit and +5 crit with any tome.",
                    [_mod(dict(hit=10, crit=5), weapon=["anima", "dark", "light"])]),
    "distillation": ("Distillation", "Potions, vulneraries and elixirs it uses heal 10 more HP.",
                     [dict(kind="items", plus=10)]),
    "inferno": ("Inferno", "+10 crit with fire tomes.", [_mod(dict(crit=10), weapon="fire")]),
    "gale": ("Gale", "+15 hit with wind tomes.", [_mod(dict(hit=15), weapon="wind")]),
    "undertow": ("Undertow", "+1 damage with water tomes; Skill % chance that a hit heals it by the damage dealt.",
                 [_mod(dict(dmg=1), weapon="water"), dict(kind="proc", on="hit", per_skill=1.0, effect="sol",
                                                          weapon="water")]),
    "quake": ("Quake", "+4 damage with earth tomes.", [_mod(dict(dmg=4), weapon="earth")]),
    "wither": ("Wither", "Half of its hits with dark tomes weaken the foe (-3 defence and resistance).",
               [dict(kind="proc", on="hit", chance=50, effect="weaken", weapon="dark")]),
    "grave_pact": ("Grave Pact", "+2 damage with dark tomes; recovers half its HP after defeating a foe.",
                   [_mod(dict(dmg=2), weapon="dark"), dict(kind="vigor", pct=50)]),
    "dark_insight": ("Dark Insight", "Skill % chance that a hit ignores half the foe's resistance.",
                     [dict(kind="proc", on="hit", per_skill=1.0, effect="luna")]),
    "unhinge": ("Unhinge", "Half of its hits slow the foe (-2 move, -3 attack speed).",
                [dict(kind="proc", on="hit", chance=50, effect="slow")]),
    "arcane_ward": ("Arcane Ward", "+3 resistance and +10 crit avoid.", [_mod({"res": 3, "dodge": 10})]),
    "counterspell": ("Counterspell", "+2 damage when attacked; against magic, +15 hit and a further +2 damage.",
                     [_mod(dict(dmg=2), when="defend"), _mod(dict(hit=15, dmg=2), when="defend", vs="magic")]),
    "infernal_pact": ("Infernal Pact", "+5 damage, but loses 3 HP after every fight it starts.",
                      [_mod(dict(dmg=5)), dict(kind="recoil", amount=3)]),
    "hex": ("Hex", "Half of its hits hex the foe (-15 hit and avoid).",
            [dict(kind="proc", on="hit", chance=50, effect="hex")]),
    # ── chaplain line ──
    "benediction": ("Benediction", "Staff heals restore 5 more HP.", [dict(kind="heal", plus=5)]),
    "grace": ("Grace", "Staves reach 3 tiles; heals restore 5 more HP and end ailments.",
              [dict(kind="reach", weapon="staff", lo=0, hi=1), dict(kind="heal", plus=5, cleanse=True)]),
    "alms": ("Alms", "Every chapter won while it is in the army brings 200 gold.", [dict(kind="alms", gold=200)]),
    "vigil": ("Vigil", "+3 defence and +3 resistance.", [_mod({"def": 3, "res": 3})]),
    "radiance": ("Radiance", "+10 hit and +1 damage with light tomes.",
                 [_mod(dict(hit=10, dmg=1), weapon="light")]),
    "judgement": ("Judgement", "+1 damage and +10 crit with light tomes.",
                  [_mod(dict(dmg=1, crit=10), weapon="light")]),
    "omen": ("Omen", "When attacked at half HP or less, strikes first.", [dict(kind="vantage")]),
    "zeal": ("Zeal", "Allies within 2 tiles deal +2 damage.", [dict(kind="aura", range=2, add=dict(dmg=2))]),
    "augury": ("Augury", "+10 avoid and +10 crit avoid.", [_mod(dict(avoid=10, dodge=10))]),
    "channel": ("Channel", "At the start of each phase, allies beside it recover 5 HP and lose their ailments.",
                [dict(kind="phase", effect="rally", amount=5, cleanse=True)]),
    "beggars_luck": ("Beggar's Luck", "+10 luck in a fight (harder to hit and to crit).", [_mod(dict(luck=10))]),
    "brotherhood": ("Brotherhood", "With an ally beside it: +2 damage and 2 less damage taken.",
                    [_mod(dict(dmg=2, prot=2), near="ally")]),
    # ── footpad line ──
    "lethality": ("Lethality", "1 hit in 10 is fatal (not against commanders).",
                  [dict(kind="proc", on="hit", chance=10, effect="lethal")]),
    "ambush": ("Ambush", "Foes cannot strike back when it attacks from cover; +15 crit when it starts the fight.",
               [dict(kind="nocounter", place="cover"), _mod(dict(crit=15), when="attack")]),
    "shadow_walk": ("Shadow Walk", "Moves through enemy lines.", [dict(kind="pass")]),
    "venom": ("Venom", "Every hit poisons (3 HP at the start of each of the foe's next 3 phases).",
              [dict(kind="proc", on="hit", chance=100, effect="poison")]),
    "flourish": ("Flourish", "+10 avoid and +5 crit.", [_mod(dict(avoid=10, crit=5))]),
    "letter_of_marque": ("Letter of Marque", "+3 damage against foes at half HP or less; each foe it defeats "
                         "brings 100 gold.", [_mod(dict(dmg=3), vs="hurt"), dict(kind="plunder", gold=100)]),
    "sea_shanty": ("Sea Shanty", "Allies within 2 tiles gain +2 attack speed and +5 hit.",
                   [dict(kind="aura", range=2, add=dict(aspd=2, hit=5))]),
    "riposte": ("Riposte", "When attacked: +3 damage and +10 hit.", [_mod(dict(dmg=3, hit=10), when="defend")]),
    "pickpocket": ("Pickpocket", "+3 attack speed; each foe it defeats brings 100 gold.",
                   [_mod(dict(aspd=3)), dict(kind="plunder", gold=100)]),
    "drifter": ("Drifter", "+10 hit and +10 avoid on ground that gives cover.",
                [_mod(dict(hit=10, avoid=10), place="cover")]),
    "bluff": ("Bluff", "+20 avoid when attacked.", [_mod(dict(avoid=20), when="defend")]),
    # ── man-at-arms line ──
    "plate": ("Plate", "Takes 2 less damage from every blow.", [_mod(dict(prot=2))]),
    "wrath": ("Wrath", "+20 crit at half HP or less.", [_mod(dict(crit=20), self="hurt")]),
    "line_breaker": ("Line Breaker", "+4 damage against armoured foes.", [_mod(dict(dmg=4), vs="armoured")]),
    "ironward": ("Ironward", "Allies within 2 tiles gain +3 defence.", [dict(kind="aura", range=2, add={"def": 3})]),
    "standard": ("Standard", "Allies within 2 tiles gain +5 hit and +5 avoid.",
                 [dict(kind="aura", range=2, add=dict(hit=5, avoid=5))]),
    "cover_fire": ("Shield Cover", "Skill % chance to halve the damage of a blow it takes.",
                   [dict(kind="proc", on="struck", per_skill=1.0, effect="pavise")]),
    "retainers_oath": ("Retainer's Oath", "Beside a lord: +3 damage and +3 defence.",
                       [_mod({"dmg": 3, "def": 3}, near="lord")]),
    "hold_the_gate": ("Hold the Gate", "When attacked +3 defence; at the start of each phase allies beside it "
                      "recover 5 HP.", [_mod({"def": 3}, when="defend"),
                                        dict(kind="phase", effect="rally", amount=5)]),
    "spearhead": ("Spearhead", "+2 damage and +10 hit when it starts the fight.",
                  [_mod(dict(dmg=2, hit=10), when="attack")]),
    "breach": ("Breach", "Skill % chance that a hit ignores half the foe's defence.",
               [dict(kind="proc", on="hit", per_skill=1.0, effect="luna")]),
    "pillage": ("Pillage", "Each foe it defeats brings 100 gold; recovers 20% HP after a kill.",
                [dict(kind="plunder", gold=100), dict(kind="vigor", pct=20)]),
    "war_cry": ("War Cry", "Allies within 2 tiles gain +2 damage and +5 crit.",
                [dict(kind="aura", range=2, add=dict(dmg=2, crit=5))]),
    # ── savant line ──
    "mystic_ward": ("Mystic Ward", "Allies within 2 tiles gain +3 resistance.",
                    [dict(kind="aura", range=2, add={"res": 3})]),
    "enchantment": ("Enchantment", "Staves reach 3 tiles; heals restore 3 more HP.",
                    [dict(kind="reach", weapon="staff", lo=0, hi=1), dict(kind="heal", plus=3)]),
    "portent": ("Portent", "When attacked: +15 avoid and +15 crit avoid.",
                [_mod(dict(avoid=15, dodge=15), when="defend")]),
    "scholar": ("Scholar", "Gains half as much experience again.", [dict(kind="exp", mult=1.5)]),
    "overflow": ("Overflow", "+3 damage with tomes while at full HP.",
                 [_mod(dict(dmg=3), weapon=["anima", "dark", "light"], self="full")]),
    "twin_cast": ("Twin Cast", "Its opening spell in a fight it starts is cast twice.",
                  [dict(kind="brave", weapon=["anima", "dark", "light"])]),
    "spell_ward": ("Spell Ward", "+4 resistance when attacked; strikes back at 1 or 2 tiles whatever it holds.",
                   [dict(kind="counter"), _mod({"res": 4}, when="defend")]),
    "mirage": ("Mirage", "+20 avoid.", [_mod(dict(avoid=20))]),
    "ward_lore": ("Ward Lore", "+3 resistance and +10 hit with tomes.",
                  [_mod({"res": 3}), _mod(dict(hit=10), weapon=["anima", "dark", "light"])]),
    "rune_carving": ("Rune Carving", "Skill % chance that a hit ignores half the foe's resistance.",
                     [dict(kind="proc", on="hit", per_skill=1.0, effect="luna")]),
    "wraithwalk": ("Wraithwalk", "Moves through enemy lines; +10 avoid.", [dict(kind="pass"), _mod(dict(avoid=10))]),
    "shadowbind": ("Shadowbind", "Half of its hits slow the foe (-2 move, -3 attack speed).",
                   [dict(kind="proc", on="hit", chance=50, effect="slow")]),
    # ── artificer line ──
    "temper": ("Temper", "+2 damage with hammers.", [_mod(dict(dmg=2), weapon="hammer")]),
    "hammerfall": ("Hammerfall", "Its opening blow in a fight it starts is struck twice, with hammers.",
                   [dict(kind="brave", weapon="hammer")]),
    "journeymans_road": ("Journeyman's Road", "Gains half as much experience again.", [dict(kind="exp", mult=1.5)]),
    "ward_stones": ("Ward Stones", "Allies beside it take 3 less damage.",
                    [dict(kind="aura", range=1, add=dict(prot=3))]),
    "honed_edge": ("Honed Edge", "+10 crit and +1 damage with swords.", [_mod(dict(crit=10, dmg=1), weapon="sword")]),
    "truesteel": ("Truesteel", "+3 damage and +10 hit with swords.", [_mod(dict(dmg=3, hit=10), weapon="sword")]),
    "guild_contracts": ("Guild Contracts", "Every chapter won while it is in the army brings 300 gold.",
                        [dict(kind="alms", gold=300)]),
    "whetstone": ("Whetstone", "Allies within 2 tiles gain +5 crit and +1 damage.",
                  [dict(kind="aura", range=2, add=dict(crit=5, dmg=1))]),
    "smiths_arm": ("Smith's Arm", "+2 damage and +5 hit with hammers and swords.",
                   [_mod(dict(dmg=2, hit=5), weapon=["hammer", "sword"])]),
    "molten_strike": ("Molten Strike", "Skill % chance that a hit ignores half the foe's defence.",
                      [dict(kind="proc", on="hit", per_skill=1.0, effect="luna")]),
    "fitted_plate": ("Fitted Plate", "+4 defence.", [_mod({"def": 4})]),
    "contraption": ("Contraption", "Hammers reach 2 tiles.", [dict(kind="reach", weapon="hammer", lo=0, hi=1)]),
}

# id: (weapons, move, mounted, armoured, skill, sheet or "", text)
# Move: foot 5 (6 for the quick lines), mounted 7, heavy armour 4.
BOOK = {
    # ── Cavalier: sword ──
    "chevalier": ("sword", 6, False, False, "duelists_eye", "", "A precision duelist who lives for the clean cut."),
    "blademaster": ("sword", 6, False, False, "twin_cut", "", "The sword perfected: two cuts where others make one."),
    "hussar": ("sword lance bow", 7, True, False, "light_horse", "rider",
               "Light horse with three weapons, hard to pin down on open ground."),
    "marshal": ("sword", 6, False, False, "command", "", "A field commander whose orders steady every blade near."),
    "lancer": ("lance", 7, True, False, "charge", "rider", "Trades the sword for the lance and the charge."),
    "uhlan": ("lance", 7, True, False, "skewer", "rider", "Master of the couched lance."),
    "reiter": ("lance sword bow", 7, True, False, "caracole", "rider",
               "Rides in, strikes from a distance, wheels away."),
    "outrider": ("lance staff", 7, True, False, "rally_horn", "rider",
                 "Scout and rallier; carries a staff for the wounded."),
    "knight_errant": ("sword lance", 6, False, False, "wayfarer", "", "A wandering knight at home on any road."),
    "gallant": ("sword", 6, False, False, "valor", "", "Fights best unscratched: a blade of pure nerve."),
    "chasseur": ("sword lance bow", 7, True, False, "ride_down", "rider", "A hunter on horseback who runs down the hurt."),
    "castellan": ("sword lance", 6, False, False, "bulwark", "", "Keeper of a castle; the line holds where it stands."),
    # ── Templar: lance, armoured ──
    "hospitaller": ("lance", 5, False, True, "warding_faith", "", "A knight of the hospital: lance and prayer."),
    "grand_hospitaller": ("lance", 5, False, True, "sanctified", "", "Heals its own wounds between blows."),
    "constable": ("lance sword axe", 5, False, True, "arrest", "", "Keeper of the king's peace; its blows hobble."),
    "paladin": ("lance staff", 7, True, False, "lay_on_hands", "rider", "A mounted knight who heals as well as fights."),
    "black_rider": ("sword", 7, True, False, "dread_charge", "rider", "An oath-broken rider who hits first and hard."),
    "reiver": ("sword", 7, True, False, "raid", "rider", "A border raider who finishes the weak and takes the purse."),
    "free_rider": ("sword lance axe", 7, True, False, "versatile", "rider",
                   "A rider for hire who has learned every weapon's answer."),
    "confessor": ("sword dark", 7, True, False, "penance", "rider", "Dark rites mend its wounds as it strikes."),
    "bastion": ("lance sword", 5, False, True, "shield_wall", "", "A wall of steel that shelters those beside it."),
    "rampart": ("lance", 4, False, True, "unbreakable", "knight", "Immovable: hardest to break when attacked."),
    "ironclad": ("lance sword axe", 4, False, True, "iron_skin", "knight", "Clad head to foot; every blow is lessened."),
    "seneschal": ("lance sword", 5, False, True, "stewardship", "", "Steward of a great house, guarding its people."),
    # ── Yeoman: bow ──
    "marksman": ("bow", 5, False, False, "longshot", "", "Draws a longer bow: reaches 3 tiles."),
    "sharpshooter": ("bow", 5, False, False, "deadeye", "", "Never misses what it aims at."),
    "carabinier": ("bow dagger sword", 5, False, False, "close_quarters", "", "Shoots point-blank as well as afar."),
    "forester": ("bow staff", 5, False, False, "herb_lore", "", "A keeper of woods who knows the healing herbs."),
    "poacher": ("dagger", 6, False, False, "stalker", "thief", "Leaves the bow for the knife and the thicket."),
    "brigand": ("dagger", 6, False, False, "waylay", "thief", "Strikes from cover with a cutthroat's blade."),
    "highwayman": ("dagger bow sword", 7, True, False, "stand_and_deliver", "rider",
                   "A mounted robber of the king's highway."),
    "fence": ("dagger", 6, False, False, "black_market", "thief", "Knows where goods go cheap, and how to sell."),
    "dragoon": ("bow dagger", 7, True, False, "skirmisher", "rider", "Mounted archer who fights at two tiles."),
    "courser": ("bow", 8, True, False, "swift_shot", "rider", "The fastest bow on the field."),
    "voltigeur": ("bow dagger sword", 7, True, False, "vault", "rider", "Vaults through enemy lines."),
    "falconer": ("bow dagger", 7, True, False, "hawks_eye", "rider", "Its hawk marks foes for the whole line."),
    # ── Thaumaturge: anima ──
    "conjuror": ("anima", 5, False, False, "spellcraft", "", "An elemental generalist: every tome hits harder."),
    "elementalist": ("anima dark light", 5, False, False, "convergence", "", "All three schools, none mastered."),
    "alchemist": ("anima staff", 5, False, False, "distillation", "", "Brews stronger draughts and mends with the staff."),
    "pyromancer": ("anima", 5, False, False, "inferno", "", "Fire alone, and fire made fierce."),
    "aeromancer": ("anima", 5, False, False, "gale", "", "Wind alone: swift and sure."),
    "hydromancer": ("anima", 5, False, False, "undertow", "", "Water alone: its tide flows back to heal it."),
    "geomancer": ("anima", 5, False, False, "quake", "", "Earth alone: the heaviest blows of any tome."),
    "warlock": ("dark", 5, False, False, "wither", "mage", "Forbidden magic that eats at armour and ward."),
    "necromancer": ("dark", 5, False, False, "grave_pact", "mage", "Takes life back from the dead it makes."),
    "occultist": ("dark anima light", 5, False, False, "dark_insight", "mage", "Hidden lore that pierces any ward."),
    "alienist": ("dark", 5, False, False, "unhinge", "mage", "Unsettles minds: its foes falter and slow."),
    "arcanist": ("anima dark", 5, False, False, "arcane_ward", "", "A broad practitioner, warded against harm."),
    "magister": ("anima", 5, False, False, "counterspell", "", "Punishes whoever attacks it, spellcasters most."),
    "diabolist": ("anima dark light", 5, False, False, "infernal_pact", "mage", "Power bought with its own blood."),
    "hexer": ("anima dark", 5, False, False, "hex", "mage", "Curses that make foes miss and stumble."),
    # ── Chaplain: staff ──
    "bishop": ("staff", 5, False, False, "benediction", "", "Pure healing: every staff mends more."),
    "archbishop": ("staff", 5, False, False, "grace", "", "Heals from 3 tiles and lifts every ailment."),
    "almoner": ("staff light hammer", 5, False, False, "alms", "", "Gives alms and gathers them: gold for every win."),
    "curate": ("staff hammer", 5, False, False, "vigil", "", "A parish priest with a hammer and a steady guard."),
    "illuminator": ("light", 5, False, False, "radiance", "cleric", "Turns the light into a weapon."),
    "prophet": ("light", 5, False, False, "judgement", "cleric", "Light that judges: heavier, keener strikes."),
    "seer": ("light staff hammer", 5, False, False, "omen", "cleric", "Sees the blow coming and strikes first."),
    "evangelist": ("light staff", 5, False, False, "zeal", "cleric", "Its preaching lends strength to every arm near."),
    "oracle": ("staff light", 5, False, False, "augury", "", "Reads what is coming and steps aside."),
    "medium": ("staff", 5, False, False, "channel", "", "Mends and cleanses everyone beside it, every phase."),
    "mendicant": ("staff light hammer", 5, False, False, "beggars_luck", "", "A wandering friar whom luck follows."),
    "sworn_brother": ("staff light lance", 5, False, False, "brotherhood", "", "Fights best shoulder to shoulder."),
    # ── Footpad: dagger ──
    "assassin": ("dagger", 6, False, False, "lethality", "", "Burst from the dark: one blow in ten is fatal."),
    "hashashin": ("dagger", 6, False, False, "ambush", "", "Strikes from cover before anyone can answer."),
    "shadow": ("dagger sword bow", 6, False, False, "shadow_walk", "", "Slips through any line."),
    "poisoner": ("dagger", 6, False, False, "venom", "", "Every cut carries poison."),
    "swashbuckler": ("sword", 6, False, False, "flourish", "", "Trades the knife for the blade and the flourish."),
    "privateer": ("sword", 6, False, False, "letter_of_marque", "", "A licensed raider who finishes the wounded."),
    "buccaneer": ("sword dagger bow", 6, False, False, "versatile", "", "Has fought with everything; fears no weapon."),
    "corsair": ("sword", 6, False, False, "sea_shanty", "", "Its crew moves and strikes faster for its song."),
    "duelist": ("dagger sword", 6, False, False, "riposte", "", "A blade of choice that answers every attack."),
    "cutpurse": ("dagger", 7, False, False, "pickpocket", "", "Quick hands, quicker knife."),
    "vagabond": ("dagger sword bow", 7, False, False, "drifter", "", "At home in thickets and on hillsides."),
    "confidence_man": ("dagger sword", 6, False, False, "bluff", "", "Never where the blow lands."),
    # ── Man-at-Arms: axe ──
    "cataphract": ("axe", 4, False, True, "plate", "knight", "The heaviest armour: every blow lessened."),
    "juggernaut": ("axe", 4, False, True, "wrath", "knight", "Wounded, it only hits harder."),
    "housecarl": ("axe sword lance", 4, False, True, "line_breaker", "knight", "Breaks armoured lines."),
    "dreadnought": ("axe", 4, False, True, "ironward", "knight", "Its warding hardens every ally near."),
    "bannerman": ("sword", 5, False, False, "standard", "", "Carries the standard the line rallies to."),
    "standard_bearer": ("sword", 5, False, False, "cover_fire", "", "Takes blows on the shield, half as hard."),
    "retainer": ("sword axe hammer", 5, False, False, "retainers_oath", "", "Sworn to a lord; fiercest at the lord's side."),
    "gatekeeper": ("sword", 5, False, False, "hold_the_gate", "", "Holds the gate and keeps its people standing."),
    "vanguard": ("axe sword", 5, False, False, "spearhead", "", "First into every fight."),
    "breacher": ("axe", 5, False, False, "breach", "", "Its axe goes through armour."),
    "marauder": ("axe sword lance", 5, False, False, "pillage", "", "Takes what it kills, and its strength with it."),
    "reaver": ("axe sword", 5, False, False, "war_cry", "", "Its war cry drives the whole line on."),
    # ── Savant: staff ──
    "mystic": ("staff", 5, False, False, "mystic_ward", "", "Wards every ally near against magic."),
    "enchanter": ("staff", 5, False, False, "enchantment", "", "Heals from farther and better."),
    "diviner": ("staff anima dagger", 5, False, False, "portent", "", "Foresees attacks and is not there."),
    "loremaster": ("staff anima", 5, False, False, "scholar", "", "Learns from every fight."),
    "archmage": ("anima", 5, False, False, "overflow", "mage", "Raw magic, strongest unhurt."),
    "sorcerer": ("anima", 5, False, False, "twin_cast", "mage", "Casts twice before a foe can answer."),
    "grand_magus": ("anima staff dagger", 5, False, False, "spell_ward", "mage", "Warded against spells, and answers near or far."),
    "illusionist": ("anima staff", 5, False, False, "mirage", "mage", "Never quite where it seems."),
    "magus": ("staff anima", 5, False, False, "ward_lore", "", "A versatile scholar-caster."),
    "runemaster": ("anima", 5, False, False, "rune_carving", "", "Carved runes cut through any ward."),
    "wraith": ("staff anima dagger", 5, False, False, "wraithwalk", "", "Walks through the enemy like smoke."),
    "shadowmage": ("staff anima dagger", 5, False, False, "shadowbind", "", "Binds foes in shadow, slowing them."),
    # ── Artificer: hammer ──
    "warsmith": ("hammer", 5, False, False, "temper", "", "A smith who forges and fights with the hammer."),
    "ironmonger": ("hammer", 5, False, False, "hammerfall", "", "Two blows of the hammer for every one."),
    "journeyman": ("hammer sword axe", 5, False, False, "journeymans_road", "", "Still learning, and fast."),
    "warder": ("hammer", 5, False, False, "ward_stones", "", "Sets ward stones that shelter those beside it."),
    "bladesmith": ("sword", 5, False, False, "honed_edge", "", "Forges its own keen blades."),
    "swordsmith": ("sword", 5, False, False, "truesteel", "", "The finest sword it ever made."),
    "guildmaster": ("sword hammer axe", 5, False, False, "guild_contracts", "", "Its guild pays for every victory."),
    "whitesmith": ("sword", 5, False, False, "whetstone", "", "Sharpens every blade in the line."),
    "weaponsmith": ("hammer sword", 5, False, False, "smiths_arm", "", "Knows both the hammer and the blade."),
    "forgemaster": ("hammer", 5, False, False, "molten_strike", "", "Its blows melt through plate."),
    "armorer": ("hammer sword axe", 4, False, True, "fitted_plate", "knight", "Wears the armour it made."),
    "tinker": ("hammer sword", 5, False, False, "contraption", "", "A hammer on a chain: reaches 2 tiles."),
}

BASE_TEXT = {
    "cavalier": "A noble swordsman, quick on foot.",
    "templar": "A knight of a holy order in heavy armour, lance in hand.",
    "yeoman": "A commoner with a longbow.",
    "thaumaturge": "A wonder-worker of the anima schools: fire, wind, water and earth.",
    "chaplain": "A battlefield priest who heals with the staff.",
    "footpad": "A thief on foot, quick with a knife.",
    "man_at_arms": "A professional soldier with an axe.",
    "savant": "A scholar who heals with the staff and studies magic.",
    "artificer": "A smith who fights with the warhammer: it breaks armour.",
}
BASE_WEAPONS = {"cavalier": "sword", "templar": "lance", "yeoman": "bow", "thaumaturge": "anima",
                "chaplain": "staff", "footpad": "dagger", "man_at_arms": "axe", "savant": "staff",
                "artificer": "hammer"}
PROMOTION_HP = {1: 3, 2: 4}


def _role_growth(node, weapons: list, mounted: bool, armoured: bool) -> dict:
    """What a promotion adds to the growth chances: the formula of class_tree.py, in growth form. `mounted` and
    `armoured` are true only when this promotion is the one that puts the unit on a horse or in plate."""
    add = {s: 0.0 for s in STAT_KEYS}
    first = FOCUS[weapons[0]]
    caster = weapons[0] in ("anima", "dark", "light", "staff")
    if node.tier == 1:
        for s in first:
            add[s] += 0.05
    elif node.role == "mastery":
        for s in first:
            add[s] += 0.10
    elif node.role == "jack":
        for s in ("hp", "magic" if caster else "strength", "skill", "speed"):
            add[s] += 0.05
    elif node.role == "support":
        for s in (("strength", "defence") if caster else ("magic", "resistance")):
            add[s] += 0.05
    if mounted:
        add["speed"] += 0.05
    if armoured:
        add["defence"] += 0.10
        add["speed"] -= 0.05
    return add


def _base_line(node) -> str:
    while node.parent:
        node = class_tree.CLASS_TREE[node.parent]
    return node.id


def build() -> dict:
    """id -> everything the game knows about the class, for all 120."""
    out = {}
    for node in class_tree.CLASS_TREE.values():           # parents come before their children
        line = _base_line(node)
        if node.tier == 0:
            t = classes.PLAYER[node.id]
            out[node.id] = dict(
                name=node.name, tier=0, parent="", line=line, role="base", weapons=[BASE_WEAPONS[node.id]],
                move=t.move, mounted=t.mounted, armoured=t.name.lower() in _armoured(), growth=list(t.growth),
                bonus={}, skills=[], sheet=node.id, text=BASE_TEXT[node.id], level=1, item="")
            continue
        weapons, move, mounted, armoured, skill, sheet, text = BOOK[node.id]
        weapons = weapons.split()
        parent = out[node.parent]
        add = _role_growth(node, weapons, mounted and not parent["mounted"], armoured and not parent["armoured"])
        growth = [round(min(1.0, max(0.0, g + add[s])), 2) for g, s in zip(parent["growth"], STAT_KEYS)]
        bonus = dict(node.stat_bonus)
        bonus["hp"] = PROMOTION_HP[node.tier]
        out[node.id] = dict(
            name=node.name, tier=node.tier, parent=node.parent, line=line, role=node.role, weapons=weapons,
            move=move, mounted=mounted, armoured=armoured, growth=growth, bonus=bonus,
            skills=parent["skills"] + [skill], sheet=sheet or parent["sheet"], text=text,
            element=node.element.value if node.element else "")
    return out


def _armoured() -> set:
    from campaign import gear
    return gear.ARMOURED


def skill_table() -> dict:
    return {k: dict(name=n, text=t, parts=p) for k, (n, t, p) in SKILLS.items()}


def kind_of(item: dict) -> str:
    """The kind a class must know to hold this weapon: the school for tomes, the type for everything else."""
    if item.get("type") == "tome":
        return SCHOOL[item["element"]]
    return item.get("type", "")


PART_KINDS = {"mod", "aura", "brave", "vantage", "counter", "nocounter", "reach", "proc", "phase", "heal", "path",
              "pass", "plunder", "vigor", "recoil", "exp", "items", "alms", "bargain", "versatile"}
CONDITIONS = {"when": {"attack", "defend", "any"}, "vs": {"mounted", "armoured", "magic", "hurt"},
              "self": {"full", "hurt"}, "place": {"cover", "open"}, "near": {"ally", "alone", "lord"}}
ADDS = {"hit", "avoid", "crit", "dodge", "dmg", "prot", "def", "res", "aspd", "luck"}
EFFECTS = {"lethal", "luna", "sol", "pavise"} | set(STATUS)


def validate(book: dict | None = None, terrain_marks: str = "") -> list:
    """Problems with the book, as lines; empty when it is sound."""
    book = book or build()
    bad = []
    if len(book) != 120:
        bad.append(f"{len(book)} classes, not 120")
    weapon_words = KINDS + ("fire", "wind", "water", "earth")
    names = [c["name"] for c in book.values()]
    if len(set(names)) != len(names):
        bad.append("class names repeat")
    for k, c in book.items():
        if c["tier"] and c["parent"] not in book:
            bad.append(f"{k}: no parent {c['parent']}")
        for w in c["weapons"]:
            if w not in KINDS:
                bad.append(f"{k}: weapon kind {w}")
        if c["tier"] and len(c["skills"]) != c["tier"]:
            bad.append(f"{k}: {len(c['skills'])} skills at tier {c['tier']}")
        for s in c["skills"]:
            if s not in SKILLS:
                bad.append(f"{k}: no skill {s}")
        if not (3 <= c["move"] <= 8):
            bad.append(f"{k}: move {c['move']}")
        if c["tier"] and c["role"] == "jack" and len(c["weapons"]) < 3:
            bad.append(f"{k}: a jack of all trades with {len(c['weapons'])} weapons")
        if c["tier"] == 2 and c["role"] == "mastery" and len(c["weapons"]) != 1:
            bad.append(f"{k}: mastery with {len(c['weapons'])} weapons")
        if any(not 0 <= g <= 1 for g in c["growth"]):
            bad.append(f"{k}: growth out of range")
    for k, (_, _, parts) in SKILLS.items():
        for p in parts:
            if p["kind"] not in PART_KINDS:
                bad.append(f"{k}: part kind {p['kind']}")
            for cond, allowed in CONDITIONS.items():
                if cond in p and p[cond] not in allowed:
                    bad.append(f"{k}: {cond}={p[cond]}")
            for a in p.get("add", {}):
                if a not in ADDS:
                    bad.append(f"{k}: adds {a}")
            ws = p.get("weapon", [])
            for w in ([ws] if isinstance(ws, str) else ws):
                if w not in weapon_words:
                    bad.append(f"{k}: weapon {w}")
            if p["kind"] == "proc" and p["effect"] not in EFFECTS:
                bad.append(f"{k}: effect {p['effect']}")
            if p["kind"] == "path" and terrain_marks and any(m not in terrain_marks for m in p["marks"]):
                bad.append(f"{k}: terrain marks {p['marks']}")
    used = {s for c in book.values() for s in c["skills"]}
    for k in SKILLS:
        if k not in used:
            bad.append(f"skill {k} belongs to no class")
    return bad


# ── the reference page ───────────────────────────────────────────────────────
def markdown() -> str:
    """markdown/CLASS_BOOK.md: every class with what it carries, how it moves, grows and fights."""
    book, skills = build(), skill_table()
    stat_short = dict(zip(STAT_KEYS, ("HP", "Str", "Mag", "Skl", "Spd", "Lck", "Def", "Res")))
    out = ["# Class book", "",
           "Generated from `python/campaign/class_book.py` (`python -m campaign.class_book` in `python/`). "
           "The game reads the same data from `godot/data/campaign.json`. Promotion: level 10 and a Master Seal, "
           "then level 20 and an Advanced Seal. A second promotion keeps the first promotion's skill. Recruits who "
           "join at level 10 or higher bring the seals for their level.", "",
           "Growth is the chance of +1 at each level up. Base classes and enemies have no skills. The Python "
           "rules mirror the skills (`python/campaign/skill_rules.py`); the parity campaigns recorded with "
           "promotion (`godot_parity.py 7p ...`) check Godot against them blow by blow.", "",
           "## Ailments", ""]
    out += [f"- **{s['name']}** ({s['turns']} phases): {s['text']}" for s in STATUS.values()]
    for base in [k for k, c in book.items() if c["tier"] == 0]:
        c = book[base]
        out += ["", f"## {c['name']}", "", c["text"], ""]
        out += ["| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |", "|---|---|---|---|---|---|---|"]
        rows = [base] + [k for k, x in book.items() if x["line"] == base and x["tier"] == 1]
        order = []
        for r in rows:
            order.append(r)
            if r != base:
                order += [k for k, x in book.items() if x["parent"] == r]
        for k in order:
            x = book[k]
            name = ("&nbsp;&nbsp;" * x["tier"]) + f"**{x['name']}**"
            move = f"{x['move']}" + (", mounted" if x["mounted"] else "") + (", armoured" if x["armoured"] else "")
            bonus = ", ".join(f"{stat_short[s]} +{x['bonus'][s]}" for s in STAT_KEYS if s in x["bonus"]) or "-"
            growth = " ".join(f"{stat_short[s]} {round(g * 100)}" for s, g in zip(STAT_KEYS, x["growth"]))
            sk = skills[x["skills"][-1]] if x["skills"] else None
            skill = f"**{sk['name']}**: {sk['text']}" if sk else "-"
            weapons = ", ".join(KIND_NAMES[w] for w in x["weapons"])
            out.append(f"| {name}<br>{x['text']} | {x['tier']} | {weapons} | {move} | {bonus} | {growth} | {skill} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    import pathlib
    problems = validate()
    if problems:
        raise SystemExit("\n".join(problems))
    path = pathlib.Path(__file__).resolve().parents[2] / "markdown" / "CLASS_BOOK.md"
    path.write_text(markdown(), encoding="utf-8")
    print(path, f"{len(build())} classes, {len(SKILLS)} skills")
