// Ride core: ski and snowboard physics. No engine, no allocation, no I/O.
// Builds natively (tests), to WebAssembly (browser prototype) and later inside Unreal.
// Units: metres, seconds, radians. Forces are per unit of body mass (m/s^2).
// World: x east, y up, z south. Heading 0 = north (-z), positive = clockwise = a right turn.
#ifdef __wasm__
extern "C" { double jsin(double); double jcos(double); double jatan2(double,double); double jexp(double); }
static float sinf_(float x){return (float)jsin(x);} static float cosf_(float x){return (float)jcos(x);}
static float atan2f_(float y,float x){return (float)jatan2(y,x);} static float expf_(float x){return (float)jexp(x);}
#define EXPORT extern "C" __attribute__((visibility("default")))
extern "C" __attribute__((no_builtin("memset"))) void* memset(void*d,int c,unsigned long n){char*p=(char*)d;while(n--)*p++=(char)c;return d;}
#else
#include <cmath>
static float sinf_(float x){return std::sin(x);} static float cosf_(float x){return std::cos(x);}
static float atan2f_(float y,float x){return std::atan2(y,x);} static float expf_(float x){return std::exp(x);}
#define EXPORT extern "C"
#endif
static inline float sqrtf_(float x){return __builtin_sqrtf(x);} static inline float absf(float x){return __builtin_fabsf(x);}
static inline float floorf_(float x){return __builtin_floorf(x);}
static inline float clampf(float x,float a,float b){return x<a?a:x>b?b:x;} static inline float minf(float a,float b){return a<b?a:b;} static inline float maxf(float a,float b){return a>b?a:b;}
static inline float lerp(float a,float b,float t){return a+(b-a)*t;} static inline float sgn(float x){return x<0?-1.f:1.f;}
static inline float smooth(float a,float b,float x){float t=clampf((x-a)/(b-a),0,1);return t*t*(3-2*t);}
static float tanhf_(float x){ if(x>5)return 1; if(x<-5)return -1; float e=expf_(2*x); return (e-1)/(e+1); }
static const float PI=3.14159265f, G=9.81f, DEG=PI/180;
static float wrap(float a){ while(a>PI)a-=2*PI; while(a<-PI)a+=2*PI; return a; }
struct V3{float x,y,z;};
static V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static V3 operator*(V3 a,float s){return{a.x*s,a.y*s,a.z*s};} static float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} static float len(V3 a){return sqrtf_(dot(a,a));}
static V3 norm(V3 a){float l=len(a);return l>1e-6f?a*(1/l):V3{0,1,0};}
static V3 rot(V3 v,V3 k,float a){float c=cosf_(a),s=sinf_(a);return v*c+cross(k,v)*s+k*(dot(k,v)*(1-c));} // right-handed about k

// ------------------------------------------------------------------ world
static const int MAXG=9400000, MAXT=260000, HN=800, MAXF=260;
static float  gH[MAXG]; static unsigned char gS[MAXG], gM[MAXG];
static int NX,NZ; static float X0,Z0,ST; static float mogDX=0,mogDZ=-1;
static float tr[MAXT*3]; static int nT; static int hHead[HN*HN], hNext[MAXT];
static const int MAXW=140000, MAXWN=640000; static float wl[MAXW*4]; static int nW,nWN; static int wHead[HN*HN], wNext[MAXWN], wSeg[MAXWN];   // walls: x0 z0 x1 z1, solid from the ground up
struct Feat{int kind;float x,z,dx,dz,len,h,w,ex;}; static Feat ft[MAXF]; static int nF; static unsigned char near_[1024]; // near_: 32 m squares (folded) that hold a jump, so most ground needs no search
static inline int sq(int a,int b){return (a&31)*32+(b&31);} static inline int fl32(float v){int i=(int)(v/32.f);return v<0?i-1:i;} // kind 0 kicker, 1 box, 2 rail, 3 half-pipe. ex: kicker: length of the table behind the lip; box and rail: height of the hump (above 0 a rainbow, below 0 up, along and down)
static float patch[260*260];

static float baseH(float x,float z){               // uniform cubic B-spline: smooth curvature, no overshoot
  float u=(x-X0)/ST,v=(z-Z0)/ST; u=clampf(u,1,NX-3.01f); v=clampf(v,1,NZ-3.01f); int i=(int)u,j=(int)v; u-=i; v-=j;
  float a[4]={(1-u)*(1-u)*(1-u)/6,(3*u*u*u-6*u*u+4)/6,(-3*u*u*u+3*u*u+3*u+1)/6,u*u*u/6};
  float b[4]={(1-v)*(1-v)*(1-v)/6,(3*v*v*v-6*v*v+4)/6,(-3*v*v*v+3*v*v+3*v+1)/6,v*v*v/6}; float r=0;
  for(int q=0;q<4;q++){const float*h=gH+(j-1+q)*NX+i-1; r+=b[q]*(a[0]*h[0]+a[1]*h[1]+a[2]*h[2]+a[3]*h[3]);} return r; }
static float bil(const unsigned char*g,float x,float z){ float u=clampf((x-X0)/ST,0,NX-1.01f),v=clampf((z-Z0)/ST,0,NZ-1.01f); int i=(int)u,j=(int)v; u-=i;v-=j;
  const unsigned char*p=g+j*NX+i; return ((p[0]*(1-u)+p[1]*u)*(1-v)+(p[NX]*(1-u)+p[NX+1]*u)*v)*(1/255.f); }
static float hash(int x,int y){ unsigned h=(unsigned)x*374761393u+(unsigned)y*668265263u; h=(h^(h>>13))*1274126177u; return ((h^(h>>16))&0xffff)/65535.f; }
static float vnoise(float x,float y){ float fx=floorf_(x),fy=floorf_(y);int i=(int)fx,j=(int)fy;float u=x-fx,v=y-fy;u=u*u*(3-2*u);v=v*v*(3-2*v);
  return lerp(lerp(hash(i,j),hash(i+1,j),u),lerp(hash(i,j+1),hash(i+1,j+1),u),v); }
static float mogulH(float x,float z){ float m=bil(gM,x,z); if(m<=0)return 0;
  float a=x*mogDX+z*mogDZ, b=x*-mogDZ+z*mogDX; a+=1.3f*(vnoise(x*.13f,z*.13f)-.5f); b+=1.3f*(vnoise(x*.13f+40,z*.13f)-.5f);
  float c=cosf_(2*PI*a/8.4f)*cosf_(2*PI*b/6.6f); return m*.62f*(.5f+.5f*c)*(.75f+.5f*vnoise(x*.2f,z*.2f+9)); }
// across a half-pipe: flat bottom, round wall (72 degrees at the lip), deck, and the bank down to the piste
static float pipeS(const Feat&f,float s){ float a=f.w*.5f,r=f.h*1.12f,d=a+r*.955f; if(s<=a)return 0; if(s<d){float u=(s-a)/r;return f.h*(1-sqrtf_(1-u*u))*1.4217f;} return f.h*(1-smooth(d+2.4f,d+2.4f+f.h*2.3f,s)); }
static float kickH(float x,float z){ if(!near_[sq(fl32(x),fl32(z))])return 0; float r=0; for(int i=0;i<nF;i++){const Feat&f=ft[i]; if(f.kind&&f.kind!=3)continue; float dx=x-f.x,dz=z-f.z,t=dx*f.dx+dz*f.dz;
    if(f.kind==3){ if(t<0||t>f.len)continue; float s=absf(-dx*f.dz+dz*f.dx); r=maxf(r,pipeS(f,s)*smooth(0,9,t)*(1-smooth(f.len-7,f.len,t))); continue; }
    float back=f.ex>0?f.ex+f.h*4.2f:1; if(t<-f.len||t>back)continue;
    float s=absf(-dx*f.dz+dz*f.dx),soft=f.ex>0?1.9f:.9f,e=1-smooth(f.w*.5f,f.w*.5f+soft,s); if(e<=0)continue; float q=(t+f.len)/f.len; float y=t<=0?f.h*q*q:f.h*(1-smooth(0,.8f,t)); if(f.ex>0&&t>0)y=maxf(y,f.h*.86f*(1-smooth(f.ex,back,t))); r=maxf(r,y*e);} return r; }
