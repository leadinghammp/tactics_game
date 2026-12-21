"""
story.py - Game narrative, character backgrounds, and dialogue

Contains:
- Character backgrounds and personalities
- Chapter story beats
- Support conversations (relationship dialogue)
- Pre/post battle dialogue
- Key story cutscenes
"""

from dataclasses import dataclass
from typing import Optional
from enum import Enum


class CharacterArchetype(Enum):
    """Character personality type"""
    LEADER = "leader"           # Elena - inspiring, responsible
    MENTOR = "mentor"           # Marcus - wise, protective
    MYSTERIOUS = "mysterious"   # Aria - secretive, independent
    INTELLECTUAL = "intellectual"  # Theron - analytical, curious
    HEALER = "healer"          # Lyra - compassionate, spiritual
    TRICKSTER = "trickster"    # Kael - clever, untrustworthy at first
    SOLDIER = "soldier"        # Garrett - disciplined, honorable
    SAGE = "sage"              # Sylvie - elderly, mentoring
    RIVAL = "rival"            # Vera - proud, eventually honorable
    COMPANION = "companion"    # Cole - cheerful, supportive


@dataclass
class CharacterBackground:
    """Character story information"""
    character_id: int
    name: str
    archetype: CharacterArchetype
    
    # Personal story
    origin: str                # Where they're from
    motivation: str            # Why they fight
    secret: str                # Hidden past or goal
    
    # Relationships
    likes: list[int]           # Character IDs they get along with
    dislikes: list[int]        # Character IDs they conflict with
    potential_romance: list[int]  # Possible romantic partners
    family: dict[int, str]     # {character_id: "sibling", "parent", "child"}


@dataclass
class StorySupportMoment:
    """
    A single narrative support scene between two characters.

    FIXED — renamed from `SupportConversation` (was colliding with a
    completely different, unrelated `SupportConversation` class in
    support_conversations.py — same class name, different shape: this one
    is a single flat scene with inline `character_1_line`/
    `character_2_line` strings; that one is a multi-rank C/B/A dict with a
    `dialogue: List[DialogueLine]` list). Found via a code audit checking
    dataclass-construction call sites; the collision itself wasn't
    causing a bug (every call site here correctly used this local class),
    but risked one the moment anyone imported both under the same name in
    one file.

    UPDATE — the 3 pairs that had no equivalent elsewhere (Percival/Hilde,
    Ysolde/Theron, Bertram/Aria) have since been migrated into
    support_conversations.py's `CONVERSATIONS` (the system actually wired
    into combat.py's support bonuses), correcting 2 bonus_type strings
    that wouldn't have matched combat.py's recognized categories as
    written here ("magic" -> "magic_power", "defence" -> "defense"). See
    support_conversations.py's PERCIVAL_HILDE_C/YSOLDE_THERON_C/
    BERTRAM_ARIA_C.

    STILL UNRESOLVED: the other 3 instances in this file (Elena/Marcus,
    Aria/Theron, Lyra/Sylvie) still duplicate character pairs already in
    support_conversations.py's `CONVERSATIONS`, with different dialogue
    and no rank progression, and this file's `get_character_supports()`/
    `can_support()` are still only called by test_imports.py — nothing in
    the real game loop reads them. Deciding whether to merge, retire, or
    promote either side's dialogue is a real content decision — not
    attempted here.
    """
    character_1_id: int
    character_2_id: int
    rank: int                  # Support level (1-5, 5 is max)
    
    # Dialogue
    location: str              # Where they talk
    character_1_line: str
    character_2_line: str
    character_1_reaction: str  # Emotion shown
    character_2_reaction: str
    
    # Result
    mechanical_bonus: str      # "crit_chance", "defense", "healing", etc.
    bonus_amount: int          # +5% or +10


# ═══════════════════════════════════════════════════════════════════════════
# CHARACTER BACKGROUNDS
# ═══════════════════════════════════════════════════════════════════════════

ELENA_BG = CharacterBackground(
    character_id=1,
    name="Elena",
    archetype=CharacterArchetype.LEADER,
    origin="Minor noble house, castle borders",
    motivation="Protect homeland and people",
    secret="Her older brother died in the last war; she fights to prevent more death",
    likes=[2, 5, 8],  # Marcus, Lyra, Sylvie
    dislikes=[6],  # Kael (distrusts thieves)
    potential_romance=[2, 4, 12],  # Marcus, Theron, Victor
    family={},
)

