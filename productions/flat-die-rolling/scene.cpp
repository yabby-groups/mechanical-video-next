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
vector<unsigned char> frame(int n,int w){
 float t=n/30.f;
 bool pairView=t>=macroAt&&t<press;bool first=t<travel,top=!first&&t<macroAt,detail=t>=macroAt&&t<flow,section=t>=press&&t<finish;
 float k=S(.14,travel-.34,t),x=-9+18*S(0,travel,t);
 float tilt=61,yaw=0,width=82;V c={x,0,1};
 if(top){float T=S(traverse-.55,macroAt,t);x=-19+38*T;k=.18+.8*T;tilt=5;width=85;c={0,-1.5,4};}
 if(detail){float T=S(macroAt,flow,t);x=-13+26*T;k=.12+.88*S(press,flow-.85,t);tilt=58;yaw=-34;width=48;c={x,3,-1};}
 if(pairView){tilt=52;yaw=0;c={0,0,-3};width=82;}
 if(section){x=0;tilt=89.95;k=t<flow?S(press+.2,press+2.78,t):S(flow+.64,flow+3,t);
 width=t<flow?39-14*S(press,flow,t):31-11*S(flow+2.15,finish-.97,t);c={5.2,0,-.49};}
 if(t>=finish){x=0;tilt=62;k=1;width=79;c={0,0,0};}
 Model M;float spin=-x/R/RAD;
 if(t>=finish)spin=-108*(t-finish+.62f);
 if(!pairView)bolt(M,x,spin,k,section);
 if(pairView){
   for(int side:{-1,1}){
     size_t start=M.faces.size();die(M,side,0,1,15);
     for(size_t i=start;i<M.faces.size();i++)for(Pt* q:{&M.faces[i].a,&M.faces[i].b,&M.faces[i].c}){
       if(side<0){q->p=q->p.xrot(180);q->n=q->n.xrot(180);q->p.z-=7.75f;}
       q->p=q->p.xrot(10);q->n=q->n.xrot(10);q->p.x+=side*17;
     }
   }
 }
 if(t<macroAt){die(M,1,x,k,85);if(top)die(M,-1,x,k,85);}
 if(section){
    float dist=.993*(1-k)+10*(t<flow?S(press+3.1,flow-.25,t):S(flow+3.04,flow+4.4,t));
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
     float endX=13*S(macroAt+.52,press-.29,t);
     s.line({17.f*j-13,5.46f,-2.9f},{17.f*j+endX,5.46f,-2.9f-(endX+13)*pitch/(2*pi*R)},.53,orange);
   }
 }
 if(top){
    s.line({-26,-16,7},{23,-16,7},.36,cyan);
    V p={x-9,16,7.6};s.line(p,p+V{17,0},.6,orange);
    for(int i:{-1,1})s.line(p+V{17,0},p+V{14,1.45f*i},.54,orange);
 }
 if(section&&t>=flow){
    for(int j:{-1,1})s.line({j*R,0,-15},{j*R,0,7.26},.24,orange);
    for(int j:{-1,1}){
      V a={R-.2f,0,0},b={R+.8f*k,0,1.62f*j*k};
      if(k>.18){s.line(a,b,.17,white);s.line(b,b+V{-.47f,0,-.1f*j},.11,white);s.line(b,b+V{.03f,0,-.48f*j},.11,white);}
    }
 }
 vector<unsigned char> out(w*s.h*3);auto dst=out.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=clamp(v,0.f,255.f);return out;
}
#include "writer.h"
