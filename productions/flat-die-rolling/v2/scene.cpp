// SPDX-License-Identifier: GPL-3.0-or-later
#include "studio.h"
#include "timing.h"
constexpr float R=6.4f, pitch=3.25f, pi=3.14159265f;
float tooth(float u){return clamp((fabsf(u-roundf(u))-.25f)*4.85f,-1.f,1.f);}
float height(float u,float k){return R+.96f*k*tooth(u)-.033f*k*k;}
void bolt(Model&m,float x,float angle,float k,bool section){
 m.B={{x,0,0},angle};m.lathe(TOOL,{{0,11},{9.3,11},{10.2,11.8},{10.2,16.63},{9.15,17.32},{0,17.32}},6,30);
 m.lathe(THREAD,{{0,9.43},{R,9.43},{R,10.4},{8.55,10.53},{8.55,11.03},{0,11.03}});
 m.B.p=m.B.at({6.35,0,17.3});m.disk(AMBER,1.03,0,.08,.04);
 m.B={{x,0,0}};
 for(int i=0;i<(section?60:120);i++){
   auto at=[&](int j,float z){V u=unit(3*j);float phase=z/pitch-(3*j-angle)/360.f;
    float gain=k*S(-17.9,-15.2,z)*(1-S(7.45,9.49,z));
    float r=height(phase,gain)-.83f*(1-S(-18,-16.84,z));
    float slope=(height(phase+.002,gain)-height(phase-.002,gain))/(.004*pitch);
    return m.point(u*r+up*z,norm(u-up*slope));};
   for(int l=0;l<352;l++){
     float z=-18+l*.078125f,b=z+.078125f;
     Pt a1=at(i,z),a2=at(i+1,z),a3=at(i+1,b),a4=at(i,b);
     m.quad(a1,a2,a3,a4,TOOL);
     if(section&&(i==0||i==59)){
       int j=i==0?0:60;V N={0,-1,0};m.quad(m.point({0,0,z},N),{at(j,z).p,N},{at(j,b).p,N},m.point({0,0,b},N),AZURE);
     }
   }
 }
 m.disk(POST,5.57,-18.04,-17.96,.02);
}
void die(Model&m,int side,float x,float k,float half){
 float slide=side>0?2*x:0;
 m.B={};
 float y=side*(R+6.1);
 for(int i=0;i<144;i++){
   auto vertex=[&](int j,float z,bool base=false){
     float local=(j/72.f-1)*half;
     float phase=z/pitch-side*.25f+side*local/(2*pi*R);
     float dep=height(phase,1)+(1-k)*.993f;
     V pos={local+slide,side*(base?R+7.2f:dep),z};
     float slope=(height(phase+.01,1)-height(phase-.01,1))/(.02*pitch);
     return Pt{pos,norm(V{0,float(-side),slope})};
   };
   for(int l=0;l<200;l++){float a=-15.125f+l*.1125f,b=a+.1125f;
     m.quad(vertex(i,a),vertex(i+1,a),vertex(i+1,b),vertex(i,b),STEEL);
     if(l==0||l==199){
       float z=l==0?a:b;
       auto top=[&](int j,bool B){Pt p=vertex(j,z,B);p.n=up;return p;};
       m.quad(top(i,0),top(i+1,0),top(i+1,1),top(i,1),POST);
     }
   }
 }
 m.B={{slide,y,7.45}};
 for(int i=-int(half/7);i<=int(half/7);i++){
   m.B.p.x=slide+i*7.f;
   m.disk(side>0?AMBER:AZURE,.75,0,.08,.03,20);
 }
}
// Axial comparison, one pitch at a time. The cutter removes stock.
void cutThread(Model&m,float u){
 float tip=-5.3f+10.6f*S(.04,.95,u);
 for(int j=0;j<440;j++){
  auto point=[&](int i,bool edge){
   float z=-14+i*.052f;
   float h=R-.93f*(1-tooth(z/pitch))*(1-S(tip-.18,tip+.68,z));
   return Pt{{edge?h:-R,0,z},{0,-1,0}};
  };
  m.quad(point(j,false),point(j,true),point(j+1,true),point(j+1,false),AZURE);
 }
 float d=R-.93f*(1-tooth(tip/pitch));
 m.B={};auto q=[](float x,float z){return Pt{{x,-.03f,z},{0,-1,0}};};
 m.tri(q(d,tip),q(d+4,tip-1.16),q(d+4,tip+1.16),AMBER);
 m.quad(q(d+4,tip-1.16),q(d+8,tip-1.16),q(d+8,tip+1.16),q(d+4,tip+1.16),IVORY);
 for(int j=0;j<int(90*S(.02,.42,u));j++){
  auto at=[&](int i,float delta){float a=i*.085f,l=1.28-.008*i+delta;return q(d+1.46f+l*cosf(a+3.14),tip+1.43f+l*sinf(a+3.14));};
  m.quad(at(j,0),at(j,.19),at(j+1,.19),at(j+1,0),IVORY);
 }
}
vector<unsigned char> frame(int n,int w){
 float t=n/30.f;int b=0;while(b<10&&t>=cue[b+1])b++;
 float u=sat((t-cue[b])/(cue[b+1]-cue[b]));
 Model M;float width=76,tilt=62,yaw=0,k=1,x=0,spin=0,dist=0;V c={0,0,0};
 bool top=b==2||b==4||(b==5&&u<.46),pairView=b==5&&u>=.46;
 bool section=(b==0&&u>.40)||b==7||b==8||b==9||(b==10);
 if(b==0&&!section){
  k=S(0,.29,u);x=-8+16*S(0,.40,u);c.x=x;spin=-x/R/RAD;die(M,1,x,k,77);width=68;
 }
 if(b==1&&u<.68){cutThread(M,u/.68);c={5,0,.15};width=26;tilt=89.95;}
 if(top){
  float travel=b==2?S(.13,.96,u):b==4?S(.18,.85,u):S(0,.46,u);
  x=-16+32*travel;k=.06+.94*travel;tilt=b==2?17-13*S(.08,.47,u):3;width=83;c={0,-.5,4};
  spin=-x/R/RAD;die(M,1,x,k,85);die(M,-1,x,k,85);
 }
 if(b==3){
  tilt=11;float v=S(.45,.97,u);x=-14+28*v;spin=-x/R/RAD;
  M.B={{x,0,0},spin};M.lathe(BRASS,{{0,-18},{6.4,-14},{6.4,12},{0,12}},36);
  M.B.p=M.B.at({4,0,12});M.disk(INK,1,0,.06,.02);
  for(int j:{-1,1}){M.B={{j>0?2*x:0,j*8.56f,0}};M.forge({{-41,-2.15},{41,-2.15},{41,2.15},{-41,2.15}},j>0?IVORY:POST,10,.2);}
 }
 if(pairView){tilt=52;c={0,0,-3};width=82;}
 if(b==6){width=42;tilt=74;c={0,0,-3.2};spin=-360*S(.02,.47,u);}
 if(section){
   tilt=89.95;width=29;c={5.2,0,-.55};
   if(b==0){width=30-7*S(.5,.9,u);dist=13;}
   if(b==7){k=.38*S(.1,.43,u)+.62*S(.48,.97,u);dist=.993*(1-k);width=31-11*S(.15,.8,u);}
   if(b==8){dist=10*S(.01,.38,u);width=22+20*S(.29,.86,u);c.x=5*(1-S(.26,.82,u));}
   if(b==9){k=1-.67*S(.25,.46,u)+.67*S(.62,.77,u);dist=.993*(1-k);width=26-10*S(.03,.37,u);c.x=6.55;}
   if(b==10){dist=18;k=1-S(.02,.15,u)+S(.23,.45,u);width=35-12*S(.03,.69,u);}
 }

 if(b==1&&u>=.68){bolt(M,0,0,0,false);die(M,1,0,0,53);}
 if(b!=1&&b!=3&&!pairView)bolt(M,x,spin,k,section);
 if(pairView){
   for(int side:{-1,1}){
     size_t start=M.faces.size();die(M,side,0,1,15);
     for(size_t i=start;i<M.faces.size();i++)for(Pt* q:{&M.faces[i].a,&M.faces[i].b,&M.faces[i].c}){
       if(side<0){q->p=q->p.xrot(180);q->n=q->n.xrot(180);q->p.z-=7.75f;}
       q->p=q->p.xrot(10);q->n=q->n.xrot(10);q->p.x+=side*17;
     }
   }
 }
 if(section){
    for(int i=0;i<360;i++){
       auto A=[&](int j,int f){float z=-14+j*.065;return Pt{{f?19.f:height(z/pitch,1)+dist,0,z},{0,-1,0}};};
       M.quad(A(i,0),A(i+1,0),A(i+1,1),A(i,1),POST);
       auto B=[&](int j){return Pt{A(j,0).p+V{.18f,-.02f,0},{0,-1,0}};};
       M.quad(A(i,0),A(i+1,0),B(i+1),B(i),TOOL);
    }
 }
 Surface s(w,Camera(c,width,tilt,yaw,w));s.shade(M);
 if(pairView){
   for(int j:{-1,1}){
     float endX=13*S(.5,.92,u);
     s.line({17.f*j-13,5.46f,-2.9f},{17.f*j+endX,5.46f,-2.9f-(endX+13)*pitch/(2*pi*R)},.53,orange);
   }
 }
 if(b==1&&u<.68){
  float z=-5.3f+10.6f*S(.04,.95,u/.68f);
  float d=R-.93f*(1-tooth(z/pitch));
  s.line({R,0,-7},{R,0,7},.12,orange);
  for(int j=0;j<int(90*S(.02,.42,u/.68f));j++){
   auto chip=[&](int i){float a=i*.085f,l=1.36-.008*i;return V{d+1.46f+l*cosf(a+3.14),0,z+1.43f+l*sinf(a+3.14)};};
   s.line(chip(j),chip(j+1),.23,white);
  }
 }
 if(pairView)for(float a:{-17.f,17.f})for(int j=-13;j<12;j+=3)s.line({a+j,5.46,-2.9},{a+j+1.65f,5.46,-2.9},.17,white);
 if(top||b==3){
  s.line({-27,-16,7},{27,-16,7},.32,cyan);
  float start=b==3?-28:-32;
  s.line({start,16,10},{2*x,16,10},.52,orange);
  for(int i:{-1,1})s.line({2*x,16,10},{2*x-2,16+i*1.f,10},.45,orange);
  if(b==4){s.line({-16,0,17.6},{x,0,17.6},.36,cyan);for(float j:{-16.f,x})s.line({j,-1.6,17.6},{j,1.6,17.6},.38,cyan);}
 }
 if(b==6){
  // A crest advances axially by pitch in one revolution. Follow it on the near side.
  float nturn=S(.02,.47,u);
  V start={0,-7.33,-1.75f*pitch},end=start+up*(nturn*pitch);
  s.line(start,end,.28,orange);
  s.arc(end,.52,0,360,.49,cyan);s.arc(start,.45,0,360,.25,orange);
  for(int i=0;i<200;i++){
   float a=-180+i*.9f;float z=pitch*(a/360-spin/360-1.5f);
   for(int j=-1;j<=2;j++)s.line(unit(a)*7.31+up*(z+j*pitch),unit(a+.9)*7.31+up*(z+(j+.0025f)*pitch),.29,j==0?cyan:orange,j==0?1.f:S(.60,.86,u));
  }
 }
 if(section){
  for(int j:{-1,1})s.line({j*R,0,-15},{j*R,0,7.26},.17,orange);
  if(b==7)for(int j:{-1,1}){
    V a={R-.2f,0,0},d={R+.8f*k,0,1.62f*j*k};
    if(k>.18){s.line(a,d,.14,white);s.line(d,d+V{-.47f,0,-.1f*j},.1,white);s.line(d,d+V{.03f,0,-.48f*j},.1,white);}
  }
  if(b==9){
   for(int j=-100;j<100;j++){
    auto face=[&](int i){float z=.055f*i;return V{height(z/pitch,1)+dist,0,z};};
    s.line(face(j),face(j+1),.095,white);
   }
   if(u>.70)for(float z:{-3.25f,0.f,3.25f}){
    float a=10.2-2.7*S(.7,.97,u);
    s.line({12,0,z},{a,0,z},.22,red);
    for(float j:{-1.f,1.f})s.line({a,0,z},{a+.6f,0,z+.34f*j},.18,red);
   }
  }
 }
 vector<unsigned char> out(w*s.h*3);auto dst=out.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=clamp(v,0.f,255.f);return out;
}
#include "writer.h"
