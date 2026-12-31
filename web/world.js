// Everything you can see that is not the rider: terrain, snow, trees, buildings, park features, sky.
import * as THREE from 'three';
import { air, AIR, NOISE } from './air.js'; import { View } from './view.js'; import { Forest } from './trees.js'; import { tiles } from './lod.js'; import { unpack } from './ground.js'; import { file, shared } from './resorts.js'; export { air };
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
  light(name) { // Sun as seen from Zermatt (46.0 N) on 1 March: hour -> azimuth and height
    const L = { morning: [10.2, 1], afternoon: [14.3, 1], golden: [17.1, 1] }[name], hr = (L[0] - 12.68) * 15 * Math.PI / 180, dec = -7.7 * Math.PI / 180, la = 46 * Math.PI / 180, alt = Math.asin(Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(hr)), az = Math.atan2(-Math.sin(hr), Math.tan(dec) * Math.cos(la) - Math.sin(la) * Math.cos(hr));
    const d = air.sunDir.value.set(Math.sin(az) * Math.cos(alt), Math.sin(alt), -Math.cos(az) * Math.cos(alt)), low = THREE.MathUtils.clamp(1 - Math.sin(alt) / .5, 0, 1); this.sunAlt = alt;
    const c = new THREE.Color().setRGB(1, 1 - .10 * low - .30 * low ** 4, 1 - .16 - .28 * low - .30 * low ** 4); this.sun.color.copy(c); this.sun.intensity = 4.4 - 1.0 * low ** 3; air.sunCol.value.copy(c).multiplyScalar(1.5);
    this.hemi.color.setRGB(.42, .60, .95); this.hemi.groundColor.setRGB(.62, .70, .84); this.hemi.intensity = 1.25 - .35 * low ** 2; air.haze.value.setRGB(.50 + .16 * low ** 3, .64 - .02 * low ** 3, .86 - .16 * low ** 3).multiplyScalar(.86);
    const u = this.skyMesh.material.uniforms; u.zen.value.setRGB(.022, .105, .42); u.hor.value.setRGB(.46 + .30 * low ** 3, .63 + .02 * low ** 3, .86 - .22 * low ** 3); air.sunE.value.copy(this.sun.color).multiplyScalar(this.sun.intensity / Math.PI); air.skyU.value.copy(this.hemi.color).multiplyScalar(this.hemi.intensity / Math.PI); air.skyG.value.copy(this.hemi.groundColor).multiplyScalar(this.hemi.intensity / Math.PI); air.sunPick.value.set(+(name === 'morning'), +(name === 'afternoon'), +(name === 'golden')); this.bakeShade(); void d;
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
    m.onBeforeCompile = s => { Object.assign(s.uniforms, air, m.userData.u, { tSnow: { value: self.tSnow }, tRun: { value: self.tRun }, tShade: { value: self.tShade }, tHN: { value: self.tHN }, tN2: { value: self.view.V.near2 }, tK: { value: self.view.V.tracks }, kK: { value: new THREE.Vector4(1, self.D.M.near.nz / self.D.M.near.nx * self.view.V.tracks.image.width / self.view.V.tracks.image.height, 1 / self.view.V.tracks.image.width, 1 / self.view.V.tracks.image.height) }, tCl: { value: self.tex.cliff }, tN: { value: self.tex.snow }, tRN: { value: self.tex.rockN }, tRD: { value: self.tex.rockD }, nearBox: { value: new THREE.Vector4(b.x0, b.z0, 1 / (b.x1 - b.x0 + 2), 1 / (b.z1 - b.z0 + 2)) }, shR: { value: self.q.shadowR } });
      s.vertexShader = 'varying vec3 vW,vN;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz; vN=normal;');
      s.fragmentShader = `#define ${kind}\nvarying vec3 vW,vN; uniform vec4 hole,nearBox; uniform sampler2D tSnow,tRun,tShade,tN,tRN,tRD,tHN,tN2,tK,tCl; uniform vec4 kK; uniform float shR; ${AIR}${NOISE}\nfloat gSpec=0.,gIce=0.,gSh=1.,gAO=1.; vec3 wN;\n` + s.fragmentShader
        .replace('#include <color_fragment>', /* glsl */`
          if(vW.x>hole.x&&vW.x<hole.z&&vW.z>hole.y&&vW.z<hole.w) discard;
          float dist=length(vW-cameraPosition); wN=normalize(vN); vec2 p=vW.xz; { vec2 h=(texture2D(tHN,(p-nearBox.xy+1.)*nearBox.zw).xy-.5)*2.; wN=normalize(mix(wN,vec3(h.x,sqrt(max(.02,1.-dot(h,h))),h.y),smoothstep(60.,130.,dist))); } float steep=wN.y;
          vec3 col=vec3(.90,.925,.95); vec2 bump=vec2(0.);
          float nd=1./(1.+dist*dist*.0009);
          #ifdef NEAR
            vec2 uv=(p-nearBox.xy+1.)*nearBox.zw; vec4 w=texture2D(tSnow,uv+(vec2(vn(p*.55),vn(p*.55+31.))-.5)*nearBox.zw*3.); vec4 r=texture2D(tRun,uv);
            float groom=smoothstep(.35,.75,r.r+(vn(p*.7)-.5)*.35)*(1.-smoothstep(.1,.5,r.g)); float gro=groom*(1.-w.x)*(1.-w.z);
            vec3 g1=texture2D(tN,p*.37).xyz*2.-1., g2=texture2D(tN,p*1.9+.3).xyz*2.-1.;
            bump+=(g1.xy*vec2(1,-1)*.16*(.25+w.z*1.6+w.w*.7+r.g*.9)+g2.xy*vec2(1,-1)*.20*(.45+w.z+.4*w.w))*nd;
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
          if(rk>.01){ vec2 q=vec2(dot(p,vec2(.8,.6)),vW.y*1.1); vec3 rd=texture2D(tRD,q*.031).rgb*.6+texture2D(tRD,q*.0047+.2).rgb*.6; float lum=dot(rd,vec3(.33)); vec3 rock=mix(vec3(lum),rd,.35)*vec3(1.05,1.02,1.); vec3 rn=texture2D(tRN,q*.031).xyz*2.-1.+(texture2D(tRN,q*.0047).xyz*2.-1.); bump+=rn.xy*.35*rk*smoothstep(9000.,900.,dist); vec2 lq=vec2(dot(p,vec2(.021,.013)),vW.y*.030)+(vec2(vn(p*.013),vn(p*.013+19.))-.5)*1.1; float ledge=smoothstep(.38,.66,vn(lq)*.45+vn(lq*2.3+5.)*.33+vn(lq*6.1+2.)*.22); col=mix(col,rock*1.15,rk*(1.-.85*ledge)); }
          wN=normalize(wN+vec3(bump.x,0.,bump.y)); diffuseColor.rgb=col;`)
        .replace('#include <normal_fragment_maps>', 'normal=normalize((viewMatrix*vec4(wN,0.)).xyz);')
        .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse*=gSh; reflectedLight.indirectDiffuse*=gAO;')
        .replace('#include <opaque_fragment>', /* glsl */`
          vec3 vd=normalize(cameraPosition-vW), hv=normalize(sunDir+vd); float lit=clamp(dot(reflectedLight.directDiffuse,vec3(.6)),0.,1.);
          float fres=pow(1.-max(dot(vd,wN),0.),4.); outgoingLight+=sunCol*lit*(gSpec*pow(max(dot(wN,hv),0.),24.)+gIce*(1.6*pow(max(dot(wN,hv),0.),140.)+.25*pow(max(dot(wN,hv),0.),14.)))+haze*fres*(.06+.55*gIce);
          outgoingLight+=vec3(.02,.05,.10)*(1.-lit);                                  // light carried through the snow
          #ifdef NEAR
            if(dist<46.){ for(int k=0;k<2;k++){ float sc=k==0?60.:26.; vec2 g=p*sc, id=floor(g); float hh=h21(id+float(k)*71.); vec3 fn=normalize(vec3(h21(id+3.1)-.5,.55,h21(id+9.7)-.5)); float gl=pow(max(dot(fn,hv),0.),420.); vec2 f=fract(g)-.5; float dotm=smoothstep(.30,.05,length(f)); outgoingLight+=sunCol*gl*dotm*lit*(k==0?7.:9.)*step(.62,hh)*(k==0?smoothstep(12.,3.,dist):smoothstep(46.,14.,dist)*smoothstep(3.,8.,dist)); } }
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

  trees() { this.forest = new Forest(this.scene, this.view.V, this.view.trees, this.q); }

  buildings() { this.view.houses((x, z) => this.y(x, z)); }
  features() {
    const steel = airy(new THREE.MeshStandardMaterial({ color: 0xc2c8ce, roughness: .35, metalness: .85 })), deck = airy(new THREE.MeshStandardMaterial({ color: 0xd84a1b, roughness: .5 })), dark = airy(new THREE.MeshStandardMaterial({ color: 0x30343a, roughness: .8 })), bags = new Map(), add = (g, m) => { const o = new THREE.Object3D(); o.g = g; if (!bags.has(m)) bags.set(m, []); bags.get(m).push(o); return o; }, lip = airy(new THREE.MeshLambertMaterial({ color: 0x2f6fd0, side: THREE.DoubleSide, transparent: true, opacity: .55, depthWrite: false }));
    for (const f of this.D.M.features) { const at = t => V(f.at[0] + f.dir[0] * t, 0, f.at[1] + f.dir[1] * t), side = V(-f.dir[1], 0, f.dir[0]);
      if (f.kind === 'kicker') { for (const s of [-1, 1]) for (const t of [-f.len, 0]) { const p = at(t).addScaledVector(side, s * (f.w / 2 + .9)), y = this.y(p.x, p.z), m = add(new THREE.CylinderGeometry(.025, .025, 1.5, 8), deck); m.position.set(p.x, y + .7, p.z); } // painted lip
        const g = new THREE.PlaneGeometry(1, 1, 12, 1), P = g.attributes.position; for (let i = 0; i < P.count; i++) { const p = at(P.getY(i) > 0 ? -.02 : -.28).addScaledVector(side, P.getX(i) * f.w * .96); P.setXYZ(i, p.x, this.y(p.x, p.z) + .035, p.z); } g.computeVertexNormals(); add(g, lip); continue; }
      const n = 16, pts = []; for (let i = 0; i <= n; i++) { const p = at(f.len * i / n); p.y = this.y(p.x, p.z) + f.h * Math.min(1, i / n * f.len / 1 + .02); pts.push(p); }
      if (f.kind === 'rail') { add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 16, .06, 8), steel); for (const i of [3, 8, 13]) { const p = pts[i], m = add(new THREE.CylinderGeometry(.03, .03, 1.2, 8), dark); m.position.set(p.x, p.y - .62, p.z); } }
      else { const P = [], I = []; pts.forEach((p, i) => { for (const [s, y] of [[-1, -.9], [-1, 0], [1, 0], [1, -.9]]) { const q = p.clone().addScaledVector(side, s * f.w / 2); P.push(q.x, q.y + y, q.z); } if (i) { const a = (i - 1) * 4, b = i * 4; for (let k = 0; k < 3; k++) I.push(a + k, a + k + 1, b + k, b + k, a + k + 1, b + k + 1); } }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); const h = g.toNonIndexed(); h.computeVertexNormals(); deck.side = THREE.DoubleSide; add(h, deck); for (const s of [-1, 1]) add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => p.clone().addScaledVector(side, s * f.w / 2))), 16, .03, 6), steel); } }
    for (const [m, L] of bags) { const P = [], N = [], I = []; for (const o of L) { o.updateMatrix(); o.g.applyMatrix4(o.matrix); const a = o.g.attributes, b = P.length / 3; for (let i = 0; i < a.position.count; i++) { P.push(a.position.getX(i), a.position.getY(i), a.position.getZ(i)); N.push(a.normal.getX(i), a.normal.getY(i), a.normal.getZ(i)); } for (let i = 0, n = o.g.index ? o.g.index.count : a.position.count; i < n; i++) I.push(b + (o.g.index ? o.g.index.getX(i) : i)); o.g.dispose(); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(I); const o = new THREE.Mesh(g, m); o.receiveShadow = true; o.castShadow = m !== lip; o.frustumCulled = false; this.scene.add(o); } // one mesh for each material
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

export function airy(m, on = { value: 1 }) { m.userData.air = on; m.onBeforeCompile = s => { Object.assign(s.uniforms, air, { airOn: on }); s.vertexShader = 'varying vec3 vW;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 w=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nw=instanceMatrix*w;\n#endif\nvW=(modelMatrix*w).xyz; }'); s.fragmentShader = 'varying vec3 vW; uniform float airOn;\n' + AIR + s.fragmentShader.replace('#include <opaque_fragment>', 'if(airOn>.5) outgoingLight=throughAir(outgoingLight,vW);\n#include <opaque_fragment>'); }; return m; }

export async function loadTextures(aniso) { const f = async (u, srgb) => { const t = new THREE.Texture(await loadImg(shared(u))); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; }; const [snow, rockN, rockD, cliff] = await Promise.all([f('snow_n2.jpg'), f('rock_n.jpg'), f('rock_d.jpg', 1), f('cliff.jpg')]); return { snow, rockN, rockD, cliff }; }
