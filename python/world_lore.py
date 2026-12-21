"""
world_lore.py - Game world reference: locations, items, factions, history

Complete reference for world-building elements used in dialogue and narrative.
"""

# ═══════════════════════════════════════════════════════════════════════════
# LOCATIONS AND GEOGRAPHY
# ═══════════════════════════════════════════════════════════════════════════

LOCATIONS = {
    # Major Cities
    "Silvermarch": {
        "type": "capital_city",
        "region": "Central Kingdom",
        "description": "The capital. Trading hub at the convergence of three rivers.",
        "notable": "Silver Tower (royal residence), Grand Cathedral, Royal Armory",
    },
    
    "Ashford": {
        "type": "town",
        "region": "Eastern Frontier",
        "description": "Border town. First to fall to enemy invasion.",
        "notable": "Fort Ashford, Market Square, Ashford Mill",
    },
    
    "Brighthaven": {
        "type": "port_city",
        "region": "Western Coast",
        "description": "Major trading port. Source of grain and fish.",
        "notable": "Docks, Lighthouse, Harbor Watch",
    },
    
    "Thornwick": {
        "type": "town",
        "region": "Southern Border",
        "description": "Agricultural center. Provides food for the kingdom.",
        "notable": "Thornwick Granary, Farmers Market, Water Mills",
    },
    
    "Greystone": {
        "type": "fortress",
        "region": "Northern Heights",
        "description": "Military fortress in the mountains. Natural defensive position.",
        "notable": "Greystone Keep, Training Grounds, Barracks",
    },
    
    "Willowbrook": {
        "type": "village",
        "region": "Central Kingdom",
        "description": "Small farming village. Elena's home.",
        "notable": "Village Square, Temple of the Light, Inn",
    },
    
    "Shadowfen": {
        "type": "region",
        "region": "Eastern Swamps",
        "description": "Dangerous wetlands. Home to outcasts and merchants.",
        "notable": "Trading Posts, Fens, Mist Marshes",
    },
    
    "Darkwood": {
        "type": "forest",
        "region": "Western Interior",
        "description": "Ancient forest. Mysterious and dangerous.",
        "notable": "Old Growth Trees, Hidden Clearings, Sacred Grove",
    },
    
    "Crimson Plains": {
        "type": "battlefield",
        "region": "Central Kingdom",
        "description": "Open grassland. Site of major confrontations.",
        "notable": "Rolling Hills, Merchant Road, Stone Circle",
    },
    
    "The Spine": {
        "type": "mountain_range",
        "region": "Northern Border",
        "description": "Mountain range separating kingdoms. Treacherous passes.",
        "notable": "Eagle Peak, Hidden Valleys, Stone Roads",
    },
}

# ═══════════════════════════════════════════════════════════════════════════
# FACTIONS AND LEADERS
# ═══════════════════════════════════════════════════════════════════════════

FACTIONS = {
    "Kingdom of Aethren": {
        "type": "player_faction",
        "ruler": "King Edmund",
        "territory": "Central and Western lands",
        "capital": "Silvermarch",
        "banner": "Silver Shield with Golden Sun",
        "allies": ["Brighthaven", "Thornwick"],
    },
    
    "The Dark Imperium": {
        "type": "enemy_faction",
        "ruler": "Emperor Malachar",
        "territory": "Eastern lands",
        "capital": "Unknown (beyond The Spine)",
        "banner": "Black with Red Flame",
        "strategy": "Invasion and conquest",
    },
    
    "The Free Cities": {
        "type": "neutral_faction",
        "ruler": "Council of Merchants",
        "territory": "Coastal regions",
        "capital": "Brighthaven",
        "banner": "Three Intertwined Crowns",
        "attitude": "Trade-focused, cautiously neutral",
    },
}

# ═══════════════════════════════════════════════════════════════════════════
# ITEMS AND ARTIFACTS
# ═══════════════════════════════════════════════════════════════════════════

