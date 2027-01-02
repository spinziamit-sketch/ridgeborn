// People: measured anatomy underneath, draped cloth on top (tools/people), dressed and coloured here.
import * as THREE from 'three'; import { air, AIR } from './air.js'; import { airy } from './world.js'; import { shiny } from './parts.js'; import { shared } from './resorts.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), cache = new Map();
export const part = name => { if (!cache.has(name)) cache.set(name, read(name)); return cache.get(name); };
async function bytes(file) { // a mesh travels as the pixels of a lossless picture
  const r = await fetch(shared(`people/${file}.png`)); if (!r.ok) throw Error(file); const m = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = new OffscreenCanvas(m.width, m.height), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(m, 0, 0); m.close(); const d = g.getImageData(0, 0, c.width, c.height).data, o = new Uint8Array(d.length / 4 * 3); for (let i = 0, k = 0; k < o.length; i += 4) { o[k++] = d[i]; o[k++] = d[i + 1]; o[k++] = d[i + 2]; } const n = new Uint32Array(o.buffer, 0, 1)[0]; return o.buffer.slice(4, 4 + n); }
let few; const small = async name => { few ||= bytes('lo'); const B = await few, h = new Uint32Array(B, 0, 1)[0], at = JSON.parse(new TextDecoder().decode(new Uint8Array(B, 4, h)))[name]; if (!at) throw Error(name); return B.slice(4 + h + at[0], 4 + h + at[0] + at[1]); };
async function read(name) { const B = await (name.endsWith('_lo') ? small(name) : bytes(name)), [n, t, wide, kind] = new Uint32Array(B, 0, 4), g = new THREE.BufferGeometry(); let o = 16; const take = (T, k) => { const a = new T(B, o, n * k); o += a.byteLength; return a; }, set = (k, a, s, nrm) => g.setAttribute(k, new THREE.BufferAttribute(a, s, nrm));
  if (kind === 2) { set('position', Float32Array.from(take(Int16Array, 3), v => v / 16000), 3); set('pat', Float32Array.from(take(Int16Array, 3), v => v / 16000), 3); const q = take(Int8Array, 4), N = new Float32Array(n * 3), A = new Float32Array(n); for (let i = 0; i < n; i++) { N[i * 3] = q[i * 4] / 127; N[i * 3 + 1] = q[i * 4 + 1] / 127; N[i * 3 + 2] = q[i * 4 + 2] / 127; A[i] = q[i * 4 + 3] / 127; } set('normal', N, 3); set('ao', A, 1); set('skinIndex', take(Uint8Array, 4), 4); set('skinWeight', take(Uint8Array, 4), 4, true); }
  else { set('position', Float32Array.from(take(Int16Array, 3), v => v / 32000), 3); set('normal', Float32Array.from(take(Int8Array, 3), v => v / 127), 3); if (kind === 1) set('color', take(Uint8Array, 3), 3, true); o += (4 - o % 4) % 4; }
  g.setIndex(new THREE.BufferAttribute(wide ? new Uint32Array(B, o, t * 3) : new Uint16Array(B, o, t * 3), 1)); return g; }