MARCUS_BG = CharacterBackground(
    character_id=2,
    name="Marcus",
    archetype=CharacterArchetype.MENTOR,
    origin="Career soldier, served 15 years",
    motivation="Protect the kingdom like he always has",
    secret="Secretly carrying old battle scars that slow him down; hiding pain",
    likes=[1, 7, 14],  # Elena, Garrett, Dimitri
    dislikes=[6],  # Kael
    potential_romance=[1, 5],  # Elena, Lyra
    family={},
)

ARIA_BG = CharacterBackground(
    character_id=3,
    name="Aria",
    archetype=CharacterArchetype.MYSTERIOUS,
    origin="Forest dweller, raised alone",
    motivation="Protect the forests and wild places",
    secret="Her family was killed by the enemy; she's seeking revenge",
    likes=[4, 8],  # Theron, Sylvie
    dislikes=[2, 7],  # Marcus, Garrett (authority figures)
    potential_romance=[4, 10],  # Theron, Cole
    family={},
)

THERON_BG = CharacterBackground(
    character_id=4,
    name="Theron",
    archetype=CharacterArchetype.INTELLECTUAL,
    origin="Magic academy student",
    motivation="Understand magic and stop evil magic users",
    secret="He's slowly going blind; hides it from everyone",
    likes=[3, 5, 8],  # Aria, Lyra, Sylvie
    dislikes=[6],  # Kael
    potential_romance=[3, 5, 8],  # Aria, Lyra, Sylvie
    family={},
)

LYRA_BG = CharacterBackground(
    character_id=5,
    name="Lyra",
    archetype=CharacterArchetype.HEALER,
    origin="Church priestess",
    motivation="Heal suffering and spread faith",
    secret="Doubting her faith; healing people doesn't feel enough",
    likes=[1, 2, 4, 8],  # Elena, Marcus, Theron, Sylvie
    dislikes=[6],  # Kael
    potential_romance=[2, 4],  # Marcus, Theron
    family={},
)

KAEL_BG = CharacterBackground(
    character_id=6,
    name="Kael",
    archetype=CharacterArchetype.TRICKSTER,
    origin="City streets, orphan",
    motivation="Survive and find where he belongs",
    secret="Stealing to send money to orphans still on streets",
    likes=[10],  # Cole
    dislikes=[2, 7],  # Marcus, Garrett (disapprove of stealing)
    potential_romance=[10, 3],  # Cole, Aria
    family={},
)

GARRETT_BG = CharacterBackground(
    character_id=7,
    name="Garrett",
    archetype=CharacterArchetype.SOLDIER,
    origin="Noble family, trained knight",
    motivation="Defend honor and family name",
    secret="His family has enemy sympathizers; he's conflicted",
    likes=[2, 9, 14],  # Marcus, Vera, Dimitri
    dislikes=[6],  # Kael
    potential_romance=[],
    family={},
)

SYLVIE_BG = CharacterBackground(
    character_id=8,
    name="Sylvie",
    archetype=CharacterArchetype.SAGE,
    origin="Retired magical academy instructor",
    motivation="Protect the next generation",
    secret="She knows more about the enemy than she reveals",
    likes=[1, 3, 4, 5],  # Most of the good people
    dislikes=[],
    potential_romance=[],  # Too old
    family={},
)

VERA_BG = CharacterBackground(
    character_id=9,
    name="Vera",
    archetype=CharacterArchetype.RIVAL,
    origin="Enemy knight, noble family",
    motivation="Serve justice, not blind orders",
    secret="Defected when she realized the enemy was committing atrocities",
    likes=[1, 2, 7, 14],  # Elena, Marcus, Garrett, Dimitri
    dislikes=[],
    potential_romance=[7, 14],  # Garrett, Dimitri
    family={},
)

COLE_BG = CharacterBackground(
    character_id=10,
    name="Cole",
    archetype=CharacterArchetype.COMPANION,
    origin="Hunting guide from borderlands",
    motivation="Help others, see the world",
    secret="Searching for his missing sister",
    likes=[3, 6, 11],  # Aria, Kael, Iris
    dislikes=[],
    potential_romance=[3, 11],  # Aria, Iris
    family={},
)

