// @ts-check
// Prototype: Ilsa (saffron duelist) on pixelcore's biped, driven by OUR battle motion (motion.js from
// asset_pipeline/pc_export.py), with Ilsa's own details hung on it: ponytail and cape that trail the motion, saffron
// pauldron, hem and hilt, segmented arms (white sleeve, steel bracer, leather glove) and steel greaves.
// URL: ?row=normal|crit|dodge|idle|hurt  ?n=<cells> (default 9; 0 = every frame)  ?ramps=exact|smooth  ?detail=0|1
// The root sits on each cell's mark (the body's travel taken out), so frames compare one to one.
import { createApp, setFrame, withUrlEnv, bakeScene, Z, rampFrom, buildPalette, registerPalette,
  createBiped, sheetEnv, actorBoxFrom, actorBoxes } from './engine/pixelcore.js';
import { MOTION } from './motion.js';
globalThis.PX_HIP = 0.6;                                     // realistic leg length (our pelvis sits at 52 % of the height)

const Q = new URLSearchParams(location.search);
const ROW = Q.get('row') || 'normal', SMOOTH = Q.get('ramps') === 'smooth', DETAIL = Q.get('detail') !== '0';
const SRC = MOTION.rows[ROW].frames;
const NQ = Number(Q.get('n') ?? 9), N = NQ > 0 ? Math.min(NQ, SRC.length) : SRC.length;
const PICK = Array.from({ length: N }, (_, i) => Math.round(i * (SRC.length - 1) / Math.max(1, N - 1)));
const CELL = 72;
const FRAME = { width: CELL * N, height: 120 };
setFrame(FRAME.width, FRAME.height);
const W = FRAME.width, H = FRAME.height, FLOOR = H - 12;
const KEY = /** @type {[number, number]} */ ([-0.55, -0.83]);

// Ilsa's colours from the tactics master palette (bt_paint.M), dark → light. exact = the 4 master steps only;
// smooth = pixelcore fills 5 steps between them (colours outside the master palette).
const R4 = (a) => (SMOOTH ? rampFrom(a, 5) : a);
const SKIN = R4([0x5e2337, 0x8a5a34, 0xa66a48, 0xbd8f68]);
const HAIR = R4([0x33826d, 0x52b6a2, 0x9fd6cc, 0x9fd6cc]);   // the light end of h_teal: the hair sits above the tunic in value
const TOP = R4([0x1f4148, 0x24625f, 0x33826d, 0x52b6a2]);
const LEGS = R4([0x221c33, 0x1e3381, 0x1b4dbc, 0x3e86c8]);
const SAFF = R4([0x864130, 0xdb8f56, 0xe7be5e, 0xfff6df]);
const STEEL = R4([0x353743, 0x626c7e, 0x97b1ad, 0xe4ffec]);
const LEATH = R4([0x42183d, 0x8a5a34, 0x9f7950, 0xdb8f56]);
const WHITE = R4([0x5e5764, 0x9a9395, 0xd6cec6, 0xf4ecdf]);
const PAPER = rampFrom([0x241f30, 0x3e3650, 0x5a5070, 0x786e90], 8);
registerPalette('ilsa', buildPalette({ ramps: [SKIN, HAIR, TOP, LEGS, SAFF, STEEL, LEATH, WHITE, PAPER] }));
const ENV = withUrlEnv({ palette: 'ilsa', ...sheetEnv({ key: KEY }) });

/** the body's speed (px per frame) around frame i, for what trails it */
const vel = (i) => {
  const a = SRC[Math.max(0, i - 1)].pelvis, b = SRC[Math.min(SRC.length - 1, i + 1)].pelvis;
  return [(b[0] - a[0]) / 2, (b[1] - a[1]) / 2];
};

/** a strand from (u, v): n links of length L, hanging at angle a0 (radians from straight down, + = backward),
 *  bending further back by `bend` per link; radii from r0 to r1 */
function strand(fig, u, v, n, L, a0, bend, r0, r1, id) {
  let a = a0;
  for (let k = 0; k < n; k++) {
    const u1 = u - Math.sin(a) * L, v1 = Math.max(0.5, v - Math.cos(a) * L);
    fig.capsule(u, v, u1, v1, r0 + (r1 - r0) * k / n, r0 + (r1 - r0) * (k + 1) / n, id);
    u = u1; v = v1; a += bend;
  }
}

