// Thin wrapper around the C++ ride core (core/ride.cpp).
import wasm from './core.wasm.js';
export const OUT = ['px','py','pz','vx','vy','vz','fx','fy','fz','ux','uy','uz','lean','leg','edge','slip','load','mode','snow','sink','bal','grip','sw','wedge','tuck','weight','charge','carve','butter','airT','spin','flip','grabT','ground','speed','dist','top','crust','tMode','yawRate','landQ','landSpin','landFlip','landAir','landGrab','landVn','crashWhy','flipRate','mogul','maxH','airYaw','rail','butSpin','edgeOfMap'];
export const EV = { LAND: 1, CRASH: 2, POP: 4, GRIND: 8, OFFRAIL: 16, TREE: 32, CATCH: 64, BUTTER: 128 };
export const MODE = { RIDE: 0, AIR: 1, GRIND: 2, CRASH: 3 };
export const WHY = ['', 'Caught an edge', 'Edge washed out', 'Landed off axis', 'Landed sideways', 'Landed too hard', 'Hit an obstacle', 'Slipped off the rail', 'Lost balance', 'You ran into someone'];
export async function loadCore() {
  const bin = Uint8Array.from(atob(wasm), c => c.charCodeAt(0));
  const { instance } = await WebAssembly.instantiate(bin, { env: { jsin: Math.sin, jcos: Math.cos, jatan2: Math.atan2, jexp: Math.exp } });
  const e = instance.exports, mem = e.memory.buffer, out = new Float32Array(mem, e.buf_out(), 80), s = {};
  const read = () => { for (let i = 0; i < OUT.length; i++) s[OUT[i]] = out[i]; return s; };
  return {
    e, s,
    // heights: Float32Array nx*nz. snow: 0 groomed 1 powder 2 ice 3 slush 4 crust. moguls: 0-255 strength.
    world({ nx, nz, x0, z0, step, heights, snow, moguls, mogulDir = [0, -1], trees = [], walls = [], features = [] }) {
      if (nx * nz > e.max_grid()) throw new Error(`The ground is too large: ${nx} x ${nz}`);
      new Float32Array(mem, e.buf_heights(), nx * nz).set(heights);
      new Uint8Array(mem, e.buf_snow(), nx * nz).set(snow); new Uint8Array(mem, e.buf_moguls(), nx * nz).set(moguls);
      e.set_grid(nx, nz, x0, z0, step, mogulDir[0], mogulDir[1]);
      const n = Math.min(trees.length, e.max_trees()), t = new Float32Array(mem, e.buf_trees(), n * 3);
      for (let i = 0; i < n; i++) t.set(trees[i], i * 3);
      e.set_trees(n); const nw = Math.min(walls.length >> 2, e.max_walls()); new Float32Array(mem, e.buf_walls(), nw * 4).set(nw * 4 < walls.length ? walls.slice(0, nw * 4) : walls); e.set_walls(nw); e.clear_features();
      for (const f of features) e.add_feature(['kicker', 'box', 'rail', 'pipe'].indexOf(f.kind), ...f.at, ...f.dir, f.len, f.h, f.w, f.ex || 0);
    },
    configure(c) { e.configure(c.gear === 'board' ? 1 : 0, c.goofy ? 1 : 0, c.assist, c.snow ?? -1); },
    tune(gear, t) { e.tune(gear === 'board' ? 1 : 0, t.sidecut || 1, t.edge || 1, t.grip || 1, t.float || 1, t.pop || 1, t.spin || 1); },
    place(x, z, dx, dz, v) { e.place(x, z, dx, dz, v); return read(); },
    input(i) { e.input(i.steer || 0, i.tuck || 0, i.brake || 0, i.weight || 0, i.jump ? 1 : 0, i.mod ? 1 : 0); },
    step(n) { const ev = e.step(n) >>> 0; read(); return ev; },
    shove(x, z) { e.shove(x, z); return read(); },
    knock(x, z) { e.knock(x, z); return read(); },
    height: (x, z) => e.height(x, z), ray: (ax, az, bx, bz) => e.wall_ray(ax, az, bx, bz),
    patch(x, z, st, nx, nz) { e.sample_patch(x, z, st, nx, nz); return new Float32Array(mem, e.buf_patch(), nx * nz); },
  };
}
