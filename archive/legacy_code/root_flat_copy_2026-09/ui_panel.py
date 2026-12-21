"""
ui_panel.py — Base panel system for UI rendering, sprite caching, and text layout.
All in-game UI elements inherit from Panel base class.
"""
from __future__ import annotations
from typing import Optional, Callable
import pygame
from ui_constants import C, TEAM_DIM


class SpriteCache:
    """
    Cache for frequently rendered sprites (unit sprites, tiles, cursors).
    Reduces texture memory and lookup time.
    """
    
    def __init__(self, assets):
        self.assets = assets
        self._fb = {}      # Fallback colored squares
        self._scaled = {}  # Scaled sprites

    def unit(self, unit, anim: str = "walk", frame: int = 0, tile_size: int = 48) -> Optional[pygame.Surface]:
        """
        Get unit sprite with fallback to solid color.
        
        Args:
            unit: Unit object
            anim: Animation name ("walk", "attack")
            frame: Frame index
            tile_size: Rendered size in pixels
        
        Returns:
            Pygame Surface or None
        """
        # FIXED — see class_sprites.py for why this resolves via a real
        # class_tree.py lookup + weapon-type mapping rather than a
        # recovered `core.unit_classes.CLASSES` (which never existed).
        from class_sprites import get_sprite_key
        
        key = get_sprite_key(unit.unit_class)
        sz = tile_size - 4
        
        surf = self.assets.get_sprite_frame(key, anim, frame)
        
        if surf:
            return self._sc(f"{key}_{unit.team}_{anim}_{frame}_{sz}", surf, sz, sz)
        else:
            return self._fb_(unit.team, sz)

    def tile_surf(self, ter_key: str, tile_size: int = 60) -> Optional[pygame.Surface]:
        """
        Get terrain tile sprite.
        
        Args:
            ter_key: Terrain key (e.g., "grass", "forest")
            tile_size: Rendered size in pixels
        
        Returns:
            Pygame Surface or None
        """
        from map_engine import TERRAIN
        
        ter = TERRAIN.get(ter_key)
        if not ter:
            return None
        
        surf = self.assets.get_tile(ter.tile_id, scale=1)
        if not surf:
            return None
        
        return self._sc(f"tile_{ter.tile_id}_{tile_size}", surf, tile_size, tile_size)

    def cursor(self, frame: int, tile_size: int = 48) -> Optional[pygame.Surface]:
        """Get animated cursor sprite"""
        s = getattr(self.assets, 'get_cursor', lambda f: None)(frame % 2)
        if not s:
            return None
        return self._sc(f"cursor_{frame % 2}_{tile_size}", s, tile_size, tile_size)

    def range_tile(self, kind: str, tile_size: int = 48) -> Optional[pygame.Surface]:
        """Get range highlight overlay"""
        s = getattr(self.assets, 'get_range_tile', lambda k: None)(kind)
        if not s:
            return None
        return self._sc(f"rt_{kind}_{tile_size}", s, tile_size, tile_size)

    def _sc(self, key: str, surf: pygame.Surface, w: int, h: int) -> pygame.Surface:
        """Scale and cache sprite"""
        k = f"{key}_{w}_{h}"
        if k not in self._scaled:
            self._scaled[k] = pygame.transform.scale(surf, (w, h))
        return self._scaled[k]

    def _fb_(self, team: str, size: int) -> pygame.Surface:
        """Fallback colored square for missing sprites"""
        k = f"fb_{team}_{size}"
        if k not in self._fb:
            s = pygame.Surface((size, size), pygame.SRCALPHA)
            s.fill((*TEAM_DIM.get(team, C["dim"]), 200))
            self._fb[k] = s
        return self._fb[k]

    def clear(self) -> None:
        """Clear cache to free memory"""
        self._scaled.clear()


