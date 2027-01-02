// Tricks: which grab the hand goes for, what a jump, a rail or a press is called, what it is worth, and the book of everything you have landed.
// hand: F front, R rear, B both, -: none. at: where on the board or ski (along, towards the toe edge). rot: how the board is pulled round (yaw, nose up, toe edge up)
// skis: for each ski yaw (tips out), tip up, roll (outer edge up), and shift along, outwards, up. arms: where free hands go (out, up, forward)
export const GRABS = {
  board: [
    { n: 'Indy', k: 'N', hand: 'R', at: [-.04, .13], rot: [0, .06, .22], x: 1 }, { n: 'Method', k: 'L', hand: 'F', at: [.10, -.13], rot: [.50, .12, -1.0], x: 1.35, arch: 1 }, { n: 'Mute', k: 'R', hand: 'F', at: [.06, .13], rot: [-.18, .10, .30], x: 1.1 },
    { n: 'Nose grab', k: 'U', hand: 'F', at: [.66, .02], rot: [0, .62, .05], x: 1.25 }, { n: 'Tail grab', k: 'D', hand: 'R', at: [-.66, .02], rot: [0, -.62, .05], x: 1.25 },
    { n: 'Stalefish', k: 'N', hand: 'R', at: [-.06, -.13], rot: [-.12, 0, -.40], x: 1.3 }, { n: 'Melon', k: 'L', hand: 'F', at: [.04, -.13], rot: [.10, 0, -.42], x: 1.1 }, { n: 'Japan', k: 'R', hand: 'F', at: [.14, .13], rot: [.55, -.20, -.75], x: 1.45, arch: 1 },
    { n: 'Crail', k: 'U', hand: 'R', at: [.52, .10], rot: [-.20, .50, .20], x: 1.4 }, { n: 'Rocket air', k: 'D', hand: 'B', at: [.60, 0], rot: [0, .85, 0], x: 1.5 }],
  ski: [
    { n: 'Safety', k: 'N', hand: 'R', on: 1, at: [-.10, .05], skis: [[0, .05, .1, 0, 0, 0], [0, .05, .25, 0, .02, .05]], x: 1 }, { n: 'Mute', k: 'L', hand: 'R', on: 0, at: [.24, -.04], skis: [[-.20, .12, .1, .03, -.02, .02], [-.26, .16, .1, 0, -.02, .05]], x: 1.15 }, { n: 'Japan', k: 'R', hand: 'R', on: 0, at: [-.16, -.05], skis: [[-.20, .05, .55, -.10, .16, .16], [.10, 0, -.45, -.12, .02, .05]], x: 1.35 },
    { n: 'Nose grab', k: 'U', hand: 'R', on: 1, at: [.62, 0], skis: [[0, .30, 0, .04, 0, 0], [.04, .85, 0, .12, .02, .12]], x: 1.3 }, { n: 'Tail grab', k: 'D', hand: 'R', on: 1, at: [-.62, 0], skis: [[0, -.35, 0, -.02, 0, 0], [0, -.95, 0, -.14, .05, .12]], x: 1.3 },
    { n: 'Spread eagle', k: 'N', hand: '-', skis: [[.30, .10, .35, 0, .44, .10], [.30, .10, .35, 0, .44, .10]], arms: [.52, .16, .05], x: .9 }, { n: 'Daffy', k: 'L', hand: '-', skis: [[0, 1.05, 0, .46, 0, .12], [0, -1.15, 0, -.44, 0, .12]], arms: [.46, .02, .15], x: 1.1 }, { n: 'Iron cross', k: 'R', hand: '-', skis: [[-.72, -.62, .1, -.12, -.06, .05], [-.72, -.62, .1, -.16, -.06, .09]], arms: [.52, .10, 0], x: 1.2 },
    { n: 'Cossack', k: 'U', hand: '-', skis: [[.42, .55, .2, .22, .40, .36], [.42, .55, .2, .22, .40, .36]], arms: [.06, -.34, .40], x: 1.25 }, { n: 'Backscratcher', k: 'D', hand: '-', skis: [[0, -1.25, 0, -.30, 0, .16], [0, -1.25, 0, -.30, 0, .16]], arms: [.20, .22, .34], x: 1.15, arch: 1 }] };