ARTIFACTS = {
    "The Blade of Dawn": {
        "type": "legendary_sword",
        "description": "Ancient sword said to glow in darkness. Grants courage to wielder.",
        "holder": "Victor",
        "origin": "Forged in the First Age",
    },
    
    "The Sacred Flame": {
        "type": "magical_tome",
        "description": "Tome containing fire magic of great power.",
        "holder": "Theron (quest reward)",
        "origin": "Church of the Light",
    },
    
    "Silk of the Fae": {
        "type": "armor",
        "description": "Cloth woven by ancient fae. Protects without weight.",
        "holder": "Aria (hidden)",
        "origin": "Darkwood Forest",
    },
    
    "The Heart of Healing": {
        "type": "staff",
        "description": "Staff that channels divine healing power. Restores great amounts of HP.",
        "holder": "Lyra",
        "origin": "Cathedral of Silvermarch",
    },
}

# ═══════════════════════════════════════════════════════════════════════════
# RELIGIONS AND BELIEFS
# ═══════════════════════════════════════════════════════════════════════════

RELIGIONS = {
    "The Light": {
        "description": "Primary faith. Believes in order, duty, and protection.",
        "followers": ["Lyra", "Marcus", "Sylvie"],
        "centers": ["Cathedral of Silvermarch", "Temple of Willowbrook"],
        "practices": "Daily prayers, rituals of blessing, healing the sick",
    },
    
    "The Old Ways": {
        "description": "Ancient nature worship. Respect for land and creatures.",
        "followers": ["Aria"],
        "centers": ["Sacred Grove in Darkwood"],
        "practices": "Commune with nature, respect balance",
    },
    
    "The Imperium Doctrine": {
        "description": "Enemy belief. Strength through dominance.",
        "followers": ["Emperor Malachar"],
        "centers": ["Eastern territories"],
        "practices": "Conquest, subjugation, power accumulation",
    },
}

# ═══════════════════════════════════════════════════════════════════════════
# HISTORICAL EVENTS
# ═══════════════════════════════════════════════════════════════════════════

HISTORY = {
    "The First War": {
        "period": "Fifteen years ago",
        "participants": "Kingdom of Aethren vs early raids",
        "result": "Victory, but heavy losses",
        "significance": "Many current soldiers trained in this war",
    },
    
    "The Pact of Brighthaven": {
        "period": "Ten years ago",
        "participants": "Trade alliance between Free Cities",
        "result": "Established peaceful trade routes",
        "significance": "Prosperity before current invasion",
    },
    
    "The Darkwood Incident": {
        "period": "Seven years ago",
        "description": "Fire destroyed village in Darkwood. Cause unknown.",
        "significance": "Celeste was responsible (secret). Driving her guilt.",
    },
    
    "The Current Invasion": {
        "period": "Present",
        "participants": "Imperium vs Aethren",
        "status": "Active",
        "significance": "Game campaign covers this war",
    },
}

# ═══════════════════════════════════════════════════════════════════════════
# PROFESSIONS AND ROLES
# ═══════════════════════════════════════════════════════════════════════════

PROFESSIONS = {
    "Man-at-Arms": "Trained military officer. Leads soldiers. Values honor.",  # was "Knight"
    "Soldier": "Common infantry. Follows orders. Professional fighter.",
    "Yeoman": "Specializes in ranged combat. Stealth and precision.",  # was "Archer"
    "Thaumaturge": "Trained in magic. Rare ability. Expensive education.",  # was "Mage"
    "Chaplain": "Religious healer. Serves a faith. Spiritual authority.",  # was "Cleric"
    "Footpad": "Skilled thief or operative. Stealth and theft.",  # was "Rogue"
    "Merchant": "Trader. Money-focused. Information broker.",
    "Smith": "Weapon and armor crafter. Repairs and forges.",  # this is Percival/Hilde's (Artificer) background
    "Farmer": "Works the land. Feeds the kingdom. Majority population.",
}

