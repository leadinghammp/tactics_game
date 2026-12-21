#!/usr/bin/env python3
"""portrait_refine.py - img2img refinement passes over a chosen raw portrait (SDXL + pixel-art-xl LoRA, offline).

Keeps the composition, face and palette of the chosen raw and asks the model to redraw it with defined eyes and crisper line art.

    python portrait_refine.py <init_raw.png> <out_dir> <seed,seed,...> <strength,strength,...> [extra prompt]
Writes ref_s<strength*100>_<seed>.png (1152x960).
"""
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
import torch
from PIL import Image
from diffusers import StableDiffusionXLImg2ImgPipeline

PROMPT = ("pixel, bust portrait of a young woman duelist, tan skin, teal hair, large defined amber eyes with dark upper lashes "
          "and a bright highlight, thin dark eyebrows, saffron yellow cape, silver shoulder guard, navy tunic, "
          "crisp dark line art, bold clean outlines, sharp cloth folds, three-quarter view facing right, 16-bit tactics RPG portrait, "
          "flat colours, plain dark purple background")
REFINE_TAIL = ("large defined eyes with dark upper lashes and a bright highlight, thin dark eyebrows, crisp dark line art, bold clean outlines, "
               "sharp cloth folds, defined arms and sleeves, three-quarter view with the head turned, 16-bit tactics RPG portrait, flat colours")
NEG = "3d render, realistic, photo, blurry, smooth gradient, noisy, text, watermark, extra limbs, deformed, two people, hands, weapon, pointed ears"


def main():
    init = Image.open(sys.argv[1]).convert("RGB").resize((1152, 960), Image.LANCZOS)
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in sys.argv[3].split(",")]
    strengths = [float(s) for s in sys.argv[4].split(",")]
    key = os.environ.get("CAST_KEY")
    base = PROMPT
    if key:                                  # any cast member: their own traits first, then the shared refine wording
        import portrait_cast
        base = portrait_cast.CAST[key][1] + ", " + REFINE_TAIL
    prompt = os.environ.get("PORTRAIT_PROMPT", base) + (", " + sys.argv[5] if len(sys.argv) > 5 else "")
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload(); pipe.enable_vae_tiling(); pipe.enable_attention_slicing()
    try:
        pipe.upcast_vae()
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    for st in strengths:
        for s in seeds:
            t0 = time.time()
            g = torch.Generator("cuda").manual_seed(s)
            im = pipe(prompt=prompt, negative_prompt=NEG, image=init, strength=st, num_inference_steps=30, guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=g).images[0]
            save_png(im, out / f"ref_s{int(st * 100)}_{s}.png")
            print(f"strength {st} seed {s}: {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
