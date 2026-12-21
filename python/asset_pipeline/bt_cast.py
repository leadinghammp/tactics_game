#!/usr/bin/env python3
"""bt_cast.py - the 18 characters as layer recipes over the templates, attributes taken from graphics/new_character/portrait_sources."""
import bt_figures


def _c(key, title, body, **kw):
    s = dict(key=key, title=title, body=body, moves=key, eyes="navy", trim="gold", belt="darkleather")
    s.update(kw)
    return s


def arms(sleeve, vambrace, hand, cut=0.5, cuff=0.8):
    return [(cut, sleeve), (cuff, vambrace), (1.0, hand)]


def legs(thigh, shin, boot, knee=0.42, ankle=0.76):
    return [(knee, thigh), (ankle, shin), (1.0, boot)]


CAST = [
    _c("brisa", "Brisa - spear knight", "vanguard", skin="fair", eyes="slate", hair=("brisa", "h_copper"),
       torso="rust", trim="leather", arms=arms("sand", "steel", "leather", 0.45), hands="leather",
       legs=legs("charcoal", "steel", "leather"), skirt=("tunic", "rust"), hem="leather", pauldron=("steel", 3.0),
       weapon="spear", wwood="sand", shield=("heater", "steel"), shield_trim="crimson", tassel=("saffron", 9, 9.0)),
    _c("darius", "Darius - great knight", "bulwark", skin="deepskin", eyes="darkleather", hair=("darius", "h_black"),
       beard=("scruff", "h_black"), torso="steel", flags=("plate",), trim="steel", arms=arms("darksteel", "steel", "darksteel", 0.42, 0.78),
       hands="darksteel", legs=legs("darksteel", "steel", "darksteel"), skirt=("tunic", "royal"), cape=("royal", 19),
       pauldron=("royal", 3.3), pauldron_trim="gold", weapon="sword", shield=("kite", "royal")),
    _c("leif", "Leif - young prince", "knight", skin="fair", eyes="forest", hair=("leif", "h_chestnut"),
       torso="navy", flags=("buttons",), arms=arms("royal", "steel", "cream"), hands="cream",
       legs=legs("cream", "cream", "leather", 0.4, 0.62), skirt=("coat", "navy"), hem="gold", fur="saffron", cape=("crimson", 11),
       weapon="sword", shield=("round", "royal")),
    _c("corin", "Corin - swordsman", "knight", skin="tan", eyes="darkleather", hair=("corin", "h_black"), torso="darksteel",
       flags=("strap",), strap="darkleather", trim="darksteel", arms=arms("slate", "steel", "leather"), hands="leather",
       legs=legs("charcoal", "steel", "darkleather"), skirt=("tunic", "crimson"), hem="darkleather",
       pauldron=("steel", 3.2), scarf="crimson", cape=("crimson", 13), weapon="longsword"),
    _c("ilsa", "Ilsa - saffron duelist", "lithe", skin="tan", eyes="darkleather", hair=("ilsa", "h_teal"), torso="teal",
       trim="saffron", arms=arms("white", "steel", "leather"), hands="leather",
       legs=legs("navy", "steel", "navy"), skirt=("tunic", "teal"), hem="saffron", cape=("saffron", 18), pauldron=("saffron", 2.3),
       weapon="rapier", earring=True),
    _c("kaida", "Kaida - corsair captain", "lithe", skin="brownskin", eyes="darkleather", hair=("kaida", "h_black"), lips="#C32649", torso="crimson",
       flags=("lapel", "buttons"), trim="gold", arms=arms("crimson", "white", "leather", 0.5, 0.78), hands="leather",
       legs=legs("charcoal", "darkleather", "darkleather", 0.45, 0.6), skirt=("coat", "crimson"), hem="gold", pauldron=("steel", 2.5),
       weapon="cutlass", earring=True, hair_len=10, sash=("saffron", 10)),
    _c("ragnar", "Ragnar - berserker", "berserker", skin="fair", eyes="royal", hair=("ragnar", "h_red"), beard=("braided", "h_auburn"),
       torso="darkleather", trim="sand", arms=[(0.2, "slate"), (0.5, "fair"), (0.82, "darksteel"), (1.0, "fair")], hands="fair",
       legs=legs("moss", "charcoal", "hide"), skirt=("tunic", "darkleather"), hem="sand", fur="cream", fur_size=0.68, belt="sand",
       weapon="battleaxe", wscale=1.12),
    _c("halden", "Halden - old general", "veteran", skin="fair", eyes="slate", hair=("halden", "h_grey"), beard=("walrus", "h_ice"),
       torso="darkleather", flags=("buttons",), trim="brass", arms=arms("leather", "darkleather", "white", 0.55, 0.82),
       hands="white", legs=legs("slate", "charcoal", "charcoal", 0.3, 0.62), skirt=("coat", "darkleather"), sash=("crimson", 9),
       hem="brass", pauldron=("silver", 3.4), pauldron_trim="white", weapon="halberd", tassel=("crimson", 10, 13.0)),
    _c("idris", "Idris - battle monk", "monk", skin="brownskin", eyes="darkleather", hair=("idris", "deepskin"), beard=("goatee", "h_black"),
       torso="white", trim="moss", flags=("lapel",), belt="moss", arms=arms("brownskin", "leather", "brownskin", 0.5, 0.78), hands="brownskin",
       legs=legs("charcoal", "charcoal", "darkleather", 0.4, 0.66), skirt=("coat", "white"), hem="teal", pauldron=("moss", 3.2), pauldron_trim="teal",
       medallion="brass", weapon="qstaff", wwood="sand", sash=("teal", 12)),
    _c("varek", "Varek - spellblade", "knight", skin="tan", eyes="royal", hair=("varek", "h_brown"), beard=("boxed", "h_brown"),
       torso="bluesteel", flags=("plate", "strap"), strap="leather", trim="steel", arms=arms("navy", "bluesteel", "leather"),
       hands="leather", legs=legs("charcoal", "bluesteel", "leather"), skirt=("tunic", "navy"), hem="gold",
       pauldron=("bluesteel", 3.9), weapon="sword", gem="fx_blue", sash=("royal", 11)),
    _c("soraya", "Soraya - arcane sage", "robed", skin="deepskin", eyes="fx_blue", hair=("soraya", "h_white"), headgear=("flower", "gold"),
       torso="plum", lips="#8A2C65", trim="gold", belt="gold", arms=[(0.74, "violet"), (0.84, "gold"), (1.0, "deepskin")], hands="deepskin",
       legs=legs("violet", "violet", "violet"), skirt=("robe", "plum"), hem="gold", mantle="violet", medallion="fx_blue",
       weapon="staff", gem="fx_arcane", hair_len=17, earring=True),
    _c("tamsin", "Tamsin - cleric", "robed", skin="tan", eyes="darkleather", hair=("tamsin", "h_black"), headgear=("band", "sand"),
       torso="cream", trim="gold", belt="sky", arms=[(0.74, "sky"), (0.84, "gold"), (1.0, "tan")], hands="tan",
       legs=legs("white", "white", "leather"), skirt=("robe", "cream"), hem="sky", cape=("sky", 13), mantle="sky", mantle_trim="cream",
       medallion="cross", weapon="crossstaff", wtrim="silver", earring=True),
    _c("wilhelmina", "Wilhelmina - old healer", "elder", skin="fair", eyes="forest", hair=("wilhelmina", "h_white"),
       headgear=("wimple", "cream"), torso="cream", trim="sand", belt="leather", arms=[(0.74, "sand"), (0.84, "moss"), (1.0, "fair")],
       hands="fair", legs=legs("sand", "sand", "darkleather"), skirt=("robe", "cream"), hem="sand", mantle="moss", mantle_trim="forest",
       medallion="leather", weapon="knotstaff", gem="fx_green"),
    _c("nerys", "Nerys - desert scout", "lithe", skin="tan", eyes="fx_blue", hair=("nerys", "h_darkred"), torso="cream", flags=("strap",), strap="leather",
       trim="sand", belt="leather", arms=arms("tan", "leather", "tan", 0.5, 0.8), hands="tan",
       legs=legs("sand", "cream", "leather"), skirt=("coat", "cream"), hem="teal", mantle="teal", scarf="teal", weapon="dagger",
       offhand="dagger", tie="teal", paint="teal"),
    _c("tobias", "Tobias - rogue", "rogue", skin="fair", eyes="darkleather", hair=("tobias", "h_auburn"), torso="charcoal", flags=("strap",), strap="darkleather",
       hood="darkleather",
       trim="sand", belt="leather", arms=arms("slate", "leather", "fair", 0.5, 0.8),
       hands="fair", legs=legs("slate", "charcoal", "darkleather"), skirt=("tunic", "charcoal"), hem="leather",
       cape=("darkleather", 20), weapon="dagger", beard=("scruff", "h_auburn")),
    _c("pip", "Pip - young archer", "youth", skin="fair", eyes="forest", hair=("pip", "h_blond"), torso="moss",
       flags=("strap",), strap="leather", trim="forest", belt="leather", arms=arms("sand", "leather", "fair", 0.5, 0.78), hands="fair",
       legs=legs("slate", "charcoal", "darkleather"), skirt=("tunic", "forest"), hem="moss", scarf="forest", quiver="leather",
       weapon="bow", bow_len=22),
    _c("maren", "Maren - ranger", "ranger", skin="fair", eyes="forest", hair=("maren", "h_auburn"), lips="#CE4546", torso="darkleather",
       trim="brass", belt="sand", flags=("strap",), strap="forest", arms=arms("sand", "leather", "fair", 0.55, 0.8), hands="leather",
       legs=legs("slate", "charcoal", "hide"), skirt=("tunic", "darkleather"), hem="sand", cape=("forest", 15), mantle="forest",
       medallion="brass", quiver="darkleather", hood="forest", weapon="bow", bow_len=25, wwood="sand"),
    _c("ysolde", "Ysolde - frost archer", "ranger", skin="fair", eyes="royal", hair=("ysolde", "h_white"), lips="#A95C69", torso="steel",
       flags=("plate",), trim="white", belt="navy", arms=arms("royal", "steel", "slate", 0.45, 0.8), hands="navy",
       legs=legs("bluesteel", "steel", "navy"), skirt=("tunic", "royal"), hem="white", fur="white", cape=("royal", 14), quiver="navy",
       weapon="bow", bow_len=27, wwood="sky"),
]
bt_figures.apply(CAST)             # each character's own build
BY_KEY = {s["key"]: s for s in CAST}
LORDS = ("leif",)                 # lords wear a cape that takes its own shape in each kind of movement
