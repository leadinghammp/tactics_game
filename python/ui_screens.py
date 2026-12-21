"""
ui_screens.py — the full-screen pages and the battle windows: title, difficulty,
victory and defeat, the base camp, the combat forecast, confirmations and banners.

These only read the game's state; input stays in tactics_mode.py.
"""
from __future__ import annotations

import pygame

import base_camp
import shop
from difficulty import get_settings
from last_words import LAST_WORDS
import ui_backdrops as backdrops
import ui_skin as skin
from ui_constants import TEAM_COLOR, _panel_w
from ui_panel import class_label, fit_text, hp_color, wrap_text
from ui_skin import DIM, FAINT, GOLD, TEXT

SEL_TEXT = skin.P["gold"][0]


def _tick(game) -> int:
    game._ui_tick = getattr(game, "_ui_tick", 0) + 1
    return game._ui_tick


def _centred(screen, font, text: str, cx: int, y: int, color=TEXT, size: int = 0) -> None:
    rect = font.get_rect(text, size=size)
    font.render_to(screen, (cx - rect.width // 2, y), text, fgcolor=color, size=size)


def _hints(screen, font, pairs: list, cx: int, y: int) -> None:
    """A centred row of key caps on a dark strip."""
    widths = [font.get_rect(k, size=14).width + 24 + font.get_rect(v, size=14).width + 26 for k, v in pairs]
    total = sum(widths) - 26
    skin.inset(screen, (cx - total // 2 - 18, y - 8, total + 36, 40))
    x = cx - total // 2
    for key, label in pairs:
        x = skin.key_hint(screen, font, x, y, key, label)


def _menu(screen, font, x: int, y: int, width: int, items: list, cursor: int, step: int = 56) -> None:
    """A column of plaques; the chosen one is azure with a dagger beside it."""
    for i, label in enumerate(items):
        rect = (x, y + i * step, width, 44)
        chosen = i == cursor
        skin.plaque(screen, rect, "selected" if chosen else "normal")
        _centred(screen, font, label, x + width // 2, y + i * step + 15, SEL_TEXT if chosen else TEXT)
        if chosen:
            skin.sword_pointer(screen, x - 44, y + i * step + 22)


# ─── front of the game ───

def draw_title(game) -> None:
    screen, t = game.screen, _tick(game)
    sw, sh = screen.get_size()
    backdrops.draw(screen, "title", t)
    cx = sw // 2
    y = backdrops.big_title(screen, "TACTICS", cx, 92, 14)
    skin.ribbon(screen, (cx - 250, y + 6, 500, 52), "ember")
    _centred(screen, game.flg, "FIRE & WIND", cx, y + 22, SEL_TEXT)
    _centred(screen, game.fmd, "A tale of war and courage", cx, y + 74, TEXT)

    box = pygame.Rect(cx - 220, sh - 330, 440, 172)
    skin.window(screen, box)
    _menu(screen, game.fmd, box.x + 76, box.y + 30, box.w - 120, ["New campaign", "Continue"], 0, 62)
    for i, key in enumerate(("Z", "F9")):
        game.fsm.render_to(screen, (box.x + box.w - 36 - (0 if key == "Z" else 6), box.y + 45 + i * 62),
                           key, fgcolor=GOLD)
    if game._status_message:
        rect = game.fmd.get_rect(game._status_message)
        skin.inset(screen, (cx - rect.width // 2 - 16, sh - 132, rect.width + 32, 38))
        _centred(screen, game.fmd, game._status_message, cx, sh - 120, GOLD)
    _hints(screen, game.fsm, [("Z", "Start a new campaign"), ("F9", "Load your saved game")], cx, sh - 66)


def draw_difficulty(game, choices: list, blurbs: dict) -> None:
    screen, t = game.screen, _tick(game)
    sw, sh = screen.get_size()
    backdrops.draw(screen, "title", t, shade=120)
    cx = sw // 2
    skin.ribbon(screen, (cx - 270, 90, 540, 56), "cerulean")
    _centred(screen, game.flg, "Choose your trial", cx, 108, SEL_TEXT)
    box = pygame.Rect(cx - 300, 190, 600, 440)
    skin.window(screen, box)
    _menu(screen, game.fmd, box.x + 130, box.y + 44, 340, [c.value.capitalize() for c in choices],
          game._difficulty_cursor, 62)
    skin.rule(screen, box.x + 40, box.y + 310, box.w - 80)
    y = box.y + 340
    for line in wrap_text(game.fmd, blurbs[choices[game._difficulty_cursor]], box.w - 70):
        _centred(screen, game.fmd, line, cx, y, TEXT)
        y += 26
    _hints(screen, game.fsm, [("Up/Down", "Choose"), ("Z", "Begin"), ("X", "Back")], cx, sh - 66)


def draw_victory(game) -> None:
    screen, t = game.screen, _tick(game)
    sw, sh = screen.get_size()
    backdrops.draw(screen, "victory", t)
    cx = sw // 2
    y = backdrops.big_title(screen, "VICTORY", cx, 170, 14)
    skin.ribbon(screen, (cx - 280, y + 18, 560, 56), "cerulean")
    _centred(screen, game.flg, f"Chapter {game.chapter} complete", cx, y + 36, SEL_TEXT)
    _draw_fallen(game, cx, y + 110)
    _hints(screen, game.fsm, [("Z", "Make camp")], cx, sh - 90)


def _draw_fallen(game, cx: int, top: int) -> None:
    """Who went down in this battle, and what they said."""
    fallen = [u for _, u in sorted(game.campaign_roster.items()) if u.chapter_fallen == game.chapter]
    if not fallen:
        return
    lost = get_settings(game.difficulty).permadeath_mode
    box = pygame.Rect(cx - 380, top, 760, 70 + 32 * len(fallen))
    skin.window(game.screen, box)
    _centred(game.screen, game.fmd, "Lost for good" if lost else "Carried from the field",
             cx, box.y + 22, GOLD)
    y = box.y + 54
    for unit in fallen:
        game.fmd.render_to(game.screen, (box.x + 34, y), fit_text(game.fmd, unit.name, 150), fgcolor=SEL_TEXT)
        line = LAST_WORDS.get(unit.uid, "")
        game.fmd.render_to(game.screen, (box.x + 200, y), fit_text(game.fmd, line, box.w - 230), fgcolor=TEXT)
        y += 32


EPILOGUE_PER_PAGE = 6


def epilogue_pages(game) -> int:
    return max(1, -(-len(game._epilogue) // EPILOGUE_PER_PAGE))


def draw_epilogue(game) -> None:
    screen, t = game.screen, _tick(game)
    sw, sh = screen.get_size()
    backdrops.draw(screen, "camp", t, shade=90)
    cx = sw // 2
    skin.ribbon(screen, (cx - 220, 30, 440, 56), "umber")
    _centred(screen, game.flg, "After the War", cx, 48, SEL_TEXT)
    box = pygame.Rect(cx - 500, 110, 1000, 660)
    skin.parchment(screen, box)
    page, pages = game._epilogue_page, epilogue_pages(game)
    y = box.y + 40
    for heading, text in game._epilogue[page * EPILOGUE_PER_PAGE:(page + 1) * EPILOGUE_PER_PAGE]:
        game.fmd.render_to(screen, (box.x + 60, y), heading, fgcolor=skin.P["umber"][2], shadow=False)
        y += 28
        for line in wrap_text(game.fmd, text, box.w - 140):
            game.fmd.render_to(screen, (box.x + 80, y), line, fgcolor=skin.PARCHMENT_INK, shadow=False)
            y += 24
        y += 22
    _hints(screen, game.fsm, [("Z", "Next" if page + 1 < pages else "Thank you for playing")], cx, sh - 66)


def draw_defeat(game) -> None:
    screen, t = game.screen, _tick(game)
    sw, sh = screen.get_size()
    backdrops.draw(screen, "defeat", t)
    cx = sw // 2
    y = backdrops.big_title(screen, "DEFEAT", cx, 170, 14)
    box = pygame.Rect(cx - 300, y + 30, 600, 90)
    skin.window(screen, box)
    _centred(screen, game.fmd, "Your company has fallen on the field.", cx, box.y + 36, TEXT)
    _hints(screen, game.fsm, [("Z", "Return to the title")], cx, sh - 90)


# ─── base camp ───

def _unit_card(game, unit, rect: pygame.Rect) -> None:
    """Who is being looked at: portrait, standing, numbers and pack."""
    screen = game.screen
    skin.window(screen, rect)
    face_box = pygame.Rect(rect.x + 40, rect.y + 44, 128, 128)
    skin.portrait_frame(screen, face_box, unit.team)
    _portrait(game, unit, face_box)
    x = face_box.right + 34
    game.flg.render_to(screen, (x, rect.y + 44), fit_text(game.flg, unit.name, rect.right - x - 30), fgcolor=GOLD)
    game.fmd.render_to(screen, (x, rect.y + 80), f"Level {unit.level} {class_label(unit)}", fgcolor=TEXT)
    pct = unit.hp / max(unit.max_hp, 1)
    game.fsm.render_to(screen, (x, rect.y + 112), f"HP {unit.hp}/{unit.max_hp}", fgcolor=TEXT)
    skin.gauge(screen, (x, rect.y + 132, rect.right - x - 40, 14), pct, hp_color(pct))
    game.fsm.render_to(screen, (x, rect.y + 154), f"EXP {unit.exp}/100", fgcolor=DIM)
    skin.gauge(screen, (x, rect.y + 174, rect.right - x - 40, 10), unit.exp / 100.0, skin.P["cerulean"][1])

    skin.rule(screen, rect.x + 32, rect.y + 202, rect.w - 64)
    stats = [("Strength", unit.strength), ("Magic", unit.magic), ("Skill", unit.skill), ("Speed", unit.speed),
             ("Luck", unit.luck), ("Defence", unit.defence), ("Resistance", unit.resistance)]
    col = (rect.w - 80) // 2
    for i, (label, value) in enumerate(stats):
        sx, sy = rect.x + 40 + (i % 2) * col, rect.y + 224 + (i // 2) * 28
        game.fmd.render_to(screen, (sx, sy), label, fgcolor=DIM)
        game.fmd.render_to(screen, (sx + col - 80, sy), str(value), fgcolor=TEXT)
    skin.rule(screen, rect.x + 32, rect.y + 340, rect.w - 64)
    game.fmd.render_to(screen, (rect.x + 40, rect.y + 360), "Carrying", fgcolor=GOLD)
    y = rect.y + 390
    for i, item in enumerate(unit.inventory[:6]):
        name = str(item.get("name", "Item"))
        uses = item.get("uses")
        line = name if uses is None else f"{name}  ({uses} left)"
        if i == unit.equipped:
            line += "  - in hand"
        game.fsm.render_to(screen, (rect.x + 48, y), fit_text(game.fsm, line, rect.w - 90),
                           fgcolor=TEXT if i == unit.equipped else DIM)
        y += 24
    if not unit.inventory:
        game.fsm.render_to(screen, (rect.x + 48, y), "Nothing", fgcolor=DIM)


def _portrait(game, unit, box: pygame.Rect) -> None:
    face = None
    manager = getattr(game, "portrait_manager", None)
    if unit.team == "player" and manager is not None and hasattr(manager, "get_portrait_surface"):
        face = manager.get_portrait_surface(unit.uid)
    if face is not None:
        game.screen.blit(pygame.transform.scale(face, box.size), box.topleft)
        return
    sprite = game.sprite_cache.unit(unit, tile_size=box.w)
    if sprite:
        game.screen.blit(sprite, (box.centerx - sprite.get_width() // 2, box.centery - sprite.get_height() // 2))


def _rows(game, rect: pygame.Rect, rows: list, cursor: int, step: int = 46) -> None:
    """A list to choose from. Each row is (text, note, usable)."""
    screen = game.screen
    visible = max(1, (rect.h - 30) // step)
    first = max(0, min(cursor - visible + 1, len(rows) - visible))
    for i, (text, note, usable) in enumerate(rows[first:first + visible], first):
        y = rect.y + 18 + (i - first) * step
        chosen = i == cursor
        row = pygame.Rect(rect.x + 58, y, rect.w - 84, step - 6)
        skin.plaque(screen, row, "selected" if chosen else ("normal" if usable else "off"))
        color = SEL_TEXT if chosen else (TEXT if usable else FAINT)
        note_w = game.fsm.get_rect(note).width if note else 0
        game.fmd.render_to(screen, (row.x + 16, row.y + (row.h - 14) // 2),
                           fit_text(game.fmd, text, row.w - 40 - note_w), fgcolor=color)
        if note:
            game.fsm.render_to(screen, (row.right - note_w - 14, row.y + (row.h - 14) // 2), note,
                               fgcolor=GOLD if usable else FAINT)
        if chosen:
            skin.sword_pointer(screen, rect.x + 16, y + (step - 6) // 2)


def draw_base_camp(game) -> None:
    screen, t = game.screen, _tick(game)
    sw, sh = screen.get_size()
    talking = game._camp_mode == "dialogue"
    backdrops.draw(screen, "camp", t, shade=0 if talking else 70)
    skin.ribbon(screen, (sw // 2 - 220, 26, 440, 56), "umber")
    _centred(screen, game.flg, "Base Camp", sw // 2, 44, SEL_TEXT)
    purse = pygame.Rect(sw - 250, 30, 200, 46)
    skin.panel(screen, purse)
    game.fmd.render_to(screen, (purse.x + 20, purse.y + 16), f"Gold  {game.gold}", fgcolor=GOLD)

    if talking:
        box = pygame.Rect(120, sh - 300, sw - 240, 200)
        skin.parchment(screen, box)
        name_w = game.fmd.get_rect(game._camp_dialogue_header).width + 90
        skin.ribbon(screen, (box.x + 30, box.y - 24, name_w, 44), "cerulean")
        game.fmd.render_to(screen, (box.x + 75, box.y - 10), game._camp_dialogue_header, fgcolor=SEL_TEXT)
        if game._camp_dialogue_index < len(game._camp_dialogue_lines):
            y = box.y + 50
            for line in wrap_text(game.fmd, game._camp_dialogue_lines[game._camp_dialogue_index], box.w - 100):
                game.fmd.render_to(screen, (box.x + 50, y), line, fgcolor=skin.PARCHMENT_INK, shadow=False)
                y += 30
        _hints(screen, game.fsm, [("Z", "Continue")], sw // 2, sh - 66)
        return

    left = pygame.Rect(70, 116, 640, 660)
    right = pygame.Rect(730, 116, 640, 660)

    if game._camp_mode == "roster":
        roster = game._camp_roster()
        skin.window(screen, left)
        game.fmd.render_to(screen, (left.x + 34, left.y + 26), "Your company", fgcolor=GOLD)
        rows = [(unit.name, f"Lv {unit.level} {class_label(unit)}", True) for unit in roster]
        _rows(game, pygame.Rect(left.x, left.y + 40, left.w, left.h - 60), rows, game._camp_roster_cursor, 50)
        if roster:
            _unit_card(game, roster[min(game._camp_roster_cursor, len(roster) - 1)], right)
        if game._camp_message:
            skin.inset(screen, (left.x, left.bottom + 10, left.w, 34))
            game.fsm.render_to(screen, (left.x + 16, left.bottom + 20),
                               fit_text(game.fsm, game._camp_message, left.w - 30), fgcolor=GOLD)
        _hints(screen, game.fsm, [("Up/Down", "Choose"), ("Z", "Manage"), ("F5", "Save"),
                                  ("Space", "March to the next chapter")], sw // 2, sh - 56)
        return

    unit = game._camp_unit
    tabs = ["Promote", "Equip", "Bonds", "Shop"]
    skin.window(screen, left)
    for i, name in enumerate(tabs):
        rect = pygame.Rect(left.x + 24 + i * 150, left.y + 20, 140, 42)
        skin.plaque(screen, rect, "selected" if i == game._camp_tab else "normal")
        _centred(screen, game.fmd, name, rect.centerx, rect.y + 14, SEL_TEXT if i == game._camp_tab else DIM)
    body = pygame.Rect(left.x, left.y + 66, left.w, left.h - 130)

    rows, empty = [], ""
    if game._camp_tab == 0:
        for opt in base_camp.list_promotion_options(unit):
            rows.append((opt.class_name, "" if opt.eligible else opt.reason, opt.eligible))
        empty = f"{unit.name} has no further promotion."
    elif game._camp_tab == 1:
        for index, item in base_camp.list_equippable(unit):
            rows.append((str(item.get("name")), "in hand" if index == unit.equipped else "", True))
        empty = "No other weapon to take up."
    elif game._camp_tab == 2:
        for ally, achieved, has_more in base_camp.list_bond_partners(unit, game._camp_roster()):
            rank = base_camp.RANK_LETTERS.get(achieved, "-")
            rows.append((f"{ally.name}   Rank {rank}", "Wants to talk" if has_more else "Closest bond", has_more))
        empty = "Nobody to talk with yet."
    else:
        for item in shop.list_shop_items(game.chapter):
            rows.append((item.name, f"{item.cost} gold", game.gold >= item.cost))
        empty = "The quartermaster has nothing today."
    if rows:
        _rows(game, body, rows, game._camp_option_cursor)
    else:
        game.fmd.render_to(screen, (left.x + 40, body.y + 30), empty, fgcolor=DIM)
    if game._camp_message:
        skin.inset(screen, (left.x + 20, left.bottom - 60, left.w - 40, 40))
        game.fsm.render_to(screen, (left.x + 34, left.bottom - 47),
                           fit_text(game.fsm, game._camp_message, left.w - 70), fgcolor=GOLD)
    _unit_card(game, unit, right)
    _hints(screen, game.fsm, [("Left/Right", "Page"), ("Up/Down", "Choose"), ("Z", "Select"), ("X", "Back")],
           sw // 2, sh - 56)


# ─── battle windows ───

def _veil(screen, width: int, alpha: int = 130) -> None:
    dim = pygame.Surface((width, screen.get_height()), pygame.SRCALPHA)
    dim.fill((14, 10, 24, alpha))
    screen.blit(dim, (0, 0))


def _buttons(game, box: pygame.Rect, yes: str, no: str) -> None:
    screen = game.screen
    bw = (box.w - 76) // 2
    y = box.bottom - 70
    for i, (label, key, state) in enumerate(((yes, "Z", "confirm"), (no, "X", "cancel"))):
        rect = pygame.Rect(box.x + 28 + i * (bw + 20), y, bw, 44)
        skin.plaque(screen, rect, state)
        _centred(screen, game.fmd, f"{label}  [{key}]", rect.centerx, rect.y + 15, TEXT)


def draw_modal(game, title: str, lines: list, yes: str, no: str) -> None:
    """A question over the map, with its two answers."""
    screen = game.screen
    map_w = screen.get_width() - _panel_w(screen)
    _veil(screen, map_w)
    w = min(580, map_w - 40)
    wrapped = [(ln, color) for text, color in lines for ln in wrap_text(game.fmd, text, w - 72)]
    h = 86 + len(wrapped) * 28 + 96
    box = pygame.Rect((map_w - w) // 2, (screen.get_height() - h) // 2, w, h)
    skin.window(screen, box)
    _centred(screen, game.flg, title, box.centerx, box.y + 26, GOLD)
    skin.rule(screen, box.x + 30, box.y + 58, box.w - 60)
    y = box.y + 84
    for text, color in wrapped:
        _centred(screen, game.fmd, text, box.centerx, y, color)
        y += 28
    _buttons(game, box, yes, no)


def draw_forecast(game, attacker, target, forecast: dict, matchup: str, supporters: tuple) -> None:
    """The two sides of a duel side by side, before it is ordered."""
    screen = game.screen
    map_w = screen.get_width() - _panel_w(screen)
    _veil(screen, map_w)
    w = min(640, map_w - 30)
    box = pygame.Rect((map_w - w) // 2, (screen.get_height() - 520) // 2, w, 520)
    skin.window(screen, box)

    half = (w - 60) // 2
    counter = forecast.get("counter") or {}
    can_counter = forecast.get("can_counter") and counter
    sides = ((attacker, "cerulean" if attacker.team == "player" else "ember", box.x + 30),
             (target, "ember" if target.team == "enemy" else "cerulean", box.x + 30 + half))
    for unit, cloth, x in sides:
        skin.ribbon(screen, (x, box.y + 24, half, 48), cloth)
        _centred(screen, game.fmd, fit_text(game.fmd, unit.name, half - 60), x + half // 2, box.y + 40, SEL_TEXT)
        face = pygame.Rect(x + half // 2 - 40, box.y + 92, 80, 80)
        skin.portrait_frame(screen, face, unit.team)
        _portrait(game, unit, face)
        weapon = unit.weapon
        name = weapon.get("name", "Weapon") if isinstance(weapon, dict) else "Unarmed"
        _centred(screen, game.fsm, fit_text(game.fsm, name, half - 30), x + half // 2, box.y + 188, DIM)

    mid = box.centerx
    rows = [("HP", f"{attacker.hp}/{attacker.max_hp}", f"{target.hp}/{target.max_hp}"),
            ("Hit", f"{forecast.get('hit', 0)}%", f"{counter.get('hit', 0)}%" if can_counter else "-"),
            ("Damage", str(forecast.get("dmg", 0)), str(counter.get("dmg", 0)) if can_counter else "-"),
            ("Critical", f"{forecast.get('crit', 0)}%", f"{counter.get('crit', 0)}%" if can_counter else "-"),
            ("Strikes", "Twice" if forecast.get("dbl") else "Once",
             ("Twice" if counter.get("dbl") else "Once") if can_counter else "-")]
    for i, (label, mine, theirs) in enumerate(rows):
        y = box.y + 218 + i * 30
        skin.inset(screen, (box.x + 30, y, w - 60, 28))
        _centred(screen, game.fmd, label, mid, y + 7, GOLD)
        _centred(screen, game.fmd, mine, box.x + 30 + half // 2, y + 7, TEXT)
        _centred(screen, game.fmd, theirs, box.x + 30 + half + half // 2, y + 7, TEXT)

    y = box.y + 374
    if matchup:
        _centred(screen, game.fsm, fit_text(game.fsm, matchup, w - 60), mid, y, TEXT)
    atk_sup, def_sup = supporters
    note = ""
    if atk_sup and def_sup:
        note = "Allies stand near both fighters."
    elif atk_sup:
        note = f"{attacker.name} fights with an ally close by."
    elif def_sup:
        note = f"{target.name} fights with an ally close by."
    elif not can_counter:
        note = f"{target.name} cannot strike back."
    if note:
        _centred(screen, game.fsm, fit_text(game.fsm, note, w - 60), mid, y + 24, skin.P["jade"][0])
    _buttons(game, box, "Attack", "Back")


def draw_banner(game, text: str, cloth: str = "ember") -> None:
    """A ribbon across the top of the map."""
    screen = game.screen
    map_w = screen.get_width() - _panel_w(screen)
    width = max(320, game.flg.get_rect(text).width + 140)
    skin.ribbon(screen, ((map_w - width) // 2, 10, width, 54), cloth)
    _centred(screen, game.flg, text, map_w // 2, 27, SEL_TEXT)


def team_colour(team: str):
    return TEAM_COLOR.get(team, TEXT)
