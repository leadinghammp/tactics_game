"""
support_conversations.py - Character dialogue in support conversations

Simple, period-appropriate English dialogue without contractions.
Topics grounded in character relationships and game world.
"""

from dataclasses import dataclass
from typing import List


@dataclass
class SupportDialogueLine:
    """
    Single line of dialogue within a support conversation.

    FIXED — renamed from `DialogueLine` (was colliding with a completely
    different, unrelated `DialogueLine` class in cutscene_system.py — that
    one is richer, with `portrait_type`/`emotion` enum/`portrait_position`/
    `pause_ms` for on-screen cutscene rendering; this one is a plain
    speaker/text/emotion-string triple used only as static dialogue data
    within a SupportConversation, never rendered directly). Found via a
    code audit checking dataclass-construction call sites; every call
    site already correctly used the right local class, so this wasn't
    causing a bug — just a name collision waiting to bite whoever imports
    both in the same file.
    """
    speaker: str
    text: str
    emotion: str  # "neutral", "sad", "determined", "confused", etc


@dataclass
class SupportConversation:
    """Complete support conversation"""
    character_1_id: int
    character_1_name: str
    character_2_id: int
    character_2_name: str
    rank: int
    location: str
    dialogue: List[SupportDialogueLine]
    mechanical_bonus: str
    bonus_amount: int


# ═══════════════════════════════════════════════════════════════════════════
# ELENA & MARCUS - Respect and Trust
# ═══════════════════════════════════════════════════════════════════════════

ELENA_MARCUS_C = SupportConversation(
    character_1_id=1,
    character_1_name="Elena",
    character_2_id=2,
    character_2_name="Marcus",
    rank=1,
    location="Camp at dusk",
    dialogue=[
        SupportDialogueLine("Elena", "Marcus, you have fought in many wars.", "neutral"),
        SupportDialogueLine("Marcus", "I have. More than I care to remember, lady.", "thoughtful"),
        SupportDialogueLine("Elena", "Then you know what we face. Can we win?", "determined"),
        SupportDialogueLine("Marcus", "We can if we stand together. Soldiers follow a leader they trust.", "confident"),
        SupportDialogueLine("Elena", "And do your soldiers trust me?", "uncertain"),
        SupportDialogueLine("Marcus", "They will. You fight alongside them, not from behind.", "approving"),
    ],
    mechanical_bonus="crit_chance",
    bonus_amount=5,
)

ELENA_MARCUS_B = SupportConversation(
    character_1_id=1,
    character_1_name="Elena",
    character_2_id=2,
    character_2_name="Marcus",
    rank=2,
    location="Before battle",
    dialogue=[
        SupportDialogueLine("Marcus", "You wear your father's armor well.", "neutral"),
        SupportDialogueLine("Elena", "It belonged to him. Not to me.", "sad"),
        SupportDialogueLine("Marcus", "Your father was a good man. A fair commander.", "respectful"),
        SupportDialogueLine("Elena", "He died in the last war. I was young.", "sorrowful"),
        SupportDialogueLine("Marcus", "Yes. I knew him.", "quiet"),
        SupportDialogueLine("Elena", "Did he... did he die well?", "hopeful"),
        SupportDialogueLine("Marcus", "He died protecting others. That is well enough.", "gentle"),
    ],
    mechanical_bonus="accuracy",
    bonus_amount=10,
)

ELENA_MARCUS_A = SupportConversation(
    character_1_id=1,
    character_1_name="Elena",
    character_2_id=2,
    character_2_name="Marcus",
    rank=3,
    location="Quiet evening",
    dialogue=[
        SupportDialogueLine("Elena", "I have learned much from you, Marcus.", "grateful"),
        SupportDialogueLine("Marcus", "You already knew what you needed to know.", "humble"),
        SupportDialogueLine("Elena", "Courage? I am terrified each day.", "honest"),
        SupportDialogueLine("Marcus", "Courage is action despite fear. You possess it.", "sincere"),
        SupportDialogueLine("Elena", "Without you, we would have fallen at Ashford.", "determined"),
        SupportDialogueLine("Marcus", "We stand because you will not let us fall.", "protective"),
    ],
    mechanical_bonus="defense",
    bonus_amount=3,
)

