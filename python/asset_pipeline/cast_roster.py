#!/usr/bin/env python3
"""cast_roster.py - the whole cast: one battle puppet per portrait in graphics/new_character/portrait_sources (18).

The four hand-built puppets in cast_puppets2 (Brisa knight, Soraya caster, Tobias rogue, Pip archer) are the proven BODIES. Every other
character is its own variant of one of them - own bone lengths, stance, palette, costume parts, hair / headgear / beard and weapon - so
silhouettes differ (the gate's twin-silhouette check runs across all 18). Weapons: spear, sword, rapier, cutlass, two-handed axe, halberd,
quarterstaff; shields optional (shield-less knights get a near forearm + fist, two-handed weapons put that hand on the shaft).
Colours come from the portraits (portrait_frame.COLOURS / the portrait prompts); the final frames are snapped to the master palette.

    python cast_roster.py <out_dir>        renders every puppet's rest + key and runs the depth audit
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import cast_puppets2 as cp
from cast_puppets2 import P, E, seg, frame, add, v, fist, rect_on

BASES = {"knight": cp.Brisa, "caster": cp.Soraya, "rogue": cp.Tobias, "archer": cp.Pip}
NEW_Z = {"cape": 2.5, "hair tail": 2.6, "hood tail": 3, "beard braid": 51.35, "skull": 48.9, "hair back": 49, "wimple chin": 49.5,
         "beard": 51.3, "hair fringe": 52, "bandana": 52.5, "bandana tail": 2.7, "circlet": 53, "hood rim": 53, "fur collar": 45.6, "scarf": 46.4,
         "weapon shaft": 23, "weapon grip": 23.2, "weapon blade": 23.4, "weapon spike": 23.5, "weapon head": 23.6, "weapon cap": 23.7,
         "weapon guard": 24.2, "weapon pommel": 24.3, "chest strap": 45.0, "button": 45.2, "medallion": 45.3, "near forearm": 62, "near fist": 63, "dagger near": 62.5, "earring": 51.4,
         "staff top": 24.6, "staff knot": 24.6}
HEAD_PARTS = ("hair back", "hair fringe", "hair tuft", "hair front", "hair fall", "hair lock", "hood back", "hood rim", "hood tail", "circlet")


# ------------------------------------------------------------------------------------------------------------------ heads
def H_of(pup):
    hf, k = pup.rig["hf"], pup.L["head"] / 6.2
    return lambda t, n: hf(t * k, n * k)


HAIR = {   # polygons in face_parts units: t up, n toward the face (front); head radius 6.2
    "short": dict(back=[(-3.6, -3.4), (-1.6, -6.6), (2.4, -7.2), (6.0, -5.6), (7.6, -2.0), (7.4, 2.0), (5.6, 3.6), (2.4, 0.0), (-1.4, -2.6)],
                  fringe=[(4.4, -4.4), (7.4, -1.2), (7.0, 3.2), (5.6, 4.6), (4.8, 2.6), (4.6, -1.0)]),
    "curly": dict(back=[(-3.6, -3.6), (-2.4, -6.2), (-0.4, -7.6), (2.4, -7.8), (4.6, -7.2), (6.6, -5.8), (7.8, -3.4), (8.2, -0.6), (7.8, 2.4),
                        (6.0, 3.6), (2.4, 0.0), (-1.4, -2.6)],
                  fringe=[(4.8, -4.4), (7.8, -1.4), (7.6, 2.6), (6.2, 4.0), (5.2, 2.0)]),
    "receding": dict(back=[(-3.4, -3.6), (-1.2, -6.8), (2.6, -7.0), (5.4, -5.4), (6.4, -3.0), (4.0, -2.0), (1.6, -2.6), (-1.2, -2.8)]),
    "bald": dict(),
    "messy": dict(back=[(-3.6, -3.4), (-1.4, -7.4), (1.0, -6.6), (2.6, -8.6), (4.6, -6.6), (6.6, -7.0), (7.4, -3.6), (8.6, -1.2), (7.4, 1.6),
                        (7.6, 3.4), (5.6, 3.4), (2.4, 0.0), (-1.4, -2.6)],
                  fringe=[(4.6, -4.0), (7.6, -1.0), (8.0, 2.0), (6.6, 4.2), (5.4, 3.6), (5.0, 1.0)]),
    "bob": dict(back=[(-7.0, -2.0), (-4.4, -7.2), (1.0, -7.8), (5.6, -6.2), (7.6, -2.0), (7.4, 2.4), (5.2, 4.8), (1.0, 0.0), (-3.0, -2.0)],
                fringe=[(3.4, -4.6), (7.0, -1.0), (6.6, 3.8), (5.0, 6.2), (3.8, 4.2), (2.6, 1.0), (3.0, -2.0)]),
    "long": dict(back=[(-8.6, -3.0), (-5.0, -7.4), (1.0, -8.0), (5.6, -6.2), (7.6, -2.0), (7.4, 2.4), (5.4, 4.4), (2.0, 0.0), (-2.6, -2.6), (-7.6, -1.4)],
                 fringe=[(4.0, -4.4), (7.2, -1.0), (6.8, 3.6), (5.2, 5.2), (4.2, 3.2), (3.6, -1.6)]),
}
TAILS = {"ponytail": [(5.0, -5.0), (8.4, -7.0), (10.6, -9.8), (9.6, -12.0), (7.2, -11.0), (5.2, -8.4), (3.6, -6.0)],
         "braid": [(-1.0, -5.6), (-5.0, -6.4), (-9.0, -6.0), (-12.0, -5.0), (-12.4, -3.6), (-9.0, -4.4), (-4.6, -4.4), (-1.6, -3.6)]}
BEARDS = {"full": [(-1.0, -2.0), (-1.6, 0.6), (-1.2, 3.0), (-1.6, 5.6), (-3.0, 5.6), (-4.6, 4.2), (-6.0, 2.6), (-6.2, -0.4), (-4.4, -2.6), (-2.6, -3.2)],
          "short": [(-1.4, -1.4), (-1.8, 1.2), (-1.6, 3.4), (-1.8, 5.4), (-3.0, 5.4), (-4.4, 4.4), (-5.2, 2.4), (-5.0, -0.4), (-3.6, -2.4)]}
HOOD = dict(back=[(-6.6, -1.0), (-5.4, -6.4), (-1.0, -8.4), (4.0, -7.6), (7.4, -4.4), (8.4, 0.4), (7.6, 4.6), (6.4, 5.6), (5.0, 3.6), (3.0, -3.4),
                  (-1.0, -3.6), (-4.6, -1.6), (-5.0, 1.4)],
            rim=[(3.8, -4.4), (6.8, -2.4), (7.6, 1.0), (7.2, 4.4), (6.2, 5.2), (5.2, 4.0), (5.4, 0.6), (4.6, -2.4)])


def head_parts(pup, sp):
    """Replace the base hair with this character's hair, headgear and beard."""
    H = H_of(pup)
    poly = lambda pts: [H(t, n) for t, n in pts]
    out = [E("skull", "body", "head", "skin", H(1.0, -0.6), 5.0 * pup.L["head"] / 6.2, 5.0 * pup.L["head"] / 6.2, "back of the skull (skin under the hair)")]
    style = sp.get("hair", "short")
    if style in TAILS:
        out.append(P("hair tail", "back", "head", "hair", poly(TAILS[style]), f"{style} falling behind the head"))
    h = HAIR.get(sp.get("hair_base", style if style in HAIR else "short"), {})
    if sp.get("hood"):
        out += [P("hair back", "body", "head", "hood", poly(HOOD["back"]), "hood shell behind the face"),
                P("hood rim", "body", "head", "hood_lt", poly(HOOD["rim"]), "hood rim framing the brow")]
        if sp["hood"] == "wimple":
            out.append(P("wimple chin", "body", "head", "hood_lt", poly([(-3.4, -3.0), (-5.6, -1.0), (-6.2, 2.6), (-4.8, 4.4), (-4.0, 2.0), (-4.4, -0.4)]),
                         "linen band under the chin"))
    else:
        if "back" in h:
            sc_ = sp.get("hair_scale", 1.0) if cp.GRID else 1.0
            out.append(P("hair back", "body", "head", "hair", poly([(t * sc_, n * sc_) for t, n in h["back"]]), f"{style} hair behind the face"))
        if "fringe" in h:
            fr_ = [(t - 1.4 if (cp.GRID and t < 5.6) else t, n) for t, n in h["fringe"]]
            out.append(P("hair fringe", "body", "head", "hair", poly(fr_), f"{style} fringe"))
    if sp.get("bandana"):
        out += [P("bandana", "body", "head", "cloth2", poly([(4.0, -5.6), (7.4, -2.0), (7.2, 3.2), (5.8, 5.0), (4.6, 4.2), (4.4, 1.0), (3.6, -3.2)]), "bandana"),
                P("bandana tail", "back", "head", "cloth2", poly([(4.4, -5.6), (2.4, -9.4), (0.6, -9.0), (2.4, -5.0)]), "bandana knot tails")]
    if sp.get("circlet"):
        out.append(P("circlet", "body", "head", "gold", poly([(4.0, -4.2), (4.8, -4.0), (5.0, 4.6), (4.2, 4.8)]), "thin gold circlet"))
    if sp.get("beard"):
        out.append(P("beard", "body", "head", "beard", poly(BEARDS[sp["beard"] if sp["beard"] in BEARDS else "full"]), "beard along the jaw"))
        if sp["beard"] == "braided":
            out.append(P("beard braid", "body", "head", "beard", poly([(-4.4, 2.0), (-8.6, 2.6), (-9.4, 3.6), (-8.6, 4.4), (-4.6, 4.6)]), "beard braid"))
    return out


