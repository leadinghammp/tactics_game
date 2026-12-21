"""
The campaign inside the game window: menus, briefs, battle hooks, results, crossroads, divided scenes,
the sentiment screen, game over per save mode, and the ending.

tactics_mode.TacticsGame owns one CampaignFlow while a campaign runs (game.flow). The game keeps its own
map phases (IDLE, SELECTED, MOVED, ENEMY ...) for the battle; every other campaign screen is Phase.CAMPAIGN,
and flow.screen says which one:

    menu        new campaign in a save mode, or continue a run
    brief       chapter title, objective, the variant's brief
    result      after a won battle: who joined, who fell, supports that ranked up
    crossroads  the army-wide decision after this chapter
    divided     the scene when the army's net belief sits at the centre
    sentiment   the roster as dots in the belief square (no routes, no sectors: design section 12)
    gameover    what the save mode allows after a lost battle
    summary     an Iron run's closing record
    ending      after chapter 28
"""
from __future__ import annotations

import math
import random
import time
from pathlib import Path

import pygame

from ui_constants import C, DEFAULT_KEYS, Phase, _panel_w

from campaign import atlas, crossroads as xr, mapfile, roster, supports as sp
from campaign.battle import Battle, objective_line
from campaign.saves import Run, RunClosed
from campaign.state import CampaignState

RENDERS = Path(__file__).resolve().parents[1] / "graphics" / "map_renders"
TILE_PX = 32
AXIS_WORDS = {"mercy": "Mercy", "vengeance": "Vengeance", "duty": "Duty", "devotion": "Devotion"}


def _key(key, name) -> bool:
    return key in DEFAULT_KEYS[name]


def wrap(font, text, width, size) -> list:
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if font.get_rect(trial, size=size).width > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


