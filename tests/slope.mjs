import { core, real, D } from './util.mjs'; import { pilot } from './pilot.mjs';
import { WHY } from '../web/core.js';
const M = real(), k = v => (v * 3.6).toFixed(0);
for (const gear of ['ski', 'board']) for (const assist of [0, 1, 2]) for (const vmax of [11, 17]) {
  core.configure({ gear, assist }); const st = M.starts[0]; let s = core.place(...st.at, ...st.dir, 1), c = pilot(M, { vmax }), i = 0, t = 0, cr = [], sum = 0, off = 0, lands = 0;
  for (; t < 330; t += 1 / 60) { const u = c(s); if (u.index !== undefined) i = u.index; core.input(u); const e = core.step(4); if (e & 2) cr.push(`${WHY[s.crashWhy]}@${i * 10}m`); if (e & 1) lands++; sum += s.speed; if (i >= M.line.length - 3) break; }
  console.log(gear.padEnd(5), 'assist', assist, 'vmax', k(vmax), '| time', t.toFixed(0) + 's', 'reached', i * 10 + 'm', 'avg', k(sum / (t * 60)), 'top', k(s.top), 'air', lands, 'crashes', cr.length, cr.join(', '));
}
const t0 = performance.now(); core.place(...M.starts[0].at, ...M.starts[0].dir, 5); for (let i = 0; i < 6000; i++) core.step(4); console.log('cost of one 60 Hz frame:', ((performance.now() - t0) / 6000 * 1000).toFixed(0), 'us');
const t1 = performance.now(); for (let i = 0; i < 20; i++) core.patch(0, 0, .5, 240, 240); console.log('patch 240x240', ((performance.now() - t1) / 20).toFixed(1), 'ms');