# ------------------------------------------------------------------------------------------------------------------ weapons (knight body)
def weapon_parts(kind, grip, sa):
    """Weapon along frame(grip, sa): t from the hand toward the tip. Returns (parts, tip point)."""
    s = frame(grip, sa)
    pts = lambda L: [s(t, n) for t, n in L]
    if kind in ("sword", "longsword", "rapier"):
        ln, w = {"sword": (16, 1.6), "longsword": (18, 1.7), "rapier": (16, 1.0)}[kind]
        parts = [P("weapon grip", "far", "weapon", "belt", pts([(-3.2, -0.7), (1.2, -0.7), (1.2, 0.7), (-3.2, 0.7)]), "grip"),
                 E("weapon pommel", "far", "weapon", "gold", s(-3.8, 0), 1.0, 1.0, "pommel"),
                 P("weapon blade", "far", "weapon", "blade", pts([(2.2, -w), (ln - 2.5, -w * 0.9), (ln, 0), (ln - 2.5, w * 0.9), (2.2, w)]), f"{kind} blade")]
        parts.append(E("weapon guard", "far", "weapon", "gold", s(1.7, 0), 1.7, 1.7, "cup guard") if kind == "rapier" else
                     P("weapon guard", "far", "weapon", "gold", rect_on(s(1.7, 0), sa + 90, 2.4 if kind != "longsword" else 2.8, 0.7), "cross guard"))
        return parts, s(ln, 0)
    if kind == "cutlass":
        return [P("weapon grip", "far", "weapon", "belt", pts([(-3.0, -0.7), (1.2, -0.7), (1.2, 0.7), (-3.0, 0.7)]), "grip"),
                P("weapon guard", "far", "weapon", "gold", pts([(1.0, -1.6), (1.8, -1.6), (1.6, 2.2), (-2.8, 2.4), (-2.8, 1.6), (0.9, 1.4)]), "knuckle guard"),
                P("weapon blade", "far", "weapon", "blade", pts([(2.2, -1.2), (6.0, -1.8), (10.0, -2.0), (12.6, -0.8), (13.2, 0.4), (9.0, 1.2), (5.0, 1.4), (2.2, 1.2)]),
                  "curved cutlass blade")], s(13.0, 0)
    if kind == "axe":
        return [P("weapon shaft", "far", "weapon", "wood", seg(s(-11, 0), s(16, 0), [(0, 0.8, 0.8), (1, 0.8, 0.8)]), "two-handed haft"),
                P("weapon head", "far", "weapon", "blade", pts([(11.0, -1.2), (15.6, -1.2), (17.2, 2.0), (16.6, 6.4), (13.4, 5.0), (11.6, 1.4)]),
                  "bearded axe head, edge leading")], s(16.6, 4.5)
    if kind == "halberd":
        return [P("weapon shaft", "far", "weapon", "wood", seg(s(-19, 0), s(23, 0), [(0, 0.75, 0.75), (1, 0.75, 0.75)]), "halberd pole"),
                P("weapon head", "far", "weapon", "blade", pts([(18.0, -0.9), (22.4, -0.9), (22.8, 1.6), (21.6, 4.6), (18.6, 3.4)]), "halberd axe blade"),
                P("weapon spike", "far", "weapon", "blade", pts([(22.0, -0.7), (27.0, 0.0), (22.0, 0.7)]), "top spike")], s(27, 0)
    if kind == "qstaff":
        return [P("weapon shaft", "far", "weapon", "wood", seg(s(-16, 0), s(16, 0), [(0, 0.9, 0.9), (1, 0.9, 0.9)]), "quarterstaff"),
                P("weapon cap", "far", "weapon", "steel", pts([(14.4, -1.1), (16.6, -1.1), (16.6, 1.1), (14.4, 1.1)]), "iron cap"),
                P("weapon cap", "far", "weapon", "steel", pts([(-16.6, -1.1), (-14.4, -1.1), (-14.4, 1.1), (-16.6, 1.1)]), "iron cap")], s(16, 0)
    raise ValueError(kind)


