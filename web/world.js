// Everything you can see that is not the rider: terrain, snow, trees, buildings, park features, sky.
import * as THREE from 'three';
import { air, AIR, NOISE, few } from './air.js'; import { View } from './view.js'; import { Forest } from './trees.js'; import { tiles } from './lod.js'; import { unpack } from './ground.js'; import { Kit, paint, squares } from './parts.js'; import { file, shared, resort } from './resorts.js'; export { air };
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const loadImg = async u => { const i = new Image(); i.src = u; await i.decode(); return i; };
async function pixels(u) { // exact bytes: no colour management
  const b = await (await fetch(u)).blob(), m = await createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const c = new OffscreenCanvas(m.width, m.height), g = c.getContext('2d', { willReadFrequently: true, colorSpace: 'srgb' }); g.drawImage(m, 0, 0);
  return { w: m.width, h: m.height, d: g.getImageData(0, 0, m.width, m.height).data };
}
async function grey(u, nx, nz) { const m = await createImageBitmap(await (await fetch(u)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = new OffscreenCanvas(nx, nz), g = c.getContext('2d', { willReadFrequently: true, colorSpace: 'srgb' }), half = y => { g.drawImage(m, 0, y); const d = g.getImageData(0, 0, nx, nz).data, o = new Uint8Array(nx * nz); for (let i = 0; i < o.length; i++) o[i] = d[i * 4]; return o; }, r = [half(0), half(-nz)]; m.close(); return r; } // low bytes on top, high bytes below
export async function loadData(tick, early) {
  const M = fetch(file('slope.json')).then(r => r.json()).then(r => (tick(), early?.(r), r)), near = M.then(J => grey(file('ground.png'), J.near.nx, J.near.nz)).then(r => (tick(), r)), snow = pixels(file('snow.png')).then(r => (tick(), r)), J = await M;
  const a = await near, b = (await snow).d, N = J.near.nx * J.near.nz, heights = new Float32Array(N), type = new Uint8Array(N), G = unpack(J.near, i => a[0][i], i => a[1][i]), moguls = new Uint8Array(N), groom = new Uint8Array(N);
  for (let i = 0, k = 0; i < N; i++, k += 4) { heights[i] = G[i] * J.near.scale + J.near.base - J.y0; type[i] = Math.round(b[k] / 40); moguls[i] = b[k + 1]; groom[i] = b[k + 2]; }
  // parks are pushed flat and groomed from edge to edge
  for (const r of J.runs) if (r.col === 'park') for (const [x, z] of r.line) { const c = (x - J.near.x0) / 2, d = (z - J.near.z0) / 2, w = r.w / 2 + 1; for (let j = Math.ceil(d - w); j <= d + w; j++) for (let i = Math.ceil(c - w); i <= c + w; i++) { const k = j * J.near.nx + i, q = Math.hypot(i - c, j - d); if (q > w || !(k >= 0 && k < N)) continue; type[k] = 0; moguls[k] = 0; groom[k] = Math.max(groom[k], Math.min(255, (w - q) * 200)); } }
  return { M: J, heights, type, moguls, groom };
}

// Snow is not a painted surface. Sunlight goes in, wanders and comes out a few centimetres on: shadows get a soft edge that turns blue, small bumps glow
const THROUGH = /* glsl */`
void RE_Snow(const in IncidentLight l,const in vec3 gp,const in vec3 n,const in vec3 v,const in vec3 cc,const in LambertMaterial m,inout ReflectedLight r){
  float s=clamp(l.color.g/max(directionalLights[0].color.g,1e-4),0.,1.)*gSh; gS=s; vec3 g=normalize((viewMatrix*vec4(gN,0.)).xyz); float a=dot(n,l.direction), b=dot(g,l.direction);
  vec3 w=vec3(.06,.11,.22)*gSoft, nl=clamp((mix(vec3(a),vec3(b),vec3(.15,.30,.55)*gSoft)+w)/(1.+w),0.,1.); r.directDiffuse+=nl*pow(vec3(s),mix(vec3(1.),vec3(1.35,1.,.66),gSoft))*directionalLights[0].color*BRDF_Lambert(m.diffuseColor); }
#undef RE_Direct
#define RE_Direct RE_Snow
`;
// single ice crystals: each has its own fixed tilt and flashes only when it mirrors the sun into the eye. Always about a pixel wide, near or far
const SNOW = /* glsl */`
float flakes(vec2 p,mat2 J,float c,vec3 n,vec3 hv,float seed){ vec2 g=p/c,id=floor(g); vec3 h=vec3(h21(id+seed),h21(id+seed+17.3),h21(id+seed+41.9)); vec3 f=normalize(n+(vec3(h.x,h.y,h.z)-.5)*vec3(1.5,.5,1.5)); float m=smoothstep(.976,.997,dot(f,hv));
  if(m<=0.) return 0.; vec2 o=(fract(g)-.5-(vec2(fract(h.x*57.),fract(h.y*91.))-.5)*.5)*c; float r=length(J*o); return m*(smoothstep(1.2,.25,r)*(3.+8.*fract(h.z*33.))+smoothstep(3.2,0.,r)*.8*step(.8,fract(h.z*33.))); }
float glitter(vec2 p,vec3 n,vec3 hv,float dist){ vec2 a=dFdx(p),b=dFdy(p); float d=a.x*b.y-b.x*a.y; if(dist>${few ? '70.' : '150.'}||abs(d)<1e-12) return 0.; mat2 J=mat2(b.y,-a.y,-b.x,a.x)/d; float px=max(length(a),length(b)), l=max(0.,log2(px*5./.008)), k=floor(l), c=.008*exp2(k);
  return (flakes(p,J,c,n,hv,k*7.)*(1.-(l-k))+flakes(p,J,c*2.,n,hv,k*7.+7.)*(l>0.?l-k:0.))*smoothstep(${few ? '70.,25.' : '150.,50.'},dist); }
`;

export class World {
  constructor(scene, core, D, tex, q, V) { this.view = new View(scene, V, tex, D.M.y0); this.scene = scene; this.core = core; this.D = D; this.q = q; this.tex = tex; const n = D.M.near; this.box = { x0: n.x0, z0: n.z0, x1: n.x0 + (n.nx - 1) * 2, z1: n.z0 + (n.nz - 1) * 2 }; this.sky(); this.maps(); this.ground(); this.trees(); this.buildings(); this.features(); }
  y(x, z) { const b = this.box, c = THREE.MathUtils.clamp; return this.core.height(c(x, b.x0 + 4, b.x1 - 4), c(z, b.z0 + 4, b.z1 - 4)); }

  sky() {
    this.sun = new THREE.DirectionalLight(0xffffff, 3); this.sun.castShadow = true; const s = this.sun.shadow, r = this.q.shadowR; s.mapSize.set(this.q.shadow, this.q.shadow); Object.assign(s.camera, { left: -r, right: r, top: r, bottom: -r, near: 10, far: 700 }); s.bias = -.0006; s.normalBias = .06; s.radius = 3;
    this.hemi = new THREE.HemisphereLight(0x9fc4ff, 0xdfe8f5, 1); this.scene.add(this.sun, this.sun.target, this.hemi);
    const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: { ...air, zen: { value: new THREE.Color() }, hor: { value: new THREE.Color() } }, vertexShader: 'varying vec3 d; void main(){ d=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }',
      fragmentShader: `varying vec3 d; uniform vec3 zen,hor; uniform vec3 sunDir,sunCol; ${NOISE}
      float fbm(vec2 p){ float a=.5,r=0.; for(int i=0;i<5;i++){ r+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p; a*=.5; } return r; }
      void main(){ vec3 v=normalize(d); float h=max(v.y,0.); vec3 c=mix(hor,zen,pow(1.-pow(1.-h,3.2),.85)); float s=max(dot(v,sunDir),0.);
        c+=sunCol*(pow(s,6.)*.07+pow(s,60.)*.16+pow(s,900.)*1.2)+sunCol*smoothstep(.99988,.99995,s)*30.;
        if(h>.02){ vec2 p=v.xz/(h+.16); float n=fbm(vec2(p.x*.8+p.y*.25,p.y*2.6-p.x*.5)*1.4+3.); float k=smoothstep(.50,.86,n)*smoothstep(.02,.30,h)*.55; c=mix(c,hor*1.15+sunCol*(.10+.35*pow(s,8.)),k); }
        gl_FragColor=vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
    this.skyMesh = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), m); this.skyMesh.frustumCulled = false; this.skyMesh.renderOrder = -10; this.scene.add(this.skyMesh);
  }
  light() { // one low, warm sun: 21 degrees up, in the morning or the evening, whichever lights more of this resort (tools/sun.py)
    const hr = ((resort.sun || 15.85) - 12.68) * 15 * Math.PI / 180, dec = -7.7 * Math.PI / 180, la = 46 * Math.PI / 180, alt = Math.asin(Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(hr)), az = Math.atan2(-Math.sin(hr), Math.tan(dec) * Math.cos(la) - Math.sin(la) * Math.cos(hr));
    air.sunDir.value.set(Math.sin(az) * Math.cos(alt), Math.sin(alt), -Math.cos(az) * Math.cos(alt)); this.sunAlt = alt;
    const c = new THREE.Color().setRGB(1, .79, .53); this.sun.color.copy(c); this.sun.intensity = 6.3; air.sunCol.value.copy(c).multiplyScalar(1.6);
    this.hemi.color.setRGB(.42, .58, .92); this.hemi.groundColor.setRGB(.72, .68, .68); this.hemi.intensity = .92; air.haze.value.setRGB(.56, .62, .76).multiplyScalar(.86);
    const u = this.skyMesh.material.uniforms; u.zen.value.setRGB(.022, .105, .42); u.hor.value.setRGB(.57, .695, .77); air.sunE.value.copy(this.sun.color).multiplyScalar(this.sun.intensity / Math.PI); air.skyU.value.copy(this.hemi.color).multiplyScalar(this.hemi.intensity / Math.PI); air.skyG.value.copy(this.hemi.groundColor).multiplyScalar(this.hemi.intensity / Math.PI); air.sunPick.value.set(0, 1, 0); this.bakeShade();
  }

  maps() { // what lies where on the slope, as textures
    const { M, type, moguls, groom } = this.D, { nx, nz, x0, z0 } = M.near, n = nx * nz, W = new Uint8Array(n * 4), R = new Uint16Array(n * 4), hf = THREE.DataUtils.toHalfFloat, across = new Float32Array(n).fill(200), along = new Float32Array(n), dist = new Float32Array(n).fill(1e9), runId = this.runId = new Uint8Array(n).fill(255);
    [...M.runs.map(r => r.line), ...M.links].forEach((L, id) => { for (let s = 0; s < L.length - 1; s++) { const [ax, az] = L[s], [bx, bz] = L[s + 1], dx = bx - ax, dz = bz - az, l = Math.hypot(dx, dz), tx = dx / l, tz = dz / l, i0 = Math.max(0, ((Math.min(ax, bx) - 44 - x0) / 2) | 0), i1 = Math.min(nx - 1, ((Math.max(ax, bx) + 44 - x0) / 2) | 0), j0 = Math.max(0, ((Math.min(az, bz) - 44 - z0) / 2) | 0), j1 = Math.min(nz - 1, ((Math.max(az, bz) + 44 - z0) / 2) | 0);
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const px = x0 + i * 2 - ax, pz = z0 + j * 2 - az, t = Math.max(0, Math.min(l, px * tx + pz * tz)), d = Math.hypot(px - tx * t, pz - tz * t), k = j * nx + i; if (d < dist[k]) { dist[k] = d; across[k] = -px * tz + pz * tx; along[k] = s * 10 + t; runId[k] = id < M.runs.length ? id : 254; } } } });
    this.along = along; this.across = across;
    for (let i = 0; i < n; i++) { const t = type[i]; if (t === 2) W[i * 4] = 255; if (t === 1) W[i * 4 + 1] = 255; if (t === 3) W[i * 4 + 2] = 255; if (t === 4) W[i * 4 + 3] = 255; R[i * 4] = hf(groom[i] / 255); R[i * 4 + 1] = hf(moguls[i] / 255); R[i * 4 + 2] = hf(across[i]); R[i * 4 + 3] = hf(along[i]); }
    const mk = (d, t) => { const x = new THREE.DataTexture(d, nx, nz, THREE.RGBAFormat, t); x.minFilter = x.magFilter = THREE.LinearFilter; x.needsUpdate = true; return x; };
    this.tSnow = mk(W, THREE.UnsignedByteType); this.tRun = mk(R, THREE.HalfFloatType);
    const H = this.D.heights, Nn = new Uint8Array(n * 4); for (let j = 0, k = 0; j < nz; j++) for (let i = 0; i < nx; i++, k++) { const X = -(H[k + (i < nx - 1 ? 1 : 0)] - H[k - (i ? 1 : 0)]) / 4, Z = -(H[k + (j < nz - 1 ? nx : 0)] - H[k - (j ? nx : 0)]) / 4, l = 1 / Math.sqrt(X * X + Z * Z + 1); Nn[k * 4] = (X * l * .5 + .5) * 255 + .5; Nn[k * 4 + 1] = (Z * l * .5 + .5) * 255 + .5; Nn[k * 4 + 3] = 255; }
    this.tHN = mk(Nn, THREE.UnsignedByteType); this.tHN.generateMipmaps = true; this.tHN.minFilter = THREE.LinearMipmapLinearFilter; this.tHN.anisotropy = 8;
    const c = this.shadeCanvas = document.createElement('canvas'); c.width = this.q.shade; c.height = Math.round(this.q.shade * nz / nx); this.tShade = new THREE.CanvasTexture(c); this.tShade.flipY = false; this.tShade.colorSpace = THREE.NoColorSpace; this.tShade.anisotropy = 4;
  }
  bakeShade() { // long soft tree shadows for everything beyond the real shadow map
    const c = this.shadeCanvas, g = c.getContext('2d'), b = this.box, s = air.sunDir.value, kx = c.width / (b.x1 - b.x0), cot = Math.min(4, Math.hypot(s.x, s.z) / s.y), T = this.view.trees; g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); const a = Math.atan2(-s.z, -s.x), ca = Math.cos(a), sa = Math.sin(a); g.fillStyle = 'rgba(0,0,0,.55)'; g.beginPath();
    for (let i = 0; i < T.n; i++) { const x = T.x[i], z = T.z[i], h = T.h[i]; if (x < b.x0 || x > b.x1 || z < b.z0 || z > b.z1) continue; const L = h * cot * .85 * kx, w = h * .15 * kx, X = (x - b.x0) * kx, Z = (z - b.z0) * kx; g.moveTo(X - sa * w, Z + ca * w); g.lineTo(X + ca * L, Z + sa * L); g.lineTo(X + sa * w, Z - ca * w); g.closePath(); if (i % 4000 === 3999) { g.fill(); g.beginPath(); } } g.fill();
    this.tShade.needsUpdate = true;
  }

  snowMaterial(kind) {
    const m = new THREE.MeshLambertMaterial({ color: 0xffffff }), b = this.box, self = this; m.userData.u = { hole: { value: new THREE.Vector4(1e9, 1e9, 1e9, 1e9) } };
    m.onBeforeCompile = s => { Object.assign(s.uniforms, air, m.userData.u, { tSnow: { value: self.tSnow }, tRun: { value: self.tRun }, tShade: { value: self.tShade }, tHN: { value: self.tHN }, tN2: { value: self.view.V.near2 }, tK: { value: self.view.V.tracks }, kK: { value: new THREE.Vector4(1, self.D.M.near.nz / self.D.M.near.nx * self.view.V.tracks.image.width / self.view.V.tracks.image.height, 1 / self.view.V.tracks.image.width, 1 / self.view.V.tracks.image.height) }, tN: { value: self.tex.snow }, tNb: { value: self.tex.grain }, tNc: { value: self.tex.lumps }, tRN: { value: self.tex.rockN }, tRD: { value: self.tex.rockD }, nearBox: { value: new THREE.Vector4(b.x0, b.z0, 1 / (b.x1 - b.x0 + 2), 1 / (b.z1 - b.z0 + 2)) }, shR: { value: self.q.shadowR } });
      s.vertexShader = 'varying vec3 vW,vN;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz; vN=normal;');
      s.fragmentShader = `#define ${kind}\nvarying vec3 vW,vN; uniform vec4 hole,nearBox; uniform sampler2D tSnow,tRun,tShade,tN,tNb,tNc,tRN,tRD,tHN,tN2,tK; uniform vec4 kK; uniform float shR; ${AIR}${NOISE}\nfloat gSpec=0.,gIce=0.,gSh=1.,gAO=1.,gSoft=1.,gS=0.; vec3 wN,gN;${SNOW}\n` + s.fragmentShader
        .replace('#include <color_fragment>', /* glsl */`
          if(vW.x>hole.x&&vW.x<hole.z&&vW.z>hole.y&&vW.z<hole.w) discard;
          float dist=length(vW-cameraPosition); wN=normalize(vN); vec2 p=vW.xz; { vec2 h=(texture2D(tHN,(p-nearBox.xy+1.)*nearBox.zw).xy-.5)*2.; wN=normalize(mix(wN,vec3(h.x,sqrt(max(.02,1.-dot(h,h))),h.y),smoothstep(60.,130.,dist))); } float steep=wN.y;
          vec3 col=vec3(.90,.925,.95); vec2 bump=vec2(0.);
          float nd=1./(1.+dist*dist*.0009);
          #ifdef NEAR
            vec2 uv=(p-nearBox.xy+1.)*nearBox.zw; vec4 w=texture2D(tSnow,uv+(vec2(vn(p*.55),vn(p*.55+31.))-.5)*nearBox.zw*3.); vec4 r=texture2D(tRun,uv);
            float groom=smoothstep(.35,.75,r.r+(vn(p*.7)-.5)*.35)*(1.-smoothstep(.1,.5,r.g)); float gro=groom*(1.-w.x)*(1.-w.z);
            // photographed snow: packed snow everywhere, lumps where it is cut up, single grains close to the eye
            float off=clamp((1.-gro)*(.30+w.z+w.w*.5+r.g*.5),0.,1.); vec3 g1=vec3(0.),g2=g1,g3=g1,g4=g1; if(dist<260.){ g1=texture2D(tN,p*.36).xyz-.5; g2=texture2D(tN,vec2(p.x*.6-p.y*.8,p.x*.8+p.y*.6)*.113+.3).xyz-.5; off=max(0.,off-.25)*1.33; if(off>0.) g3=texture2D(tNc,p*.47).xyz-.5; if(dist<16.) g4=texture2D(tNb,p*1.7).xyz-.5; }
            bump+=(g1.xy*.72+g2.xy*.62)*nd*(1.-w.x*.8)+g3.xy*.62*off*nd+g4.xy*.55*smoothstep(16.,3.,dist)*(1.-w.x); col*=1.+(g1.z*.26+g2.z*.32+g3.z*.30*off+g4.z*.30*smoothstep(14.,3.,dist))*(1.-w.x*.7);
            // untouched snow: slow wind-made undulation. crust: hard little ridges.
            bump-=gn(p*.23)*.16*(1.-gro)*(1.-w.x)*smoothstep(700.,120.,dist); bump-=gn(vec2(p.x*.9+p.y*.5,p.y*.35))*(.10*w.y+.34*w.w)*(1.-gro);
            // groomer passes, 5.5 m wide, with fine corduroy you only see up close
            float lin=1.; float o=r.b+.25*sin(r.a*.05); float pass=abs(fract(o/5.5)-.5)*5.5; vec2 across=normalize(vec2(texture2D(tRun,uv+vec2(nearBox.z*2.,0)).b-r.b,texture2D(tRun,uv+vec2(0,nearBox.w*2.)).b-r.b)+1e-5);
            { vec2 e2=nearBox.zw*2.; vec2 ga=vec2(texture2D(tRun,uv+vec2(e2.x,0.)).b-texture2D(tRun,uv-vec2(e2.x,0.)).b,texture2D(tRun,uv+vec2(0.,e2.y)).b-texture2D(tRun,uv-vec2(0.,e2.y)).b)*.25; float gl=length(ga); lin=smoothstep(.80,.95,gl)*smoothstep(1.35,1.15,gl); } float px=max(fwidth(o),1e-4); float cord=sin(o*6.2832/.062)*smoothstep(.030,.010,px)*(.75+.5*vn(p*1.3)); bump+=across*cord*.17*gro*lin; bump+=across*(smoothstep(.16,0.,abs(pass-2.6))*.10*sign(fract(o/5.5)-.5))*gro*lin;
            col=mix(col,vec3(.91,.925,.945),gro*.8); col*=1.-.035*gro*(vn(vec2(o*.8,r.a*.05))); col=mix(col,vec3(.58,.72,.83)*(.92+.16*vn(p*1.7)),w.x*.85); col=mix(col,vec3(.78,.79,.78)*(.86+.22*vn(p*2.6)),w.z*.85); col=mix(col,vec3(.90,.91,.93),w.w*.6);
            gIce=w.x; gSpec=.05+.10*w.w+.10*w.z; bump*=1.-.75*w.x; bump-=gn(p*3.1)*.05*w.x;
            float sr=length(p-cameraPosition.xz); gSh=mix(1.,texture2D(tShade,uv).r,smoothstep(shR*.60,shR*.85,sr));
            vec3 n2=texture2D(tN2,uv).rgb; { vec2 ku=uv*kK.xy; float t0=texture2D(tK,ku).r, t1=texture2D(tK,ku+vec2(kK.z,0.)).r, t2=texture2D(tK,ku+vec2(0.,kK.w)).r; bump+=vec2(t1-t0,t2-t0)*mix(1.4,.5,gro)*(1.-w.x); col*=1.-.10*t0*(1.-gro); }
            float rk=max(smoothstep(.70,.60,steep+(vn(p*.35)-.5)*.16),smoothstep(.62,.86,n2.r+(vn(p*.6)-.5)*.6+(vn(p*2.3)-.5)*.35+(vn(p*9.)-.5)*.15)*(1.-gro));
            col=mix(col,col*vec3(.80,.80,.79),smoothstep(.05,.5,n2.g)*.6*(1.-gro)); gAO=mix(1.,.35+.65*skyAt(p),1.)*(1.-.35*smoothstep(.1,.7,n2.g)); gSh*=sunAt(p);
          #endif
          gN=normalize(wN+vec3(bump.x,0.,bump.y)*.35);
          if(rk>.01){ vec2 an=abs(wN.xz); float wx=smoothstep(.3,.7,an.x/(an.x+an.y+1e-4)); vec2 q1=vec2(p.x+p.y*.15,vW.y*1.1), q2=vec2(p.y-p.x*.15,vW.y*1.1); // rock seen from two sides, so it is never pulled long
            vec3 rd=mix(texture2D(tRD,q1*.13).rgb+texture2D(tRD,q1*.019+.2).rgb,texture2D(tRD,q2*.13).rgb+texture2D(tRD,q2*.019+.2).rgb,wx); rd*=.5; vec3 rock=rd*rd*1.25*vec3(.96,.99,1.04);
            vec3 r1=texture2D(tRN,q1*.13).xyz+texture2D(tRN,q1*.019+.2).xyz-1., r2=texture2D(tRN,q2*.13).xyz+texture2D(tRN,q2*.019+.2).xyz-1.; vec3 rb=mix(vec3(r1.x,r1.y,0.),vec3(0.,r2.y,r2.x),wx)*1.25*smoothstep(9000.,900.,dist);
            vec2 lq=vec2(dot(p,vec2(.021,.013)),vW.y*.030)+(vec2(vn(p*.013),vn(p*.013+19.))-.5)*1.1; float ledge=smoothstep(.38,.66,vn(lq)*.45+vn(lq*2.3+5.)*.33+vn(lq*6.1+2.)*.22); float k=rk*(1.-.85*ledge); col=mix(col,rock,k); wN=normalize(wN+rb*k); gN=mix(gN,wN,k); gSoft=1.-k; gSpec*=1.-k; }
          wN=normalize(wN+vec3(bump.x,0.,bump.y)); diffuseColor.rgb=col;`)
        .replace('#include <normal_fragment_maps>', 'normal=normalize((viewMatrix*vec4(wN,0.)).xyz);')
        .replace('#include <lights_lambert_pars_fragment>', '#include <lights_lambert_pars_fragment>\n' + THROUGH).replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.indirectDiffuse*=gAO;')
        .replace('#include <opaque_fragment>', /* glsl */`
          vec3 vd=normalize(cameraPosition-vW), hv=normalize(sunDir+vd); float lit=clamp(dot(reflectedLight.directDiffuse,vec3(.6)),0.,1.);
          float fres=pow(1.-max(dot(vd,wN),0.),4.); outgoingLight+=sunCol*lit*(gSpec*pow(max(dot(wN,hv),0.),24.)+gIce*(1.6*pow(max(dot(wN,hv),0.),140.)+.25*pow(max(dot(wN,hv),0.),14.)))+haze*fres*(.06+.55*gIce);
          outgoingLight+=vec3(.012,.035,.085)*(1.-lit)*gSoft;                          // blue from inside the snow where the sun does not reach
          { float back=max(dot(-vd,sunDir),0.), edge=1.-max(dot(vd,gN),0.); outgoingLight+=sunE*gS*gSoft*(.55*back*back*back*edge*edge+.10*edge*edge*edge)*vec3(1.,.95,.90); } // low sun coming through towards the eye
          #ifdef NEAR
            if(gS>.03) outgoingLight+=sunCol*gS*gSoft*glitter(vW.xz,wN,hv,dist)*(1.-.8*gIce);
          #endif
          outgoingLight=throughAir(outgoingLight,vW);
          #include <opaque_fragment>`); };
    m.customProgramCacheKey = () => 'snow' + kind; return m;
  }

  ground() {
    const b = this.box, D = this.D; this.rings = this.q.rings.map(([step, n, snap]) => new Ring(this, step, n, snap));
    // rest of the slope: 8 m grid, sampled from the same core
    const st = this.q.base, nx = Math.floor((b.x1 - b.x0) / st) + 1, nz = Math.floor((b.z1 - b.z0) / st) + 1, h = new Float32Array(nx * nz); for (let j = 0; j < nz; j += 40) { const m = Math.min(40, nz - j); h.set(this.core.patch(b.x0, b.z0 + j * st, st, nx, m), j * nx); } this.base = this.gridMesh(nx, nz, (i, j) => [b.x0 + i * st, h[j * nx + i], b.z0 + j * st], () => 1, this.snowMaterial('NEAR')); 
  }
  gridMesh(nx, nz, at, vis, mat) {
    void vis; const n = nx * nz, P = new Float32Array(n * 3), N = new Float32Array(n * 3), I = new Uint32Array((nx - 1) * (nz - 1) * 6); for (let j = 0, k = 0; j < nz; j++) for (let i = 0; i < nx; i++, k += 3) P.set(at(i, j), k);
    const st = P[3] - P[0], H = (i, j) => P[(Math.min(nz - 1, Math.max(0, j)) * nx + Math.min(nx - 1, Math.max(0, i))) * 3 + 1]; for (let j = 0, k = 0; j < nz; j++) for (let i = 0; i < nx; i++, k += 3) { const x = -(H(i + 1, j) - H(i - 1, j)) / (2 * st), z = -(H(i, j + 1) - H(i, j - 1)) / (2 * st), q = Math.hypot(x, 1, z); N[k] = x / q; N[k + 1] = 1 / q; N[k + 2] = z / q; }
    for (let j = 0, k = 0; j < nz - 1; j++) for (let i = 0; i < nx - 1; i++, k += 6) { const a = j * nx + i; I.set([a, a + nx, a + 1, a + 1, a + nx, a + nx + 1], k); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setIndex(new THREE.BufferAttribute(I, 1)); const G = new THREE.Group(); G.material = mat; for (const t of tiles(g, 900)) { const m = new THREE.Mesh(t, mat); m.receiveShadow = true; G.add(m); } this.scene.add(G); return G;
  }

  // the camera's own exposure: a slope that faces the sun would burn out, one that the light only grazes would go grey
  expose(cam, dt) { const d = this.eD ||= V(0, 0, 0), s = air.sunDir.value; cam.getWorldDirection(d); let q = 0; for (const r of [8, 22, 50]) { const x = cam.position.x + d.x * r, z = cam.position.z + d.z * r, a = this.y(x - 3, z) - this.y(x + 3, z), b = this.y(x, z - 3) - this.y(x, z + 3); q += Math.max(0, (a * s.x + 6 * s.y + b * s.z) / Math.hypot(a, b, 6)) * this.sunny(x, z) / 3; } const want = 1.3 / (1 + 1.95 * q); this.ex = this.ex ? this.ex + (want - this.ex) * Math.min(1, dt * 1.4) : want; return this.ex; }
  sunny(x, z) { const B = air.vBox.value; if (!this.sunMap) { const c = document.createElement('canvas'), n = c.width = c.height = 512, g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(this.view.V.sun.image, 0, 0, n, n); this.sunMap = g.getImageData(0, 0, n, n).data; } const i = Math.floor((x - B.x) * B.z * 512), j = Math.floor((z - B.y) * B.z * 512); return i < 0 || j < 0 || i > 511 || j > 511 ? 1 : this.sunMap[(j * 512 + i) * 4 + 1] / 255; }
  trees() { this.forest = new Forest(this.scene, this.view.V, this.view.trees, this.q); }

  buildings() { this.view.houses((x, z) => this.y(x, z), this.tex.walls); }
  // an inflated arch with the park's name over the way in
  gates() { this.posts = []; const R = this.D.M.runs.filter(r => r.col === 'park' || r.ref === 'snowpark'); if (!R.length) return; const K = new Kit(), cell = 128, c = document.createElement('canvas'); c.width = 1024; c.height = R.length * cell; const g = c.getContext('2d'); g.textAlign = 'center'; g.textBaseline = 'middle'; const P = [], U = [], I = [], N = [];
    R.forEach((r, i) => { g.fillStyle = '#15181c'; g.fillRect(0, i * cell, 1024, cell); g.fillStyle = '#fff'; let f = 92; do g.font = `900 ${f}px Archivo, Arial, sans-serif`; while (g.measureText(r.name.toUpperCase()).width > 960 && --f > 20); g.fillText(r.name.toUpperCase(), 512, (i + .54) * cell); const e = Math.min((r.go > 1 ? r.go : 0) + 4, r.line.length - 3), [x, z] = r.line[e], [x2, z2] = r.line[e + 2], l = Math.hypot(x2 - x, z2 - z), dx = (x2 - x) / l, dz = (z2 - z) / l, w = Math.min(r.w, 10), at = (a, o = 0) => [x - dz * a + dx * o, z + dx * a + dz * o], y0 = Math.min(this.y(...at(w)), this.y(...at(-w))), H = 6.2, pts = []; for (const [a, h] of [[-w, -.6], [-w, 2.4], [-w * .93, 4.3], [-w * .74, 5.6], [-w * .45, H], [0, H + .05], [w * .45, H], [w * .74, 5.6], [w * .93, 4.3], [w, 2.4], [w, -.6]]) pts.push([at(a)[0], y0 + h, at(a)[1]]); K.pipe(pts, .55, 0xe8590c, 16, 60); for (const s of [-w, w]) this.posts.push(at(s)); const bw = Math.min(w * .78, 5.2), bh = bw * 2 / 8;
      for (const s of [-1, 1]) { const b = P.length / 3; for (const [a, h] of [[-1, 0], [1, 0], [1, 1], [-1, 1]]) { const [X, Z] = at(a * bw * -s, .62 * s); P.push(X, y0 + H - .55 - bh + bh * h, Z); N.push(dx * s, 0, dz * s); U.push((a + 1) / 2, 1 - (i + 1 - h) / R.length); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); } });
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); G.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); G.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); G.setIndex(I); const b = new THREE.Mesh(G, airy(new THREE.MeshLambertMaterial({ map: t, side: THREE.DoubleSide }))); b.frustumCulled = false; this.scene.add(b); squares(K.geo(), paint({ roughness: .55, metalness: 0 }), this.scene, 420, m => { m.castShadow = m.receiveShadow = true; return m; }); }
  features() { this.gates();
    const steel = airy(new THREE.MeshStandardMaterial({ color: 0xc2c8ce, roughness: .35, metalness: .85 })), deck = airy(new THREE.MeshStandardMaterial({ color: 0xd84a1b, roughness: .32 })), ply = paint({ color: 0xffffff, roughness: .8, metalness: 0, side: THREE.DoubleSide }), dark = airy(new THREE.MeshStandardMaterial({ color: 0x30343a, roughness: .8 })), bags = new Map(), add = (g, m) => { const o = new THREE.Object3D(); o.g = g; if (!bags.has(m)) bags.set(m, []); bags.get(m).push(o); return o; }, lip = airy(new THREE.MeshLambertMaterial({ color: 0x2f6fd0, side: THREE.DoubleSide, transparent: true, opacity: .55, depthWrite: false })), edge = airy(new THREE.MeshLambertMaterial({ color: 0xe2571a, side: THREE.DoubleSide, transparent: true, opacity: .6, depthWrite: false })), ease = (a, b, x) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
    for (const f of this.D.M.features) { const at = t => V(f.at[0] + f.dir[0] * t, 0, f.at[1] + f.dir[1] * t), side = V(-f.dir[1], 0, f.dir[0]);
      if (f.kind === 'kicker') { for (const s of [-1, 1]) for (const t of [-f.len, 0]) { const p = at(t).addScaledVector(side, s * (f.w / 2 + .9)), y = this.y(p.x, p.z), m = add(new THREE.CylinderGeometry(.025, .025, 1.5, 8), deck); m.position.set(p.x, y + .7, p.z); } if (f.ex > 0) for (const [t, m] of [[f.ex * .5, lip], [f.ex - .3, edge]]) { const g = new THREE.PlaneGeometry(1, 1, 14, 1), P = g.attributes.position; for (let i = 0; i < P.count; i++) { const p = at(t + (P.getY(i) > 0 ? .2 : 0)).addScaledVector(side, P.getX(i) * (f.w + 1.2)); P.setXYZ(i, p.x, this.y(p.x, p.z) + .04, p.z); } g.computeVertexNormals(); add(g, m); } // painted lip, and across the table where the landing starts
        const g = new THREE.PlaneGeometry(1, 1, 12, 1), P = g.attributes.position; for (let i = 0; i < P.count; i++) { const p = at(P.getY(i) > 0 ? -.02 : -.28).addScaledVector(side, P.getX(i) * f.w * .96); P.setXYZ(i, p.x, this.y(p.x, p.z) + .035, p.z); } g.computeVertexNormals(); add(g, lip); continue; }
      if (f.kind === 'pipe') { const d = f.w * .5 + f.h * 1.07; for (const s of [-1, 1]) { const n = Math.round(f.len / 2), P = [], I = []; for (let i = 0; i <= n; i++) { const t = 7 + (f.len - 13) * i / n; for (const o of [d + .12, d + .42]) { const p = at(t).addScaledVector(side, s * o); P.push(p.x, this.y(p.x, p.z) + .04, p.z); } if (i) { const a = i * 2 - 2; I.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); add(g, lip); for (const t of [6, f.len - 5]) { const p = at(t).addScaledVector(side, s * (d + 1.5)), m = add(new THREE.CylinderGeometry(.03, .03, 1.9, 8), deck); m.position.set(p.x, this.y(p.x, p.z) + .9, p.z); } } continue; } // the blue line along both lips
      const slide = u => f.h + (f.ex > 0 ? f.ex * 4 * u * (1 - u) : f.ex < 0 ? -f.ex * (ease(.22, .42, u) - ease(.60, .80, u)) : 0); const n = 24, pts = []; for (let i = 0; i <= n; i++) { const p = at(f.len * i / n); p.y = this.y(p.x, p.z) + slide(i / n) * Math.min(1, i / n * f.len + .02); pts.push(p); }
      if (f.kind === 'rail') { add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 32, .06, 8), steel); for (const i of [4, 9, 15, 20]) { const p = pts[i], h = p.y - this.y(p.x, p.z) + .5, m = add(new THREE.CylinderGeometry(.03, .03, h, 8), dark); m.position.set(p.x, p.y - h / 2, p.z); } }
      else { const P = [], I = []; pts.forEach((p, i) => { const low = this.y(p.x, p.z) - p.y - .45; for (const [s, y] of [[-1, low], [-1, 0], [1, 0], [1, low]]) { const q = p.clone().addScaledVector(side, s * f.w / 2); P.push(q.x, q.y + y, q.z); } if (i) { const a = (i - 1) * 4, b = i * 4; for (let k = 0; k < 3; k++) I.push(a + k, a + k + 1, b + k, b + k, a + k + 1, b + k + 1); } }); for (const [J, mt] of [[I.filter((_, i) => Math.floor(i / 6) % 3 === 1), deck], [I.filter((_, i) => Math.floor(i / 6) % 3 !== 1), ply]]) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(J); const h = g.toNonIndexed(); h.computeVertexNormals(); add(h, mt); } deck.side = THREE.DoubleSide; for (const s of [-1, 1]) add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => p.clone().addScaledVector(side, s * f.w / 2))), 32, .03, 6), steel); } }
    for (const [m, L] of bags) { const P = [], N = [], I = [], Cc = []; for (const o of L) { o.updateMatrix(); o.g.applyMatrix4(o.matrix); const a = o.g.attributes, b = P.length / 3; for (let i = 0; i < a.position.count; i++) { P.push(a.position.getX(i), a.position.getY(i), a.position.getZ(i)); N.push(a.normal.getX(i), a.normal.getY(i), a.normal.getZ(i)); if (m === ply) Cc.push(.27, .155, .075); } for (let i = 0, n = o.g.index ? o.g.index.count : a.position.count; i < n; i++) I.push(b + (o.g.index ? o.g.index.getX(i) : i)); o.g.dispose(); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); if (Cc.length) g.setAttribute('color', new THREE.Float32BufferAttribute(Cc, 3)); g.setIndex(I); const o = new THREE.Mesh(g, m); o.receiveShadow = true; o.castShadow = m !== lip && m !== edge; o.frustumCulled = false; this.scene.add(o); } // one mesh for each material
    // piste markers: Swiss runs are marked on both edges; run 8 is black, run 7 blue
    const pole = new THREE.CylinderGeometry(.022, .022, 2, 5, 1, true), n = [], mat = airy(new THREE.MeshLambertMaterial({ color: 0xffffff })), mk = c => airy(new THREE.MeshLambertMaterial({ color: c })); const by = { green: [], blue: [], red: [], black: [], yellow: [] }, B = this.D.M.near, G = this.D.groom, dg = (x, z) => G[Math.round((z - B.z0) / 2) * B.nx + Math.round((x - B.x0) / 2)] || 0;
    for (const r of this.D.M.runs) for (let i = 2; i < r.line.length - 1; i += 5) for (const s of [-1, 1]) { const [x, z] = r.line[i], [x2, z2] = r.line[i + 1], l = Math.hypot(x2 - x, z2 - z), w = s * (r.w + 2.5), X = x - (z2 - z) / l * w, Z = z + (x2 - x) / l * w; if (r.col !== 'yellow' && dg(X, Z) > 200) continue; if (r.col === 'park' || r.col === 'yellow' && s < 0) continue; by[r.col].push([X, Z, s]); }
    for (const [k, c] of [['green', 0x2b8a3e], ['blue', 0x1a5fc4], ['red', 0xc8202a], ['black', 0x15171a], ['yellow', 0xf2b705]]) for (const [g, m, y] of [[pole, mk(c), .9], [new THREE.CylinderGeometry(.027, .027, .35, 5, 1, true), mk(0xf26a1b), 1.72]]) { const P = by[k]; if (!P.length) continue; const M = new THREE.InstancedMesh(g, m, P.length), t = new THREE.Matrix4(); P.forEach(([x, z, s], i) => { if (y > 1 && s < 0) t.makeScale(0, 0, 0); else t.makeTranslation(x, this.y(x, z) + y, z); M.setMatrixAt(i, t); }); M.castShadow = true; M.frustumCulled = false; this.scene.add(M); } void n; void mat;
  }
  update(p, cam) { let hole = null; for (const r of this.rings) { r.follow(p.x, p.z); if (hole) r.mesh.material.userData.u.hole.value.copy(hole); hole = r.box; } this.base.material.userData.u.hole.value.copy(hole); this.forest.update(p); { const d = air.sunDir.value, r = this.sR ||= V(0, 0, 0), u = this.sU ||= V(0, 0, 0), t = 2 * this.q.shadowR / this.sun.shadow.mapSize.x; r.set(0, 1, 0).cross(d).normalize(); u.copy(d).cross(r).normalize(); const a = p.dot(r), b = p.dot(u); p = p.clone().addScaledVector(r, Math.round(a / t) * t - a).addScaledVector(u, Math.round(b / t) * t - b); } // in whole shadow pixels, or every edge shivers
    this.sun.target.position.copy(p); this.sun.position.copy(p).addScaledVector(air.sunDir.value, 340); void cam; }
}