const KEYS = { N: '', L: ' + ←', R: ' + →', U: ' + ↑', D: ' + ↓' }, TIMES = ['', 'Double ', 'Triple ', 'Quad '];
export const gearOf = g => g === 'board' ? 'board' : 'ski';
// how a jump is called. deg: spin in half turns; fl: flips, back above 0
export function spinName(gear, { deg = 0, fl = 0, back = 0, sw = 0, pipe = 0 }) {
  const b = gear === 'board', n = Math.abs(fl), all = deg + 360 * n, side = back ? 'Backside' : 'Frontside', T = TIMES[Math.min(4, n) - 1] ?? ''; let m = '';
  if (n && !deg) m = b ? T + (fl > 0 ? 'Wildcat' : 'Tamedog') : T + (fl > 0 ? 'Backflip' : 'Front flip');
  else if (n) { const w = b ? pipe && all === 540 ? back ? 'McTwist' : 'Crippler' : fl > 0 ? deg > 180 ? 'Cork' : 'Rodeo' : 'Misty' : fl > 0 ? deg > 180 ? 'Cork' : 'Rodeo' : deg > 180 ? 'Bio' : 'Misty'; m = `${T}${w} ${all}`; if (b && w !== 'McTwist' && w !== 'Crippler') m = `${side} ${m}`; }
  else if (deg) { if (pipe && deg === 180) return `${side} air`; if (b && sw && !back) return deg === 180 ? 'Half cab' : `Cab ${deg}`; m = b ? `${side} ${deg}` : String(deg); }
  else if (pipe) return 'Air to fakie';
  return (sw && m ? 'Switch ' : '') + m; }
// the book: what there is to learn, and how
const SPIN = [180, 360, 540, 720, 900, 1080];
export const BOOK = { board: [
  ['Grabs', 'Jump, then hold Grab and an arrow. Let go and press again for the second row.', GRABS.board.map((g, i) => [g.n, `${i > 4 ? 'Grab, then ' : ''}Grab${KEYS[g.k]}`])],
  ['Spins', 'Hold an arrow as you jump. Start backwards for the cabs.', [...SPIN.map(d => [String(d), `Spin ${d / 360 === 1 ? 'once round' : `${d / 360} turns`}`]), ['Half cab', 'Riding switch, 180 frontside'], ['Cab 360', 'Riding switch, 360 frontside']]],
  ['Upside down', 'In a big jump, hold ↓ for a back flip or ↑ for a front flip. Add an arrow to go off axis.', [['Wildcat', 'Back flip'], ['Tamedog', 'Front flip'], ['Rodeo', 'Back flip with 180'], ['Cork', 'Back flip with 360 or more'], ['Misty', 'Front flip with a spin'], ['Double', 'Two flips in one jump'], ['McTwist', 'In a half-pipe: flip with 180 backside'], ['Crippler', 'In a half-pipe: flip with 180 frontside']]],
  ['Boxes and rails', 'Ride on straight. Arrows turn you, Grab with ↑ or ↓ presses.', [['50-50', 'Straight along'], ['Boardslide', 'Turn sideways'], ['Nose press', 'Grab + ↑'], ['Tail press', 'Grab + ↓'], ['Spin on', 'Jump on with a 180 or more'], ['Spin off', 'Leave with a 180 or more'], ['Switch-up', 'Half a turn on the rail']]],
  ['On the snow', 'Hold Grab while you ride.', [['Butter', 'Grab + an arrow, 180 or more'], ['Nose roll', 'Grab + ↑, then turn'], ['Tail wheel', 'Grab + ↓, hold it'], ['Nose wheel', 'Grab + ↑, hold it']]],
  ['Half-pipe', 'Carve up the wall and leave over the lip.', [['Air to fakie', 'Up and back down'], ['Frontside air', 'Turn 180 down the pipe'], ['Backside air', 'The same on the other wall']]]],
  ski: [
  ['Grabs', 'Jump, then hold Grab and an arrow.', GRABS.ski.slice(0, 5).map(g => [g.n, `Grab${KEYS[g.k]}`])],
  ['Old school', 'Jump, tap Grab, then press it again and hold.', GRABS.ski.slice(5).map(g => [g.n, `Grab, then Grab${KEYS[g.k]}`])],
  ['Spins', 'Hold an arrow as you jump.', [...SPIN.map(d => [String(d), `Spin ${d / 360 === 1 ? 'once round' : `${d / 360} turns`}`]), ['Switch', 'Take off backwards and spin']]],
  ['Upside down', 'In a big jump, hold ↓ for a backflip or ↑ for a front flip. Add an arrow to go off axis.', [['Backflip', '↓'], ['Front flip', '↑'], ['Rodeo', 'Backflip with 180'], ['Cork', 'Backflip with 360 or more'], ['Misty', 'Front flip with 180'], ['Bio', 'Front flip with 360 or more'], ['Double', 'Two flips in one jump']]],
  ['Boxes and rails', 'Ride on straight. Arrows turn you.', [['Straight slide', 'Straight along'], ['Railslide', 'Turn sideways'], ['Nose press', 'Grab + ↑'], ['Tail press', 'Grab + ↓'], ['Spin on', 'Jump on with a 180 or more'], ['Spin off', 'Leave with a 180 or more'], ['Switch-up', 'Half a turn on the rail']]],
  ['On the snow', 'Hold Grab while you ride.', [['Butter', 'Grab + an arrow, 180 or more'], ['Nose roll', 'Grab + ↑, then turn'], ['Tail wheel', 'Grab + ↓, hold it'], ['Nose wheel', 'Grab + ↑, hold it']]],
  ['Half-pipe', 'Carve up the wall and leave over the lip.', [['Air to fakie', 'Up and back down'], ['Frontside air', 'Turn 180 down the pipe'], ['Backside air', 'The same on the other wall']]]] };