// the top of a box or a rail above the piste
static float slideH(const Feat&f,float t){ float u=clampf(t/f.len,0,1); return f.h+(f.ex>0?f.ex*4*u*(1-u):f.ex<0?-f.ex*(smooth(.22f,.42f,u)-smooth(.60f,.80f,u)):0); }
static float ground(float x,float z){return baseH(x,z)+mogulH(x,z)+kickH(x,z);}
static float rolling(float x,float z){return baseH(x,z)+mogulH(x,z);}

// ------------------------------------------------------------------ snow
enum{GROOMED,POWDER,ICE,SLUSH,CRUST};
struct Snow{float glide,bite,shear,slip,depth,drag;};
// glide: sliding friction. bite: how far past the edge angle the snow still holds. shear: strength limit (x load).
// slip: sideways speed at which grip is fully mobilised (small = crisp, large = surfy). depth: metres. drag: extra resistance when sunk.
static const Snow SN[5]={
  {.042f,13*DEG,1.42f,.35f,.02f,.0f},
  {.045f,30*DEG,.95f,1.15f,.42f,.19f},
  {.018f, 2*DEG,.44f,.28f,.0f,.0f},
  {.062f,20*DEG,1.02f,.65f,.10f,.32f},
  {.052f, 7*DEG,.60f,.30f,.03f,.0f}};
static int snowAt(float x,float z){ // the type border wanders a little so it never looks like a grid
  int i=(int)clampf((x-X0)/ST+.5f,0,NX-1),j=(int)clampf((z-Z0)/ST+.5f,0,NZ-1);return gS[j*NX+i]; }

// ------------------------------------------------------------------ gear
struct Gear{float sidecut,edgeRate,pivot,maxA,catchV,floatK,cdA,air;};
static const Gear BASE[2]={
  {14.f, 9.6f, 1.8f, 1.32f, 3.6f, .72f, .46f, 6.4f},   // skis: crisp edge changes, strong grip, forgiving
  { 8.5f,6.4f, 2.0f, 1.18f, 1.7f, .93f, .50f, 7.6f}};   // board: slower edge to edge, tighter arc, floats, spins, catches
static Gear GEAR[2]={BASE[0],BASE[1]}; static float popK[2]={1,1};   // what the builders change: see tune()
// guide: at low speed, how fast the direction of travel swings round to where the gear points (1/s)
// settle: in the last part of a jump, how firmly a spin or flip is timed to finish on its feet
struct Assist{float gripCap,catchHelp,absorb,tiltTol,yawTol,vn,airLevel,airAlign,airCtl,skid,balK,guide,settle;};
static const Assist AS[3]={
  {.86f,1.f,.95f,85*DEG,88*DEG,13.f,6.f,5.f,5.0f,.38f,.35f,6.5f,1.f},
  {.95f,.8f,.75f,60*DEG,62*DEG,10.5f,3.5f,2.6f,4.2f,.0f,.8f,5.0f,.9f},
  {9.f, 0.f,.45f,38*DEG,40*DEG,8.5f,.9f,.0f,2.4f,.0f,1.35f,1.2f,.0f}};

enum{RIDE,AIR,GRIND,CRASH};
struct State{
  V3 p,v; float yaw,w,edge,load,leg,rest,lean; int mode,sw; float tMode,tGround;
  V3 af,au; float wy,wp,spin,flip,grabT; int popped,flipArm,spinArm,aim,pipe; float aimLeft; float airT,takeoffY,maxH,pred,left;   // air frame: forward, up
  int rail; float rs,rside,gb; float charge,popT,bal,tuck,weight,wedge,sink,slip,crustB,butter,butSpin,brakeSide,grace,carve,grip,rough;
  float inSteer,slow; int prevJump,prevMod; float dist,top; unsigned tick;
};
static State S;
static struct{float steer,tuck,brake,weight,jump,mod;} I;
static int gear=0,goofy=0,assist=1,snowOv=-1;
// what the outside world reads
enum{EV_LAND=1,EV_CRASH=2,EV_POP=4,EV_GRIND=8,EV_OFFRAIL=16,EV_TREE=32,EV_CATCH=64,EV_BUTTER=128};
static float out[80]; static unsigned ev; static float landQ,landSpin,landFlip,landAir,landGrab,landVn; static int crashWhy;
enum{WHY_NONE,WHY_CATCH,WHY_WASHOUT,WHY_TILT,WHY_YAW,WHY_IMPACT,WHY_TREE,WHY_RAIL,WHY_BALANCE,WHY_PERSON};

static V3 hdir(float yaw){return{sinf_(yaw),0,-cosf_(yaw)};}
static void contact(float x,float z,float yaw,float&h,V3&n){          // what a 1.6 m ski or board feels, not a single point
  V3 d=hdir(yaw); const float A=.55f,B=.24f; float c=ground(x,z),f=ground(x+d.x*A,z+d.z*A),b=ground(x-d.x*A,z-d.z*A);
  f=maxf(f,2*c-b-.10f);                                               // stiff: the tip does not droop over a lip
  V3 r{-d.z,0,d.x}; float R=ground(x+r.x*B,z+r.z*B),L=ground(x-r.x*B,z-r.z*B);
  h=.5f*c+.25f*(f+b); if(h<c)h=c; V3 F{d.x*2*A,f-b,d.z*2*A},Rr{r.x*2*B,R-L,r.z*2*B}; n=norm(cross(Rr,F)); }
static void crash(int why){ if(S.mode==CRASH)return; S.mode=CRASH;S.tMode=0;ev|=EV_CRASH;crashWhy=why;S.bal=1;S.sw=0;
  S.wy=(S.tick&1?1:-1)*2.f;S.wp=clampf(len(S.v)*.55f,2.5f,9.f);S.wedge=S.butter=0; }
static void frameFromGround(V3 n,V3&f,V3&s){ V3 h=hdir(S.yaw); f=norm(h-n*dot(h,n)); s=cross(f,n); }

static void trees(){ int cx=(int)floorf_((S.p.x-X0)/8),cz=(int)floorf_((S.p.z-Z0)/8);
  for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++){int i=cx+a,j=cz+b; if(i<0||j<0||i>=HN||j>=HN)continue;
    for(int k=hHead[j*HN+i];k>=0;k=hNext[k]){float dx=S.p.x-tr[k*3],dz=S.p.z-tr[k*3+1],d2=dx*dx+dz*dz,h=tr[k*3+2],r=.32f+.016f*h; if(d2>r*r)continue;
      if(S.p.y-1.f-ground(tr[k*3],tr[k*3+1])>h*.85f)continue;
      float d=sqrtf_(d2)+1e-4f;V3 n{dx/d,0,dz/d};float vn=dot(S.v,n);S.p.x+=n.x*(r-d);S.p.z+=n.z*(r-d); if(vn<0){float sp=-vn;S.v=S.v-n*(vn*1.25f); if(sp>3.2f){ev|=EV_TREE;crash(WHY_TREE);}}}} }