class Ring { // a square of fine terrain that travels with the rider; only newly entered rows are sampled
  constructor(w, step, n, snap) { Object.assign(this, { w, step, n, snap, h: new Float32Array(n * n), P: new Float32Array(n * n * 3), N: new Float32Array(n * n * 3), box: new THREE.Vector4(), ox: 1e9, oz: 1e9 });
    const I = new Uint32Array((n - 1) ** 2 * 6); let k = 0; for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i; I.set([a, a + n, a + 1, a + 1, a + n, a + n + 1], k); k += 6; }
    const g = this.g = new THREE.BufferGeometry(); g.setIndex(new THREE.BufferAttribute(I, 1)); for (const [a, b] of [['position', this.P], ['normal', this.N]]) { const t = new THREE.BufferAttribute(b, 3); t.setUsage(THREE.DynamicDrawUsage); g.setAttribute(a, t); }
    this.mesh = new THREE.Mesh(g, w.snowMaterial('NEAR')); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; w.scene.add(this.mesh); }
  follow(x, z) { const { step, n, snap, w } = this, b = w.box, half = (n - 1) * step / 2, sn = (v, o, hi) => Math.max(0, Math.min(Math.floor((hi - o - 2 * half) / snap) * snap, Math.round((v - half - o) / snap) * snap)) + o, ox = sn(x, b.x0, b.x1), oz = sn(z, b.z0, b.z1); if (ox === this.ox && oz === this.oz) return;
    const di = Math.round((ox - this.ox) / step), dj = Math.round((oz - this.oz) / step), h = this.h; this.ox = ox; this.oz = oz;
    const fill = (i0, j0, ni, nj) => { if (ni <= 0 || nj <= 0) return; const s = w.core.patch(ox + i0 * step, oz + j0 * step, step, ni, nj); for (let j = 0; j < nj; j++) h.set(s.subarray(j * ni, j * ni + ni), (j0 + j) * n + i0); };
    if (Math.abs(di) >= n || Math.abs(dj) >= n) fill(0, 0, n, n); else { const J = dj > 0 ? [...Array(n).keys()] : [...Array(n).keys()].reverse(); for (const j of J) { const s = j + dj; if (s < 0 || s >= n) continue; const a = Math.max(0, di), e = Math.min(n, n + di); h.copyWithin(j * n + a - di, s * n + a, s * n + e); } if (dj > 0) fill(0, n - dj, n, dj); if (dj < 0) fill(0, 0, n, -dj); if (di > 0) fill(n - di, 0, di, n); if (di < 0) fill(0, 0, -di, n); }
    const { P, N } = this, c = Math.round(snap / step), S = 1 / (2 * step), H = (i, j) => h[(j < 0 ? 0 : j >= n ? n - 1 : j) * n + (i < 0 ? 0 : i >= n ? n - 1 : i)];
    for (let j = 0, k = 0, q = 0; j < n; j++) for (let i = 0; i < n; i++, k++, q += 3) { let y = h[k]; const ei = i === 0 || i === n - 1, ej = j === 0 || j === n - 1; if (ei && j % c) { const a = j - j % c, t = (j % c) / c; y = h[a * n + i] * (1 - t) + h[Math.min(n - 1, a + c) * n + i] * t; } else if (ej && i % c) { const a = i - i % c, t = (i % c) / c; y = h[j * n + a] * (1 - t) + h[j * n + Math.min(n - 1, a + c)] * t; }
      P[q] = ox + i * step; P[q + 1] = y; P[q + 2] = oz + j * step; const X = -(H(i + 1, j) - H(i - 1, j)) * (ei ? 2 * S : S), Z = -(H(i, j + 1) - H(i, j - 1)) * (ej ? 2 * S : S), l = 1 / Math.sqrt(X * X + Z * Z + 1); N[q] = X * l; N[q + 1] = l; N[q + 2] = Z * l; }
    this.g.attributes.position.needsUpdate = this.g.attributes.normal.needsUpdate = true; this.box.set(ox, oz, ox + (n - 1) * step, oz + (n - 1) * step); }
}

