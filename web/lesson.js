// The first run: one thing to try at a time, on a gentle run, in the words of whatever is in your hands (keys, touch or gamepad).
const $ = q => document.querySelector(q);
const STEP = [
  { id: 'left', t: 'Turn left', keys: 'Hold ←', touch: 'Put your thumb on the left side and slide it left', pad: 'Left stick to the left', need: .7, ok: (s, i) => i.steer < -.35 },
  { id: 'right', t: 'Turn right', keys: 'Hold →', touch: 'Now slide it right', pad: 'Left stick to the right', need: .7, ok: (s, i) => i.steer > .35 },
  { id: 'brake', t: 'Slow down', keys: 'Hold ↓', touch: 'Hold Brake', pad: 'Hold LT', need: .8, ok: (s, i) => i.brake > .5 },
  { id: 'tuck', t: 'Go faster', keys: 'Hold ↑', touch: 'Slide your thumb up', pad: 'Hold RT', need: .8, ok: (s, i) => i.tuck > .5 },
  { id: 'jump', t: 'Jump', keys: 'Hold Space, then let go', touch: 'Hold Jump, then let go', pad: 'Hold A, then let go', need: .01, ok: (s, i, L) => L.popped },
  { id: 'end', t: 'You can ride', keys: 'Follow the run all the way down', touch: 'Follow the run all the way down', pad: 'Follow the run all the way down', need: 6, ok: () => true } ];
export class Lesson {
  constructor({ phone, input, done }) { Object.assign(this, { phone, input, done, on: false }); $('#lesson button').addEventListener('click', () => this.stop()); }
  start() { this.on = true; this.n = 0; this.v = 0; this.still = 0; this.rest = 0; this.popped = false; this.shown = ''; $('#lesson').hidden = false; $('#lesson ol').innerHTML = '<li></li>'.repeat(STEP.length - 1); }
  stop() { if (!this.on) return; this.on = false; $('#lesson').hidden = true; delete $('#ui').dataset.teach; this.done(); }
  frame(dt, s, i) { if (!this.on) return; const S = STEP[this.n], how = this.input.last || (this.phone ? 'touch' : 'keys'); if (this.rest > 0) { this.popped = false; if ((this.rest -= dt) > 0) return this.show('Good', '', '', 1); }
    this.still = s.mode === 0 && s.speed < .7 && S.id !== 'brake' ? this.still + dt : 0;
    if (s.mode === 3) return this.show('You fell', 'It happens. You get up by yourself.', '', 0);
    if (this.still > 1.6) return this.show('Get going', STEP[3][how], 'tuck', this.v / S.need);
    if (S.ok(s, i, this)) this.v += dt; if (this.v >= S.need) { this.n++; this.v = 0; this.popped = false; if (this.n === STEP.length) return this.stop(); this.rest = .8; return this.show('Good', '', '', 1); }
    this.show(S.t, S[how], S.id, S.id === 'end' ? 0 : this.v / S.need); }
  show(t, p, id, f) { const E = $('#lesson'); E.style.setProperty('--f', Math.min(1, f)); const k = t + p + this.n; if (k === this.shown) return; this.shown = k; E.querySelector('b').textContent = t; E.querySelector('span').innerHTML = p.replace(/←|→|↑|↓|Space/, '<kbd>$&</kbd>'); E.classList.toggle('good', t === 'Good'); $('#ui').dataset.teach = id; [...E.querySelectorAll('li')].forEach((l, j) => l.className = j < this.n ? 'did' : j === this.n ? 'now' : ''); E.querySelector('button').textContent = this.n === STEP.length - 1 ? 'Got it' : 'Skip'; }
}