// Walls: a rider is a disc of 0.42 m. Whatever happens, the disc ends outside: it is pushed back to the side it came from.
static void walls(V3 was){ const float R=.42f; if(!nW)return;
  for(int pass=0;pass<3;pass++){ int cx=(int)floorf_((S.p.x-X0)/8),cz=(int)floorf_((S.p.z-Z0)/8); float best=R; V3 bn{0,0,0}; float push=0;
    for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++){int i=cx+a,j=cz+b; if(i<0||j<0||i>=HN||j>=HN)continue;
      for(int k=wHead[j*HN+i];k>=0;k=wNext[k]){ const float*w=wl+wSeg[k]*4; float ex=w[2]-w[0],ez=w[3]-w[1],l2=ex*ex+ez*ez+1e-9f; float t=clampf(((S.p.x-w[0])*ex+(S.p.z-w[1])*ez)/l2,0,1); float dx=S.p.x-(w[0]+ex*t),dz=S.p.z-(w[1]+ez*t),d=sqrtf_(dx*dx+dz*dz);
        float s0=(was.x-w[0])*ez-(was.z-w[1])*ex,s1=(S.p.x-w[0])*ez-(S.p.z-w[1])*ex; int through=t>0&&t<1&&s0*s1<0&&d<2; if(!through&&d>=best)continue;   // through: the centre itself crossed the line
        float il=1/sqrtf_(l2); V3 n=d>1e-4f&&!through?V3{dx/d,0,dz/d}:V3{ez*il*sgn(s0),0,-ex*il*sgn(s0)}; best=through?-d:d; bn=n; push=through?R+d:R-d; } }
    if(push<=0)return; S.p=S.p+bn*push; float vn=dot(S.v,bn); if(vn<0){ float hit=-vn,sp=len(S.v); S.v=S.v-bn*(vn*1.12f); S.v=S.v*(1-minf(.25f,.03f*hit)); S.w*=.6f; if(hit>4.2f||(hit>2.6f&&sp>14)){ev|=EV_TREE;crash(WHY_TREE);} } } }

static float predictAir(){ V3 p=S.p,v=S.v; float t=0; for(;t<3.5f;t+=.05f){v.y-=G*.05f;p=p+v*.05f; if(p.y-.95f<ground(p.x,p.z))break;} return t; }
static const Feat* pipeAt(float x,float z,float&side,float&along){ if(!near_[sq(fl32(x),fl32(z))])return 0; for(int i=0;i<nF;i++){const Feat&f=ft[i]; if(f.kind!=3)continue; float dx=x-f.x,dz=z-f.z; along=dx*f.dx+dz*f.dz; side=-dx*f.dz+dz*f.dx; if(along>4&&along<f.len-2&&absf(side)<f.w*.5f+f.h*1.12f+1.5f)return &f;} return 0; }
static void toAir(V3 n){ V3 f,s;frameFromGround(n,f,s); float e=S.edge*.35f; S.af=f;S.au=norm(n*cosf_(e)+s*sinf_(e)); if(S.sw)S.af=S.af*-1;
  S.mode=AIR;S.tMode=0;S.airT=0;S.spin=S.flip=S.grabT=0;S.wp=0;S.takeoffY=S.p.y;S.maxH=0;S.wy=clampf(S.w,-2.5f,2.5f)*.5f;
  float side,al; S.pipe=0; if(const Feat*f=pipeAt(S.p.x,S.p.z,side,al))if(absf(side)>f->w*.5f+f->h*.5f&&S.v.y>1.2f){ S.pipe=1; V3 c{-f->dz*sgn(side),0,f->dx*sgn(side)}; float o=dot(S.v,c),T=2*S.v.y/G,back=(absf(side)-(f->w*.5f+f->h*.86f))/maxf(T,.5f); S.v=S.v-c*(o+clampf(back,.15f,1.6f)); } // over the lip: the way out is sideways, the way back is into the wall
  if(S.popped)S.wy+=I.steer*(1.6f+2.9f*S.charge); S.flipArm=S.aim=0; S.spinArm=assist==2||S.popped; S.pred=S.left=predictAir(); if(assist<2){float k=smooth(.30f,.60f,S.pred);S.wy*=k;} }

static void land(float h,V3 n){ // returns to RIDE or crashes
  const Assist&A=AS[assist]; float vn=-dot(S.v,n); V3 vt=S.v+n*vn; float sp=len(vt); int ty=snowOv>=0?snowOv:snowAt(S.p.x,S.p.z);
  float soft=ty==POWDER?1.3f:ty==ICE?.92f:1.f, big=smooth(.18f,.45f,S.airT);
  float tilt=atan2f_(len(cross(S.au,n)),dot(S.au,n)); V3 f=norm(S.af-n*dot(S.af,n)); float yaw=atan2f_(f.x,-f.z), vy=sp>1.5f?atan2f_(vt.x,-vt.z):yaw; float d=wrap(yaw-vy);
  int sw=absf(d)>PI/2; if(sw){yaw=wrap(yaw+PI);d=wrap(yaw-vy);}
  int spun=(int)(absf(S.spin)/PI+.5f),fl=(int)(absf(S.flip)/(2*PI)+.5f);
  landSpin=sgn(S.spin)*spun*180;landFlip=sgn(S.flip)*fl;landAir=S.airT;landGrab=S.grabT;landVn=vn;
  if(big>.01f){
    if(tilt>A.tiltTol*soft/maxf(big,.4f)){crash(WHY_TILT);return;}
    if(absf(d)>A.yawTol&&sp>3){crash(WHY_YAW);return;}
    if(vn>A.vn*soft){crash(WHY_IMPACT);return;}
    float a=tilt/A.tiltTol,b=absf(d)/A.yawTol,c=vn/(A.vn*soft),e=.45f*a*a+.45f*b*b+.4f*c*c*c; S.bal=clampf(S.bal+e*big*(.5f+.5f*A.balK),0,.92f); landQ=clampf(1-e*1.1f,0,1); if(S.airT>.4f)ev|=EV_LAND; }
  S.mode=RIDE;S.tMode=0;S.yaw=yaw;S.sw=sw;S.w=S.wy*.15f;S.edge=clampf(-d*.5f,-.4f,.4f);S.grace=.35f;S.popped=0;S.lean=0;S.butSpin=0; (void)h; }

static int railCheck(float foot,int fromGround){ if(I.brake>.5f&&fromGround)return 0;
  for(int i=0;i<nF;i++){const Feat&f=ft[i]; if(f.kind!=1&&f.kind!=2)continue; float dx=S.p.x-f.x,dz=S.p.z-f.z,t=dx*f.dx+dz*f.dz,d=-dx*f.dz+dz*f.dx; if(t<0||t>f.len)continue;
    float along=S.v.x*f.dx+S.v.z*f.dz; if(absf(along)<1.5f)continue; float top=baseH(f.x+f.dx*t,f.z+f.dz*t)+slideH(f,t); float tol=f.w*.5f+(assist==2?.12f:.32f);
    if(absf(d)>tol)continue; if(fromGround?(t>1.1f||along<0):(foot>top+.10f||foot<top-.32f||S.v.y>1.5f))continue;
    S.rail=i;S.rs=t;S.rside=d;S.gb=clampf(d*.6f/tol,-.5f,.5f); if(fromGround){V3 n;float h;contact(S.p.x,S.p.z,S.yaw,h,n);toAir(n);S.spin=0;} S.mode=GRIND;S.tMode=0;ev|=EV_GRIND;S.wy*=.3f;S.wp=0;
    V3 a=norm(V3{f.dx,0,f.dz});S.v=a*along+V3{0,S.v.y,0};return 1;} return 0; }

