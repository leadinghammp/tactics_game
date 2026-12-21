# Name Uniqueness Fix + Side Character Roster + Family Tree

---

## 1. NAME UNIQUENESS AUDIT

Checked every named boss against every named playable/recruitable character.

**One collision found:**
- Ch1 boss `"Captain Marcus of Ashford"` vs. ally `Marcus` (Paladin)

**Fix:**
- Rename Ch1 boss to **"Captain Renner of Ashford"**
- (Avoided "Ashworth," "Bramwell," "Corwin," and "Roland" as replacement names since those are now used below for Garrett's and Victor's family — see roster.)

**Everything else is already unique** — bosses (Renner, Warlord Thorne, Commander Grey, Dark Mage Corvus, Emperor Malachar), King Edmund, and all 15 playable/recruit characters (Elena, Marcus, Aria, Theron, Lyra, Kael, Garrett, Sylvie, Vera, Cole, Iris, Victor, Celeste, Dimitri, Senna) don't overlap. No further changes needed there.

**New names introduced below were also cross-checked against this full list — no collisions.**

---

## 2. DESIGN APPROACH

Every playable character already has a `secret` field in `story.py`. Most of those secrets imply an off-screen relative or connection (a dead brother, a missing sister, a traitorous uncle) that was never given a name or statted out. Rather than inventing unrelated new relatives, this roster **names the people the story already implied**, then uses a few of them to quietly connect two *different* characters' secrets — which is where the actual tension comes from.

**Deliberately NOT everyone is related.** Lyra, Kael, and Sylvie's family lines are left without blood connections to the rest of the cast (Sylvie is linked professionally, as a teacher, not by blood) — see the "Deliberately Independent" section at the end. A web where every character turns out to be someone's secret cousin would flatten the tension instead of raising it.

---

## 3. SIDE CHARACTER ROSTER (for future use)