class Panel:
    """
    Base class for all UI panels.
    Handles text rendering, layout, and drawing.
    """
    
    _LH = {
        "sm": 14,
        "md": 18,
        "lg": 24,
    }

    def __init__(self, rect: pygame.Rect, fsm: pygame.freetype.Font, 
                 fmd: pygame.freetype.Font, flg: pygame.freetype.Font):
        """
        Initialize panel.
        
        Args:
            rect: Panel bounding rectangle (x, y, w, h)
            fsm: Small font
            fmd: Medium font
            flg: Large font
        """
        self.rect = rect
        self.fsm = fsm
        self.fmd = fmd
        self.flg = flg
        self.surf = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)

    def begin(self) -> None:
        """Clear and draw panel background"""
        self.surf.fill((0, 0, 0, 0))
        self.surf.fill((*C["panel"], 240))
        pygame.draw.rect(self.surf, C["panel_border"], (0, 0, self.rect.w, self.rect.h), 2)

    def end(self, screen: pygame.Surface) -> None:
        """Draw panel to screen"""
        screen.blit(self.surf, self.rect.topleft)

    def txt(self, text: str, x: int, y: int, 
            color: tuple | None = None, size: str = "md") -> int:
        """
        Render text line in panel.
        
        Args:
            text: Text to render
            x: X position within panel
            y: Y position within panel
            color: Text color (default: white)
            size: Font size ("sm", "md", "lg")
        
        Returns:
            Y position of next line
        """
        if y >= self.rect.h - 4:
            return y + self._LH.get(size, 18)
        
        f = {"sm": self.fsm, "md": self.fmd, "lg": self.flg}.get(size, self.fmd)
        col = color if isinstance(color, (tuple, list, pygame.Color)) else C["text"]
        
        max_w = self.rect.w - x - 4
        txt = str(text)
        
        # Truncate if too wide
        if f.get_rect(txt).width > max_w:
            f = self.fsm
            size = "sm"
        
        while f.get_rect(txt).width > max_w and len(txt) > 1:
            txt = txt[:-2] + "…"
        
        # Render with clipping
        self.surf.set_clip(pygame.Rect(x, y, max_w, self._LH.get(size, 18)))
        f.render_to(self.surf, (x, y), txt, fgcolor=col)
        self.surf.set_clip(None)
        
        return y + self._LH.get(size, 18)

    def rule(self, y: int) -> int:
        """Draw horizontal separator line"""
        pygame.draw.line(self.surf, C["panel_border"], (4, y), (self.rect.w - 4, y))
        return y + 5

    def bar(self, x: int, y: int, w: int, h: int, pct: float, col: tuple) -> None:
        """
        Draw a progress bar.
        
        Args:
            x, y: Position
            w, h: Width, height
            pct: Percentage filled (0.0-1.0)
            col: Bar color
        """
        pct = max(0.0, min(1.0, pct))
        pygame.draw.rect(self.surf, C["black"], (x, y, w, h))
        pygame.draw.rect(self.surf, col, (x, y, int(w * pct), h))
        pygame.draw.rect(self.surf, C["panel_border"], (x, y, w, h), 1)

    def icon(self, x: int, y: int, size: int, color: tuple) -> None:
        """Draw colored square icon"""
        pygame.draw.rect(self.surf, color, (x, y, size, size))

    def blit(self, screen: pygame.Surface) -> None:
        """Draw panel to screen"""
        screen.blit(self.surf, self.rect.topleft)


class StatPanel(Panel):
    """Panel displaying unit stats"""
    
    def draw(self, unit, screen: pygame.Surface) -> None:
        """Draw unit stats panel"""
        self.begin()
        y = 10
        
        # Name & Level
        y = self.txt(f"{unit.name}", 10, y, C["gold"], size="lg")
        y = self.txt(f"Lv. {unit.level} {unit.unit_class}", 10, y, C["dim"], size="sm")
        y = self.rule(y)
        
        # HP
        hp_pct = max(0.0, unit.hp / max(unit.max_hp, 1))
        y = self.txt(f"HP", 10, y, C["text"], size="sm")
        self.bar(10, y, 150, 12, hp_pct, (100, 200, 80))
        y = self.txt(f"{unit.hp}/{unit.max_hp}", 165, y, C["text"], size="sm")
        y += 5
        
        # EXP
        exp_pct = unit.exp / 100.0
        y = self.txt(f"EXP", 10, y, C["text"], size="sm")
        self.bar(10, y, 150, 12, exp_pct, (100, 150, 255))
        y = self.txt(f"{unit.exp}/100", 165, y, C["text"], size="sm")
        y += 10
        
        # Stats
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
        
        for name, val in stats:
            y = self.txt(f"{name}: {val:>2}", 10, y, C["text"], size="sm")
        
        self.blit(screen)


class InventoryPanel(Panel):
    """Panel displaying unit inventory"""
    
    def draw(self, unit, screen: pygame.Surface) -> None:
        """Draw inventory panel"""
        self.begin()
        y = 10
        
        y = self.txt(f"Inventory", 10, y, C["gold"], size="lg")
        y = self.rule(y)
        
        if not unit.inventory:
            y = self.txt("(Empty)", 10, y, C["dim"], size="sm")
        else:
            for i, item in enumerate(unit.inventory):
                marker = "→" if i == unit.equipped else " "
                name = item.get("name", "Item")
                uses = item.get("uses", "∞")
                y = self.txt(f"{marker} {name} ({uses})", 10, y, C["text"], size="sm")
        
        self.blit(screen)
