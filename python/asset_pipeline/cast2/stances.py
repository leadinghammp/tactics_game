"""cast2 stances: each fighting family's ready pose (the first and last frame of every clip), and tweaks per weapon."""

READY = {
    "thrust": dict(lean=6, hip_n=-14, hip_f=24, knee_n=10, knee_f=26, foot_f=-4, sh_n=34, el_n=46, sh_f=-16, el_f=64, ab_f=14,
                   w=12),
    "slash": dict(lean=5, hip_n=-12, hip_f=20, knee_n=12, knee_f=22, sh_n=24, el_n=62, sh_f=26, el_f=40, ab_f=16, w=58),
    "chop": dict(lean=4, hip_n=-14, hip_f=20, knee_n=14, knee_f=22, sh_n=18, el_n=70, sh_f=20, el_f=50, w=62),
    "cast": dict(lean=2, hip_n=-8, hip_f=12, knee_n=4, knee_f=10, sh_n=14, el_n=56, sh_f=-6, el_f=30, ab_f=12, w=86),
    "spellblade": dict(lean=5, hip_n=-12, hip_f=20, knee_n=12, knee_f=22, sh_n=20, el_n=40, sh_f=16, el_f=70, ab_f=16, w=24),
    "shoot": dict(lean=3, hip_n=-10, hip_f=16, knee_n=6, knee_f=14, sh_n=8, el_n=30, sh_f=22, el_f=14, ab_f=10, w=-8),
    "dual": dict(lean=10, hip_n=-16, hip_f=26, knee_n=18, knee_f=30, sh_n=30, el_n=70, sh_f=36, el_f=60, ab_f=14, w=-10, w_f=20),
}

# per weapon, on top of the family's stance
WEAPON = {
    "spear": dict(sh_n=0, el_n=70, w=10, sh_f=44, el_f=30),
    "longsword": dict(sh_n=20, el_n=80, w=62),
    "qstaff": dict(sh_n=14, el_n=74, w=24),
    "dagger": dict(sh_n=30, el_n=80, w=-20, sh_f=30, el_f=50),
}


# where a free off hand rests in the stance (per character, see roster arms_style["rest"])
REST = {
    "hip": dict(sh_f=-14, el_f=96, ab_f=34),                 # hand on the hip
    "back": dict(sh_f=-30, el_f=50, ab_f=22),                # held back, fencer's balance
    "chest": dict(sh_f=30, el_f=96, ab_f=6),                 # fist at the chest
    "fist": dict(sh_f=-6, el_f=84, ab_f=20),                 # fist clenched by the belt
    "low": dict(sh_f=16, el_f=20, ab_f=14),                  # hanging a little forward
    "open": dict(sh_f=34, el_f=40, ab_f=26),                 # palm out toward the enemy
    "shield_high": dict(sh_f=50, el_f=70, ab_f=10),          # shield up by the face
    "shield_low": dict(sh_f=12, el_f=40, ab_f=16),           # shield carried low
}

# where the free off hand goes on the strike or the cast (arms_style["far"])
STRIKE = {
    "balance": dict(sh_f=-58, el_f=18, ab_f=30),
    "guard": dict(sh_f=40, el_f=74, ab_f=10),
    "reach": dict(sh_f=72, el_f=8, ab_f=18),
    "high": dict(sh_f=-24, el_f=104, ab_f=44),
    "fist": dict(sh_f=-8, el_f=96, ab_f=16),
    "open": dict(sh_f=14, el_f=16, ab_f=64),
    "shield_out": dict(sh_f=66, el_f=14, ab_f=8),
    "shield_high": dict(sh_f=74, el_f=64, ab_f=6),
}

# how a caster points: (upper arm, elbow, weapon angle)
POINT = {"high": dict(sh_n=112, el_n=8, w=62), "straight": dict(sh_n=86, el_n=4, w=30), "low": dict(sh_n=58, el_n=2, w=6),
         "sweep": dict(sh_n=70, el_n=30, w=-20)}


def ready(d):
    r = dict(READY[d["fight"]], **WEAPON.get(d["weapon_name"], {}))
    if d["fight"] != "shoot":
        r["sh_n"] = r.get("sh_n", 10) + 12                     # near elbow forward: the arm crosses in front of the body
    rest = d.get("arms_style", {}).get("rest")
    if rest and not d.get("far_busy"):
        r.update(REST[rest])
    return r


def strike(d, pose):
    """a strike or cast pose with the character's own off-hand placement and weapon-arm extension"""
    st = d.get("arms_style", {})
    out = dict(pose)
    if not d.get("far_busy") and st.get("far"):
        out.update(STRIKE[st["far"]])
    e = st.get("ext", 0.0)
    if e:
        out["el_n"] = out.get("el_n", 0) + e                  # a bent arm: the solve still lands the tip
        out["sh_n"] = out.get("sh_n", 0) + e * 0.35
    return out
