// Light and air shared by every material.
import * as THREE from 'three';
const C = () => ({ value: new THREE.Color() });
export const air = { sunDir: { value: new THREE.Vector3(0, 1, 0) }, sunCol: C(), haze: C(), uTime: { value: 0 }, sunE: C(), skyU: C(), skyG: C(), sunPick: { value: new THREE.Vector3(0, 1, 0) }, vSun: { value: null }, vSkyT: { value: null }, vBox: { value: new THREE.Vector3() }, outside: { value: 1 }, tW: { value: null } };
export const AIR = /* glsl */`
uniform float outside; uniform vec3 sunDir,sunCol,haze,sunE,skyU,skyG,sunPick,vBox; uniform sampler2D vSun,vSkyT;
// blue light scattered in along the way, warmer towards the sun; the air thins with height
vec3 throughAir(vec3 c, vec3 w){ vec3 d=w-cameraPosition; float l=length(d); d/=l; float dens=exp(-max(0.,(w.y+cameraPosition.y)*.5+300.)/2600.);
  vec3 t=exp(-l*dens*vec3(.55,.95,1.9)/42000.); float s=pow(max(dot(d,sunDir),0.),7.); return c*t+(haze+sunCol*s*.16)*(1.-t); }
float sunAt(vec2 p){ vec2 u=(p-vBox.xy)*vBox.z; return dot(texture2D(vSun,u).rgb,sunPick); }          // the mountains' own shadows
float skyAt(vec2 p){ return texture2D(vSkyT,(p-vBox.xy)*vBox.z).b; }
`;
export const NOISE = /* glsl */`
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
vec2 gn(vec2 p){ float e=.35; return vec2(vn(p+vec2(e,0))-vn(p-vec2(e,0)),vn(p+vec2(0,e))-vn(p-vec2(0,e)))/(2.*e); }`;

// Soft shadows: an edge is sharp where the thing stands on the snow and spreads with distance, as the sun is a disc and not a point.
// Two rings of looks ask how far up the blocker is, then the edge is filtered that wide.
export const few = typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches;
THREE.ShaderChunk.shadowmap_pars_fragment = THREE.ShaderChunk.shadowmap_pars_fragment.replace(/shadow = \(\s*texture\( shadowMap, vec3\( shadowCoord\.xy \+ vogelDiskSample\( 0, 5[\s\S]*?\) \* 0\.2;/, /* glsl */`
  // the same points for every pixel (turned only a hair), or the edge breaks into dots
  float near_=0., far_=0., wide=shadowRadius*2.7, tw=phi*${few ? '.07' : '.04'}; for(int i=0;i<${few ? 5 : 9};i++){ vec2 o=vogelDiskSample(i,${few ? 5 : 9},0.)*texelSize*wide; near_+=1.-texture(shadowMap,vec3(shadowCoord.xy+o,shadowCoord.z-.0022)); far_+=1.-texture(shadowMap,vec3(shadowCoord.xy+o,shadowCoord.z-.0110)); } near_/=${few ? '5.' : '9.'}; far_/=${few ? '5.' : '9.'};
  if(far_>.999) shadow=0.; else { radius=texelSize*shadowRadius*(.42+.85*min(1.,near_*2.)+1.6*far_); shadow=0.; for(int i=0;i<${few ? 6 : 16};i++) shadow+=texture(shadowMap,vec3(shadowCoord.xy+vogelDiskSample(i,${few ? 6 : 16},tw)*radius,shadowCoord.z)); shadow/=${few ? '6.' : '16.'}; }`);
if (!THREE.ShaderChunk.shadowmap_pars_fragment.includes('near_')) console.warn('soft shadows: the library changed');
// people, lifts and poles stand in the mountains' shadow too, not only the snow under them
THREE.ShaderChunk.lights_fragment_end += '\n#ifdef STANDS_OUT\n{ float q=mix(1.,sunAt(vW.xz),outside); reflectedLight.directDiffuse*=q; reflectedLight.directSpecular*=q; }\n#endif\n';
