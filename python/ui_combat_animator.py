"""
Combat animator: procedural combat sequence rendering with hit previews,
damage numbers, and audio feedback.
"""
from __future__ import annotations
import math
import random
import pygame

from ui_constants import _hp_color
from ui_sfx import SFX
from ui_font import PixelFont
import ui_backdrops
import ui_skin


class CombatAnimator:
    """Animate combat sequences with unit movement, impacts, and damage numbers"""
    
    # Layout constants
    SPRITE_SCALE = 4
    SPRITE_SIZE = SPRITE_SCALE * 64
    PAD = 40
    SLIDE_SPEED = 8
    BAR_W = 180
    BAR_H = 16
    ANIM_FPS = 8
    
    # Combat sequence
    _ORDER = ["INTRO", "CLASH", "RECOIL", "COUNTER", "RECOIL2", "DBL", "RECOIL3", "OUTRO"]

    def __init__(self, attacker, defender, forecast, assets, font_md, font_lg,
                 strikes=None, atk_hp0=None, dfd_hp0=None):
        """Initialize combat animator"""
        self.atk = attacker
        self.dfd = defender
        self.fc = forecast
        self.assets = assets
        self.fmd = font_md
        self.flg = font_lg
        self._small = PixelFont(14)
        self._large = PixelFont(24)
        
        # Health tracking (actual, display, ghost for lerp)
        # Start from the HP the units had BEFORE the fight was resolved; the
        # strikes carry the true HP after each blow.
        ahp = float(attacker.hp if atk_hp0 is None else atk_hp0)
        dhp = float(defender.hp if dfd_hp0 is None else dfd_hp0)
        self.atk_hp = self.atk_hp_disp = self.atk_hp_ghost = ahp
        self.dfd_hp = self.dfd_hp_disp = self.dfd_hp_ghost = dhp
        self._strikes = list(strikes or [])
        self._strike_idx = 0
        
        # Build hit sequence based on forecast
        self._hits = self._build_hit_sequence()
        
        # Animation state
        self._state = "INTRO"
        self._t = 0.0
        self._alpha = 0
        self.done = False
        self.log = []
        
        # Unit positioning and animation
        self._atk_x = self._dfd_x = self._atk_x0 = self._dfd_x0 = 0.0
        self._positions_set = False
        self._atk_anim = self._dfd_anim = "walk"
        self._atk_flip = False
        self._dfd_flip = True
        self._atk_shake = self._dfd_shake = 0
        
        # Sprite animation
        self._anim_tick = 0
        self._sprite_frame = 0
        
        # Visual effects
        self._miss_flash = self._crit_flash = 0
        self._damage_numbers: list = []

    def _build_hit_sequence(self) -> list[dict]:
        """The strikes to animate.

        These come from combat.resolve_combat()'s own "strikes" list, so what
        the player sees is exactly what happened: same hits and misses, same
        damage, same crits, and no strikes after a unit has been killed.
        (This used to re-roll its own dice from the forecast, which could show
        a dead unit countering and HP that never matched the real result.)
        """
        return list(self._strikes)

    def _advance(self) -> None:
        """Compatibility shim: leave the current state for the next one."""
        self._t = 0
        self._state = "OUTRO" if self._strike_idx >= len(self._hits) else "STRIKE"

    def update(self) -> None:
        """Update animation state"""
        if self.done:
            return

        self._t += 1
        self._anim_tick += 1

        # Sprite frame animation
        if self._anim_tick >= 60 // self.ANIM_FPS:
            self._anim_tick = 0
            self._sprite_frame = (self._sprite_frame + 1) % 4

        # HP bar lerp
        for attr, real_hp in [("atk_hp_disp", self.atk_hp), ("dfd_hp_disp", self.dfd_hp)]:
            current = getattr(self, attr)
            if current > real_hp:
                setattr(self, attr, max(real_hp, current - 1.2))

        # Decay effect timers
        for attr in ["_atk_shake", "_dfd_shake", "_miss_flash", "_crit_flash"]:
            val = getattr(self, attr)
            if val > 0:
                setattr(self, attr, val - 1)

        state = self._state

        if state == "INTRO":
            self._alpha = min(255, self._alpha + 12)
            self._atk_anim = self._dfd_anim = "walk"
            self._atk_x += (self._atk_x0 - self._atk_x) * 0.18
            self._dfd_x += (self._dfd_x0 - self._dfd_x) * 0.18
            if abs(self._atk_x - self._atk_x0) < 2 and abs(self._dfd_x - self._dfd_x0) < 2 and self._t > 20:
                self._atk_x, self._dfd_x = self._atk_x0, self._dfd_x0
                self._advance()

        elif state == "STRIKE":
            ev = self._hits[self._strike_idx]
            if ev["actor"] == "atk":
                self._atk_anim = "attack"
                goal = self._dfd_x - self.SPRITE_SIZE
                self._atk_x = min(goal, self._atk_x + self.SLIDE_SPEED * 2)
                arrived = self._atk_x >= goal
            else:
                self._dfd_anim = "attack"
                goal = self._atk_x + self.SPRITE_SIZE
                self._dfd_x = max(goal, self._dfd_x - self.SLIDE_SPEED * 2)
                arrived = self._dfd_x <= goal
            if arrived:
                self._apply_hit(ev)
                self._state, self._t = "RECOIL", 0

        elif state == "RECOIL":
            self._atk_x += (self._atk_x0 - self._atk_x) * 0.22
            self._dfd_x += (self._dfd_x0 - self._dfd_x) * 0.22
            ev = self._hits[self._strike_idx]
            hold = 45 if ev.get("lethal") else 18   # linger on a kill
            if self._t > hold:
                self._atk_anim = self._dfd_anim = "walk"
                self._strike_idx += 1
                # A kill ends the exchange; nothing strikes after it.
                stop = ev.get("lethal") or self._strike_idx >= len(self._hits)
                self._state = "OUTRO" if stop else "STRIKE"
                self._t = 0

        elif state == "OUTRO":
            self._alpha = max(0, self._alpha - 10)
            if self._alpha == 0:
                self.done = True

    def _apply_hit(self, ev: dict) -> None:
        """Show one real strike (a hit or a miss) and update HP to its true value."""
        is_dfd = ev["actor"] == "atk"          # the attacker strikes the defender
        striker = self.atk if is_dfd else self.dfd
        struck = self.dfd if is_dfd else self.atk
        target_pfx = "dfd" if is_dfd else "atk"
        x_base = int(self._dfd_x if is_dfd else self._atk_x)

        SFX and SFX.play("attack", 0.8)

        if not ev["hit"]:
            self.log.append(f"{striker.name} misses.")
            self._miss_flash = 30
            SFX and SFX.play("miss", 0.7)
            self._damage_numbers.append([x_base + self.SPRITE_SIZE // 2 - 20, 128,
                                         "MISS", (220, 220, 80), 45])
            return

        dmg, is_crit = ev["dmg"], ev["crit"]
        self.log.append(f"Critical hit! {struck.name} takes {dmg} damage." if is_crit
                        else f"{striker.name} hits {struck.name} for {dmg}.")
        if ev["target_hp"] <= 0:
            self.log.append(f"{struck.name} falls.")
        SFX and SFX.play("crit" if is_crit else "hit", 0.9 if is_crit else 0.8)
        if is_crit:
            self._crit_flash = 45
        if is_dfd:
            self._dfd_shake = 18
        else:
            self._atk_shake = 18

        setattr(self, f"{target_pfx}_hp_ghost", getattr(self, f"{target_pfx}_hp_disp"))
        setattr(self, f"{target_pfx}_hp", float(max(0, ev["target_hp"])))
        if ev["target_hp"] <= 0:
            SFX and SFX.play("defeat", 0.85)

        col = (255, 230, 0) if is_crit else (255, 80, 80)
        self._damage_numbers.append([x_base + self.SPRITE_SIZE // 2 - 18, 118,
                                     f"-{dmg}!" if is_crit else f"-{dmg}", col, 55])

    def draw(self, screen: pygame.Surface, font_sm: pygame.freetype.Font) -> None:
        """Render combat animation"""
        sw, sh = screen.get_width(), screen.get_height()
        W = min(sw - 40, 760)
        H = 420
        # Centre over the map area (left of the battle sidebar column),
        # not the whole window, so the sidebar stays readable.
        from ui_constants import _panel_w
        px, py = max(0, (sw - _panel_w(screen) - W) // 2), (sh - H) // 2
        
        # Initialize positions on first draw
        if not self._positions_set:
            self._atk_x0 = float(self.PAD)
            self._dfd_x0 = float(W - self.PAD - self.SPRITE_SIZE)
            self._atk_x = -float(self.SPRITE_SIZE)
            self._dfd_x = float(W)
            self._positions_set = True
        
        # The arena inside a gilt window
        bg = pygame.Surface((W, H), pygame.SRCALPHA)
        ui_skin.window(bg, (0, 0, W, H))
        bg.blit(ui_backdrops.arena(W - 20, H - 20), (10, 10))
        ui_skin.parchment(bg, (10, H - 66, W - 20, 56))

        # Update ghost HP (damage absorption animation)
        for pfx, dv in [("atk", self.atk_hp_disp), ("dfd", self.dfd_hp_disp)]:
            v = getattr(self, f"{pfx}_hp_ghost")
            if v > dv:
                setattr(self, f"{pfx}_hp_ghost", max(dv, v - 0.5))

        # Draw units
        self._draw_combatant(bg, self.atk, int(self._atk_x), self.atk.team, font_sm,
                            self._atk_anim, self._atk_flip, self._atk_shake)
        self._draw_combatant(bg, self.dfd, int(self._dfd_x), self.dfd.team, font_sm,
                            self._dfd_anim, self._dfd_flip, self._dfd_shake)

        # Draw effects
        if self._crit_flash > 0:
            flash = pygame.Surface((W - 20, H - 20), pygame.SRCALPHA)
            flash.fill((255, 214, 120, min(150, self._crit_flash * 5)))
            bg.blit(flash, (10, 10))
            self._shout(bg, W // 2, 84, "CRITICAL!", ui_skin.GOLD)

        # The last two things that happened, written on the parchment strip
        for i, ln in enumerate(self.log[-2:]):
            width = self._small.get_rect(ln).width
            self._small.render_to(bg, ((W - width) // 2, H - 56 + i * 22), ln,
                                  ui_skin.PARCHMENT_INK, shadow=False)

        # Draw damage numbers
        alive_nums = []
        for num in self._damage_numbers:
            nx, ny, lbl, col, lt = num
            if lt > 0:
                alpha = min(255, int(lt * 4.6))
                self._large.render_to(bg, (nx, ny), lbl, (*col[:3], alpha))
                num[1] -= 1
                num[4] -= 1
                alive_nums.append(num)

        self._damage_numbers = alive_nums
        bg.set_alpha(max(0, min(255, self._alpha)))
        screen.blit(bg, (px, py))
        self.update()

    def _shout(self, surf: pygame.Surface, cx: int, y: int, word: str, color) -> None:
        """A large word on a red ribbon in the middle of the arena."""
        width = self._large.get_rect(word).width + 70
        ui_skin.ribbon(surf, (cx - width // 2, y, width, 46), "ember")
        self._large.render_to(surf, (cx - self._large.get_rect(word).width // 2, y + 13), word, color)

    def _draw_combatant(self, surf: pygame.Surface, unit, x: int, team: str,
                       font_sm: pygame.freetype.Font, anim: str, flip: bool, shake: int) -> None:
        """Draw a single combatant unit"""
        # FIXED — see class_sprites.py for why this resolves via a real
        # class_tree.py lookup + weapon-type mapping rather than a
        # recovered `core.unit_classes.CLASSES` (which never existed).
        from class_sprites import get_sprite_key
        
        y_sp = 40
        sx = x + (int(math.sin(shake * 1.8) * 5) if shake > 0 else 0)

        # Get sprite
        key = get_sprite_key(unit.unit_class)
        # Walk has 4 frames and attack 3; wrap rather than ask for a frame
        # the strip doesn't have (which fell through to the flat rectangle).
        n_frames = max(1, self.assets.get_frame_count(anim))
        fs = self.assets.get_sprite_frame(key, anim, self._sprite_frame % n_frames, team)

        size = self.SPRITE_SIZE - 48
        inset = (self.SPRITE_SIZE - size) // 2
        if fs:
            # nearest-neighbour keeps the figure's pixels square
            sc = pygame.transform.scale(fs, (size, size))
            if flip:
                sc = pygame.transform.flip(sc, True, False)
            if (self.atk_hp if unit is self.atk else self.dfd_hp) <= 0:
                sc = sc.copy()
                sc.fill((90, 80, 100, 255), special_flags=pygame.BLEND_RGBA_MULT)
            surf.blit(sc, (sx + inset, y_sp + 30))
        else:
            color = ui_skin.P[ui_skin.CLOTH.get(team, "slate")][3]
            pygame.draw.rect(surf, color, (sx + inset, y_sp + 30, size, size))

        cx = x + self.SPRITE_SIZE // 2
        small = font_sm if isinstance(font_sm, PixelFont) else self._small

        # Name plate
        name_w = max(150, small.get_rect(unit.name, size=14).width + 56)
        ui_skin.ribbon(surf, (cx - name_w // 2, 18, name_w, 32), ui_skin.CLOTH.get(team, "slate"))
        small.render_to(surf, (cx - small.get_rect(unit.name, size=14).width // 2, 27),
                        unit.name, ui_skin.TEXT, size=14)

        if (self.atk_hp if unit is self.atk else self.dfd_hp) <= 0:
            word_w = small.get_rect("FALLEN", size=14).width
            ui_skin.plaque(surf, (cx - word_w // 2 - 14, y_sp + 100, word_w + 28, 26), "cancel")
            small.render_to(surf, (cx - word_w // 2, y_sp + 106), "FALLEN", ui_skin.TEXT, size=14)

        # HP bar
        bx = cx - self.BAR_W // 2
        by = y_sp + self.SPRITE_SIZE - 20

        pfx = "atk" if unit is self.atk else "dfd"
        gv = getattr(self, f"{pfx}_hp_ghost")
        dv = getattr(self, f"{pfx}_hp_disp")
        mh = max(unit.max_hp, 1)
        gp = max(0.0, min(1.0, gv / mh))
        dp = max(0.0, min(1.0, dv / mh))

        ui_skin.panel(surf, (bx - 8, by - 8, self.BAR_W + 16, 52))
        ui_skin.gauge(surf, (bx, by, self.BAR_W, self.BAR_H), dp, _hp_color(dp), ghost=gp)
        label = f"HP {int(dv)}/{unit.max_hp}"
        small.render_to(surf, (cx - small.get_rect(label, size=14).width // 2, by + 22),
                        label, ui_skin.TEXT, size=14)