# ═══════════════════════════════════════════════════════════════════════════
# UNITS OF MEASUREMENT AND CURRENCY
# ═══════════════════════════════════════════════════════════════════════════

CURRENCY = {
    "Gold": {
        "symbol": "G",
        "usage": "Primary currency",
        "value_examples": {
            "loaf_of_bread": 5,
            "simple_sword": 300,
            "steel_armor": 400,
            "healing_potion": 100,
        },
    },
}

MEASUREMENTS = {
    "League": "Distance measure. About 3 miles.",
    "Mile": "Standard distance.",
    "Day's March": "How far army travels in one day (15-20 miles).",
    "Stone": "Weight measurement.",
    "Year": "Time. Current year is 1247 in the calendar.",
}

# ═══════════════════════════════════════════════════════════════════════════
# CREATURES AND WILDLIFE
# ═══════════════════════════════════════════════════════════════════════════

CREATURES = {
    "Horse": "Mount for travel and combat. Essential for cavalry.",
    "Wolf": "Pack hunters in forests. Dangerous if provoked.",
    "Eagle": "Soars over mountains. Symbol of strength.",
    "Deer": "Common game animal. Food source.",
    "Bear": "Rare in civilization. Lives in mountains.",
    "Raven": "Omen bird. Associated with death and prophecy.",
}

# ═══════════════════════════════════════════════════════════════════════════
# SEASONAL INFORMATION
# ═══════════════════════════════════════════════════════════════════════════

SEASONS = {
    "Spring": {
        "description": "Planting season. Roads become passable.",
        "military": "Campaigns often start in spring.",
    },
    
    "Summer": {
        "description": "Warm and dry. Armies can move quickly.",
        "military": "Peak combat season.",
    },
    
    "Autumn": {
        "description": "Harvest time. Shorter days.",
        "military": "Preparing for winter. Supplies important.",
    },
    
    "Winter": {
        "description": "Cold and snow. Difficult travel.",
        "military": "Most armies halt. Defensive positions.",
    },
}

# ═══════════════════════════════════════════════════════════════════════════
# CURRENT TIMELINE (GAME EVENTS)
# ═══════════════════════════════════════════════════════════════════════════

GAME_TIMELINE = {
    "Chapter 1": {
        "season": "Early Summer",
        "location": "Willowbrook / Ashford area",
        "event": "Invasion begins. Elena rallies first defenders.",
    },
    
    "Chapter 2": {
        "season": "Mid Summer",
        "location": "Central Kingdom",
        "event": "Army gathers. First major battle.",
    },
    
    "Chapter 3": {
        "season": "Late Summer",
        "location": "Thornwick region",
        "event": "Refugees flee. Betrayal revealed.",
    },
    
    "Chapter 4": {
        "season": "Early Autumn",
        "location": "Crimson Plains",
        "event": "Major confrontation. Dimitri joins.",
    },
    
    "Chapter 5": {
        "season": "Mid Autumn",
        "location": "Greystone / Final assault",
        "event": "Final battle. War concludes.",
    },
}

# ═══════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════

def get_location(name: str) -> dict:
    """Get location information"""
    return LOCATIONS.get(name, {})


def get_faction(name: str) -> dict:
    """Get faction information"""
    return FACTIONS.get(name, {})


def get_chapter_info(chapter_num: int) -> dict:
    """Get timeline for chapter"""
    return GAME_TIMELINE.get(f"Chapter {chapter_num}", {})


def get_world_context() -> dict:
    """Get complete world reference"""
    return {
        "locations": LOCATIONS,
        "factions": FACTIONS,
        "artifacts": ARTIFACTS,
        "religions": RELIGIONS,
        "history": HISTORY,
        "professions": PROFESSIONS,
        "timeline": GAME_TIMELINE,
    }
