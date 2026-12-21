"""
support_conversations.py - Character dialogue in support conversations

Plain spoken English in each character's own voice. Contractions are fine;
Garrett and Sylvie speak a little more formally than the rest.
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
        SupportDialogueLine("Elena", "Marcus, you've seen more than one war.", "neutral"),
        SupportDialogueLine("Marcus", "More than I care to count, my lady.", "thoughtful"),
        SupportDialogueLine("Elena", "Then you know what we're up against. Can we win?", "determined"),
        SupportDialogueLine("Marcus", "If we hold together. Soldiers will follow a leader they trust.", "confident"),
        SupportDialogueLine("Elena", "And do they trust me?", "uncertain"),
        SupportDialogueLine("Marcus", "They will. You fight beside them, not behind them.", "approving"),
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
        SupportDialogueLine("Marcus", "Your father's armor suits you.", "neutral"),
        SupportDialogueLine("Elena", "It suited him. I'm only borrowing it.", "sad"),
        SupportDialogueLine("Marcus", "He was a good man. A fair commander.", "respectful"),
        SupportDialogueLine("Elena", "He died in the last war. I was still a child.", "sorrowful"),
        SupportDialogueLine("Marcus", "Aye. I knew him.", "quiet"),
        SupportDialogueLine("Elena", "Did he... did he die well?", "hopeful"),
        SupportDialogueLine("Marcus", "He died keeping others alive. That's about as well as anyone can.", "gentle"),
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
        SupportDialogueLine("Elena", "You've taught me a great deal, Marcus.", "grateful"),
        SupportDialogueLine("Marcus", "All I did was remind you. You had the courage already.", "humble"),
        SupportDialogueLine("Elena", "Courage? I'm terrified every single day.", "honest"),
        SupportDialogueLine("Marcus", "Courage is doing it anyway. And you do.", "sincere"),
        SupportDialogueLine("Elena", "Without you, we'd have fallen at Ashford.", "determined"),
        SupportDialogueLine("Marcus", "We're still standing because you won't let us fall.", "protective"),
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
        SupportDialogueLine("Aria", "Your magic comes out of books, not out of the land.", "neutral"),
        SupportDialogueLine("Theron", "True. The academy taught me, not the woods.", "defensive"),
        SupportDialogueLine("Aria", "So why aren't you with your academy folk?", "curious"),
        SupportDialogueLine("Theron", "There is no academy now. The war took it.", "sad"),
        SupportDialogueLine("Aria", "Oh. So you've lost your home too.", "understanding"),
        SupportDialogueLine("Theron", "You grew up alone in Darkwood. I grew up behind stone walls.", "reflective"),
        SupportDialogueLine("Aria", "And now we're both a long way from where we started.", "acknowledging"),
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
    location="At rest",
    dialogue=[
        SupportDialogueLine("Theron", "Teach me Darkwood. How do you read a forest?", "eager"),
        SupportDialogueLine("Aria", "Are you serious, or making fun of me?", "suspicious"),
        SupportDialogueLine("Theron", "Quite serious. Magic and nature aren't as far apart as you'd think.", "sincere"),
        SupportDialogueLine("Aria", "Fire consumes. Wind carries. Water flows. Earth holds.", "teaching"),
        SupportDialogueLine("Theron", "So my fire tome is only repeating what the forest already knows.", "wonder"),
        SupportDialogueLine("Aria", "Now you're starting to see it.", "approving"),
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
        SupportDialogueLine("Lyra", "I heal them so they can go out and kill again.", "troubled"),
        SupportDialogueLine("Sylvie", "And now you wonder what you're for.", "understanding"),
        SupportDialogueLine("Lyra", "We're taught to preserve life. I'm preserving killers.", "conflicted"),
        SupportDialogueLine("Sylvie", "Saving a life isn't the same as deciding what's done with it.", "wise"),
        SupportDialogueLine("Lyra", "So what they do isn't my fault?", "seeking"),
        SupportDialogueLine("Sylvie", "All you answer for, child, is the mercy you show them.", "gentle"),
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
        SupportDialogueLine("Lyra", "Since I was small. I never knew anything else.", "humble"),
        SupportDialogueLine("Sylvie", "I served it too, when I was young. Before I understood.", "distant"),
        SupportDialogueLine("Lyra", "Understood what, teacher?", "questioning"),
        SupportDialogueLine("Sylvie", "That you won't find the Light in a temple. It's in people.", "profound"),
        SupportDialogueLine("Lyra", "Then how do I see it?", "seeking"),
        SupportDialogueLine("Sylvie", "Look them in the eye while you heal them. You'll see.", "knowing"),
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
        SupportDialogueLine("Garrett", "Your armor has seen a great deal of fighting.", "observant"),
        SupportDialogueLine("Marcus", "Every dent is a day I lived through.", "weathered"),
        SupportDialogueLine("Garrett", "I have yet to be truly tested.", "uncertain"),
        SupportDialogueLine("Marcus", "You will be, soon enough. War's a quick teacher.", "frank"),
        SupportDialogueLine("Garrett", "I fear I will not be ready for it.", "vulnerable"),
        SupportDialogueLine("Marcus", "Nobody's ever ready. You learn as you go.", "practical"),
        SupportDialogueLine("Garrett", "How do you keep from faltering?", "earnest"),
        SupportDialogueLine("Marcus", "I don't. I just get up again.", "resolute"),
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
        SupportDialogueLine("Garrett", "I killed three men. I do not feel well at all.", "shaken"),
        SupportDialogueLine("Marcus", "Good. It means you're still a man and not just a sword.", "serious"),
        SupportDialogueLine("Garrett", "Should I not feel relieved?", "confused"),
        SupportDialogueLine("Marcus", "Maybe. Just never feel nothing. The day you feel nothing, you're lost.", "grave"),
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
        SupportDialogueLine("Lyra", "You shouldn't be helping yourself to our supplies.", "stern"),
        SupportDialogueLine("Kael", "I only took what I needed.", "defensive"),
        SupportDialogueLine("Lyra", "It's still stealing, whatever the reason.", "moral"),
        SupportDialogueLine("Kael", "Easy to say when you've got a home.", "bitter"),
        SupportDialogueLine("Lyra", "You've got one now. With us.", "compassionate"),
        SupportDialogueLine("Kael", "Don't believe that yet.", "guarded"),
        SupportDialogueLine("Lyra", "Then I suppose I'll have to show you.", "determined"),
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
    location="Rest day",
    dialogue=[
        SupportDialogueLine("Kael", "You don't watch me like the others do.", "observant"),
        SupportDialogueLine("Lyra", "Should I?", "calm"),
        SupportDialogueLine("Kael", "I'm a thief. You're too trusting.", "wary"),
        SupportDialogueLine("Lyra", "I see who you are now, not who you were.", "gentle"),
        SupportDialogueLine("Kael", "That's daft. I'm still a thief.", "self-deprecating"),
        SupportDialogueLine("Lyra", "Then don't steal anything. That will do.", "simple"),
        SupportDialogueLine("Kael", "...Might do, at that.", "hopeful"),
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
        SupportDialogueLine("Garrett", "Not a week ago you were wearing their colors.", "cautious"),
        SupportDialogueLine("Vera", "I was. I did as I was ordered.", "honest"),
        SupportDialogueLine("Garrett", "And how do we know you are not still doing so?", "suspicious"),
        SupportDialogueLine("Vera", "You don't. Trust has to be earned.", "frank"),
        SupportDialogueLine("Garrett", "Will you earn it?", "testing"),
        SupportDialogueLine("Vera", "I'll try. It's all I have to offer.", "sincere"),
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
        SupportDialogueLine("Vera", "Tomorrow we face my old commanders.", "grim"),
        SupportDialogueLine("Garrett", "Does that trouble you?", "concerned"),
        SupportDialogueLine("Vera", "It does. But they're in the wrong. You've shown me that.", "resolved"),
        SupportDialogueLine("Garrett", "How have I?", "wondering"),
        SupportDialogueLine("Vera", "You fight to protect people. They fight to rule them. It's not a hard difference to see.", "certain"),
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
        SupportDialogueLine("Cole", "You go through these trees like you're one of them.", "admiring"),
        SupportDialogueLine("Aria", "I grew up here. This is home.", "peaceful"),
        SupportDialogueLine("Cole", "I grew up out on the borderlands. All open sky and wind.", "nostalgic"),
        SupportDialogueLine("Aria", "And yet here you are, a long way from it.", "observant"),
        SupportDialogueLine("Cole", "I'm looking for my sister. Someone took her.", "troubled"),
        SupportDialogueLine("Aria", "Then we're both looking for something we lost.", "understanding"),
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
        SupportDialogueLine("Theron", "You taught once, didn't you?", "respectful"),
        SupportDialogueLine("Sylvie", "I did. Until I found out where teaching stops.", "distant"),
        SupportDialogueLine("Theron", "And where does it stop?", "curious"),
        SupportDialogueLine("Sylvie", "Some things you can't get from a book. Only from living.", "wise"),
        SupportDialogueLine("Theron", "Then what have I wasted all those years on?", "worried"),
        SupportDialogueLine("Sylvie", "Nothing wasted. Only unfinished. Now you learn the rest.", "reassuring"),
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
    location="The forge",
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
    location="The study tent",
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
    location="Edge of the woods",
    dialogue=[
        SupportDialogueLine("Bertram", "Earth doesn't rush. Neither should the people who wield it.", "calm"),
        SupportDialogueLine("Aria", "You sound like the old hunters back home. That's not an insult.", "warm"),
    ],
    mechanical_bonus="resistance",  # already matched combat.py's recognized bonus type as-is
    bonus_amount=5,
)


IRIS_DIMITRI_C = SupportConversation(
    character_1_id=11,
    character_1_name="Iris",
    character_2_id=14,
    character_2_name="Dimitri",
    rank=1,
    location="After drills",
    dialogue=[
        SupportDialogueLine("Iris", "You keep flexing your left hand. Does it hurt?", "concerned"),
        SupportDialogueLine("Dimitri", "It's nothing. An old break.", "guarded"),
        SupportDialogueLine("Iris", "Old breaks ache in the cold. Let me wrap it.", "earnest"),
        SupportDialogueLine("Dimitri", "There are people worse off than me. See to them.", "quiet"),
        SupportDialogueLine("Iris", "I did. You're the last one. You're always the last one.", "gentle"),
        SupportDialogueLine("Dimitri", "...All right. Not too tight, please.", "sheepish"),
    ],
    mechanical_bonus="defense",
    bonus_amount=1,
)

IRIS_DIMITRI_B = SupportConversation(
    character_1_id=11,
    character_1_name="Iris",
    character_2_id=14,
    character_2_name="Dimitri",
    rank=2,
    location="Tent flap at dawn",
    dialogue=[
        SupportDialogueLine("Iris", "I made you something for that hand. It's only a strip of sheepskin.", "shy"),
        SupportDialogueLine("Dimitri", "You remembered it was the left.", "surprised"),
        SupportDialogueLine("Iris", "I remember what people tell me. Even when they mumble it.", "warm"),
        SupportDialogueLine("Dimitri", "I do mumble. People expect a man my size to boom.", "honest"),
        SupportDialogueLine("Iris", "You don't have to boom at me.", "warm"),
        SupportDialogueLine("Dimitri", "No. I think that's why I keep coming back.", "quiet"),
    ],
    mechanical_bonus="resistance",
    bonus_amount=3,
)

COLE_VICTOR_C = SupportConversation(
    character_1_id=10,
    character_1_name="Cole",
    character_2_id=12,
    character_2_name="Victor",
    rank=1,
    location="River crossing watch",
    dialogue=[
        SupportDialogueLine("Cole", "You've been staring at that ridge for an hour. See something?", "curious"),
        SupportDialogueLine("Victor", "A branch moved.", "neutral"),
        SupportDialogueLine("Cole", "A branch. I'd have said a deer. I know deer.", "playful"),
        SupportDialogueLine("Victor", "You hunted?", "neutral"),
        SupportDialogueLine("Cole", "Since I was eight. Then I guided rich men into the hills to miss things.", "cheerful"),
        SupportDialogueLine("Victor", "Hm. Then watch the ridge with me.", "approving"),
    ],
    mechanical_bonus="accuracy",
    bonus_amount=5,
)

COLE_VICTOR_B = SupportConversation(
    character_1_id=10,
    character_1_name="Cole",
    character_2_id=12,
    character_2_name="Victor",
    rank=2,
    location="Before first light",
    dialogue=[
        SupportDialogueLine("Cole", "People tell a story about you holding a bridge on your own.", "curious"),
        SupportDialogueLine("Victor", "There were five of us.", "quiet"),
        SupportDialogueLine("Cole", "The story says one.", "surprised"),
        SupportDialogueLine("Victor", "The story didn't carry the other four home.", "heavy"),
        SupportDialogueLine("Cole", "Tell me their names sometime. I'll tell it right.", "sincere"),
        SupportDialogueLine("Victor", "...Sit down. It's a long morning.", "grateful"),
    ],
    mechanical_bonus="crit_chance",
    bonus_amount=4,
)

CELESTE_OSGOOD_C = SupportConversation(
    character_1_id=13,
    character_1_name="Celeste",
    character_2_id=19,
    character_2_name="Osgood",
    rank=1,
    location="Behind the supply tent",
    dialogue=[
        SupportDialogueLine("Celeste", "You cast like someone who learned the hard way.", "curious"),
        SupportDialogueLine("Osgood", "Wind doesn't wait for you to find a teacher.", "wry"),
        SupportDialogueLine("Celeste", "No. It doesn't.", "quiet"),
        SupportDialogueLine("Osgood", "You hold yours back. Every time, right at the end.", "observant"),
        SupportDialogueLine("Celeste", "Better too little than too much.", "guarded"),
        SupportDialogueLine("Osgood", "Somebody got hurt, then. You don't have to say who.", "gentle"),
    ],
    mechanical_bonus="magic_power",
    bonus_amount=2,
)

CELESTE_OSGOOD_B = SupportConversation(
    character_1_id=13,
    character_1_name="Celeste",
    character_2_id=19,
    character_2_name="Osgood",
    rank=2,
    location="By the cook fire",
    dialogue=[
        SupportDialogueLine("Osgood", "You're still pulling your spells short.", "frank"),
        SupportDialogueLine("Celeste", "You said I didn't have to talk about it.", "wary"),
        SupportDialogueLine("Osgood", "You don't. I'm talking about your elbow. It locks.", "patient"),
        SupportDialogueLine("Celeste", "My elbow.", "surprised"),
        SupportDialogueLine("Osgood", "Let it follow through. If it runs wild, I'll catch the wind.", "steady"),
        SupportDialogueLine("Celeste", "Stand close, then. Closer than that.", "hopeful"),
    ],
    mechanical_bonus="evasion",
    bonus_amount=5,
)

KAEL_SENNA_C = SupportConversation(
    character_1_id=6,
    character_1_name="Kael",
    character_2_id=15,
    character_2_name="Senna",
    rank=1,
    location="At the horse lines",
    dialogue=[
        SupportDialogueLine("Kael", "You watch people like they're purses.", "suspicious"),
        SupportDialogueLine("Senna", "Some of them are.", "teasing"),
        SupportDialogueLine("Kael", "You know every way out of this camp. I watched you count them.", "sharp"),
        SupportDialogueLine("Senna", "So you were watching me count. Should I be flattered?", "teasing"),
        SupportDialogueLine("Kael", "You should be worried. I don't trust people who smile that easily.", "stern"),
        SupportDialogueLine("Senna", "Good. Keep that up. It'll keep you alive.", "serious"),
    ],
    mechanical_bonus="evasion",
    bonus_amount=5,
)

KAEL_SENNA_B = SupportConversation(
    character_1_id=6,
    character_1_name="Kael",
    character_2_id=15,
    character_2_name="Senna",
    rank=2,
    location="Behind the cook tent",
    dialogue=[
        SupportDialogueLine("Kael", "Here. Half a loaf. Don't ask where it came from.", "gruff"),
        SupportDialogueLine("Senna", "You're sharing. With someone you don't trust.", "surprised"),
        SupportDialogueLine("Kael", "I trust you to be hungry.", "wry"),
        SupportDialogueLine("Senna", "That's the most honest thing anyone's said to me all month.", "soft"),
        SupportDialogueLine("Kael", "If you're going to run, tell me first.", "serious"),
        SupportDialogueLine("Senna", "If I run, you're coming. You're too nosy to leave behind.", "warm"),
    ],
    mechanical_bonus="crit_chance",
    bonus_amount=4,
)

MERROW_BERTRAM_C = SupportConversation(
    character_1_id=20,
    character_1_name="Merrow",
    character_2_id=21,
    character_2_name="Bertram",
    rank=1,
    location="After patrol",
    dialogue=[
        SupportDialogueLine("Merrow", "You've sat on that rock so long I took you for part of it.", "teasing"),
        SupportDialogueLine("Bertram", "It's a good rock.", "calm"),
        SupportDialogueLine("Merrow", "On the coast we'd say you were waiting for the tide.", "curious"),
        SupportDialogueLine("Bertram", "Quarry work is mostly waiting. The stone shows you where to split it.", "patient"),
        SupportDialogueLine("Merrow", "So you listen first. The sea taught me that one.", "warm"),
        SupportDialogueLine("Bertram", "Took me half my life. You're quick.", "approving"),
    ],
    mechanical_bonus="resistance",
    bonus_amount=3,
)

MERROW_BERTRAM_B = SupportConversation(
    character_1_id=20,
    character_1_name="Merrow",
    character_2_id=21,
    character_2_name="Bertram",
    rank=2,
    location="By the river at dawn",
    dialogue=[
        SupportDialogueLine("Merrow", "Your hands are in a state. Put them in the water.", "frank"),
        SupportDialogueLine("Bertram", "That's quarry work. Water won't shift it.", "doubtful"),
        SupportDialogueLine("Merrow", "Water shifted half the coast.", "dry"),
        SupportDialogueLine("Bertram", "...Can't argue with that.", "amused"),
        SupportDialogueLine("Merrow", "Hold still. Do they always ache like this?", "concerned"),
        SupportDialogueLine("Bertram", "Since before the war. Nobody's asked till now.", "quiet"),
    ],
    mechanical_bonus="magic_power",
    bonus_amount=2,
)

LYRA_IRIS_C = SupportConversation(
    character_1_id=5,
    character_1_name="Lyra",
    character_2_id=11,
    character_2_name="Iris",
    rank=1,
    location="The healers' tent",
    dialogue=[
        SupportDialogueLine("Lyra", "You're binding that too tight. His fingers will go numb.", "gentle"),
        SupportDialogueLine("Iris", "I didn't want it slipping. My last one fell off.", "worried"),
        SupportDialogueLine("Lyra", "Mine fell off for a whole year.", "rueful"),
        SupportDialogueLine("Iris", "Really? Yours?", "surprised"),
        SupportDialogueLine("Lyra", "Really. Leave room for two fingers, then tie it.", "patient"),
        SupportDialogueLine("Iris", "Two fingers. Like this? Oh. That's much better.", "pleased"),
    ],
    mechanical_bonus="resistance",
    bonus_amount=3,
)

LYRA_IRIS_B = SupportConversation(
    character_1_id=5,
    character_1_name="Lyra",
    character_2_id=11,
    character_2_name="Iris",
    rank=2,
    location="Late at the campfire",
    dialogue=[
        SupportDialogueLine("Lyra", "I forgot to eat again. Did you?", "tired"),
        SupportDialogueLine("Iris", "I saved you half of mine.", "gentle"),
        SupportDialogueLine("Lyra", "Keep it. You've been on your feet all day.", "firm"),
        SupportDialogueLine("Iris", "So have you. And you told me to look after people.", "stubborn"),
        SupportDialogueLine("Lyra", "I meant the wounded.", "wry"),
        SupportDialogueLine("Iris", "You're swaying. That counts. Eat the bread, Lyra.", "determined"),
    ],
    mechanical_bonus="crit_defense",
    bonus_amount=3,
)

MARCUS_DIMITRI_C = SupportConversation(
    character_1_id=2,
    character_1_name="Marcus",
    character_2_id=14,
    character_2_name="Dimitri",
    rank=1,
    location="Beside the supply tent",
    dialogue=[
        SupportDialogueLine("Marcus", "You've not touched your bread.", "observant"),
        SupportDialogueLine("Dimitri", "My helmet strap has rubbed my jaw raw. Chewing is slow.", "sheepish"),
        SupportDialogueLine("Marcus", "Let me see that buckle. You've got it two holes too tight.", "firm"),
        SupportDialogueLine("Dimitri", "I can manage a buckle, sir.", "stiff"),
        SupportDialogueLine("Marcus", "I've seen good men call that discipline. Then they fell over.", "dry"),
        SupportDialogueLine("Dimitri", "...Two holes looser, then.", "relieved"),
    ],
    mechanical_bonus="crit_defense",
    bonus_amount=3,
)

MARCUS_DIMITRI_B = SupportConversation(
    character_1_id=2,
    character_1_name="Marcus",
    character_2_id=14,
    character_2_name="Dimitri",
    rank=2,
    location="At the edge of camp",
    dialogue=[
        SupportDialogueLine("Dimitri", "May I ask you something? You've led people for years.", "hesitant"),
        SupportDialogueLine("Marcus", "Ask.", "calm"),
        SupportDialogueLine("Dimitri", "They follow me without being told. I don't know why. It frightens me.", "honest"),
        SupportDialogueLine("Marcus", "Good. The ones it doesn't frighten are the ones I worry about.", "fatherly"),
        SupportDialogueLine("Dimitri", "Does it ever stop?", "quiet"),
        SupportDialogueLine("Marcus", "No. But you'll sleep better if you share it. Come and find me.", "warm"),
    ],
    mechanical_bonus="defense",
    bonus_amount=2,
)

ARIA_COLE_B = SupportConversation(
    character_1_id=3,
    character_1_name="Aria",
    character_2_id=10,
    character_2_name="Cole",
    rank=2,
    location="Up on the ridge",
    dialogue=[
        SupportDialogueLine("Cole", "Found you a spot up here. The wind drops and you can see the whole ford.", "cheerful"),
        SupportDialogueLine("Aria", "You've been scouting for me?", "surprised"),
        SupportDialogueLine("Cole", "I scout for everybody. I just took extra care with yours.", "warm"),
        SupportDialogueLine("Aria", "I usually shoot alone.", "guarded"),
        SupportDialogueLine("Cole", "I know. I'll sit far enough off that you can pretend.", "gentle"),
        SupportDialogueLine("Aria", "...Not that far. Bring your quiver.", "warm"),
    ],
    mechanical_bonus="accuracy",
    bonus_amount=5,
)

THERON_SYLVIE_B = SupportConversation(
    character_1_id=4,
    character_1_name="Theron",
    character_2_id=8,
    character_2_name="Sylvie",
    rank=2,
    location="Around the campfire",
    dialogue=[
        SupportDialogueLine("Sylvie", "You were writing very late last night.", "shrewd"),
        SupportDialogueLine("Theron", "A list of things I don't know yet.", "stiff"),
        SupportDialogueLine("Sylvie", "And how long is it?", "dry"),
        SupportDialogueLine("Theron", "Four pages. It was one before you called me unfinished.", "honest"),
        SupportDialogueLine("Sylvie", "Good. When it reaches five, you may start teaching.", "pleased"),
        SupportDialogueLine("Theron", "That seems backwards.", "confused"),
        SupportDialogueLine("Sylvie", "It seemed so to me, too. Bring me page five.", "warm"),
    ],
    mechanical_bonus="resistance",
    bonus_amount=3,
)

PERCIVAL_HILDE_B = SupportConversation(
    character_1_id=16,
    character_1_name="Percival",
    character_2_id=17,
    character_2_name="Hilde",
    rank=2,
    location="At the field forge",
    dialogue=[
        SupportDialogueLine("Hilde", "I fixed the edge on your sword. It was a disgrace.", "blunt"),
        SupportDialogueLine("Percival", "You stayed up for that?", "surprised"),
        SupportDialogueLine("Hilde", "Couldn't sleep. I was thinking about my forge.", "quiet"),
        SupportDialogueLine("Percival", "Thinking you should've stayed?", "careful"),
        SupportDialogueLine("Hilde", "Thinking the roof leaks and there's nobody to patch it.", "worried"),
        SupportDialogueLine("Percival", "I'm fair with a roof. After all this.", "steady"),
        SupportDialogueLine("Hilde", "Don't say after unless you mean it.", "guarded"),
        SupportDialogueLine("Percival", "I mean it.", "sincere"),
    ],
    mechanical_bonus="weapon_might",
    bonus_amount=2,
)

THERON_YSOLDE_B = SupportConversation(
    character_1_id=4,
    character_1_name="Theron",
    character_2_id=18,
    character_2_name="Ysolde",
    rank=2,
    location="The watch fire",
    dialogue=[
        SupportDialogueLine("Ysolde", "I've been burning practice targets at night.", "defiant"),
        SupportDialogueLine("Theron", "I saw the scorch marks.", "calm"),
        SupportDialogueLine("Ysolde", "And you didn't say anything? I thought you'd call it showing off.", "surprised"),
        SupportDialogueLine("Theron", "Showing off needs an audience. You were working.", "patient"),
        SupportDialogueLine("Ysolde", "Nobody's ever called it work before.", "quiet"),
        SupportDialogueLine("Theron", "Then tonight I'll bring a bucket of water and watch you work.", "warm"),
    ],
    mechanical_bonus="crit_chance",
    bonus_amount=4,
)

BERTRAM_ARIA_B = SupportConversation(
    character_1_id=21,
    character_1_name="Bertram",
    character_2_id=3,
    character_2_name="Aria",
    rank=2,
    location="The riverbank",
    dialogue=[
        SupportDialogueLine("Bertram", "Your left boot's split at the seam.", "calm"),
        SupportDialogueLine("Aria", "You noticed that?", "surprised"),
        SupportDialogueLine("Bertram", "I watch the ground. Boots happen to be on it.", "plain"),
        SupportDialogueLine("Aria", "Leave it. I'll manage.", "guarded"),
        SupportDialogueLine("Bertram", "You could. Or you could sit five minutes while I stitch it.", "patient"),
        SupportDialogueLine("Aria", "...The old hunters would've said that. Five minutes.", "warm"),
    ],
    mechanical_bonus="defense",
    bonus_amount=2,
)

ARIA_THERON_A = SupportConversation(
    character_1_id=3,
    character_1_name="Aria",
    character_2_id=4,
    character_2_name="Theron",
    rank=3,
    location="The ridge at dusk",
    dialogue=[
        SupportDialogueLine("Theron", "Wind from the east. Birds gone quiet. Rain by nightfall.", "careful"),
        SupportDialogueLine("Aria", "Who taught you that?", "surprised"),
        SupportDialogueLine("Theron", "You did. You were very patient about it, in places.", "wry"),
        SupportDialogueLine("Aria", "I shouted at you.", "flat"),
        SupportDialogueLine("Theron", "In other places.", "warm"),
        SupportDialogueLine("Aria", "I used to hunt alone. I liked it.", "quiet"),
        SupportDialogueLine("Theron", "And now?", "gentle"),
        SupportDialogueLine("Aria", "Now I'd rather hear you get it wrong than not hear you.", "honest"),
    ],
    mechanical_bonus="accuracy",
    bonus_amount=5,
)

LYRA_SYLVIE_A = SupportConversation(
    character_1_id=5,
    character_1_name="Lyra",
    character_2_id=8,
    character_2_name="Sylvie",
    rank=3,
    location="By the campfire",
    dialogue=[
        SupportDialogueLine("Lyra", "I looked them in the eye today. All of them.", "quiet"),
        SupportDialogueLine("Sylvie", "And what did you see?", "curious"),
        SupportDialogueLine("Lyra", "A boy who wanted his mother. A man cross about his boot.", "moved"),
        SupportDialogueLine("Sylvie", "People, then.", "gentle"),
        SupportDialogueLine("Lyra", "People. I don't think I can stop seeing it now.", "honest"),
        SupportDialogueLine("Sylvie", "No, you can't. I am sorry for that, and not sorry at all.", "warm"),
        SupportDialogueLine("Lyra", "Will you still teach me when the war's over?", "hopeful"),
        SupportDialogueLine("Sylvie", "Child, I retired once. I was very bad at it.", "dry"),
    ],
    mechanical_bonus="crit_defense",
    bonus_amount=3,
)

MARCUS_GARRETT_A = SupportConversation(
    character_1_id=2,
    character_1_name="Marcus",
    character_2_id=7,
    character_2_name="Garrett",
    rank=3,
    location="The last watch",
    dialogue=[
        SupportDialogueLine("Garrett", "I dreamed about those three men again.", "subdued"),
        SupportDialogueLine("Marcus", "You will. For a while.", "calm"),
        SupportDialogueLine("Garrett", "I still got up this morning. I am not sure that counts.", "honest"),
        SupportDialogueLine("Marcus", "It counts. It's most of it.", "firm"),
        SupportDialogueLine("Garrett", "You told me you don't keep from faltering. You just get up.", "earnest"),
        SupportDialogueLine("Marcus", "Did I? Sounds wiser than I am.", "wry"),
        SupportDialogueLine("Garrett", "When your knees give out, sir, I'll be the one who gets you up.", "loyal"),
        SupportDialogueLine("Marcus", "Mind you do. They're not far off.", "warm"),
    ],
    mechanical_bonus="defense",
    bonus_amount=2,
)

KAEL_LYRA_A = SupportConversation(
    character_1_id=6,
    character_1_name="Kael",
    character_2_id=5,
    character_2_name="Lyra",
    rank=3,
    location="Camp fire at dusk",
    dialogue=[
        SupportDialogueLine("Kael", "Forty days. I haven't lifted a thing.", "gruff"),
        SupportDialogueLine("Lyra", "You've been counting?", "surprised"),
        SupportDialogueLine("Kael", "Don't make a fuss. It's mostly bread I haven't taken.", "defensive"),
        SupportDialogueLine("Lyra", "You stopped. That's no small thing.", "proud"),
        SupportDialogueLine("Kael", "So what happens to me when the war's over?", "serious"),
        SupportDialogueLine("Lyra", "I'll have a door that needs a lock, and someone who knows locks.", "warm"),
        SupportDialogueLine("Kael", "You'd trust me with the keys?", "doubtful"),
        SupportDialogueLine("Lyra", "You've had the key to the medicine chest since last week.", "gentle"),
    ],
    mechanical_bonus="evasion",
    bonus_amount=5,
)

VERA_GARRETT_A = SupportConversation(
    character_1_id=9,
    character_1_name="Vera",
    character_2_id=7,
    character_2_name="Garrett",
    rank=3,
    location="Before the march",
    dialogue=[
        SupportDialogueLine("Vera", "After all this, where will you go?", "curious"),
        SupportDialogueLine("Garrett", "Home, for a while. My family will expect it.", "formal"),
        SupportDialogueLine("Vera", "Mine won't. Half of them call me a traitor.", "bitter"),
        SupportDialogueLine("Garrett", "Then come to mine.", "steady"),
        SupportDialogueLine("Vera", "Your family would seat an enemy knight at their table?", "surprised"),
        SupportDialogueLine("Garrett", "I will tell them what you did. They will seat you at the head of it.", "certain"),
        SupportDialogueLine("Vera", "I said I'd earn your trust. Have I?", "quiet"),
        SupportDialogueLine("Garrett", "Some time ago. I should have told you.", "sincere"),
    ],
    mechanical_bonus="defense",
    bonus_amount=2,
)

ARIA_COLE_A = SupportConversation(
    character_1_id=3,
    character_1_name="Aria",
    character_2_id=10,
    character_2_name="Cole",
    rank=3,
    location="Overlooking the ford",
    dialogue=[
        SupportDialogueLine("Cole", "When this is done, I want my sister to meet you.", "hopeful"),
        SupportDialogueLine("Aria", "Me? I'm no good with people.", "guarded"),
        SupportDialogueLine("Cole", "She might not be either, after all she's been through.", "quiet"),
        SupportDialogueLine("Aria", "You sound sure there'll be an after.", "careful"),
        SupportDialogueLine("Cole", "Have to be. Somebody ought to get to have one.", "earnest"),
        SupportDialogueLine("Aria", "Then I'll come. Don't make it a crowd.", "determined"),
        SupportDialogueLine("Cole", "And after that?", "gentle"),
        SupportDialogueLine("Aria", "After that, you can stop sitting so far off.", "warm"),
    ],
    mechanical_bonus="crit_chance",
    bonus_amount=5,
)

THERON_SYLVIE_A = SupportConversation(
    character_1_id=4,
    character_1_name="Theron",
    character_2_id=8,
    character_2_name="Sylvie",
    rank=3,
    location="Watch fire before dawn",
    dialogue=[
        SupportDialogueLine("Sylvie", "I saw you writing again.", "shrewd"),
        SupportDialogueLine("Theron", "Page five.", "quiet"),
        SupportDialogueLine("Sylvie", "Ah. And what do you still not know?", "interested"),
        SupportDialogueLine("Theron", "How to teach someone who thinks they know it already.", "honest"),
        SupportDialogueLine("Sylvie", "Nobody knows that. I taught for thirty years and guessed.", "dry"),
        SupportDialogueLine("Theron", "That is not very encouraging.", "stiff"),
        SupportDialogueLine("Sylvie", "You were that someone. How do you think I did?", "warm"),
        SupportDialogueLine("Theron", "Rather well. I'd like to try it, if you'll stay and watch.", "moved"),
    ],
    mechanical_bonus="magic_power",
    bonus_amount=2,
)

PERCIVAL_HILDE_A = SupportConversation(
    character_1_id=16,
    character_1_name="Percival",
    character_2_id=17,
    character_2_name="Hilde",
    rank=3,
    location="The forge at dusk",
    dialogue=[
        SupportDialogueLine("Percival", "I've been saving nails.", "plain"),
        SupportDialogueLine("Hilde", "Nails.", "flat"),
        SupportDialogueLine("Percival", "For the roof. Sixty so far. Good ones.", "proud"),
        SupportDialogueLine("Hilde", "You're collecting nails in the middle of a war.", "amazed"),
        SupportDialogueLine("Percival", "You told me not to say after unless I meant it.", "steady"),
        SupportDialogueLine("Hilde", "I did say that.", "quiet"),
        SupportDialogueLine("Percival", "So. Sixty nails.", "sincere"),
        SupportDialogueLine("Hilde", "...Make it eighty. The shed leaks too.", "warm"),
    ],
    mechanical_bonus="weapon_might",
    bonus_amount=1,
)

THERON_YSOLDE_A = SupportConversation(
    character_1_id=4,
    character_1_name="Theron",
    character_2_id=18,
    character_2_name="Ysolde",
    rank=3,
    location="At the edge of camp",
    dialogue=[
        SupportDialogueLine("Ysolde", "I can hold it steady now. Watch.", "proud"),
        SupportDialogueLine("Theron", "I've been watching. For weeks.", "calm"),
        SupportDialogueLine("Ysolde", "And?", "eager"),
        SupportDialogueLine("Theron", "And you don't need the bucket any more.", "warm"),
        SupportDialogueLine("Ysolde", "Bring it anyway.", "quiet"),
        SupportDialogueLine("Theron", "Why?", "confused"),
        SupportDialogueLine("Ysolde", "So you've got a reason to stand there.", "shy"),
        SupportDialogueLine("Theron", "I had one already. But I'll bring it.", "warm"),
    ],
    mechanical_bonus="magic_power",
    bonus_amount=2,
)

BERTRAM_ARIA_A = SupportConversation(
    character_1_id=21,
    character_1_name="Bertram",
    character_2_id=3,
    character_2_name="Aria",
    rank=3,
    location="Supper by the fire",
    dialogue=[
        SupportDialogueLine("Bertram", "How's the boot?", "calm"),
        SupportDialogueLine("Aria", "Holding. Your stitches are better than mine.", "warm"),
        SupportDialogueLine("Bertram", "I've had a long life of mending things.", "plain"),
        SupportDialogueLine("Aria", "I've been sitting by your fire a lot.", "careful"),
        SupportDialogueLine("Bertram", "I noticed. Same pair of boots every night.", "dry"),
        SupportDialogueLine("Aria", "Does it bother you?", "uncertain"),
        SupportDialogueLine("Bertram", "I cut stone for twenty years. Quiet company is a treat.", "kind"),
        SupportDialogueLine("Aria", "...Then I'll keep bringing it.", "content"),
    ],
    mechanical_bonus="defense",
    bonus_amount=1,
)

IRIS_DIMITRI_A = SupportConversation(
    character_1_id=11,
    character_1_name="Iris",
    character_2_id=14,
    character_2_name="Dimitri",
    rank=3,
    location="A quiet corner",
    dialogue=[
        SupportDialogueLine("Iris", "Your hand's healed. You're only flexing it from habit.", "observant"),
        SupportDialogueLine("Dimitri", "I like knowing it still works.", "quiet"),
        SupportDialogueLine("Iris", "It works. You've been carrying everyone with it.", "gentle"),
        SupportDialogueLine("Dimitri", "That's what a man my size is for.", "resigned"),
        SupportDialogueLine("Iris", "Is that what you want, or what they expect?", "earnest"),
        SupportDialogueLine("Dimitri", "...I'd like to sit down. Is that allowed?", "shy"),
        SupportDialogueLine("Iris", "Sit. If anyone asks, it's healer's orders.", "warm"),
        SupportDialogueLine("Dimitri", "Give that order often. Please.", "grateful"),
    ],
    mechanical_bonus="defense",
    bonus_amount=2,
)

COLE_VICTOR_A = SupportConversation(
    character_1_id=10,
    character_1_name="Cole",
    character_2_id=12,
    character_2_name="Victor",
    rank=3,
    location="Dawn on the ridge",
    dialogue=[
        SupportDialogueLine("Cole", "I've been telling it properly. The bridge, all five names.", "earnest"),
        SupportDialogueLine("Victor", "Who to?", "neutral"),
        SupportDialogueLine("Cole", "Anybody who'll sit still. The new ones ask for it.", "cheerful"),
        SupportDialogueLine("Victor", "I couldn't say those names for years.", "heavy"),
        SupportDialogueLine("Cole", "You don't have to. I've got them now.", "gentle"),
        SupportDialogueLine("Victor", "And when something happens to you?", "guarded"),
        SupportDialogueLine("Cole", "Then you'd better see that nothing does.", "playful"),
        SupportDialogueLine("Victor", "Hm. Stay on my left.", "warm"),
    ],
    mechanical_bonus="accuracy",
    bonus_amount=5,
)

CELESTE_OSGOOD_A = SupportConversation(
    character_1_id=13,
    character_1_name="Celeste",
    character_2_id=19,
    character_2_name="Osgood",
    rank=3,
    location="The ridge before dawn",
    dialogue=[
        SupportDialogueLine("Celeste", "I'm going to let one run all the way through.", "determined"),
        SupportDialogueLine("Osgood", "About time.", "wry"),
        SupportDialogueLine("Celeste", "If it goes wrong, people could get hurt.", "afraid"),
        SupportDialogueLine("Osgood", "That's why I'm here. I'll turn it.", "steady"),
        SupportDialogueLine("Celeste", "And if you can't?", "quiet"),
        SupportDialogueLine("Osgood", "Then it's my fault too. You don't carry it on your own.", "frank"),
        SupportDialogueLine("Celeste", "...Nobody has ever offered to share that.", "moved"),
        SupportDialogueLine("Osgood", "Nobody stood close enough. Go on. I'm ready.", "warm"),
    ],
    mechanical_bonus="magic_power",
    bonus_amount=2,
)

KAEL_SENNA_A = SupportConversation(
    character_1_id=6,
    character_1_name="Kael",
    character_2_id=15,
    character_2_name="Senna",
    rank=3,
    location="The camp gate at night",
    dialogue=[
        SupportDialogueLine("Kael", "You've stopped counting the ways out.", "observant"),
        SupportDialogueLine("Senna", "Maybe I found something worth staying for.", "soft"),
        SupportDialogueLine("Kael", "That's a dangerous thing for a spy to admit.", "wry"),
        SupportDialogueLine("Senna", "Don't look so pleased. I still won't tell you who pays me.", "teasing"),
        SupportDialogueLine("Kael", "Didn't ask. Half a loaf?", "gruff"),
        SupportDialogueLine("Senna", "You said to tell you first if I ever run.", "serious"),
        SupportDialogueLine("Kael", "...Are you running?", "worried"),
        SupportDialogueLine("Senna", "No. That's what I'm telling you first.", "warm"),
    ],
    mechanical_bonus="crit_chance",
    bonus_amount=5,
)

MERROW_BERTRAM_A = SupportConversation(
    character_1_id=20,
    character_1_name="Merrow",
    character_2_id=21,
    character_2_name="Bertram",
    rank=3,
    location="The spring by camp",
    dialogue=[
        SupportDialogueLine("Merrow", "When this is over I'm going home to the coast.", "quiet"),
        SupportDialogueLine("Bertram", "I thought you might.", "calm"),
        SupportDialogueLine("Merrow", "Have you ever seen it?", "curious"),
        SupportDialogueLine("Bertram", "Never. Quarries don't tend to be near it.", "plain"),
        SupportDialogueLine("Merrow", "There are cliffs. I need someone to tell me which bits will fall.", "teasing"),
        SupportDialogueLine("Bertram", "Is that a job offer?", "surprised"),
        SupportDialogueLine("Merrow", "It's a room with a window. The job you can make up.", "warm"),
        SupportDialogueLine("Bertram", "...I'll pack my hammer.", "content"),
    ],
    mechanical_bonus="resistance",
    bonus_amount=3,
)

LYRA_IRIS_A = SupportConversation(
    character_1_id=5,
    character_1_name="Lyra",
    character_2_id=11,
    character_2_name="Iris",
    rank=3,
    location="The supply tent at dawn",
    dialogue=[
        SupportDialogueLine("Iris", "I packed your bread. Don't argue.", "firm"),
        SupportDialogueLine("Lyra", "I wasn't going to. I've given up arguing with you.", "wry"),
        SupportDialogueLine("Iris", "Good.", "pleased"),
        SupportDialogueLine("Lyra", "You dress a wound better than I do now.", "proud"),
        SupportDialogueLine("Iris", "I do not.", "shy"),
        SupportDialogueLine("Lyra", "You do. I've been watching. It's time you had your own tent.", "warm"),
        SupportDialogueLine("Iris", "Oh. ...Could it be next to yours?", "hopeful"),
        SupportDialogueLine("Lyra", "I'd be hurt if it wasn't.", "tender"),
    ],
    mechanical_bonus="resistance",
    bonus_amount=3,
)

MARCUS_DIMITRI_A = SupportConversation(
    character_1_id=2,
    character_1_name="Marcus",
    character_2_id=14,
    character_2_name="Dimitri",
    rank=3,
    location="The watch fire",
    dialogue=[
        SupportDialogueLine("Marcus", "Strap's loose. Bread's gone. I'm almost proud.", "dry"),
        SupportDialogueLine("Dimitri", "Two people brought me their troubles last night.", "quiet"),
        SupportDialogueLine("Marcus", "And what did you do?", "calm"),
        SupportDialogueLine("Dimitri", "Listened. Then I told them to eat something.", "sheepish"),
        SupportDialogueLine("Marcus", "Ha. You've caught it, then.", "amused"),
        SupportDialogueLine("Dimitri", "When this is done, have you got somewhere to go?", "careful"),
        SupportDialogueLine("Marcus", "I've soldiered too long to know where that would be.", "honest"),
        SupportDialogueLine("Dimitri", "Then I'll keep a chair for you. A big one.", "warm"),
    ],
    mechanical_bonus="defense",
    bonus_amount=2,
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
        "A": ARIA_THERON_A,
    },
    (5, 8): {
        "C": LYRA_SYLVIE_C,
        "B": LYRA_SYLVIE_B,
        "A": LYRA_SYLVIE_A,
    },
    (2, 7): {
        "C": MARCUS_GARRETT_C,
        "B": MARCUS_GARRETT_B,
        "A": MARCUS_GARRETT_A,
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
        "A": KAEL_LYRA_A,
    },
    # FIXED — was (9, 7), same unsorted-key bug as KAEL_LYRA above
    # (sorted([9,7]) == (7,9), not (9,7)) — caught by a regression test
    # added while migrating the 3 new pairs in from story.py.
    # get_support_bonuses() was unaffected for the same reason as before;
    # only get_conversation()/get_all_conversations() were broken.
    (7, 9): {
        "C": VERA_GARRETT_C,
        "B": VERA_GARRETT_B,
        "A": VERA_GARRETT_A,
    },
    (3, 10): {
        "C": ARIA_COLE_C,
        "B": ARIA_COLE_B,
        "A": ARIA_COLE_A,
    },
    (4, 8): {
        "C": THERON_SYLVIE_C,
        "B": THERON_SYLVIE_B,
        "A": THERON_SYLVIE_A,
    },
    (16, 17): {
        "C": PERCIVAL_HILDE_C,
        "B": PERCIVAL_HILDE_B,
        "A": PERCIVAL_HILDE_A,
    },
    (4, 18): {
        "C": YSOLDE_THERON_C,
        "B": THERON_YSOLDE_B,
        "A": THERON_YSOLDE_A,
    },
    (3, 21): {
        "C": BERTRAM_ARIA_C,
        "B": BERTRAM_ARIA_B,
        "A": BERTRAM_ARIA_A,
    },
    (11, 14): {
        "C": IRIS_DIMITRI_C,
        "B": IRIS_DIMITRI_B,
        "A": IRIS_DIMITRI_A,
    },
    (10, 12): {
        "C": COLE_VICTOR_C,
        "B": COLE_VICTOR_B,
        "A": COLE_VICTOR_A,
    },
    (13, 19): {
        "C": CELESTE_OSGOOD_C,
        "B": CELESTE_OSGOOD_B,
        "A": CELESTE_OSGOOD_A,
    },
    (6, 15): {
        "C": KAEL_SENNA_C,
        "B": KAEL_SENNA_B,
        "A": KAEL_SENNA_A,
    },
    (20, 21): {
        "C": MERROW_BERTRAM_C,
        "B": MERROW_BERTRAM_B,
        "A": MERROW_BERTRAM_A,
    },
    (5, 11): {
        "C": LYRA_IRIS_C,
        "B": LYRA_IRIS_B,
        "A": LYRA_IRIS_A,
    },
    (2, 14): {
        "C": MARCUS_DIMITRI_C,
        "B": MARCUS_DIMITRI_B,
        "A": MARCUS_DIMITRI_A,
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