# ═══════════════════════════════════════════════════════════════════════════
# ARIA & THERON - Understanding the Outsider
# ═══════════════════════════════════════════════════════════════════════════

ARIA_THERON_C = SupportConversation(
    character_1_id=3,
    character_1_name="Aria",
    character_2_id=4,
    character_2_name="Theron",
    rank=1,
    location="Forest edge",
    dialogue=[
        SupportDialogueLine("Aria", "Your magic comes from books, not from the land.", "neutral"),
        SupportDialogueLine("Theron", "Yes. I learned from the academy, not nature.", "defensive"),
        SupportDialogueLine("Aria", "Then why do you not stay with your academy people?", "curious"),
        SupportDialogueLine("Theron", "The academy is gone. The war consumed it.", "sad"),
        SupportDialogueLine("Aria", "I see. Then you are displaced, like me.", "understanding"),
        SupportDialogueLine("Theron", "You grow up alone in Darkwood. I grow up in halls of stone.", "reflective"),
        SupportDialogueLine("Aria", "Both of us outside where we started.", "acknowledging"),
    ],
    mechanical_bonus="wind_accuracy",
    bonus_amount=8,
)

ARIA_THERON_B = SupportConversation(
    character_1_id=3,
    character_1_name="Aria",
    character_2_id=4,
    character_2_name="Theron",
    rank=2,
    location="During rest",
    dialogue=[
        SupportDialogueLine("Theron", "Teach me of Darkwood. How to read the forest.", "eager"),
        SupportDialogueLine("Aria", "You ask truly, or you make jest?", "suspicious"),
        SupportDialogueLine("Theron", "I ask truly. Magic and nature are not so different.", "sincere"),
        SupportDialogueLine("Aria", "Fire consumes. Wind carries. Water flows. Earth holds.", "teaching"),
        SupportDialogueLine("Theron", "Then my fire tome echoes what the forest knows.", "wonder"),
        SupportDialogueLine("Aria", "You begin to understand.", "approving"),
    ],
    mechanical_bonus="fire_power",
    bonus_amount=5,
)

# ═══════════════════════════════════════════════════════════════════════════
# LYRA & SYLVIE - Faith and Doubt
# ═══════════════════════════════════════════════════════════════════════════

LYRA_SYLVIE_C = SupportConversation(
    character_1_id=5,
    character_1_name="Lyra",
    character_2_id=8,
    character_2_name="Sylvie",
    rank=1,
    location="Temple quarters",
    dialogue=[
        SupportDialogueLine("Lyra", "My healing keeps soldiers alive so they can kill again.", "troubled"),
        SupportDialogueLine("Sylvie", "You doubt your purpose.", "understanding"),
        SupportDialogueLine("Lyra", "The teachings say to preserve life. But I preserve killers.", "conflicted"),
        SupportDialogueLine("Sylvie", "Preserving life is not the same as choosing how they use it.", "wise"),
        SupportDialogueLine("Lyra", "Then I am not responsible for their choices?", "seeking"),
        SupportDialogueLine("Sylvie", "You are responsible only for showing them mercy.", "gentle"),
    ],
    mechanical_bonus="healing",
    bonus_amount=10,
)

LYRA_SYLVIE_B = SupportConversation(
    character_1_id=5,
    character_1_name="Lyra",
    character_2_id=8,
    character_2_name="Sylvie",
    rank=2,
    location="Evening prayer",
    dialogue=[
        SupportDialogueLine("Sylvie", "How long have you served the Light?", "curious"),
        SupportDialogueLine("Lyra", "Since childhood. I knew no other path.", "humble"),
        SupportDialogueLine("Sylvie", "I served also, in my youth. Before I understood.", "distant"),
        SupportDialogueLine("Lyra", "Understood what, teacher?", "questioning"),
        SupportDialogueLine("Sylvie", "That the Light is not found in temples. It is in people.", "profound"),
        SupportDialogueLine("Lyra", "How do I see it, then?", "seeking"),
        SupportDialogueLine("Sylvie", "Look in their eyes when you heal them. You will see.", "knowing"),
    ],
    mechanical_bonus="resistance",
    bonus_amount=5,
)