// ---- fabric: colour blocks, seams, zips and pockets are drawn in the flat pattern of the garment, so they stay sharp at any distance
const FABRIC = /* glsl */`
float h3(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float n3(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
float ln(float d,float w){ float a=fwidth(d)+1e-5; return smoothstep(w+a,w-a*.3,abs(d)); }
float st(float e,float x){ float a=fwidth(x)+1e-5; return smoothstep(e-a,e+a,x); }
float rid(vec3 p){ float n=n3(p)-.5+.4*(n3(p*2.3+7.)-.5); float a=1.-min(1.,abs(n)*2.7); return a*a*(3.-2.*a); }
float fold(vec3 p,out float w){ float ax=abs(p.x); if(uKind<2){ float sl=step(.24,ax); float al=dot(vec2(ax-uSh,p.y-1.46),vec2(.6198,-.7848)); float warp=n3(p*9.)*2.2; vec3 q=sl>.5?vec3(p.z*15.,dot(vec2(ax,p.y),vec2(.7848,.6198))*15.,al*48.+warp):vec3(p.x*13.,p.y*44.+warp*1.6+ax*22.,p.z*13.); w=sl>.5?.30+.9*exp(-pow((al-.30)/.09,2.))+.6*exp(-pow((al-.53)/.05,2.)):.22+.75*exp(-pow((p.y-1.06)/.09,2.))+.45*exp(-pow((p.y-1.30)/.07,2.))*smoothstep(.07,.17,ax); if(p.y>1.50) w=.25; return rid(q); }
  float warp=n3(p*9.)*2.2; w=.22+.9*exp(-pow((p.y-.545)/.09,2.))+.9*exp(-pow((p.y-.17)/.09,2.))+.5*exp(-pow((p.y-.84)/.05,2.)); return rid(vec3(p.x*13.,p.y*44.+warp*1.5,p.z*13.)); }
float seg(vec2 p,vec2 a,vec2 b){ vec2 q=p-a,d=b-a; return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.)); }
float bx(vec2 p,vec2 c,vec2 h,float r){ vec2 q=abs(p-c)-h+r; return length(max(q,0.))+min(max(q.x,q.y),0.)-r; }
vec3 jacket(vec3 p,out float seam,out float metal){ bool hood=p.y>1.79; if(hood) p.y-=.45; float ax=abs(p.x), front=step(p.z,-.01), t=p.y-1.02; float hole=mix(.192,.275,smoothstep(1.37,1.22,p.y)); float sl=st(0.,ax-hole); vec2 q=vec2(ax-uSh,p.y-1.46); float al=dot(q,vec2(.6198,-.7848)); if(hood) sl=0.;
  float m=0.; seam=0.; metal=0.;
  if(uCut==1){ float e=t-.315-.10*ax+.02*(1.-front); m=mix(st(0.,e),st(0.,.115-al),sl); seam=max(seam,ln(mix(e,al-.115,sl),.0016)); if(hood) m=1.; }
  else if(uCut==2){ float e=.135-t; m=mix(st(0.,e),st(0.,al-.30),sl); seam=max(seam,ln(mix(e,al-.30,sl),.0016)); }
  else if(uCut==3){ float e=abs(t-.255)-.040; m=mix(st(0.,-e),st(0.,.034-abs(al-.17)),sl); }
  else if(uCut==4){ m=st(0.,p.x); if(hood) m=0.; }
  else if(uCut==5){ float e=t-.20-p.x*.75; m=mix(st(0.,e),p.x>0.?st(0.,al-.20):1.,sl); seam=max(seam,ln(e,.0016)*(1.-sl)); if(hood) m=1.; }
  else if(uCut==6){ float e=t-.17+.05*sin(p.x*22.+1.)*front+.02*sin(p.x*51.); m=mix(st(0.,-e),0.,sl); float e2=t-.10+.04*sin(p.x*19.+3.); m=max(m,0.); vec3 c=mix(cMain,cTrim,m); c=mix(c,cAcc,st(0.,-e2)*(1.-sl)); return c; }
  else if(uCut==7){ float e=ax-.118-.05*smoothstep(1.1,1.4,p.y); m=mix(st(0.,e),0.,sl); seam=max(seam,ln(e,.0016)*(1.-sl)); }
  vec3 c=mix(cMain,cTrim,m); if(hood){ seam=max(seam,ln(p.x,.0014)); return c; }
  seam=max(seam,ln(ax-hole,.0018)*step(p.y,1.52)*step(1.20,p.y)); seam=max(seam,ln(al-.565,.0014)*sl*step(.9,1.)); if(uKind==0) seam=max(seam,ln(p.y-.80,.0014)*(1.-sl));
  float cuff=sl*st(0.,al-(uKind==0?.525:.545)); c=mix(c,c*.62,cuff); { float tb=bx(vec2(p.z,al),vec2(-.012,.545),vec2(.020,.009),.003)+(1.-sl)*9.; c=mix(c,cAcc*.8,smoothstep(.0006,-.0006,tb)); }
  if(front>.5&&sl<.5){ float z=ln(p.x,.0030); float tooth=step(.45,fract(p.y*330.)); c=mix(c,c*.72,ln(p.x,.0115)); c=mix(c,mix(cAcc*.3,cAcc*.9,tooth),z); metal=max(metal,z*.4); seam=max(seam,ln(ax-.0125,.0011));
    float hp=seg(vec2(ax,p.y),vec2(.094,1.075),vec2(.136,.955)); float w=smoothstep(.0022,.0014,hp); c=mix(c,cAcc*.75,w); c*=1.-.35*(smoothstep(.0095,.0085,hp)-w); seam=max(seam,ln(hp-.0095,.0009)); { float pt=seg(vec2(ax,p.y),vec2(.0965,1.066),vec2(.1035,1.040)); c=mix(c,cAcc,smoothstep(.0030,.0022,pt)); } float cp=seg(p.xy,vec2(-.078,1.335),vec2(-.062,1.235)); w=smoothstep(.0020,.0012,cp); if(uKind==0){ c=mix(c,cAcc*.75,w); c*=1.-.35*(smoothstep(.0085,.0075,cp)-w); seam=max(seam,ln(cp-.0085,.0009)); }
    float tag=bx(p.xy,vec2(.088,1.315),vec2(.013,.0048),.0015); c=mix(c,cAcc,smoothstep(.0006,-.0006,tag)); }
  if(front<.5&&sl<.5){ seam=max(seam,ln(ax-.122,.0012)*step(1.0,p.y)*step(p.y,1.42)*float(uKind==0)); }
  return c; }
vec3 pants(vec3 p,out float seam,out float metal){ float ax=abs(p.x), s=ax-.118+.02*smoothstep(.9,.3,p.y), front=step(p.z,-.005); vec3 c=cMain; seam=0.; metal=0.; vec2 side=vec2(p.z,p.y); float outer=st(0.,s-.052);
  if(uCut==1){ float k=max(abs(p.y-.555)-.105,abs(s)-.062); float m=front*st(0.,-k); c=mix(c,cTrim,m); seam=max(seam,ln(k,.0016)*front); }
  else if(uCut==2){ c=mix(c,cTrim,st(0.,.017-abs(p.z+.004))*outer); }
  else if(uCut==3){ float e=p.y-.40-.16*s; c=mix(cTrim,cMain,st(0.,e)); seam=max(seam,ln(e,.0016)); }
  float z=ln(p.z+.028,.0042)*outer*step(.10,p.y)*step(p.y,.86); if(uCut!=2){ c=mix(c,mix(cAcc*.35,cAcc,step(.45,fract(p.y*260.))),z); metal=z*.4; }
  float po=bx(vec2(p.z,p.y),vec2(.030,.69),vec2(.054,.078),.010); if(uKind==2){ seam=max(seam,ln(po,.0016)*outer); float fl=bx(vec2(p.z,p.y),vec2(.030,.752),vec2(.057,.020),.006); seam=max(seam,ln(fl,.0016)*outer); c*=1.-.10*st(0.,-fl)*outer; }
  float in_=st(0.,-s-.030)*step(p.y,.25)*st(0.,.235-p.y); c=mix(c,vec3(.018),in_*.9); seam=max(seam,ln(p.y-.098,.0014)); c=mix(c,vec3(.012),st(1.0,p.y)); seam=max(seam,ln(s,.0012)*(1.-front)*step(p.y,.9)); seam=max(seam,ln(p.x,.0013)*step(.76,p.y)); return c; }`;
