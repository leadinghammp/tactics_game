"""
ui_panel.py — Base panel system for UI rendering, sprite caching, and text layout.
All in-game UI elements inherit from Panel base class.
"""
from __future__ import annotations
from typing import Optional, Callable
import pygame
import ui_skin
from ui_constants import C, TEAM_DIM, TEAM_COLOR


class SpriteCache:
    """
    Cache for frequently rendered sprites (unit sprites, tiles, cursors).
    Reduces texture memory and lookup time.
    """
    
    def __init__(self, assets):
        self.assets = assets
        self._fb = {}      # Fallback colored squares
        self._scaled = {}  # Scaled sprites

    def unit(self, unit, anim: str = "idle", frame: int = 0, tile_size: int = 48,
             facing: str = "down") -> Optional[pygame.Surface]:
        """
        Get unit sprite with fallback to solid color.

        Args:
            unit: Unit object
            anim: "idle", "walk", or a clash clip ("windup", "slash", "follow",
                  "block", "parry", "hurt")
            frame: Frame index
            tile_size: Rendered size in pixels
            facing: "down", "left", "right" or "up" (walk and clash clips)

        Returns:
            Pygame Surface or None
        """
        # The class's own map sheet (map_units.py), drawn on the tiles' 32 px
        # grid: scaled by a whole number with nearest-neighbour, never smoothed.
        import map_units
        sheet = map_units.class_key(unit.unit_class)
        if sheet:
            name = map_units.frame_name(anim, facing, frame)
            k = f"mu_{sheet}_{name}_{unit.team}_{tile_size}"
            if k not in self._scaled:
                surf = map_units.frame(sheet, name)
                self._scaled[k] = self._grid_sprite(surf, unit.team, tile_size) if surf else None
            if self._scaled[k]:
                return self._scaled[k]

        # Old reference-sheet sprites, for a class with no map sheet.
        # FIXED — see class_sprites.py for why this resolves via a real
        # class_tree.py lookup + weapon-type mapping rather than a
        # recovered `core.unit_classes.CLASSES` (which never existed).
        from class_sprites import get_sprite_key

        anim = "walk" if anim not in ("walk", "attack") else anim
        key = get_sprite_key(unit.unit_class)
        sz = tile_size - 4
        
        # get_sprite_frame() returns a whole, square, transparent frame
        # already recoloured for the team; here it is scaled to the tile,
        # enemies are turned to face left, and a team-coloured outline is
        # added so sides read at a glance on any terrain.
        surf = self.assets.get_sprite_frame(key, anim, frame, unit.team)
        
        if surf:
            k = f"{key}_{unit.team}_{anim}_{frame}_{sz}"
            if k not in self._scaled:
                self._scaled[k] = self._team_sprite(surf, unit.team, sz)
            return self._scaled[k]
        else:
            return self._fb_(unit.team, sz)

    @staticmethod
    def _grid_sprite(surf: pygame.Surface, team: str, size: int) -> pygame.Surface:
        """A 32 px map frame on a size x size surface: scaled by the largest
        whole number that fits (nearest-neighbour, so art pixels stay square
        and line up with the tiles), feet kept on the bottom, and a one-pixel
        team-coloured rim outside the figure's own outline."""
        k = max(1, size // surf.get_width())
        body = pygame.transform.scale(surf, (surf.get_width() * k, surf.get_height() * k))
        out = pygame.Surface((size, size), pygame.SRCALPHA)
        x, y = (size - body.get_width()) // 2, size - body.get_height()
        halo = pygame.mask.from_surface(body, 100).to_surface(
            setcolor=(*TEAM_COLOR.get(team, C["white"]), 255), unsetcolor=(0, 0, 0, 0))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            out.blit(halo, (x + dx, y + dy))
        out.blit(body, (x, y))
        return out

    @staticmethod
    def _team_sprite(surf: pygame.Surface, team: str, size: int) -> pygame.Surface:
        """Scale a square sprite frame to `size` and add a team-coloured outline."""
        edge = max(1, size // 40)
        inner = max(1, size - 2 * edge)
        body = pygame.transform.smoothscale(surf, (inner, inner))
        if team == "enemy":
            body = pygame.transform.flip(body, True, False)
        halo = pygame.mask.from_surface(body, 100).to_surface(
            setcolor=(*TEAM_COLOR.get(team, C["white"]), 255), unsetcolor=(0, 0, 0, 0))
        out = pygame.Surface((size, size), pygame.SRCALPHA)
        for dx in range(-edge, edge + 1):
            for dy in range(-edge, edge + 1):
                if dx or dy:
                    out.blit(halo, (edge + dx, edge + dy))
        out.blit(body, (edge, edge))
        return out

    def tile_surf(self, ter_key: str, tile_size: int = 60, variant: int = 0) -> Optional[pygame.Surface]:
        """
        Get terrain tile sprite.
        
        Args:
            ter_key: Terrain key (e.g., "grass", "forest")
            tile_size: Rendered size in pixels
            variant: Which of the terrain's alternative looks to use (wraps)
        
        Returns:
            Pygame Surface, or None if the tile sheet has no art for this
            terrain (callers should then draw a flat colour instead)
        """
        from map_engine import TERRAIN
        
        ter = TERRAIN.get(ter_key)
        if not ter:
            return None
        
        n = self.assets.get_tile_variants(ter.tile_id)
        if not n:
            return None
        variant %= n
        k = f"tile_{ter.tile_id}_{variant}_{tile_size}"
        if k not in self._scaled:
            surf = self.assets.get_tile(ter.tile_id, scale=1, variant=variant)
            if not surf:
                return None
            self._scaled[k] = pygame.transform.smoothscale(surf, (tile_size, tile_size))
        return self._scaled[k]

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


# ─── Battle sidebar ───
# The map is drawn in the area left of the right-hand panel column
# (ui_constants._panel_w / _map_origin). Everything textual that used to be
# blitted on top of the map (selected-unit box, forecast, status and
# level-up messages, item list, weather) is laid out in that column instead,
# so nothing covers tiles, units or their name labels.

def wrap_text(font, text: str, max_w: int) -> list[str]:
    """Greedy word-wrap `text` to `max_w` pixels for a freetype font."""
    lines: list[str] = []
    for para in str(text).split("\n"):
        cur = ""
        for word in para.split(" "):
            trial = f"{cur} {word}" if cur else word
            if cur and font.get_rect(trial).width > max_w:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
    return lines


def fit_text(font, text: str, max_w: int, size: int = 0) -> str:
    """Shorten `text` with an ellipsis until it fits in `max_w` pixels
    (`size` overrides the font's default point size, 0 = default)."""
    text = str(text)
    if font.get_rect(text, size=size).width <= max_w:
        return text
    while len(text) > 1 and font.get_rect(text + "…", size=size).width > max_w:
        text = text[:-1]
    return text.rstrip() + "…"


def class_label(unit) -> str:
    """A unit's class as it should read on screen ("brigand" -> "Brigand")."""
    words = str(unit.unit_class).replace("_", " ").split()
    return " ".join(word[:1].upper() + word[1:] for word in words)


def hp_color(pct: float) -> tuple:
    """Green / amber / red by remaining HP fraction."""
    return (90, 210, 90) if pct > 0.5 else (230, 190, 60) if pct > 0.25 else (225, 70, 60)


_PLAYER_PHASES = {"IDLE", "SELECTED", "MOVED", "FORECAST", "INVENTORY", "COMBAT_ANIM"}


def draw_battle_sidebar(game, screen: pygame.Surface, extra: list | None = None) -> None:
    """
    Draw the right-hand battle info column.

    Args:
        game: the TacticsGame (read-only: map, units, cursor, fonts, messages)
        screen: target surface
        extra: optional [(text, color), ...] block for the current action
               (combat forecast, item list); long lines are wrapped
    """
    from ui_constants import _panel_w

    fsm, fmd, flg = game.fsm, game.fmd, game.flg
    sw, sh = screen.get_size()
    pw = _panel_w(screen)
    x0 = sw - pw
    pad = 20
    x = x0 + pad
    inner = pw - pad - 14

    ui_skin.column(screen, (x0, 0, pw, sh))

    def text(s, y, font=fsm, color=C["text"], lh=20, dx=0):
        font.render_to(screen, (x + dx, y), fit_text(font, s, inner - dx), fgcolor=color)
        return y + lh

    def rule(y):
        ui_skin.rule(screen, x, y + 2, inner)
        return y + 18

    def block(s, y, font=fsm, color=C["text"], lh=20):
        for ln in wrap_text(font, s, inner):
            y = text(ln, y, font, color, lh)
        return y

    # ── Chapter / turn ──
    y = 16
    y = text(f"Chapter {getattr(game, 'chapter', '?')}", y, flg, C["gold"], 30)
    gmap = getattr(game, "map", None)
    if gmap is not None and getattr(gmap, "name", ""):
        y = text(gmap.name, y, fsm, C["dim"])
    phase_name = getattr(getattr(game, "phase", None), "name", "")
    theirs = getattr(game, "_enemy_active", False)
    if theirs:
        side = "Enemy turn"
    elif phase_name in _PLAYER_PHASES or phase_name in ("MOVING", "CONFIRM"):
        side = "Your turn"
    else:
        side = phase_name.replace("_", " ").title()
    y += 4
    ui_skin.ribbon(screen, (x - 6, y, inner + 12, 34), "ember" if theirs else "cerulean")
    line = f"Turn {getattr(game, 'turn', 1)}  ·  {side}"
    width = fmd.get_rect(line).width
    fmd.render_to(screen, (x + (inner - width) // 2, y + 10), line, fgcolor=C["white"])
    y += 44
    if gmap is not None:
        for obj in getattr(gmap, "objectives", [])[:2]:
            label = getattr(obj, "label", "") or getattr(obj, "kind", "")
            if label:
                y = text(f"Goal: {str(label).replace('_', ' ').capitalize()}", y, fsm, C["dim"])
    weather = getattr(game, "current_weather", None)
    w_name = getattr(weather, "display_name", "")
    if w_name and w_name.lower() != "clear":
        y = text(f"Weather: {w_name}", y, fsm, C["blue_light"])
    y = rule(y)

    # ── Unit under the cursor (or the selected unit) ──
    cx, cy = getattr(game, "cursor_pos", (0, 0))
    units = [u for u in list(getattr(game, "player_units", [])) + list(getattr(game, "enemy_units", []))
             if u.is_alive]
    focus = next((u for u in units if (u.x, u.y) == (cx, cy)), None) or getattr(game, "selected_unit", None)
    if focus is not None:
        y = _draw_unit_card(game, screen, focus, x, y, inner)
    else:
        y = text("No one here.", y, fsm, C["dim"])
    y = rule(y)

    # ── Terrain under the cursor ──
    if gmap is not None and gmap.in_bounds(cx, cy):
        from map_engine import TERRAIN
        ter = TERRAIN.get(gmap.grid[cy][cx])
        if ter is not None:
            y = text(f"{ter.name}  ({cx}, {cy})", y, fmd, C["text"], 24)
            if not (ter.passable_foot or ter.passable_mount):
                y = text("No way through", y, fsm, C["red_light"])
            else:
                bits = [f"DEF +{ter.def_bonus}", f"AVO +{ter.avo_bonus}"]
                if getattr(ter, "heal_pct", 0):
                    bits.append(f"Heal {ter.heal_pct}%")
                y = text("   ".join(bits), y, fsm, C["dim"])
        y = rule(y)

    # ── Current action (forecast / items) and messages ──
    shown = False
    for s, color in (extra or []):
        y = block(s, y, fsm, color, 20)
        shown = True
    status = getattr(game, "_status_message", "")
    if status:
        y = block(status, y + (6 if shown else 0), fsm, C["gold"])
        shown = True
    for msg in getattr(game, "_levelup_messages", []) or []:
        y = block(msg, y, fsm, C["green_light"])
        shown = True
    if shown:
        y = rule(y)

    # ── Legend (pinned to the bottom, skipped if the column is full) ──
    ly = sh - 132
    if y <= ly:
        for fill, edge, label in (
            (C["move_fill"], C["move_edge"], "Can move"),
            (C["atk_fill"], C["atk_edge"], "Can strike"),
        ):
            swatch = pygame.Surface((16, 16), pygame.SRCALPHA)
            swatch.fill(fill)
            screen.blit(swatch, (x, ly))
            pygame.draw.rect(screen, edge, (x, ly, 16, 16), 2)
            text(label, ly + 1, fsm, C["text"], dx=26)
            ly += 22
        for team, label in (("player", "Your company"), ("enemy", "Foes")):
            ui_skin.shield(screen, x - 3, ly - 5, team)
            text(label, ly + 1, fsm, C["text"], dx=26)
            ly += 24
        on = bool(getattr(game, "_show_enemy_range", False))
        text(f"[E] Foes' reach: {'shown' if on else 'hidden'}", ly + 8, fsm, C["gold"] if on else C["dim"])


def _draw_unit_card(game, screen: pygame.Surface, unit, x: int, y: int, width: int) -> int:
    """Portrait + name/class/HP + weapon and stats for one unit. Returns next y."""
    fsm, fmd = game.fsm, game.fmd
    team_col = TEAM_COLOR.get(unit.team, C["text"])
    box = 64

    # Portrait: real/placeholder head for registered characters, otherwise
    # the unit's own map sprite (generic enemies have no portrait at all).
    y += 6
    face_rect = pygame.Rect(x + 6, y, box, box)
    ui_skin.portrait_frame(screen, face_rect, unit.team)
    face = None
    mgr = getattr(game, "portrait_manager", None)
    if unit.team == "player" and mgr is not None and hasattr(mgr, "get_portrait_surface"):
        face = mgr.get_portrait_surface(unit.uid)
    if face is not None:
        if face.get_size() != (box, box):
            face = pygame.transform.smoothscale(face, (box, box))
        screen.blit(face, face_rect.topleft)
    else:
        sprite = game.sprite_cache.unit(unit, tile_size=box)
        if sprite:
            screen.blit(sprite, (face_rect.x + (box - sprite.get_width()) // 2,
                                 face_rect.y + (box - sprite.get_height()) // 2))

    tx = face_rect.right + 14
    tw = x + width - tx
    fmd.render_to(screen, (tx, y - 2), fit_text(fmd, unit.name, tw), fgcolor=team_col)
    fsm.render_to(screen, (tx, y + 19), fit_text(fsm, class_label(unit), tw), fgcolor=C["dim"])
    pct = max(0.0, min(1.0, unit.hp / max(unit.max_hp, 1)))
    ui_skin.gauge(screen, (tx, y + 38, tw, 12), pct, hp_color(pct))
    fsm.render_to(screen, (tx, y + 55), f"HP {unit.hp}/{unit.max_hp}", fgcolor=C["text"])
    # Level sits here so a long class name gets its own line.
    level = f"Lv {unit.level}"
    fsm.render_to(screen, (tx + tw - fsm.get_rect(level).width, y + 55), level, fgcolor=C["dim"])
    y += box + 16

    weapon = getattr(unit, "weapon", None)
    w_name = weapon.get("name", "Weapon") if isinstance(weapon, dict) else "Unarmed"
    fsm.render_to(screen, (x, y), fit_text(fsm, w_name, width), fgcolor=C["text"])
    y += 24
    stats = [("STR", "strength"), ("MAG", "magic"), ("SKL", "skill"),
             ("SPD", "speed"), ("DEF", "defence"), ("RES", "resistance")]
    col_w = width // 3
    for i, (label, attr) in enumerate(stats):
        sx, sy = x + (i % 3) * col_w, y + (i // 3) * 20
        fsm.render_to(screen, (sx, sy), label, fgcolor=C["dim"])
        fsm.render_to(screen, (sx + fsm.get_rect(label).width + 8, sy), str(getattr(unit, attr, "-")),
                      fgcolor=C["text"])
    y += 44
    if unit.team == "player":
        if getattr(unit, "attacked", False):
            state, col = "Done for this turn", C["dim"]
        elif getattr(unit, "moved", False):
            state, col = "Moved, can still act", C["gold"]
        else:
            state, col = "Ready", C["green_light"]
        fsm.render_to(screen, (x, y), state, fgcolor=col)
        y += 20
    return y