IRIS_BG = CharacterBackground(
    character_id=11,
    name="Iris",
    archetype=CharacterArchetype.HEALER,
    origin="Priest apprentice, sheltered",
    motivation="Prove herself worthy",
    secret="Has magical potential far beyond what she realizes",
    likes=[5, 8, 10],  # Lyra, Sylvie, Cole
    dislikes=[],
    potential_romance=[10],  # Cole
    family={},
)

VICTOR_BG = CharacterBackground(
    character_id=12,
    name="Victor",
    archetype=CharacterArchetype.MENTOR,
    origin="Legendary warrior from past",
    motivation="Redeem past mistakes",
    secret="Responsible for deaths of many soldiers years ago",
    likes=[1, 2, 8],  # Elena, Marcus, Sylvie
    dislikes=[],
    potential_romance=[],
    family={},
)

CELESTE_BG = CharacterBackground(
    character_id=13,
    name="Celeste",
    archetype=CharacterArchetype.INTELLECTUAL,
    origin="Wind mage, tragic past",
    motivation="Make amends for past harm",
    secret="Her magic destroyed an entire village years ago",
    likes=[4, 8, 12],  # Theron, Sylvie, Victor
    dislikes=[],
    potential_romance=[4],  # Theron
    family={},
)

DIMITRI_BG = CharacterBackground(
    character_id=14,
    name="Dimitri",
    archetype=CharacterArchetype.MENTOR,
    origin="Noble commander",
    motivation="Protect the realm and people",
    secret="Knows the enemy leadership personally; old friends",
    likes=[1, 2, 7, 9],  # Elena, Marcus, Garrett, Vera
    dislikes=[],
    potential_romance=[9],  # Vera
    family={},
)

SENNA_BG = CharacterBackground(
    character_id=15,
    name="Senna",
    archetype=CharacterArchetype.MYSTERIOUS,
    origin="Intelligence operative",
    motivation="Unknown (self-serving?)",
    secret="Working for someone other than the kingdom",
    likes=[],
    dislikes=[],
    potential_romance=[],
    family={},
)

# ═══════════════════════════════════════════════════════════════════════════
# NEW CHARACTER BACKGROUNDS (Percival, Hilde, Ysolde, Osgood, Merrow, Bertram)
# IMPLEMENTS finding #3 from the audit: these six existed in
# character_roster.py with full stats/equipment but had zero presence
# in story.py — no background, no support conversation, no in-fiction
# reason to exist beyond a stat block. Fixed below.
# ═══════════════════════════════════════════════════════════════════════════

PERCIVAL_BG = CharacterBackground(
    character_id=16,
    name="Percival",
    archetype=CharacterArchetype.SOLDIER,
    origin="Village blacksmith's apprentice",
    motivation="Believes the army needs people who can fix what breaks, not just break things",
    secret="Enlisted the day his master died, taking the forge's best hammer with him — technically theft, never reported",
    likes=[7, 14, 17],  # Garrett, Dimitri, Hilde
    dislikes=[],
    potential_romance=[17],  # Hilde
    family={},
)

HILDE_BG = CharacterBackground(
    character_id=17,
    name="Hilde",
    archetype=CharacterArchetype.COMPANION,
    origin="Ran her family's forge after her parents passed",
    motivation="Closed the forge to enlist when the war reached her town — protecting people, not just steel",
    secret="Still sends coin home to pay a neighbor to keep the forge from falling apart, in case she gets to go back",
    likes=[9, 16],  # Vera, Percival
    dislikes=[],
    potential_romance=[16],  # Percival
    family={},
)

YSOLDE_BG = CharacterBackground(
    character_id=18,
    name="Ysolde",
    archetype=CharacterArchetype.INTELLECTUAL,
    origin="Self-taught elemental scholar",
    motivation="Sought out the army specifically to test her fire magic against real stakes, not just theory",
    secret="Her fire magic is the weakest of the four elemental specialists mechanically (see elements.py) — she knows this and refuses to accept it",
    likes=[4],  # Theron — fellow Thaumaturge
    dislikes=[],
    potential_romance=[4],  # Theron
    family={},
)