export function fabric(kind) { // kind 0 shell 1 puffer 2 pants 3 slim pants
  const m = new THREE.MeshPhysicalMaterial({ roughness: kind === 1 ? .46 : .74, sheen: .35, sheenRoughness: .55, sheenColor: 0x8a96a4, side: THREE.DoubleSide }), u = m.userData.u = { cMain: { value: new THREE.Color() }, cTrim: { value: new THREE.Color() }, cAcc: { value: new THREE.Color() }, uCut: { value: 0 }, uKind: { value: kind }, uSh: { value: .19 }, uFat: { value: 0 }, uTop: { value: 2 } };
  m.onBeforeCompile = s => { Object.assign(s.uniforms, air, u); s.vertexShader = 'attribute vec3 pat; attribute float ao; uniform float uFat,uTop; varying vec3 vW,vP; varying float vA;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=pat; vA=ao; { vec2 r=normalize(vec2(position.x-sign(position.x)*step(.24,abs(position.x))*.12,position.z)+1e-4); if(uTop<1.5) transformed-=normal*.014*smoothstep(uTop-.09,uTop-.03,pat.y); transformed+=normal*uFat*smoothstep(1.56,1.44,position.y)*smoothstep(.06,.2,position.y); }').replace('#include <project_vertex>', '#include <project_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz;');
    s.fragmentShader = `#define STANDS_OUT
varying vec3 vW,vP; varying float vA; uniform vec3 cMain,cTrim,cAcc; uniform int uCut,uKind; uniform float uSh,uTop;  ${AIR}${FABRIC}\nfloat gSeam,gMetal;\n` + s.fragmentShader
      .replace('#include <color_fragment>', `if(uKind>1&&vP.y>uTop) discard; diffuseColor.rgb=uKind<2?jacket(vP,gSeam,gMetal):pants(vP,gSeam,gMetal); diffuseColor.rgb*=1.-.42*gSeam; diffuseColor.rgb*=mix(.55,1.08,smoothstep(.15,.95,vA)); float gw,gf=fold(vP,gw); { float lum=dot(diffuseColor.rgb,vec3(.3,.6,.1)); diffuseColor.rgb=mix(vec3(lum),diffuseColor.rgb,.93); diffuseColor.rgb*=.93+.12*n3(vP*7.)+.05*n3(vP*31.); diffuseColor.rgb*=1.-.10*gw*(1.-gf); } if(!gl_FrontFacing) diffuseColor.rgb*=.35;`)
      .replace('#include <normal_fragment_maps>', `{ vec3 q=vP*vec3(1.,1.,.9); float px=length(fwidth(vP)); vec3 T=normalize(cross(normal,vec3(.31,.2,.93))), B=cross(normal,T); vec3 e=vec3(.002,0.,0.); vec3 c1=q*vec3(34.,22.,34.); float n0=n3(c1), nx=n3(c1+vec3(.12,0.,0.)), ny=n3(c1+vec3(0.,.12,0.)); normal=normalize(normal+(T*(nx-n0)+B*(ny-n0))*(uKind==1?.55:.20)); { float h=gf*gw*(uKind==1?.0010:.0030); vec3 X=dFdx(-vViewPosition),Y=dFdy(-vViewPosition); vec3 r1=cross(Y,normal),r2=cross(normal,X); float dt=dot(X,r1); float hx=dFdx(h),hy=dFdy(h); vec3 g=sign(dt)*(hx*r1+hy*r2); vec3 n2=abs(dt)*normal-g; float fade=smoothstep(.0045,.0012,px); normal=normalize(mix(normal,normalize(n2),fade)); }
  float rk=smoothstep(.0011,.0004,px); if(rk>0.){ vec2 w=vec2(abs(vP.z)>abs(vP.x)*2.5?vP.z:vP.x,vP.y)*620.; float tw=sin((w.x+w.y)*3.1416)*.5+.5; float g=tw*rk*smoothstep(.0006,.0002,px); normal=normalize(normal+(T*cos((w.x+w.y)*3.1416))*.10*g); diffuseColor.rgb*=1.-.07*g; } }`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=mix(roughness,.35,gMetal);').replace('#include <opaque_fragment>', 'outgoingLight=throughAir(outgoingLight,vW);\n#include <opaque_fragment>'); }; m.customProgramCacheKey = () => 'fabric'; return shiny(m, .35); }
export const solid = (o, env = .5, phys) => shiny(airy(phys ? new THREE.MeshPhysicalMaterial(o) : new THREE.MeshStandardMaterial(o)), env);

// ---- the skeleton in the pose the clothes were cut in
export const DIM = { m: { sh: .190, hp: .098 }, f: { sh: .168, hp: .100 } }, BONES = ['torso', 'hips', 'ua0', 'ua1', 'fa0', 'fa1', 'th0', 'th1', 'sh0', 'sh1'];
export function frameOf(out, p, d, hint) { const y = d.clone().normalize(), z = hint.clone().addScaledVector(y, -hint.dot(y)); if (z.lengthSq() < 1e-6) z.set(1, 0, 0).addScaledVector(y, -y.x); z.normalize(); return out.makeBasis(y.clone().cross(z), y, z).setPosition(p); }
const H = .95, T = 1.02, S = T + .44, HINT = { arm: s => V(s * .7, -1, .5), leg: () => V(0, .15, -1) };
function restPose(sex) { const R = {}, D = DIM[sex]; for (const i of [0, 1]) { const s = i ? 1 : -1, ad = V(s * .62, -.785, 0).normalize(), sh = V(s * D.sh, S, 0), el = sh.clone().addScaledVector(ad, .30), hp = V(s * D.hp, H, 0), kn = V(s * .115, H - .41, 0), an = V(s * .13, H - .81, 0); for (const [k, a, b, h] of [['ua', sh, el, HINT.arm(s)], ['fa', el, el.clone().add(ad), HINT.arm(s)], ['th', hp, kn, HINT.leg()], ['sh', kn, an, HINT.leg()]]) R[k + i] = frameOf(new THREE.Matrix4(), a, b.clone().sub(a), h); } R.torso = new THREE.Matrix4().setPosition(0, T, 0); R.hips = new THREE.Matrix4().setPosition(0, H, 0); return R; }
export class Outfit { // jacket and pants, bent by the joints
  constructor(parent) { this.parent = parent; this.now = Object.fromEntries(BONES.map(k => [k, new THREE.Matrix4()])); this.bones = BONES.map(k => { const b = new THREE.Bone(); b.matrixAutoUpdate = b.matrixWorldAutoUpdate = false; b.matrixWorld = this.now[k]; return b; }); this.mats = [0, 1, 2, 3].map(fabric); this.meshes = {}; this.sex = 'm'; }
  wear(slot, kind, sex, g) { this.sex = sex; const rest = restPose(sex); if (this.meshes[slot]) this.parent.remove(this.meshes[slot]); const m = new THREE.SkinnedMesh(g, this.mats[['shell', 'puffer', 'pants', 'slim'].indexOf(kind)]); m.bind(new THREE.Skeleton(this.bones, BONES.map(k => rest[k].clone().invert())), new THREE.Matrix4()); m.frustumCulled = false; m.castShadow = m.receiveShadow = true; m.material.userData.u.uSh.value = DIM[sex].sh; this.parent.add(m); this.meshes[slot] = m; }
  bone(k, a, b, hint) { frameOf(this.now[k], a, b.clone().sub(a), hint); }
  rigid(k, o) { this.now[k].compose(o.position, o.quaternion, V(1, 1, 1)); }
}
