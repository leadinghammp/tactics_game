#!/usr/bin/env python3
"""portrait_people.py - portraits for the 46 people who have none (42 recruits, 4 named bosses) and class-variant portraits.

The recipe is the approved one (skill pixel-art-production): SDXL + pixel-art-xl, a colour-block guide at the shared framing,
img2img 0.93, pick a seed, refine 0.42, finish to 144x120 with portrait_finish.py --size 144x120 --lines 0.5.
Who they are comes from paint_people.PEOPLE (the battle art's own descriptions), so portrait and fighter agree.

    python portrait_people.py base <out_dir> <seed,seed> [key,key,...]      candidates, <key>_<seed>.png (1152x960)
    python portrait_people.py refine <out_dir> 0.42 key:raw.png [...]       <key>.png
    python portrait_people.py variant <out_dir> <seed,seed> key:look:base.png [...]
        the person's finished portrait with the clothes below the chin repainted for a class look
        (rider, knight, thief, mage, cleric, or "own": the person's OWN outfit); the face and hair are kept as
        they are. <key>__<look>_<seed>.png
    python portrait_people.py list                                          every job: who, prompt, guide colours

Runs on the processor unless PORTRAIT_DEVICE=cuda (the 25% card cap cannot be held by SDXL on this card: ask the user first).
PORTRAIT_THREADS sets the threads (default half the cores). PORTRAIT_RESIDENT=1 keeps the whole model on the card
(less main memory, when other jobs need it).
"""
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
DEVICE = os.environ.get("PORTRAIT_DEVICE", "cpu")
if DEVICE == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""          # the card is never touched
os.environ.setdefault("HF_HUB_OFFLINE", "1")

from PIL import Image, ImageDraw  # noqa: E402

import paint_people as pp  # noqa: E402
sys.path.insert(0, str(HERE.parent))
from campaign import families  # noqa: E402
import portrait_cast as pc  # noqa: E402
import portrait_frame as pf  # noqa: E402
from cast2.figure import tones  # noqa: E402
from pngio import save_png  # noqa: E402

# the shared negatives, plus what the first trial drew: 19th-century officers' coats and a shiny muscle suit
NEG = pc.NEG + ", military uniform, medals, ribbons, epaulettes, muscle suit, spandex"

W, H = pf.W, pf.H
SKIN = {"skin_fair": "skin_fair", "tan": "tan", "skin_deep": "skin_deep", "skin_dark": "skin_dark"}
TAIL = ("upper body portrait, head chest and arms visible, defined eyes, crisp dark line art, three-quarter view, "
        "head and shoulders turned to the right, 16-bit tactics RPG character portrait, flat colours, plain dark purple background")
# what each class look wears from the chest down; the colours keep the person's own where it makes sense
LOOKS = {
    "rider": "a hooded riding cloak over a quilted leather riding coat with a high collar and a cloak brooch",
    "knight": "full steel plate armour with a high gorget, rounded steel pauldrons and a surcoat over the breastplate",
    "thief": "a dark hooded leather jerkin with buckled straps and a scarf pulled down below the chin",
    "mage": "a dark hooded sorcerer's robe with glowing arcane runes along the collar and a gem clasp",
    "cleric": "white and gold priestly vestments with a high collar, a stole and a radiant sun emblem",
}
LOOK_CLOTH = {"knight": (150, 155, 165), "cleric": (230, 225, 210), "mage": (60, 45, 80)}
# relatives whose first outfit copied their kin's: their own clothes, still with the house colour (campaign/families.py).
# Painted like a class look ("variant" with the look "own"), saved as <key>__own_<seed>.png and used as the base portrait.
OWN = {
    "ildi": ("a steel breastplate over a quilted dark red gambeson, a blue sash across the chest and a steel gorget",
             (120, 50, 50)),
    "aurel": ("a black leather riding coat with a high collar, a forest green scarf and a silver brooch", (40, 36, 48)),
}


def rgb(family, step=1):
    if family == "ink":                             # black cloth: tones() reads the neutrals as light cloth
        return (40, 36, 48) if step else (70, 64, 80)
    return tones(family)[step]


