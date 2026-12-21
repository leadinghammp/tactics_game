#!/usr/bin/env node
// bake_fx.mjs - render the pixelfx effects the battle sprites use into small PNG frames (fx_baked/), in master-palette ramps.
//
//   node bake_fx.mjs <path to a pixelfx checkout> [out dir]
//
// pixelfx: https://github.com/patch-gg/pixelfx, MIT, copyright Patch and Hugo Duprez (licence copied beside the frames).
// The effect's colour buffer is kept.  Its additive glow cannot be drawn with on/off transparency; where an effect needs it to
// read (a beam of light), the brightest part of the glow becomes solid pixels ("glow", the weakest brightness kept).
import { copyFileSync, mkdirSync, writeFileSync } from "node:fs";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
if (!process.argv[2]) {
  console.error("usage: node bake_fx.mjs <pixelfx folder> [out dir]");
  process.exit(1);
}
const lib = resolve(process.argv[2]);
const out = resolve(process.argv[3] ?? join(here, "fx_baked"));
const load = (p) => import(pathToFileURL(join(lib, p)).href);
const { createFrame, clearFrame, createFx } = await load("src/core/fx.js");
const { encodePNG } = await load("tools/lib/png.mjs");

const WHITE = ["#403A4C", "#7C757D", "#9A9395", "#B8B1AE", "#D6CEC6", "#F4ECDF", "#FFF0E1", "#FFF6DF"];
const GOLD = ["#42183D", "#7F292D", "#A63845", "#CF5F4B", "#DB8F56", "#E7BE5E", "#FFF6DF", "#FFF6DF"];
const ICE = ["#221C33", "#1E3381", "#1B4DBC", "#2C6BC2", "#3E86C8", "#9FD6CC", "#E4FFEC", "#FFF6DF"];
const WOOD = ["#221C33", "#42183D", "#571B2C", "#7F292D", "#864130", "#8A5A34", "#9F7950", "#E7BE5E"];
const LEAF = ["#1F4148", "#24625F", "#4E9E78", "#78C97E"];

// name, effect, options, the moments (seconds) taken as frames
const WANT = [
  ["hit", "impacts/hit-spark", { palette: WHITE, height: 20, seed: 4 }, [0.03, 0.12]],
  ["crit", "impacts/crit-hit", { palette: GOLD, height: 26, seed: 3 }, [0.07, 0.2]],
  ["smite", "holy/smite", { palette: GOLD, seed: 9 }, [0.6, 0.73, 0.93, 1.3], { glow: 96 }],
  ["thorns", "nature/thorns", { palette: WOOD, glow: LEAF, count: 3, seed: 8 }, [0.33, 0.63, 1.13, 1.93]],
  ["icicles", "ice/icicle-fall", { palette: ICE, seed: 4 }, [0.74, 0.82, 0.9, 1.2], { skipTop: 28 }],   // no ceiling ledge
];

mkdirSync(out, { recursive: true });
const index = {};
for (const [name, id, opts, times, keep = {}] of WANT) {
  const mod = await load(`src/fx/${id}.js`);
  const [w, h] = mod.meta.size, [ox, oy] = mod.meta.origin;
  const fx = createFx(mod, { ...opts, x: ox, y: oy });
  const frame = createFrame(w, h);
  let t = 0;
  times.forEach((at, i) => {
    while (t < at - 1e-9) {
      const dt = Math.min(1 / 60, at - t);
      fx.update(dt);
      t += dt;
    }
    clearFrame(frame);
    fx.draw(frame);
    const rgba = new Uint8Array(w * h * 4);
    for (let p = 0; p < w * h; p++) {
      const c = frame.color[p];
      if (p < w * (keep.skipTop ?? 0)) continue;
      const l = frame.light[p], bright = 0.3 * (l & 255) + 0.59 * ((l >>> 8) & 255) + 0.11 * ((l >>> 16) & 255);
      if (c >>> 24 >= 128) rgba.set([c & 255, (c >>> 8) & 255, (c >>> 16) & 255, 255], p * 4);
      else if (keep.glow && bright >= keep.glow) rgba.set([l & 255, (l >>> 8) & 255, (l >>> 16) & 255, 255], p * 4);
    }
    writeFileSync(join(out, `${name}_${i}.png`), encodePNG(w, h, rgba));
  });
  index[name] = { effect: id, frames: times.length, size: [w, h], origin: [ox, oy], height: opts.height ?? 0, times };
}
writeFileSync(join(out, "index.json"), JSON.stringify(index, null, 1) + "\n");
copyFileSync(join(lib, "LICENSE"), join(out, "LICENSE.pixelfx"));
console.log(`baked ${Object.keys(index).length} effects -> ${out}`);
