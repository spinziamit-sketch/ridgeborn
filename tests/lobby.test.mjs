// Inside a host that offers no named rooms: two riders on one mountain see each other, a third on another mountain does not, and races still travel.
import test from 'node:test'; import assert from 'node:assert';
test('riders share the lobby by mountain', async () => {
  const all = new Map(); let at; const lab = id => ({ use: async n => n === 'room' ? { join: async () => { throw { code: 'not_permitted' }; }, presence: async p => { const m = { ...all.get(id) }; for (const k in p) if (p[k] === null) delete m[k]; else m[k] = p[k]; all.set(id, m); }, peers: () => [...all].map(([peer, presence]) => ({ peer, presence, kind: 'viewer', sameTab: peer === id })) } : null });
  const { open } = await import('../web/net.js'), R = {}; globalThis.window = {};
  for (const [id, m] of [['a', 'mountain-x'], ['b', 'mountain-x'], ['c', 'mountain-y']]) { window.claude = lab(id); R[id] = await (await open()).join(m); }
  R.a.set({ n: 'Ann', r: ['race', 'key', 9000] }); R.c.set({ n: 'Cy' });
  assert.deepEqual(R.b.peers().map(p => p.id), ['a']); assert.deepEqual(R.b.peers()[0].p.r, ['race', 'key', 9000]);
  R.a.set({ r: null }); assert.equal(R.b.peers()[0].p.r, undefined); assert.equal(R.b.peers().length, 1); R.a.leave(); assert.equal(R.b.peers().length, 0); assert.deepEqual(all.get('a'), {});
});
