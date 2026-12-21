// Draws a Rigby2D rig with Rigby's own sheet renderer: clips are shared between worker threads, pixels go in and out raw.
// Stays running and takes one job after another until stdin closes.
//   in:  u32 length, then one JSON line {skeleton, atlas, page: [width, height], workers: [[{name, loop}]]}, then the atlas RGBA
//   out: u32 length, then one JSON line {project, draw_ms, clips: [{name, width, height, origin, count}]}, then frame RGBA
// node paint_rigby_render.mjs <rigby2d src folder>
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';

const WORKERS = 4;

// Every frame is drawn on the pixel grid (one world unit is one pixel). Bones move by fractions of a pixel; left alone,
// a part that moved 0.3 px is resampled and its art changes shape. A part is shifted (under half a pixel) so that,
// unturned, its art pixels fall exactly on canvas pixels; a mesh (cape, skirt) has its vertices rounded.
// A head tilted by less than HEAD_LOCK degrees is drawn unturned: eyes and a mouth are a pixel or two, and a small turn
// drops or smears them.
// PAINT_SNAP=0 turns all of this off, for comparing.
const HEAD_LOCK = 10;
function snapToPixels(Pose) {
  const place = Pose.prototype.attachmentWorld;
  Pose.prototype.attachmentWorld = function (sk, i, att) {
    const m = place.call(this, sk, i, att);
    if ((att.type ?? 'region') !== 'region') return m;
    const b = this.world[sk.slots[i].bone];
    if (!b) throw new Error(`snap: slot ${i} has no bone`);
    if (this.imageOf(i, att) === 'head') {
      const turn = Math.atan2(m.b, m.a);
      if (Math.abs(turn) < (HEAD_LOCK * Math.PI) / 180) {
        const c = Math.cos(-turn), s = Math.sin(-turn), dx = m.tx - b.tx, dy = m.ty - b.ty;
        [m.a, m.b] = [c * m.a - s * m.b, s * m.a + c * m.b];
        [m.c, m.d] = [c * m.c - s * m.d, s * m.c + c * m.d];
        [m.tx, m.ty] = [b.tx + c * dx - s * dy, b.ty + s * dx + c * dy];
      }
    }
    const o = att.offset ?? att;
    const r = -((o.rotation ?? 0) * Math.PI) / 180;
    const x = o.x ?? 0, y = o.y ?? 0;
    const cx = b.tx + x * Math.cos(r) - y * Math.sin(r) - att.width / 2;
    const cy = b.ty + x * Math.sin(r) + y * Math.cos(r) + att.height / 2;
    const near = (v) => Math.round(Math.round(v * 1e3) / 1e3) - v;
    m.tx += near(cx);
    m.ty += near(cy);
    return m;
  };
  const vertices = Pose.prototype.worldVertices;
  Pose.prototype.worldVertices = function (sk, i, att, ...rest) {
    const out = vertices.call(this, sk, i, att, ...rest);
    if (att.type === 'mesh' || att.type === 'linkedmesh') for (let k = 0; k < out.length; k++) out[k] = Math.round(out[k]);
    return out;
  };
}

if (!isMainThread) {
  const load = (p) => import(pathToFileURL(join(workerData, ...p.split('/'))));
  const [{ readSkeletonJson }, { parseAtlas }, { atlasLookup }, { renderFrames }, { Pose }] = await Promise.all(
    ['core/interop.js', 'core/atlas.js', 'core/draw.js', 'editor/spritesheet.js', 'core/pose.js'].map(load));
  if (process.env.PAINT_SNAP !== '0') snapToPixels(Pose);
  parentPort.on('message', ({ head, pixels, mine, wantProject }) => {
    try {
      const job = JSON.parse(head);
      const [width, height] = job.page;
      const data = new Uint8Array(pixels);
      const page = { width, height, data, rgba: data, pma: false };
      const doc = readSkeletonJson(job.skeleton, 'ilsa').skeleton;
      doc.textureFilter = 'nearest';
      const made = wantProject ? doc.toJson() : null;   // for the .rigby work file, taken before anything is posed
      const project = made && (typeof made === 'string' ? made : JSON.stringify(made));
      const lookup = atlasLookup(parseAtlas(job.atlas), () => page);
      const clips = mine.map(({ name, loop }) => {
        const r = renderFrames(doc, lookup, [name], { fps: 25, loop });
        const size = r.width * r.height * 4;
        const all = new Uint8Array(size * r.frames.length);
        r.frames.forEach((f, i) => all.set(f.rgba, i * size));
        return { name, width: r.width, height: r.height, origin: r.origin, count: r.frames.length, all: all.buffer };
      });
      parentPort.postMessage({ project, clips }, clips.map((c) => c.all));
    } catch (e) {
      parentPort.postMessage({ error: e.stack ?? String(e) });
    }
  });
} else {
  const pool = Array.from({ length: WORKERS }, () => new Worker(new URL(import.meta.url), { workerData: process.argv[2] }));
  const ask = (worker, message) => new Promise((resolve, reject) => {
    const done = (m) => { worker.off('error', reject); if (m.error) reject(new Error(m.error)); else resolve(m); };
    worker.once('message', done);
    worker.once('error', reject);
    worker.postMessage(message);
  });

  async function run(input) {
    const started = performance.now();
    const cut = input.indexOf(10);
    const head = input.toString('utf8', 0, cut);
    const { workers } = JSON.parse(head);
    const pixels = new SharedArrayBuffer(input.length - cut - 1);
    new Uint8Array(pixels).set(input.subarray(cut + 1));
    const results = await Promise.all(workers.map((mine, i) => ask(pool[i], { head, pixels, mine, wantProject: i === 0 })));
    const clips = results.flatMap((r) => r.clips);
    const line = Buffer.from(JSON.stringify({ project: results[0].project, draw_ms: performance.now() - started,
      clips: clips.map(({ all, ...c }) => c) }) + '\n');
    const bytes = clips.map((c) => Buffer.from(c.all));
    const length = Buffer.alloc(4);
    length.writeUInt32LE(line.length + bytes.reduce((n, b) => n + b.length, 0));
    for (const part of [length, line, ...bytes]) process.stdout.write(part);
  }

  let chunks = [];
  let have = 0;
  let want = null;
  let queue = Promise.resolve();
  process.stdin.on('data', (chunk) => {
    chunks.push(chunk);
    have += chunk.length;
    for (;;) {
      if (want === null && have >= 4) {
        const b = Buffer.concat(chunks);
        want = b.readUInt32LE(0);
        chunks = [b.subarray(4)];
        have -= 4;
      }
      if (want === null || have < want) return;
      const b = Buffer.concat(chunks);
      const job = b.subarray(0, want);
      chunks = [b.subarray(want)];
      have -= want;
      want = null;
      queue = queue.then(() => run(job)).catch((e) => { process.stderr.write(`${e.stack ?? e}\n`); process.exit(1); });
    }
  });
  process.stdin.on('end', () => queue.then(() => pool.forEach((w) => w.terminate())));
}