class CampaignFlow:
    def __init__(self, game):
        self.g = game
        self.state: CampaignState | None = None
        self.run: Run | None = None
        self.battle: Battle | None = None
        self.screen = "menu"
        self.cursor = 0
        self.msg = ""
        self.pages: list = []
        self.data: dict = {}
        self._img = None
        self._img_scaled = {}
        self.cam = [0, 0]
        self._queue: list = []          # screens still to show between chapters

    # ─── menu ───────────────────────────────────────────────────────────────
    def menu_items(self) -> list:
        items = [("new", "normal", "New campaign: Normal (save at any chapter, load any save)"),
                 ("new", "hardcore", "New campaign: Hardcore (a loss restarts the chapter)"),
                 ("new", "iron", "New campaign: Iron (a loss ends the run)")]
        for r in Run.all()[:5]:
            if not r.closed:
                items.append(("continue", r.name, "Continue " + r.describe()))
        items.append(("legacy", "", "The old five-chapter game"))
        return items

    def open_menu(self):
        self.screen, self.cursor, self.msg = "menu", 0, ""
        self.g.phase = Phase.CAMPAIGN

    def new(self, mode: str):
        self.state = CampaignState.new(mode, seed=int(time.time()) % 100000)
        self.run = Run.new(self.state)
        self.show_brief()

    def resume(self, name: str):
        self.run = Run(name)
        try:
            self.state, snap = self.run.resume()
        except RunClosed:
            self.msg = "That run has ended."
            return
        if snap:
            self.start_battle(snap)
        else:
            self.show_brief()

    # ─── battle ─────────────────────────────────────────────────────────────
    def show_brief(self):
        st = self.state
        ch = atlas.chapter(st.chapter)
        v = st.variant()
        self.data = dict(title=f"Chapter {ch.number}: {ch.title}", brief=v.brief, objective=_objective_line(v))
        self.screen = "brief"
        self.g.phase = Phase.CAMPAIGN

    def start_battle(self, snapshot: dict | None = None):
        g, st = self.g, self.state
        self.battle = Battle.restore(st, snapshot) if snapshot else Battle(st)
        b = self.battle
        g.chapter = st.chapter
        g.map = b.map
        g.player_units = b.player
        g.enemy_units = b.enemy
        g.enemy_ais = b.ais
        g.turn = b.turn
        g.selected_unit = None
        g.movement_tiles, g.attack_tiles = set(), set()
        g._move_anim, g._visual_pos, g._confirm = None, {}, None
        g._enemy_queue, g._enemy_active, g._enemy_delay = [], False, 0
        g._range_cache = {}
        live = b.living(b.player)
        g.cursor_pos = (live[0].x, live[0].y) if live else (0, 0)
        self._load_image()
        g.phase = Phase.IDLE
        g._status_message = b.objective_text()

    def others(self) -> list:
        b = self.battle
        return (b.ally + b.npc + b.neutral) if b else []

    def targets(self) -> list:
        b = self.battle
        return (b.enemy + b.neutral) if b else []

    def _load_image(self):
        lay = atlas.LAYOUTS[self.battle.v.layout]
        p = RENDERS / f"{lay.id}.png"
        self._img_scaled = {}
        if p.exists():
            self._img = pygame.image.load(str(p)).convert()
        else:
            from campaign import render
            img = render.bake(mapfile.load(lay.id), lay.biome)
            self._img = pygame.image.fromstring(img.tobytes(), img.size, "RGB").convert()

    def map_surface(self, tile: int):
        if self._img is None:
            return None
        s = self._img_scaled.get(tile)
        if s is None:
            k = tile / TILE_PX
            s = pygame.transform.scale(self._img, (int(self._img.get_width() * k), int(self._img.get_height() * k)))
            self._img_scaled[tile] = s
        return s

    def view(self, screen, map_w, map_h):
        """(tile, ox, oy, area rect): integer scale of the 32 px renders, and a camera that follows the cursor."""
        area_w = screen.get_width() - _panel_w(screen)
        area_h = screen.get_height()
        scale = 2 if area_w >= 12 * 64 and area_h >= 9 * 64 else 1
        tile = TILE_PX * scale
        vis_w, vis_h = area_w // tile, area_h // tile
        cx, cy = self.g.cursor_pos
        for axis, (vis, size, c) in enumerate(((vis_w, map_w, cx), (vis_h, map_h, cy))):
            if size <= vis:
                self.cam[axis] = 0
                continue
            margin = 2
            if c < self.cam[axis] + margin:
                self.cam[axis] = c - margin
            elif c > self.cam[axis] + vis - 1 - margin:
                self.cam[axis] = c - vis + 1 + margin
            self.cam[axis] = max(0, min(size - vis, self.cam[axis]))
        ox = (area_w - tile * map_w) // 2 if map_w <= vis_w else -self.cam[0] * tile + (area_w - vis_w * tile) // 2
        oy = (area_h - tile * map_h) // 2 if map_h <= vis_h else -self.cam[1] * tile + (area_h - vis_h * tile) // 2
        return tile, ox, oy, pygame.Rect(0, 0, area_w, area_h)

    # hooks the game calls
    def after_fight(self, attacker, target, result, was_fleeing, def_sup):
        self.battle.after_fight(attacker, target, result, was_fleeing, def_sup)

    def end_player_phase(self):
        self.battle.end_player_phase()

    def ally_phase(self, weather):
        return self.battle.ally_phase(weather)

    def begin_enemy_phase(self):
        return self.battle.begin_enemy_phase()

    def end_turn(self):
        self.battle.end_turn()
        self.g.turn = self.battle.turn

    def battle_result(self):
        b = self.battle
        if b is None:
            return None
        b.check_now()
        return {"win": Phase.VICTORY, "lose": Phase.DEFEAT}.get(b.result)

    def talk(self, unit) -> str:
        b = self.battle
        for e in b.living(b.enemy):
            if b.can_talk(unit, e):
                name = e.name
                b.talk(unit, e)
                return f"{unit.name} talks {name} round. {name} fights with you now."
        return "Nobody beside this unit will listen."

    def suspend(self) -> str:
        if self.run.mode == "normal":
            self.run.save_battle(self.state, self.battle)
            return "Battle saved."
        self.run.suspend(self.state, self.battle)
        self.g.phase = Phase.TITLE
        self.battle = None
        return "Suspended. Continue the run from the title screen."

    # ─── after a battle ─────────────────────────────────────────────────────
    def victory(self):
        st, b = self.state, self.battle
        out = b.outcome()
        before = dict(st.supports.points)
        joined = st.finish_chapter(out)
        ranked = [(a, c, sp.RANKS[st.supports.rank(a, c) - 1]) for (a, c) in st.supports.points
                  if st.supports.rank(a, c) and st.supports.rank(a, c) != _rank_of(before.get((a, c), 0))]
        self.battle = None
        if st.game_over:
            return self.defeat(st.over_reason)
        self.run.chapter_done(st)
        self.data = dict(title=f"{atlas.chapter(st.chapter).title}: won", why=b.reason, joined=joined,
                         fallen=out.dead, ranked=ranked, turns=b.turn)
        self.screen = "result"
        self.g.phase = Phase.CAMPAIGN

    def _after_result(self):
        st = self.state
        if st.chapter >= 28:
            self.data = dict(sector=st.sector())
            self.screen = "ending"
            return
        cr = st.crossroads()
        if cr:
            self.cursor = 0
            self.data = dict(cr=cr)
            self.screen = "crossroads"
            return
        self._after_crossroads()

    def _after_crossroads(self):
        st = self.state
        if st.divided():
            self.cursor = 0
            self.data = dict(scene=st.divided_scene())
            self.screen = "divided"
            return
        self._sentiment(next_after=True)

    def _sentiment(self, next_after: bool):
        self.cursor = 0
        self.data = dict(next_after=next_after, t0=pygame.time.get_ticks())
        self.screen = "sentiment"

    def _next_chapter(self):
        st = self.state
        st.advance()
        st.events.clear()
        self.run.chapter_start(st)
        self.show_brief()

    def defeat(self, why: str = ""):
        b = self.battle
        why = why or (b.reason if b else "")
        res = self.run.game_over(self.state, why)
        self.battle = None
        self.cursor = 0
        self.data = dict(why=why, **res)
        self.screen = "summary" if res["action"] == "ended" else "gameover"
        self.g.phase = Phase.CAMPAIGN

    # ─── input ──────────────────────────────────────────────────────────────
    def handle(self, key):
        s = self.screen
        if s == "menu":
            items = self.menu_items()
            if _key(key, "up"):
                self.cursor = (self.cursor - 1) % len(items)
            elif _key(key, "down"):
                self.cursor = (self.cursor + 1) % len(items)
            elif _key(key, "confirm"):
                kind, arg, _ = items[self.cursor]
                if kind == "new":
                    self.new(arg)
                elif kind == "continue":
                    self.resume(arg)
                else:
                    self.g.flow = None
                    self.g._difficulty_cursor = 1
                    self.g.phase = Phase.SETTINGS
            elif _key(key, "cancel"):
                self.g.flow = None
                self.g.phase = Phase.TITLE
        elif s == "brief":
            if _key(key, "confirm"):
                self.start_battle()
        elif s == "result":
            if _key(key, "confirm"):
                self._after_result()
        elif s == "crossroads":
            opts = self.data["cr"].options
            if _key(key, "up"):
                self.cursor = (self.cursor - 1) % len(opts)
            elif _key(key, "down"):
                self.cursor = (self.cursor + 1) % len(opts)
            elif _key(key, "confirm"):
                o = opts[self.cursor]
                self.state.choose(o.id)
                self.data["said"] = o.line
                self._after_crossroads()
        elif s == "divided":
            if _key(key, "up"):
                self.cursor = (self.cursor - 1) % 3
            elif _key(key, "down"):
                self.cursor = (self.cursor + 1) % 3
            elif _key(key, "confirm"):
                gone = self.state.resolve_divided("ab"[self.cursor] if self.cursor < 2 else "third")
                self.msg = f"{roster.BY_KEY[gone].name} leaves the army." if gone else ""
                self._sentiment(next_after=True)
        elif s == "sentiment":
            keys = self.state.in_army()
            if _key(key, "up") or _key(key, "left"):
                self.cursor = (self.cursor - 1) % max(1, len(keys))
            elif _key(key, "down") or _key(key, "right"):
                self.cursor = (self.cursor + 1) % max(1, len(keys))
            elif _key(key, "confirm") or _key(key, "cancel"):
                if self.data.get("next_after"):
                    self.msg = ""
                    self._next_chapter()
                else:
                    self.g.phase = Phase.IDLE
        elif s == "gameover":
            act = self.data["action"]
            if act == "restart":
                if _key(key, "confirm"):
                    self.state, _ = self.run.restart()
                    self.show_brief()
            else:
                saves = self.data["saves"]
                if _key(key, "up"):
                    self.cursor = (self.cursor - 1) % len(saves)
                elif _key(key, "down"):
                    self.cursor = (self.cursor + 1) % len(saves)
                elif _key(key, "confirm"):
                    self.state, snap = self.run.load(saves[self.cursor])
                    if snap:
                        self.start_battle(snap)
                    elif saves[self.cursor].startswith("ch"):
                        # a completed-chapter save: pick up at its crossroads
                        self._after_result()
                        self.g.phase = Phase.CAMPAIGN
                    else:
                        self.show_brief()
        elif s in ("summary", "ending"):
            if _key(key, "confirm"):
                self.g.flow = None
                self.g.phase = Phase.TITLE

    # ─── drawing ────────────────────────────────────────────────────────────
    def draw(self, screen):
        getattr(self, f"_draw_{self.screen}")(screen)

    def _panel(self, screen, w, h):
        r = pygame.Rect(0, 0, w, h)
        r.center = screen.get_rect().center
        pygame.draw.rect(screen, C["panel"], r, border_radius=6)
        pygame.draw.rect(screen, C["panel_border"], r, 3, border_radius=6)
        return r

    def _text(self, screen, x, y, text, color=None, size=18, font=None):
        f = font or self.g.fmd
        f.render_to(screen, (x, y), text, fgcolor=color or C["text"], size=size)
        return y + size + 8

    def _para(self, screen, x, y, text, width, color=None, size=16):
        for line in wrap(self.g.fsm, text, width, size):
            y = self._text(screen, x, y, line, color, size, self.g.fsm)
        return y

    def _draw_menu(self, screen):
        r = self._panel(screen, 820, 460)
        y = self._text(screen, r.x + 30, r.y + 24, "The campaign", C["gold"], 26, self.g.flg)
        y += 10
        for i, (_, _, label) in enumerate(self.menu_items()):
            sel = i == self.cursor
            y = self._text(screen, r.x + 30, y, ("> " if sel else "  ") + label, C["gold"] if sel else C["text"], 17)
        if self.msg:
            self._text(screen, r.x + 30, r.bottom - 64, self.msg, C["red_light"], 16)
        self._text(screen, r.x + 30, r.bottom - 36, "Z: choose     X: back", C["dim"], 14)

    def _draw_brief(self, screen):
        r = self._panel(screen, 760, 360)
        y = self._text(screen, r.x + 30, r.y + 24, self.data["title"], C["gold"], 26, self.g.flg)
        y = self._para(screen, r.x + 30, y + 10, self.data["brief"], r.w - 60)
        y = self._text(screen, r.x + 30, y + 16, self.data["objective"], C["green_light"], 18)
        self._text(screen, r.x + 30, r.bottom - 36, "Z: to the field", C["dim"], 14)

    def _draw_result(self, screen):
        d = self.data
        r = self._panel(screen, 760, 440)
        y = self._text(screen, r.x + 30, r.y + 24, d["title"], C["gold"], 26, self.g.flg)
        y = self._text(screen, r.x + 30, y + 4, f"{d['why'].capitalize()}, turn {d['turns']}.", C["dim"], 16)
        name = lambda k: roster.BY_KEY[k].name
        if d["joined"]:
            y = self._para(screen, r.x + 30, y + 8, "Joined: " + ", ".join(name(k) for k in d["joined"]), r.w - 60,
                           C["green_light"])
        if d["fallen"]:
            y = self._para(screen, r.x + 30, y + 8, "Fallen: " + ", ".join(name(k) for k in d["fallen"]), r.w - 60,
                           C["red_light"])
        for a, c, rank in d["ranked"][:6]:
            y = self._text(screen, r.x + 30, y + 2, f"{name(a)} and {name(c)}: support {rank}", C["text"], 15)
        for ev in self.state.events:
            if ev[0] == "succession":
                y = self._text(screen, r.x + 30, y + 2, f"House {ev[1].title()} passes to "
                               f"{_who(ev[2])}.", C["text"], 15)
        self._text(screen, r.x + 30, r.bottom - 36, "Z: continue", C["dim"], 14)

    def _draw_crossroads(self, screen):
        cr = self.data["cr"]
        r = self._panel(screen, 900, 560)
        y = self._text(screen, r.x + 30, r.y + 24, cr.title, C["gold"], 26, self.g.flg)
        y = self._para(screen, r.x + 30, y + 8, cr.prompt, r.w - 60)
        army = set(self.state.in_army())
        for who, line in cr.voices:
            if who in army:
                y = self._para(screen, r.x + 50, y + 4, f"{roster.BY_KEY[who].name}: \"{line}\"", r.w - 100,
                               C["dim"], 15)
        y += 14
        for i, o in enumerate(cr.options):
            sel = i == self.cursor
            y = self._para(screen, r.x + 30, y + 4, ("> " if sel else "  ") + o.label, r.w - 60,
                           C["gold"] if sel else C["text"], 17)
        self._text(screen, r.x + 30, r.bottom - 36, "Up/Down: weigh it     Z: decide", C["dim"], 14)

    def _draw_divided(self, screen):
        sc = self.data["scene"]
        r = self._panel(screen, 860, 460)
        y = self._text(screen, r.x + 30, r.y + 24, "The army is divided", C["gold"], 26, self.g.flg)
        a, b = AXIS_WORDS[sc["a"]], AXIS_WORDS[sc["b"]]
        nm = lambda k: roster.BY_KEY[k].name if k else "nobody"
        y = self._para(screen, r.x + 30, y + 8,
                       f"Half the camp follows {nm(sc['speaker_a'])}, who argues for {a.lower()}. The other half "
                       f"stands with {nm(sc['speaker_b'])}, who argues for {b.lower()}. They will not march "
                       f"together until you say which way.", r.w - 60)
        opts = [f"Back {nm(sc['speaker_a'])}.", f"Back {nm(sc['speaker_b'])}.",
                "Hear the others out instead. One of the two will leave over it."]
        y += 10
        for i, o in enumerate(opts):
            sel = i == self.cursor
            y = self._text(screen, r.x + 30, y + 4, ("> " if sel else "  ") + o, C["gold"] if sel else C["text"], 17)
        self._text(screen, r.x + 30, r.bottom - 36, "Z: decide", C["dim"], 14)

    def _draw_sentiment(self, screen):
        st = self.state
        sw, sh = screen.get_size()
        size = min(sh - 140, sw - 560)
        box = pygame.Rect(130, 70, size, size)
        pygame.draw.rect(screen, C["panel"], box)
        pygame.draw.rect(screen, C["panel_border"], box, 3)
        cx, cy = box.center
        pygame.draw.line(screen, C["panel_border"], (box.x, cy), (box.right, cy), 1)
        pygame.draw.line(screen, C["panel_border"], (cx, box.y), (cx, box.bottom), 1)
        f = self.g.fsm
        f.render_to(screen, (box.right + 8, cy - 6), "Mercy", fgcolor=C["dim"], size=14)
        r = f.get_rect("Vengeance", size=14)
        f.render_to(screen, (box.x - r.width - 8, cy - 6), "Vengeance", fgcolor=C["dim"], size=14)
        r = f.get_rect("Duty", size=14)
        f.render_to(screen, (cx - r.width // 2, box.y - 22), "Duty", fgcolor=C["dim"], size=14)
        r = f.get_rect("Devotion", size=14)
        f.render_to(screen, (cx - r.width // 2, box.bottom + 8), "Devotion", fgcolor=C["dim"], size=14)
        self.g.flg.render_to(screen, (130, 24), "Where the army stands", fgcolor=C["gold"], size=24)

        def to_px(x, y):
            return int(cx + x * size / 2), int(cy - y * size / 2)

        keys = st.in_army()
        sel = keys[self.cursor % len(keys)] if keys else None
        for k in keys:
            p = to_px(*st.unit_xy(k))
            trail = st.trails.get(k, [])
            if trail:
                q = to_px(*trail[-1])
                if q != p:
                    pygame.draw.line(screen, C["dim"], q, p, 1)
            col = C["gold"] if k == sel else C["blue_light"]
            if roster.BY_KEY[k].lord:
                pygame.draw.circle(screen, col, p, 8, 2)
            pygame.draw.circle(screen, col, p, 4)
        nx, ny = st.net()
        p = to_px(nx, ny)
        flicker = st.divided() and (pygame.time.get_ticks() // 250) % 2
        if not flicker:
            pts = [(p[0], p[1] - 10), (p[0] + 10, p[1]), (p[0], p[1] + 10), (p[0] - 10, p[1])]
            pygame.draw.polygon(screen, C["red_light"], pts)
            pygame.draw.polygon(screen, C["black"], pts, 2)
        # side column: the selected character
        x0 = box.right + 110
        y = 90
        if sel:
            c = roster.BY_KEY[sel]
            m = st.members[sel]
            y = self._text(screen, x0, y, c.name, C["gold"], 22)
            y = self._text(screen, x0, y, f"{c.cls.replace('_', '-').title()}, level {m.level}"
                           + ("   (lord)" if c.lord else ""), C["text"], 16)
            if c.house:
                y = self._text(screen, x0, y, f"House {c.house.title()}", C["dim"], 15)
            y = self._para(screen, x0, y + 6, c.bio, sw - x0 - 30, C["dim"], 14)
            partners = st.supports.partners(sel, 1)
            if partners:
                y = self._text(screen, x0, y + 8, "Supports", C["gold"], 16)
                for p2 in partners[:6]:
                    y = self._text(screen, x0, y, f"{roster.BY_KEY[p2].name}  "
                                   f"{sp.RANKS[st.supports.rank(sel, p2) - 1]}", C["text"], 15)
        if self.msg:
            self._text(screen, x0, sh - 100, self.msg, C["red_light"], 16)
        self._text(screen, x0, sh - 60, "Arrows: look at someone     Z: march on", C["dim"], 14)

    def _draw_gameover(self, screen):
        d = self.data
        r = self._panel(screen, 760, 420)
        y = self._text(screen, r.x + 30, r.y + 24, "The battle is lost", C["red_light"], 26, self.g.flg)
        y = self._text(screen, r.x + 30, y + 4, d["why"].capitalize() + ".", C["dim"], 16)
        if d["action"] == "restart":
            self._text(screen, r.x + 30, y + 20, "Z: start the chapter again", C["text"], 18)
            return
        y = self._text(screen, r.x + 30, y + 14, "Load a save:", C["text"], 18)
        for i, s in enumerate(d["saves"]):
            label = {"start": "Start of this chapter", "battle": "The last battle save"}.get(
                s, f"After chapter {int(s[2:])}")
            sel = i == self.cursor
            y = self._text(screen, r.x + 30, y, ("> " if sel else "  ") + label, C["gold"] if sel else C["text"], 16)

    def _draw_summary(self, screen):
        s = self.data["summary"]
        r = self._panel(screen, 900, 600)
        y = self._text(screen, r.x + 30, r.y + 24, "The run is over", C["red_light"], 26, self.g.flg)
        y = self._text(screen, r.x + 30, y, f"Chapter {s['ended_in']}: {s['reason']}.", C["dim"], 16)
        y = self._text(screen, r.x + 30, y + 8, f"The army was heading for: {s['sector']}", C["gold"], 18)
        for row in s["route"][-12:]:
            y = self._text(screen, r.x + 30, y, f"Ch {row['chapter']:>2}  route {row['route']:<2} "
                           f"{row['map']:<22} {row['objective']}", C["text"], 14)
        if s["fallen"]:
            y = self._para(screen, r.x + 30, y + 6, "Fallen: " + ", ".join(s["fallen"]), r.w - 60, C["dim"], 14)
        self._text(screen, r.x + 30, r.bottom - 36, "Z: title", C["dim"], 14)

    def _draw_ending(self, screen):
        title, text = atlas.ENDINGS[self.data["sector"]]
        r = self._panel(screen, 860, 400)
        y = self._text(screen, r.x + 30, r.y + 30, title, C["gold"], 28, self.g.flg)
        y = self._para(screen, r.x + 30, y + 12, text, r.w - 60, size=18)
        alive = len(self.state.in_army())
        fallen = sum(1 for m in self.state.members.values() if m.status == "dead")
        self._text(screen, r.x + 30, y + 20, f"{alive} march home. {fallen} do not.", C["dim"], 16)
        self._text(screen, r.x + 30, r.bottom - 36, "Z: title", C["dim"], 14)


def _objective_line(v) -> str:
    return objective_line(v)


def _rank_of(points: int) -> int:
    return sum(1 for t in sp.THRESHOLDS if points >= t)


def _who(key) -> str:
    c = roster.BY_KEY.get(key) if key else None
    if c:
        return c.name
    return str(key).replace("_", " ").title() if key else "nobody"
