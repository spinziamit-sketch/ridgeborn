// Everything beyond the slope: the real mountains, forests and houses of the valley, measured, not modelled by hand.
import * as THREE from 'three';
import { tiles } from './lod.js'; import { squares } from './parts.js'; import { AIR, air, NOISE } from './air.js';
import { file, shared, resort } from './resorts.js';
const url = u => /^tree_/.test(u) ? shared(u) : file(u);
async function pixels(u) { const m = await createImageBitmap(await (await fetch(url(u))).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = new OffscreenCanvas(m.width, m.height), g = c.getContext('2d', { willReadFrequently: true, colorSpace: 'srgb' }); g.drawImage(m, 0, 0); const d = g.getImageData(0, 0, m.width, m.height).data, n = m.width * m.height, o = new Uint8Array(n * 3); m.close(); for (let i = 0, a = 0, b = 0; i < n; i++, a += 4, b += 3) { o[b] = d[a]; o[b + 1] = d[a + 1]; o[b + 2] = d[a + 2]; } return o; }
let held = {}; const json = async u => { const at = url('v.json'); if (held.at !== at) held = { at, J: fetch(at).then(r => r.json()) }; const J = await held.J; return u === 'v.json' ? J : J[u]; }; // all the small lists of a resort travel in one file
// n numbers, w bytes each, stored byte plane by byte plane; `delta` = differences from the one before
function column(b, at, n, w, delta) { const o = new Int32Array(n); for (let i = 0; i < n; i++) { let v = 0; for (let k = 0; k < w; k++) v |= b[at + k * n + i] << (8 * k); o[i] = v; } if (delta) for (let i = 0, p = 0; i < n; i++) { const v = o[i]; p += v & 1 ? -((v + 1) >>> 1) : v >>> 1; o[i] = p; } return o; }

export async function loadView(phone, tick) {
  const s = phone ? 's' : '', T = async (u, srgb, aniso = 8, fmt) => { const m = await createImageBitmap(await (await fetch(url(u))).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), t = new THREE.Texture(m); if (fmt) t.format = fmt; t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; t.onUpdate = () => { t.onUpdate = null; }; return t; };
  const mesh = async (n, k) => { const [J, b] = await Promise.all([json(`v_${n}_m${k}.json`), pixels(`v_${n}_m${k}.png`)]), v = J.verts, f = J.tris * 3, x = column(b, 0, v, 2, 1), z = column(b, v * 2, v, 2, 1), y = column(b, v * 4, v, 2, 1), P = new Float32Array(v * 3); for (let i = 0; i < v; i++) { P[i * 3] = J.x0 + x[i] * J.step; P[i * 3 + 1] = y[i] / 8 - 200; P[i * 3 + 2] = J.z0 + z[i] * J.step; } return { ...J, P, I: new Uint32Array(column(b, v * 6, f, 3, 1).buffer) }; };
  const V = {}, go = (k, p) => p.then(r => { V[k] = r; tick(); });
  await Promise.all([go('frame', json('v.json')), go('far', mesh('far', s)), go('out', mesh('out', '')), go('farC', T(`v_far_c${s}.webp`, 1)), go('farN', T(`v_far_n${s}.webp`)), go('midC', T(`v_mid_c${s}.webp`, 1)), go('midN', T(`v_mid_n${s}.webp`)), go('outC', T('v_out_c.webp', 1, 2)), go('outN', T('v_out_n.webp', 0, 2)), go('sun', T('v_sun.webp', 0, 1)), go('near2', T('near2.webp', 0, 4)),
    go('treeC', T(`tree_c${s}.webp`, 1, 2)), go('treeN', T(`tree_n${s}.webp`, 0, 2)), go('tracks', T(`tracks${s}.jpg`, 0, 8, THREE.RedFormat)), go('trees', Promise.all([json('v_trees.json'), pixels('v_trees.png')])), go('houses', Promise.all([json('v_bld.json'), pixels('v_bld.png')]))]);
  { const [J, b] = V.trees, n = J.n, x = column(b, 0, n, 2), z = column(b, n * 2, n, 2), y = column(b, n * 4, n, 2), h = column(b, n * 6, n, 1), L = V.list = { n, x: new Float32Array(n), y: new Float32Array(n), z: new Float32Array(n), h: new Float32Array(n) }; for (let i = 0; i < n; i++) { L.x[i] = J.x0 + x[i] / 4; L.z[i] = J.z0 + z[i] / 4; L.y[i] = J.y0 + y[i] / 8; L.h[i] = h[i] / 5; } }
  { const [J, b] = V.houses, n = J.n, x = column(b, 0, n, 3, 1), z = column(b, n * 3, n, 3, 1), y = column(b, n * 6, n, 2, 1), k = column(b, n * 8, n, 1), P = new Float32Array(n * 3); for (let i = 0; i < n; i++) { P[i * 3] = J.x0 + x[i] / 8; P[i * 3 + 1] = J.y0 + y[i] / 8; P[i * 3 + 2] = J.z0 + z[i] / 8; } V.town = { n, P, k }; }
  return V;
}
// things to run into: trees and pylons as posts, house walls as walls. Returns [posts, walls (x0 z0 x1 z1 ...)]
export function obstacles(V, box) {
  const o = [], w = [], L = V.list, { P, n, k } = V.town, seen = new Set(), inn = (x, z) => x > box.x0 + 4 && z > box.z0 + 4 && x < box.x1 - 4 && z < box.z1 - 4; for (let i = 0; i < L.n; i++) if (inn(L.x[i], L.z[i])) o.push([L.x[i], L.z[i], L.h[i]]);
  for (let i = 0; i < n; i += 3) { if (k[i] >> 6) continue; let a = i * 3, b = a, d = 0; for (let e = 0; e < 3; e++) { const p = (i + e) * 3, q = (i + (e + 1) % 3) * 3, l = Math.hypot(P[p] - P[q], P[p + 2] - P[q + 2]); if (l > d) { d = l; a = p; b = q; } } if (d < .12 || !inn(P[a], P[a + 2]) || !inn(P[b], P[b + 2])) continue; const u = `${P[a]},${P[a + 2]}`, v = `${P[b]},${P[b + 2]}`, c = u < v ? u + '|' + v : v + '|' + u; if (seen.has(c)) continue; seen.add(c); w.push(P[a], P[a + 2], P[b], P[b + 2]); }
  return [o, w];
}
// which 2 m squares of the area are under a roof: nobody is ever put down there
export function roofs(V, b) {
  const { P, n, k } = V.town, o = new Uint8Array(b.nx * b.nz); for (let i = 0; i < n; i += 3) { if (!(k[i] >> 6)) continue; const X = [0, 1, 2].map(e => (P[(i + e) * 3] - b.x0) / 2), Z = [0, 1, 2].map(e => (P[(i + e) * 3 + 2] - b.z0) / 2), x1 = Math.min(b.nx - 1, Math.ceil(Math.max(...X))), z1 = Math.min(b.nz - 1, Math.ceil(Math.max(...Z))), d = (X[1] - X[0]) * (Z[2] - Z[0]) - (X[2] - X[0]) * (Z[1] - Z[0]); if (Math.abs(d) < 1e-6) continue; for (let z = Math.max(0, Math.floor(Math.min(...Z))); z <= z1; z++) for (let x = Math.max(0, Math.floor(Math.min(...X))); x <= x1; x++) { const u = ((x - X[0]) * (Z[2] - Z[0]) - (X[2] - X[0]) * (z - Z[0])) / d, v = ((X[1] - X[0]) * (z - Z[0]) - (x - X[0]) * (Z[1] - Z[0])) / d; if (u >= -.05 && v >= -.05 && u + v <= 1.05) o[z * b.nx + x] = 1; } } return o;
}

export class View {
  constructor(scene, V, tex, y0) { this.scene = scene; this.V = V; this.trees = V.list; const F = V.frame; Object.assign(air, { vSun: { value: V.sun }, vSkyT: { value: V.farN }, vBox: { value: new THREE.Vector3(F.far.x0, F.far.z0, 1 / F.far.size) } }); this.mountains(tex, y0); }
  mountains(tex, y0) {
    const V = this.V, F = V.frame, mk = (g, kind, C, N, B) => { const G = new THREE.BufferGeometry(); for (let i = 1; i < g.P.length; i += 3) g.P[i] -= y0; G.setAttribute('position', new THREE.BufferAttribute(g.P, 3)); G.setIndex(new THREE.BufferAttribute(g.I, 1));
      const m = new THREE.ShaderMaterial({ defines: { [kind]: 1 }, uniforms: { ...air, tC: { value: C }, tN: { value: N }, box: { value: new THREE.Vector3(B.x0, B.z0, 1 / B.size) }, mC: { value: V.midC }, mN: { value: V.midN }, mBox: { value: new THREE.Vector3(F.mid.x0, F.mid.z0, 1 / F.mid.size) }, rD: { value: tex.rockD }, rN: { value: tex.rockN }, tCl: { value: tex.cliff } },
        vertexShader: 'varying vec3 vW; void main(){ vW=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }',
        fragmentShader: /* glsl */`varying vec3 vW; uniform sampler2D tC,tN,mC,mN,rD,rN,tCl; uniform vec3 box,mBox; ${AIR}${NOISE}
        void main(){ vec2 p=vW.xz, u=(p-box.xy)*box.z; float dist=length(vW-cameraPosition); vec3 a=texture2D(tC,u).rgb, n3=texture2D(tN,u).xyz; float sh=1.;
          #ifdef FAR
            vec2 m=(p-mBox.xy)*mBox.z, e=min(m,1.-m); float k=smoothstep(.0,.03,min(e.x,e.y)); if(k>0.){ a=mix(a,texture2D(mC,m).rgb,k); n3=mix(n3,texture2D(mN,m).xyz,k); }
            sh=sunAt(p);
          #endif
          vec2 q=(n3.xy-.5)*2.; float ao=n3.z; float ny=sqrt(max(.02,1.-dot(q,q)));
          float wall=smoothstep(.80,.60,ny)*smoothstep(16000.,9000.,dist);
          if(wall>0.){ vec3 lo=texture2D(tC,u,3.).rgb;
            #ifdef FAR
              if(k>0.) lo=mix(lo,texture2D(mC,m,3.5).rgb,k);
            #endif
            float f=smoothstep(.22,.80,dot(lo,vec3(.33))); vec2 aq=abs(q); float wx=smoothstep(.35,.65,aq.x/(aq.x+aq.y+1e-4)); vec2 w1=vec2(p.x+p.y*.15,vW.y), w2=vec2(p.y-p.x*.15,vW.y); // two side views
            vec3 A=mix(texture2D(tCl,w1*.0105).rgb,texture2D(tCl,w2*.0105).rgb,wx), B=mix(texture2D(tCl,w1*.0027+.4).rgb,texture2D(tCl,w2*.0027+.4).rgb,wx), E=dist<2600.?mix(texture2D(tCl,w1*.048).rgb,texture2D(tCl,w2*.048).rgb,wx):vec3(.5);
            float rough=A.r*.5+B.r*.35+B.g*.35+A.g*.2+(E.r-.5)*.3, led=A.b*.45+B.b*.55+(E.b-.5)*.25; float sn=smoothstep(-.05,.05,f-(1.-led)*.75-.10); vec3 rk=mix(vec3(.17,.155,.14),min(lo,vec3(.30)),.45)*(.30+1.05*rough); vec3 st=mix(rk,vec3(.86,.885,.915),sn); a=mix(a,st,wall*.88);
            q+=vec2((A.r-.5)*.5+(B.g-.5)*.4)*vec2(sign(q.x)*wx,sign(q.y)*(1.-wx))*wall; ny=mix(ny,ny*(.6+.8*led),wall*.6); }
          float lum=dot(a,vec3(.3,.5,.2)), bare=1.-smoothstep(.34,.62,lum), close=smoothstep(3800.,500.,dist);
          if(close>0.){ vec2 rn=texture2D(rN,p*.021).xy-.5; float d1=dot(texture2D(rD,p*.03).rgb,vec3(.33)); d1*=d1; a*=mix(1.,.55+d1*2.6,close*bare*(1.-wall)*.8); q+=rn*.8*close*bare*(1.-wall); q+=gn(p*.021)*.035*(1.-bare)*close; }
          vec3 N=normalize(vec3(q.x,ny,q.y)); float nl=max(dot(N,sunDir),0.);
          vec3 sun=sunE*nl*sh, sky=mix(skyG,skyU,.5*N.y+.5)*(.18+.82*ao)+sunE*(1.-ao)*.20*max(sunDir.y,.1);
          vec3 c=a*(sun+sky); vec3 vd=normalize(cameraPosition-vW), hv=normalize(sunDir+vd); c+=sunE*sh*(1.-bare)*step(.001,nl)*.045*pow(max(dot(N,hv),0.),18.);
          c+=vec3(.012,.03,.065)*(1.-bare)*(1.-nl*sh);
          gl_FragColor=vec4(throughAir(c,vW),1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }` });
      const o = new THREE.Group(); for (const t of tiles(G, kind === 'FAR' ? 2600 : 9000)) o.add(new THREE.Mesh(t, m)); this.scene.add(o); return o; };
    this.far = mk(V.far, 'FAR', V.farC, V.farN, F.far); this.out = mk(V.out, 'OUT', V.outC, V.outN, V.out);
  }
  houses(ground, walls) {
    const { n, P, k } = this.V.town, K = new Float32Array(n * 2), G = new Float32Array(n), g = new THREE.BufferGeometry(); for (let i = 0; i < n; i++) { G[i] = ground(P[i * 3], P[i * 3 + 2]); K[i * 2] = k[i] >> 6; K[i * 2 + 1] = (k[i] & 63); }
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('iK', new THREE.BufferAttribute(K, 2)); g.setAttribute('gy', new THREE.BufferAttribute(G, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    const m = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { ...air, timber: { value: resort.timber ?? .35 }, tW: { value: walls } }, vertexShader: 'attribute vec2 iK; attribute float gy; varying float vG; varying vec2 vK; varying vec3 vW,vN2; void main(){ vG=gy; vK=iK; vW=position; vN2=normal; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }',
      fragmentShader: /* glsl */`varying float vG; uniform float timber; varying vec2 vK; varying vec3 vW,vN2; uniform highp sampler2DArray tW; ${AIR}${NOISE}
      vec3 ph=vec3(.5); void photo(float layer,vec2 u){ vec3 t=texture(tW,vec3(u.x,-u.y,layer)).rgb; ph=vec3(t.xy*2.-1.,t.z*2.); } // a photographed wall: its bumps and how light it is
      void main(){ vec3 N=normalize(vN2), T=vec3(0.); if(!gl_FrontFacing) N=-N; vec3 a; float dist=length(vW-cameraPosition);
        float big=step(31.5,vK.y), sd=fract((vK.y-32.*big)*.1373+.11);
        if(vK.x>1.5) a=vec3(.17,.105,.06)*(.7+.5*vn(vW.xz*3.)); else if(vK.x>.5) a=vec3(.86,.885,.915);
        else if(big>.5){ // residences: larch cladding or render, a balcony on most bays, real depth behind the rail
          vec2 t=normalize(vec2(-N.z,N.x)+1e-5); float s=dot(vW.xz,t), f=vW.y, hg=f-vG, near=smoothstep(320.,60.,dist); float pick=fract(sd*17.3), cream=step(timber,fract(sd*7.31)); vec3 larch=pick<.3?vec3(.40,.235,.115):pick<.55?vec3(.27,.155,.082):pick<.8?vec3(.165,.098,.058):vec3(.33,.265,.20), wall=mix(larch,mix(vec3(.72,.67,.58),vec3(.60,.56,.50),pick),cream), rail=cream>.5?vec3(.24,.14,.075):larch*(pick<.55?.62:1.55);
          vec2 g=vec2(s/3.6+fract(sd*9.),f/2.85+fract(sd*13.)), id=floor(g), c=fract(g); float grain=.86+.28*vn(vec2(s*.8,f*7.)), base=step(hg,2.7); T=vec3(t.x,0.,t.y); photo(base>.5?(pick<.5?2.:4.):cream>.5?3.:pick<.5?1.:0.,vec2(s,f)/(base>.5?(pick<.5?2.3:4.2):cream>.5?3.:1.25)); ph.z=mix(1.,ph.z,smoothstep(700.,200.,dist)); vec3 plain=mix(wall*mix(grain,1.,near),vec3(.33,.315,.295),base)*ph.z; a=plain;
          float col=h21(vec2(id.x,sd*31.)), bal=step(.24,col)*step(3.0,hg), win=(1.-step(.24,col))*step(.6,hg); vec3 v=normalize(vW-cameraPosition); float vn_=max(-dot(v,N),.16); vec2 off=vec2(dot(v.xz,t)/3.6,v.y/2.85)/vn_; vec3 rf=reflect(v,N); vec3 glass=mix(vec3(.018,.022,.028),mix(haze,skyU*1.2,clamp(rf.y*1.4,0.,1.)),.20+.25*pow(1.-vn_,3.)); float lit=step(.93,h21(id+sd*7.)); glass=mix(glass,vec3(.95,.62,.30)*.55,lit*.7); float gl=0.;
          float open=bal*step(abs(c.x-.5),.44)*step(c.y,.87);
          if(open>.5){ float slat=mix(.8,step(.16,fract(s*6.5)),near); if(c.y<.36&&(slat>.5||c.y>.31||c.y<.07)) a=rail*(.85+.3*vn(vec2(s*9.,f)))*mix(.8,1.,slat); else if(c.y<.395) a=vec3(.86,.89,.93); else { vec2 p=c+off*1.15; float dim=.50; if(abs(p.x-.5)>.44) a=plain*.42; else if(p.y>.87) a=vec3(.10,.075,.055); else if(p.y<.02) a=vec3(.42,.45,.50); else { vec2 q=abs(p-vec2(.5,.38)); if(q.x<.36&&q.y<.36){ if(q.x>.335||q.y>.335||abs(q.x-.12)<.014) a=vec3(.50,.47,.42)*dim; else { a=glass; gl=1.; } } else a=wall*dim*grain; } } }
          else if(win>.5){ vec2 q=abs(c-vec2(.5,.55)); if(q.x<.17&&q.y<.23){ if(q.x>.15||q.y>.205) a=vec3(.66,.62,.55); else { a=glass; gl=1.; } } }
          else a*=1.-.35*near*step(.965,c.y)*step(3.,hg);
          float blur=smoothstep(.22,.60,max(fwidth(g.x),fwidth(g.y))); vec3 avg=wall*.62+vec3(.02); if(gl>.5&&blur<.5){ gl_FragColor=vec4(throughAir(glass,vW),1.);
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
            return; } a=mix(a,avg,blur); }
        else { vec2 t=normalize(vec2(-N.z,N.x)+1e-5); float s=dot(vW.xz,t), f=vW.y; float wood=step(.36,fract(sd*7.31))*(1.-big); vec3 w1=mix(vec3(.16,.09,.048),vec3(.33,.20,.105),fract(sd*3.7)), w2=mix(vec3(.74,.71,.65),vec3(.60,.575,.53),fract(sd*5.1)); a=mix(w2,w1,wood); float near=smoothstep(260.,40.,dist);
          { float hg=f-vG, foot=step(hg,1.5+sd)*step(.3,fract(sd*11.7))*(1.-big); T=vec3(t.x,0.,t.y); photo(foot>.5?2.:wood>.5?(fract(sd*23.)<.7?0.:1.):3.,vec2(s,f)/(foot>.5?2.1:wood>.5?1.3:2.8)); a=mix(a,vec3(.27,.25,.23),foot); wood*=1.-foot; ph.z=mix(1.,ph.z,smoothstep(700.,200.,dist)); a*=ph.z; } a*=mix(.93+.14*vn(vec2(s*.9,f*.9)),.84+.32*vn(vec2(s*.7,f*6.)),wood); a*=1.-.10*smoothstep(.55,.8,vn(vec2(s*.8,f*.12+sd*9.))); a*=mix(1.,.80,big*near*smoothstep(.035,.0,abs(fract(f/2.85+fract(sd*13.))-.06)));
          vec2 g=vec2(s/mix(2.7,3.4,big)+fract(sd*9.),f/2.85+fract(sd*13.)), c=fract(g); float has=step(.22,h21(floor(g)+sd)); vec2 e=mix(vec2(.17,.21),vec2(.40,.24),big); vec2 q=abs(c-vec2(.5,.56)); float win=has*step(q.x,e.x)*step(q.y,e.y), fr=has*step(q.x,e.x+.035)*step(q.y,e.y+.035); win*=smoothstep(5000.,2500.,dist);
          float bar=near*(1.-big)*step(q.x,.018); vec3 rf=reflect(normalize(vW-cameraPosition),N); vec3 gl=mix(vec3(.02,.025,.03),mix(haze,skyU*1.2,clamp(rf.y*1.4,0.,1.)),.28); a=mix(a,vec3(.75,.74,.70),(fr-win)*near*(1.-big)); if(win>.5&&bar<.5){ gl_FragColor=vec4(throughAir(gl+a*0.,vW),1.);
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
            return; } }
        if(vK.x<.5) N=normalize(N+(T*ph.x+vec3(0.,1.,0.)*ph.y)*1.1*smoothstep(260.,30.,dist)); else if(vK.x<1.5) N=normalize(N+vec3(gn(vW.xz*.7)+.5*gn(vW.xz*2.9),0.).xzy*.22);
        float sh=sunAt(vW.xz), nl=max(dot(N,sunDir),0.); vec3 c=a*(sunE*nl*sh+mix(skyG,skyU,.5*N.y+.5)*(.55+.45*smoothstep(-1.,1.,N.y+.6))+sunE*max(sunDir.y,.1)*.30*(.5-.5*N.y)*sh); gl_FragColor=vec4(throughAir(c,vW),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
    return this.town = squares(g, m, this.scene, 380);
  }
}
