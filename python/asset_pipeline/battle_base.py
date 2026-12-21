#!/usr/bin/env python3
"""battle_base.py - generate candidates for the puppet's base knight (one diffusion pass each, model fully on the GPU when it fits).

    python battle_base.py <out_dir> <seeds> [strength] [steps]
Writes <out_dir>/base_<seed>.png (raw 1024), base_<seed>_128.npy (finished 128 grid RGBA), base_<seed>_8x.png and prints the guide IoU.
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
import numpy as np
import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle_rig as br                      # noqa: E402
import battle_puppet as bp                   # noqa: E402
import battle_gen as bg                      # noqa: E402
import portrait_finish as pf                 # noqa: E402


def load_pipe():
    from diffusers import StableDiffusionXLImg2ImgPipeline
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_vae_tiling()
    mode = "gpu"
    try:
        pipe.to("cuda")
        torch.zeros(1, device="cuda")
    except Exception:
        pipe.enable_model_cpu_offload()
        mode = "offload"
    pipe.set_progress_bar_config(disable=True)
    return pipe, mode


def finish128(raw, colours=26):
    img, grid, n = pf.finish(raw, colours, 40, size=(128, 128))
    a = np.asarray(img)
    al = (a != np.array(pf.KEY)).any(2).astype(np.uint8) * 255
    return np.dstack([a, al])


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in sys.argv[2].split(",")]
    strength = float(sys.argv[3]) if len(sys.argv) > 3 else 0.70
    steps = int(sys.argv[4]) if len(sys.argv) > 4 else 24
    t0 = time.time()
    pipe, mode = load_pipe()
    print(f"loaded ({mode}) {time.time() - t0:.0f}s", flush=True)
    guide = br.draw_pose(br.DARIUS, bp.BASE)
    save_png(guide, out / "_guide_base.png")
    gm = bg.guide_mask(br.DARIUS, bp.BASE)
    for sd in seeds:
        t1 = time.time()
        g = torch.Generator("cuda").manual_seed(sd)
        im = pipe(prompt=bg.PROMPTS["darius"], negative_prompt=bg.NEG, image=guide, strength=strength, num_inference_steps=steps,
                  guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=g).images[0]
        raw = out / f"base_{sd}.png"
        save_png(im, raw)
        rgba = finish128(raw)
        np.save(out / f"base_{sd}_128.npy", rgba)
        al = rgba[..., 3] > 0
        gl = bp.draw_labels(br.DARIUS, bp.BASE) > 0
        iou = (al & gl).sum() / max(1, (al | gl).sum())
        bgc = np.where(al[..., None], rgba[..., :3], np.array((62, 54, 80))).astype(np.uint8)
        save_png(Image.fromarray(bgc).resize((512, 512), Image.NEAREST), out / f"base_{sd}_8x.png")
        print(f"seed {sd}: iou {iou:.3f} {time.time() - t1:.0f}s", flush=True)


if __name__ == "__main__":
    main()