| Name | Connection | Status | Story Hook |
|---|---|---|---|
| **Lord Aldric Rosewood** | Elena's father | Deceased (First War) | Already referenced in ELENA_MARCUS_B support conversation ("Your father was a good man... He died protecting others") — now has a name for future flashback/cutscene use |
| **Rowan Rosewood** | Elena's older brother | Deceased (before campaign start) | His death is Elena's stated `secret` motivation; currently unnamed and unseen. Usable in a Ch1 or Ch2 flashback to sharpen why *this* war, not the last one, is the one she can't lose |
| **Tomas Reyes** | Marcus's son | Deceased (soldier, killed in action years before the campaign) | Explains Marcus's hidden battle-scar pain as grief, not just old wounds. Also recontextualizes why he mentors Garrett so protectively — Garrett is roughly the age Tomas was |
| **Sir Bramwell Ashworth** | Garrett's father | Alive, serving at the northern gate | Already implied in the Ch6/Ch7 revision-note scenes ("held the northern gate with valor"); now formally named and can recur |
| **Lord Corwin Ashworth** | Garrett's uncle (Bramwell's brother) | Antagonist — secretly aiding the Dark Imperium | Fills the existing but never-cast "traitor in nobility" beat already planned for Chapter 3 ("Betrayal"). Makes Garrett's `secret` ("family has enemy sympathizers") the literal Chapter 3 twist instead of vague background flavor |
| **Emeric Vashtar** | Vera's younger brother | Alive, still serving the Dark Imperium (low-ranking officer, non-boss) | Gives Vera's defection a standing cost — she can be ordered against her own brother in a future skirmish, raising the stakes of her `potential_romance` arcs with Garrett or Dimitri |
| **Roland Ashgrove** | Victor's dead protégé (also, secretly, Iris's father) | Deceased (died under Victor's command, years before the campaign) | Delivers on Victor's `secret` ("responsible for deaths of many soldiers") with a name and a face — and quietly makes Iris the daughter of one of the men Victor got killed. Iris doesn't know yet. Strong slow-burn reveal for whenever Iris is promoted from optional recruit to featured character |
| **"Corvus"** *(already exists as Ch4 boss "Dark Mage Corvus")* | Theron's estranged older brother | Antagonist, current final-boss-adjacent fight in Ch4 | No new name needed — just a connective retcon. He left the academy for forbidden Imperium magic; this is *why* Theron's `secret` (going blind) matters more — his brother's forbidden magic and his own academy magic came from the same source, and his blindness could be framed as the price the "safe" path also extracts |
| **Sylvie** *(already exists as ally)* | Former teacher to both Theron and Corvus | Ally | No new character — just a retcon linking her existing `secret` ("knows more about the enemy than she reveals") to a name and a reason: she taught the man who became Dark Mage Corvus, and has been quietly protecting Theron from the same path ever since |
| **Wren Larkspur** | Aria's mother | Deceased (Darkwood fire, 7 years ago) | Named per the Aria/Celeste connection recommended in the prior story analysis |
| **Tamsin Larkspur** | Aria's father | Deceased (Darkwood fire, 7 years ago) | Same event as above |
| **Finn Larkspur** | Aria's younger brother | Deceased (Darkwood fire, 7 years ago) | Same event as above — having a specific younger sibling (not just "family," generically) raises the stakes of Aria ever discovering Celeste caused it |
| **Senna** *(already exists as optional recruit)* | Cole's missing sister, using an assumed name | Alive, currently working for an undefined third party (per her existing `secret`) | No new character — retcon that resolves two loose threads at once: Cole's stated motivation ("searching for his missing sister") and Senna's otherwise-unused "works for someone other than the kingdom" secret. Recommended to keep hidden until Senna is actually featured in story content, not just the roster file |
| **Princess Rosalind of Aethren** | King Edmund's daughter and heir | Alive, not yet introduced | Deliberately **not** connected to any current cast member. Reserved for post-war political material — a legitimate hereditary heir arriving after Elena has spent the whole war *becoming* a leader is a natural late-game or sequel tension without needing another secret family reveal |

---

## 4. FAMILY TREE

```
                    ┌─────────────────────┐
                    │  KING EDMUND         │  (ruler, Kingdom of Aethren)
                    │                       │
                    └──────────┬────────────┘
                               │
                    ┌──────────▼────────────┐
                    │ Princess Rosalind      │  (heir — independent thread,
                    │                        │   not connected to core cast)
                    └────────────────────────┘


   Lord Aldric Rosewood (†)              Sir Bramwell Ashworth (alive)
            │                                    │
   ┌────────┴────────┐                  ┌────────┴────────┐
   │                 │                  │                 │
Rowan Rosewood (†)  ELENA          GARRETT            Lord Corwin Ashworth
(older brother)   (protagonist)   (nephew of Corwin)   (Bramwell's brother —
                                                          secret Imperium
                                                          collaborator)


Roland Ashgrove (†) ─────────┐
 (Victor's protégé,          │
  killed under his command)  │
        │                    │
     IRIS                 VICTOR
  (daughter, does not      (guilt-driven mentor;
   yet know the link)        does not yet know
                              Iris is Roland's
                              daughter)


Tomas Reyes (†) ─── son of ─── MARCUS
 (soldier, KIA years          (hides grief as old
  before campaign)             battle-scar pain;
                                mentors Garrett as
                                a surrogate)


Wren Larkspur (†) ─┐
Tamsin Larkspur (†)─┼── parents/sibling of ── ARIA
Finn Larkspur (†) ──┘   (all killed in the
                         Darkwood fire —
                         secretly caused by)
                                                CELESTE
                                          (does not know Aria
                                           is connected to the
                                           village she destroyed)


COLE ──── searching for ────  SENNA
(believes sister missing)     (alive, living under an assumed
                                name, working for a third party —
                                neither has reconnected yet)


Emeric Vashtar (alive, Imperium officer)
        │
   younger brother of
        │
      VERA
 (defected from the Imperium;
  Emeric still serves — future
  battlefield tension if they
  ever face each other)


Warlord Thorne (Ch2 boss) ─── former battle-brother of ─── DIMITRI
 (now leads Imperium forces;                                 (mentor-archetype
  old friendship soured by                                    commander; secret
  the war)                                                     "knows enemy
                                                                 leadership
                                                                 personally")


"Dark Mage Corvus" (Ch4 boss) ─── older brother of ─── THERON
 (left the academy for                                  (hides encroaching
  forbidden Imperium magic)                              blindness; shares
        │                                                 a teacher with
        └──────────── both taught by ────────────────── SYLVIE
                                                          (withholds what she
                                                           knows about the
                                                           enemy — she trained
                                                           the man Corvus
                                                           became)
```

---

## 5. DELIBERATELY INDEPENDENT (no blood-family connections added)

To avoid the "everyone is secretly related" problem, these characters are left without new family ties:

- **Lyra** — her tension is internal (doubt in her faith), not familial; adding a relative would dilute a well-established personal arc
- **Kael** — his found-family theme (stealing for orphans still on the streets) works better as *chosen* family than blood family; naming a specific sibling would undercut the "orphan, alone" identity that defines him
- **Sylvie** — connected to Theron and Corvus *professionally* (as their shared teacher), deliberately not by blood, so she reads as an institution-level bridge between the two brothers rather than another biological relative
- **Celeste** — connected to Aria only through the Darkwood event, not by blood; her arc is about consequence and guilt, not kinship
- **Princess Rosalind** — reserved as a genuinely new thread for future content, unconnected to existing secrets, so not every future plot beat has to run through the same eleven families

---

## 6. IMPLEMENTATION NOTES

- All new names above are placeholder-safe: none collide with existing bosses, allies, locations (`world_lore.py`), or item names (`items.py`, `skills.py`).
- Recommend adding these as a new `SIDE_CHARACTERS` dict in `story.py` (or a new `family_roster.py`) with fields: `name`, `connected_to` (character_id), `relationship`, `status` ("alive"/"deceased"), `reveal_chapter` (nullable — several of these are meant to stay hidden until a specific story beat), so they're available to reference from cutscenes without being canonized as playable units yet.
- Two of these (Corvus, Warlord Thorne) are retcons onto *existing* bosses rather than new characters — no new stat blocks needed, just added `family` dict entries and a reveal line of dialogue when the party fights them.
