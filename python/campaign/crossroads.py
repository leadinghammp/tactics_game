"""
The 15 army-wide crossroads (4 / 6 / 5 per act), written per GAME_DESIGN_DECISIONS.md section 5:
each names 2-5 characters or houses it is about and the axis it is on; every option also moves a faction.

An option's push goes through belief_drift.authored_scope + apply_decision, so in Acts 1-2 a push that would
leave fewer than 4 endings reachable is shrunk until it doesn't. Shifts: 0.05-0.25 in Acts 1-2, 0.10-0.20 in
Act 3. Characters named here who are not in the army are skipped by the scope.

`lines` are spoken by the first named character who is present; with nobody present the scene runs on the
prompt alone.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Option:
    id: str
    label: str
    direction: str                   # mercy | vengeance | duty | devotion
    shift: float
    factions: tuple = ()             # ((faction, strength delta, stance steps toward allied), ...)
    line: tuple = ()                 # (speaker key, text): said after choosing


@dataclass(frozen=True)
class Crossroads:
    id: str
    after: int                       # chapter number
    title: str
    prompt: str
    named: tuple                     # character keys or "house:<key>"
    options: tuple
    voices: tuple = ()               # ((speaker key, text), ...) before the choice


O = Option
X = Crossroads

CROSSROADS = [
    # ── Act 1 ──
    X("c1_wounded", 2, "The Last Crossing",
      "The ferry can take one more load before Hesk cuts the rope. Eleven wounded can't walk. The muster's "
      "powder and the pay chest are on the landing too.",
      ("wilhelmina", "halden", "tamsin", "brisa"),
      (O("c1_carry", "Take the wounded. Leave the powder and the chest.", "devotion", 0.20,
         (("crown", -5, 0), ("villagers", 5, 1)), ("wilhelmina", "Then I'm coming too. Someone has to change "
                                                   "the dressings on the far side.")),
       O("c1_orders", "Take the powder and the chest. The wounded walk or wait.", "duty", 0.20,
         (("crown", 10, 1),), ("halden", "The roll says powder first. I wrote the roll."))),
      (("halden", "A muster without powder is a crowd."), ("tamsin", "A muster that leaves its own is worse."))),
    X("c2_ledger", 4, "The Toll Ledger",
      "Folkert's ledger names the drovers who sold the muster road to the Imperium for grazing rights. Three of "
      "them are in the column behind you, with their families.",
      ("folkert", "corin", "tobias", "ragnar", "odile"),
      (O("c2_spare", "Burn the page. They sold a road, not a town.", "mercy", 0.15,
         (("imperium", 0, 0), ("villagers", 5, 1))),
       O("c2_hang", "Read the names out. The column decides.", "vengeance", 0.15,
         (("imperium", -5, 0), ("villagers", -5, -1)), ("corin", "Nobody asked the north bridge to decide."))),
      (("folkert", "My uncle kept it so somebody would read it one day."),)),
    X("c3_hostages", 6, "Dame Voss's Price",
      "Dame Perpetua Voss will hold the water-meadows for you if the crown writes her chair back into the "
      "rolls, sealed by a lord of the army, today.",
      ("leif", "brisa", "aurel", "house:arden"),
      (O("c3_seal", "Seal it. The crown pays its debts.", "duty", 0.20,
         (("held_chairs", 10, 1),), ("leif", "My brother would have sealed it faster.")),
       O("c3_refuse", "No seal. The meadows' farmers keep the meadows.", "devotion", 0.20,
         (("held_chairs", 0, -1), ("villagers", 5, 1)), ("brisa", "Her chair can wait in the rain like "
                                                          "everyone else's.")))),
    X("c4_winter", 8, "Where to Winter",
      "The rivers are behind you and the passes are closing. The army can winter in Greystone under the "
      "Wardens' rule, or spread through the fen villages and live as they do.",
      ("halden", "pip", "house:corve", "house:merrin"),
      (O("c4_greystone", "Greystone. Walls, drill, and the Wardens' rules.", "duty", 0.15,
         (("doorward", 5, 1),)),
       O("c4_fen", "The fen villages. Eat what they eat.", "devotion", 0.15,
         (("villagers", 5, 1), ("imperium", 5, 0)), ("pip", "They've got eels. I've never had eels.")))),
    # ── Act 2 ──
    X("c5_grain", 10, "The Grain Ship",
      "The grain from the stranded ship would feed the army to spring, or the fen villages that are already "
      "eating seed corn.",
      ("kaida", "nerys", "pau", "goda", "radko"),
      (O("c5_army", "The army eats. Soldiers who starve can't save anyone.", "duty", 0.15,
         (("free_cities", -5, 0),)),
       O("c5_villages", "The villages eat. The army forages.", "devotion", 0.20,
         (("villagers", 10, 1), ("free_cities", 5, 1)), ("goda", "They'll remember who carried it."))),
      (("kaida", "Half of it is mine by salvage law, and I didn't come north for salvage."),)),
    X("c6_doors", 12, "The Doorward's Terms",
      "The Doorward Knights will open Greystone to anyone who swears to harm no one inside its doors, prisoners "
      "included. There are forty Imperium prisoners in the lime-kiln cells.",
      ("ludmila", "jory", "darius", "zdeno", "evdokia"),
      (O("c6_swear", "Swear. The prisoners come in with us.", "mercy", 0.20,
         (("doorward", 10, 1), ("imperium", 0, 1))),
       O("c6_leave", "Leave the prisoners at the kilns under guard.", "vengeance", 0.2,
         (("doorward", -5, -1),), ("zdeno", "The kiln-masters left people in there before. Ask me how it "
                                           "ended.")))),
    X("c7_warden", 14, "The Warden's Keys",
      "Greystone's keys are in the army's hands. The crown's writ says the keep goes to House Corve. The "
      "people sheltering in the keep want it to stay open to anyone fleeing the Spine.",
      ("darius", "ludmila", "house:corve", "radmila"),
      (O("c7_corve", "Give the keys to House Corve, as the writ says.", "duty", 0.20,
         (("doorward", -5, -1), ("crown", 5, 1))),
       O("c7_open", "The keys stay with the Wardens. The doors stay open.", "devotion", 0.20,
         (("doorward", 10, 1),), ("ludmila", "A door is not a deed. Thank you for knowing that.")))),
    X("c8_shoulder", 15, "The Column's Stragglers",
      "Two hundred Imperium stragglers from the broken column are stuck on the wrong side of the gorge, "
      "without food. The Unpaid want them left there.",
      ("odile", "ysmay", "ragnar", "tamsin", "evdokia"),
      (O("c8_feed", "Send food over the gorge and let them walk home.", "mercy", 0.20,
         (("imperium", 5, 0), ("unpaid", -5, -1))),
       O("c8_leave", "Leave them. They came over the Spine to take.", "vengeance", 0.20,
         (("imperium", -10, 0), ("unpaid", 5, 1)), ("odile", "Twenty years they had our pay. Let them "
                                                     "miss a meal.")))),
    X("c9_lauzon", 17, "Lauzon's Deer Park",
      "The Held Chairs offer to buy the army's spring with deer from their parks and horses from their stables, "
      "for one promise: when the crown returns, the chairs return with it.",
      ("emeric", "aurel", "leif", "kaida"),
      (O("c9_promise", "Promise. A crown needs its chairs.", "duty", 0.15,
         (("held_chairs", 10, 1), ("unpaid", -5, -1))),
       O("c9_refuse", "Refuse. Their chairs are why the hills are full of veterans.", "devotion", 0.20,
         (("held_chairs", -5, -1), ("unpaid", 10, 1))))),
    X("c10_return", 19, "Over the Rivers",
      "Spring. The army can cross back to the rivers by the fair roads with the Free Cities' carts, or by the "
      "border hills where the Unpaid are owed a debt the crown will never pay.",
      ("odile", "lorinc", "halden", "house:meridan", "house:ashford"),
      (O("c10_fair", "The fair roads, under the crown's peace.", "mercy", 0.15,
         (("free_cities", 5, 1),)),
       O("c10_hills", "The hills. Settle the Unpaid's account on the way.", "vengeance", 0.15,
         (("unpaid", 5, 1), ("held_chairs", -5, -1))))),
    # ── Act 3 ──
    X("c11_surrender", 20, "Terms for the Rear Guard",
      "The Imperium's rear guard has been surrendering by companies. The crown's captains want them in "
      "chains for the tribunal; the Naming Office wants their names and then their backs, walking east.",
      ("nikifor", "halden", "wenceslas", "brisa", "hild"),
      (O("c11_names", "Take their names and send them home.", "mercy", 0.20,
         (("imperium", -10, 1), ("naming_office", 10, 1))),
       O("c11_chains", "Chains. They answer to the tribunal.", "vengeance", 0.2,
         (("imperium", -5, -1), ("crown", 5, 1))))),
    X("c12_walls", 22, "Who Opens Silvermarch",
      "Silvermarch's walls can be opened from inside: by the crown's officers in the armoury, or by the "
      "tanners and the alms quarter, who want something for it.",
      ("leif", "bozhena", "ildi", "peyrona", "house:arden"),
      (O("c12_crown", "The crown's officers open the gates.", "duty", 0.15, (("crown", 10, 1),)),
       O("c12_people", "The quarters open it, and get their council.", "devotion", 0.20,
         (("villagers", 10, 1), ("crown", -5, -1))))),
    X("c13_rivers", 23, "The Bridge Garrisons",
      "The bridge garrisons that yielded at the confluence are kneeling on the water-gate steps. The crowd on "
      "the walls is shouting for them.",
      ("corin", "nikifor", "tamsin", "ragnar", "zoe"),
      (O("c13_walk", "They walk out between the army's lines, untouched.", "mercy", 0.15,
         (("imperium", -5, 1),)),
       O("c13_crowd", "Give them to the crowd.", "vengeance", 0.20,
         (("imperium", -10, -1), ("villagers", 5, 0)), ("corin", "That's how the north bridge went. I "
                                                             "watched it from the other side.")))),
    X("c14_cathedral", 24, "The Register",
      "The register in the chapter house lists every Imperium officer who served in Ashford, by name and "
      "deed. It can be read on the steps, or sent to the crown's tribunal as evidence.",
      ("wenceslas", "amadea", "brisa", "halden", "house:ashford"),
      (O("c14_steps", "Read it on the steps, for everyone.", "devotion", 0.15, (("naming_office", 10, 1),)),
       O("c14_tribunal", "Send it to the tribunal.", "duty", 0.15,
         (("naming_office", -5, -1), ("crown", 5, 1))))),
    X("c15_tower", 25, "The Regent's Offer",
      "At the tower door the regent sends one message: he will open the throne hall and sign anything put in "
      "front of him, if he walks out of the city alive.",
      ("leif", "brisa", "darius", "halden", "kaida"),
      (O("c15_let", "Let him walk. End it today.", "mercy", 0.15, (("imperium", -5, 1),)),
       O("c15_take", "No terms for the regent.", "vengeance", 0.15, (("imperium", -10, -1),)),
       O("c15_crown", "He signs in front of the crown, then the crown decides.", "duty", 0.10,
         (("crown", 10, 1),)),
       O("c15_people", "He signs in front of the city, then the city decides.", "devotion", 0.10,
         (("villagers", 10, 1),)))),
]
BY_ID = {c.id: c for c in CROSSROADS}
BY_CHAPTER = {c.after: c for c in CROSSROADS}


def check() -> list:
    from campaign import atlas, roster
    errs = []
    per_act = {1: 0, 2: 0, 3: 0}
    for c in CROSSROADS:
        act = atlas.chapter(c.after).act
        per_act[act] += 1
        if atlas.chapter(c.after).crossroads != c.id:
            errs.append(f"{c.id}: atlas ch{c.after} lists '{atlas.chapter(c.after).crossroads}'")
        if not 2 <= len(c.named) <= 5:
            errs.append(f"{c.id}: names {len(c.named)}")
        for n in c.named:
            if not n.startswith("house:") and n not in roster.BY_KEY:
                errs.append(f"{c.id}: unknown character {n}")
        lo, hi = (0.10, 0.20) if act == 3 else (0.05, 0.25)
        for o in c.options:
            if not lo - 1e-9 <= o.shift <= hi + 1e-9:
                errs.append(f"{o.id}: shift {o.shift} outside act {act} range")
            if not o.factions:
                errs.append(f"{o.id}: changes no faction")
    if tuple(per_act.values()) != (4, 6, 5):
        errs.append(f"crossroads per act {per_act}")
    return errs


if __name__ == "__main__":
    e = check()
    print("\n".join(e) if e else f"crossroads ok: {len(CROSSROADS)}")
