"""
rest_day.py - Between-chapter activities and progression

Handles activities during rest days:
- Support conversations (build relationships)
- Equipment repair/forging
- Item shopping
- Character recovery
- Story events
"""

from dataclasses import dataclass
from typing import Optional, Callable
from enum import Enum


class RestDayActivity(Enum):
    """Available activities"""
    SUPPORT = "support"        # Build relationship with ally
    SHOP = "shop"              # Buy/sell items
    FORGE = "forge"            # Repair/upgrade equipment
    VISIT = "visit"            # Visit character
    REST = "rest"              # Recover HP/remove status
    TRAINING = "training"      # Bonus stat increases


@dataclass
class ShopItem:
    """Item for sale"""
    item_id: str
    name: str
    category: str              # "weapon", "armor", "item"
    cost: int
    effect: str                # What it does
    rarity: str                # common, uncommon, rare


@dataclass
class ForgeRecipe:
    """Equipment upgrade recipe"""
    recipe_id: str
    input_item: str            # Iron Sword
    output_item: str           # Steel Sword (improved)
    materials_needed: dict     # {"ore": 2, "leather": 1}
    cost: int


@dataclass
class SupportEvent:
    """Support conversation event"""
    event_id: str
    character_1_id: int
    character_2_id: int
    rank_required: int         # Can only happen at this rank
    rank_gained: int           # Increases support by this
    dialogue: str
    location: str


