// Random riding, then let go: how often does a rider end up unable to move? node tests/stuck.mjs [from] [to]
import { core, real, go } from './util.mjs';
const M = real(), [a, b] = [+process.argv[2] || 0, +process.argv[3] || 200], bad = [];
for (let k = a; k < b; k++) { let seed = 101 + k * 7919; const R = () => (seed = seed * 16807 % 2147483647) / 2147483647; for (let i = 0; i < 9; i++) R(); const st = M.starts[k % M.starts.length], A = k % 3; let u = {};
  go({ gear: k & 1 ? 'board' : 'ski', goofy: k & 2, assist: A, snow: k % 6 - 1 }, st.v, 25, () => { if (R() < .06) u = { steer: R() * 2 - 1, tuck: R() < .3 ? 1 : 0, brake: R() < .25 ? R() : 0, weight: R() * 2 - 1, jump: R() < .4, mod: R() < .3 }; return u; }, { dir: st.dir, x: st.at[0], z: st.at[1] });
  const d0 = core.s.dist; for (let i = 0; i < 1500; i++) { core.input({ steer: Math.sin(i / 60) * .4, tuck: A === 2 && core.s.speed < 2 ? 1 : 0 }); core.step(4); } const m = core.s.dist - d0; if (m < 25) bad.push(`${k}: assist ${A} snow ${core.s.snow} mode ${core.s.mode} moved ${m.toFixed(0)} at ${core.s.px.toFixed(0)},${core.s.pz.toFixed(0)} edge of map ${core.s.edgeOfMap}`); }
console.log(`${a}-${b}: stuck ${bad.length}`); if (bad.length) console.log(bad.slice(0, 6).join('\n'));
