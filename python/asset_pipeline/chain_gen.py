#!/usr/bin/env python3
"""chain_gen.py - frame 1 is a careful translation of the rig into pixel art; every later frame grows out of the previous one.

    python chain_gen.py first <char> <out_dir> <seeds>            # candidates for frame 1 (rig guide -> two-stage pixel translation)
    python chain_gen.py chain <char> <out_dir> <seed> [strength]  # frames 2..N, each from the previous frame nudged to the next pose

A frame i+1 starts from frame i's own painted parts moved to pose i+1 (rigid 2D puppet from frame i, no stored base view), pasted on the
background and sent through a light img2img pass (0.30-0.50, stronger for big turns) that repairs ragged joints and redraws what a turn
reveals. The palette is frozen from frame 1 so colours cannot drift.
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)
import math
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle_rig as br                      # noqa: E402
import battle3d as b3                        # noqa: E402
import battle_weapons as bw                  # noqa: E402
import battle_styles3d as s3                 # noqa: E402
import puppet3d as p3                        # noqa: E402
import portrait_finish as pf                 # noqa: E402

G = 128
BG = (104, 96, 118)
HOLD = 62.0


def pipe_load():
    import torch
    from diffusers import StableDiffusionXLImg2ImgPipeline
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights("nerijs/pixel-art-xl", weight_name="pixel-art-xl.safetensors")
    pipe.fuse_lora(lora_scale=1.0)
    pipe.enable_model_cpu_offload()
    pipe.enable_vae_tiling()
    try:
        pipe.upcast_vae()
    except Exception:
        pass
    pipe.set_progress_bar_config(disable=True)
    return pipe


def prompt_for(ch, yaw):
    txt = b3.VIEW_TEXT.get(min(b3.VIEWS, key=lambda v: abs(p3.norm(yaw - v))), b3.VIEW_TEXT[0])
    return bw.PROMPTS[ch].replace("side view facing right", txt)


def cells_of(img):
    a = np.asarray(img.convert("RGB")).astype(float)
    return a.reshape(G, 8, G, 8, 3)[:, 2:6, :, 2:6, :].mean(axis=(1, 3))


def background_mask(cells, tol=46):
    border = np.concatenate([cells[0], cells[-1], cells[:, 0], cells[:, -1]])
    c0 = np.median(border, axis=0)
    close = np.sqrt(((cells - c0) ** 2).sum(2)) < tol
    lab, n = ndi.label(close)
    edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    edge.discard(0)
    m = np.isin(lab, list(edge))
    rows = np.arange(G)[:, None] * np.ones((1, G), int)
    shadow = (np.sqrt(((cells - c0) ** 2).sum(2)) < 85) & (rows >= 108)           # the model's own ground shadow
    return m | shadow


def snap(cells, palette):
    d = ((cells[:, :, None, :] - palette[None, None, :, :].astype(float)) ** 2).sum(3)
    return palette[np.argmin(d, axis=2)]


def match_stats(cells, bgm, ref):
    """Keep brightness from drifting: one gentle gain on the whole figure toward frame 1's mean luminance (hue untouched)."""
    fg = ~bgm
    if fg.sum() < 50:
        return cells
    w = np.array([0.299, 0.587, 0.114])
    lum, ref_lum = float(cells[fg].mean(0) @ w), float(ref[0] @ w)
    gain = float(np.clip(ref_lum / max(lum, 1.0), 0.97, 1.10))
    out = cells.copy()
    out[fg] = np.clip(cells[fg] * gain, 0, 255)
    return out


