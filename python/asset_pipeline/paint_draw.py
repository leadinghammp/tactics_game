"""Draw painted 64x64 master candidates with RD Flow 64 (pipeline wording), kept inside this project."""
import sys
from pathlib import Path

PROJECTS = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECTS / "pixel_art_analysis" / "pipeline"))
import character as ch

OUT = Path(__file__).resolve().parents[1] / "graphics" / "new_character" / "paint_proto"
LOOKS = {"ilsa": (
    "A slim young woman duelist with fair skin, green eyes and pale teal hair tied in a long high ponytail with a "
    "gold tie. She wears a fitted jade green tunic with gold trim, gold buttons and a gold buckled belt, one gold "
    "shoulder guard, dark sleeves with gold cuffs, a short saffron yellow cape, bright blue trousers and brown "
    "leather boots.")}

LOOKS["ilsa_tall"] = (
    "A tall slender adult woman duelist with realistic adult body proportions: a small head, about one sixth of "
    "her height, a narrow waist and very long slim legs that make up half of her height. She has fair skin, green "
    "eyes and pale teal hair tied in a high ponytail with a gold tie. She wears a short fitted jade green tunic "
    "with gold trim and a gold buckled belt, one gold shoulder guard, dark sleeves with gold cuffs, a short "
    "saffron yellow cape, long bright blue trousers and brown knee high leather boots.")

# the rest of the cast: looks from cast2/roster.py, in words. Weapons and shields are drawn by the rig, not here.
def _look(who, build, rest, he="He", his="his"):
    return (f"{who} with realistic adult body proportions: a small head, about one sixth of {his} height, {build} and "
            f"long legs that make up half of {his} height. {rest}")


def _woman(who, build, rest):
    return _look(who, build, rest, "She", "her")