static void stepRide(float dt){
  const Gear&g=GEAR[gear]; const Assist&A=AS[assist]; float h;V3 n; contact(S.p.x,S.p.z,S.yaw,h,n); V3 f,s;frameFromGround(n,f,s);
  float vf=dot(S.v,f),vs=dot(S.v,s),vn=dot(S.v,n); float vt=sqrtf_(vf*vf+vs*vs);
  if(vf<-.35f&&absf(vf)>absf(vs)*.35f){S.yaw=wrap(S.yaw+PI);S.sw^=1;S.edge=-S.edge;f=f*-1;s=s*-1;vf=-vf;vs=-vs;S.brakeSide=-S.brakeSide;}  // now riding switch
  // ---- legs: a spring and damper that also swallows bumps
  float speed=vt; int jump=I.jump>.5f;
  S.tuck+=clampf(I.tuck-S.tuck,-3*dt,3*dt); S.weight+=clampf(I.weight-S.weight,-5*dt,5*dt);
  if(jump){S.charge=minf(1,S.charge+dt/.45f);S.popT=0;} else if(S.prevJump&&S.charge>.12f){S.popT=.20f;S.popped=1;ev|=EV_POP;}
  float L=.96f-.20f*S.tuck-.06f*minf(1,absf(S.edge))-.30f*S.charge*(jump?1:0), k=190,c=15;
  V3 d=speed>.5f?norm(V3{S.v.x,0,S.v.z}):hdir(S.yaw); { float m=0;for(int i=-2;i<=2;i++)m+=rolling(S.p.x+d.x*i*1.5f,S.p.z+d.z*i*1.5f); L-=clampf((rolling(S.p.x,S.p.z)-m*.2f)*(A.absorb+.35f*jump),-.10f,.30f); }
  if(S.popT>0){S.popT-=dt;L=1.02f;k=(166+45*S.charge)*popK[gear];c=5;if(S.popT<=0)S.charge=0;}
  S.rest+=clampf(L-S.rest,-3.2f*dt,(S.popT>0?30.f:3.2f)*dt);
  S.leg=(S.p.y-h)*n.y; float comp=S.rest-S.leg; float N=comp>0?clampf(k*comp*(1+(S.popT>0?0.f:2.2f)*comp*comp)-c*vn,0,62):0;
  if(S.leg<.34f){ if(vn<0){ float hit=-vn; S.v=S.v-n*vn; vn=0; S.bal+=hit*.09f*A.balK; if(hit>(assist==2?3.4f:assist==1?6.f:9.f)){crash(WHY_IMPACT);return;} } S.p=S.p+n*((.34f-S.leg)*.3f); N=maxf(N,30); }
  S.load+=(N-S.load)*minf(1,dt*60);
  if(N<=.01f&&S.leg>S.rest+.015f){S.tGround+=dt; if(S.tGround>(S.popped?.012f:.05f)){S.tGround=0;toAir(n);S.charge=0;S.popT=0;return;}} else S.tGround=0;
  float foot=h; if(railCheck(foot,1))return;
  // ---- snow under the gear
  int ty=snowOv>=0?snowOv:snowAt(S.p.x,S.p.z); Snow q=SN[ty]; float mog=bil(gM,S.p.x,S.p.z); if(mog>.2f&&ty==GROOMED)q.shear=.95f;
  if(ty==CRUST){ float weak=vnoise(S.p.x*.35f,S.p.z*.35f); float brk=(N>G*1.45f||weak>.63f)?1.f:0.f; float was=S.crustB; S.crustB+=(brk-S.crustB)*minf(1,dt*9); if(brk>.5f&&was<.3f&&S.crustB>=.3f)S.bal+=.16f*A.balK;
    const Snow&p=SN[POWDER]; q.glide=lerp(q.glide,.11f,S.crustB);q.bite=lerp(q.bite,p.bite,S.crustB);q.shear=lerp(q.shear,.8f,S.crustB);q.slip=lerp(q.slip,.8f,S.crustB);q.depth=lerp(.02f,.22f,S.crustB);q.drag=.4f*S.crustB; } else S.crustB*=.95f;
  float planing=clampf(speed/9.5f,0,1)*g.floatK*(1-.18f*S.weight-.12f*S.tuck); S.sink+=(q.depth*clampf(1-planing,.24f,1)*clampf(N/G,.3f,1.6f)-S.sink)*minf(1,dt*7);
  float Ns=maxf(N,.0f), gs=-G*s.y;                                      // gravity along the ski's sideways axis
  // ---- what the rider asks for
  float steer=clampf(I.steer,-1,1), brake=clampf(I.brake,0,1), lateral=-gs;
  float toeSide=(goofy?-1.f:1.f)*(S.sw?-1.f:1.f); float heel=(gear==1&&steer*toeSide<0)?.88f:1.f;    // heelside cannot be cranked as far
  if(S.sw&&gear==0)heel*=.8f;
  float hold=minf(tanhf_(1.f)*1.32f*minf(q.shear,1.6f),1.6f);
  float ask=steer*g.maxA*heel*G*(assist==0?.72f:assist==1?1.f:1.18f)*(1-.25f*S.tuck);
  float can=speed*speed/(g.sidecut*.72f)+1.3f; ask=clampf(ask,-can,can);   // you cannot lean into a turn the sidecut cannot make at this speed
  float want=ask+lateral; want=clampf(want,-hold*A.gripCap*G,hold*A.gripCap*G);
  float maxEdge=(gear?(heel<1?56.f:61.f):65.f)*DEG; float low=smooth(1.5f,7.f,speed);                 // no speed, nothing to lean against
  float tgt=clampf(atan2f_(want*lerp(.35f,1,low)+lateral*(1-lerp(.35f,1,low)),G*n.y),-maxEdge,maxEdge);
  int buttering=I.mod>.5f&&!jump&&speed>1.2f&&brake<.3f; S.butter+=((buttering?1.f:0.f)-S.butter)*minf(1,dt*9);
  float slipA=atan2f_(vs,maxf(absf(vf),.4f)); S.slip=slipA;
  // stopped on a flat or in a hollow: after a second, skate out along the heading (help does it alone, full simulation needs the push key)
  if(brake>.05f||speed>4.6f)S.slow=0; else if(speed<1.2f||S.slow>1.f)S.slow+=dt; int skate=S.slow>1.f&&(assist<2||I.tuck>.4f), flat=n.y>.985f;
  // ---- brake: snowplough when slow on skis, otherwise throw it sideways
  float wedgeTop=assist==0?11.f:5.5f; int plough=gear==0&&brake>.05f&&S.weight<.8f&&speed<wedgeTop&&absf(steer)<.55f&&absf(slipA)<.5f; S.wedge+=((plough?brake:0)-S.wedge)*minf(1,dt*8);
  int skid=brake>.05f&&!plough&&speed>.25f; if(!skid||S.brakeSide==0){S.brakeSide=absf(steer)>.15f?sgn(steer):absf(S.edge)>.12f?sgn(S.edge):gear?-toeSide:(S.brakeSide==0?1.f:S.brakeSide);} else if(absf(steer)>.5f&&absf(slipA)<.35f)S.brakeSide=sgn(steer);
  float wT;
  float align=(gear?1.7f:2.1f)*(1+.35f*S.weight);
  if(skid){ float side=S.brakeSide; tgt=side*(11+brake*(ty==ICE?44:30))*DEG*(1-.3f*low*(1-brake)); float dT=side*brake*(gear?84:78)*DEG+steer*.25f; wT=clampf((dT+slipA)*6.5f,-(gear?4.6f:4.f),(gear?4.6f:4.f)); }
  else {
    float tanE=(sinf_(S.edge)/maxf(cosf_(S.edge),.2f)); float hasG=maxf(Ns,.5f*G)*1.32f*minf(sinf_(minf(absf(S.edge)+q.bite,80*DEG))/maxf(cosf_(minf(absf(S.edge)+q.bite,80*DEG)),.17f),q.shear)*(assist==2?1.02f:.90f); float net=clampf(tanE*maxf(Ns,.5f*G),-hasG,hasG)+gs; float bal=net/maxf(speed,1.2f);
    float carve=speed/(g.sidecut*maxf(cosf_(S.edge),.45f))*smooth(1.5f*DEG,9*DEG,absf(S.edge)); float wc=clampf(bal,-carve,carve)*(1+.12f*S.weight);
    float lo=(speed/6.2f)*(speed/6.2f),slow=1/(1+lo*lo); float wind=steer*slipA<0?1-.75f*smooth(6*DEG,32*DEG,absf(slipA)):1.f; float climb=1; if(assist<2&&n.y<.998f){ float off=wrap(S.yaw-atan2f_(n.x,-n.z)); if(off*steer>0)climb=1-smooth(48*DEG,86*DEG,absf(off))*(1-smooth(4.5f,8.f,speed))*(1-maxf(smooth(.9877f,.9962f,n.y),smooth(.965f,.985f,n.y)*(1-smooth(1.8f,2.8f,speed)))); }   // on tracks flatter than 9 to 15 degrees you may point anywhere
    wT=wc*lerp(climb,1,smooth(3,7,speed))+steer*climb*(g.pivot*slow*wind+A.skid*smooth(3,8,speed));
    if(ty==POWDER&&gear==0)wT*=.86f;
    wT+=align*slipA; if(absf(steer)<.05f&&absf(slipA)<.3f){ V3 fall{n.x,0,n.z}; float fl=sqrtf_(n.x*n.x+n.z*n.z); if(fl>.05f){float dd=wrap(atan2f_(n.x,-n.z)-S.yaw); if(!(skate&&flat))wT+=clampf(dd,-1,1)*(assist==0?.10f:.22f)*smooth(.05f,.4f,fl)*(1-smooth(4,14,speed));} (void)fall; }
    if(assist<2&&speed<1.6f&&!(skate&&flat)){float dd=wrap(atan2f_(n.x,-n.z)-S.yaw);if(n.y<.995f&&absf(steer)<.6f)wT+=clampf(dd,-1,1)*.9f*(1-speed/1.6f);}   // standing still: drift towards the fall line
    // edge change while still sliding sideways: help flattens the gear until it is lined up again, full simulation does not
    if(tgt*vs>0&&absf(vs)>.45f*g.catchV){ float a=maxf(A.catchHelp,S.grace>0?.9f:0.f); tgt=lerp(tgt,-sgn(vs)*3.5f*DEG,a); wT+=a*5.5f*slipA; }
  }
  if(S.butter>.02f){ wT=lerp(wT,steer*(gear?4.6f:3.5f),S.butter);tgt=lerp(tgt,-sgn(vs)*5*DEG,S.butter); }
  float inert=gear?.085f:.075f; if(ty==POWDER)inert*=1.7f; S.w+=(wT-S.w)*minf(1,dt/inert); float dyaw=S.w*dt; S.yaw=wrap(S.yaw+dyaw);
  if(S.butter>.4f){S.butSpin+=dyaw;} else if(S.butter<.1f&&absf(S.butSpin)>0){ if(absf(S.butSpin)>2.6f){landSpin=sgn(S.butSpin)*(int)(absf(S.butSpin)/PI+.5f)*180;ev|=EV_BUTTER;} S.butSpin=0; }
  float er=g.edgeRate*(ty==POWDER?.6f:1.f)*(1-.35f*smooth(.5f,1,S.bal)); float de=(tgt-S.edge)*er; float lim=gear?5.2f:7.0f; S.edge+=clampf(de,-lim,lim)*dt;
  // ---- edge force
  float ae=absf(S.edge), side=S.edge*vs; float slipF=tanhf_(vs/q.slip); float cap; int wrong=side>0&&ae>1.5f*DEG;
  if(wrong||ae<1.5f*DEG)cap=.10f+.5f*S.sink; else { float t=minf(ae+q.bite,80*DEG); cap=minf(sinf_(t)/cosf_(t),q.shear); }
  cap*=1-.62f*S.butter; if(absf(vs)<.6f)cap=maxf(cap,minf(.75f,q.shear)*(1-smooth(.2f,.6f,absf(vs)))*(wrong?.35f:1.f));
  float Fs=-Ns*cap*slipF*1.32f; Fs=clampf(Fs,-Ns*q.shear*1.32f,Ns*q.shear*1.32f); if(skid)Fs*=.80f; S.grip=Ns>.5f?clampf(absf(slipF),0,1.2f):0;
  float gw=!skid&&S.butter<.2f&&speed>.6f&&N>2?A.guide*(1-smooth(5.f,11.f,speed))*(1-smooth(50*DEG,85*DEG,absf(slipA))):0;   // see Assist.guide
  if(assist<2&&absf(slipA)<45*DEG&&speed>1.5f)Fs*=1-.55f*minf(1,gw/5);                                                     // what the guide turns, friction does not have to
  if(ty==ICE)Fs*=.88f+.24f*vnoise(S.dist*2.2f,3);                       // chatter
  // ---- drag
  float mu=q.glide+.014f*sinf_(ae)+q.drag*S.sink*(1.1f-.35f*clampf(speed/14,0,1))+.02f*mog; float soft=(ty==POWDER?.0066f:ty==SLUSH?.0064f:ty==CRUST?.0045f*S.crustB:0.f)*(gear?.92f:1.f)*(1+.15f*S.weight); float ploughF=S.wedge*Ns*(.10f+.50f*minf(q.shear,1));
  float cd=lerp(g.cdA,gear?.27f:.23f,S.tuck)*(1-.18f*S.charge); float air=.5f*1.02f*cd/80*len(S.v);
  float Ff=-tanhf_(vf/.15f)*(Ns*mu+ploughF+.05f*Ns*S.butter+soft*speed*speed); float pushV=gear?4.2f:5.8f; if(brake<.05f&&N>1&&I.tuck>.4f&&speed<pushV)Ff+=maxf(0,Ns*mu+(1.9f+G*maxf(f.y,-.05f)*.6f)*(1-smooth(.55f*pushV,pushV,speed)))*(1-.6f*smooth(.55f*pushV,pushV,speed)); else if(speed<4.4f&&brake<.05f&&N>1&&((assist<2&&f.y<-.02f&&speed<1.6f)||(skate&&f.y<.16f)))Ff+=maxf(0,Ns*mu+1.4f+G*f.y*.5f)*(1-smooth(2.6f,4.4f,speed));    // pole or skate until gravity takes over
  S.v=S.v+(V3{0,-G,0}+n*N+s*Fs+f*Ff-S.v*air)*dt;
  if(gw>0)S.v=rot(S.v,n,slipA*minf(1,gw*dt));   // slow gear steers like a rudder: turn the travel, keep the speed
  S.p=S.p+S.v*dt;
  // ---- body and balance
  float sup=atan2f_(Fs,maxf(Ns,2.f)); S.lean+=(clampf(sup,-1.05f,1.05f)-S.lean)*minf(1,dt*11);
  S.carve+=((ae>14*DEG&&speed>5&&!wrong?clampf(1-(absf(slipA)-2.5f*DEG)/(9*DEG),0,1):0)-S.carve)*minf(1,dt*7);
  float bad=0; if(!skid&&S.butter<.2f&&speed>4){ float e=ae-atan2f_(q.shear*1.32f,1.f); if(e>.10f)bad+=e*5.f; }                    // leaning on an edge that is not there
  if(S.weight<-.6f&&speed>14)bad+=.25f; if(ty==POWDER&&S.weight+S.tuck*.8f>.9f&&S.sink>.09f&&speed>5)bad+=.9f;
  S.bal=clampf(S.bal+(bad*A.balK-(bad>0?0.f:.75f))*dt,0,2); if(S.bal>=1){crash(bad>.3f?WHY_WASHOUT:WHY_BALANCE);return;}
  if(S.grace>0)S.grace-=dt;
  else if(A.catchHelp<.5f&&S.butter<.3f&&absf(vs)>g.catchV*(ty==POWDER?2.4f:1)){ static float tc=0; if(wrong&&ae>4*DEG){ev|=EV_CATCH;crash(WHY_CATCH);return;} if(ae<2.5f*DEG&&gear==1){tc+=dt;if(tc>.22f){tc=0;ev|=EV_CATCH;crash(WHY_CATCH);return;}}else tc=0; }
  if(!jump&&S.popT<=0){S.charge=0;S.popped=0;}
}