OSGOOD_BG = CharacterBackground(
    character_id=19,
    name="Osgood",
    archetype=CharacterArchetype.MYSTERIOUS,
    origin="High moors, learned wind magic from necessity rather than any teacher",
    motivation="Quiet, self-reliant — fights because staying uninvolved stopped being possible",
    secret="Has never told anyone his wind magic first manifested the night his village was raided; he doesn't fully trust the timing was a coincidence",
    likes=[3],  # Aria — similar self-taught, solitary upbringing
    dislikes=[],
    potential_romance=[],
    family={},
)

MERROW_BG = CharacterBackground(
    character_id=20,
    name="Merrow",
    archetype=CharacterArchetype.COMPANION,
    origin="Coastal-born; claims the sea taught her magic before anyone with a title did",
    motivation="Follows the army partly out of duty, partly to see if the stories about this war match the coast's rumors",
    secret="Doesn't correct people who assume 'Merrow' is a nickname — it's the only name she's ever given anyone here",
    likes=[8],  # Sylvie
    dislikes=[],
    potential_romance=[],
    family={},
)

BERTRAM_BG = CharacterBackground(
    character_id=21,
    name="Bertram",
    archetype=CharacterArchetype.SAGE,
    origin="Former quarryman, came to magic late in life",
    motivation="Treats earth magic with the same patient care he once gave stonework — nothing rushed, nothing wasted",
    secret="Trained briefly under the same teacher as Theron's estranged brother, before that path went the way it went — has never told Theron this",
    likes=[3, 8],  # Aria, Sylvie
    dislikes=[],
    potential_romance=[],
    family={},
)

CHARACTER_BACKGROUNDS = {
    1: ELENA_BG,
    2: MARCUS_BG,
    3: ARIA_BG,
    4: THERON_BG,
    5: LYRA_BG,
    6: KAEL_BG,
    7: GARRETT_BG,
    8: SYLVIE_BG,
    9: VERA_BG,
    10: COLE_BG,
    11: IRIS_BG,
    12: VICTOR_BG,
    13: CELESTE_BG,
    14: DIMITRI_BG,
    15: SENNA_BG,
    16: PERCIVAL_BG,
    17: HILDE_BG,
    18: YSOLDE_BG,
    19: OSGOOD_BG,
    20: MERROW_BG,
    21: BERTRAM_BG,
}

# ═══════════════════════════════════════════════════════════════════════════
# SUPPORT CONVERSATIONS (Relationship Dialogue)
# ═══════════════════════════════════════════════════════════════════════════

ELENA_MARCUS_RANK_1 = StorySupportMoment(
    character_1_id=1,
    character_2_id=2,
    rank=1,
    location="Camp - Evening",
    character_1_line="Marcus... do you think we can win this war?",
    character_2_line="We must believe we can. That belief is what keeps soldiers alive.",
    character_1_reaction="thoughtful",
    character_2_reaction="determined",
    mechanical_bonus="crit_chance",
    bonus_amount=5,
)

ARIA_THERON_RANK_1 = StorySupportMoment(
    character_1_id=3,
    character_2_id=4,
    rank=1,
    location="Forest Edge",
    character_1_line="You're... not like the other magic users.",
    character_2_line="Neither are you like other warriors. We're not so different.",
    character_1_reaction="curious",
    character_2_reaction="understanding",
    mechanical_bonus="accuracy",
    bonus_amount=10,
)

LYRA_SYLVIE_RANK_1 = StorySupportMoment(
    character_1_id=5,   # FIXED — was "character_id_1", a real typo that
    character_2_id=8,   # crashed on import (fields are transposed vs.
    rank=1,             # every other StorySupportMoment in this file)
    location="Temple",
    character_1_line="Sylvie... when did you lose your faith?",
    character_2_line="I didn't lose it. I learned that faith is more than prayer.",
    character_1_reaction="uncertain",
    character_2_reaction="wise",
    mechanical_bonus="healing_amount",
    bonus_amount=10,
)