# ═══════════════════════════════════════════════════════════════════════════
# MARCUS & GARRETT - Duty and Honor
# ═══════════════════════════════════════════════════════════════════════════

MARCUS_GARRETT_C = SupportConversation(
    character_1_id=2,
    character_1_name="Marcus",
    character_2_id=7,
    character_2_name="Garrett",
    rank=1,
    location="Armory",
    dialogue=[
        SupportDialogueLine("Garrett", "Your armor shows wear from many battles.", "observant"),
        SupportDialogueLine("Marcus", "Each dent tells a story of survival.", "weathered"),
        SupportDialogueLine("Garrett", "I have not yet faced a true test of arms.", "uncertain"),
        SupportDialogueLine("Marcus", "You will soon. War teaches quickly.", "frank"),
        SupportDialogueLine("Garrett", "I fear I will not be ready.", "vulnerable"),
        SupportDialogueLine("Marcus", "No one is ready. You learn by doing.", "practical"),
        SupportDialogueLine("Garrett", "How do you not falter?", "earnest"),
        SupportDialogueLine("Marcus", "I falter often. I simply stand again.", "resolute"),
    ],
    mechanical_bonus="defense",
    bonus_amount=2,
)

MARCUS_GARRETT_B = SupportConversation(
    character_1_id=2,
    character_1_name="Marcus",
    character_2_id=7,
    character_2_name="Garrett",
    rank=2,
    location="After battle",
    dialogue=[
        SupportDialogueLine("Marcus", "You fought well today.", "approving"),
        SupportDialogueLine("Garrett", "I killed three soldiers. I do not feel well.", "shaken"),
        SupportDialogueLine("Marcus", "That feeling means you are still human.", "serious"),
        SupportDialogueLine("Garrett", "Should I not feel relief?", "confused"),
        SupportDialogueLine("Marcus", "Perhaps. But never feel nothing. The day you feel nothing is the day you are lost.", "grave"),
    ],
    mechanical_bonus="morale",
    bonus_amount=5,
)

# ═══════════════════════════════════════════════════════════════════════════
# KAEL & LYRA - Redemption
# ═══════════════════════════════════════════════════════════════════════════

KAEL_LYRA_C = SupportConversation(
    character_1_id=6,
    character_1_name="Kael",
    character_2_id=5,
    character_2_name="Lyra",
    rank=1,
    location="Supply tent",
    dialogue=[
        SupportDialogueLine("Lyra", "You should not steal from our own supplies.", "stern"),
        SupportDialogueLine("Kael", "I took only what I needed.", "defensive"),
        SupportDialogueLine("Lyra", "Stealing is stealing, regardless of reason.", "moral"),
        SupportDialogueLine("Kael", "Easy for one with a home to say.", "bitter"),
        SupportDialogueLine("Lyra", "You have a home now. With us.", "compassionate"),
        SupportDialogueLine("Kael", "I do not believe that yet.", "guarded"),
        SupportDialogueLine("Lyra", "Then perhaps I will show you.", "determined"),
    ],
    mechanical_bonus="accuracy",
    bonus_amount=5,
)

KAEL_LYRA_B = SupportConversation(
    character_1_id=6,
    character_1_name="Kael",
    character_2_id=5,
    character_2_name="Lyra",
    rank=2,
    location="During rest day",
    dialogue=[
        SupportDialogueLine("Kael", "You do not watch me like the others do.", "observant"),
        SupportDialogueLine("Lyra", "Should I?", "calm"),
        SupportDialogueLine("Kael", "I am a thief. You trust easily.", "wary"),
        SupportDialogueLine("Lyra", "I see who you are now, not who you were.", "gentle"),
        SupportDialogueLine("Kael", "That is foolish. I am still a thief.", "self-deprecating"),
        SupportDialogueLine("Lyra", "Then steal nothing. That is enough.", "simple"),
        SupportDialogueLine("Kael", "It might be.", "hopeful"),
    ],
    mechanical_bonus="healing_received",
    bonus_amount=15,
)

# ═══════════════════════════════════════════════════════════════════════════
# VERA & GARRETT - Former Enemies
# ═══════════════════════════════════════════════════════════════════════════

