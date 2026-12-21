#!/usr/bin/env python3
"""portrait_refine_batch.py - the img2img refine pass for many cast members with ONE model load.

    python portrait_refine_batch.py <out_dir> <strength> key:raw.png[:seed] [key:raw.png[:seed] ...]

Each job uses the character's own traits from portrait_cast.CAST plus the shared refine wording (defined eyes, line art, arms and
sleeves). Writes <out_dir>/<key>.png (1152x960)."""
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portrait_cast                       # noqa: E402
import portrait_refine as pr               # noqa: E402


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    strength = float(sys.argv[2])
    jobs = []
    for a in sys.argv[3:]:
        parts = a.split(":")
        jobs.append((parts[0], parts[1], int(parts[2]) if len(parts) > 2 else 4))
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload(); pipe.enable_vae_tiling(); pipe.enable_attention_slicing()
    try:
        pipe.upcast_vae()
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    for key, raw, seed in jobs:
        t0 = time.time()
        init = Image.open(raw).convert("RGB").resize((1152, 960), Image.LANCZOS)
        prompt = portrait_cast.CAST[key][1] + ", " + pr.REFINE_TAIL
        g = torch.Generator("cuda").manual_seed(seed)
        im = pipe(prompt=prompt, negative_prompt=pr.NEG, image=init, strength=strength, num_inference_steps=30, guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=g).images[0]
        save_png(im, out / f"{key}.png")
        print(f"{key} seed {seed}: {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