PERCIVAL_HILDE_RANK_1 = StorySupportMoment(
    character_1_id=16,
    character_2_id=17,
    rank=1,
    location="Camp - Forge",
    character_1_line="You still send coin home. I've seen the letters.",
    character_2_line="Someone has to keep the forge standing. In case either of us wants a life to go back to.",
    character_1_reaction="quiet",
    character_2_reaction="guarded",
    mechanical_bonus="defence",
    bonus_amount=5,
)

YSOLDE_THERON_RANK_1 = StorySupportMoment(
    character_1_id=18,
    character_2_id=4,
    rank=1,
    location="Camp - Study Tent",
    character_1_line="Everyone says Fire is the weakest of the four. Wind, Water, Earth — all stronger.",
    character_2_line="Strength isn't the only thing worth mastering. But I understand why that answer doesn't satisfy you.",
    character_1_reaction="frustrated",
    character_2_reaction="patient",
    mechanical_bonus="magic",
    bonus_amount=3,
)

BERTRAM_ARIA_RANK_1 = StorySupportMoment(
    character_1_id=21,
    character_2_id=3,
    rank=1,
    location="Forest Edge",
    character_1_line="Earth doesn't rush. Neither should the people who wield it.",
    character_2_line="You sound like the old hunters back home. That's not an insult.",
    character_1_reaction="calm",
    character_2_reaction="warm",
    mechanical_bonus="resistance",
    bonus_amount=5,
)

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER STORIES
# ═══════════════════════════════════════════════════════════════════════════

CHAPTER_1_STORY = {
    "title": "The Awakening",
    "summary": "War breaks out. Elena leads her first battle.",
    "pre_dialogue": "The enemy has invaded our lands! We must defend our people!",
    "beats": [
        "Opening: War declared. Kingdom mobilizes.",
        "Elena selected as commander.",
        "First battle in village.",
        "Victory! But at great cost.",
        "Recruitment of Kael and Garrett.",
    ],
    "post_dialogue": "We've won this battle, but the war is far from over.",
}

CHAPTER_2_STORY = {
    "title": "Reinforcements",
    "summary": "Enemy forces grow stronger. Elena's team must work together.",
    "pre_dialogue": "Larger enemy forces approach. We need every soldier we can get.",
    "beats": [
        "Recruitment of Sylvie (veteran sage returns).",
        "Support conversations unlock.",
        "Large battle with multiple objective types.",
        "Enemy commander observed but escapes.",
        "Decision: push forward or consolidate.",
    ],
    "post_dialogue": "The enemy commander is cunning. We need to learn their weakness.",
}

CHAPTER_3_STORY = {
    "title": "Betrayal",
    "summary": "A trusted ally reveals treachery. Protect innocent refugees.",
    "pre_dialogue": "Refugees flee enemy lines. We must protect them at all costs.",
    "beats": [
        "Protect mission introduced.",
        "Vera joins after defecting from enemy.",
        "Reveal of traitor in nobility: Lord Corwin Ashworth — Garrett's own uncle.",
        "Evacuation of civilians.",
        "Sacrifice moment (optional death).",
    ],
    "post_dialogue": "Not everyone can be trusted. But there are still good people.",
}

CHAPTER_4_STORY = {
    # NEW — Chapters 4 and 5 had bosses (level_scaling.py) and lore
    # entries (world_lore.py's GAME_TIMELINE) but no CHAPTER_N_STORY
    # dict at all until this pass, despite Chapters 1-3 having them.
    "title": "Crimson Plains",
    "summary": "Major confrontation on the Crimson Plains. Dimitri joins the cause.",
    "pre_dialogue": "The enemy masses on open ground. No forest, no walls — just steel.",
    "beats": [
        "Recruitment of Cole and Iris.",
        "Recruitment of Percival and Hilde (Artificers).",
        "Dimitri joins after the battle turns in the party's favor.",
        "Theron completes a side task for the Church of the Light and receives the Sacred Flame.",
        "Battle against Dark Mage Corvus.",
    ],
    "post_dialogue": "We're closer to the heart of this war than we've ever been. And it's darker than we feared.",
}

