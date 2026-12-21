"""
Character profile panel: displays character details with portrait, stats, 
support relationships, combat history, and equipment.
"""
from __future__ import annotations
import pygame

from ui_panel import Panel
from ui_constants import C, TEAM_COLOR, _hp_color
from character_portrait import PortraitManager, PortraitType, PortraitEmotion


class CharacterProfilePanel(Panel):
    """
    Full-screen or large panel showing detailed character information.
    Displays portrait (head or half-body), stats, equipment, and relationships.
    """
    
    def __init__(self, rect: pygame.Rect, fsm, fmd, flg, portrait_mgr: PortraitManager):
        super().__init__(rect, fsm, fmd, flg)
        self.portrait_mgr = portrait_mgr
        self.selected_unit = None
        self.show_biography = False
        self.show_family = False
        self.show_supports = False

    def draw(self, unit, screen: pygame.Surface) -> None:
        """Draw character profile panel"""
        self.begin()
        self.selected_unit = unit
        
        # Layout: portrait on left, stats on right
        portrait_width = 200
        stats_x = portrait_width + 20
        
        y = 20
        
        # ─── Left: Portrait ───
        self._draw_portrait_section(y)
        
        # ─── Right: Stats ───
        y = self._draw_stats_section(stats_x, y)
        
        # ─── Tabs for additional info ───
        y += 20
        self._draw_tabs(y)
        
        # ─── Additional info based on selection ───
        if self.show_biography and unit.background:
            y = self._draw_biography(stats_x, y + 40)
        elif self.show_family:
            y = self._draw_family_tree(stats_x, y + 40)
        elif self.show_supports:
            y = self._draw_support_list(stats_x, y + 40)
        
        self.blit(screen)

    def _draw_portrait_section(self, y: int) -> None:
        """Draw large portrait on left side"""
        if not self.selected_unit:
            return
        
        portrait_width = 180
        portrait_height = 280
        portrait_x = 20
        
        # Draw frame
        pygame.draw.rect(self.surf, C["panel_border"], (portrait_x, y, portrait_width, portrait_height), 2)
        pygame.draw.rect(self.surf, (40, 40, 60), (portrait_x, y, portrait_width, portrait_height))
        
        # Show character's portrait in frame
        try:
            self.portrait_mgr.show_portrait(
                self.selected_unit.uid,
                portrait_type=PortraitType.HALF_BODY,
                emotion=PortraitEmotion.NEUTRAL,
                position=(portrait_x + 10, y + 10),
                scale=1.5
            )
        except:
            # Fallback if portrait not available
            self.txt(f"{self.selected_unit.name}", portrait_x + 20, y + 100, C["gold"], "lg")
        
        # Character name and class below portrait
        name_y = y + portrait_height + 10
        self.txt(self.selected_unit.name, portrait_x, name_y, C["gold"], "lg")
        self.txt(self.selected_unit.unit_class, portrait_x, name_y + 25, C["dim"], "sm")

    def _draw_stats_section(self, x: int, y: int) -> int:
        """Draw stats grid on right side"""
        if not self.selected_unit:
            return y
        
        unit = self.selected_unit
        
        # Level and experience
        y = self.txt(f"Level {unit.level}", x, y, C["text"], "md")
        
        # EXP bar
        exp_pct = unit.exp / 100.0
        self.bar(x, y, 120, 12, exp_pct, (100, 150, 255))
        y = self.txt(f"EXP: {unit.exp}/100", x + 130, y, C["dim"], "sm")
        y += 15
        
        # HP
        y = self.txt(f"HP", x, y, C["text"], "sm")
        hp_pct = max(0.0, unit.hp / max(unit.max_hp, 1))
        self.bar(x + 40, y, 100, 14, hp_pct, _hp_color(hp_pct))
        y = self.txt(f"{unit.hp}/{unit.max_hp}", x + 145, y, C["dim"], "sm")
        y += 15
        
        # Stats in grid
        y = self.rule(y)
        stats = [
            ("STR", unit.strength),
            ("MAG", unit.magic),
            ("SKL", unit.skill),
            ("SPD", unit.speed),
            ("LCK", unit.luck),
            ("DEF", unit.defence),
            ("RES", unit.resistance),
        ]
        
        # 2-column layout
        col_width = 60
        for i, (name, val) in enumerate(stats):
            stat_x = x + (col_width * (i % 2))
            stat_y = y + (20 * (i // 2))
            self.txt(f"{name}: {val:2d}", stat_x, stat_y, C["text"], "sm")
        
        y += (len(stats) // 2 + 1) * 20
        
        # Weapon rank
        if unit.weapon_ranks:
            y = self.rule(y)
            y = self.txt("Weapon Ranks:", x, y, C["text"], "sm")
            for weapon_type, rank in unit.weapon_ranks.items():
                y = self.txt(f"  {weapon_type}: {rank}", x, y, C["dim"], "sm")
        
        # Skills
        if unit.skill_ids:
            y = self.rule(y)
            y = self.txt("Skills:", x, y, C["text"], "sm")
            for skill_id in unit.skill_ids[:3]:  # Show first 3
                y = self.txt(f"  {skill_id}", x, y, C["dim"], "sm")
        
        return y

    def _draw_tabs(self, y: int) -> None:
        """Draw tab buttons for additional sections"""
        tabs = [
            ("Stats", not self.show_biography and not self.show_family and not self.show_supports),
            ("Biography", self.show_biography),
            ("Family", self.show_family),
            ("Supports", self.show_supports),
        ]
        
        x = 20
        for label, active in tabs:
            color = C["gold"] if active else C["dim"]
            self.txt(f"[{label}]", x, y, color, "sm")
            x += 100

    def _draw_biography(self, x: int, y: int) -> int:
        """Draw character biography"""
        if not self.selected_unit or not self.selected_unit.background:
            return y
        
        bg = self.selected_unit.background
        y = self.txt("Background", x, y, C["gold"], "md")
        y = self.rule(y)
        y = self.txt(f"Origin: {bg.origin}", x, y, C["text"], "sm")
        y = self.txt(f"Motivation: {bg.motivation}", x, y, C["text"], "sm")
        y = self.txt(f"Secret: {bg.secret}", x, y, C["text"], "sm")
        
        return y

    def _draw_family_tree(self, x: int, y: int) -> int:
        """Draw family relationships"""
        if not self.selected_unit:
            return y

        # FIXED — this used to read self.selected_unit.family (a
        # units.py FamilyNode keyed by numeric uid), which nothing in the
        # active codebase ever populates (unit_factory.build_unit_from_
        # roster() leaves it at its empty default). The real, populated
        # data is character_roster.py's family_relationships dict, with
        # actual names and descriptions -- character_roster.
        # get_family_connections() already resolves it into display-ready
        # records; this tab just never called it.
        import character_roster
        connections = character_roster.get_family_connections(self.selected_unit.uid)
        y = self.txt("Family", x, y, C["gold"], "md")
        y = self.rule(y)

        if not connections:
            return self.txt("No known family connections.", x, y, C["text"], "sm")

        for conn in connections:
            if conn["revealed"]:
                desc = conn["description"].split("known_connection:", 1)[-1].strip()
                y = self.txt(f"{conn['related_name']}: {desc}", x, y, C["text"], "sm")
            else:
                # Not yet revealed to the player in the story -- show that
                # a connection exists without spoiling what it is.
                y = self.txt(f"{conn['related_name']}: (unknown connection)", x, y, C["dim"], "sm")

        return y

    def _draw_support_list(self, x: int, y: int) -> int:
        """Draw support relationships"""
        if not self.selected_unit or not self.selected_unit.support_points:
            return y

        # FIXED — tier math here used to be `min(5, points // 100)`, a
        # 0-5 scale that doesn't match support_conversations.py's real
        # 3-rank (C/B/A) system get_support_bonuses() actually uses (see
        # base_camp.py's MAX_SUPPORT_RANK/RANK_LETTERS, the single source
        # of truth for this scale) -- and it displayed raw uids instead of
        # names.
        import character_roster
        import base_camp

        y = self.txt("Support Relationships", x, y, C["gold"], "md")
        y = self.rule(y)

        for other_uid, points in self.selected_unit.support_points.items():
            tier = self.selected_unit.support_tiers.get(other_uid)
            rank = tier.tier if tier else 0
            rank_letter = base_camp.RANK_LETTERS.get(rank, "—")
            other = character_roster.get_character(other_uid)
            name = other.name if other else f"Unit {other_uid}"
            y = self.txt(f"{name}: Rank {rank_letter} ({points} pts)", x, y, C["text"], "sm")

        return y


class CharacterDetailsPanelSmall(Panel):
    """
    Small character panel for menus showing portrait and basic info.
    Used in character select, party management, etc.
    """
    
    def __init__(self, rect: pygame.Rect, fsm, fmd, flg, portrait_mgr: PortraitManager):
        super().__init__(rect, fsm, fmd, flg)
        self.portrait_mgr = portrait_mgr

    def draw(self, unit, screen: pygame.Surface) -> None:
        """Draw small character details"""
        self.begin()
        
        y = 10
        
        # Portrait (head size)
        portrait_size = 80
        try:
            self.portrait_mgr.show_portrait(
                unit.uid,
                portrait_type=PortraitType.HEAD,
                emotion=PortraitEmotion.NEUTRAL,
                position=(10, y),
            )
        except:
            pygame.draw.rect(self.surf, TEAM_COLOR.get(unit.team, C["dim"]), 
                            (10, y, portrait_size, portrait_size))
        
        # Name and class
        x = portrait_size + 20
        y = self.txt(unit.name, x, y, C["gold"], "md")
        y = self.txt(unit.unit_class, x, y, C["dim"], "sm")
        
        # Quick stats
        y += 5
        y = self.txt(f"Lv {unit.level}", x, y, C["text"], "sm")
        
        hp_pct = max(0.0, unit.hp / max(unit.max_hp, 1))
        self.bar(x, y, 80, 10, hp_pct, _hp_color(hp_pct))
        y = self.txt(f"{unit.hp}/{unit.max_hp}", x + 85, y, C["dim"], "sm")
        
        # Status indicator
        if unit.status:
            y = self.txt(f"Status: {unit.status}", x, y, (255, 100, 100), "sm")
        
        self.blit(screen)