def finish_fixed(img, palette, ref=None, prev=None):
    cells = cells_of(img)
    bgm = background_mask(cells)
    if ref is not None:
        cells = match_stats(cells, bgm, ref)
    rgb = snap(cells, palette)
    if prev is not None:                                   # temporal coherence: keep last frame's colour unless the new pass clearly differs
        pm = prev[..., 3] > 0
        near = np.sqrt(((cells - prev[..., :3].astype(float)) ** 2).sum(2)) < HOLD
        rgb = np.where((pm & near)[..., None], prev[..., :3], rgb)
    al = ~bgm
    lab, n = ndi.label(al, np.ones((3, 3)))                       # keep the biggest piece plus pieces of 12+ pixels
    sz = np.bincount(lab.ravel())
    keep = np.zeros(n + 1, bool)
    keep[1:] = sz[1:] >= 12
    al = keep[lab]
    p = np.pad(al, 1)
    nb = sum(p[1 + dy:1 + dy + G, 1 + dx:1 + dx + G].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
    al &= nb > 0
    return np.dstack([rgb.astype(np.uint8), al.astype(np.uint8) * 255])


def upscale_on_bg(rgba):
    big = np.kron(rgba[..., :3], np.ones((8, 8, 1), np.uint8))
    a = np.kron(rgba[..., 3] > 0, np.ones((8, 8), bool))
    out = np.zeros_like(big)
    out[:] = BG
    out[a] = big[a]
    return Image.fromarray(out)


def lerp_pose(a, b, f):
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        if k == "yaw":
            out[k] = p3.norm(va + p3.norm(vb - va) * f)
        elif isinstance(va, (int, float)) and not isinstance(va, bool):
            out[k] = va + (vb - va) * f
        elif isinstance(va, tuple) and all(isinstance(x, (int, float)) for x in va):
            out[k] = tuple(x + (y - x) * f for x, y in zip(va, vb))
        else:
            out[k] = va if f < 0.5 else vb
    return out


def step_size(a, b):
    m = 0.0
    for k in ("yaw", "twist", "hturn", "lean", "head", "blade"):
        d = abs(p3.norm(b.get(k, 0) - a.get(k, 0)))
        m = max(m, d)
    for k in ("sw", "sh", "ln", "lf"):
        for x, y in zip(a[k], b[k]):
            m = max(m, abs(y - x))
    m = max(m, max(abs(b["root"][0] - a["root"][0]), abs(b["root"][1] - a["root"][1])) * (ANG_LIM / ROOT_LIM))
    return m


ANG_LIM, ROOT_LIM = 14.0, 2.5


def key_indices(ch):
    """For every refined frame, the index of the nearest authored key pose (the effects are written against the key poses)."""
    poses, ms = s3.sequence(ch)
    poses = poses + [poses[0]]
    keys = []
    for i in range(len(poses) - 1):
        n = max(1, int(math.ceil(step_size(poses[i], poses[i + 1]) / ANG_LIM)))
        for j in range(n):
            keys.append(i if j < n / 2 else i + 1)
    keys.append(len(poses) - 1)
    return keys


def poses_of(ch, dense=True):
    """The authored key poses, refined so that no joint turns more than ANG_LIM degrees (or the body moves more than ROOT_LIM cells) between
    neighbouring frames: every frame is a small step from the one before. The last pose repeats the first."""
    poses, ms = s3.sequence(ch)
    poses = poses + [poses[0]]
    ms = ms + [ms[0] + 40]
    if not dense:
        return poses, ms
    out, outms = [], []
    for i in range(len(poses) - 1):
        n = max(1, int(math.ceil(step_size(poses[i], poses[i + 1]) / ANG_LIM)))
        for j in range(n):
            out.append(poses[i] if j == 0 else lerp_pose(poses[i], poses[i + 1], j / n))
            outms.append(max(30, int(ms[i] / n)))
    out.append(poses[-1])
    outms.append(ms[-1])
    return out, outms


def run_first():
    import torch
    ch, out, seeds = sys.argv[2], Path(sys.argv[3]), [int(s) for s in sys.argv[4].split(",")]
    out.mkdir(parents=True, exist_ok=True)
    look = bw.LOOKS[ch]
    poses, _ = poses_of(ch)
    pose = poses[0]
    guide = b3.render(look, pose)
    save_png(guide, out / "_guide_frame1.png")
    gl = b3.render(look, pose, mode="labels") > 0
    pipe = pipe_load()
    for sd in seeds:
        t0 = time.time()
        g = torch.Generator("cuda").manual_seed(sd)
        im = pipe(prompt=prompt_for(ch, pose["yaw"]), negative_prompt=bw.NEG, image=guide, strength=0.66, num_inference_steps=26,
                  guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=g).images[0]
        im = pipe(prompt=prompt_for(ch, pose["yaw"]), negative_prompt=bw.NEG, image=im, strength=0.30, num_inference_steps=20,
                  guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=torch.Generator("cuda").manual_seed(sd)).images[0]
        save_png(im, out / f"f1_{sd}.png")
        import battle_base as bb
        rgba = bb.finish128(out / f"f1_{sd}.png", colours=20)
        np.save(out / f"f1_{sd}_128.npy", rgba)
        al = rgba[..., 3] > 0
        iou = (al & gl).sum() / max(1, (al | gl).sum())
        bgc = np.where(al[..., None], rgba[..., :3], np.array((62, 54, 80))).astype(np.uint8)
        save_png(Image.fromarray(bgc).resize((384, 384), Image.NEAREST), out / f"f1_{sd}_8x.png")
        print(f"{ch} frame1 seed {sd}: iou {iou:.3f} {time.time() - t0:.0f}s", flush=True)


def warp(look, prev_rgba, prev_pose, next_pose, only=None):
    """Frame i's own parts moved to pose i+1 (no mirror: the chain stays in one orientation)."""
    view = p3.View(look, prev_pose, prev_rgba)
    out = np.zeros((G, G, 4), np.uint8)
    g1 = p3.geo(look, next_pose, 1)
    _, its = b3.items(look, next_pose, 1)
    seen, order = set(), []
    for _, part, *_ in its:
        if part not in seen:
            seen.add(part)
            order.append(part)
    yy, xx = np.mgrid[0:G, 0:G].astype(float)
    for name in order:
        if only and name not in only:
            continue
        fp, col = view.parts[name]
        if not fp.any() or col is None:
            continue
        ax0, ay0, t0, L0 = view.geo0[name]
        ax1, ay1, t1, L1 = g1[name]
        k = 1.0
        if L0 > 3 and name not in ("torso", "head", "cape") and not name.endswith("_foot"):
            k = max(0.8, min(1.3, L1 / L0))
        if name.endswith("_foot"):
            t0 = t1 = 0.0
        u0 = (math.cos(math.radians(t0)), math.sin(math.radians(t0)))
        u1 = (math.cos(math.radians(t1)), math.sin(math.radians(t1)))
        dx, dy = xx + 0.5 - ax1 * 2, yy + 0.5 - ay1 * 2
        p = (dx * u1[0] + dy * u1[1]) / k
        q = -dx * u1[1] + dy * u1[0]
        sx = ax0 * 2 + p * u0[0] - q * u0[1] - 0.5
        sy = ay0 * 2 + p * u0[1] + q * u0[0] - 0.5
        ix, iy = np.rint(sx).astype(int), np.rint(sy).astype(int)
        ok = (ix >= 0) & (ix < G) & (iy >= 0) & (iy < G)
        ixc, iyc = np.clip(ix, 0, G - 1), np.clip(iy, 0, G - 1)
        m = ok & fp[iyc, ixc]
        out[m, :3] = col[iyc, ixc][m]
        out[m, 3] = 255
    return out


def place_weapon(look, frame1, poses, i, fr, pal):
    """Paste frame 1's own weapon, moved to where the REPAINTED hand is (not the rig's guess), with a dark outline so it never melts into the body."""
    wb = warp(look, frame1, poses[0], poses[i], only=("blade",))
    J = b3.sh3(look, poses[i], 1)
    hx, hy = J["sw_hand"][0] * 2, J["sw_hand"][1] * 2
    skin_set = [c for c in pal if np.sqrt(((c.astype(float) - np.array(look.skin, float)) ** 2).sum()) < 75]
    dx = dy = 0
    if skin_set:
        sk = np.zeros((G, G), bool)
        for c in skin_set:
            sk |= (fr[..., :3] == c).all(2)
        sk &= fr[..., 3] > 0
        yy, xx = np.mgrid[0:G, 0:G]
        near = sk & (np.hypot(xx + 0.5 - hx, yy + 0.5 - hy) <= 7)
        if near.sum() >= 3:
            cx, cy = xx[near].mean() + 0.5, yy[near].mean() + 0.5
            dx, dy = int(round(max(-6, min(6, cx - hx)))), int(round(max(-6, min(6, cy - hy))))
    if dx or dy:
        wb = np.roll(wb, (dy, dx), axis=(0, 1))
    m = wb[..., 3] > 0
    fr = fr.copy()
    fr[m] = wb[m]
    shown = fr.copy()
    dark = pal[np.argmin(pal.astype(float) @ np.array([.299, .587, .114]))]
    ring = ndi.binary_dilation(m, np.ones((3, 3), bool)) & ~m
    shown[ring, :3] = dark
    shown[ring, 3] = 255
    return fr, shown


def run_chain():
    import torch
    ch, out, seed = sys.argv[2], Path(sys.argv[3]), int(sys.argv[4])
    base_strength = float(sys.argv[5]) if len(sys.argv) > 5 else 0.28
    look = bw.LOOKS[ch]
    poses, ms = poses_of(ch)
    frame1 = np.load(out / f"f1_{seed}_128.npy")
    pal = np.unique(frame1[..., :3][frame1[..., 3] > 0].reshape(-1, 3), axis=0)
    frames = [frame1]
    f1fg = frame1[..., 3] > 0
    ref = (frame1[..., :3][f1fg].astype(float).mean(0), frame1[..., :3][f1fg].astype(float).std(0))
    pipe = pipe_load()
    for i in range(1, len(poses) - 1):                     # the last pose repeats frame 1
        t0 = time.time()
        dyaw = abs(p3.norm(poses[i].get("yaw", 0) - poses[i - 1].get("yaw", 0))) + abs(poses[i].get("twist", 0) - poses[i - 1].get("twist", 0)) * 0.5
        strength = base_strength + (0.08 if dyaw > 20 else 0.0)
        w = warp(look, frames[-1], poses[i - 1], poses[i])
        init = upscale_on_bg(w)
        save_png(init, out / f"_init_{i + 1:02d}.png")
        im = pipe(prompt=prompt_for(ch, poses[i].get("yaw", 0)), negative_prompt=bw.NEG, image=init, strength=strength, num_inference_steps=24,
                  guidance_scale=7.0, callback_on_step_end=_rc.gpu_step_throttle, generator=torch.Generator("cuda").manual_seed(seed)).images[0]
        save_png(im, out / f"f{i + 1:02d}.png")
        fr = finish_fixed(im, pal, ref, frames[-1])
        fr, shown = place_weapon(look, frame1, poses, i, fr, pal)
        frames.append(fr)                                   # the chain carries the clean frame, never the outline
        np.save(out / f"s{i + 1:02d}_128.npy", shown)
        np.save(out / f"f{i + 1:02d}_128.npy", fr)
        print(f"frame {i + 1}: strength {strength:.2f} {time.time() - t0:.0f}s", flush=True)


class Shim:
    """Stands in for Puppet3D when the effects code asks which view a pose uses (the chain never mirrors)."""
    def __init__(self, look):
        self.look = look

    def pick(self, pose):
        return 0, False


def run_build():
    import battle_puppet as bp
    import puppet_build as pb
    ch, out, seed, prefix = sys.argv[2], Path(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    look = bw.LOOKS[ch]
    poses, ms = poses_of(ch)
    n = len(poses) - 1
    def art(i):
        if i == 0:
            return np.load(out / f"f1_{seed}_128.npy")
        s = out / f"s{i + 1:02d}_128.npy"
        return np.load(s if s.exists() else out / f"f{i + 1:02d}_128.npy")
    arts = [art(i) for i in range(n)]
    arts.append(arts[0])
    pal = np.unique(arts[0][..., :3][arts[0][..., 3] > 0].reshape(-1, 3), axis=0)
    # one standard figure height (same rule as the puppet template): measure frame 1 without the weapon part
    rows = np.nonzero((arts[0][..., 3] > 0).any(1))[0]
    scale = max(0.85, min(1.15, p3.TARGET_H / float(rows.max() - rows.min() + 1)))
    frames = []
    for a, pose in zip(arts, poses):
        hi = p3.scale_about(a, scale)
        o = bp.to_cell(hi, pal)
        p3.tidy(o)
        frames.append(o)
    s3.effects(ch, Shim(look), poses, frames, bw.TIP[ch], keys=key_indices(ch))
    pb.save(frames, prefix, ms)
    print(ch, len(frames), "frames, palette", len(pal), "isolated pixels", pb.checks(frames))


if __name__ == "__main__":
    {"first": run_first, "chain": run_chain, "build": run_build}[sys.argv[1]]()
