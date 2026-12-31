import { core, plane, go, D } from './util.mjs';
const k = v => (v * 3.6).toFixed(0), SN = ['groomed', 'powder', 'ice', 'slush', 'crust'];
plane(20, { nz: 1000 });
for (const gear of ['ski', 'board']) {
  console.log('\n==', gear);
  for (let snow = 0; snow < 5; snow++) {
    let r = go({ gear, snow }, 0.5, 30, {}); const up = r.speed; r = go({ gear, snow }, 0.5, 30, { tuck: 1 }); const tk = r.speed;
    // steady carve: full steer from 14 m/s, measure over the first arc
    const c = {}; for (const a of [0, 1, 2]) { let rad = [], sl = [], ed = [], g = [], cr = 0; const q = go({ gear, snow, assist: a }, 14, 1.6, { steer: 1 }, { each: (s, t) => { if (t > .55 && t < 1.2) { rad.push(s.speed / Math.max(.02, Math.abs(s.yawRate))); sl.push(Math.abs(s.slip) / D); ed.push(s.edge / D); g.push(s.load); } } }); const m = a => a.reduce((x, y) => x + y, 0) / a.length; c[a] = `R${m(rad).toFixed(0)} edge${m(ed).toFixed(0)} slip${m(sl).toFixed(1)} v${k(q.speed)}${q.ev & 2 ? ' CRASH' + q.crashWhy : ''}`; }
    let stop = 0; go({ gear, snow }, 14, 12, { brake: 1 }, { each: s => { if (s.speed > .6) stop = s.dist; } });
    console.log(SN[snow].padEnd(8), 'upright', k(up), 'tuck', k(tk), 'km/h | stop from 50:', stop.toFixed(0) + 'm |', 'beg', c[0], '| std', c[1], '| sim', c[2]);
  }
  let r = go({ gear }, 8, 3, (s, t) => ({ jump: t > .5 && t < 1.1 }), { each: s => { } }); console.log('ollie', r.evs.map(e => [e[0], e[1], e[2].airT.toFixed(2), 'h', e[2].maxH.toFixed(2), 'q', e[2].landQ.toFixed(2)].join(' ')).join(' ; '), 'crash', !!(r.ev & 2));
}
