#!/usr/bin/env python3
"""portrait_frame.py - portraits with one shared framing: the same head size, chest and arms visible, for every character.

A composition guide (white lines on black: head, neck, shoulders, arms) is fed to the cached Canny ControlNet, so every character is
drawn at the same scale and position while the prompt decides who they are. SDXL + pixel-art-xl LoRA, offline, local GPU.

    python portrait_frame.py guide <out.png>                         write the guide image only
    python portrait_frame.py gen <out_dir> <seed,seed,...> <key,key,...> [control_scale]
Keys come from portrait_cast.CAST. Writes <out_dir>/<key>_<seed>.png (1152x960).
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)

import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))

W, H = 1152, 960
# Framing, as fractions of the frame. The head (hair top to chin) is about 40% of the height; the frame ends at the lower chest.
HEAD_CX, HEAD_TOP, HEAD_H, HEAD_W = 0.50, 0.06, 0.45, 0.30


def guide():
    """White 3 px lines on black. Head oval, jaw, neck, shoulders, upper arms and the chest line: enough to fix scale and place."""
    im = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    L = (255, 255, 255)
    cx, top, hh, hw = HEAD_CX * W, HEAD_TOP * H, HEAD_H * H, HEAD_W * W
    cy = top + hh / 2
    d.ellipse([cx - hw / 2, top, cx + hw / 2, top + hh], outline=L, width=4)            # head
    chin = top + hh
    nx0, nx1 = cx - hw * 0.20, cx + hw * 0.20
    d.line([nx0, chin - 10, nx0 - 6, chin + 0.07 * H], fill=L, width=4)                    # neck
    d.line([nx1, chin - 10, nx1 + 6, chin + 0.07 * H], fill=L, width=4)
    base = chin + 0.07 * H
    # shoulders sloping out to the arms, which hang to the bottom edge (slightly bent, a little rotated for a 3/4 look)
    d.line([nx0 - 6, base, cx - 0.30 * W, base + 0.07 * H, cx - 0.355 * W, base + 0.16 * H], fill=L, width=4, joint="curve")
    d.line([nx1 + 6, base, cx + 0.30 * W, base + 0.07 * H, cx + 0.34 * W, base + 0.16 * H], fill=L, width=4, joint="curve")
    d.line([cx - 0.355 * W, base + 0.16 * H, cx - 0.365 * W, H], fill=L, width=4)         # outer arms
    d.line([cx + 0.34 * W, base + 0.16 * H, cx + 0.355 * W, H], fill=L, width=4)
    d.line([cx - 0.25 * W, base + 0.17 * H, cx - 0.255 * W, H], fill=L, width=4)          # inner arms
    d.line([cx + 0.245 * W, base + 0.17 * H, cx + 0.25 * W, H], fill=L, width=4)
    d.line([cx, base + 0.02 * H, cx - 0.01 * W, H], fill=L, width=3)                      # chest centre
    return im

# skin, hair, clothing (RGB) per character: the colour-block guide carries the palette as well as the scale
COLOURS = {   # key: (skin, hair, clothing, accent); the accent is drawn as shoulder caps (cape, pauldron, shawl, fur)
    "ilsa": ((176, 118, 80), (40, 130, 130), (35, 50, 100), (215, 160, 40)), "f_brisa": ((226, 170, 140), (170, 50, 30), (150, 40, 40), (140, 140, 155)),
    "f_maren": ((214, 160, 120), (150, 70, 40), (110, 70, 40), (50, 85, 50)), "f_soraya": ((90, 55, 40), (225, 225, 235), (110, 60, 150), (235, 235, 240)),
    "f_tamsin": ((190, 140, 100), (30, 25, 30), (225, 215, 190), (150, 190, 220)), "m_corin": ((205, 150, 110), (30, 28, 32), (60, 60, 70), (170, 40, 50)),
    "m_halden": ((200, 150, 115), (160, 160, 165), (95, 65, 45), (170, 170, 175)), "m_idris": ((85, 55, 40), (85, 55, 40), (240, 235, 235), (50, 150, 140)),
    "m_pip": ((235, 190, 150), (215, 170, 80), (70, 100, 60), (120, 80, 50)), "f_nerys": ((190, 130, 90), (130, 45, 35), (200, 170, 120), (40, 160, 170)),
    "f_ysolde": ((240, 205, 190), (225, 230, 240), (150, 185, 215), (240, 245, 250)), "f_kaida": ((130, 85, 60), (30, 25, 30), (150, 35, 40), (30, 40, 80)),
    "f_wilhelmina": ((190, 140, 110), (215, 215, 220), (220, 210, 180), (70, 100, 60)), "m_darius": ((80, 52, 38), (30, 28, 32), (150, 155, 170), (40, 70, 170)),
    "m_leif": ((235, 195, 165), (130, 85, 50), (35, 50, 110), (200, 160, 50)), "m_tobias": ((210, 150, 110), (170, 80, 40), (60, 55, 55), (120, 70, 40)),
    "m_ragnar": ((230, 180, 150), (190, 85, 50), (110, 75, 50), (200, 190, 170)),
    "m_varek": ((190, 140, 105), (60, 40, 30), (70, 80, 100), (150, 150, 160)),
}


# which way each character faces in the final image: the model always draws them turned to the RIGHT, and the left-facing ones are mirrored afterwards
BARE_ARMS = set()
# sleeves + bracers drawn down both sides so the model draws visible arms: key -> (sleeve colour, bracer colour)
ARMS = {"m_ragnar": ((125, 88, 58), (165, 165, 155)), "m_varek": ((95, 108, 135), (115, 78, 50))}
FACES_LEFT = {"f_brisa", "f_soraya", "m_corin", "m_idris", "f_nerys", "f_kaida", "m_darius", "m_tobias"}


def colour_guide(key, bg=(104, 96, 118)):
    """A soft colour-block mannequin at the shared scale, turned three-quarters to the right: hair mass, head, neck, shoulders and arms in
    the character's colours. The features sit toward the turn, the far eye is smaller, an ear shows on the near side and the far shoulder
    is narrower, so the model draws a real turn and not a front view."""
    skin, hair, cloth, accent = COLOURS[key]
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    cx, top, hh, hw = HEAD_CX * W, HEAD_TOP * H, HEAD_H * H, HEAD_W * W
    hx = cx + 0.018 * W                                   # the head sits a little toward the turn
    base = top + hh + 0.035 * H
    SL, SR = 1.04, 0.80                                   # near (left in the image) and far (right) shoulder reach
    d.polygon([(hx - hw * 0.22, top + hh - 10), (hx + hw * 0.16, top + hh - 10), (cx + hw * 0.20, base), (cx - hw * 0.22, base)], fill=skin)  # neck
    d.polygon([(cx - hw * 0.22, base - 10), (cx - SL * 0.30 * W, base + 0.07 * H), (cx - SL * 0.36 * W, base + 0.17 * H), (cx - SL * 0.37 * W, H),
               (cx + SR * 0.355 * W, H), (cx + SR * 0.34 * W, base + 0.17 * H), (cx + SR * 0.30 * W, base + 0.07 * H), (cx + hw * 0.20, base - 10)], fill=cloth)
    d.polygon([(cx - hw * 0.22, base - 10), (cx - SL * 0.30 * W, base + 0.07 * H), (cx - SL * 0.36 * W, base + 0.17 * H),
               (cx - SL * 0.29 * W, base + 0.22 * H), (cx - 0.17 * W, base + 0.12 * H)], fill=accent)                                   # near shoulder cap
    d.polygon([(cx + hw * 0.20, base - 10), (cx + SR * 0.30 * W, base + 0.07 * H), (cx + SR * 0.36 * W, base + 0.17 * H),
               (cx + SR * 0.29 * W, base + 0.22 * H), (cx + 0.15 * W, base + 0.12 * H)], fill=accent)                                   # far shoulder cap
    if key in ARMS:
        sl, br = ARMS[key]
        dk = tuple(int(c * 0.35) for c in sl)
        for sgn, k in ((-1, SL * 0.37), (1, SR * 0.355)):
            xo, xi = cx + sgn * k * W, cx + sgn * (k - 0.13) * W
            d.polygon([(cx + sgn * (k - 0.01) * W, base + 0.17 * H), (xo, H), (xi, H), (cx + sgn * (k - 0.10) * W, base + 0.21 * H)], fill=sl)
            d.rectangle([min(xo, xi), 0.84 * H, max(xo, xi), H], fill=br)                              # bracer band
            d.line([cx + sgn * (k - 0.10) * W, base + 0.21 * H, xi, H], fill=dk, width=7)               # gap between arm and torso
    if key in BARE_ARMS:                                  # bare arms at the sides, so the model draws arms
        d.polygon([(cx - SL * 0.36 * W, base + 0.17 * H), (cx - SL * 0.37 * W, H), (cx - SL * 0.23 * W, H), (cx - SL * 0.27 * W, base + 0.21 * H)], fill=skin)
        d.polygon([(cx + SR * 0.34 * W, base + 0.17 * H), (cx + SR * 0.355 * W, H), (cx + SR * 0.22 * W, H), (cx + SR * 0.26 * W, base + 0.21 * H)], fill=skin)
    d.ellipse([hx - hw * 0.64, top - 0.02 * H, hx + hw * 0.60, top + hh * 0.78], fill=hair)                                          # hair mass
    d.ellipse([hx - hw * 0.46, top + 0.03 * H, hx + hw * 0.46, top + hh], fill=skin)                                                  # head, narrower: it is turned
    dark = tuple(int(c * 0.45) for c in skin)
    shade = tuple(int(c * 0.82) for c in skin)
    ey, fx = top + hh * 0.50, hx + hw * 0.17                                           # features centre, shifted toward the turn
    d.ellipse([hx - hw * 0.50, ey - 6, hx - hw * 0.38, ey + 34], fill=shade)                                                         # near ear
    for sx, ew, eh in ((-0.20, 22, 9), (0.14, 13, 8)):                                  # near eye bigger, far eye smaller and closer to the edge
        d.ellipse([fx + sx * hw - ew, ey - eh, fx + sx * hw + ew, ey + eh], fill=dark)
        d.line([fx + sx * hw - ew - 3, ey - 22, fx + sx * hw + ew + 3, ey - 26], fill=shade, width=7)
    d.polygon([(fx + 0.01 * hw, ey + 10), (fx + 0.22 * hw, ey + 66), (fx - 0.06 * hw, ey + 72)], fill=shade)                       # nose points to the turn
    d.line([fx - 0.10 * hw, top + hh * 0.77, fx + 0.14 * hw, top + hh * 0.77], fill=dark, width=8)                                   # mouth
    return im


def run_img2img(out, seeds, keys, strength):
    import torch
    from diffusers import StableDiffusionXLImg2ImgPipeline
    import portrait_cast as pc
    out.mkdir(parents=True, exist_ok=True)
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload(); pipe.enable_vae_tiling(); pipe.enable_attention_slicing()
    try:
        pipe.upcast_vae()
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    tail = ("upper body portrait, head chest and arms visible, defined eyes, crisp dark line art, three-quarter view, head and shoulders turned to the right, "
            "16-bit tactics RPG character portrait, flat colours, plain dark purple background")
    for k in keys:
        g_img = colour_guide(k)
        save_png(g_img, out / f"_guide_{k}.png")
        for sd in seeds:
            t0 = time.time()
            gen = torch.Generator("cuda").manual_seed(sd)
            im = pipe(prompt=pc.CAST[k][1] + ", " + tail, negative_prompt=pc.NEG, image=g_img, strength=strength,
                      num_inference_steps=30, guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=gen).images[0]
            if k in FACES_LEFT:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            save_png(im, out / f"{k}_{sd}.png")
            print(f"{k} seed {sd}: {time.time() - t0:.0f}s" + (" (mirrored to face left)" if k in FACES_LEFT else ""), flush=True)


def main():
    if sys.argv[1] == "guide":
        save_png(guide(), sys.argv[2])
        return
    if sys.argv[1] == "gen2":                    # gen2 <out_dir> <seeds> <keys> <strength>: colour-block guide + img2img (fast, natural pose)
        run_img2img(Path(sys.argv[2]), [int(x) for x in sys.argv[3].split(",")], sys.argv[4].split(","), float(sys.argv[5]))
        return
    import torch
    from diffusers import ControlNetModel, StableDiffusionXLControlNetPipeline
    import portrait_cast as pc
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in sys.argv[3].split(",")]
    keys = sys.argv[4].split(",")
    scale = float(sys.argv[5]) if len(sys.argv) > 5 else 0.55
    cn = ControlNetModel.from_pretrained("diffusers/controlnet-canny-sdxl-1.0", variant="fp16", torch_dtype=torch.float16)
    pipe = StableDiffusionXLControlNetPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", controlnet=cn,
                                                               torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload(); pipe.enable_vae_tiling(); pipe.enable_attention_slicing()
    try:
        pipe.upcast_vae()
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    g_img = guide()
    save_png(g_img, out / "_guide.png")
    tail = ("upper body portrait, head chest and arms visible, defined eyes, crisp dark line art, three-quarter view facing right, "
            "16-bit tactics RPG character portrait, flat colours, soft cel shading, plain dark purple background")
    for k in keys:
        for s in seeds:
            t0 = time.time()
            gen = torch.Generator("cuda").manual_seed(s)
            im = pipe(prompt=pc.CAST[k][1] + ", " + tail, negative_prompt=pc.NEG, image=g_img, controlnet_conditioning_scale=scale,
                      width=W, height=H, num_inference_steps=28, guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=gen).images[0]
            save_png(im, out / f"{k}_{s}.png")
            print(f"{k} seed {s}: {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