/** a capsule along a limb from fraction f0 to f1 of the way a → b */
const seg = (fig, au, av, bu, bv, f0, f1, r, id) =>
  fig.capsule(au + (bu - au) * f0, av + (bv - av) * f0, au + (bu - au) * f1, av + (bv - av) * f1, r, r, id);

/** @param {any} fig @param {any} J @param {string} layer */
function add(fig, J, layer) {
  const f = fig.__frame, i = fig.__index;
  if (!f) return;
  const [vu, vv] = vel(i), speed = Math.min(1, Math.abs(vu) / 6);
  if (layer === 'back' && DETAIL) {
    // cape: a sheet from the shoulders (a filled outline, widening to the hem), swept back by the speed
    const sweep = 0.25 + 1.15 * speed + Math.max(0, J.bow) * 0.6, flap = 0.12 * Math.sin(i * 1.3);
    const n = 6, L = 4.6, us = [], vs = [], cu = [], cv = [];
    let u = J.neckU - 1, v = J.neckV - 1, a = sweep + flap;
    for (let k = 0; k <= n; k++) { cu.push(u); cv.push(v); u -= Math.sin(a) * L; v = Math.max(0.5, v - Math.cos(a) * L); a += 0.05 + 0.1 * speed; }
    for (let k = 0; k <= n; k++) { const w = 1.5 + 3.5 * k / n; us.push(cu[k] + w * Math.cos(sweep) * 0.6); vs.push(cv[k] - w * Math.sin(sweep) * 0.6 + (k === 0 ? 0 : 0)); }
    for (let k = n; k >= 0; k--) { const w = 1.5 + 3.5 * k / n; us.push(cu[k] - w * Math.cos(sweep)); vs.push(cv[k] + w * Math.sin(sweep)); }
    fig.poly(us, vs, us.length, fig.part.cape);
    // ponytail: from the back of the crown, trailing more than the cape (lighter)
    strand(fig, J.headU - J.headR * 0.7, J.headV + J.headR * 0.6, 5, 4.4, 0.55 + 1.0 * speed + 0.15 * Math.sin(i * 1.7 + 1), 0.18, 2.6, 1.2, fig.part.tail);
  }
  if (layer === 'body' && DETAIL) {
    // the tunic's saffron hem across the hips, and a steel greave on the far shin
    fig.capsule(J.hipU - 4, J.hipV - 3, J.hipU + 4, J.hipV - 3, 1, 1, fig.part.hem);
  }
  if (layer === 'front') {
    if (DETAIL) {
      const su = J.shU[0], sv = J.shV[0], eu = J.elU[0], ev = J.elV[0], hu = J.handU[0], hv = J.handV[0];
      seg(fig, su, sv, eu, ev, 0.0, 1.0, 1.6, fig.part.sleeve);                          // white sleeve
      seg(fig, eu, ev, hu, hv, 0.0, 0.55, 1.6, fig.part.bracer);                         // steel bracer
      seg(fig, eu, ev, hu, hv, 0.55, 1.0, 1.4, fig.part.glove);                          // leather glove
      fig.capsule(su - 1.5, sv + 0.5, su + 1.5, sv + 0.5, 2.4, 2.4, fig.part.pauldron);  // saffron pauldron
    }
    const a = (f.wpn ?? 38) * Math.PI / 180, hu = J.handU[0], hv = J.handV[0];
    const du = Math.cos(a), dv = -Math.sin(a), L = 27;
    fig.capsule(hu - du * 2, hv - dv * 2, hu + du * 1.5, hv + dv * 1.5, 1.2, 1.2, fig.part.hilt);
    fig.capsule(hu + du * 1.5 - dv * 2, hv + dv * 1.5 + du * 2, hu + du * 1.5 + dv * 2, hv + dv * 1.5 - du * 2, 0.6, 0.6, fig.part.hilt);  // cross-guard
    fig.capsule(hu + du * 2, hv + dv * 2, hu + du * L, hv + dv * L, 0.9, 0.5, fig.part.blade);
  }
}