export function airy(m, on = { value: 1 }) { m.userData.air = on; m.onBeforeCompile = s => { Object.assign(s.uniforms, air, { airOn: on }); s.vertexShader = 'varying vec3 vW;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 w=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nw=instanceMatrix*w;\n#endif\nvW=(modelMatrix*w).xyz; }'); s.fragmentShader = '#define STANDS_OUT\nvarying vec3 vW; uniform float airOn;\n' + AIR + s.fragmentShader.replace('#include <opaque_fragment>', 'if(airOn>.5) outgoingLight=throughAir(outgoingLight,vW);\n#include <opaque_fragment>'); }; return m; }

export async function loadTextures(aniso) { const f = async (u, srgb) => { const t = new THREE.Texture(await loadImg(shared(u))); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; }; const wall = async () => { const i = await loadImg(shared('walls.jpg')), c = document.createElement('canvas'), n = i.height / 512; c.width = 512; c.height = i.height; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(i, 0, 0); const t = new THREE.DataArrayTexture(new Uint8Array(g.getImageData(0, 0, 512, i.height).data.buffer), 512, 512, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true; return t; };
  const [walls, snow, grain, lumps, rockN, rockD, cliff] = await Promise.all([wall(), f('snow_a.jpg'), f('snow_b.jpg'), f('snow_c.jpg'), f('rock_n.jpg'), f('rock_d.jpg'), f('cliff.jpg')]); air.tW.value = walls; return { walls, snow, grain, lumps, rockN, rockD, cliff }; }
