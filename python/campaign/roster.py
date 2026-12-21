"""
The campaign roster: 60 recruitable characters, 7 of them lords (one per house).

Replaces character_roster.py for the belief-driven campaign (that module's 21 characters are not the basis, per
GAME_DESIGN_DECISIONS.md). The 18 characters who already have portraits and battle sprites
(graphics/new_character/final6, asset_pipeline/cast2/roster.py) are all here; `portrait` names their art key.

Belief: each character sits in one of the 8 sectors (atlas.SECTOR_NAMES) with a conviction 0-1 (how much of the
weight is in that direction rather than spread evenly) and a stubbornness 0-1 (yield = 1 - stubbornness).

Joining: `joins` lists every chance a character has to join, as (chapter, routes, how, need):
    routes  route keys of that chapter's variants (None = any route)
    how     start      with the army from chapter 1
            variant    joins after winning that chapter on one of those routes
            talk       a lord or someone who knows them talks to them in battle (in-battle decision)
            cutscene   joins in the chapter's closing scene if the army's belief is close enough to theirs
            missive    joins by letter from their allied house (house stance must be allied)
            capture    the objective's captured boss: joins if taken alive
            crossroads joins when the named crossroads option is chosen (need = option id)
    need    extra requirement: "npcs" (the variant's NPCs all lived), an option id, or ""
The first chance that succeeds wins; a character who died, defected for good or already joined is skipped.
Lords never join in Act 3 (chapter 20+); `check_roster()` enforces it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from campaign import atlas

LORD_WEIGHT = 1.1
CUTSCENE_RANGE = 2          # sectors between the army and the character for a cutscene join


@dataclass(frozen=True)
class Character:
    key: str
    name: str
    cls: str                       # campaign.classes.PLAYER key
    sector: int
    conviction: float
    stubborn: float
    joins: tuple
    bio: str
    house: str = ""
    lord: bool = False
    mounted: bool = False
    portrait: str = ""             # art key in graphics/new_character (cast2 / final6), "" = none yet
    tweak: tuple = ()              # ((stat, +n), ...) on top of the class template

    @property
    def weight(self) -> float:
        return LORD_WEIGHT if self.lord else 1.0

    def belief(self) -> list:
        """Quadrant weights q0..q3 summing to 1."""
        a = math.radians(45 * self.sector)
        w = [max(0.0, math.cos(math.radians(45 + 90 * i) - a)) for i in range(4)]
        s = sum(w)
        w = [v / s for v in w]
        c = self.conviction
        return [(1 - c) * 0.25 + c * v for v in w]


def C(key, name, cls, sector, conv, stub, joins, bio, **kw):
    return Character(key, name, cls, sector, conv, stub, tuple(joins), bio, **kw)


START = [(1, None, "start", "")]

CHARACTERS = [
    # ── the eastern muster at Ashford ───────────────────────────────────────
    C("leif", "Leif", "cavalier", 2, 0.65, 0.3, START,
      "Second son of the crown, sent to the Ashford muster to be seen there; he has never been told what the "
      "crown would do with him if his brother lived.", house="arden", lord=True, mounted=True, portrait="m_leif"),
    C("brisa", "Brisa", "templar", 1, 0.6, 0.45, START,
      "Heir of the Ashford march. Her house wants the east burned for what was done to the mill town; she "
      "wants the mill rebuilt and the men who burned it in front of a court.", house="ashford", lord=True,
      portrait="f_brisa"),
    C("halden", "Halden", "templar", 3, 0.8, 0.65, START,
      "Commanded the Ashford muster for eleven winters and lost it in one night. Keeps the muster roll in his "
      "coat and reads names off it when he can't sleep.", portrait="m_halden", tweak=(("defence", 2),)),
    C("corin", "Corin", "cavalier", 4, 0.5, 0.35, START,
      "Swordsman of the muster's picket. He was on the north bridge when it fell and hasn't said what he saw.",
      portrait="m_corin"),
    C("pip", "Pip", "yeoman", 7, 0.4, 0.1, START,
      "Fourteen and lying about it. Ran messages between the mill and the muster with a borrowed bow.",
      portrait="m_pip"),
    C("tamsin", "Tamsin", "chaplain", 0, 0.6, 0.3, START,
      "Muster chaplain who buries Imperium dead in the same row as the kingdom's, and has been told off for it.",
      portrait="f_tamsin"),
    C("tobias", "Tobias", "footpad", 5, 0.5, 0.25, START,
      "Took the king's shilling to get out of an Ashford cell. Knows every flax-drying loft in the march.",
      portrait="m_tobias"),

    # ── Act 1 ───────────────────────────────────────────────────────────────
    C("wilhelmina", "Wilhelmina", "savant", 7, 0.7, 0.5, [(2, None, "crossroads", "c1_carry")],
      "Ferry-town healer who refuses to leave anyone on the landing. Comes along only if the wounded do.",
      portrait="f_wilhelmina"),
    C("folkert", "Folkert Haye", "footpad", 1, 0.4, 0.2, [(3, (0,), "variant", "")],
      "The toll-keeper's nephew. Kept the tollhouse ledger and knows which drover sold the road."),
    C("imke", "Imke Doornbos", "man_at_arms", 5, 0.55, 0.3, [(3, (2,), "variant", "")],
      "Works the Thornmere cider press with her brothers; came up out of the cellar with the press beam."),
    C("anje", "Anje Tjallings", "chaplain", 7, 0.5, 0.2, [(3, (3,), "variant", "npcs")],
      "Kept the press-house families quiet in the cellar for two days by singing harvest rounds."),
    C("evdokia", "Evdokia Lascar", "savant", 0, 0.7, 0.4, [(4, (3,), "variant", "npcs")],
      "Imperium field surgeon left behind with her wounded at the Lisk. Will mend anyone who lies down."),
    C("ragnar", "Ragnar", "man_at_arms", 4, 0.75, 0.55, [(4, (1,), "talk", ""), (7, (1,), "variant", "")],
      "Ex-Unpaid. Left the hill camps when they started taking from farms, and holds it against both sides.",
      portrait="m_ragnar"),
    C("ilse", "Ilse Morvane", "artificer", 1, 0.6, 0.4, [(5, (0,), "variant", "")],
      "Sapper-major of the Ninth Span. Her orders were to drop the Trestle; she held the charges until the "
      "army crossed and will be hanged for it if the Imperium finds her."),
    C("dovid", "Dovid Kessel", "savant", 7, 0.55, 0.3, [(5, (3,), "variant", "npcs")],
      "The Span's spring-reader: times every bridge drop to the river's rise. Stopped the clock for the carts."),
    C("odile", "Odile Brannock", "man_at_arms", 5, 0.7, 0.6, [(4, (2,), "variant", ""), (19, (2,), "variant", "")],
      "Captain of the Unpaid. Twenty years in the crown's pay, discharged with a chit for land that was "
      "already sold."),
    C("ysmay", "Ysmay Pellegrin", "yeoman", 6, 0.55, 0.3, [(4, (2,), "talk", ""), (15, (2, 3), "variant", "")],
      "Her family's hill farm is the Unpaid's granary. She keeps the tally of what was taken and from whom."),
    C("aurel", "Aurel Voss", "cavalier", 2, 0.5, 0.25, [(6, (0,), "variant", "")],
      "Dame Perpetua's nephew and the household's best rider. Thinks his aunt's chair is not worth a war.",
      mounted=True),
    C("bence", "Bence Farkas", "cavalier", 3, 0.55, 0.3, [(7, (1,), "variant", "")],
      "Crown levy rider who saw the beacon go up from Corvel and rode toward it.", mounted=True),
    C("iolo", "Iolo Brychan", "man_at_arms", 4, 0.5, 0.3, [(7, (2,), "variant", "")],
      "Charcoal burner. Fights with a clamp shovel until someone hands him an axe."),
    C("maren", "Maren", "yeoman", 7, 0.6, 0.3, [(7, (3,), "variant", "npcs")],
      "Ranger of the Darkwood edge who led the burners' families out by tracks only she uses.",
      portrait="f_maren"),
    C("ramonet", "Ramonet Ferrand", "yeoman", 3, 0.5, 0.35, [(8, (1,), "variant", "")],
      "Thornwick granary watchman who counts sacks for the crown and has never been paid for it."),
    C("soraya", "Soraya", "thaumaturge", 0, 0.65, 0.35,
      [(8, (0, 3), "cutscene", ""), (12, (0, 3), "cutscene", ""), (17, None, "missive", "")],
      "Sage of House Ivel's college at Silvermarch, at the locks to study the Brenne's flood gauges when the "
      "war arrived.", house="ivel", lord=True, portrait="f_soraya"),
    C("ilsa", "Ilsa", "cavalier", 7, 0.6, 0.35,
      [(8, (1, 2), "talk", ""), (18, (2, 3), "cutscene", ""), (16, None, "missive", "")],
      "Duelist of House Quenby, Thornwick's orchard house. Came to see who was taking the granary and stayed "
      "to argue with them.", house="quenby", lord=True, portrait="ilsa"),

    # ── Act 2 ───────────────────────────────────────────────────────────────
    C("radko", "Radko Stanek", "artificer", 2, 0.5, 0.4, [(9, (0,), "variant", "npcs")],
      "Quarry foreman at Hob's Cut. Measures everything twice, including people."),
    C("goda", "Goda Wenlock", "man_at_arms", 6, 0.6, 0.4, [(9, (2, 3), "variant", "")],
      "Turf-cutter at Low Sallow. Her spade is longer than most spears and she uses it like one."),
    C("idris", "Idris", "savant", 6, 0.7, 0.5, [(9, (3,), "variant", ""), (12, (3,), "variant", "")],
      "Wandering monk who sleeps in the cutters' longhouse each winter and fights to keep it standing.",
      portrait="m_idris"),
    C("varek", "Varek", "thaumaturge", 6, 0.6, 0.4,
      [(9, (2, 3), "talk", ""), (11, (2, 3), "cutscene", ""), (16, (2, 3), "cutscene", ""),
       (13, None, "missive", "")],
      "Spellblade of House Merrin, lords of the fen. His family would let the Imperium have the coast if it "
      "kept the fen; he would not.", house="merrin", lord=True, portrait="m_varek"),
    C("ysolde", "Ysolde", "yeoman", 3, 0.55, 0.4, [(10, (0,), "variant", "")],
      "Mountain archer of Greystone's outer patrols, found snowed in at the Ketter saddle.",
      portrait="f_ysolde", tweak=(("skill", 1),)),
    C("milica", "Milica Ostoja", "yeoman", 6, 0.5, 0.2, [(10, (3,), "variant", "npcs")],
      "Shepherd who wintered the bothy's flock alone and shoots wolves with a short bow."),
    C("nerys", "Nerys", "footpad", 5, 0.5, 0.25, [(10, (1,), "variant", "")],
      "Free Cities scout shipwrecked at Gull Strand while running grain bills south.", portrait="f_nerys"),
    C("pau", "Pau Ferrer", "footpad", 4, 0.55, 0.3, [(10, (2,), "variant", "")],
      "Wrecker of Gull Strand. Lights the false lamps and will tell you so."),
    C("osric", "Brother Osric", "chaplain", 2, 0.6, 0.5, [(11, (0,), "variant", "")],
      "Keeper of the Oddley tithe barn's accounts; reads the crown's ledger aloud to anyone who stands still."),
    C("wynn", "Wynn Merrin", "artificer", 5, 0.5, 0.35, [(11, (3,), "variant", "npcs")],
      "The Reach's smith. A Merrin by a cousin's marriage, which matters to everyone but her."),
    C("gwenllian", "Gwenllian", "thaumaturge", 7, 0.6, 0.3, [(12, (0, 3), "variant", "npcs")],
      "Shrine-keeper at the Hanging Shrine who reads ex-voto rags as letters from the dead."),
    C("zdeno", "Zdeno Hrabal", "man_at_arms", 3, 0.55, 0.45, [(12, (1,), "variant", "")],
      "Kiln-yard foreman at Scour Head who reported the kiln-masters and was not believed."),
    C("jory", "Jory Teague", "chaplain", 7, 0.6, 0.35, [(13, (0, 3), "variant", "")],
      "Doorward acolyte; has not been given a door yet and is ashamed of it."),
    C("ludmila", "Ludmila Orlak", "templar", 7, 0.75, 0.6,
      [(14, (1,), "capture", ""), (14, (0, 2, 3), "cutscene", "")],
      "Warden of Greystone's hundred doors for the Doorward Knights. Sworn to a threshold, not a king.",
      tweak=(("defence", 2), ("resistance", 2))),
    C("darius", "Darius", "cavalier", 2, 0.65, 0.5,
      [(14, None, "cutscene", ""), (13, (0, 2), "talk", ""), (18, None, "missive", "")],
      "Great knight of House Corve, Greystone's warden family. His house wants the Imperium driven back over "
      "the Spine and made to pay for every step.", house="corve", lord=True, portrait="m_darius",
      tweak=(("defence", 2),)),
    C("joan", "Joan Mestre", "yeoman", 1, 0.5, 0.3, [(16, (0,), "variant", "")],
      "Harbour pilot of Brighthaven who knows which quay the Imperium agents rent."),
    C("alfric", "Alfric Coldharbour", "footpad", 5, 0.55, 0.3, [(16, (3,), "variant", "")],
      "Eel-man of the reedbeds; his boats came for the drowned tower."),
    C("kaida", "Kaida", "cavalier", 6, 0.6, 0.4,
      [(10, (1, 2), "talk", ""), (16, (0, 1), "cutscene", ""), (17, None, "missive", "")],
      "Captain of House Meridan's Brighthaven ships. Owes the wreckers of Gull Strand a debt she pays in "
      "grain.", house="meridan", lord=True, portrait="f_kaida"),
    C("emeric", "Emeric Lauzon", "cavalier", 3, 0.6, 0.55, [(17, (1,), "capture", "")],
      "Held Chairs lord. Lost his seat to a crown audit, kept his deer park and its pale.", mounted=True),
    C("lorinc", "Lorinc Gaal", "savant", 1, 0.55, 0.45, [(19, (0,), "variant", "")],
      "Fair-court judge at Hatchmoor; settles disputes over beasts and has started hearing ones over land."),

    # ── Act 3 ───────────────────────────────────────────────────────────────
    C("nikifor", "Nikifor Doukas", "templar", 0, 0.55, 0.45, [(20, (0,), "variant", "")],
      "Colonel of the Imperium rear guard at Ashen Ford. Surrendered his sword and asked to keep the scabbard."),
    C("ildi", "Ildi Farkas", "cavalier", 2, 0.55, 0.4, [(20, (2,), "variant", "")],
      "Captain of the re-formed levies at Wend; Bence's sister, which neither of them mentions.", mounted=True),
    C("hild", "Hild Ashby", "yeoman", 4, 0.7, 0.4, [(20, (5,), "variant", "")],
      "One of eleven left at Rush Green. Shot the detachment's horses first."),
    C("anthimos", "Anthimos", "thaumaturge", 7, 0.6, 0.35, [(20, (7,), "variant", "npcs")],
      "Imperium deserter at the Sallow refuge who teaches the refugee children to read Imperium letters."),
    C("peyrona", "Sister Peyrona", "chaplain", 7, 0.7, 0.5, [(21, (7, 0), "variant", "npcs")],
      "Keeps the hospice of the Open Door, and has kept it open through two sieges."),
    C("bozhena", "Bozhena Kral", "artificer", 2, 0.5, 0.4, [(22, (2,), "variant", "")],
      "Royal armourer. Knows the armoury's keys and which ones the regent had copied."),
    C("zoe", "Zoe Akritas", "yeoman", 0, 0.5, 0.3, [(26, (0,), "variant", "npcs")],
      "Imperium deserter from sanctuary at St Avel's; gave the Naming Office her name and her unit's."),
    C("wenceslas", "Wenceslas Ibarra", "savant", 0, 0.75, 0.55, [(24, (0, 6, 7), "variant", "")],
      "Registrar of the Naming Office. Writes the dead of both armies into one book, in the order they fell."),
    C("amadea", "Amadea Soto", "thaumaturge", 6, 0.6, 0.4, [(24, (7,), "variant", "npcs"), (27, (0,), "variant", "npcs")],
      "Name-Reader of the Naming Office; reads the register aloud on the cathedral steps every seventh day."),

    # ── house successors who can stand in the army (missive) ───────────────
    C("aurelie", "Aurelie of Arden", "thaumaturge", 1, 0.5, 0.3, [(11, None, "missive", "")],
      "Leif's half-sister. Next in line after him; would rather not be.", house="arden"),
    C("tjalda", "Tjalda Ashford", "yeoman", 4, 0.6, 0.4, [(9, None, "missive", "")],
      "Brisa's younger sister, who agrees with their uncle about the east.", house="ashford"),
    C("radmila", "Radmila Corve", "templar", 3, 0.6, 0.5, [(15, None, "missive", "")],
      "Darius's sister and Greystone's quartermaster.", house="corve"),
    C("rosalia", "Rosalia Meridan", "footpad", 6, 0.5, 0.3, [(17, None, "missive", "")],
      "Kaida's cousin, purser of the Meridan ships.", house="meridan"),
    C("bertrande", "Bertrande Quenby", "chaplain", 7, 0.55, 0.3, [(18, None, "missive", "")],
      "Ilsa's aunt, who runs the Quenby cider house and its almshouse.", house="quenby"),
    C("darab", "Darab Ivel", "savant", 0, 0.5, 0.4, [(17, None, "missive", "")],
      "Soraya's brother, a surveyor of rivers.", house="ivel"),
    C("edith", "Edith Merrin", "footpad", 5, 0.6, 0.45, [(13, None, "missive", "")],
      "Varek's cousin; poled every channel in the fen before she could walk.", house="merrin"),
]

BY_KEY = {c.key: c for c in CHARACTERS}
LORDS = [c for c in CHARACTERS if c.lord]


def join_level(chapter: int) -> int:
    """Level a character joins at: roughly the army's expected level, one behind."""
    return max(1, int(round(0.8 * chapter)))