const dirOf = i => i.tuck > .5 ? 'U' : i.brake > .5 ? 'D' : i.steer < -.45 ? 'L' : i.steer > .45 ? 'R' : 'N';
// what the rider in the book does to show a trick
export function demo(gear, n) { const g = GRABS[gear].findIndex(x => x.n === n); if (g >= 0) return { g }; if (+n) return { deg: +n }; return { 'Half cab': { deg: 180, sw: 1 }, 'Cab 360': { deg: 360, sw: 1 }, Switch: { deg: 360, sw: 1 }, Wildcat: { fl: 1 }, Backflip: { fl: 1 }, Tamedog: { fl: -1 }, 'Front flip': { fl: -1 }, Rodeo: { fl: 1, deg: 180 }, Cork: { fl: 1, deg: 360 }, Misty: { fl: -1, deg: 180 }, Bio: { fl: -1, deg: 360 }, Double: { fl: 2 }, McTwist: { fl: 1, deg: -180, g: 2 }, Crippler: { fl: 1, deg: 180, g: 0 }, 'Air to fakie': { g: 0 }, 'Frontside air': { deg: 180, g: 0 }, 'Backside air': { deg: -180, g: 1 }, '50-50': { rail: 1 }, 'Straight slide': { rail: 1 }, Boardslide: { rail: 1, side: 1 }, Railslide: { rail: 1, side: 1 }, 'Nose press': { rail: 1, w: 1 }, 'Tail press': { rail: 1, w: -1 }, 'Spin on': { deg: 180 }, 'Spin off': { deg: 180 }, 'Switch-up': { rail: 1, turn: 1 }, Butter: { w: 1, turn: 1 }, 'Nose roll': { w: 1, turn: 1 }, 'Tail wheel': { w: -1 }, 'Nose wheel': { w: 1 } }[n] || {}; }
export class Tricks {
  // gain(points, name): adds to the run; show(what): draws it; pipe(x, z): is this inside a half-pipe
  constructor({ cfg, gain, show, pipe = () => 0 }) { Object.assign(this, { cfg, gain, show, pipe }); if (!cfg.tricks || typeof cfg.tricks !== 'object' || Array.isArray(cfg.tricks)) cfg.tricks = {}; this.reset(); }
  reset() { this.seen = {}; this.chain = []; this.sum = 0; this.quiet = 0; this.air = null; this.rail = null; this.press = { n: 0, t: 0, on: 0, k: '' }; this.grab = -1; this.text = ''; }
  get gear() { return gearOf(this.cfg.gear); }
  known(g = this.gear) { return Object.keys(this.cfg.tricks).filter(k => k.startsWith(g + '/')).length; }
  static total(g) { return BOOK[g].reduce((s, b) => s + b[2].length, 0); }
  // before the physics reads the keys: a held grab turns the arrows into the choice of grab, on snow into a press on nose or tail
  input(i, s) { const d = dirOf(i), A = this.air; this.grab = -1; i.grab = -1;
    if (s.mode === 1 && A) { const flips = Math.abs(s.flip) > .35 || Math.abs(s.flipRate) > 1.4; if (i.mod && s.airT > .1) { if (!A.held) { A.held = 1; A.set = A.press++ % 2; A.d = d; } else if (d !== 'N' && d !== A.d) A.d = d; if (!flips) i.tuck = i.brake = 0; const L = GRABS[this.gear], j = L.findIndex((g, n) => g.k === A.d && (n > 4) === !!A.set); this.grab = i.grab = j; } else A.held = 0; }
    else if (i.mod && (s.mode === 0 && s.speed > 1.4 || s.mode === 2)) { if (i.tuck > .5) { i.weight = 1; i.tuck = 0; } else if (i.brake > .5 && (s.mode === 2 || s.speed < 16)) { i.weight = -1; i.brake = 0; } }
    return i; }
  learn(k, pts) { const q = `${this.gear}/${k}`, old = this.cfg.tricks[q]; if (!(pts > (old || 0))) return false; this.cfg.tricks[q] = Math.round(pts); return !old; }
  // one thing landed: worth less each time you repeat it on a run, more in a chain
  land(name, pts, learnt, note = '') { const c = this.seen[name] = (this.seen[name] || 0) + 1; pts *= Math.max(.4, .75 ** (c - 1)); this.chain.push(name); const x = Math.min(4, 1 + .5 * (this.chain.length - 1)); pts = Math.max(1, Math.round(pts * x / 5) * 5); this.sum += pts; this.quiet = 0; const fresh = learnt.filter(k => this.learn(k, pts)); this.gain(pts, name); this.show({ name, pts, x, n: this.chain.length, sum: this.sum, note, fresh }); }
  drop() { this.chain = []; this.sum = 0; this.air = this.rail = null; this.press.on = 0; this.show(null); }
  step(s, i, dt, e, EV) { const P = this.press, g = this.gear, board = g === 'board', reg = this.cfg.stance === 'goofy' ? -1 : 1; let busy = s.mode !== 0;
    if (e & EV.CRASH || s.mode === 3) { if (this.chain.length || this.air || this.rail) this.drop(); return; }
    // rails
    if (s.mode === 2) { const v = Math.hypot(s.vx, s.vz) || 1, h = Math.hypot(s.fx, s.fz) || 1, c = Math.abs(s.vx * s.fx + s.vz * s.fz) / v / h; if (!this.rail) this.rail = { on: this.air ? Math.round(Math.abs(s.spin) / Math.PI * 2) * 90 : 0, s0: s.spin, m: 0, t: 0, side: 0, U: 0, D: 0, k: s.rail }; const r = this.rail; r.t += dt; r.m += s.speed * dt; r.spin = s.spin - r.s0; if (c < .64) r.side += dt; if (i.mod && i.weight > .5) r.U += dt; if (i.mod && i.weight < -.5) r.D += dt; this.air = null; }
    else if (this.rail) { const r = this.rail; this.rail = null; if (r.m > 1.5) { const turn = Math.round(Math.abs(r.spin) / Math.PI) * 180, base = r.U > .25 ? 'Nose press' : r.D > .25 ? 'Tail press' : r.side > r.t * .4 ? board ? 'Boardslide' : 'Railslide' : board ? '50-50' : 'Straight slide', L = [base]; let n = base, p = 30 + r.m * 14 + (base !== '50-50' && base !== 'Straight slide' ? 50 : 0) + turn * .45 + (r.on >= 180 ? r.on * .6 : 0); if (r.on >= 180) { n = `${r.on} on, ${n}`; L.push('Spin on'); } if (turn) { n += `, ${turn === 180 ? 'switch-up' : `${turn} on it`}`; L.push('Switch-up'); } this.land(n, p, L, `${r.m.toFixed(0)} m`); this.onRail?.(); } if (s.mode === 1) this.air = this.fresh(s, 1); }
    // in the air
    if (s.mode === 1) { const A = this.air ||= this.fresh(s, 0); if (this.grab >= 0) { A.g[this.grab] = (A.g[this.grab] || 0) + dt; } const deg = Math.round(Math.abs(s.spin) / Math.PI) * 180, fl = Math.round(s.flip / (2 * Math.PI)), gr = this.grab >= 0 ? GRABS[g][this.grab].n : ''; this.text = [deg || fl ? spinName(g, { deg, fl, back: s.spin * reg > 0, sw: A.sw, pipe: A.pipe }) : '', gr].filter(Boolean).join(' '); if (s.airT > .25) this.show({ live: this.text }); P.on = 0; }
    else if (this.air) { const A = this.air; this.air = null; this.text = ''; if (e & EV.LAND || s.landAir > .28 && s.mode === 0) this.jump(s, A, board, reg); else this.show({ live: '' }); }
    // presses and butters
    if (s.mode === 0) { const w = i.mod && s.butter > .5 ? i.weight > .5 ? 'U' : i.weight < -.5 ? 'D' : 'N' : ''; if (w) { busy = true; if (!P.on) { P.on = 1; P.t = 0; P.U = P.D = 0; } P.t += dt; if (w !== 'N') P[w] += dt; } else if (P.on && s.butter < .3) { P.on = 0; const k = P.U > P.D ? 'Nose' : 'Tail'; if (!(e & EV.BUTTER) && Math.max(P.U, P.D) > .7 && P.t > .9) this.land(`${k} wheel`, 20 + 22 * Math.min(6, P.t), [`${k} wheel`], `${P.t.toFixed(1)} s`); } }
    if (e & EV.BUTTER) { const d = Math.abs(s.landSpin), n = P.U > .25 ? 'Nose roll' : P.D > .25 ? 'Tail butter' : 'Butter'; this.land(`${n} ${d}`, d * (n === 'Butter' ? .7 : .95), n === 'Nose roll' ? ['Nose roll', 'Butter'] : ['Butter']); P.on = 0; P.U = P.D = 0; }
    if (this.chain.length) { if (!busy) this.quiet += dt; else this.quiet = Math.min(this.quiet, .1); if (this.quiet > 3.2) { const L = this.chain, n = L.length, sum = this.sum; this.chain = []; this.sum = 0; this.show(n > 1 ? { done: n, sum } : null); } } }
  fresh(s, rail) { return { g: {}, held: 0, press: 0, set: 0, d: 'N', sw: s.sw ? 1 : 0, rail, pipe: this.pipe(s.px, s.pz) ? 1 : 0 }; }
  jump(s, A, board, reg) { const deg = Math.abs(s.landSpin), fl = s.landFlip, n = Math.abs(fl), g = this.gear, back = s.landSpin * reg > 0, G = Object.entries(A.g).filter(([, t]) => t > .22).map(([k, t]) => [GRABS[g][k], t]); if (s.landAir < .55 && !(deg >= 180 && s.landAir > .28) && !(A.pipe && s.landAir > .4)) return this.show({ live: '' });
    let m = spinName(g, { deg, fl, back, sw: A.sw, pipe: A.pipe }); const L = [], all = deg + n * 360; if (deg && !n) { L.push(String(Math.min(1080, deg))); if (A.sw) L.push(board ? m : 'Switch'); } for (const w of ['Wildcat', 'Tamedog', 'Rodeo', 'Cork', 'Misty', 'Bio', 'McTwist', 'Crippler', 'Backflip', 'Front flip', 'Air to fakie', 'Frontside air', 'Backside air']) if (n || / air|fakie/.test(w)) if (m.includes(w)) L.push(w); if (n > 1) L.push('Double'); if (A.rail && deg >= 180) { m += ' off'; L.push('Spin off'); }
    for (const [q] of G) L.push(q.n); const grabs = G.map(q => q[0].n); let name = [m, grabs.join(' to ')].filter(Boolean).join(' '); name = name ? name[0].toUpperCase() + name.slice(1) : 'Straight air'; const clean = s.landQ > .82 ? 'Clean' : s.landQ > .6 ? 'Held it' : 'Sketchy';
    const p = (s.landAir * 60 + deg * .9 + n * 420 + (n && deg ? all * .35 : 0) + G.reduce((t, [q, h]) => t + Math.min(1.5, h) * 130 * q.x, 0) + (G.length - 1 > 0 ? 90 * (G.length - 1) : 0)) * (A.sw ? 1.2 : 1) * (A.pipe ? 1.25 : 1) * (.4 + .6 * s.landQ); this.land(name, p, [...new Set(L)], `${clean}, ${s.landAir.toFixed(1)} s`); }
}
