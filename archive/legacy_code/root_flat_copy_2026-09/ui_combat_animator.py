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

    def __init__(self, attacker, defender, forecast, assets, font_md, font_lg):
        """Initialize combat animator"""
        self.atk = attacker
        self.dfd = defender
        self.fc = forecast
        self.assets = assets
        self.fmd = font_md
        self.flg = font_lg
        
        # Health tracking (actual, display, ghost for lerp)
        self.atk_hp = self.atk_hp_disp = self.atk_hp_ghost = float(attacker.hp)
        self.dfd_hp = self.dfd_hp_disp = self.dfd_hp_ghost = float(defender.hp)
        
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

    def _build_hit_sequence(self) -> list[tuple]:
        """Build list of hits to animate"""
        hits = [("dfd", self.fc.get("dmg", 0), self.fc.get("hit", 0))]
        
        # Counter
        if self.fc.get("can_counter") and self.fc.get("counter"):
            c = self.fc["counter"]
            hits.append(("atk", c.get("dmg", 0), c.get("hit", 0)))
        
        # Double attack
        if self.fc.get("dbl"):
            hits.append(("dfd", self.fc.get("dmg", 0), self.fc.get("hit", 0)))
        
        # Double counter
        if self.fc.get("can_counter") and self.fc.get("counter") and self.fc["counter"].get("dbl"):
            c = self.fc["counter"]
            hits.append(("atk", c.get("dmg", 0), c.get("hit", 0)))
        
        return hits

    def _advance(self) -> None:
        """Advance to next animation state"""
        self._t = 0
        
        # Skip disabled phases
        skip = set()
        if not (self.fc.get("can_counter") and self.fc.get("counter")):
            skip |= {"COUNTER", "RECOIL2"}
        if not self.fc.get("dbl"):
            skip |= {"DBL", "RECOIL3"}
        
        # Find next state
        current_idx = self._ORDER.index(self._state)
        for state in self._ORDER[current_idx + 1:]:
            if state not in skip:
                self._state = state
                return
        
        self._state = "OUTRO"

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
        
        # Update positions and handle phase transitions
        state = self._state
        
        if state == "INTRO":
            self._alpha = min(255, self._alpha + 12)
            self._atk_anim = self._dfd_anim = "walk"
            self._atk_x += (self._atk_x0 - self._atk_x) * 0.18
            self._dfd_x += (self._dfd_x0 - self._dfd_x) * 0.18
            
            if abs(self._atk_x - self._atk_x0) < 2 and abs(self._dfd_x - self._dfd_x0) < 2 and self._t > 20:
                self._atk_x = self._atk_x0
                self._dfd_x = self._dfd_x0
                self._advance()
        
        elif state in ("RECOIL", "RECOIL2", "RECOIL3"):
            self._atk_x += (self._atk_x0 - self._atk_x) * 0.22
            self._dfd_x += (self._dfd_x0 - self._dfd_x) * 0.22
            if self._t > 18:
                self._advance()
        
        elif state in ("CLASH", "DBL"):
            self._atk_x = min(self._dfd_x - self.SPRITE_SIZE, self._atk_x + self.SLIDE_SPEED * 2)
            if self._atk_x >= self._dfd_x - self.SPRITE_SIZE:
                hit_idx = 0 if state == "CLASH" else (2 if self.fc.get("can_counter") else 1)
                self._apply_hit(hit_idx)
                self._dfd_shake = 18
                self._advance()
        
        elif state == "COUNTER":
            self._dfd_x = max(self._atk_x + self.SPRITE_SIZE, self._dfd_x - self.SLIDE_SPEED * 2)
            if self._dfd_x <= self._atk_x + self.SPRITE_SIZE:
                hit_idx = 1 if (self.fc.get("can_counter") and self.fc.get("counter")) else 0
                self._apply_hit(hit_idx)
                self._atk_shake = 18
                self._advance()
        
        elif state == "OUTRO":
            self._alpha = max(0, self._alpha - 10)
            if self._alpha == 0:
                self.done = True

    def _apply_hit(self, hit_idx: int) -> None:
        """Apply damage and effects for a single hit"""
        if hit_idx >= len(self._hits):
            return
        
        target_id, dmg, hit_pct = self._hits[hit_idx]
        is_dfd = target_id == "dfd"
        x_base = int(self._dfd_x if is_dfd else self._atk_x)
        
        # Play attack sound
        SFX and SFX.play("attack", 0.8)
        
        # Check if hit lands
        if random.randint(1, 100) > hit_pct:
            self.log.append("Miss!")
            self._miss_flash = 30
            SFX and SFX.play("miss", 0.7)
            self._damage_numbers.append([
                x_base + self.SPRITE_SIZE // 2 - 20,
                14 + self.SPRITE_SIZE // 4,
                "MISS",
                (220, 220, 80),
                45
            ])
            return
        
        # Check for critical
        is_crit = random.randint(1, 100) <= self.fc.get("crit", 0)
        actual_dmg = dmg * 3 if is_crit else dmg
        
        self.log.append(f"Critical! -{actual_dmg}" if is_crit else f"-{actual_dmg} HP")
        SFX and SFX.play("crit" if is_crit else "hit", 0.9 if is_crit else 0.8)
        
        if is_crit:
            self._crit_flash = 45
        
        # Apply damage
        pfx = "dfd" if is_dfd else "atk"
        setattr(self, f"{pfx}_hp_ghost", getattr(self, f"{pfx}_hp_disp"))
        new_hp = max(0.0, getattr(self, f"{pfx}_hp") - actual_dmg)
        setattr(self, f"{pfx}_hp", new_hp)
        
        if new_hp <= 0:
            SFX and SFX.play("defeat", 0.85)
        
        # Add damage number
        col = (255, 230, 0) if is_crit else (255, 80, 80)
        dmg_text = f"-{actual_dmg}!" if is_crit else f"-{actual_dmg}"
        self._damage_numbers.append([
            x_base + self.SPRITE_SIZE // 2 - 18,
            14,
            dmg_text,
            col,
            55
        ])

    def draw(self, screen: pygame.Surface, font_sm: pygame.freetype.Font) -> None:
        """Render combat animation"""
        sw, sh = screen.get_width(), screen.get_height()
        W = min(sw - 40, 760)
        H = 340
        px, py = (sw - W) // 2, (sh - H) // 2
        
        # Initialize positions on first draw
        if not self._positions_set:
            self._atk_x0 = float(self.PAD)
            self._dfd_x0 = float(W - self.PAD - self.SPRITE_SIZE)
            self._atk_x = -float(self.SPRITE_SIZE)
            self._dfd_x = float(W)
            self._positions_set = True
        
        # Create background surface
        bg = pygame.Surface((W, H), pygame.SRCALPHA)
        bg.fill((15, 15, 25, min(230, self._alpha)))
        pygame.draw.rect(bg, (100, 100, 160), (0, 0, W, H), 3)
        pygame.draw.line(bg, (80, 80, 120), (10, 38), (W - 10, 38))
        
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
            flash = pygame.Surface((W, H), pygame.SRCALPHA)
            flash.fill((255, 200, 0, min(180, self._crit_flash * 5)))
            bg.blit(flash, (0, 0))
            self.flg.render_to(bg, (W // 2 - 50, 130), "CRITICAL!", (255, 240, 0), size=22)
        
        if self._miss_flash > 0:
            self.flg.render_to(bg, (W // 2 - 24, 130), "MISS!", (220, 220, 100), size=20)
        
        # Draw log
        for i, ln in enumerate(self.log[-3:]):
            if "Critical" in ln:
                col = (255, 200, 50)
            elif "Miss" in ln:
                col = (200, 100, 100)
            else:
                col = (200, 220, 200)
            font_sm.render_to(bg, (10, H - 52 + i * 14), ln, col, size=11)
        
        # Draw current state
        font_sm.render_to(bg, (W - 80, H - 16), self._state, (60, 60, 80), size=9)
        
        # Draw damage numbers
        alive_nums = []
        for num in self._damage_numbers:
            nx, ny, lbl, col, lt = num
            if lt > 0:
                alpha = min(255, int(lt * 4.6))
                scale = int(20 * (1 + max(0.0, (55 - lt) / 55) * 0.4))
                self.flg.render_to(bg, (nx, ny), lbl, (*col, alpha), size=scale)
                num[1] -= 1
                num[4] -= 1
                alive_nums.append(num)
        
        self._damage_numbers = alive_nums
        screen.blit(bg, (px, py))
        self.update()

    def _draw_combatant(self, surf: pygame.Surface, unit, x: int, team: str,
                       font_sm: pygame.freetype.Font, anim: str, flip: bool, shake: int) -> None:
        """Draw a single combatant unit"""
        # FIXED — see class_sprites.py for why this resolves via a real
        # class_tree.py lookup + weapon-type mapping rather than a
        # recovered `core.unit_classes.CLASSES` (which never existed).
        from class_sprites import get_sprite_key
        
        y_sp = 10
        sx = x + (int(math.sin(shake * 1.8) * 5) if shake > 0 else 0)
        
        # Get sprite
        key = get_sprite_key(unit.unit_class)
        fs = self.assets.get_sprite_frame(key, anim, self._sprite_frame)
        
        if fs:
            sc = pygame.transform.scale(fs, (self.SPRITE_SIZE, self.SPRITE_SIZE))
            if flip:
                sc = pygame.transform.flip(sc, True, False)
            surf.blit(sc, (sx, y_sp))
        else:
            # Fallback rectangle
            color = (80, 130, 220) if team == "player" else (200, 60, 60)
            pygame.draw.rect(surf, color, (sx, y_sp, self.SPRITE_SIZE, self.SPRITE_SIZE))
        
        # Fallen overlay
        if not unit.is_alive:
            d = pygame.Surface((self.SPRITE_SIZE, self.SPRITE_SIZE), pygame.SRCALPHA)
            d.fill((0, 0, 0, 150))
            surf.blit(d, (sx, y_sp))
            font_sm.render_to(surf, (sx + self.SPRITE_SIZE // 2 - 16, y_sp + self.SPRITE_SIZE // 2 - 8),
                            "FALLEN", (220, 50, 50), size=11)
        
        # Name
        font_sm.render_to(surf, (x + self.SPRITE_SIZE // 2 - len(unit.name) * 4, y_sp - 2),
                         unit.name, (220, 220, 220), size=12)
        
        # HP bar
        bx = x + self.SPRITE_SIZE // 2 - self.BAR_W // 2
        by = y_sp + self.SPRITE_SIZE + 6
        
        pfx = "atk" if unit is self.atk else "dfd"
        gv = getattr(self, f"{pfx}_hp_ghost")
        dv = getattr(self, f"{pfx}_hp_disp")
        mh = max(unit.max_hp, 1)
        gp = max(0.0, min(1.0, gv / mh))
        dp = max(0.0, min(1.0, dv / mh))
        
        pygame.draw.rect(surf, (20, 20, 20), (bx, by, self.BAR_W, self.BAR_H))
        if gp > dp:
            pygame.draw.rect(surf, (180, 160, 30), (bx, by, int(self.BAR_W * gp), self.BAR_H))
        pygame.draw.rect(surf, _hp_color(dp), (bx, by, int(self.BAR_W * dp), self.BAR_H))
        pygame.draw.rect(surf, (80, 80, 100), (bx, by, self.BAR_W, self.BAR_H), 1)
        
        font_sm.render_to(surf, (bx + 4, by + 2), f"HP {int(dv)}/{unit.max_hp}",
                         (220, 220, 220), size=11)
