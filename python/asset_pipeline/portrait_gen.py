#!/usr/bin/env python3
"""portrait_gen.py - text-to-image portrait candidates with SDXL + pixel-art-xl LoRA (offline, local GPU).

    python portrait_gen.py <out_dir> <seed,seed,...> ["extra prompt"]
Writes raw_<seed>.png at 1152x960 (12 px per target pixel for a 96x80 portrait)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)
import os, sys, time
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import torch
from pathlib import Path
from diffusers import StableDiffusionXLPipeline

# The approved wording (the first batch, seeds 11-67). SDXL's CLIP keeps ~77 tokens: put what matters first.
PROMPT = ("pixel, bust portrait of a young woman duelist, tan skin, teal hair in a high ponytail with long side bangs, amber eyes, "
          "calm confident half-smile, saffron yellow short cape with a silver shoulder guard over a navy tunic, "
          "three-quarter view facing right, shoulders and chest visible, 16-bit tactics RPG character portrait, "
          "flat colours, clean dark outlines, soft cel shading, plain dark purple background")
# Alternative that kept the cape/tunic colours but framed tighter (second batch). Override the whole prompt with $PORTRAIT_PROMPT.
NEG = "3d render, realistic, photo, blurry, smooth gradient, noisy, text, watermark, extra limbs, deformed, two people, hands, weapon"
# If unwanted pointed ears / earrings appear, set $PORTRAIT_NEG_EXTRA="pointed ears, elf, earrings"


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in sys.argv[2].split(",")]
    prompt = os.environ.get("PORTRAIT_PROMPT", PROMPT) + (", " + sys.argv[3] if len(sys.argv) > 3 else "")
    neg = NEG + (", " + os.environ["PORTRAIT_NEG_EXTRA"] if os.environ.get("PORTRAIT_NEG_EXTRA") else "")
    pipe = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload(); pipe.enable_vae_tiling(); pipe.enable_attention_slicing()
    try: pipe.upcast_vae()
    except Exception: pass
    pipe.set_progress_bar_config(disable=True)
    for s in seeds:
        t0 = time.time()
        g = torch.Generator("cuda").manual_seed(s)
        im = pipe(prompt=prompt, negative_prompt=neg, width=1152, height=960, num_inference_steps=28, guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=g).images[0]
        save_png(im, out / f"raw_{s}.png")
        print(f"seed {s}: {time.time()-t0:.0f}s", flush=True)

main()
