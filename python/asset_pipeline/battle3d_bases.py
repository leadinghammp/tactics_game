#!/usr/bin/env python3
"""battle3d_bases.py - generate each character's base at the five view angles (side, 3/4, front, 3/4 back, back).

    python battle3d_bases.py <out_dir> <seeds> <chars> [views]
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
import battle3d as b3                         # noqa: E402
import battle_weapons as bw                   # noqa: E402
import battle_base as bb                      # noqa: E402


def prompt_for(ch, yaw):
    return bw.PROMPTS[ch].replace("side view facing right", b3.VIEW_TEXT[yaw])


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in sys.argv[2].split(",")]
    chars = sys.argv[3].split(",")
    views = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 else list(b3.VIEWS)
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
    for ch in chars:
        look = bw.LOOKS[ch]
        for yaw in views:
            pose = b3.view_pose(bw.BASES[ch], yaw)
            guide = b3.render(look, pose)
            save_png(guide, out / f"_guide_{ch}_{yaw}.png")
            lab = b3.render(look, pose, mode="labels") > 0
            for sd in seeds:
                t0 = time.time()
                im = pipe(prompt=prompt_for(ch, yaw), negative_prompt=bw.NEG, image=guide, strength=0.70, num_inference_steps=24,
                          guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=torch.Generator("cuda").manual_seed(sd)).images[0]
                if os.environ.get("BASE_REFINE"):                       # second pass: add detail and shading without moving anything
                    im = pipe(prompt=prompt_for(ch, yaw) + ", clean smooth pixel art, clean lines, large flat shaded areas", negative_prompt=bw.NEG, image=im, strength=0.28,
                              num_inference_steps=22, guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=torch.Generator("cuda").manual_seed(sd)).images[0]
                raw = out / f"{ch}_{yaw}_{sd}.png"
                save_png(im, raw)
                rgba = bb.finish128(raw, colours=24)
                np.save(out / f"{ch}_{yaw}_{sd}_128.npy", rgba)
                al = rgba[..., 3] > 0
                iou = (al & lab).sum() / max(1, (al | lab).sum())
                bgc = np.where(al[..., None], rgba[..., :3], np.array((62, 54, 80))).astype(np.uint8)
                save_png(Image.fromarray(bgc).resize((384, 384), Image.NEAREST), out / f"{ch}_{yaw}_{sd}_8x.png")
                print(f"{ch} yaw {yaw} seed {sd}: iou {iou:.3f} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