CHAPTER_5_STORY = {
    "title": "Greystone",
    "summary": "The final assault. Old truths surface before the last battle.",
    "pre_dialogue": "Greystone Keep stands between us and the end of this war. Whatever's left unsaid, say it now.",
    "beats": [
        "Recruitment of Victor, Celeste, and Senna.",
        "Victor reveals the Blade of Dawn, and with it, the weight of who he used to be.",
        "Aria finds the Silk of the Fae in Darkwood's edge — and, with it, the truth about the fire.",
        "Iris learns the truth about her father and Victor.",
        "Cole and Senna recognize each other.",
        "Final battle against Emperor Malachar.",
    ],
    "post_dialogue": "The war is over. What we did to win it — that part isn't over yet.",
}

# ═══════════════════════════════════════════════════════════════════════════
# CUTSCENE SCRIPTS
# ═══════════════════════════════════════════════════════════════════════════

OPENING_CUTSCENE = {
    "title": "The Dark Clouds Gather",
    "scenes": [
        {
            "type": "narration",
            "text": "The kingdom was at peace. For a time.",
        },
        {
            "type": "dialogue",
            "character": "Elena",
            "text": "War is coming. I can feel it.",
            "emotion": "determined",
        },
        {
            "type": "dialogue",
            "character": "Marcus",
            "text": "Then we prepare. We always survive.",
            "emotion": "confident",
        },
        {
            "type": "narration",
            "text": "But neither of them knew how close the darkness truly was.",
        },
    ],
}

# ═══════════════════════════════════════════════════════════════════════════
# REVEAL CUTSCENES
# NEW — implements audit finding #4: three story threads (the family-
# tree design and character_roster_patch.py's family_relationships)
# had data planted but no scene where they actually surface. All three
# below are the payoff scenes; the corresponding chapter's `beats` list
# references them.
# ═══════════════════════════════════════════════════════════════════════════

CHAPTER_3_TRAITOR_REVEAL_CUTSCENE = {
    "title": "Blood and Banners",
    "scenes": [
        {"type": "narration", "text": "The captured messages bear a seal Garrett recognizes immediately."},
        {"type": "dialogue", "character": "Garrett", "text": "That's... that's my uncle's seal. Lord Corwin's.", "emotion": "shocked"},
        {"type": "dialogue", "character": "Elena", "text": "Garrett. Are you certain?", "emotion": "gentle"},
        {"type": "dialogue", "character": "Garrett", "text": "I wish I weren't. My father will never believe it. I'm not sure I do either.", "emotion": "devastated"},
        {"type": "dialogue", "character": "Marcus", "text": "Blood doesn't make a man loyal. You proved that the day you enlisted against your family's wishes.", "emotion": "steady"},
        {"type": "dialogue", "character": "Garrett", "text": "Then let's finish what he started undoing. I'll take point.", "emotion": "resolute"},
        {"type": "narration", "text": "No one asks Garrett if he's certain again. It isn't necessary."},
    ],
}

CHAPTER_5_ARIA_CELESTE_CUTSCENE = {
    "title": "What the Fire Took",
    "scenes": [
        {"type": "narration", "text": "The Silk of the Fae lies exactly where Darkwood's oldest stories said it would — at the edge of a scar in the forest that never fully grew back."},
        {"type": "dialogue", "character": "Aria", "text": "This clearing. I know this clearing. This is where—", "emotion": "uneasy"},
        {"type": "dialogue", "character": "Celeste", "text": "Aria. Before you finish that sentence, there's something I have to tell you.", "emotion": "afraid"},
        {"type": "dialogue", "character": "Celeste", "text": "Seven years ago, a fire got away from me here. I never knew whose home it took. I never let myself ask.", "emotion": "grief-stricken"},
        {"type": "dialogue", "character": "Aria", "text": "...This was my home.", "emotion": "breaking"},
        {"type": "dialogue", "character": "Celeste", "text": "I know. I've known since the moment you said Darkwood was where you were raised. I should have told you the day we met.", "emotion": "ashamed"},
        {"type": "dialogue", "character": "Aria", "text": "Why didn't you?", "emotion": "raw"},
        {"type": "dialogue", "character": "Celeste", "text": "Because there was no version of that conversation where you didn't have every right to hate me. I chose to be a coward instead.", "emotion": "honest"},
        {"type": "narration", "text": "Aria says nothing for a long moment. The Silk of the Fae stays where it fell."},
        {"type": "dialogue", "character": "Aria", "text": "I don't forgive you. Not today. But I'm not walking away either. Not with a war still in front of us.", "emotion": "resolved"},
    ],
}