TWO_HANDED = {"axe": -6.0, "halberd": -6.5, "qstaff": -8.0, "longsword": -2.6}


# ------------------------------------------------------------------------------------------------------------------ the variant class
def variant(sp):
    B = BASES[sp["base"]]
    rest = dict(B.rest); rest.update(sp.get("rest", {}))
    key = dict(B.key); key.update(sp.get("strike", {}))
    Z = {**B.Z, **NEW_Z}
    if sp["base"] == "knight":
        Z["chest ridge"] = 44.6                                            # the centre line sits on top of the tabard / belt / trim
    if sp.get("weapon") in TWO_HANDED:                                    # held in both hands: in FRONT of the trunk, under the near arm
        Z.update({k: v_ + 35 for k, v_ in NEW_Z.items() if k.startswith("weapon")})
    attrs = dict(name=sp["key"], cls=sp["cls"], L={**B.L, **sp.get("L", {})}, palette={**B.palette, **sp["pal"]},
                 Z=Z, rest=rest, key=key, spec=sp, base=sp["base"])
    V = type(sp["key"].title().replace("_", ""), (B,), attrs)

    def build(self, Q):
        Q = dict(Q)
        wk = sp.get("weapon")
        if self.base == "knight" and wk in TWO_HANDED:                    # both hands on the weapon
            a = math.radians(Q["spear_ang"])
            off = TWO_HANDED[wk]
            Q["shield_hand"] = (Q["grip"][0] + math.cos(a) * off, Q["grip"][1] + math.sin(a) * off)
        parts = B.build(self, Q)
        rig = self.rig
        drop = set(HEAD_PARTS) if sp.get("hair") else set()
        if self.base == "knight":
            if wk and wk != "spear":
                drop |= {"spear shaft", "spear head"}
            if not sp.get("shield", False):
                drop |= {"shield", "shield rim", "shield boss"}
        if self.base == "caster" and sp.get("staff_top"):
            drop |= {"orb"}
        if self.base == "archer" and sp.get("hood") is False:
            drop |= {"hood back", "hood rim", "hood tail"}
        parts = [q for q in parts if q.name not in drop]
        extra = []
        if sp.get("hair"):
            extra += head_parts(self, sp)
        if self.base == "knight":
            if wk and wk != "spear":
                wp, tip = weapon_parts(wk, rig["grip"], rig["sa"])
                extra += wp
                self.rig["wtip"] = tip
            else:
                self.rig["wtip"] = rig["tip"]
            if not sp.get("shield", False):                                # the near arm shows: forearm + fist
                extra += [P("near forearm", "near", "rear_arm", sp.get("near_arm_mat", "steel"), seg(rig["el_n"], rig["hd_n"], [(0, 1.9, 1.9), (1, 1.6, 1.6)]),
                            "near forearm (no shield)"),
                          fist("near fist", "near", "rear_arm", sp.get("fist_mat", "glove"), rig["hd_n"], cp.ang(rig["el_n"], rig["hd_n"]), 3.8, "near fist")]
            elif sp.get("shield_scale", 1.0) != 1.0:                       # a bigger shield (heavy knight)
                k = sp["shield_scale"]
                c = np.array([q for q in parts if q.name == "shield"][0].geo).mean(0)
                for q in parts:
                    if q.name in ("shield", "shield rim"):
                        q.geo = [tuple(c + (np.array(p_) - c) * k) for p_ in q.geo]
                    elif q.name == "shield boss":
                        (cx, cy), rx, ry = q.geo
                        q.geo = (tuple(c + (np.array((cx, cy)) - c) * k), rx * k, ry * k)
        if self.base == "caster" and sp.get("staff_top"):
            st = frame(rig["grip"], rig["sa"])
            L_top = self.L["staff"] - Q["grip_t"]
            if sp["staff_top"] == "cross":
                extra += [P("staff top", "far", "weapon", "gold", rect_on(st(L_top + 2.4, 0), rig["sa"], 3.0, 0.7), "holy symbol upright"),
                          P("staff top", "far", "weapon", "gold", rect_on(st(L_top + 3.2, 0), rig["sa"] + 90, 2.0, 0.7), "holy symbol bar")]
            else:
                extra.append(E("staff knot", "far", "weapon", "wood", st(L_top + 1.2, 0), 2.0, 2.0, "gnarled knot at the top"))
        if self.base == "rogue" and sp.get("twin"):
            dn = frame(rig["hd_n"], Q.get("dagger_n_ang", 112))
            extra.append(P("dagger near", "near", "weapon", "blade", [dn(1.0, -0.9), dn(6.0, -0.7), dn(7.4, 0), dn(6.0, 0.7), dn(1.0, 0.9)], "second dagger"))
        top, shn = rig.get("top"), (rig["T"]["sh_n"] if "T" in rig else rig.get("sh_n"))
        if sp.get("cape") and top is not None:
            pel = Q["pelvis"]
            extra.append(P("cape", "back", "cape", "cape", [add(top, (1.0, -0.6)), add(shn, (-1.4, 0.0)), (pel[0] - 9 - Q.get("lean", 0) * 0.1, pel[1] + 8),
                                                             (pel[0] - 1, pel[1] + 10.5), (pel[0] + 2, pel[1] + 3)], "cape hanging behind"))
        if sp.get("fur") and top is not None:
            fs_ = sp.get("fur_size", 1.0) if cp.GRID else 1.0
            extra.append(E("fur collar", "body", "torso", "fur", add(top, (0.4, 0.6)), 5.2 * fs_, 2.6 * fs_, "fur collar over the shoulders"))
        if sp.get("scarf") and top is not None:
            sw = 4.4 if cp.GRID else 3.4
            extra.append(E("scarf", "body", "torso", "cloth2", add(top, (1.2, 0.2)), sw, sw * 0.6, "scarf at the throat"))
        if sp.get("pauldron_mat"):
            for q in parts:
                if "pauldron" in q.name:
                    q.mat = sp["pauldron_mat"]
        if "T" in rig and sp.get("medallion") and self.base != "knight":
            tf_, Lt = rig["T"]["tf"], self.L["torso"]
            extra.append(E("medallion", "body", "torso", "gold", tf_(Lt - 3.6, 2.4), 1.6, 1.6, "pendant on the chest"))
        if self.base == "knight" and "T" in rig:
            tf_, Lt = rig["T"]["tf"], self.L["torso"]
            if sp.get("strap"):
                extra.append(P("chest strap", "body", "torso", sp["strap"], [tf_(Lt - 0.8, -3.6), tf_(Lt - 0.8, -1.8), tf_(0.6, 4.0), tf_(0.6, 2.2)],
                               "cross strap, shoulder to hip"))
            if sp.get("buttons"):
                for k_ in range(3):
                    extra.append(E("button", "body", "torso", "gold", tf_(Lt - 2.6 - k_ * 2.4, 3.0), 0.5, 0.5, "gold button"))
            if sp.get("medallion"):
                extra.append(E("medallion", "body", "torso", "gold", tf_(Lt - 3.6, 2.4), 2.0, 2.0, "medallion on the chest"))
        return parts + extra

    V.build = build

    def zfix(self, Q):
        if self.base != "knight":
            return B.zfix(self, Q)                                         # rogue / caster / archer bodies keep their own rule
        if not hasattr(self, "rig") or "T" not in self.rig:
            return {}
        hd, shf = self.rig["hd_f"], self.rig["T"]["sh_f"]
        if hd[0] > shf[0] + 3 and sp.get("weapon") not in TWO_HANDED:
            if cp.GRID:
                return {"far forearm": 47, "far fist": 48}
            return {"far upper arm": 46, "far pauldron": 46.2, "far forearm": 47, "far fist": 48}
        if hd[0] > shf[0] + 3:                                              # two hands on the haft: the far forearm and fist reach it in front
            return {"far upper arm": 46, "far pauldron": 46.2, "far forearm": 58.8, "far fist": 59.0}
        return {}

    V.zfix = zfix
    return V()