VERA_GARRETT_C = SupportConversation(
    character_1_id=9,
    character_1_name="Vera",
    character_2_id=7,
    character_2_name="Garrett",
    rank=1,
    location="Camp perimeter",
    dialogue=[
        SupportDialogueLine("Garrett", "You wore enemy colors until days ago.", "cautious"),
        SupportDialogueLine("Vera", "I did. I followed orders.", "honest"),
        SupportDialogueLine("Garrett", "How do we know you do not follow orders still?", "suspicious"),
        SupportDialogueLine("Vera", "You do not. Trust is earned, not given.", "frank"),
        SupportDialogueLine("Garrett", "Will you earn it?", "testing"),
        SupportDialogueLine("Vera", "I will try. That is all I can offer.", "sincere"),
    ],
    mechanical_bonus="crit_defense",
    bonus_amount=3,
)

VERA_GARRETT_B = SupportConversation(
    character_1_id=9,
    character_1_name="Vera",
    character_2_id=7,
    character_2_name="Garrett",
    rank=2,
    location="Before battle",
    dialogue=[
        SupportDialogueLine("Vera", "We will face my former commanders tomorrow.", "grim"),
        SupportDialogueLine("Garrett", "Does it trouble you?", "concerned"),
        SupportDialogueLine("Vera", "Yes. But I know they are wrong. You show me this.", "resolved"),
        SupportDialogueLine("Garrett", "How?", "wondering"),
        SupportDialogueLine("Vera", "You fight to protect. They fight to dominate. The difference is clear.", "certain"),
    ],
    mechanical_bonus="weapon_might",
    bonus_amount=2,
)

# ═══════════════════════════════════════════════════════════════════════════
# ARIA & COLE - Found Family
# ═══════════════════════════════════════════════════════════════════════════

ARIA_COLE_C = SupportConversation(
    character_1_id=3,
    character_1_name="Aria",
    character_2_id=10,
    character_2_name="Cole",
    rank=1,
    location="Forest camp",
    dialogue=[
        SupportDialogueLine("Cole", "You move through trees like you are part of them.", "admiring"),
        SupportDialogueLine("Aria", "I grew up in these forests. They are my home.", "peaceful"),
        SupportDialogueLine("Cole", "I grew up on the borderlands. Open air and wind.", "nostalgic"),
        SupportDialogueLine("Aria", "Yet you are here now, far from home.", "observant"),
        SupportDialogueLine("Cole", "I search for my sister. She was taken.", "troubled"),
        SupportDialogueLine("Aria", "We both search for lost things, then.", "understanding"),
    ],
    mechanical_bonus="evasion",
    bonus_amount=5,
)

# ═══════════════════════════════════════════════════════════════════════════
# THERON & SYLVIE - Master and Student
# ═══════════════════════════════════════════════════════════════════════════

THERON_SYLVIE_C = SupportConversation(
    character_1_id=4,
    character_1_name="Theron",
    character_2_id=8,
    character_2_name="Sylvie",
    rank=1,
    location="Study tent",
    dialogue=[
        SupportDialogueLine("Theron", "You were a teacher once.", "respectful"),
        SupportDialogueLine("Sylvie", "I was. Before I realized teaching has limits.", "distant"),
        SupportDialogueLine("Theron", "What limits?", "curious"),
        SupportDialogueLine("Sylvie", "Some truths cannot be learned from books. Only from living.", "wise"),
        SupportDialogueLine("Theron", "Then what have I wasted my years learning?", "worried"),
        SupportDialogueLine("Sylvie", "Not wasted. Only incomplete. Now you learn the rest.", "reassuring"),
    ],
    mechanical_bonus="magic_power",
    bonus_amount=5,
)