CHAPTER_5_IRIS_VICTOR_CUTSCENE = {
    "title": "The Name on the List",
    "scenes": [
        {"type": "narration", "text": "Victor unfolds an old, worn muster list — names of soldiers he lost, kept because forgetting them felt worse than remembering."},
        {"type": "dialogue", "character": "Iris", "text": "Why are you showing me this?", "emotion": "confused"},
        {"type": "dialogue", "character": "Victor", "text": "Because your father's name is on it. Roland Ashgrove. He served under me. He died under me.", "emotion": "grave"},
        {"type": "dialogue", "character": "Iris", "text": "...My father died in a border skirmish. That's what I was told.", "emotion": "stunned"},
        {"type": "dialogue", "character": "Victor", "text": "He died because I made a decision that cost good soldiers their lives. I've carried that a long time without a face to put to his name. Now I have one.", "emotion": "guilt-ridden"},
        {"type": "dialogue", "character": "Iris", "text": "You could have kept carrying it without telling me.", "emotion": "quiet"},
        {"type": "dialogue", "character": "Victor", "text": "I could have. I decided you deserved better than a comfortable lie, even from me.", "emotion": "resolute"},
        {"type": "dialogue", "character": "Iris", "text": "I need time. Not forgiveness. Just... time.", "emotion": "processing"},
        {"type": "dialogue", "character": "Victor", "text": "That's more than I hoped for.", "emotion": "humbled"},
    ],
}

CHAPTER_5_COLE_SENNA_CUTSCENE = {
    "title": "The Name She Left Behind",
    "scenes": [
        {"type": "narration", "text": "Cole has asked after his missing sister in every town this war has passed through. He stops mid-sentence the moment he sees her face across the camp."},
        {"type": "dialogue", "character": "Cole", "text": "...Sera?", "emotion": "disbelieving"},
        {"type": "dialogue", "character": "Senna", "text": "Nobody's called me that in years. I go by Senna now.", "emotion": "guarded"},
        {"type": "dialogue", "character": "Cole", "text": "I've been looking for you since you disappeared. Everyone said you were dead.", "emotion": "overwhelmed"},
        {"type": "dialogue", "character": "Senna", "text": "It was safer that way. For both of us, if I'm honest.", "emotion": "careful"},
        {"type": "dialogue", "character": "Cole", "text": "Safer from what? Who do you even work for?", "emotion": "hurt"},
        {"type": "dialogue", "character": "Senna", "text": "That's not a story I can finish tonight. But I can tell you I never stopped being your sister. That part was never the lie.", "emotion": "sincere"},
        {"type": "dialogue", "character": "Cole", "text": "Then start with your name. The real one's a good place to begin again.", "emotion": "hopeful"},
        {"type": "narration", "text": "She doesn't answer right away. But she doesn't leave, either."},
    ],
}

# ═══════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════

def get_character_background(character_id: int) -> Optional[CharacterBackground]:
    """Get character story info"""
    return CHARACTER_BACKGROUNDS.get(character_id)


def get_character_supports(character_id: int) -> list[StorySupportMoment]:
    """Get all support conversations for a character.

    FIXED — this was a TODO stub that always returned []. Now scans
    every module-level StorySupportMoment instance (there's no
    registry/list of them, same as skills.py's Skill objects before
    SKILLS was added — but adding a full registry dict here is a
    larger refactor than this fix; scanning globals is the safe,
    additive fix that doesn't touch existing declarations)."""
    return [
        obj for obj in globals().values()
        if isinstance(obj, StorySupportMoment)
        and character_id in (obj.character_1_id, obj.character_2_id)
    ]


def can_support(character_1_id: int, character_2_id: int) -> bool:
    """Check if two characters can have support conversations"""
    char1 = get_character_background(character_1_id)
    char2 = get_character_background(character_2_id)
    
    if not char1 or not char2:
        return False
    
    # Can support if not in each other's dislike list
    return (character_2_id not in char1.dislikes and 
            character_1_id not in char2.dislikes)


def get_support_bonus(character_1_id: int, character_2_id: int, 
                      rank: int) -> dict:
    """Get mechanical bonus for support at given rank"""
    # TODO: Look up actual conversation
    return {}
