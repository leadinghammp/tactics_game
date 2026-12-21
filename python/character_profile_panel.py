"""
Character profile panel: displays character details with portrait, stats, 
support relationships, combat history, and equipment.
"""
from __future__ import annotations
import pygame

from ui_panel import Panel, class_label, fit_text, wrap_text
from ui_constants import C, TEAM_COLOR, _hp_color
from character_portrait import PortraitManager, PortraitType, PortraitEmotion
import ui_backdrops
import ui_skin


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
        self.sprite_cache = None      # set by the game, for units with no portrait
        self._tick = 0

    TABS = ("Stats", "Biography", "Family", "Bonds")
    # (label, attribute) in two columns; 30 fills a gauge
    STATS = (("Strength", "strength"), ("Magic", "magic"), ("Skill", "skill"), ("Speed", "speed"),
             ("Luck", "luck"), ("Defence", "defence"), ("Resistance", "resistance"))
    STAT_SCALE = 30

    def draw(self, unit, screen: pygame.Surface) -> None:
        """Draw the character profile: who they are on the left, the open tab on the right."""
        self.selected_unit = unit
        self._tick += 1
        ui_backdrops.draw(screen, "hall", self._tick, shade=130)
        frame = self.rect
        ui_skin.window(screen, frame)
        self._draw_portrait_section(screen, unit)
        self._draw_tabs(screen)

        page = pygame.Rect(frame.x + 340, frame.y + 92, frame.w - 376, frame.h - 180)
        ui_skin.parchment(screen, page)
        inner = page.inflate(-56, -48)
        if self.show_biography:
            self._draw_biography(screen, inner)
        elif self.show_family:
            self._draw_family_tree(screen, inner)
        elif self.show_supports:
            self._draw_support_list(screen, inner)
        else:
            self._draw_stats_section(screen, inner)

        x = frame.x + 340
        y = frame.bottom - 60
        x = ui_skin.key_hint(screen, self.fsm, x, y, "Left / Right", "Change tab")
        ui_skin.key_hint(screen, self.fsm, x, y, "X", "Close")

    # ── helpers ──
    def _write(self, screen, font, x: int, y: int, text: str, color=None) -> None:
        font.render_to(screen, (x, y), text, color or ui_skin.PARCHMENT_INK, shadow=False)

    def _paragraph(self, screen, area: pygame.Rect, y: int, text: str, color=None) -> int:
        for line in wrap_text(self.fsm, text, area.w):
            if y > area.bottom - 20:
                break
            self._write(screen, self.fsm, area.x, y, line, color)
            y += 24
        return y

    def _heading(self, screen, area: pygame.Rect, y: int, text: str) -> int:
        self._write(screen, self.fmd, area.x, y, text, ui_skin.P["ember"][4])
        pygame.draw.rect(screen, ui_skin.P["gold"][3], (area.x, y + 22, area.w, 2))
        return y + 38

    def _draw_portrait_section(self, screen: pygame.Surface, unit) -> None:
        frame = self.rect
        face = pygame.Rect(frame.x + 40, frame.y + 52, 256, 256)
        ui_skin.portrait_frame(screen, face, unit.team)
        picture = self.portrait_mgr.get_portrait_surface(unit.uid, PortraitType.HALF_BODY)
        if picture is None and self.sprite_cache is not None:
            picture = self.sprite_cache.unit(unit, tile_size=face.w)
        if picture is not None:
            if picture.get_width() > face.w or picture.get_height() > face.h:
                picture = pygame.transform.scale(picture, face.size)
            elif picture.get_width() * 2 <= face.w:
                k = face.w // picture.get_width()
                picture = pygame.transform.scale_by(picture, k)
            screen.blit(picture, picture.get_rect(center=face.center))

        cx = face.centerx
        ui_skin.ribbon(screen, (face.x - 14, face.bottom + 24, face.w + 28, 46), ui_skin.CLOTH.get(unit.team, "slate"))
        name = fit_text(self.flg, unit.name, face.w - 20)
        self.flg.render_to(screen, (cx - self.flg.get_rect(name).width // 2, face.bottom + 36), name, ui_skin.TEXT)
        y = face.bottom + 90
        line = f"Level {unit.level} {class_label(unit)}"
        self.fmd.render_to(screen, (cx - self.fmd.get_rect(line).width // 2, y), line, ui_skin.DIM)
        y += 44
        hp = max(0.0, min(1.0, unit.hp / max(unit.max_hp, 1)))
        for label, value, fraction, fill in (
            ("HP", f"{unit.hp}/{unit.max_hp}", hp, _hp_color(hp)),
            ("Experience", f"{unit.exp}/100", unit.exp / 100.0, ui_skin.P["cerulean"][1]),
        ):
            self.fsm.render_to(screen, (face.x, y), label, ui_skin.TEXT)
            self.fsm.render_to(screen, (face.right - self.fsm.get_rect(value).width, y), value, ui_skin.DIM)
            ui_skin.gauge(screen, (face.x, y + 22, face.w, 14), fraction, fill)
            y += 52
        weapon = getattr(unit, "weapon", None)
        held = weapon.get("name", "Weapon") if isinstance(weapon, dict) else "Unarmed"
        self.fsm.render_to(screen, (face.x, y), fit_text(self.fsm, held, face.w), ui_skin.GOLD)

    def _draw_tabs(self, screen: pygame.Surface) -> None:
        current = 1 if self.show_biography else 2 if self.show_family else 3 if self.show_supports else 0
        x = self.rect.x + 340
        for index, label in enumerate(self.TABS):
            tab = pygame.Rect(x, self.rect.y + 40, 150, 40)
            ui_skin.plaque(screen, tab, "selected" if index == current else "normal")
            self.fmd.render_to(screen, (tab.centerx - self.fmd.get_rect(label).width // 2, tab.y + 13), label,
                               ui_skin.GOLD if index == current else ui_skin.TEXT)
            x += 158

    def _draw_stats_section(self, screen: pygame.Surface, area: pygame.Rect) -> None:
        unit = self.selected_unit
        y = self._heading(screen, area, area.y, "Attributes")
        column = area.w // 2
        for index, (label, attr) in enumerate(self.STATS):
            value = getattr(unit, attr, None)
            if value is None:
                continue
            x = area.x + (index % 2) * column
            top = y + (index // 2) * 46
            self._write(screen, self.fsm, x, top, label)
            number = str(value)
            self._write(screen, self.fsm, x + column - 28 - self.fsm.get_rect(number).width, top, number)
            ui_skin.gauge(screen, (x, top + 20, column - 28, 12), value / self.STAT_SCALE, ui_skin.P["gold"][2])
        y += 4 * 46 + 16

        if unit.weapon_ranks:
            y = self._heading(screen, area, y, "Weapon ranks")
            ranks = "     ".join(f"{str(kind).replace('_', ' ').title()} {rank}"
                                 for kind, rank in unit.weapon_ranks.items())
            y = self._paragraph(screen, area, y, ranks) + 12
        if unit.skill_ids:
            y = self._heading(screen, area, y, "Skills")
            names = ", ".join(str(skill).replace("_", " ").capitalize() for skill in unit.skill_ids[:6])
            self._paragraph(screen, area, y, names)

    def _draw_biography(self, screen: pygame.Surface, area: pygame.Rect) -> None:
        import character_roster

        unit = self.selected_unit
        y = self._heading(screen, area, area.y, "Biography")
        story = getattr(unit, "background", None)
        if story:
            for label, text in (("Home", story.origin), ("Why they fight", story.motivation),
                                ("What they keep hidden", story.secret)):
                if text:
                    self._write(screen, self.fsm, area.x, y, label, ui_skin.P["umber"][2])
                    y = self._paragraph(screen, area, y + 24, text) + 14
            return
        # Units built from the roster carry no story record; the roster does.
        record = character_roster.get_character(unit.uid)
        if record is None:
            self._paragraph(screen, area, y, "Nothing is known about them yet.")
            return
        y = self._paragraph(screen, area, y, record.description) + 18
        self._paragraph(screen, area, y, record.background)

    def _draw_family_tree(self, screen: pygame.Surface, area: pygame.Rect) -> None:
        """Draw family relationships"""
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
        y = self._heading(screen, area, area.y, "Family")
        if not connections:
            self._paragraph(screen, area, y, "No family that anyone knows of.")
            return
        for conn in connections:
            self._write(screen, self.fsm, area.x, y, conn["related_name"], ui_skin.P["umber"][2])
            if conn["revealed"]:
                desc = conn["description"].split("known_connection:", 1)[-1].strip()
                y = self._paragraph(screen, area, y + 24, desc) + 14
            else:
                # Not yet revealed to the player in the story -- show that
                # a connection exists without spoiling what it is.
                y = self._paragraph(screen, area, y + 24, "A tie you have not uncovered yet.",
                                    ui_skin.P["ink"][4]) + 14

    def _draw_support_list(self, screen: pygame.Surface, area: pygame.Rect) -> None:
        """Draw support relationships"""
        # FIXED — tier math here used to be `min(5, points // 100)`, a
        # 0-5 scale that doesn't match support_conversations.py's real
        # 3-rank (C/B/A) system get_support_bonuses() actually uses (see
        # base_camp.py's MAX_SUPPORT_RANK/RANK_LETTERS, the single source
        # of truth for this scale) -- and it displayed raw uids instead of
        # names.
        import character_roster
        import base_camp

        unit = self.selected_unit
        y = self._heading(screen, area, area.y, "Bonds")
        if not unit.support_points:
            self._paragraph(screen, area, y, "No bonds yet. They grow through talk back at camp.")
            return
        for other_uid, points in unit.support_points.items():
            if y > area.bottom - 20:
                break
            tier = unit.support_tiers.get(other_uid)
            rank = tier.tier if tier else 0
            other = character_roster.get_character(other_uid)
            name = other.name if other else f"Unit {other_uid}"
            letter = base_camp.RANK_LETTERS.get(rank)
            standing = f"Rank {letter}" if letter else "No rank yet"
            self._write(screen, self.fsm, area.x, y, name)
            self._write(screen, self.fsm, area.x + area.w // 2, y, standing)
            value = f"{points} points"
            self._write(screen, self.fsm, area.right - self.fsm.get_rect(value).width, y, value,
                        ui_skin.P["umber"][2])
            y += 28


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