class RestDayManager:
    """Manage rest day activities between chapters"""
    
    def __init__(self, party_units: list, current_gold: int):
        """Initialize rest manager"""
        self.party_units = party_units
        self.gold = current_gold
        self.day = 1
        self.max_days = 3  # 3 days to rest before next chapter
        self.completed_activities = []
    
    # ═══════════════════════════════════════════════════════════════════════
    # SUPPORT CONVERSATIONS
    # ═══════════════════════════════════════════════════════════════════════
    
    def start_support_conversation(self, char1_id: int, char2_id: int) -> bool:
        """
        Initiate support conversation between two units.
        
        Returns True if successful, False if requirements not met.
        """
        char1 = next((u for u in self.party_units if u.uid == char1_id), None)
        char2 = next((u for u in self.party_units if u.uid == char2_id), None)
        
        if not char1 or not char2:
            return False
        
        # Check if support exists at this rank
        current_rank = char1.support_points.get(char2_id, 0) // 100  # Points to rank
        
        # Support conversation requires minimum affinity
        if current_rank < 1:
            return False
        
        # Grant support points
        char1.support_points[char2_id] = char1.support_points.get(char2_id, 0) + 50
        char2.support_points[char1_id] = char2.support_points.get(char1_id, 0) + 50
        
        # Record activity
        self.completed_activities.append({
            "type": RestDayActivity.SUPPORT,
            "characters": (char1_id, char2_id),
        })
        
        return True
    
    def get_available_conversations(self, character_id: int) -> list[int]:
        """Get list of characters this unit can have conversations with"""
        unit = next((u for u in self.party_units if u.uid == character_id), None)
        if not unit:
            return []
        
        available = []
        for other_unit in self.party_units:
            if other_unit.uid == character_id:
                continue
            
            # Check if they have affinity
            rank = unit.support_points.get(other_unit.uid, 0) // 100
            if rank >= 1:
                available.append(other_unit.uid)
        
        return available
    
    # ═══════════════════════════════════════════════════════════════════════
    # SHOP SYSTEM
    # ═══════════════════════════════════════════════════════════════════════
    
    def buy_item(self, item_id: str, quantity: int = 1) -> bool:
        """Purchase item from shop"""
        item = self.get_shop_item(item_id)
        if not item:
            return False
        
        total_cost = item.cost * quantity
        if self.gold < total_cost:
            return False
        
        # Add to inventory
        for unit in self.party_units:
            if not unit.inventory:
                unit.inventory = {}
            unit.inventory[item_id] = unit.inventory.get(item_id, 0) + quantity
        
        self.gold -= total_cost
        
        self.completed_activities.append({
            "type": RestDayActivity.SHOP,
            "item": item_id,
            "quantity": quantity,
            "cost": total_cost,
        })
        
        return True
    
    def sell_item(self, unit_id: int, item_id: str, quantity: int = 1) -> bool:
        """Sell item for gold"""
        unit = next((u for u in self.party_units if u.uid == unit_id), None)
        if not unit or not unit.inventory:
            return False
        
        if unit.inventory.get(item_id, 0) < quantity:
            return False
        
        item = self.get_shop_item(item_id)
        if not item:
            return False
        
        # Remove from inventory
        unit.inventory[item_id] -= quantity
        if unit.inventory[item_id] == 0:
            del unit.inventory[item_id]
        
        # Add gold (half price)
        self.gold += (item.cost // 2) * quantity
        
        return True
    
    def get_shop_item(self, item_id: str) -> Optional[ShopItem]:
        """Get shop item by ID"""
        return SHOP_INVENTORY.get(item_id)
    
    def get_all_shop_items(self) -> dict[str, ShopItem]:
        """Get all available items"""
        return SHOP_INVENTORY.copy()
    
    # ═══════════════════════════════════════════════════════════════════════
    # FORGING/REPAIR
    # ═══════════════════════════════════════════════════════════════════════
    
    def forge_equipment(self, unit_id: int, recipe_id: str) -> bool:
        """
        Upgrade equipment using forge recipe.
        Requires materials and gold.
        """
        unit = next((u for u in self.party_units if u.uid == unit_id), None)
        if not unit:
            return False
        
        recipe = FORGE_RECIPES.get(recipe_id)
        if not recipe:
            return False
        
        # Check if unit has input item
        if not unit.equipment or unit.equipment.get("weapon") != recipe.input_item:
            return False
        
        # Check if player has materials
        for material, amount in recipe.materials_needed.items():
            if unit.inventory.get(material, 0) < amount:
                return False
        
        # Check gold
        if self.gold < recipe.cost:
            return False
        
        # Perform upgrade
        unit.equipment["weapon"] = recipe.output_item
        
        # Consume materials
        for material, amount in recipe.materials_needed.items():
            unit.inventory[material] -= amount
            if unit.inventory[material] == 0:
                del unit.inventory[material]
        
        self.gold -= recipe.cost
        
        self.completed_activities.append({
            "type": RestDayActivity.FORGE,
            "unit": unit_id,
            "recipe": recipe_id,
        })
        
        return True
    
    # ═══════════════════════════════════════════════════════════════════════
    # RECOVERY & TRAINING
    # ═══════════════════════════════════════════════════════════════════════
    
    def rest_unit(self, unit_id: int) -> bool:
        """Recover HP and remove status effects"""
        unit = next((u for u in self.party_units if u.uid == unit_id), None)
        if not unit:
            return False
        
        # Full HP recovery
        unit.hp = unit.max_hp
        
        # Remove status
        unit.status = None
        unit.status_turns = 0
        
        self.completed_activities.append({
            "type": RestDayActivity.REST,
            "unit": unit_id,
        })
        
        return True
    
    def train_unit(self, unit_id: int, stat: str) -> bool:
        """
        Bonus training to increase stat.
        Costs gold, grants +1 to selected stat.
        """
        unit = next((u for u in self.party_units if u.uid == unit_id), None)
        if not unit:
            return False
        
        training_cost = 100  # Gold cost
        if self.gold < training_cost:
            return False
        
        # Increase stat
        if hasattr(unit, stat):
            current = getattr(unit, stat)
            setattr(unit, stat, current + 1)
        
        self.gold -= training_cost
        
        self.completed_activities.append({
            "type": RestDayActivity.TRAINING,
            "unit": unit_id,
            "stat": stat,
        })
        
        return True
    
    # ═══════════════════════════════════════════════════════════════════════
    # REST DAY FLOW
    # ═══════════════════════════════════════════════════════════════════════
    
    def advance_day(self) -> bool:
        """Move to next day"""
        if self.day >= self.max_days:
            return False
        
        self.day += 1
        self.completed_activities = []  # Reset daily activities
        return True
    
    def get_current_day(self) -> int:
        """Get current rest day"""
        return self.day
    
    def get_remaining_days(self) -> int:
        """Get days left to rest"""
        return self.max_days - self.day
    
    def is_rest_complete(self) -> bool:
        """Check if rest period finished"""
        return self.day >= self.max_days
    
    def get_summary(self) -> dict:
        """Get rest period summary"""
        return {
            "current_day": self.day,
            "days_remaining": self.get_remaining_days(),
            "gold_spent": 0,  # Calculate from activities
            "support_conversations": len([
                a for a in self.completed_activities 
                if a["type"] == RestDayActivity.SUPPORT
            ]),
            "equipment_upgraded": len([
                a for a in self.completed_activities 
                if a["type"] == RestDayActivity.FORGE
            ]),
        }


# ═══════════════════════════════════════════════════════════════════════════
# SHOP INVENTORY
# ═══════════════════════════════════════════════════════════════════════════

SHOP_INVENTORY = {
    # Healing items
    "potion": ShopItem(
        item_id="potion",
        name="Potion",
        category="item",
        cost=50,
        effect="Restore 25 HP",
        rarity="common",
    ),
    "elixir": ShopItem(
        item_id="elixir",
        name="Elixir",
        category="item",
        cost=150,
        effect="Restore 50 HP",
        rarity="uncommon",
    ),
    "antidote": ShopItem(
        item_id="antidote",
        name="Antidote",
        category="item",
        cost=75,
        effect="Remove poison",
        rarity="common",
    ),
    
    # Stat boosters
    "strength_draught": ShopItem(
        item_id="strength_draught",
        name="Strength Draught",
        category="item",
        cost=100,
        effect="+3 STR for battle",
        rarity="uncommon",
    ),
    "speed_dust": ShopItem(
        item_id="speed_dust",
        name="Fleet-Foot Dust",
        category="item",
        cost=100,
        effect="+3 SPD for battle",
        rarity="uncommon",
    ),
    
    # Weapons
    "steel_sword": ShopItem(
        item_id="steel_sword",
        name="Steel Sword",
        category="weapon",
        cost=300,
        effect="Upgrade from Iron",
        rarity="uncommon",
    ),
    "steel_lance": ShopItem(
        item_id="steel_lance",
        name="Steel Lance",
        category="weapon",
        cost=300,
        effect="Upgrade from Iron",
        rarity="uncommon",
    ),
    
    # Materials
    "ore": ShopItem(
        item_id="ore",
        name="Ore",
        category="item",
        cost=25,
        effect="Forging material",
        rarity="common",
    ),
    "leather": ShopItem(
        item_id="leather",
        name="Leather",
        category="item",
        cost=20,
        effect="Forging material",
        rarity="common",
    ),
}

# ═══════════════════════════════════════════════════════════════════════════
# FORGE RECIPES
# ═══════════════════════════════════════════════════════════════════════════

FORGE_RECIPES = {
    "upgrade_iron_to_steel_sword": ForgeRecipe(
        recipe_id="upgrade_iron_to_steel_sword",
        input_item="iron_sword",
        output_item="steel_sword",
        materials_needed={"ore": 2, "leather": 1},
        cost=200,
    ),
    "upgrade_iron_to_steel_lance": ForgeRecipe(
        recipe_id="upgrade_iron_to_steel_lance",
        input_item="iron_lance",
        output_item="steel_lance",
        materials_needed={"ore": 2, "leather": 1},
        cost=200,
    ),
}