def people():
    """key -> dict(who, face, outfit, colours, left)"""
    out = {}
    for i, (key, cls, look, s) in enumerate(pp.PEOPLE):
        who, _, rest = look.partition(" with realistic adult body proportions")
        rest = rest.split("height. ", 1)[1] if "height. " in rest else rest
        face, _, outfit = rest.partition(". ")
        face = face.replace("He has ", "").replace("She has ", "")
        outfit = outfit.split(". ")[0]                  # the outfit sentence only, not the era sentence after it
        outfit = outfit.replace("He wears ", "").replace("She wears ", "").split(", ")[0].rstrip(".")
        for art in ("a ", "an "):
            outfit = outfit[len(art):] if outfit.startswith(art) else outfit
        torso = s["torso"]["mat"]
        sleeve = (s.get("arms") or {}).get("sleeve") or torso
        out[key] = dict(cls=cls, who=who.lower().rstrip(","), face=face, outfit=outfit, left=i % 2 == 1,
                        colours=(rgb(SKIN.get(s["skin"], s["skin"])), rgb(s["hair"][1]), rgb(torso), rgb(sleeve, 0)))
        _, fam = families.family_of(key)
        if families.portrait_face(key):                 # a relative: the family's skin, hair and eyes; their own clothes
            c = out[key]["colours"]
            out[key].update(face=families.portrait_face(key), colours=(rgb(fam.skin_key), rgb(fam.hair_tone)) + c[2:])
    return out


def prompt(p, outfit=None):
    o = outfit or p["outfit"]
    return f"pixel, bust portrait of {p['who']}, {p['face']}, " + (o if o.startswith("medieval") else "medieval " + o)


