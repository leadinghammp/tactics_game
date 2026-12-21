#!/usr/bin/env python3
"""puppet_paint.py - generation pass over the cast_puppets2 puppets: SDXL + pixel-art-xl LoRA img2img with the puppet's rest render as the guide.

The guide is the puppet's 64 px rest pose scaled x16 onto the character background (the same 1024 guide format as battle3d_bases), so the painted
figure keeps the puppet's limb positions. Output per seed: raw 1024 png, a 64 px RGBA npy (palette-locked), an 8x preview png.
puppet_restack.py then cuts the painting back into the puppet's parts and re-stacks them in depth order.

    python puppet_paint.py <out_dir> <seeds> <chars>      e.g.  python puppet_paint.py ../graphics/new_character/puppet_paint 51,53,55 brisa,soraya,tobias,pip
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np
import torch
from PIL import Image

import battle_weapons as bw                   # noqa: E402
import battle3d as b3                         # noqa: E402
import portrait_finish as pf                  # noqa: E402
import cast_puppets2 as cp                    # noqa: E402

EXTRA = {   # what the puppet adds to each costume, so the painting matches the parts
    "brisa": "red kite shield with a gold stripe on her rear arm, steel pauldrons and greaves, crimson tabard, long spear held upright",
    "soraya": "gold circlet, long white hair down her back, purple mantle over the shoulders, wide bell sleeves, long robe to the floor, staff with a glowing blue orb",
    "tobias": "crouched low, mustard yellow scarf with trailing tails, short dark cloak, leg wraps, dagger held in reverse grip",
    "pip": "green hood up, quiver of arrows on his back, tall wooden longbow held upright in front, leather bracer",
}


# short prompts (the CLIP encoder stops at 77 tokens; the long costume prompts lost their ends)
PROMPT2 = {
    "brisa": "pixel, female knight with short copper hair, battle sprite, three-quarter view facing right, steel pauldrons and greaves, crimson tabard, "
             "red kite shield with gold cross, long spear held upright, 16-bit tactics RPG, crisp dark outline, flat colours, plain dark purple background",
    "soraya": "pixel, sorceress with deep dark brown skin, long white hair, gold circlet, battle sprite, three-quarter view facing right, purple robe to the floor, "
              "purple mantle, wide bell sleeves, teal sash, staff with glowing blue orb, 16-bit tactics RPG, crisp dark outline, flat colours, plain dark purple background",
    "tobias": "pixel, young male thief, bright mustard yellow scarf, fair freckled skin, messy ginger hair, crouched low, battle sprite, three-quarter view facing right, grey leather jerkin with light lapels and brass buckles, "
              "short dark cloak, leg wraps, reverse grip dagger, 16-bit tactics RPG, crisp dark outline, flat colours, plain dark purple background",
    "pip": "pixel, teenage male archer, blond hair, green hood up, battle sprite, three-quarter view facing right, green tunic, brown leather vest, quiver on back, "
           "tall wooden longbow held upright in front, brown boots, 16-bit tactics RPG, crisp dark outline, flat colours, plain dark purple background",
}


GUIDE_BG = (104, 96, 118)


def guide_for(pup, look):
    img = cp.render(pup, pup.rest)[0]
    g = np.zeros((64, 64, 3), np.uint8); g[:] = look.bg if look is not None else GUIDE_BG
    m = img[..., 3] > 0
    g[m] = img[..., :3][m]
    return Image.fromarray(g).resize((1024, 1024), Image.NEAREST), m


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in sys.argv[2].split(",")]
    chars = sys.argv[3].split(",")
    strength = float(os.environ.get("PAINT_STRENGTH", "0.55"))
    from diffusers import StableDiffusionXLImg2ImgPipeline
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload(); pipe.enable_vae_tiling()
    try:
        pipe.upcast_vae()
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    import cast_roster as cr                  # the whole cast: the four original puppets + the roster variants
    pups = {p.name: p for p in cr.ALL}
    for ch in chars:
        look, pup = bw.LOOKS.get(ch), pups[ch]
        guide, gm = guide_for(pup, look)
        save_png(guide, out / f"_guide_{ch}.png")
        prompt = PROMPT2.get(ch) or pup.spec["prompt"]
        for sd in seeds:
            t0 = time.time()
            g = torch.Generator("cuda").manual_seed(sd)
            im = pipe(prompt=prompt, negative_prompt=bw.NEG, image=guide, strength=strength, num_inference_steps=26, guidance_scale=7.0,
                      callback_on_step_end=_rc.gpu_step_throttle, generator=g).images[0]
            im = pipe(prompt=prompt.replace("16-bit tactics RPG, ", "clean pixel art, large flat shaded areas, "), negative_prompt=bw.NEG, image=im, strength=0.28,
                      num_inference_steps=22, guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle,
                      generator=torch.Generator("cuda").manual_seed(sd)).images[0]
            raw = out / f"{ch}_{sd}.png"
            save_png(im, raw)
            img, grid, n = pf.finish(raw, 22, 40, size=(64, 64))
            a = np.asarray(img)
            al = (a != np.array(pf.KEY)).any(2)
            rgba = np.dstack([a, al.astype(np.uint8) * 255])
            np.save(out / f"{ch}_{sd}_64.npy", rgba)
            iou = (al & gm).sum() / max(1, (al | gm).sum())
            prev = np.where(al[..., None], a, np.array((62, 54, 80))).astype(np.uint8)
            save_png(Image.fromarray(prev).resize((512, 512), Image.NEAREST), out / f"{ch}_{sd}_8x.png")
            print(f"{ch} seed {sd}: iou {iou:.3f} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