# ═══════════════════════════════════════════════════════════════════════════
# SUPPORT CONVERSATION DATABASE
# ═══════════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════════
# PERCIVAL & HILDE / YSOLDE & THERON / BERTRAM & ARIA — migrated from
# story.py's StorySupportMoment (see story.py's class docstring for the
# full context on why these existed as a separate, unwired system).
# These 3 pairs had real written dialogue and real mechanical_bonus/
# bonus_amount data, but story.py's get_character_supports()/can_support()
# were only ever called by test_imports.py — nothing in the real game
# loop, so none of them affected combat. Migrated here, into the system
# combat.py's build_forecast() actually reads.
#
# Two bonus_type values needed correcting during migration, not just
# copying — combat.py's _OFFENSE_MAGIC_DMG_BONUS_TYPES/
# _DEFENSE_DMG_REDUCTION_TYPES recognize specific strings ("magic_power",
# "defense") that don't exactly match what story.py had ("magic",
# "defence" — British spelling, and the bare stat name rather than the
# bonus-type name). Copying those unchanged would have silently done
# nothing once wired in, same as every other unwired-bonus issue found
# this session. bonus_amount and every other field are unchanged.
#
# Intentionally shorter than the other conversations here (2 lines vs. 6)
# — story.py's version was a single scene, not a full C/B/A conversation,
# and padding it with invented additional dialogue isn't something this
# migration does.
# ═══════════════════════════════════════════════════════════════════════════

PERCIVAL_HILDE_C = SupportConversation(
    character_1_id=16,
    character_1_name="Percival",
    character_2_id=17,
    character_2_name="Hilde",
    rank=1,
    location="Camp - Forge",
    dialogue=[
        SupportDialogueLine("Percival", "You still send coin home. I've seen the letters.", "quiet"),
        SupportDialogueLine("Hilde", "Someone has to keep the forge standing. In case either of us wants a life to go back to.", "guarded"),
    ],
    mechanical_bonus="defense",  # was "defence" in story.py -- corrected to match combat.py's recognized bonus type
    bonus_amount=5,
)

YSOLDE_THERON_C = SupportConversation(
    character_1_id=18,
    character_1_name="Ysolde",
    character_2_id=4,
    character_2_name="Theron",
    rank=1,
    location="Camp - Study Tent",
    dialogue=[
        SupportDialogueLine("Ysolde", "Everyone says Fire is the weakest of the four. Wind, Water, Earth — all stronger.", "frustrated"),
        SupportDialogueLine("Theron", "Strength isn't the only thing worth mastering. But I understand why that answer doesn't satisfy you.", "patient"),
    ],
    mechanical_bonus="magic_power",  # was "magic" in story.py -- corrected to match combat.py's recognized bonus type (and gated to tome attacks only, same as every other magic_power entry)
    bonus_amount=3,
)

BERTRAM_ARIA_C = SupportConversation(
    character_1_id=21,
    character_1_name="Bertram",
    character_2_id=3,
    character_2_name="Aria",
    rank=1,
    location="Forest Edge",
    dialogue=[
        SupportDialogueLine("Bertram", "Earth doesn't rush. Neither should the people who wield it.", "calm"),
        SupportDialogueLine("Aria", "You sound like the old hunters back home. That's not an insult.", "warm"),
    ],
    mechanical_bonus="resistance",  # already matched combat.py's recognized bonus type as-is
    bonus_amount=5,
)


CONVERSATIONS = {
    (1, 2): {
        "C": ELENA_MARCUS_C,
        "B": ELENA_MARCUS_B,
        "A": ELENA_MARCUS_A,
    },
    (3, 4): {
        "C": ARIA_THERON_C,
        "B": ARIA_THERON_B,
    },
    (5, 8): {
        "C": LYRA_SYLVIE_C,
        "B": LYRA_SYLVIE_B,
    },
    (2, 7): {
        "C": MARCUS_GARRETT_C,
        "B": MARCUS_GARRETT_B,
    },
    # FIXED — was (6, 5), which get_conversation()'s tuple(sorted(...))
    # lookup could never match (sorted([6,5]) == (5,6), not (6,5)) —
    # found while migrating 3 new pairs in from story.py and checking key
    # sorting convention. get_support_bonuses() was unaffected (it
    # compares character ids as an unordered set, not via this dict), so
    # Kael/Lyra's combat bonus always worked; only looking up their
    # actual dialogue text via get_conversation()/get_all_conversations()
    # was broken, returning None regardless of argument order.
    (5, 6): {
        "C": KAEL_LYRA_C,
        "B": KAEL_LYRA_B,
    },
    # FIXED — was (9, 7), same unsorted-key bug as KAEL_LYRA above
    # (sorted([9,7]) == (7,9), not (9,7)) — caught by a regression test
    # added while migrating the 3 new pairs in from story.py.
    # get_support_bonuses() was unaffected for the same reason as before;
    # only get_conversation()/get_all_conversations() were broken.
    (7, 9): {
        "C": VERA_GARRETT_C,
        "B": VERA_GARRETT_B,
    },
    (3, 10): {
        "C": ARIA_COLE_C,
    },
    (4, 8): {
        "C": THERON_SYLVIE_C,
    },
    (16, 17): {
        "C": PERCIVAL_HILDE_C,
    },
    (4, 18): {
        "C": YSOLDE_THERON_C,
    },
    (3, 21): {
        "C": BERTRAM_ARIA_C,
    },
}