static void stepAir(float dt){
  const Gear&g=GEAR[gear]; const Assist&A=AS[assist]; S.airT+=dt; S.leg+=(.8f-.22f*(S.grabT>0&&I.mod>.5f)-S.leg)*minf(1,dt*8); S.rest=.96f;S.edge*=1-3*dt;S.lean*=1-3*dt;S.wedge*=1-6*dt;S.sink=0;S.load=0;S.grip=0;S.carve=0;S.butter=0;
  S.tuck+=clampf(I.tuck-S.tuck,-3*dt,3*dt); S.bal=maxf(0,S.bal-.4f*dt);
  float real=smooth(.10f,.30f,S.airT); int grab=I.mod>.5f&&S.airT>.12f; if(grab)S.grabT+=dt;
  if(I.tuck<.3f&&I.brake<.3f&&(assist==2||S.pred>.95f)&&!S.flipArm)S.flipArm=1; if(assist<2)real*=smooth(.30f,.60f,S.pred); float fl=S.flipArm?(I.tuck>.5f?-1.f:0)+(I.brake>.5f?1.f:0):0; float steer=I.steer;
  if(absf(steer)<.3f)S.spinArm=1; if(!S.spinArm)steer=0;                         // with help, a turn key still held over a bump is not a spin: press again, or jump
  if(fl!=0&&S.flipArm==1){ if(assist<2&&S.left<.95f)fl=0; else S.flipArm=2; }                              // with help, no flip that cannot come round in time
  float mx=g.air*(grab?1.22f:1.f);
  V3 look=S.p+S.v*.45f; float e=.6f; V3 nt=norm(V3{ground(look.x-e,look.z)-ground(look.x+e,look.z),2*e,ground(look.x,look.z-e)-ground(look.x,look.z+e)});
  float upr=dot(S.au,nt);
  if((S.tick&7)==0||S.airT<=dt)S.left=predictAir(); else S.left=maxf(0,S.left-dt);
  V3 r=cross(S.af,S.au); float T=maxf(S.left-.04f,.05f); int settling=0;
  if(A.settle>0&&absf(S.flip)>.6f&&(absf(S.wp)>1.2f||upr<.5f)){                 // a flip that has been started is timed to end upright
    float dirn=absf(S.wp)>.4f?sgn(S.wp):sgn(S.flip), e=atan2f_(dot(cross(S.au,nt),r),dot(S.au,nt))*dirn; if(e<-.35f)e+=2*PI; float turns=floorf_((absf(S.wp)*T-e)/(2*PI)+.5f); if(turns<0||fl==0)turns=0; float w=(e+turns*2*PI)/T;
    if(fl==0||T<.85f){ settling=1; S.wp+=(dirn*clampf(w,.0f,10.5f)-S.wp)*minf(1,A.settle*(T<.3f?26:14)*dt); } }
  if(A.settle>0&&!S.aim&&T<.5f&&upr>.55f&&(absf(S.wy)>.6f||absf(S.spin)>.5f)){ // near the ground a spin is aimed at the nearest half turn; what was far off stays a little off
    V3 vh=norm(V3{S.v.x,0,S.v.z}),fh=norm(V3{S.af.x,0,S.af.z}); float d=wrap(atan2f_(fh.x,-fh.z)-atan2f_(vh.x,-vh.z)), end=d+S.wy*T, goal=floorf_(end/PI+.5f)*PI; S.aim=1; S.aimLeft=goal+(end-goal)*(assist?.28f:.08f)-d; }
  if(S.aim)S.wy+=(clampf(S.aimLeft/T,-mx*1.4f,mx*1.4f)-S.wy)*minf(1,(T<.25f?30:16)*dt);
  else if(absf(steer)>.12f)S.wy+=(steer*mx-S.wy)*minf(1,A.airCtl*real*dt);
  else { S.wy*=1-minf(1,(assist==2?.25f:2.2f)*dt); if(A.airAlign>0&&upr>.6f){ V3 vh=norm(V3{S.v.x,0,S.v.z});V3 fh=norm(V3{S.af.x,0,S.af.z}); float dd=wrap(atan2f_(vh.x,-vh.z)-atan2f_(fh.x,-fh.z)); if(absf(dd)>PI/2)dd=wrap(dd+PI); S.wy+=(clampf(dd*4.5f,-4,4)-S.wy)*minf(1,A.airAlign*real*dt);} }
  if(settling){} else if(fl!=0)S.wp+=(fl*7.0f*(grab?1.15f:1.f)-S.wp)*minf(1,A.airCtl*1.5f*real*dt);
  if(fl==0&&!settling){ if(upr>.45f||absf(S.wp)<1.f){ S.wp*=1-minf(1,(assist==2?1.f:5.f)*dt); V3 c=cross(S.au,nt); float a=A.airLevel*dt*(upr<0?.6f:1.f); float l=len(c); if(l>1e-3f){V3 k=c*(1/l);a*=l;S.au=rot(S.au,k,a);S.af=rot(S.af,k,a);} } }
  float dy=S.wy*dt,dp=S.wp*dt; S.af=rot(S.af,S.au,-dy); r=cross(S.af,S.au); S.af=rot(S.af,r,dp);S.au=rot(S.au,r,dp); S.af=norm(S.af-S.au*dot(S.af,S.au)); S.spin+=dy;S.flip+=dp;S.aimLeft-=dy;
  float cd=lerp(g.cdA,.3f,S.tuck); S.v=S.v+(V3{0,-G,0}-S.v*(.5f*1.02f*cd/80*len(S.v)))*dt; S.p=S.p+S.v*dt;
  float yaw=atan2f_(S.af.x,-S.af.z); S.yaw=yaw; float h;V3 n;contact(S.p.x,S.p.z,yaw,h,n); float leg=(S.p.y-h)*n.y; S.maxH=maxf(S.maxH,leg-.9f);
  if(S.airT>.06f&&railCheck(S.p.y-S.leg,0))return;
  if(leg<.96f){ if(dot(S.v,n)<0||leg<.6f){ if(upr<.15f&&S.airT>.3f){S.p.y=h+.4f/n.y;crash(WHY_TILT);return;} S.leg=leg;S.rest=.96f;land(h,n);} }
}

