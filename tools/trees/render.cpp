// Photographs a scanned tree (millions of needles) from all sides, lying snow included. in: raw arrays from prep.py  out: raw RGBA + normal/shade
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <algorithm>
#include <string>
#include <thread>
using namespace std; typedef unsigned char u8;
struct V{float x,y,z;}; static V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} static V nrm(V a){float l=sqrtf(dot(a,a))+1e-9f;return a*(1/l);}
template<class T> vector<T> rd(string f){FILE*p=fopen(f.c_str(),"rb");if(!p){perror(f.c_str());exit(1);}fseek(p,0,2);long n=ftell(p);rewind(p);vector<T> v(n/sizeof(T));if(fread(v.data(),1,n,p)!=(size_t)n)exit(1);fclose(p);return v;}
static float h3(int x,int y,int z){unsigned h=x*374761393u+y*668265263u+z*2147483647u;h=(h^(h>>13))*1274126177u;return ((h^(h>>16))&0xffff)/65535.f;}
static float vn(V p){int i=floorf(p.x),j=floorf(p.y),k=floorf(p.z);float u=p.x-i,v=p.y-j,w=p.z-k;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);float r=0;for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int c=0;c<2;c++)r+=h3(i+a,j+b,k+c)*(a?u:1-u)*(b?v:1-v)*(c?w:1-w);return r;}
int main(int c,char**v){ // dir CW CH AZ height halfwidth snow larch
  string d=v[1];int CW=atoi(v[2]),CH=atoi(v[3]),AZ=atoi(v[4]);float HT=atof(v[5]),HW=atof(v[6]),SN=atof(v[7]);int larch=atoi(v[8]);
  auto P=rd<V>(d+"/pos");auto C=rd<u8>(d+"/col");auto I=rd<unsigned>(d+"/idx");auto K=rd<u8>(d+"/kind");size_t nt=I.size()/3; // C: rgb per vertex (linear*255), K per tri: 0 wood 1 needle
  // --- top view: what the sky sees
  const float cs=.035f;int TN=int(2*HW/cs);vector<float> top(TN*TN,-9);
  for(size_t t=0;t<nt;t++){V a=P[I[t*3]],b=P[I[t*3+1]],e=P[I[t*3+2]],m=(a+b+e)*(1/3.f);for(V q:{a,b,e,m}){int i=(q.x+HW)/cs,j=(q.z+HW)/cs;if(i>=0&&j>=0&&i<TN&&j<TN)top[j*TN+i]=max(top[j*TN+i],q.y);}}
  // --- density -> how much sky reaches each 25 cm box
  const float vs=.25f;int NX=int(2*HW/vs)+2,NY=int(HT/vs)+4;vector<float> D(NX*NX*NY,0),S(D.size(),1);auto at=[&](int i,int j,int k){return (k*NX+j)*NX+i;};
  for(size_t t=0;t<nt;t++){V a=P[I[t*3]],b=P[I[t*3+1]],e=P[I[t*3+2]],m=(a+b+e)*(1/3.f),n=cross(b-a,e-a);int i=(m.x+HW)/vs,j=(m.z+HW)/vs,k=m.y/vs;if(i>=0&&j>=0&&k>=0&&i<NX&&j<NX&&k<NY)D[at(i,j,k)]+=.25f*sqrtf(dot(n,n))/(vs*vs*vs);}
  vector<V> dirs;for(int r=0;r<4;r++)for(int a=0;a<8;a++){float e=(r+.5f)/4*1.45f,z=a*.785f+r*.4f;dirs.push_back({cosf(z)*cosf(e),sinf(e),sinf(z)*cosf(e)});}
  for(int k=0;k<NY;k++)for(int j=0;j<NX;j++)for(int i=0;i<NX;i++){float s=0;for(V q:dirs){float o=0;for(int r=1;r<16;r++){int x=lroundf(i+q.x*r),y=lroundf(k+q.y*r),z=lroundf(j+q.z*r);if(x<0||z<0||y<0||x>=NX||z>=NX||y>=NY)break;o+=D[at(x,z,y)]*vs;}s+=expf(-1.1f*o)*(.4f+.6f*q.y);}S[at(i,j,k)]=s/(dirs.size()*.72f);}
  auto sky=[&](V p){float x=(p.x+HW)/vs-.5f,y=p.y/vs-.5f,z=(p.z+HW)/vs-.5f;int i=floorf(x),k=floorf(y),j=floorf(z);float r=0;for(int a=0;a<8;a++){int ii=min(max(i+(a&1),0),NX-1),jj=min(max(j+(a>>1&1),0),NX-1),kk=min(max(k+(a>>2),0),NY-1);r+=S[at(ii,jj,kk)]*((a&1)?x-i:1-x+i)*((a>>1&1)?z-j:1-z+j)*((a>>2)?y-k:1-y+k);}return min(1.f,max(0.f,r));};
  const int SS=3;int W=CW*SS,H=CH*SS;vector<u8> oc(CW*AZ*CH*4),on(CW*AZ*CH*4);
  auto view=[&](int az){ float ph=az*2*M_PI/AZ,el=.09f,cp=cosf(ph),sp=sinf(ph);V X{cp,0,-sp},Z0{sp,0,cp},Y{-Z0.x*sinf(el),cosf(el),-Z0.z*sinf(el)},Z{Z0.x*cosf(el),sinf(el),Z0.z*cosf(el)}; // Z points to the viewer
    vector<float> zb(W*H,-1e9f),px(W*H*7,0);float sc=min(H/HT,W/(2*HW));
    auto tri=[&](V a,V b,V e,V col0,V col1,V col2,float snow,V nn,float ao){ V q[3]={a,b,e};float sx[3],sy[3],sz[3];for(int i=0;i<3;i++){sx[i]=dot(q[i],X)*sc+W*.5f;sy[i]=H-dot(q[i],Y)*sc;sz[i]=dot(q[i],Z);}
      float A=(sx[1]-sx[0])*(sy[2]-sy[0])-(sx[2]-sx[0])*(sy[1]-sy[0]);int x0=max(0,(int)floorf(min({sx[0],sx[1],sx[2]}))),x1=min(W-1,(int)ceilf(max({sx[0],sx[1],sx[2]}))),y0=max(0,(int)floorf(min({sy[0],sy[1],sy[2]}))),y1=min(H-1,(int)ceilf(max({sy[0],sy[1],sy[2]})));if(fabsf(A)<1e-6f)return;
      for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float u=((sx[1]-x-.5f)*(sy[2]-y-.5f)-(sx[2]-x-.5f)*(sy[1]-y-.5f))/A,w=((sx[2]-x-.5f)*(sy[0]-y-.5f)-(sx[0]-x-.5f)*(sy[2]-y-.5f))/A,t=1-u-w;if(u<0||w<0||t<0)continue;float z=u*sz[0]+w*sz[1]+t*sz[2];int k=y*W+x;if(z<=zb[k])continue;zb[k]=z;float*o=&px[k*7];V co=col0*u+col1*w+col2*t;o[0]=co.x;o[1]=co.y;o[2]=co.z;o[3]=dot(nn,X);o[4]=dot(nn,Y);o[5]=ao;o[6]=snow;}};
    for(size_t t=0;t<nt;t++){unsigned i0=I[t*3],i1=I[t*3+1],i2=I[t*3+2];V a=P[i0],b=P[i1],e=P[i2],m=(a+b+e)*(1/3.f),n=nrm(cross(b-a,e-a));if(dot(n,Z)<0)n=n*-1;
      auto cl=[&](unsigned i){return V{C[i*3]/255.f,C[i*3+1]/255.f,C[i*3+2]/255.f};};float ao=sky(m);V crown=nrm(V{m.x,.55f*hypotf(m.x,m.z)+.25f,m.z});V nn=K[t]?nrm(n*.55f+crown):n;tri(a,b,e,cl(i0),cl(i1),cl(i2),0,nn,ao);
      if(SN>0){int i=(m.x+HW)/cs,j=(m.z+HW)/cs;float ty=(i>=0&&j>=0&&i<TN&&j<TN)?top[j*TN+i]:-9;float ex=ty-m.y;float g=vn(m*1.7f)*.6f+vn(m*5.f)*.4f;if(ex<.07f&&g<SN&&ao>.25f){float s=larch?1.5f:(K[t]?3.4f:1.25f);V up{0,.025f,0};float w=.80f+.08f*vn(m*20.f);V co{w*.97f,w*.985f,w};auto f=[&](V p){V q=m+(p-m)*s;return q+up;};tri(f(a),f(b),f(e),co,co,co,1,nrm(V{0,1,0}+crown*.5f+n*.25f),min(1.f,ao*1.25f));}}}
    for(int y=0;y<CH;y++)for(int x=0;x<CW;x++){float s[7]={0},c_=0;for(int b=0;b<SS;b++)for(int a=0;a<SS;a++){int k=(y*SS+b)*W+x*SS+a;if(zb[k]>-1e8f){c_++;for(int i=0;i<7;i++)s[i]+=px[k*7+i];}}int o=(y*CW*AZ+az*CW+x)*4;float q=c_?1/c_:0;auto g=[&](float l){return (u8)min(255.f,max(0.f,powf(l,1/2.2f)*255+.5f));};oc[o]=g(s[0]*q);oc[o+1]=g(s[1]*q);oc[o+2]=g(s[2]*q);oc[o+3]=(u8)(c_*255/(SS*SS));auto e=[&](float l){return (u8)min(255.f,max(0.f,l*255+.5f));};on[o]=e(s[3]*q*.5f+.5f);on[o+1]=e(s[4]*q*.5f+.5f);on[o+2]=e(s[5]*q);on[o+3]=e(s[6]*q);} };
  vector<thread> T;for(int k=0;k<4;k++)T.emplace_back([&,k]{for(int a=k;a<AZ;a+=4)view(a);});for(auto&t:T)t.join();
  for(auto [n,b]:{pair<string,vector<u8>*>{"c",&oc},{"n",&on}}){FILE*f=fopen((d+"/out_"+n).c_str(),"wb");fwrite(b->data(),1,b->size(),f);fclose(f);} }
