#!/usr/bin/env python3
"""Diffusion-assisted portraits in the house style.

The programmatic bust (house_style_gen.draw_bust) fixes pose, framing, colour blocking and the
three-quarter view. Stable Diffusion 1.5 img2img (local, offline, cached weights) adds organic
anatomy, hair flow and face structure on top of that guide. The result is then pulled back into
the style: downsampled to 80x96, quantised to the master palette, background removed, and saved
as .png (mandatory rule) next to a .json with the generation parameters.

Run:  python python/asset_pipeline/sd_portraits.py --chars elena --strength 0.55 --seed 7
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import numpy as np
import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import house_style_gen as g  # noqa: E402

OUT = g.OUT / "sd"
PROMPTS = {
    "elena":  "pixel art bust portrait of a young woman knight, blonde hair in a high ponytail, blue tunic, grey steel pauldrons, gold sash, confident calm expression, three-quarter view facing right",
    "aria":   "pixel art bust portrait of a young dark-skinned woman archer, head covered by a green cloth hood tied under the chin, only a dark fringe showing, pale mint scarf, watchful eyes, three-quarter view facing right",
    "theron": "pixel art bust portrait of a thin elderly male mage with silver hair, wide-brimmed drooping purple wizard hat with a gold band, plum robe with gold trim, wry expression, three-quarter view facing right",
    "kael":   "pixel art bust portrait of a lean dark-skinned young man rogue, short dark plum hair, grey sleeveless tunic, red-orange scarf, sly half-smile, three-quarter view facing right",
}
STYLE_PREFIX = ("pixel art, 16-bit SNES JRPG portrait, clean flat cel shading, limited palette, "
                "solid dark background, ")
STYLE_SUFFIX = ""
NEGATIVE = ("photo, photorealistic, 3d render, blurry, noisy, jpeg artifacts, text, watermark, signature, "
            "extra fingers, deformed, cropped head, multiple people, frame, border")


def master_palette_array(families=None):
    """Master palette, optionally restricted to the families a character actually wears."""
    cols = [g.C(fam, i) for fam, ramp in g.PAL.items() if families is None or fam in families for i in range(len(ramp))]
    return np.array(cols, dtype=np.float32)


def char_families(S):
    """The colour families this character is allowed to use: skin, hair, cloth, accent, eye, metal, ink."""
    fams = {S["skin"], S["hair"], S["torso"], S["legs"], S["boots"], S["accent"], S["eye"], "ink"}
    for k in ("pauldron", "sleeve", "forearm", "hands"):
        if S.get(k):
            fams.add(S[k])
    if S["weapon"] in ("sword", "dagger", "bow"):
        fams |= {"slate", "umber", "gold"}
    if S["weapon"] == "staff":
        fams |= {"umber", "gold", "gale"}
    return fams


def srgb_to_lab(rgb):
    """rgb float 0-255 array (...,3) -> Lab, for perceptual nearest-colour matching."""
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    L = 116 * f[..., 1] - 16
    a = 500 * (f[..., 0] - f[..., 1])
    b = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], axis=-1)


def quantize_to_master(img: Image.Image, max_colors=None, families=None):
    """Nearest palette colour per pixel (Lab distance) within the allowed families, then limited to
    the N most used colours so the result stays inside the budget."""
    pal = master_palette_array(families)
    pal_lab = srgb_to_lab(pal)
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    lab = srgb_to_lab(arr)
    d = ((lab[..., None, :] - pal_lab[None, None, :, :]) ** 2).sum(-1)
    idx = d.argmin(-1)
    if max_colors:
        counts = np.bincount(idx.ravel(), minlength=len(pal))
        keep = np.argsort(-counts)[:max_colors]
        sub = pal_lab[keep]
        d2 = ((lab[..., None, :] - sub[None, None, :, :]) ** 2).sum(-1)
        idx = keep[d2.argmin(-1)]
    out = pal[idx].astype(np.uint8)
    return Image.fromarray(out, "RGB")


BATTLE_PROMPTS = {
    "elena":  "full body pixel art sprite of a young woman knight standing, blonde ponytail, blue tunic, grey pauldrons and greaves, gold sash, sword in right hand",
    "aria":   "full body pixel art sprite of a small dark-skinned woman archer standing, green hood and tunic, brown trousers, mint scarf, wooden bow in left hand",
    "theron": "full body pixel art sprite of a tall thin elderly mage standing, silver hair, drooping purple wizard hat, long plum robe with gold trim, wooden staff with glowing orb",
    "kael":   "full body pixel art sprite of a lean dark-skinned young man rogue standing, short plum hair, grey sleeveless tunic, red-orange scarf, brown trousers, dagger",
}
BATTLE_PREFIX = "pixel art, 16-bit SNES JRPG battle sprite, front view, clean flat cel shading, limited palette, solid dark background, "


def guide_image(S, size=(400, 480)):
    """The reference-derived bust (fe_portrait: lighting-model shading, FE proportions), neutral emotion,
    on the indigo background, upscaled with nearest neighbour as the img2img init."""
    import fe_portrait as fp
    bust = fp.build(S, "neutral")
    canvas = Image.new("RGBA", bust.size, g.INK[6] + (255,))
    canvas.alpha_composite(bust)
    return canvas.convert("RGB").resize(size, Image.NEAREST), bust.split()[3]


def battle_guide(S, pose_name="stand", frame=0, size=(512, 512)):
    """The programmatic 64 px battle frame as the img2img init (8x nearest)."""
    pose = g.CLIPS[pose_name][frame]
    fr = g.render_frame(S, "battle", "down", pose)
    canvas = Image.new("RGBA", fr.size, g.INK[6] + (255,))
    canvas.alpha_composite(fr)
    return canvas.convert("RGB").resize(size, Image.NEAREST), fr.split()[3]


def load_pipe(model):
    from diffusers import StableDiffusionImg2ImgPipeline
    pipe = StableDiffusionImg2ImgPipeline.from_pretrained(model, torch_dtype=torch.float16, safety_checker=None,
                                                          requires_safety_checker=False)
    pipe = pipe.to("cuda")
    pipe.enable_attention_slicing()
    pipe.set_progress_bar_config(disable=True)
    return pipe


def despeckle(arr):
    """Replace single pixels that share a colour with none of their 4 neighbours by the majority neighbour."""
    h, w, _ = arr.shape
    out = arr.copy()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            c = arr[y, x]
            nb = [arr[y - 1, x], arr[y + 1, x], arr[y, x - 1], arr[y, x + 1]]
            if any((n == c).all() for n in nb):
                continue
            keys = [tuple(n) for n in nb]
            out[y, x] = max(set(keys), key=keys.count)
    return out


def finish(raw: Image.Image, guide_mask: Image.Image, max_colors, size=(80, 96), dilate=5, face_layer=None,
           min_island=4, families=None):
    """Back into pixel art: smooth the diffusion noise, area-downsample, master-palette quantise,
    cut the silhouette with the guide's mask, then the crisp clean-up pass (clusters, outline law,
    selective AA) and the programmatic face layer on top."""
    import pixel_cleanup as pc
    from PIL import ImageFilter
    smooth = raw.filter(ImageFilter.MedianFilter(5))
    small = smooth.resize(size, Image.BOX)
    q = quantize_to_master(small, max_colors=max_colors, families=families)
    arr = np.asarray(q).copy()
    mask = guide_mask.filter(ImageFilter.MaxFilter(dilate))      # dilate so hair may grow past the guide
    alpha = (np.asarray(mask) > 0).astype(np.uint8) * 255
    rgba = np.dstack([arr, alpha])
    rgba = pc.cleanup(rgba, min_island=min_island)
    if face_layer is not None:
        rgba = pc.stamp(rgba, face_layer)
    return Image.fromarray(rgba, "RGBA")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--chars", default=",".join(PROMPTS))
    ap.add_argument("--model", default="runwayml/stable-diffusion-v1-5")
    ap.add_argument("--strength", type=float, default=0.55, help="how far from the guide (0 = copy, 1 = ignore)")
    ap.add_argument("--steps", type=int, default=34)
    ap.add_argument("--guidance", type=float, default=7.5)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--variants", type=int, default=2)
    ap.add_argument("--max-colors", type=int)
    ap.add_argument("--kind", choices=["portrait", "battle"], default="portrait")
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    pipe = load_pipe(a.model)
    chars = [c for c in a.chars.split(",") if c]
    if a.kind == "battle":
        return run_battle(a, pipe, chars)
    if a.max_colors is None:
        a.max_colors = g.STYLE["figures"]["portrait"]["max_colors"]
    contact = Image.new("RGBA", (len(chars) * (a.variants + 1) * 100, 2 * 110), g.INK[6] + (255,))
    for ci, name in enumerate(chars):
        S = g.CHARS[name]
        guide, gmask = guide_image(S)
        g.save_img(guide.convert("RGBA"), OUT / f"{name}_guide.png")
        prompt = STYLE_PREFIX + PROMPTS[name] + STYLE_SUFFIX
        meta = {"model": a.model, "strength": a.strength, "steps": a.steps, "guidance": a.guidance, "seeds": [],
                "prompt": prompt, "negative": NEGATIVE}
        x0 = ci * (a.variants + 1) * 100
        contact.alpha_composite(guide.resize((80, 96), Image.BOX).convert("RGBA"), (x0 + 10, 7))
        for v in range(a.variants):
            seed = a.seed + v * 101
            gen = torch.Generator("cuda").manual_seed(seed)
            t0 = time.time()
            raw = pipe(prompt=prompt, negative_prompt=NEGATIVE, image=guide,
                       strength=a.strength, num_inference_steps=a.steps, guidance_scale=a.guidance, generator=gen).images[0]
            dt = time.time() - t0
            g.save_img(raw.convert("RGBA"), OUT / f"{name}_raw_{v}.png")
            import pixel_cleanup as pc
            px = finish(raw, gmask, a.max_colors, face_layer=pc.face_layer_portrait(S, "neutral"), families=char_families(S))
            g.save_img(px, OUT / f"{name}_px_{v}.png")
            n = len({c for cnt, c in px.getcolors(80 * 96) if c[3]})
            meta["seeds"].append({"seed": seed, "seconds": round(dt, 1), "colours": n})
            print(f"{name} v{v}: seed {seed}, {dt:.1f}s, {n} colours")
            contact.alpha_composite(raw.resize((80, 96), Image.BOX).convert("RGBA"), (x0 + 110 + v * 100, 7))
            tile = Image.new("RGBA", (80, 96), g.INK[6] + (255,))
            tile.alpha_composite(px)
            contact.alpha_composite(tile, (x0 + 110 + v * 100, 110))
        (OUT / f"{name}_sd.json").write_text(json.dumps(meta, indent=2))
    g.save_img(g.upscale(contact, 2), OUT / "sd_contact_2x.png")
    print("contact sheet:", OUT / "sd_contact_2x.png")


def run_battle(a, pipe, chars):
    """Diffusion pass over the 64 px battle frames: stand and strike for each character."""
    budget = a.max_colors or g.STYLE["figures"]["battle_unit"]["max_colors"]
    frames = [("stand", 0), ("attack", 2)]
    contact = Image.new("RGBA", (len(chars) * (a.variants + 1) * 70 + 10, len(frames) * 74 + 10), g.INK[6] + (255,))
    for ci, name in enumerate(chars):
        S = g.CHARS[name]
        prompt = BATTLE_PREFIX + BATTLE_PROMPTS[name]
        meta = {"model": a.model, "strength": a.strength, "steps": a.steps, "guidance": a.guidance,
                "prompt": prompt, "negative": NEGATIVE, "frames": {}}
        for fi, (clip, idx) in enumerate(frames):
            p = prompt if clip == "stand" else prompt.replace("standing", "lunging forward and striking")
            guide, gmask = battle_guide(S, clip, idx)
            x0 = 5 + ci * (a.variants + 1) * 70
            y0 = 5 + fi * 74
            contact.alpha_composite(guide.resize((64, 64), Image.BOX).convert("RGBA"), (x0, y0))
            for v in range(a.variants):
                seed = a.seed + v * 101
                gen = torch.Generator("cuda").manual_seed(seed)
                raw = pipe(prompt=p, negative_prompt=NEGATIVE, image=guide, strength=a.strength,
                           num_inference_steps=a.steps, guidance_scale=a.guidance, generator=gen).images[0]
                import pixel_cleanup as pc
                px = finish(raw, gmask, budget, size=(64, 64), dilate=3, min_island=3,
                            face_layer=pc.face_layer_battle(S, g.CLIPS[clip][idx]), families=char_families(S))
                g.save_img(raw.convert("RGBA"), OUT / f"{name}_battle_{clip}_raw_{v}.png")
                g.save_img(px, OUT / f"{name}_battle_{clip}_px_{v}.png")
                n = len({c for cnt, c in px.getcolors(64 * 64) if c[3]})
                meta["frames"][f"{clip}_{v}"] = {"seed": seed, "colours": n}
                print(f"{name} {clip} v{v}: seed {seed}, {n} colours")
                tile = Image.new("RGBA", (64, 64), g.INK[6] + (255,))
                tile.alpha_composite(px)
                contact.alpha_composite(tile, (x0 + (v + 1) * 70, y0))
        (OUT / f"{name}_battle_sd.json").write_text(json.dumps(meta, indent=2))
    g.save_img(g.upscale(contact, 3), OUT / "battle_board_3x.png")
    print("battle board:", OUT / "battle_board_3x.png")


if __name__ == "__main__":
    main()
