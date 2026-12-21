"""
epilogue.py - what became of everyone, shown after the last chapter.

Two survivors who reached rank A share an ending. Each character appears once.
"""

PAIRED = {
    (1, 2): "Elena took over her family's hall. Marcus stayed on to train the guard, and complains about every recruit.",
    (3, 4): "Theron moved to the edge of Darkwood to finish a book about it. Aria corrects every page.",
    (5, 8): "Sylvie retired again, badly. Lyra runs the sickroom downstairs and Sylvie comes down to argue.",
    (2, 7): "Garrett rose to captain. Marcus sits by his door, says he is retired, and gets up whenever he's needed.",
    (5, 6): "Kael looks after the keys to Lyra's sickroom. Nothing has gone missing that anyone needed.",
    (7, 9): "Vera sat at the head of the Garrett family table. It was awkward for one evening only.",
    (3, 10): "Aria and Cole guide travellers through the hills together. He talks. She lets him.",
    (4, 8): "Theron started a small school. Sylvie sits at the back and tells him when he's wrong.",
    (16, 17): "Percival and Hilde rebuilt her forge. The roof took eighty nails and does not leak.",
    (4, 18): "Theron and Ysolde still argue about fire. He keeps a bucket by the door out of habit.",
    (3, 21): "Bertram built a stone house near the woods. Aria has her own chair and her own hook for boots.",
    (11, 14): "Iris opened a healer's house. Dimitri carries what needs carrying, and sits down when told.",
    (10, 12): "Cole and Victor walked to five villages to tell five families how their sons held a bridge.",
    (13, 19): "Celeste and Osgood went up to the high moors. On windy days she no longer holds back.",
    (6, 15): "Kael and Senna left camp on the same night. Each says the other one followed.",
    (20, 21): "Bertram saw the sea. He spent a week looking at the cliffs and has not gone home.",
    (5, 11): "Lyra and Iris run one sickroom between them. Each makes sure the other has eaten.",
    (2, 14): "Dimitri went back to his lands. There is a large chair by the fire, and Marcus is in it.",
}

SOLO = {
    1: "Went home to rebuild, and was running the whole district within a year.",
    2: "Hung up his armor, then took it down again to teach the young ones how to wear it.",
    3: "Went back to Darkwood. New growth is coming up in the burned places.",
    4: "Returned to what was left of the academy and started putting the shelves back.",
    5: "Kept healing whoever came to the door, and finally learned to stop for supper.",
    6: "Took up locks for a living. Making them, mostly.",
    7: "Saw to his family's affairs, and judged them more fairly than they liked.",
    8: "Went back into retirement. It lasted nearly a month.",
    9: "Stayed in service on the side she chose, and never made a speech about it.",
    10: "Went back to guiding hunters, and talks all the way up every hill.",
    11: "Set up as a village healer. People walk a long way to see her.",
    12: "Keeps a small farm. Once a year he reads an old list of names aloud.",
    13: "Spends each spring planting trees where nothing has grown for years.",
    14: "Returned to his command, and now asks for help when he needs it.",
    15: "Left before the celebrations. Her letters are signed Sera.",
    16: "Went back to the village smith who trained him, and makes plough blades.",
    17: "Reopened the family forge. She does not take orders for swords.",
    18: "Kept studying fire until there was nobody left who could teach her.",
    19: "Went home to the moors, where the wind is strong and nobody asks questions.",
    20: "Sails with the fishing boats and argues with the weather.",
    21: "Went back to the quarry, where the hard stones now take him half the time.",
}

LOST = {
    1: "Her banner hangs in the hall she meant to save.",
    2: "The young ones he looked after still tell each other what he would have said.",
    3: "Her bow was taken back to Darkwood.",
    4: "His list of things he didn't know was never finished.",
    5: "Those she healed lit a candle for her, and there were a great many candles.",
    6: "His pack was never opened.",
    7: "He stood his post. His family was told so.",
    8: "Her students went on quoting her, not always correctly.",
    9: "She is buried among the people she chose.",
    10: "Someone did see that last shot, and tells it often.",
    11: "Her satchel passed to another young healer.",
    12: "His name was added to the list he used to carry.",
    13: "The trees she meant to plant were planted by others.",
    14: "They built the memorial large, and it still looks too small.",
    15: "Nobody came to claim her, so the company did.",
    16: "The forge was left to cool for one day.",
    17: "Her blades are still in use.",
    18: "Nobody else has managed the spell she was working on.",
    19: "On the high moors they say he went with the wind.",
    20: "They gave her to the sea.",
    21: "He lies under a stone he would have approved of.",
}

A_RANK = 3


def entries(roster: dict, permadeath: bool) -> list[tuple[str, str]]:
    """(heading, text) for the whole company: pairs first, then the rest, then the lost."""
    lost = {uid for uid, u in roster.items() if permadeath and u.chapter_fallen is not None}
    paired, shown = [], set()
    for (a, b), text in PAIRED.items():
        if a not in roster or b not in roster or {a, b} & (lost | shown):
            continue
        tier = roster[a].support_tiers.get(b)
        if tier and tier.tier >= A_RANK:
            paired.append((f"{roster[a].name} and {roster[b].name}", text))
            shown |= {a, b}
    alone = [(roster[uid].name, SOLO[uid]) for uid in sorted(roster) if uid not in shown | lost]
    fallen = [(f"{roster[uid].name}, who did not come home", LOST[uid]) for uid in sorted(lost)]
    return paired + alone + fallen
