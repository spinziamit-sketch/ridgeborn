import { core, D } from './util.mjs';
// A simple human-like rider: S-turns around the run's centre line, brakes when too fast for the assist level.
export function pilot(M, { amp = 38, period = 3.2, vmax = 15, sNow = 0, air = false, look = 2 } = {}) {
  let i = sNow, t = 0;
  return s => { t += 1 / 60; const L = M.line; let best = 1e9, bi = i; for (let k = Math.max(0, i - 3); k < Math.min(L.length, i + 26); k++) { const d = Math.hypot(L[k][0] - s.px, L[k][1] - s.pz); if (d < best) { best = d; bi = k; } } i = bi;
    const ah = Math.min(L.length - 1, i + look + Math.round(s.speed / 7)), dx = L[ah][0] - s.px, dz = L[ah][1] - s.pz, want = Math.atan2(dx, -dz), w0 = want + Math.sin(t * 2 * Math.PI / period) * amp * D * Math.max(0, 1 - best / 14), fx = s.sw ? -s.fx : s.fx, fz = s.sw ? -s.fz : s.fz;
    let vm = vmax, w = w0, e = w - Math.atan2(fx, -fz); while (e > Math.PI) e -= 2 * Math.PI; while (e < -Math.PI) e += 2 * Math.PI;
    const a1 = Math.min(L.length - 2, i + 1), turnAt = k => { const p = L[Math.max(0, k - 2)], q = L[k], r = L[Math.min(L.length - 1, k + 2)]; let g = Math.atan2(r[0] - q[0], q[1] - r[1]) - Math.atan2(q[0] - p[0], p[1] - q[1]); while (g > Math.PI) g -= 2 * Math.PI; while (g < -Math.PI) g += 2 * Math.PI; return Math.abs(g); }; let sharp = 0; for (let k = a1; k < Math.min(L.length - 1, i + 6); k++) sharp = Math.max(sharp, turnAt(k)); if (sharp > .8) { vm = Math.min(vmax, sharp > 1.4 ? 4.5 : 6.5); } if (sharp > .8) w = want; e = w - Math.atan2(fx, -fz); while (e > Math.PI) e -= 2 * Math.PI; while (e < -Math.PI) e += 2 * Math.PI;
    if (s.mode === 1) return { steer: 0 };
    return { steer: Math.max(-1, Math.min(1, e * 1.9)), tuck: s.speed < 1.5 && t > 2 ? 1 : 0, brake: s.speed > vm ? Math.min(1, (s.speed - vm) / (vm < vmax ? 2.5 : 5)) : 0, index: i }; };
}