static void stepGrind(float dt){ const Feat&f=ft[S.rail]; float e=.5f; float g0=baseH(f.x+f.dx*(S.rs-e),f.z+f.dz*(S.rs-e))+slideH(f,S.rs-e),g1=baseH(f.x+f.dx*(S.rs+e),f.z+f.dz*(S.rs+e))+slideH(f,S.rs+e); V3 r=norm(V3{f.dx,(g1-g0)/(2*e),f.dz}); V3 up=norm(cross(cross(r,V3{0,1,0}),r));
  float v=dot(S.v,r); v+=(-G*r.y-sgn(v)*(f.kind==1?.055f:.085f)*G)*dt; S.rs+=v*dt*sqrtf_(r.x*r.x+r.z*r.z); S.v=r*v; int jump=I.jump>.5f; if(jump)S.charge=minf(1,S.charge+dt/.35f);
  S.leg+=((.82f-.25f*S.charge)-S.leg)*minf(1,dt*10); S.rside*=1-minf(1,4*dt); float x=f.x+f.dx*S.rs-f.dz*S.rside,z=f.z+f.dz*S.rs+f.dx*S.rside; float top=lerp(ground(x,z),baseH(x,z)+slideH(f,S.rs),smooth(-.1f,1.f,S.rs+(S.tMode>.1f?1.f:0.f))); S.p.x=x;S.p.z=z;S.p.y+=(top+S.leg-S.p.y)*minf(1,dt*30);
  int turn=assist<2||I.mod>.5f; float st=I.steer; if(turn&&absf(st)>.1f)S.wy+=(st*4.2f-S.wy)*minf(1,5*dt); else { V3 fh=norm(V3{S.af.x,0,S.af.z}); float a=wrap(atan2f_(fh.x,-fh.z)-atan2f_(f.dx,-f.dz)); float t=floorf_(a/(PI/2)+.5f)*PI/2; S.wy+=(clampf((t-a)*8,-4,4)-S.wy)*minf(1,8*dt); }
  float c=1; {V3 k=cross(S.au,up);float l=len(k);if(l>1e-3f){k=k*(1/l);S.au=rot(S.au,k,minf(1,10*dt)*l*c);S.af=rot(S.af,k,minf(1,10*dt)*l*c);}} S.af=rot(S.af,S.au,-S.wy*dt);S.af=norm(S.af-S.au*dot(S.af,S.au));S.spin+=S.wy*dt; S.yaw=atan2f_(S.af.x,-S.af.z);
  if(assist==2&&f.kind==2){ S.gb+=(S.gb*1.9f+.5f*(vnoise(S.tMode*2.3f,7)-.5f)-(turn?0:st*2.4f))*dt; S.lean=S.gb*.6f; if(absf(S.gb)>1){crash(WHY_RAIL);return;} }
  S.grip=1; if(absf(v)<.4f&&absf(r.y)<.03f)S.rs=f.len+1;
  int off=S.rs>f.len||S.rs<0, pop=!jump&&S.prevJump&&S.charge>.1f; if(off||pop){ ev|=EV_OFFRAIL; float ch=S.charge; float sp=S.spin; V3 af=S.af,au=S.au; S.mode=AIR;S.tMode=0;S.airT=.1f;S.popped=pop;S.spinArm=1;S.aim=0;S.left=.5f;S.spin=0;S.flip=0;S.grabT=0;S.wp=0;S.flipArm=0;S.pred=pop?.8f:.5f;S.af=af;S.au=au; (void)sp; if(pop){S.v.y+=1.6f+2.f*ch;S.wy+=st*(1.5f+2.5f*ch);} S.charge=0; } }

