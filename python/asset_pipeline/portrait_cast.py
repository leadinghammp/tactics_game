#!/usr/bin/env python3
"""portrait_cast.py - generate portrait candidates for a cast of original characters (tests that the recipe extends).

    python portrait_cast.py <out_dir> <seed,seed,...> [key,key,...]
Writes <key>_<seed>.png (1152x960). The wording is the approved first-batch structure (traits first, framing after), with the
line-art / defined-eyes phrases added before the framing so CLIP's 77-token limit does not cut them."""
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
from diffusers import StableDiffusionXLPipeline

TAIL = ("defined eyes, crisp dark line art, three-quarter view facing right, shoulders and chest visible, "
        "16-bit tactics RPG character portrait, flat colours, soft cel shading, plain dark purple background")
CAST = {
    # medieval first: knights, mail, plate, hooded cloaks, sorcery. Light Victorian / steampunk touches only as small details.
    "ilsa": ("Ilsa Verrane, duelist", "pixel, bust portrait of a young woman duelist, tan skin, teal hair in a high ponytail with long side bangs, amber eyes, "
                                      "calm confident half-smile, medieval saffron yellow short cape with a silver pauldron over a navy padded gambeson"),
    # female
    "f_maren": ("Maren Holt, ranger", "pixel, bust portrait of a young woman ranger, fair freckled skin, short auburn bob haircut, green eyes, "
                                       "confident smirk, medieval forest green hooded cloak over a mail collar, leather strap, brass clasp"),
    "f_soraya": ("Soraya Vell, mage", "pixel, bust portrait of a young woman sorceress, dark brown skin, long white braided hair, glowing violet eyes, "
                                       "serene expression, medieval deep purple sorcerer robe with glowing gold runes, high collar, star pendant"),
    "f_brisa": ("Brisa Quill, knight", "pixel, bust portrait of a young woman knight, fair skin, short copper hair, grey eyes, "
                                        "determined look, medieval steel breastplate over mail with a crimson tabard and pauldrons"),
    "f_tamsin": ("Tamsin Reeve, cleric", "pixel, bust portrait of a young woman cleric, olive skin, black hair in a long braid, brown eyes, "
                                         "gentle smile, medieval cream hooded robe over mail sleeves, sky blue cape, silver holy symbol"),
    # male
    "m_corin": ("Corin Ashvale, swordsman", "pixel, bust portrait of a young man swordsman, tan skin, short black hair, grey eyes, a small scar on the cheek, "
                                            "stern look, medieval dark mail hauberk with steel pauldrons and a crimson scarf"),
    "m_halden": ("Halden Voss, veteran general", "pixel, bust portrait of an older man general, weathered skin, grey beard, receding silver hair, hazel eyes, "
                                                 "grim expression, medieval mail and brown gambeson under a fur collared cloak, brass gear brooch"),
    "m_pip": ("Pip Marrow, archer", "pixel, bust portrait of a teenage boy archer, freckled fair skin, tousled blond hair, blue eyes, "
                                    "cheeky grin, medieval green hooded tunic with leather straps and a quiver"),
    "m_idris": ("Idris Kade, scholar monk", "pixel, three-quarter profile bust portrait of a young man battle cleric, face turned to the side, dark skin, shaved head, amber eyes, "
                                            "calm smile, medieval grey mail hauberk under a dark teal surcoat with a hood, steel pauldrons, wooden prayer beads"),
    # second cast
    "f_nerys": ("Nerys Dune, desert scout", "pixel, bust portrait of a young woman scout, olive skin, long dark red hair in a side braid, turquoise eyes, "
                                            "sly smile, medieval sand coloured hood and cloak over a mail shirt, bronze pauldron"),
    "f_ysolde": ("Ysolde Frost, ice archer", "pixel, bust portrait of a young woman archer, very pale skin, short silver blonde hair, ice blue eyes, "
                                             "cool calm look, medieval white fur trimmed hood over light blue plate and mail armour"),
    "f_kaida": ("Kaida Rowe, pirate captain", "pixel, bust portrait of a woman corsair captain, deep tan skin, black hair under a red bandana, one gold hoop earring, brown eyes, "
                                              "bold grin, medieval red surcoat over a mail shirt with steel shoulder plates"),
    "f_wilhelmina": ("Mother Wilhelmina, old healer", "pixel, bust portrait of an elderly woman herbalist sorceress, light brown skin, white linen wimple and hood, deep wrinkles, hazel eyes, "
                                                      "kind smile, medieval green wool hooded mantle, dried herbs pinned, wooden prayer beads, small amulet"),
    "m_darius": ("Darius Okoro, heavy knight", "pixel, bust portrait of a man heavy knight, dark brown skin, short curly black hair, strong jaw, brown eyes, "
                                               "resolute look, medieval steel plate armour with full plate arms and gauntlets, royal blue cloak"),
    "m_leif": ("Leif Aldren, young prince", "pixel, bust portrait of a young prince, fair skin, wavy chestnut hair with a thin gold circlet, green eyes, "
                                            "earnest expression, medieval royal blue velvet surcoat with gold lion crest and embroidery, gold buttons, mail sleeves, leather belt, fur trimmed collar"),
    "m_tobias": ("Tobias Finch, thief", "pixel, bust portrait of a young man thief, freckled tan skin, messy ginger hair, hazel eyes, lopsided grin, "
                                         "medieval dark hood and leather jerkin with straps, small dagger hilt at the shoulder"),
    "m_ragnar": ("Ragnar Stormhold, berserker", "pixel, bust portrait of a man berserker, pale skin, braided red blond beard, blue eyes, a scar over one eye, "
                                                 "fierce stare, medieval fur pelt cloak over a studded leather jerkin with sleeves, studded leather bracers on the forearms, bone necklace"),
    # 18th (2026-11-18): the missing war-sorcerer, so the cast has nine of each
    "m_varek": ("Varek Thorne, battle sorcerer", "pixel, three-quarter profile bust portrait of a man battle sorcerer, face turned to the side, tan skin, short messy brown hair, short beard, brown eyes, "
                                              "grim look, medieval steel breastplate, long mail sleeves and leather vambraces down the arms, steel pauldrons, blue rune amulet"),
}
NEG = "3d render, realistic, photo, blurry, smooth gradient, noisy, text, watermark, extra limbs, deformed, two people, hands, weapon, pointed ears, glasses, spectacles, feather, modern clothing, t-shirt, suit, necktie, zipper, hoodie, sunglasses"


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in sys.argv[2].split(",")]
    keys = sys.argv[3].split(",") if len(sys.argv) > 3 else list(CAST)
    pipe = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload(); pipe.enable_vae_tiling(); pipe.enable_attention_slicing()
    try:
        pipe.upcast_vae()
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    for k in keys:
        _, head = CAST[k]
        for s in seeds:
            t0 = time.time()
            g = torch.Generator("cuda").manual_seed(s)
            im = pipe(prompt=head + ", " + TAIL, negative_prompt=NEG, width=1152, height=960, num_inference_steps=28,
                      guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=g).images[0]
            save_png(im, out / f"{k}_{s}.png")
            print(f"{k} seed {s}: {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