def pipe_for(kind):
    import torch
    from diffusers import StableDiffusionXLImg2ImgPipeline, StableDiffusionXLInpaintPipeline
    cls = StableDiffusionXLInpaintPipeline if kind == "inpaint" else StableDiffusionXLImg2ImgPipeline
    if DEVICE == "cpu":
        torch.set_num_threads(int(os.environ.get("PORTRAIT_THREADS", max(1, (os.cpu_count() or 2) // 2))))
    pipe = cls.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", use_safetensors=True,
                               torch_dtype=torch.float32 if DEVICE == "cpu" else torch.float16)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    if DEVICE == "cpu":
        pipe.to("cpu")
    elif os.environ.get("PORTRAIT_RESIDENT"):           # the whole model on the card: about 1 GB of main memory
        pipe.to("cuda")
        pipe.enable_vae_tiling()
    else:
        pipe.enable_model_cpu_offload()
        pipe.enable_vae_tiling()
    pipe.enable_attention_slicing()
    pipe.set_progress_bar_config(disable=True)
    return pipe, torch


def base(out, seeds, keys):
    out.mkdir(parents=True, exist_ok=True)
    ps = people()
    keys = keys or list(ps)
    pipe, torch = pipe_for("img2img")
    for k in keys:
        p = ps[k]
        pf.COLOURS[k] = p["colours"]
        guide = pf.colour_guide(k)
        save_png(guide, out / f"_guide_{k}.png")
        for sd in seeds:
            if (out / f"{k}_{sd}.png").exists():         # painted before a pause: keep it
                continue
            t0 = time.time()
            im = pipe(prompt=prompt(p) + ", " + TAIL, negative_prompt=NEG, image=guide, strength=0.93,
                      num_inference_steps=30, guidance_scale=7.0, generator=torch.Generator(DEVICE).manual_seed(sd)).images[0]
            if p["left"]:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            save_png(im, out / f"{k}_{sd}.png")
            print(f"{k} seed {sd}: {time.time() - t0:.0f} s", flush=True)


def refine(out, strength, jobs):
    out.mkdir(parents=True, exist_ok=True)
    ps = people()
    pipe, torch = pipe_for("img2img")
    for job in jobs:
        k, raw = job.split(":", 1)
        if (out / f"{k}.png").exists():
            continue
        p = ps[k]
        im = Image.open(raw).convert("RGB")
        if p["left"]:                                   # refine in the model's own turn, mirror back after
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        t0 = time.time()
        words = (prompt(p) + ", large defined eyes with dark upper lashes and a bright highlight, thin dark eyebrows, "
                 "crisp dark line art, bold clean outlines, sharp cloth folds, " + TAIL)
        im = pipe(prompt=words, negative_prompt=NEG, image=im, strength=strength, num_inference_steps=30,
                  guidance_scale=7.0, generator=torch.Generator(DEVICE).manual_seed(1)).images[0]
        if p["left"]:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        save_png(im, out / f"{k}.png")
        print(f"{k} refined: {time.time() - t0:.0f} s", flush=True)


def body_block(src, chin, cloth, grow=0.035):
    """The start picture and mask for repainting clothes: the figure's own silhouette below the chin is blocked in the
    new cloth colour, keeping its light and shade, and the mask is that silhouette grown a little, so the clothes can
    change shape (a pauldron, a hood) while the background stays background and nothing above the chin moves."""
    import numpy as np
    from scipy import ndimage
    im = src.convert("RGBA")
    a = np.asarray(im)
    bg = (104, 96, 118)
    flat = Image.new("RGBA", im.size, bg + (255,))
    flat.alpha_composite(im)
    start = flat.convert("RGB").resize((W, H), Image.NEAREST)
    s = np.asarray(start).astype(float)
    if (a[..., 3] < 255).any():                        # a finished portrait: transparency is the background
        fig = np.asarray(Image.fromarray(a[..., 3]).resize((W, H), Image.NEAREST)) > 0
    else:                                              # a painted candidate: the border colour is the background
        edge = np.concatenate([s[:8].reshape(-1, 3), s[:, :8].reshape(-1, 3), s[:, -8:].reshape(-1, 3)])
        fig = np.linalg.norm(s - np.median(edge, 0), axis=2) > 40
        fig = ndimage.binary_opening(fig, iterations=3)
    below = np.arange(H)[:, None] >= chin
    body = fig & below
    grown = ndimage.binary_dilation(body, iterations=int(grow * W)) & below
    lum = s @ np.array([0.299, 0.587, 0.114])
    ref = np.median(lum[body]) if body.any() else 128
    shade = np.clip(lum / max(ref, 1), 0.55, 1.35)[..., None]
    blocked = np.where(body[..., None], np.clip(np.array(cloth, float) * shade, 0, 255), s)
    return Image.fromarray(blocked.astype(np.uint8)), Image.fromarray((grown * 255).astype(np.uint8), "L")


def variant(out, seeds, jobs):
    """key:look:portrait - the portrait scaled to 1152x960, the clothes below the chin blocked in the look's colours and
    repainted; above the chin nothing changes"""
    out.mkdir(parents=True, exist_ok=True)
    ps = people()
    pipe, torch = pipe_for("inpaint")
    chin = int(H * (pf.HEAD_TOP + pf.HEAD_H) + 0.02 * H)
    for job in jobs:
        k, look, src = job.split(":", 2)
        words = OWN[k][0] if look == "own" else LOOKS[look]
        cloth = OWN[k][1] if look == "own" else LOOK_CLOTH.get(look, ps[k]["colours"][2] if k in ps else (90, 80, 70))
        start, mask = body_block(Image.open(src), chin, cloth)
        who = prompt(ps[k], words) if k in ps else f"pixel, bust portrait of a person in {words}"
        for sd in seeds:
            if (out / f"{k}__{look}_{sd}.png").exists():
                continue
            t0 = time.time()
            if os.environ.get("PORTRAIT_DRY"):          # check the block and mask without the model
                save_png(start, out / f"_dry_{k}__{look}_start.png")
                save_png(mask.convert("RGB"), out / f"_dry_{k}__{look}_mask.png")
                break
            res = pipe(prompt=who + ", " + TAIL, negative_prompt=NEG, image=start, mask_image=mask, strength=0.92,
                       width=W, height=H, num_inference_steps=30, guidance_scale=7.0, generator=torch.Generator(DEVICE).manual_seed(sd)).images[0]
            res = Image.composite(res, start, mask)     # above the chin: the original pixels, exactly
            save_png(res, out / f"{k}__{look}_{sd}.png")
            print(f"{k} as {look}, seed {sd}: {time.time() - t0:.0f} s", flush=True)


def main():
    cmd = sys.argv[1]
    if cmd == "list":
        for k, p in people().items():
            print(f"{k:18} {p['cls']:12} {'left ' if p['left'] else 'right'} {p['colours']}\n    {prompt(p)}")
        return
    out = Path(sys.argv[2])
    if cmd == "base":
        base(out, [int(s) for s in sys.argv[3].split(",")], sys.argv[4].split(",") if len(sys.argv) > 4 else [])
    elif cmd == "refine":
        refine(out, float(sys.argv[3]), sys.argv[4:])
    elif cmd == "variant":
        variant(out, [int(s) for s in sys.argv[3].split(",")], sys.argv[4:])


if __name__ == "__main__":
    main()
