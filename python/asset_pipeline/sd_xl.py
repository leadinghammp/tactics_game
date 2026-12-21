#!/usr/bin/env python3
"""SDXL + pixel-art-xl LoRA + Canny ControlNet, locked to the mannequin and the house palette.

Why this stack: the LoRA (nerijs/pixel-art-xl) draws genuine 8x8-pixel art with flat fills and
deliberate outlines, so the downsample is a grid snap instead of a blur. The ControlNet takes the
edge map of the programmatic guide, so faces, hands and weapons stay where the mannequin put them
and every frame of a sheet shares the same structure. img2img on top of that keeps the guide's
colour blocking. Everything runs offline on the local GPU once the weights are cached.

Run:  python python/asset_pipeline/sd_xl.py --kind portrait --chars elena --variants 3
      python python/asset_pipeline/sd_xl.py --kind battle
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import numpy as np
import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import house_style_gen as g            # noqa: E402
import pixel_cleanup as pc             # noqa: E402
import sd_portraits as sdp             # noqa: E402  (prompts, palette lock, guides)

OUT = g.OUT / "sdxl"
BASE = "stabilityai/stable-diffusion-xl-base-1.0"
LORA = ("nerijs/pixel-art-xl", "pixel-art-xl.safetensors")
CONTROL = "diffusers/controlnet-canny-sdxl-1.0"
PITCH = 8                               # the LoRA's native pixel size at SDXL resolution
NEG = "3d render, realistic, photo, blurry, smooth shading, gradient, noisy, text, watermark, extra limbs, deformed"


def load_pipe(use_control=True, lora_scale=1.0):
    from diffusers import ControlNetModel, StableDiffusionXLControlNetImg2ImgPipeline, StableDiffusionXLImg2ImgPipeline
    kw = dict(torch_dtype=torch.float16, use_safetensors=True)
    if use_control:
        cn = ControlNetModel.from_pretrained(CONTROL, variant="fp16", torch_dtype=torch.float16)
        pipe = StableDiffusionXLControlNetImg2ImgPipeline.from_pretrained(BASE, controlnet=cn, **kw)
    else:
        pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained(BASE, **kw)
    pipe.load_lora_weights(LORA[0], weight_name=LORA[1])
    try:
        pipe.fuse_lora(lora_scale=lora_scale)
    except Exception:
        pass
    pipe.enable_model_cpu_offload()      # 8 GB card: unet/controlnet/text encoders swap in and out
    pipe.enable_vae_tiling()
    pipe.enable_attention_slicing()
    try:
        pipe.upcast_vae()                # SDXL fp16 VAE can produce NaNs; decode in fp32
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    return pipe


def edge_map(guide_rgb: Image.Image) -> Image.Image:
    """1 px white edges wherever the (nearest-upscaled) guide changes colour; what Canny would find."""
    a = np.asarray(guide_rgb.convert("RGB")).astype(np.int16)
    dx = np.abs(np.diff(a, axis=1)).sum(-1) > 0
    dy = np.abs(np.diff(a, axis=0)).sum(-1) > 0
    e = np.zeros(a.shape[:2], bool)
    e[:, :-1] |= dx
    e[:-1, :] |= dy
    return Image.fromarray((e * 255).astype(np.uint8)).convert("RGB")


def detect_grid(a, pitches=range(6, 17)):
    """Find the pixel pitch and phase the model actually drew: blocks of the true size have near-zero
    colour variance; a smaller pitch also scores low, so take the largest pitch within 25% of the best."""
    H, W, _ = a.shape
    scores = {}
    for p in pitches:
        nh, nw = (H // p) - 1, (W // p) - 1
        best = None
        for oy in range(0, p, max(1, p // 4)):
            for ox in range(0, p, max(1, p // 4)):
                blocks = a[oy:oy + nh * p, ox:ox + nw * p].reshape(nh, p, nw, p, 3)
                v = blocks.var(axis=(1, 3)).mean()
                if best is None or v < best[0]:
                    best = (v, ox, oy)
        scores[p] = best
    vmin = min(s[0] for s in scores.values())
    ok = [p for p, s in scores.items() if s[0] <= vmin * 1.25 + 1.0]
    p = max(ok)
    v, ox, oy = scores[p]
    # refine the phase at full resolution for the chosen pitch
    nh, nw = (H // p) - 1, (W // p) - 1
    best = None
    for oy2 in range(p):
        for ox2 in range(p):
            blocks = a[oy2:oy2 + nh * p, ox2:ox2 + nw * p].reshape(nh, p, nw, p, 3)
            v = blocks.var(axis=(1, 3)).mean()
            if best is None or v < best[0]:
                best = (v, ox2, oy2)
    return p, best[1], best[2]


def grid_snap(img: Image.Image, out_size, pitch=None):
    """Take one colour per cell of the detected grid, then fit the cell image to the target size
    (nearest neighbour, so pixels stay hard)."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    H, W, _ = a.shape
    p, ox, oy = detect_grid(a) if pitch is None else (pitch, 0, 0)
    nh, nw = (H - oy) // p, (W - ox) // p
    blocks = a[oy:oy + nh * p, ox:ox + nw * p].reshape(nh, p, nw, p, 3)
    lo, hi = p // 4, p - p // 4
    cells = blocks[:, lo:hi, :, lo:hi, :].mean(axis=(1, 3)).astype(np.uint8)
    cell_img = Image.fromarray(cells, "RGB")
    if cell_img.size != tuple(out_size):
        cell_img = cell_img.resize(out_size, Image.NEAREST)
    return cell_img, (p, ox, oy)