static void stepCrash(float dt){ float h;V3 n;contact(S.p.x,S.p.z,S.yaw,h,n); float leg=(S.p.y-h)*n.y; S.leg=.35f; float vn=dot(S.v,n); V3 a{0,-G,0};
  if(leg<.35f){ if(vn<0)S.v=S.v-n*(vn*1.22f); S.p=S.p+n*(.35f-leg); V3 t=S.v-n*dot(S.v,n); float sp=len(t); float mu=snowOv==ICE||(snowOv<0&&snowAt(S.p.x,S.p.z)==ICE)?.32f:.62f; if(sp>.05f)a=a-t*(minf(mu*G*n.y+(.09f*sp),sp/dt)*(1/sp)); a=a+n*(G*n.y); S.wp*=1-1.1f*dt;S.wy*=1-1.2f*dt; float cap=sp*1.1f+.0f;S.wp=clampf(S.wp,-cap,cap);S.wy=clampf(S.wy,-cap,cap); }
  S.v=S.v+a*dt;S.p=S.p+S.v*dt; V3 r=cross(S.af,S.au); S.af=rot(rot(S.af,S.au,-S.wy*dt),r,-S.wp*dt);S.au=rot(S.au,r,-S.wp*dt);S.af=norm(S.af-S.au*dot(S.af,S.au)); S.load=G;S.sink*=1-3*dt;S.grip=0;S.carve=0;S.butter=0;S.charge=0;S.tuck=0;
  int help=assist<2; if(help?(S.tMode>.8f&&len(S.v)<2.4f)||S.tMode>2.6f:(S.tMode>1.1f&&len(S.v)<1.2f)||S.tMode>4.5f){ // back on your feet, across the slope so you choose when to go
    float down=atan2f_(n.x,-n.z); S.mode=RIDE;S.tMode=0;S.v=V3{0,0,0};S.yaw=wrap(down+(S.tick&2?1.f:-1.f)*(help?22:62)*DEG);S.w=S.edge=S.lean=0;S.sw=0;S.bal=0;S.rest=.9f;S.grace=.6f;S.popped=0;S.popT=0;contact(S.p.x,S.p.z,S.yaw,h,n);S.p.y=h+.85f/n.y; if(help){V3 f,s;frameFromGround(n,f,s);S.v=f*2.2f;} } }

static void publish(){ V3 f,u; if(S.mode==RIDE){ float h;V3 n;contact(S.p.x,S.p.z,S.yaw,h,n);V3 s;frameFromGround(n,f,s); u=norm(n*cosf_(S.edge)+s*sinf_(S.edge)); if(S.sw)f=f*-1; S.af=f;S.au=u; } else {f=S.af;u=S.au;}
  float gh=ground(S.p.x,S.p.z); float*o=out; float v[]={S.p.x,S.p.y,S.p.z,S.v.x,S.v.y,S.v.z,f.x,f.y,f.z,u.x,u.y,u.z,S.lean,S.leg,S.edge,S.slip,S.load/G,(float)S.mode,(float)(snowOv>=0?snowOv:snowAt(S.p.x,S.p.z)),S.sink,S.bal,
    S.grip,(float)S.sw,S.wedge,S.tuck,S.weight,S.charge,S.carve,S.butter,S.airT,S.spin,S.flip,S.grabT,gh,len(S.v),S.dist,S.top,S.crustB,(float)S.tMode,S.w,landQ,landSpin,landFlip,landAir,landGrab,landVn,(float)crashWhy,S.wp,bil(gM,S.p.x,S.p.z),S.maxH,S.wy,(float)(S.mode==GRIND?ft[S.rail].kind:0),S.butSpin,
    (float)(S.p.x<X0+30||S.p.z<Z0+30||S.p.x>X0+(NX-1)*ST-30||S.p.z>Z0+(NZ-1)*ST-30)}; for(unsigned i=0;i<sizeof v/4;i++)o[i]=v[i]; }

