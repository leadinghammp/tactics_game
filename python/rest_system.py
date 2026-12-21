"""
rest_system.py - Rest day system between chapters

Handles rest day activities:
- Shopping at the armory
- Forging/equipment repairs
- Support conversations
- Healing and status removal
- Resource restoration
"""

from dataclasses import dataclass
from typing import Optional, List
from enum import Enum


class RestActivity(Enum):
    """Available rest day activities"""
    SHOP = "shop"
    FORGE = "forge"
    SUPPORT = "support"
    HEAL = "heal"
    REST = "rest"


@dataclass
class ShopTransaction:
    """Record of purchase"""
    item_id: str
    quantity: int
    cost: int
    unit_id: Optional[int] = None  # For equipment purchases


@dataclass
class RestDay:
    """Single rest day between chapters"""
    chapter_id: int
    location: str
    available_activities: List[RestActivity]
    
    # State
    gold_available: int
    transactions: List[ShopTransaction]
    conversations_available: List[tuple[int, int]]  # (char_id_1, char_id_2)


class RestDaySystem:
    """Manages rest day between chapters"""
    
    def __init__(self, gold: int):
        self.gold = gold
        self.transactions = []
        self.healed_units = set()  # Units healed today
        self.supported_units = {}  # Support conversations done
    
    # ═══════════════════════════════════════════════════════════════════════
    # SHOPPING
    # ═══════════════════════════════════════════════════════════════════════
    
    def can_afford(self, item_cost: int) -> bool:
        """Check if enough gold to buy item"""
        return item_cost <= self.gold
    
    def buy_item(self, item_id: str, cost: int, quantity: int = 1) -> bool:
        """Purchase item"""
        total_cost = cost * quantity
        
        if not self.can_afford(total_cost):
            return False
        
        self.gold -= total_cost
        self.transactions.append(ShopTransaction(
            item_id=item_id,
            quantity=quantity,
            cost=total_cost,
        ))
        
        return True
    
    def equip_item(self, unit_id: int, item_id: str, cost: int) -> bool:
        """Equip weapon/armor on unit"""
        if not self.can_afford(cost):
            return False
        
        self.gold -= cost
        self.transactions.append(ShopTransaction(
            item_id=item_id,
            quantity=1,
            cost=cost,
            unit_id=unit_id,
        ))
        
        return True
    
    # ═══════════════════════════════════════════════════════════════════════
    # FORGING/REPAIRS
    # ═══════════════════════════════════════════════════════════════════════
    
    def repair_weapon(self, unit_id: int, weapon_id: str, 
                     repair_cost: int) -> bool:
        """Repair weapon durability"""
        if not self.can_afford(repair_cost):
            return False
        
        self.gold -= repair_cost
        # Weapon durability restored in actual game logic
        
        return True
    
    def forge_weapon(self, base_weapon_id: str, enhancement: str,
                    forge_cost: int) -> bool:
        """Enhance weapon (forge system)"""
        if not self.can_afford(forge_cost):
            return False
        
        self.gold -= forge_cost
        # New enhanced weapon created in actual game logic
        
        return True
    
    # ═══════════════════════════════════════════════════════════════════════
    # SUPPORT CONVERSATIONS
    # ═══════════════════════════════════════════════════════════════════════
    
    def initiate_support(self, char_id_1: int, char_id_2: int) -> bool:
        """Start support conversation between units"""
        key = tuple(sorted([char_id_1, char_id_2]))
        
        # Can only have one support per pair per rest
        if key in self.supported_units:
            return False
        
        self.supported_units[key] = True
        return True
    
    def has_done_support(self, char_id_1: int, char_id_2: int) -> bool:
        """Check if pair already supported today"""
        key = tuple(sorted([char_id_1, char_id_2]))
        return key in self.supported_units
    
    # ═══════════════════════════════════════════════════════════════════════
    # HEALING
    # ═══════════════════════════════════════════════════════════════════════
    
    def heal_unit(self, unit_id: int) -> bool:
        """Fully heal unit (free on rest day)"""
        if unit_id in self.healed_units:
            return False  # Already healed
        
        self.healed_units.add(unit_id)
        return True
    
    def remove_status(self, unit_id: int, status: str) -> bool:
        """Remove status effect (poison, freeze, etc)"""
        # All units automatically cured during rest
        return True
    
    # ═══════════════════════════════════════════════════════════════════════
    # REST SUMMARY
    # ═══════════════════════════════════════════════════════════════════════
    
    def get_rest_summary(self) -> dict:
        """Summary of rest day activities"""
        return {
            "gold_spent": sum(t.cost for t in self.transactions),
            "gold_remaining": self.gold,
            "purchases": len(self.transactions),
            "conversations": len(self.supported_units),
            "units_healed": len(self.healed_units),
        }


# ═══════════════════════════════════════════════════════════════════════════
# REST LOCATIONS AND DIALOGUE
# ═══════════════════════════════════════════════════════════════════════════

REST_LOCATIONS = {
    1: {
        "location": "Base Camp",
        "description": "The army regathers to resupply and heal.",
        "activities": [RestActivity.SHOP, RestActivity.SUPPORT, RestActivity.HEAL],
    },
    2: {
        "location": "Fortified Village",
        "description": "Rest at the recovered village. Support the people.",
        "activities": [RestActivity.SHOP, RestActivity.FORGE, RestActivity.SUPPORT, RestActivity.HEAL],
    },
    3: {
        "location": "Refugee Camp",
        "description": "Help the refugees while resting.",
        "activities": [RestActivity.SUPPORT, RestActivity.HEAL],
    },
    4: {
        "location": "Castle Halls",
        "description": "Rest in the castle. Supplies are plentiful.",
        "activities": [RestActivity.SHOP, RestActivity.FORGE, RestActivity.SUPPORT, RestActivity.HEAL],
    },
    5: {
        "location": "Army Encampment",
        "description": "Final preparations before the assault.",
        "activities": [RestActivity.SHOP, RestActivity.SUPPORT, RestActivity.HEAL],
    },
}


def get_rest_location_info(chapter: int) -> Optional[dict]:
    """Get location info for chapter rest"""
    return REST_LOCATIONS.get(chapter)


# ═══════════════════════════════════════════════════════════════════════════
# SHOP DIALOGUE
# ═══════════════════════════════════════════════════════════════════════════

SHOP_DIALOGUE = {
    "greeting": "Welcome, soldier. What can I get for you?",
    "no_gold": "I'm sorry, but you don't have enough gold for that.",
    "goodbye": "Come again when you need supplies!",
    "sold_out": "I'm afraid that item is out of stock.",
}

FORGE_DIALOGUE = {
    "greeting": "Bring me your weapons and I'll make them stronger.",
    "repair": "I can repair that weapon for you.",
    "enhance": "I can enhance that weapon with a better material.",
    "not_needed": "That weapon is in good condition.",
}

# ═══════════════════════════════════════════════════════════════════════════
# SUPPORT DIALOGUE SNIPPETS (Rest of full conversation in story.py)
# ═══════════════════════════════════════════════════════════════════════════

SUPPORT_REST_PROMPTS = {
    (1, 2): {  # Elena & Marcus
        "prompt": "Elena and Marcus talk by the fire...",
        "effect": "Crit chance +5%",
    },
    (3, 4): {  # Aria & Theron
        "prompt": "Aria teaches Theron about the forest...",
        "effect": "Accuracy +10%",
    },
    (5, 8): {  # Lyra & Sylvie
        "prompt": "Lyra seeks wisdom from Sylvie...",
        "effect": "Healing +10 HP",
    },
}
