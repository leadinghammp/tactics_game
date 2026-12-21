#!/usr/bin/env python3
"""battle_gen.py - rig guide -> SDXL + pixel-art-xl img2img -> 64x64 pixel battle frame.

    python battle_gen.py <out_dir> <seeds> <poses> [strength]
Writes <out_dir>/<pose>_<seed>_raw.png (1024) and <pose>_<seed>_64.png / _rgba.npy / _8x.png (finished 64x64 cell).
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
import portrait_finish as pf                 # noqa: E402

LOOKS = {"darius": br.DARIUS}
PROMPTS = {
    "darius": "pixel, dark brown skinned heavy knight, short dark brown hair, full body battle sprite, steel plate armour with pauldrons, "
              "royal blue cape, round blue shield with steel rim, steel sword, side view facing right, crisp dark outline, "
              "16-bit tactics RPG battle sprite, flat colours, plain dark purple background",
}
NEG = ("3d render, realistic, photo, blurry, smooth gradient, noisy, text, watermark, extra limbs, deformed, two people, "
       "multiple characters, cropped, front view, modern clothing, pointed ears")


def guide_mask(look, pose):
    g = np.asarray(br.draw_pose(look, pose).resize((64, 64), Image.BOX)).astype(int)
    return (np.abs(g - np.array(look.bg)).sum(2) > 40)


def iou(a_rgba_img, gm):
    a = np.asarray(a_rgba_img)
    rm = (a != np.array(pf.KEY)).any(2)
    # the model draws its own ground shadow; compare the figure only (above the feet line)
    inter = (rm & gm).sum(); union = (rm | gm).sum()
    return inter / max(1, union)


def finish_frame(raw, colours=22):
    img, grid, n = pf.finish(raw, colours, 40, size=(64, 64))
    return img


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in sys.argv[2].split(",")]
    poses = sys.argv[3].split(",")
    strength = float(sys.argv[4]) if len(sys.argv) > 4 else 0.85
    from diffusers import StableDiffusionXLImg2ImgPipeline
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload(); pipe.enable_vae_tiling(); pipe.enable_attention_slicing()
    try:
        pipe.upcast_vae()
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    look = LOOKS["darius"]
    for pose in poses:
        pdef = br.ATTACK[int(pose[1:])] if pose[0] == "a" else br.POSES[pose]
        guide = br.draw_pose(look, pdef)
        save_png(guide, out / f"_guide_{pose}.png")
        for sd in seeds:
            t0 = time.time()
            g = torch.Generator("cuda").manual_seed(sd)
            im = pipe(prompt=PROMPTS["darius"], negative_prompt=NEG, image=guide, strength=strength, num_inference_steps=30,
                      guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=g).images[0]
            im = pipe(prompt=PROMPTS["darius"], negative_prompt=NEG, image=im, strength=0.40, num_inference_steps=30,
                      guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=torch.Generator("cuda").manual_seed(sd)).images[0]       # refine pass, as for portraits
            raw = out / f"{pose}_{sd}_raw.png"
            save_png(im, raw)
            img = finish_frame(raw)
            save_png(img, out / f"{pose}_{sd}_64.png")
            a = np.asarray(img); al = (a != np.array(pf.KEY)).any(2).astype(np.uint8) * 255
            np.save(out / f"{pose}_{sd}_64_rgba.npy", np.dstack([a, al]))
            bg = np.where((al > 0)[..., None], a, np.array((62, 54, 80))).astype(np.uint8)
            save_png(Image.fromarray(bg).resize((512, 512), Image.NEAREST), out / f"{pose}_{sd}_8x.png")
            print(f"{pose} seed {sd}: iou {iou(img, guide_mask(look, pdef)):.3f} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