// ------------------------------------------------------------------ interface
EXPORT float* buf_heights(){return gH;} EXPORT unsigned char* buf_snow(){return gS;} EXPORT unsigned char* buf_moguls(){return gM;} EXPORT float* buf_trees(){return tr;} EXPORT float* buf_patch(){return patch;} EXPORT float* buf_out(){return out;}
EXPORT void set_grid(int nx,int nz,float x0,float z0,float st,float mdx,float mdz){NX=nx;NZ=nz;X0=x0;Z0=z0;ST=st;float l=sqrtf_(mdx*mdx+mdz*mdz);mogDX=mdx/l;mogDZ=mdz/l;}
EXPORT int max_trees(){return MAXT;}
EXPORT void set_trees(int n){nT=n;for(int i=0;i<HN*HN;i++)hHead[i]=-1;for(int k=0;k<n;k++){int i=(int)floorf_((tr[k*3]-X0)/8),j=(int)floorf_((tr[k*3+1]-Z0)/8);if(i<0||j<0||i>=HN||j>=HN)continue;hNext[k]=hHead[j*HN+i];hHead[j*HN+i]=k;}}
EXPORT int max_grid(){return MAXG;} EXPORT int max_features(){return MAXF;} EXPORT float* buf_walls(){return wl;} EXPORT int max_walls(){return MAXW;}
EXPORT int set_walls(int n){ nW=n;nWN=0; for(int i=0;i<HN*HN;i++)wHead[i]=-1; for(int k=0;k<n;k++){ const float*w=wl+k*4; float l=sqrtf_((w[2]-w[0])*(w[2]-w[0])+(w[3]-w[1])*(w[3]-w[1])); int m=(int)(l/2)+1,last=-1;
    for(int q=0;q<=m;q++){ float t=q/(float)m; int i=(int)floorf_((w[0]+(w[2]-w[0])*t-X0)/8),j=(int)floorf_((w[1]+(w[3]-w[1])*t-Z0)/8); if(i<0||j<0||i>=HN||j>=HN)continue; int c=j*HN+i; if(c==last||nWN>=MAXWN)continue; last=c; wSeg[nWN]=k;wNext[nWN]=wHead[c];wHead[c]=nWN++; } } return nWN; }
// how far along the line a..b the first wall is (1 = nothing in the way): keeps the camera on this side of it
EXPORT float wall_ray(float ax,float az,float bx,float bz){ float best=1,rx=bx-ax,rz=bz-az,l=sqrtf_(rx*rx+rz*rz); int m=(int)(l/4)+1; for(int q=0;q<=m;q++){ float t=q/(float)m; int cx=(int)floorf_((ax+rx*t-X0)/8),cz=(int)floorf_((az+rz*t-Z0)/8);
    for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++){int i=cx+a,j=cz+b; if(i<0||j<0||i>=HN||j>=HN)continue; for(int k=nW?wHead[j*HN+i]:-1;k>=0;k=wNext[k]){ const float*w=wl+wSeg[k]*4; float sx=w[2]-w[0],sz=w[3]-w[1],den=rx*sz-rz*sx; if(absf(den)<1e-7f)continue; float qx=w[0]-ax,qz=w[1]-az,u=(qx*sz-qz*sx)/den,v=(qx*rz-qz*rx)/den; if(u>0&&u<best&&v>=0&&v<=1)best=u; }}} return best; }
EXPORT void clear_features(){nF=0;for(int i=0;i<1024;i++)near_[i]=0;}
EXPORT void add_feature(int kind,float x,float z,float dx,float dz,float l,float h,float w,float ex){if(nF>=MAXF)return; ft[nF++]={kind,x,z,dx,dz,l,h,w,ex}; if(kind==1||kind==2)return; float r=kind==3?l+w+h*6:maxf(l,ex>0?ex+h*4.2f:0)+w+2; int i0=fl32(x-r),i1=fl32(x+r),j0=fl32(z-r),j1=fl32(z+r); for(int i=i0;i<=i1;i++)for(int j=j0;j<=j1;j++)near_[sq(i,j)]=1;}
EXPORT void configure(int g_,int goofy_,int assist_,int snow_){gear=g_;goofy=goofy_;assist=assist_;snowOv=snow_;}
EXPORT void place(float x,float z,float dx,float dz,float v){ S=State{};S.p={x,0,z};S.yaw=atan2f_(dx,-dz);float h;V3 n;contact(x,z,S.yaw,h,n);S.leg=.9f;S.rest=.95f;S.p.y=h+.9f/n.y;V3 f,s;frameFromGround(n,f,s);S.v=f*v;S.grace=.5f;ev=0;publish(); }
EXPORT void input(float steer,float tuck,float brake,float weight,int jump,int mod){I={clampf(steer,-1,1),clampf(tuck,0,1),clampf(brake,0,1),clampf(weight,-1,1),(float)jump,(float)mod};}
EXPORT unsigned step(int n){ const float dt=1/240.f; ev=0; for(int i=0;i<n;i++){ S.tick++;S.tMode+=dt; V3 was=S.p; switch(S.mode){case RIDE:stepRide(dt);break;case AIR:stepAir(dt);break;case GRIND:stepGrind(dt);break;default:stepCrash(dt);} if(S.mode!=GRIND)trees(); walls(was); S.prevJump=I.jump>.5f; float v=len(S.v); S.dist+=v*dt; if(S.mode!=CRASH)S.top=maxf(S.top,v); } publish(); return ev; }
// ran into somebody: thrown off along the push, most of the speed gone
EXPORT void shove(float x,float z){ if(S.mode==CRASH)return; S.v.x+=x;S.v.z+=z;S.bal+=.12f; publish(); } // a brush against somebody
EXPORT void knock(float x,float z){ if(S.mode==CRASH)return; S.v=S.v*.55f; S.v.x+=x;S.v.z+=z; S.v.y+=1.1f; ev=0; crash(WHY_PERSON); publish(); }
// shape and length of the board or skis: multipliers on the standard one (1 = the gear the tests are written for)
EXPORT void tune(int g,float sidecut,float edge,float grip,float floats,float pop,float spin){ const Gear&b=BASE[g]; Gear&o=GEAR[g]; o=b; o.sidecut*=clampf(sidecut,.6f,1.7f);o.edgeRate*=clampf(edge,.7f,1.3f);o.maxA*=clampf(grip,.85f,1.15f);o.floatK=minf(.99f,o.floatK*clampf(floats,.8f,1.35f));o.air*=clampf(spin,.7f,1.3f);popK[g]=clampf(pop,.85f,1.15f);}
EXPORT float height(float x,float z){return ground(x,z);}
EXPORT void sample_patch(float x,float z,float st,int nx,int nz){for(int j=0;j<nz;j++)for(int i=0;i<nx;i++)patch[j*nx+i]=ground(x+i*st,z+j*st);}
