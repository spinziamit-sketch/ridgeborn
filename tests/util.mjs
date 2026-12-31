import fs from 'fs'; import zlib from 'zlib'; import { loadCore } from '../web/core.js'; import { unpack } from '../web/ground.js';
export const D = Math.PI / 180, core = await loadCore();
export function plane(deg, { mog = 0, features = [], trees = [], roll = null, nx = 400, nz = 1000 } = {}) { // falls towards +z (south)
  const heights = new Float32Array(nx * nz), t = Math.tan(deg * D);
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) heights[j * nx + i] = 1500 - j * 2 * t + (roll ? roll(i * 2 - nx, j * 2) : 0);
  core.world({ nx, nz, x0: -nx, z0: 0, step: 2, heights, snow: new Uint8Array(nx * nz), moguls: new Uint8Array(nx * nz).fill(mog), mogulDir: [0, 1], features, trees });
}
export function go(cfg, v, sec, ctl, { dir = [0, 1], x = 0, z = 60, each } = {}) {
  core.configure({ assist: 1, gear: 'ski', ...cfg }); core.place(x, z, dir[0], dir[1], v); let ev = 0, t = 0; const evs = [];
  for (; t < sec; t += 1 / 60) { core.input(typeof ctl === 'function' ? ctl(core.s, t) : ctl); const e = core.step(4); if (e) evs.push([+t.toFixed(2), e, { ...core.s }]); ev |= e; each?.(core.s, t, e); if (!Number.isFinite(core.s.px + core.s.vy + core.s.ux)) throw Error('NaN at ' + t); }
  return { ...core.s, ev, evs };
}
export function png(file) { // 8-bit RGB, or grey
  const b = fs.readFileSync(file); let o = 8, w, h, C = 3, id = []; while (o < b.length) { const n = b.readUInt32BE(o), k = b.toString('latin1', o + 4, o + 8); if (k === 'IHDR') { w = b.readUInt32BE(o + 8); h = b.readUInt32BE(o + 12); C = b[o + 17] === 0 ? 1 : 3; } if (k === 'IDAT') id.push(b.subarray(o + 8, o + 8 + n)); o += n + 12; }
  const r = zlib.inflateSync(Buffer.concat(id)), s = w * C, d = new Uint8Array(s * h);
  for (let y = 0; y < h; y++) { const f = r[y * (s + 1)]; for (let x = 0; x < s; x++) { const a = x >= C ? d[y * s + x - C] : 0, u = y ? d[(y - 1) * s + x] : 0, c = x >= C && y ? d[(y - 1) * s + x - C] : 0, p = a + u - c, pa = Math.abs(p - a), pb = Math.abs(p - u), pc = Math.abs(p - c); d[y * s + x] = r[y * (s + 1) + 1 + x] + [0, a, u, (a + u) >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? u : c][f]; } }
  return { w, h, d };
}
export const ground = (file, near) => { const a = png(file); return unpack(near, i => a.d[i], i => a.d[i + near.nx * near.nz]); };
export function real() {
  const dir = new URL('./fixture/', import.meta.url).pathname, M = JSON.parse(fs.readFileSync(dir + 'slope.json')), a = png(dir + 'near.png'), b = png(dir + 'snow.png'), n = a.w * a.h, heights = new Float32Array(n), snow = new Uint8Array(n), moguls = new Uint8Array(n);
  for (let i = 0; i < n; i++) { heights[i] = (a.d[i * 3] * 65536 + a.d[i * 3 + 1] * 256 + a.d[i * 3 + 2]) * M.near.scale + M.near.base - M.y0; snow[i] = Math.round(b.d[i * 3] / 40); moguls[i] = b.d[i * 3 + 1]; }
  const L = M.line, m = L.map((p, i) => i * 10), i0 = 134, i1 = 145;
  core.world({ ...M.near, heights, snow, moguls, mogulDir: [L[i1][0] - L[i0][0], L[i1][1] - L[i0][1]], trees: JSON.parse(fs.readFileSync(dir + 'trees.json')).filter(t => t[0] > M.near.x0 && t[0] < M.near.x0 + 2000 && t[1] > M.near.z0 && t[1] < M.near.z0 + 1800), features: M.features });
  return M;
}
