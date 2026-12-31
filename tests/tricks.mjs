import { core, real, go, plane, D } from './util.mjs'; import { WHY } from '../web/core.js';
const M = real(), F = M.features;
function hit(f, v, cfg, air, { back = 22, pre = {}, sec = 6, off = 0 } = {}) { // ride straight at a feature
  const x = f.at[0] - f.dir[0] * back - f.dir[1] * off, z = f.at[1] - f.dir[1] * back + f.dir[0] * off; let left = 0;
  return go(cfg, v, sec, (s, t) => { if (s.mode === 1 && !left) left = t; const e = Math.atan2(f.at[0] + f.dir[0] * 30 - s.px, -(f.at[1] + f.dir[1] * 30 - s.pz)) - Math.atan2(s.fx, -s.fz); return s.mode === 1 || s.mode === 2 ? air(s, t - left) : left ? {} : typeof pre === 'function' ? pre(s, f) : { steer: 0, ...pre }; }, { dir: f.dir, x, z });
}
const say = (n, r) => console.log(n.padEnd(34), r.evs.map(([t, e, s]) => `${t}s ` + (e & 2 ? 'CRASH ' + WHY[s.crashWhy] : '') + (e & 1 ? `LAND air ${s.landAir.toFixed(2)} h${s.maxH.toFixed(1)} spin ${s.landSpin} flip ${s.landFlip} grab ${s.landGrab.toFixed(1)} vn ${s.landVn.toFixed(1)} q ${s.landQ.toFixed(2)}` : '') + (e & 4 ? 'pop' : '') + (e & 8 ? 'grind' : '') + (e & 16 ? 'off' : '') + (e & 128 ? 'BUTTER ' + s.landSpin : '')).join(' | '), `end mode ${r.mode} v ${r.speed.toFixed(0)}`);
const big = F.at(-1), small = F[0];
for (const v of [8, 11, 14, 17, 20]) say('big straight ' + v, hit(big, v, { assist: 1 }, () => ({})));
for (const v of [8, 12, 15]) say('small straight ' + v, hit(small, v, { assist: 1 }, () => ({})));
for (const [n, a] of [['spin .3s', .3], ['spin .6s', .6], ['spin .9s', .9], ['spin 1.3s', 1.3]]) for (const gear of ['ski', 'board']) say(`big ${gear} ${n}`, hit(big, 14, { gear, assist: 1 }, (s, t) => ({ steer: t < a ? 1 : 0 })));
for (const as of [0, 1, 2]) for (const v of [14, 17]) say(`backflip assist ${as} v${v}`, hit(big, v, { assist: as }, (s, t) => ({ brake: Math.abs(s.flip) < 5.2 && t > .05 ? 1 : 0 })));
say('frontflip', hit(big, 15, { assist: 1 }, (s, t) => ({ tuck: Math.abs(s.flip) < 5.2 ? 1 : 0 })));
say('held flip never released', hit(big, 13, { assist: 1 }, () => ({ brake: 1 })));
say('grab', hit(big, 14, { assist: 1 }, (s, t) => ({ mod: t < 1 })));
for (const f of F.filter(f => f.kind !== 'kicker')) for (const as of [1, 2]) { say(`${f.kind} ride-on assist ${as}`, hit(f, 8, { gear: 'board', assist: as }, () => ({}), { back: 14 + f.len * 0 })); }
say('box, boardslide', hit(F[2], 8, { gear: 'board', assist: 1 }, (s, t) => ({ steer: s.mode === 2 && t < .45 ? 1 : 0 }), { back: 14 }));
const w = M.starts.find(s => s.name === 'Moguls'); for (const as of [0, 1, 2]) for (const v of [5, 9, 13]) { let mx = 0, air = 0; const r = go({ assist: as }, v, 14, s => ({ brake: s.speed > v ? .5 : 0 }), { dir: w.dir, x: w.at[0], z: w.at[1], each: s => { mx = Math.max(mx, s.load); air += s.mode === 1 ? 1 / 60 : 0; } }); console.log('moguls assist', as, 'v', v, 'max load', mx.toFixed(1), 'air', air.toFixed(1) + 's', r.evs.filter(e => e[1] & 2).map(e => e[0] + ' ' + WHY[e[2].crashWhy]).join()); }
plane(15, { trees: [[0, 100, 12]] }); say('tree', go({ assist: 1 }, 12, 6, {})); say('butter', go({ gear: 'board' }, 7, 5, (s, t) => ({ mod: t > .5 && t < 2.2, steer: t > .5 && t < 2.2 ? 1 : 0 })));
