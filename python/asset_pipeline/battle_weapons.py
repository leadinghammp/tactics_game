#!/usr/bin/env python3
"""battle_weapons.py - more weapon styles on the puppet pipeline: spear thrust (Brisa), axe chop (Ragnar), staff cast (Soraya).

Each character = a Look (colours from the portrait) + a prompt + a base pose with separated limbs + a 12-frame attack that reuses
Darius's leg / root / lean / cape timing and swaps the arms and the weapon.

    python battle_weapons.py bases <out_dir> <seeds> [chars]     # one model load, candidate base knights
    python battle_weapons.py anim  <char> <base_128.npy> <out_prefix>
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)
import copy
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle_rig as br                      # noqa: E402
import battle_puppet as bp                   # noqa: E402

TAIL = "side view facing right, crisp dark outline, 16-bit tactics RPG battle sprite, flat colours, plain dark purple background"
NEG = ("3d render, realistic, photo, blurry, smooth gradient, noisy, text, watermark, extra limbs, deformed, two people, multiple characters, "
       "cropped, front view, modern clothing, pointed ears, shield, multiple weapons")

LOOKS = {
    "brisa": br.Look(skin=(226, 170, 140), hair=(170, 60, 35), armour=(172, 178, 192), armour_dark=(96, 102, 120), cape=None,
                     shield=None, rim=(0, 0, 0), weapon="spear", heavy=1.14, bone=dict(thigh=11, shin=11, torso=17, uarm=9.5, farm=9, head=8.5), wood=(150, 104, 62), blade=(210, 216, 228),
                     legs=(58, 68, 104), belt=(122, 80, 50), bracer=(176, 184, 198), boot=(150, 156, 170)),
    "ragnar": br.Look(skin=(230, 180, 150), hair=(190, 85, 50), armour=(160, 52, 46), armour_dark=(104, 34, 34), cape=None,
                      shield=None, rim=(0, 0, 0), weapon="axe", heavy=1.3, wood=(170, 125, 74), blade=(206, 212, 224),
                      legs=(66, 92, 134), belt=(206, 160, 62), fur=(228, 218, 198), bracer=(176, 184, 198), boot=(98, 62, 38)),
    "soraya": br.Look(skin=(110, 75, 55), hair=(235, 235, 245), armour=(112, 52, 162), armour_dark=(72, 30, 112), cape=None,
                      shield=None, rim=(0, 0, 0), weapon="staff", heavy=0.76, bone=dict(thigh=12.5, shin=12.5, torso=16, uarm=9, farm=10, head=8.5), glow=(90, 170, 255), wood=(120, 82, 54),
                      legs=(86, 40, 128), belt=(40, 150, 150), bracer=(206, 160, 62), boot=(60, 34, 70)),
    "tobias": br.Look(skin=(210, 150, 110), hair=(170, 80, 40), armour=(74, 66, 68), armour_dark=(44, 40, 42), cape=None,
                      shield=None, rim=(0, 0, 0), weapon="sword", wlen=11.0, heavy=0.8, bone=dict(thigh=12, shin=12, torso=14, uarm=10, farm=10.5, head=8.5), blade=(206, 212, 224),
                      legs=(112, 82, 58), belt=(90, 62, 40), bracer=(124, 90, 60), boot=(52, 40, 36)),
    "pip": br.Look(skin=(235, 190, 150), hair=(215, 170, 80), armour=(78, 122, 64), armour_dark=(48, 76, 42), cape=None,
                   shield=None, rim=(0, 0, 0), weapon="bow", heavy=0.84, bone=dict(thigh=9.5, shin=9.5, torso=13.5, uarm=8.5, farm=8.5, head=10), wood=(150, 100, 56),
                   legs=(118, 106, 64), belt=(110, 74, 44), bracer=(124, 86, 52), boot=(92, 62, 40)),
}
PROMPTS = {
    "brisa": "pixel, fair skinned female knight, short copper hair, full body battle sprite, polished steel breastplate and pauldrons over chainmail, "
             "crimson tabard with gold trim, brown leather belt, navy trousers, steel greaves, long wooden spear with steel leaf blade held in both hands, " + TAIL,
    "ragnar": "pixel, pale skinned male berserker, braided red beard, full body battle sprite, crimson red wool tunic with white fur collar and wide gold buckled belt, "
              "blue trousers with leather straps, steel bracers with gold studs, brown leather boots with fur cuffs, large steel battle axe held in both hands, bent knees, " + TAIL,
    "soraya": "pixel, dark brown skinned female sorceress, long white braided hair, full body battle sprite, deep purple robe with gold rune trim and teal sash, "
              "gold bracelets, soft dark boots, tall wooden staff with glowing blue orb, " + TAIL,
    "tobias": "pixel, freckled tan skinned young male thief, messy ginger hair, full body battle sprite, charcoal leather jerkin with brass buckles and mustard yellow scarf, "
              "brown trousers, leather bracers, dark strapped boots, short steel dagger held in the hand, " + TAIL,
    "pip": "pixel, freckled fair skinned teenage male archer, tousled blond hair, full body battle sprite, forest green hooded tunic with brown leather vest "
           "and quiver, tan trousers, leather arm guards, brown boots, wooden longbow held in the front hand, " + TAIL,
}
BASES = {
    "brisa": br.P(root=(14, 38), lean=4, sw=(104, -52), blade=10, grip2=True, ln=(124, 126), lf=(60, 100), cape=(-9, 3)),
    "ragnar": dict(br.P(root=(22, 42.5), lean=14, sw=(65, 40), sh=(40, 5), blade=-20, ln=(125, 150), lf=(45, 118), cape=(-9, 3), grip2=True), ab=(0, 0)),
    "soraya": br.P(root=(20, 38), lean=-6, sw=(100, 64), sh=(-24, -64), blade=-130, ln=(96, 94), lf=(88, 92), cape=(-9, 3)),
    "tobias": br.P(root=(18, 40), lean=40, sw=(88, 54), sh=(24, -12), blade=118, ln=(134, 166), lf=(18, 108), cape=(-9, 3)),
    "pip": br.P(root=(20, 38), lean=-5, sw=(0, 0), blade=-1, nock=12, ln=(120, 100), lf=(62, 92), cape=(-9, 3)),
}

# arms per frame: (sw upper/fore, blade angle, second-hand arm or None). Legs, root, lean, head and cape come from Darius's ATTACK.
ARMS = {
    "brisa": [((60, 25), -35, None), ((70, 40), -25, None), ((95, 100), -15, None), ((105, 120), -8, None), ((85, 70), -6, None),
              ((50, 25), -4, None), ((15, 0), -3, None), ((5, -5), -3, None), ((30, 10), -8, None), ((60, 40), -15, None),
              ((62, 30), -28, None)],
    "ragnar": [((75, 25), -62, (75, 35)), ((60, 20), -85, (78, 35)), ((-100, -60), -110, (85, 50)), ((-110, -70), -125, (95, 60)),
               ((-85, -50), -100, (80, 45)), ((-55, -30), -65, (70, 40)), ((-20, 0), -30, (60, 40)), ((20, 45), 25, (65, 50)),
               ((30, 60), 40, (60, 60)), ((40, 50), 20, (65, 50)), ((60, 35), -30, (70, 40))],
    "soraya": [((70, 30), -72, (78, 40)), ((65, 25), -78, (75, 35)), ((40, -5), -92, (60, 20)), ((-20, -55), -95, (40, -10)),
               ((-15, -45), -80, (20, -25)), ((-10, -30), -50, (10, -20)), ((5, -8), -18, (0, -12)), ((8, 0), -8, (-5, -10)),
               ((10, 2), -6, (-5, -8)), ((30, 15), -30, (30, 10)), ((60, 30), -60, (60, 30))],
}
DX = {"brisa": -9, "ragnar": -3, "soraya": -9}
TIP = {"brisa": 29, "ragnar": 15, "soraya": 25, "tobias": 11, "pip": 18}
TIP["ragnar"] = 22                # distance from the hand to the weapon's business end
TRAIL = {"brisa": [6, 7, 8], "ragnar": [6, 7, 8, 9], "soraya": []}
FLARE = {"soraya": [7, 8, 9]}                                  # frames with the orb flare and bolt


def attack(char):
    seq = []
    arms = ARMS[char] + [ARMS[char][0]]
    for i, base in enumerate(br.ATTACK):
        p = copy.deepcopy(base)
        sw, blade, sh = arms[i]
        p["sw"], p["blade"] = sw, blade
        if sh is None:
            p["grip2"] = True
        else:
            p["sh"] = sh
            p["grip2"] = False
        p["root"] = (p["root"][0] + DX[char], p["root"][1])
        seq.append(p)
    seq[11] = copy.deepcopy(seq[0])
    return seq


def tip_xy(look, pose, dist):
    j = br.joints(look, pose)
    h = j["sw"][2]
    a = math.radians(pose["blade"])
    return (h[0] + math.cos(a) * dist, h[1] + math.sin(a) * dist)


def run_bases():
    import os
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import time
    import torch
    from PIL import Image
    import battle_base as bb
    import battle_gen as bg
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    seeds = [int(x) for x in sys.argv[3].split(",")]
    chars = sys.argv[4].split(",") if len(sys.argv) > 4 else list(LOOKS)
    from diffusers import StableDiffusionXLImg2ImgPipeline
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload()
    pipe.enable_vae_tiling()
    try:
        pipe.upcast_vae()
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    for ch in chars:
        look, base = LOOKS[ch], BASES[ch]
        guide = br.draw_pose(look, base)
        save_png(guide, out / f"_guide_{ch}.png")
        lab = bp.draw_labels(look, base) > 0
        for sd in seeds:
            t0 = time.time()
            im = pipe(prompt=PROMPTS[ch], negative_prompt=NEG, image=guide, strength=0.70, num_inference_steps=24, guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle,
                      generator=torch.Generator("cuda").manual_seed(sd)).images[0]
            raw = out / f"{ch}_{sd}.png"
            save_png(im, raw)
            rgba = bb.finish128(raw, colours=20)
            np.save(out / f"{ch}_{sd}_128.npy", rgba)
            al = rgba[..., 3] > 0
            iou = (al & lab).sum() / max(1, (al | lab).sum())
            bgc = np.where(al[..., None], rgba[..., :3], np.array((62, 54, 80))).astype(np.uint8)
            save_png(Image.fromarray(bgc).resize((512, 512), Image.NEAREST), out / f"{ch}_{sd}_8x.png")
            print(f"{ch} seed {sd}: iou {iou:.3f} {time.time() - t0:.0f}s", flush=True)


def run_anim():
    import puppet_build as pb
    ch, base_npy, prefix = sys.argv[2], sys.argv[3], sys.argv[4]
    look, base = LOOKS[ch], BASES[ch]
    import battle_styles as bs
    if ch in bs.SEQ:                                    # per-character body mechanics (battle_styles); frame N+1 repeats frame 1
        sp, sms = bs.SEQ[ch]
        poses = list(sp) + [sp[0]]
        ms = list(sms) + [sms[0] + 40]
    else:
        poses, ms = attack(ch), pb.MS
    pup, pal, frames = pb.build(base_npy, prefix, 4, poses=poses, trail=False, look=look, base_pose=base)
    if ch in bs.SEQ:
        bs.effects(ch, look, poses, frames, TIP[ch])
        pb.save(frames, prefix, ms)
        print(ch, len(frames), "frames, palette", len(pal), "isolated pixels", pb.checks(frames))
        return

    def nearest(c):
        return pal[np.argmin(((pal.astype(float) - np.array(c)) ** 2).sum(1))]
    light, pale = nearest((240, 245, 255)), nearest((170, 190, 225))
    for i in TRAIL[ch]:
        pts = []
        for k in range(11):
            ps = br.blend(poses[i - 1], poses[i], k / 10)
            pts.append(tip_xy(look, ps, TIP[ch]))
        pb.add_trail(frames[i], pts, light, pale)
    if ch in FLARE:
        glow, core = nearest((120, 200, 255)), nearest((235, 250, 255))
        for i in FLARE[ch]:
            tx, ty = tip_xy(look, poses[i], TIP[ch])
            flare(frames[i], tx, ty, glow, core, big=(i == 8))
    pb.save(frames, prefix, pb.MS)
    print(ch, "palette", len(pal), "isolated pixels", pb.checks(frames))


def flare(o, x, y, glow, core, big=False):
    """Orb flare and a bolt flying right from the staff tip, over empty pixels only."""
    r = 4 if big else 3
    for yy in range(int(y) - r, int(y) + r + 1):
        for xx in range(int(x) - r, int(x) + r + 1):
            d = math.hypot(xx - x, yy - y)
            if d <= r and 0 <= xx < 64 and 0 <= yy < 64 and o[yy, xx, 3] == 0:
                o[yy, xx, :3] = core if d <= r * 0.5 else glow
                o[yy, xx, 3] = 255
    if big:
        for xx in range(int(x) + r + 1, 64):
            for dy in (0, 1):
                yy = int(y) + dy - (1 if xx % 3 else 0)
                if 0 <= yy < 64 and o[yy, xx, 3] == 0:
                    o[yy, xx, :3] = glow if (xx % 2) else core
                    o[yy, xx, 3] = 255


if __name__ == "__main__":
    {"bases": run_bases, "anim": run_anim}[sys.argv[1]]()