const makeRig = () => createBiped({ H: 56, head: 0.2, build: 0.88, skin: SKIN, top: TOP, legs: LEGS, shoes: LEGS, hair: HAIR,
  hairLen: 0.04, outline: 0x221c33, belt: true, hem: 0.36, folds: 1, face: true, brow: 0x1f4148, light: KEY, z: Z.ACTOR,
  parts: { cape: { ramp: SAFF, layer: 'back' }, tail: { ramp: HAIR, layer: 'back' }, hem: { ramp: SAFF, layer: 'body' },
    sleeve: { ramp: WHITE, layer: 'front' }, bracer: { ramp: STEEL, layer: 'front' }, glove: { ramp: LEATH, layer: 'front' },
    pauldron: { ramp: SAFF, layer: 'front' }, hilt: { ramp: SAFF, layer: 'front' }, blade: { ramp: STEEL, layer: 'front', finish: 'metal', base: 2 } }, add });
const RIGS = PICK.map(makeRig);
const HIP0 = (56 - 56 * 0.2) * 0.6 + 0.5;                    // the biped's standing hip height with PX_HIP

/** our frame → the biped's pose (rest space relative to the pelvis, which becomes the root). Nothing goes below
 *  the floor: soles are clamped to v ≥ 0 and the hips never drop under a knee's height. */
function pose(R, f) {
  const p = R.pose, ru = f.pelvis[0], k = HIP0 / 29;
  const sole = [Math.max(0, f.ln[2][1] - 3), Math.max(0, f.lf[2][1] - 3)];
  const air = Math.min(sole[0], sole[1]);
  p.turn = 1; p.yaw = NaN; p.legs = 'free'; p.air = air;
  const hip = Math.max(HIP0 * 0.55, (f.pelvis[1] - air) * k);
  p.crouch = Math.max(0, HIP0 - hip);
  p.feet[0] = (f.ln[2][0] - ru) * k; p.feet[1] = sole[0] - air; p.feet[2] = (f.lf[2][0] - ru) * k; p.feet[3] = sole[1] - air;
  p.hands[0] = f.an[2][0] - ru; p.hands[1] = Math.max(1, f.an[2][1] - air); p.hands[2] = f.af[2][0] - ru; p.hands[3] = Math.max(1, f.af[2][1] - air);
  p.bow = Math.atan2(f.neck[0] - f.pelvis[0], f.neck[1] - f.pelvis[1]);
}

const scene = (app) => ({
  camera: { x: 0, y: 0 },
  enter() {
    const baked = bakeScene({ seed: 1, view: [W, H], size: [W, H], layers: [{ name: 'surface', z: Z.SURFACE, parallax: 1 }],
      stages: [{ name: 'paper', paint(ctx) {
        const P = ctx.layers.surface;
        P.brush({ z: Z.WALL, occ: 0 }); P.rect(0, 0, W, H, PAPER[3]);
        P.brush({ z: Z.SURFACE, occ: 0 }); P.rect(0, FLOOR, W, H - FLOOR, PAPER[2]);
      } }] });
    app.renderer.setEnvironment(ENV);
    app.renderer.preloadPalette('ilsa');
    app.setLayers(baked);
  },
  /** @param {any} r */
  render(r) {
    for (let i = 0; i < N; i++) {
      const R = RIGS[i], f = SRC[PICK[i]];
      pose(R, f);
      R.fig.__frame = f; R.fig.__index = PICK[i];
      R.build();
      const x = Math.round(CELL * (i + 0.5));
      R.draw(r, x, FLOOR);
      actorBoxFrom(`figure:f${PICK[i]}`, R.fig, x, FLOOR, r.time);
    }
  },
  drawUi() {},
  time() {},
  inspect: () => ({ warnings: [], row: ROW, frames: PICK, cell: CELL }),
  boxes: () => actorBoxes(),
});

const app = await createApp({ canvas: /** @type {HTMLCanvasElement} */ (document.getElementById('view')), ...FRAME, seed: 1,
  scenes: { main: scene }, initial: 'main' });
app.start();