def chances_in(chapter: int) -> list:
    """(character, routes, how, need) for every join chance in this chapter."""
    out = []
    for c in CHARACTERS:
        for ch, routes, how, need in c.joins:
            if ch == chapter:
                out.append((c, routes, how, need))
    return out


def check_roster() -> list:
    from campaign import classes
    errs = []
    if not 55 <= len(CHARACTERS) <= 65:
        errs.append(f"{len(CHARACTERS)} characters (design: about 60)")
    if len(BY_KEY) != len(CHARACTERS):
        errs.append("duplicate keys")
    if len(LORDS) != 7 or len({c.house for c in LORDS}) != 7:
        errs.append("need 7 lords in 7 houses")
    for c in CHARACTERS:
        if c.cls not in classes.PLAYER:
            errs.append(f"{c.key}: class {c.cls}")
        if not 0 <= c.sector < 8:
            errs.append(f"{c.key}: sector")
        for ch, routes, how, need in c.joins:
            if how not in ("start", "variant", "talk", "cutscene", "missive", "capture", "crossroads"):
                errs.append(f"{c.key}: join kind {how}")
            if c.lord and ch >= 20:
                errs.append(f"{c.key}: lords never join in Act 3")
            if routes is not None:
                chap = atlas.chapter(ch)
                for r in routes:
                    if r not in chap.variants:
                        errs.append(f"{c.key}: ch{ch} has no route {r}")
            if how == "capture":
                v = atlas.chapter(ch).variants[routes[0]]
                if v.objective != "capture":
                    errs.append(f"{c.key}: ch{ch} r{routes[0]} is not a capture")
            if need == "npcs" and routes:
                if not all(atlas.chapter(ch).variants[r].npcs for r in routes):
                    errs.append(f"{c.key}: ch{ch} needs npcs but a variant has none")
    starters = [c for c in CHARACTERS if any(j[2] == "start" for j in c.joins)]
    if not any(c.lord for c in starters):
        errs.append("no lord starts with the army")
    return errs


if __name__ == "__main__":
    e = check_roster()
    print("\n".join(e) if e else f"roster ok: {len(CHARACTERS)} characters, {len(LORDS)} lords")
    from collections import Counter
    print("by sector:", sorted(Counter(c.sector for c in CHARACTERS).items()))
    print("by class:", sorted(Counter(c.cls for c in CHARACTERS).items()))