LOOKS.update(
    brisa=_woman("A tall athletic adult woman knight", "a firm waist",
        "She has fair skin, grey eyes and copper red hair cut in a chin length bob. She wears a crimson tunic with a "
        "steel blue breastplate, a brown belt, one steel shoulder guard, gold sleeves with steel bracers, dark grey "
        "trousers and steel greaves over brown boots."),
    darius=_look("A very big broad shouldered adult man, a great knight,", "a thick waist, wide heavy shoulders",
        "He has deep brown skin, cropped black hair, stubble, a scar and a square jaw. He wears heavy dark steel plate "
        "armour with a royal blue chest sash and gold trim, big royal blue shoulder guards, a long royal blue cape "
        "and dark steel greaves."),
    leif=_look("A slim young man, a prince,", "a narrow waist",
        "He has fair skin, green eyes and short brown hair. He wears a long navy blue coat with gold trim and gold "
        "buttons, a white fur collar, royal blue sleeves with gold cuffs, a short crimson cape, black trousers and "
        "brown knee high boots."),
    corin=_look("A tall strong adult man, a swordsman,", "broad shoulders, a lean waist",
        "He has tan skin, a square jaw, heavy brows and black hair tied in a low ponytail. He wears a dark grey "
        "tunic with a brown chest strap, a crimson scarf, a crimson cape, one steel shoulder guard, grey sleeves with "
        "steel bracers, a crimson waist cloth, dark trousers and steel greaves."),
    kaida=_woman("A slim curvy adult woman corsair captain", "a narrow waist, rounded hips",
        "She has deep brown skin, red lips, gold earrings and very long wavy black hair down to her waist. She wears "
        "a long open crimson captain's coat with gold trim, a wide gold sash, one steel shoulder guard, orange red "
        "sleeves, dark trousers and tall dark brown boots."),
    ragnar=_look("A huge muscular adult man, a berserker,", "massive shoulders, thick bare arms, a solid waist",
        "He has fair skin, wild shaggy copper red hair and a long braided auburn beard. He wears a dark brown leather "
        "vest with gold trim, a black fur collar, a gold belt, bare arms with steel arm guards, dark green trousers "
        "and heavy brown boots."),
    halden=_look("A sturdy old man, a veteran general,", "a solid waist, square shoulders",
        "He has fair skin, short cropped grey hair and a big grey walrus moustache. He wears a long dark brown "
        "officer's coat with brass trim and brass buttons, a crimson waist sash, one big steel shoulder guard, brown "
        "sleeves, grey trousers and dark boots."),
    idris=_look("A tall powerful adult man, a battle monk,", "broad shoulders, a firm waist",
        "He has deep brown skin, a shaved head and a short black goatee. He wears a long sleeveless black robe coat "
        "with jade green lapels and teal hem, a brass medallion, a wide teal sash, one jade shoulder guard, bare arms "
        "with brown wrist wraps, dark grey trousers and dark brown boots."),
    varek=_look("A tall adult man, a spellblade,", "broad shoulders, a lean waist",
        "He has tan skin, short brown hair, a short boxed brown beard and a square jaw. He wears a dark slate tunic "
        "with gold seams, a royal blue waist sash, a large dark steel shoulder guard, navy blue sleeves with dark "
        "bracers, a navy waist skirt, dark trousers and brown boots."),
    soraya=_woman("A tall elegant adult woman sage", "a narrow waist, rounded hips",
        "She has dark brown skin, blue eyes, plum lips, gold earrings, a gold flower in her hair and very long "
        "straight black hair down to her waist. She wears a long flowing plum purple robe to the ankles with gold "
        "trim, a gold belt, a dark purple shoulder mantle and wide dark purple sleeves."),
    tamsin=_woman("A small slim young woman cleric", "a narrow waist",
        "She has tan skin, brown eyes, black hair tied in a round bun and a thin gold headband. She wears a long "
        "black robe to the ankles with bright blue trim and a blue belt, a black shoulder mantle, wide blue sleeves "
        "with gold cuffs and a short blue cape."),
    wilhelmina=_woman("A short old woman healer, slightly stooped,", "a soft waist",
        "She has fair wrinkled skin, a black hood over short grey hair, and kind eyes. She wears a long black robe to "
        "the ankles with gold trim, a brown belt, a jade green shoulder mantle and wide yellow sleeves."),
    nerys=_woman("A small wiry young woman desert scout", "a narrow waist",
        "She has tan skin, blue eyes, teal face paint and plum purple hair in a long braid down her back. She wears a "
        "black wrap coat with a teal hem, a teal scarf, a teal shoulder mantle, a brown chest strap, bare arms with "
        "brown wrist wraps, gold yellow trousers and brown boots."),
    tobias=_look("A tall lean adult man, a rogue,", "a narrow waist, long arms",
        "He has fair skin, messy auburn hair, a scar and a dark brown hood. He wears a charcoal grey leather tunic with "
        "a chest strap, grey sleeves with brown bracers, a long dark brown cloak, grey trousers and dark boots."),
    pip=("A short slight boy archer, about fourteen years old, with a small head and long thin legs. He has fair skin, "
         "green eyes and messy blond hair. He wears a jade green jerkin with a brown chest strap, a dark green scarf, "
         "gold yellow sleeves with brown wrist guards, a dark green short skirt, grey trousers, dark brown boots and a "
         "brown arrow quiver on his back."),
    maren=_woman("A tall slim adult woman ranger", "a narrow waist, rounded hips",
        "She has fair skin, green eyes, red lips and long auburn hair falling from under a forest green hood. She wears "
        "a dark brown leather tunic with gold trim, a forest green cape, gold yellow sleeves with brown bracers, grey "
        "trousers, brown knee high boots and a brown arrow quiver on her back."),
    ysolde=_woman("A tall slender adult woman frost archer", "a narrow waist",
        "She has pale skin, blue eyes, plum lips and very long straight black hair. She wears a slate blue fitted "
        "tunic with black trim, a black fur collar, a royal blue cape, dark sleeves with slate bracers, a royal blue "
        "waist skirt, royal blue trousers, navy boots and a navy arrow quiver on her back."),
)

if __name__ == "__main__":
    ch.CHARACTERS = OUT
    args = sys.argv[1:]
    count = int(args.pop(0)) if args and args[0].isdigit() else 12
    for key in args:
        print(key, ch.draw_candidates(key, LOOKS[key], "none", count=count, seed=1), flush=True)