def get_conversation(char_id_1: int, char_id_2: int, rank: str):
    """Get specific support conversation"""
    key = tuple(sorted([char_id_1, char_id_2]))
    if key in CONVERSATIONS:
        return CONVERSATIONS[key].get(rank)
    return None


def get_all_conversations(char_id_1: int, char_id_2: int):
    """Get all support conversations between two characters"""
    key = tuple(sorted([char_id_1, char_id_2]))
    return CONVERSATIONS.get(key, {})


def get_all_supports() -> list:
    """
    Return all support conversations as a flat list.
    
    This collects all individual support conversations from the CONVERSATIONS dict
    and returns them as a single list for easy iteration.
    
    Returns:
        List of all SupportConversation objects defined in the game
    
    Example:
        all_supports = get_all_supports()
        for support in all_supports:
            print(f"{support.character_1_name} ↔ {support.character_2_name}")
    """
    supports = []
    for pair_dict in CONVERSATIONS.values():
        for support in pair_dict.values():
            supports.append(support)
    return supports


# ═══════════════════════════════════════════════════════════════════════════
# ALL_SUPPORTS - Unified list of all support conversations
# ═══════════════════════════════════════════════════════════════════════════
# This is populated at module load time for easy access by tests and other systems
ALL_SUPPORTS = get_all_supports()


def get_support_bonuses(char_id_1: int, char_id_2: int, achieved_tier: int) -> list[tuple[str, int]]:
    """
    FIX (Gap #11 finding): support conversations define a real
    `mechanical_bonus`/`bonus_amount` per rank, but nothing in the codebase
    ever looked them up — combat.py's build_forecast() had zero
    awareness that supports existed. Confirmed directly: two otherwise-
    identical units produced byte-identical combat forecasts with or without
    a maxed support rank between them.

    This function is the missing lookup: given two character ids and the
    support rank currently achieved between them (1=C, 2=B, 3=A), return
    every (mechanical_bonus, bonus_amount) pair unlocked so far.

    Cumulative by design (Fire-Emblem-style support trees: reaching B
    includes C's bonus, reaching A includes both) — this matches how rank
    is modeled elsewhere (rank is a ladder, not a single active tier), but
    is a design assumption this file cannot independently confirm without
    units.py's SupportTier semantics; flag if that's wrong.

    Args:
        char_id_1, char_id_2: the two characters' roster ids (order doesn't
            matter; matched against CONVERSATIONS the same way get_conversation() does).
        achieved_tier: highest support rank reached between them so far
            (0 = no support yet, 1 = C, 2 = C+B, 3 = C+B+A).

    Returns:
        List of (mechanical_bonus, bonus_amount) tuples, one per unlocked
        rank. Empty list if no support exists or achieved_tier <= 0.

    Example:
        for bonus_type, amount in get_support_bonuses(1, 2, achieved_tier=2):
            print(f"{bonus_type}: +{amount}")   # crit_chance: +5, accuracy: +10
    """
    if achieved_tier <= 0:
        return []

    pair_key = {char_id_1, char_id_2}
    bonuses = []
    for support in ALL_SUPPORTS:
        if {support.character_1_id, support.character_2_id} != pair_key:
            continue
        if support.rank <= achieved_tier:
            bonuses.append((support.mechanical_bonus, support.bonus_amount))
    return bonuses