# ------------------------------------------------------------------------------------------------------------------ the 14 new characters
GOLD, STEEL, STEEL_DK = (214, 176, 80), (170, 176, 190), (112, 118, 136)
SPECS = [
    dict(key="darius", cls="heavy knight (sword + great shield)", base="knight", weapon="sword", shield=True, shield_scale=1.0, cape=True, hair_scale=1.3,
         pauldron_mat="crimson",
         hair="curly", L=dict(sh_w=15.0, torso=13.6, thigh=7.8, shin=7.4, uarm=5.6, farm=5.2, head=6.2, hip_w=9.0),
         pal=dict(skin=(80, 52, 38), hair=(30, 28, 32), brow=(24, 20, 24), mouth=(58, 34, 28), steel=(150, 155, 170), steel_dk=(100, 106, 124),
                  crimson=(40, 70, 170), gold=GOLD, legs=(64, 74, 106), glove=(100, 106, 124), cape=(40, 70, 170), blade=(214, 222, 236)),
         rest=dict(pelvis=(27, 42.5), lean=1, spear_ang=-62, grip=(39.5, 37), foot_n=(22, 57.4), foot_f=(33, 55.4), shield_hand=(25, 36)),
         strike=dict(pelvis=(26, 44), lean=14, spear_ang=24, grip=(40, 38), foot_n=(16, 57.4), foot_f=(36, 55.4), shield_hand=(28, 37), tilt=4),
         prompt="pixel, heavy knight, dark brown skin, short curly black hair, battle sprite, three-quarter view facing right, full steel plate armour, "
                "royal blue cloak and surcoat, great kite shield, broadsword, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="leif", cls="young prince (sword + shield)", base="knight", weapon="sword", shield=True, fur=True, hair="curly", circlet=True,
         L=dict(sh_w=12.0, torso=12.4, thigh=7.8, shin=7.6, uarm=5.2, farm=4.9, head=6.1, hip_w=7.6),
         pal=dict(skin=(235, 195, 165), hair=(120, 58, 36), brow=(96, 60, 34), mouth=(170, 108, 92), steel=(46, 62, 132), steel_dk=(32, 48, 104),
                  crimson=(35, 50, 110), gold=(200, 160, 50), legs=(70, 60, 50), belt=(110, 72, 46), glove=(110, 72, 46), fur=(226, 186, 92),
                  blade=(220, 226, 238)),
         rest=dict(pelvis=(27, 42), lean=4, spear_ang=-118, grip=(38.5, 38), foot_n=(23, 57.4), foot_f=(32.5, 55.4), shield_hand=(24, 38)),
         strike=dict(pelvis=(25, 44), lean=18, spear_ang=-30, grip=(41, 30), foot_n=(14, 57.4), foot_f=(37, 55.4), shield_hand=(26, 39), tilt=-2),
         prompt="pixel, young prince, fair skin, wavy chestnut hair, thin gold circlet, battle sprite, three-quarter view facing right, royal blue surcoat "
                "with gold trim, fur collar, mail sleeves, round shield, longsword, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="corin", cls="swordsman (longsword, two hands)", base="knight", weapon="longsword", scarf=True, hair="short",
         L=dict(sh_w=13.0, torso=13.0, thigh=7.8, shin=7.4, uarm=5.4, farm=5.0, head=6.1, hip_w=8.0),
         pal=dict(skin=(205, 150, 110), hair=(30, 28, 32), brow=(26, 24, 28), mouth=(150, 92, 70), steel=(122, 126, 138), steel_dk=(82, 86, 98),
                  crimson=(60, 60, 70), gold=(170, 170, 176), legs=(50, 48, 56), glove=(70, 54, 44), cloth2=(170, 40, 50), blade=(214, 222, 236)),
         rest=dict(pelvis=(26, 43), lean=6, spear_ang=-70, grip=(37, 40), foot_n=(19, 57.4), foot_f=(34, 55.4)),
         strike=dict(pelvis=(28, 45), lean=22, spear_ang=8, grip=(42, 38), foot_n=(14, 57.4), foot_f=(40, 55.4), tilt=4),
         prompt="pixel, young swordsman, tan skin, short black hair, scar on the cheek, battle sprite, three-quarter view facing right, dark mail hauberk, "
                "steel pauldrons, crimson scarf, two-handed longsword, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="ilsa", cls="duelist (rapier)", base="knight", weapon="rapier", cape=True, pauldron_mat="gold", buttons=True, hair="ponytail", hair_base="short",
         L=dict(sh_w=11.0, torso=12.6, thigh=8.0, shin=7.8, uarm=5.4, farm=5.2, head=6.0, hip_w=7.4),
         pal=dict(skin=(176, 118, 80), hair=(40, 130, 130), brow=(30, 90, 90), mouth=(130, 74, 56), steel=(184, 190, 200), steel_dk=(120, 126, 142),
                  crimson=(44, 112, 108), gold=(215, 160, 40), legs=(40, 46, 80), glove=(60, 50, 44), cape=(215, 160, 40), blade=(220, 226, 238)),
         rest=dict(pelvis=(25, 43), lean=2, spear_ang=-24, grip=(38, 38), foot_n=(18, 57.4), foot_f=(33, 55.4), shield_hand=(21, 33)),
         strike=dict(pelvis=(30, 47), lean=12, spear_ang=-6, grip=(47, 37), foot_n=(11, 57.4), foot_f=(44, 55.4), shield_hand=(18, 34), tilt=2),
         prompt="pixel, young woman duelist, tan skin, teal hair in a high ponytail, battle sprite, three-quarter view facing right, navy padded gambeson, "
                "saffron yellow short cape, silver pauldron, slim rapier, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="kaida", cls="corsair captain (cutlass)", base="knight", weapon="cutlass", buttons=True, hair="long", bandana=True,
         L=dict(sh_w=12.0, torso=12.8, thigh=7.6, shin=7.4, uarm=5.4, farm=5.0, head=6.1, hip_w=8.6),
         pal=dict(skin=(130, 85, 60), hair=(30, 25, 30), brow=(22, 18, 22), mouth=(96, 52, 40), steel=(170, 176, 190), steel_dk=(110, 116, 132),
                  crimson=(150, 35, 40), gold=GOLD, legs=(40, 40, 60), belt=(90, 60, 40), glove=(90, 60, 40), cloth2=(170, 30, 40), blade=(214, 222, 236)),
         rest=dict(pelvis=(26, 42.5), lean=-4, spear_ang=-150, grip=(36, 38), foot_n=(21, 57.4), foot_f=(33, 55.4), shield_hand=(23, 40)),
         strike=dict(pelvis=(26, 44), lean=16, spear_ang=40, grip=(42, 39), foot_n=(15, 57.4), foot_f=(37, 55.4), shield_hand=(18, 33), tilt=6),
         prompt="pixel, woman corsair captain, deep tan skin, long black hair, red bandana, gold hoop earring, battle sprite, three-quarter view facing right, "
                "red surcoat over mail, steel shoulder plates, cutlass, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="ragnar", cls="berserker (two-handed axe)", base="knight", weapon="axe", fur=True, hair="curly", beard="braided", hair_scale=1.2,
         L=dict(sh_w=15.0, torso=13.4, thigh=7.8, shin=7.4, uarm=5.8, farm=5.4, head=6.2, hip_w=9.2),
         pal=dict(skin=(230, 180, 150), hair=(150, 72, 46), brow=(90, 34, 30), mouth=(160, 96, 82), beard=(96, 36, 40), steel=(110, 75, 50),
                  steel_dk=(80, 56, 40), crimson=(140, 80, 50), gold=(165, 165, 155), legs=(90, 70, 50), glove=(120, 86, 58), fur=(206, 196, 176),
                  blade=(200, 206, 214), wood=(120, 84, 52)),
         rest=dict(pelvis=(26, 43.5), lean=8, spear_ang=-120, grip=(36, 36), foot_n=(18, 57.4), foot_f=(35, 55.4)),
         strike=dict(pelvis=(28, 46), lean=26, spear_ang=60, grip=(40, 42), foot_n=(15, 57.4), foot_f=(40, 55.4), tilt=6),
         prompt="pixel, berserker, pale skin, messy red hair, braided red beard, battle sprite, three-quarter view facing right, fur pelt cloak, studded leather "
                "jerkin, leather bracers, two-handed battle axe, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="halden", cls="veteran general (halberd)", base="knight", weapon="halberd", cape=True, fur=True, pauldron_mat="white", buttons=True, hair="short", beard="full",
         L=dict(sh_w=13.6, torso=13.4, thigh=7.6, shin=7.4, uarm=5.4, farm=5.0, head=6.2, hip_w=8.4),
         pal=dict(skin=(200, 150, 115), hair=(128, 122, 130), brow=(110, 106, 114), mouth=(140, 92, 72), beard=(160, 154, 160), steel=(138, 90, 52),
                  steel_dk=(100, 64, 40), crimson=(140, 80, 50), gold=(206, 164, 72), legs=(60, 50, 44), glove=(70, 52, 40), fur=(120, 100, 80),
                  cape=(70, 54, 44), blade=(200, 206, 214), wood=(110, 76, 48)),
         rest=dict(pelvis=(27, 42.5), lean=3, spear_ang=-84, grip=(37.5, 38), foot_n=(23, 57.4), foot_f=(33, 55.4)),
         strike=dict(pelvis=(26, 44), lean=14, spear_ang=-8, grip=(40, 38), foot_n=(16, 57.4), foot_f=(37, 55.4), tilt=2),
         prompt="pixel, old general, weathered skin, receding silver hair, grey beard, battle sprite, three-quarter view facing right, brown long coat over mail, "
                "fur collared cloak, brass buttons, halberd, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="idris", cls="battle monk (quarterstaff)", base="knight", weapon="qstaff", pauldron_mat="crimson", medallion=True, strap="belt", hair="bald",
         L=dict(sh_w=12.4, torso=12.8, thigh=7.8, shin=7.6, uarm=5.4, farm=5.0, head=6.0, hip_w=8.0),
         pal=dict(skin=(85, 55, 40), hair=(85, 55, 40), brow=(30, 22, 20), mouth=(60, 34, 28), steel=(226, 222, 214), steel_dk=(166, 162, 156),
                  crimson=(50, 150, 140), gold=(160, 120, 70), legs=(70, 80, 90), glove=(85, 55, 40), blade=(200, 206, 214), wood=(140, 100, 60)),
         near_arm_mat="steel", fist_mat="skin",
         rest=dict(pelvis=(26, 43), lean=4, spear_ang=-60, grip=(38, 38), foot_n=(18, 57.4), foot_f=(34, 55.4)),
         strike=dict(pelvis=(27, 45), lean=18, spear_ang=-2, grip=(42, 36), foot_n=(12, 57.4), foot_f=(39, 55.4), tilt=2),
         prompt="pixel, battle monk, dark skin, shaved head, battle sprite, three-quarter view facing right, white robe, dark teal mantle, grey mail, "
                "wooden prayer beads, quarterstaff, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="varek", cls="battle sorcerer (sword + spell hand)", base="knight", weapon="sword", strap="belt", hair="messy", beard="short",
         L=dict(sh_w=13.4, torso=13.0, thigh=7.6, shin=7.4, uarm=5.4, farm=5.0, head=6.1, hip_w=8.2),
         pal=dict(skin=(190, 140, 105), hair=(130, 70, 36), brow=(46, 30, 22), mouth=(214, 150, 122), beard=(66, 44, 32), steel=(95, 108, 135),
                  steel_dk=(66, 76, 98), crimson=(70, 80, 100), gold=(110, 160, 230), legs=(60, 56, 60), belt=(115, 78, 50), glove=(115, 78, 50),
                  blade=(214, 222, 236)),
         rest=dict(pelvis=(27, 42.5), lean=3, spear_ang=-100, grip=(39, 39), foot_n=(22, 57.4), foot_f=(33, 55.4), shield_hand=(28, 39)),
         strike=dict(pelvis=(26, 44), lean=10, spear_ang=-140, grip=(34, 36), foot_n=(17, 57.4), foot_f=(37, 55.4), shield_hand=(44, 30), tilt=-2),
         prompt="pixel, battle sorcerer, tan skin, messy brown hair, short beard, battle sprite, three-quarter view facing right, blue steel breastplate, "
                "mail sleeves, leather vambraces, glowing blue rune, sword, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="tamsin", cls="cleric (holy staff)", base="caster", staff_top="cross", hair="braid", hood="hood", cape=True, medallion=True,
         L=dict(torso=13.0, uarm=5.8, farm=5.4, head=6.2, sh_w=10.4),
         pal=dict(skin=(190, 140, 100), hair=(30, 25, 30), brow=(24, 20, 24), mouth=(140, 86, 66), robe=(225, 215, 190), robe_lt=(240, 232, 210),
                  mantle=(150, 190, 220), gold=(200, 200, 212), sash=(150, 190, 220), hood=(225, 215, 190), hood_lt=(170, 130, 88), wood=(140, 100, 60),
                  cape=(130, 175, 215)),
         rest=dict(pelvis=(28, 42), lean=0, staff_hand=(38.5, 35), hand_n=(33, 38)),
         strike=dict(pelvis=(28, 42), lean=-6, staff_ang=-90, staff_hand=(40, 30), grip_t=24, hand_n=(46, 24)),
         prompt="pixel, young woman cleric, olive skin, black braided hair, battle sprite, three-quarter view facing right, cream hooded robe, sky blue cape, "
                "mail sleeves, staff topped with a silver holy symbol, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="wilhelmina", cls="old healer (gnarled staff)", base="caster", staff_top="knot", hair="bald", hood="wimple",
         L=dict(torso=12.4, uarm=5.6, farm=5.2, head=6.1, sh_w=9.6, staff=40.0),
         pal=dict(skin=(232, 182, 142), hair=(215, 215, 220), brow=(200, 200, 206), mouth=(140, 92, 76), robe=(220, 210, 180), robe_lt=(236, 228, 204),
                  mantle=(70, 100, 60), gold=(160, 120, 70), sash=(120, 90, 60), hood=(232, 228, 216), hood_lt=(244, 240, 230), wood=(110, 80, 52)),
         rest=dict(pelvis=(27, 43), lean=10, staff_hand=(38, 38), staff_ang=-84, grip_t=17, hand_n=(33, 40)),
         strike=dict(pelvis=(27, 43), lean=4, staff_ang=-96, staff_hand=(37, 33), grip_t=17, hand_n=(44, 32)),
         prompt="pixel, elderly woman healer, light brown wrinkled skin, white linen wimple and hood, battle sprite, three-quarter view facing right, "
                "green wool mantle, cream robe, dried herbs, gnarled wooden staff, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="nerys", cls="desert scout (twin daggers)", base="rogue", twin=True, hair="braid", hair_base="long",
         L=dict(spine_lo=6.2, spine_hi=6.4, thigh=7.6, shin=7.4, head=6.0, sh_w=10.0),
         pal=dict(skin=(190, 130, 90), hair=(130, 45, 35), brow=(96, 34, 26), mouth=(140, 80, 60), jerkin=(170, 130, 90), cloak=(140, 94, 56),
                  lapel=(40, 160, 170), scarf=(40, 160, 170), legs=(120, 96, 70), wrap=(206, 186, 146), boot=(90, 64, 44), blade=(214, 222, 236)),
         rest=dict(pelvis=(26, 45), lean_lo=16, lean_hi=28, tilt=-12, foot_n=(17, 57.4), foot_f=(35, 55.4), hand_f=(42, 44), hand_n=(37, 41)),
         strike=dict(pelvis=(27, 46), lean_lo=26, lean_hi=40, tilt=-16, foot_n=(10, 57.4), foot_f=(40, 55.4), hand_f=(52, 38), hand_n=(46, 44)),
         prompt="pixel, young woman desert scout, olive skin, long dark red hair in a side braid, battle sprite, three-quarter view facing right, sand coloured "
                "cloak over a mail shirt, teal scarf, leg wraps, twin daggers, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="maren", cls="ranger (kneeling bow shot)", base="archer", hair="bob", hood=False, cape=True,
         L=dict(torso=10.8, thigh=6.4, shin=6.4, head=6.2, sh_w=9.4),
         pal=dict(skin=(214, 160, 120), hair=(140, 68, 46), brow=(110, 48, 26), mouth=(160, 100, 80), hood=(36, 70, 64), cape=(40, 72, 58), tunic=(110, 70, 40),
                  sleeve=(130, 96, 60), leather=(90, 60, 40), legs=(90, 80, 60), boot=(70, 50, 36)),
         rest=dict(pelvis=(24, 46), foot_n=(19, 57.4), foot_f=(30, 55.4), bow_hand=(35, 38)),
         strike=dict(pelvis=(24, 50), lean=-2, foot_n=(13, 57.4), foot_f=(32, 55.4), bow_hand=(37, 36), hand_n=(26, 36)),
         prompt="pixel, young woman ranger, fair freckled skin, short auburn bob hair, battle sprite, three-quarter view facing right, forest green hooded cloak, "
                "brown leather tunic, mail collar, longbow, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
    dict(key="ysolde", cls="ice archer (sky shot)", base="archer", hair="short", hood=False, fur=True, fur_size=1.45,
         L=dict(torso=11.2, thigh=6.8, shin=6.8, head=6.1, sh_w=9.6),
         pal=dict(skin=(234, 186, 150), hair=(214, 206, 190), brow=(170, 180, 200), mouth=(200, 140, 136), hood=(236, 240, 246), hood_lt=(250, 252, 255), fur=(236, 236, 240),
                  tunic=(118, 132, 150), sleeve=(150, 160, 176), leather=(120, 140, 170), legs=(96, 106, 126), boot=(90, 100, 120), wood=(200, 190, 170)),
         rest=dict(pelvis=(24, 45), foot_n=(22, 57.4), foot_f=(29, 55.4), bow_hand=(35, 36)),
         strike=dict(pelvis=(23, 45), lean=-14, foot_n=(18, 57.4), foot_f=(30, 55.4), bow_hand=(36, 26), bow_ang=-120, hand_n=(27, 27)),
         prompt="pixel, young woman ice archer, very pale skin, short silver blonde hair, battle sprite, three-quarter view facing right, white fur trimmed hood, "
                "light blue plate armour, longbow of pale wood, 16-bit tactics RPG, crisp dark outline, flat colours, plain background"),
]
for s in SPECS:                       # the wimple / hood use the 'hood' materials; every knight keeps a chest centre line
    s["pal"].setdefault("hood", s["pal"].get("hood", (200, 200, 200)))
    s["pal"].setdefault("hood_lt", tuple(min(255, c + 16) for c in s["pal"]["hood"]))
    for m in ("cape", "fur", "cloth2", "beard"):
        s["pal"].setdefault(m, s["pal"].get("crimson", (120, 90, 70)))

VARIANTS = [variant(s) for s in SPECS]
ALL = list(cp.CAST) + VARIANTS
BY_NAME = {p.name: p for p in ALL}


def _derive_audit():
    """Depth rules for a variant: its base's rules, renamed for swapped parts, dropped where a part no longer exists, plus the new parts' rules."""
    base_of = {"knight": "brisa", "caster": "soraya", "rogue": "tobias", "archer": "pip"}
    for pup in VARIANTS:
        names = {q.name for q in pup.build(pup.rest)} | {q.name for q in pup.build(pup.key)}
        has = lambda pre: any(n == pre or n.startswith(pre + " ") or n.startswith(pre) for n in names)
        rules = []
        two = pup.spec.get("weapon") in TWO_HANDED
        for up, lo in cp.AUDIT[base_of[pup.base]]:
            if (up, lo) in (("breastplate", "far upper arm"),):
                continue                                                  # pose-dependent: a far arm reaching forward crosses in front
            if two and (up, lo) == ("far fist", "spear shaft"):
                continue                                                  # the haft passes in front of the far hand
            up = {"spear shaft": "weapon shaft"}.get(up, up); lo = {"spear shaft": "weapon shaft"}.get(lo, lo)
            if has(up) and has(lo):
                rules.append((up, lo))
        for r in (("face", "skull"), ("hair back", "skull"), ("face", "hair tail"), ("beard", "face"), ("near fist", "near forearm"),
                  ("breastplate", "cape"), ("hood rim", "face"), ("bandana", "face"), ("face", "wimple chin"), ("near forearm", "breastplate")) + ((("weapon", "breastplate"), ("near fist", "weapon")) if two else (("far fist", "weapon"),)):
            if has(r[0]) and has(r[1]):
                rules.append(r)
        cp.AUDIT[pup.name] = rules


_derive_audit()


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    S = 5
    sheet = Image.new("RGB", (9 * (64 * S + 4), 4 * (64 * S + 20)), (14, 14, 14))
    for i, pup in enumerate(ALL):
        for j, Q in enumerate((pup.rest, pup.key)):
            img = cp.render(pup, Q)[0]
            t = np.zeros((64, 64, 3), np.uint8); t[:] = (62, 54, 80); m = img[..., 3] > 0; t[m] = img[..., :3][m]
            x, y = (i % 9) * (64 * S + 4), (i // 9) * 2 * (64 * S + 20) + j * (64 * S + 20)
            sheet.paste(Image.fromarray(t).resize((64 * S, 64 * S), Image.NEAREST), (x, y + 16))
            bad = cp.audit(pup, Q, cp.AUDIT[pup.name])
            ImageDraw.Draw(sheet).text((x + 3, y + 2), f"{pup.name} {'rest' if j == 0 else 'key'} {'AUDIT ' + str(len(bad)) if bad else ''}",
                                       fill=(255, 80, 80) if bad else (255, 255, 0))
            if bad:
                print(pup.name, j, bad[:3])
    save_png(sheet, out / "roster_puppets.png")


if __name__ == "__main__":
    main(sys.argv[1])


# ------------------------------------------------------------------------------------------------------------------ faces (stamp) + signatures
# Codes as in face_decal: P pupil (o = its top pixel), W white behind it, Q far eye, K lid, B brow, s forced skin gap, M mouth, L lip,
# T teeth, F freckle, C cheek, E earring, X scar, w wrinkle. Each face breaks one convention of its own (the signature, checked by the gate).
import face_decal as _fd
import anti_patterns as _ap

_PUP = (24, 18, 22)
FACES = {
    "darius": dict(eye=["BBBB.", "BBBB.", "ssss.", "Wo.Q.", "WP.Q."], mouth={"rest": ["MMM"], "key": ["MMM", ".T."]}, mouth_at=(0, 4),
                   cols=lambda p: dict(P=(16, 12, 12), Q=(16, 12, 12), W=(240, 236, 226), B=(18, 14, 16), M=(40, 22, 20), T=(236, 232, 224))),
    "leif": dict(eye=["..BB.", ".Bss.", "ssss.", "Wo.Q.", "WP.Q."], mouth={"rest": ["MM", "LL"], "key": ["MM", "MM"]}, mouth_at=(1, 4),
                 cols=lambda p: dict(P=(30, 70, 40), Q=(30, 70, 40), W=(244, 240, 232), B=(96, 60, 34), M=(120, 50, 46), L=(206, 130, 120))),
    "corin": dict(eye=["BBB..", "sssB.", "ssss.", "Wo.Q.", "WP.Q.", ".....", "..X..", "...X."], mouth={"rest": ["MM"], "key": ["MMM"]}, mouth_at=(0, 4),
                  cols=lambda p: dict(P=_PUP, Q=_PUP, W=(236, 232, 222), B=(26, 24, 28), M=(110, 54, 44), X=(236, 196, 170))),
    "ilsa": dict(eye=[".BBB.", "Bsss.", "ssss.", "Wo.Q.", "WP.Q."], mouth={"rest": ["..M", "MM."], "key": ["..M", "MMM"]}, mouth_at=(0, 4),
                 cols=lambda p: dict(P=(30, 20, 14), Q=(30, 20, 14), W=(244, 238, 222), B=(26, 80, 80), M=(96, 44, 34))),
    "kaida": dict(eye=["....BBB.", "....sss.", "....Wo.Q", "....WP.Q", "........", "E......."], mouth={"rest": ["MMM"], "key": ["MMM", "TTT"]}, mouth_at=(0, 4),
                  cols=lambda p: dict(P=(16, 12, 14), Q=(16, 12, 14), W=(240, 234, 222), B=(18, 14, 18), M=(70, 30, 28), T=(240, 236, 226), E=(230, 186, 70))),
    "ragnar": dict(eye=["BB...", "XsBB.", "sssss", "Wo.Q.", "WP.Q.", "X...."], mouth={"rest": ["LLL"], "key": ["LLL", "MMM"]}, mouth_at=(0, 4),
                   cols=lambda p: dict(P=(30, 50, 90), Q=(30, 50, 90), W=(244, 240, 232), B=(120, 46, 26), X=(244, 214, 196), L=(214, 150, 136),
                                       M=(90, 36, 30))),
    "halden": dict(eye=["BBBB.", "BBB..", "ssss.", "Wo.Q.", "WP.Q.", "w....", ".w..."], mouth={"rest": ["MM"], "key": ["MMM"]}, mouth_at=(1, 4),
                   cols=lambda p: dict(P=(40, 36, 30), Q=(40, 36, 30), W=(236, 232, 222), B=(94, 87, 100), w=(160, 110, 84), M=(70, 40, 34))),
    "idris": dict(eye=["BBB..", "ssss.", "Wo.Q.", "WP.Q."], mouth={"rest": ["M.M", ".M."], "key": ["M.M", ".T."]}, mouth_at=(0, 4),
                  cols=lambda p: dict(P=(24, 16, 12), Q=(24, 16, 12), W=(250, 246, 236), B=(26, 18, 16), M=(40, 22, 18), T=(236, 232, 224))),
    "varek": dict(eye=["BBBB.", "ssss.", "Wo.Q.", "WP.Q."], mouth={"rest": [".L.", "L.L"], "key": ["LLL"]}, mouth_at=(0, 4),
                  cols=lambda p: dict(P=_PUP, Q=_PUP, W=(236, 232, 222), B=(40, 26, 20), L=(206, 146, 120))),
    "tamsin": dict(eye=[".BBB.", "ssss.", "Wo.Q.", "WP.Q."], mouth={"rest": ["L.L", ".L."], "key": ["LML"]}, mouth_at=(0, 4),
                   cols=lambda p: dict(P=(40, 26, 20), Q=(40, 26, 20), W=(244, 240, 230), B=(24, 20, 24), L=(176, 96, 92), M=(70, 30, 28))),
    "wilhelmina": dict(eye=[".BBB.", "ssss.", "KK.K.", "wo.Q.", "w...."], mouth={"rest": ["M.M", ".M."], "key": ["MMM"]}, mouth_at=(1, 3),
                       cols=lambda p: dict(P=(40, 34, 28), Q=(40, 34, 28), K=(96, 64, 50), B=(124, 117, 125), w=(150, 100, 78), M=(100, 56, 46))),
    "nerys": dict(eye=["BBB..", "ssss.", "KKKK.", "Wo.Q.", "WP.Q."], mouth={"rest": ["MM.", "..M"], "key": ["MM.", "..MM"]}, mouth_at=(0, 4),
                  cols=lambda p: dict(P=(14, 70, 80), Q=(14, 70, 80), W=(240, 236, 222), K=(30, 120, 126), B=(96, 34, 26), M=(100, 44, 36))),
    "maren": dict(eye=[".BBB..", ".ssss.", ".Wo.Q.", ".WP.Q.", "......", "F.F..."], mouth={"rest": [".MM"], "key": ["MMM"]}, mouth_at=(1, 4),
                  cols=lambda p: dict(P=(30, 70, 40), Q=(30, 70, 40), W=(244, 240, 230), B=(110, 48, 26), F=(176, 108, 70), M=(120, 52, 44))),
    "ysolde": dict(eye=[".BB..", "ssss.", "KKK.K", "Wo.Q.", "WP.Q."], mouth={"rest": ["LL"], "key": ["LML"]}, mouth_at=(0, 4),
                   cols=lambda p: dict(P=(30, 51, 129), Q=(30, 51, 129), W=(255, 255, 255), K=(76, 81, 99), B=(98, 108, 126), L=(214, 140, 146),
                                       M=(110, 50, 56))),
}
_fd.FACES.update(FACES)

_has = lambda r, k, c: any(cc == c for _, _, cc in r[k])
_ys = lambda r, k: {y for _, y, _ in r[k]}
_ap.SIGNATURES.update({
    "darius": ("two-row heavy brow", lambda r: len(_ys(r, "brow")) >= 2),
    "leif": ("open mouth with a lower lip", lambda r: len(_ys(r, "mouth")) >= 2),
    "corin": ("cheek scar", lambda r: _has(r, "extra", "X")),
    "ilsa": ("half-smile (mouth on two rows)", lambda r: len(_ys(r, "mouth")) >= 2),
    "kaida": ("gold earring", lambda r: _has(r, "extra", "E")),
    "ragnar": ("scar through the brow + beard", lambda r: _has(r, "extra", "X") and r.get("beard")),
    "halden": ("wrinkles + beard", lambda r: _has(r, "extra", "w") and r.get("beard")),
    "idris": ("calm smile (mouth on two rows)", lambda r: len(_ys(r, "mouth")) >= 2),
    "varek": ("beard", lambda r: bool(r.get("beard"))),
    "tamsin": ("lips smile", lambda r: _has(r, "mouth", "L")),
    "wilhelmina": ("wrinkles + heavy lid", lambda r: _has(r, "extra", "w") and _has(r, "eye", "K")),
    "nerys": ("teal lids", lambda r: _has(r, "eye", "K")),
    "maren": ("freckles", lambda r: sum(c == "F" for _, _, c in r["extra"]) >= 2),
    "ysolde": ("lash line", lambda r: _has(r, "eye", "K")),
})