def finish(raw, guide_mask, out_size, max_colors, families, face_layer, min_island, stamp_face=False, clean=True):
    from PIL import ImageFilter
    small, grid = grid_snap(raw, out_size)
    q = sdp.quantize_to_master(small, max_colors=max_colors, families=families)
    mask = guide_mask.filter(ImageFilter.MaxFilter(5 if out_size[1] > 64 else 3))
    alpha = (np.asarray(mask) > 0).astype(np.uint8) * 255
    rgba = np.dstack([np.asarray(q).copy(), alpha])
    if clean:
        rgba = pc.cleanup(rgba, min_island=min_island, mode_passes=0, do_order=False)  # keep the LoRA's own pixels
    if stamp_face:
        rgba = pc.stamp(rgba, face_layer)
    return Image.fromarray(rgba, "RGBA"), grid


def run(a):
    OUT.mkdir(parents=True, exist_ok=True)
    pipe = load_pipe(not a.no_control, a.lora_scale)
    chars = [c for c in a.chars.split(",") if c]
    portrait = a.kind == "portrait"
    out_size = (80, 96) if portrait else (64, 64)
    hi = (out_size[0] * a.gen_pitch, out_size[1] * a.gen_pitch)   # SDXL draws best near 1024 px
    budget = a.max_colors or (16 if portrait else 14)
    frames = [("neutral", None)] if portrait else [("stand", 0), ("attack", 2)]
    cols = (a.variants + 1)
    cw, ch = out_size[0] + 6, out_size[1] + 6
    board = Image.new("RGBA", (len(chars) * cols * cw + 10, len(frames) * ch + 10), g.INK[6] + (255,))
    for ci, name in enumerate(chars):
        S = g.CHARS[name]
        fams = sdp.char_families(S)
        meta = {"base": BASE, "lora": LORA, "controlnet": None if a.no_control else CONTROL, "strength": a.strength,
                "control_scale": a.control_scale, "steps": a.steps, "guidance": a.guidance, "frames": {}}
        for fi, (clip, idx) in enumerate(frames):
            if portrait:
                guide, gmask = sdp.guide_image(S, size=hi)
                face = pc.face_layer_portrait(S, "neutral")
                prompt = "pixel, " + sdp.PROMPTS[name] + ", flat colours, clean outlines, dark plain background"
            else:
                guide, gmask = sdp.battle_guide(S, clip, idx, size=hi)
                face = pc.face_layer_battle(S, g.CLIPS[clip][idx])
                prompt = "pixel, " + sdp.BATTLE_PROMPTS[name] + (", lunging and striking" if clip == "attack" else "") + ", flat colours, clean outlines, dark plain background"
            control = edge_map(guide)
            x0 = 5 + ci * cols * cw
            y0 = 5 + fi * ch
            board.alpha_composite(guide.resize(out_size, Image.BOX).convert("RGBA"), (x0, y0))
            if fi == 0:
                g.save_img(control.convert("RGBA"), OUT / f"{name}_{a.kind}_edges.png")
            for v in range(a.variants):
                seed = a.seed + v * 101
                gen = torch.Generator("cuda").manual_seed(seed)
                t0 = time.time()
                kw = dict(prompt=prompt, negative_prompt=NEG, image=guide, strength=a.strength,
                          num_inference_steps=a.steps, guidance_scale=a.guidance, generator=gen)
                if not a.no_control:
                    kw.update(control_image=control, controlnet_conditioning_scale=a.control_scale)
                raw = pipe(**kw).images[0]
                dt = time.time() - t0
                px, off = finish(raw, gmask, out_size, budget, fams, face, 4 if portrait else 3,
                                 stamp_face=a.stamp_face, clean=not a.no_clean)
                tag = f"{name}_{a.kind}_{clip}_{v}"
                g.save_img(raw.convert("RGBA"), OUT / f"{tag}_raw.png")
                g.save_img(px, OUT / f"{tag}_px.png")
                n = len({c for cnt, c in px.getcolors(out_size[0] * out_size[1]) if c[3]})
                meta["frames"][f"{clip}_{v}"] = {"seed": seed, "seconds": round(dt, 1), "colours": n, "grid": off}
                print(f"{tag}: {dt:.1f}s, {n} colours, grid pitch/phase {off}")
                tile = Image.new("RGBA", out_size, g.INK[6] + (255,))
                tile.alpha_composite(px)
                board.alpha_composite(tile, (x0 + (v + 1) * cw, y0))
        (OUT / f"{name}_{a.kind}_sdxl.json").write_text(json.dumps(meta, indent=2))
    scale = 4 if portrait else 3
    g.save_img(g.upscale(board, scale), OUT / f"{a.kind}_board_{scale}x.png")
    print("board:", OUT / f"{a.kind}_board_{scale}x.png")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["portrait", "battle"], default="portrait")
    ap.add_argument("--chars", default=",".join(sdp.PROMPTS))
    ap.add_argument("--variants", type=int, default=3)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--strength", type=float, default=0.6)
    ap.add_argument("--control-scale", type=float, default=0.6)
    ap.add_argument("--steps", type=int, default=28)
    ap.add_argument("--guidance", type=float, default=7.0)
    ap.add_argument("--lora-scale", type=float, default=1.0)
    ap.add_argument("--max-colors", type=int)
    ap.add_argument("--no-control", action="store_true")
    ap.add_argument("--gen-pitch", type=int, default=12, help="generation size = target size x this (12 -> 960x1152 portraits)")
    ap.add_argument("--stamp-face", action="store_true", help="overlay the programmatic face layer (off: keep the model's face)")
    ap.add_argument("--no-clean", action="store_true")
    run(ap.parse_args(argv))


if __name__ == "__main__":
    main()
