// SPDX-License-Identifier: GPL-3.0-or-later
#include "studio.h"
#include "timing.h"
void slab(Model&m,V c,float x,float y,float h,int mat,float rad=.38){
 m.B={c};Path P;
 for(int i=0;i<4;i++)for(int j=0;j<=6;j++){
   V v=unit(90*i+15*j);P.push_back(V{(i==0||i==3?1:-1)*(x-rad),(i<2?1:-1)*(y-rad)}+v*rad);}
 m.forge(P,mat,h,min(.16f,h*.46f));
}
void rod(Model &m,V a,V b,float r,int mat){
 V axis=norm(b-a),u=norm(V{axis.y,-axis.x}),v={-axis.x*axis.z,-axis.y*axis.z,axis.x*axis.x+axis.y*axis.y};v=norm(v);
 for(int i=0;i<12;i++){
  auto pt=[&](V c,int j){V n=u*cosf(j*30*RAD)+v*sinf(j*30*RAD);return Pt{c+n*r,n};};
  m.quad(pt(a,i),pt(b,i),pt(b,i+1),pt(a,i+1),mat);
 }}
void washer(Model &m,bool front,float angle,float y,bool rear,float pull,float twist){
 for(int j:{-1,1}){
    slab(m,{j*15.6f,0,0},.48,21,13.5,TOOL);
    slab(m,{0,j*21.f,0},16.11,.52,13.9,TOOL);
    slab(m,{j*12.2f,-22.2f,0},1.75,.73,12.2,BLACK);
 }
 if(front){
   slab(m,{0,0,13.6},16,20.9,.55,IVORY);
   slab(m,{0,16.8,14.25},15.8,3.36,.24,TOOL);
   slab(m,{-10,16.9,14.6},5.2,2.4,.22,IVORY);
   slab(m,{-10,15.7,14.91},3.61,.28,.09,POST,.14);
   slab(m,{9,16.9,14.7},5.33,2.13,.18,INK);
   for(int i=0;i<6;i++)slab(m,{6+i*1.2f,17.4,14.92},.36,.18,.04,AZURE,.09);
   m.B={{0,16.8,14.6}};m.disk(BLACK,2.8,0,.48,.12);m.disk(TOOL,2.55,.46,1.52,.25);
   m.B={{0,-1.7,14.2}};m.disk(STEEL,13.36,0,.45,.24);m.disk(BLACK,12.8,.43,1.05,.35);m.disk(INK,10.9,1,1.16,.08);
   m.lathe(POST,{{8.6,1.17},{9.9,1.85},{10.85,2.14},{11.37,2},{12.6,1.11}});
   m.lathe(STEEL,{{12.15,1.46},{12.55,1.44},{12.7,1.3}});
   slab(m,{10,-17,14.3},3.5,1.9,.2,TOOL);
 }
 if(rear){
   slab(m,{0,0,-13.85},15.75,20.6,.35,STEEL);
   slab(m,{0,0,-14.24},13.56,18,.15,POST);
   for(int i=0;i<6;i++)slab(m,{0,-16+i*.87f,-14.5},5.4,.21,.11,BLACK,.17);
   m.B={{10,17.4,-14.35}};m.disk(BLACK,1.4,-1.6,0,.18);m.disk(TOOL,1,-2.21,-1.59,.11);
 }
 m.B={{0,y,0}};m.lathe(AZURE,{{11.48,11},{12.29,11},{12.69,10.28},{12.69,-9.8},{12,-10.4},{0,-10.4}});
 m.lathe(STEEL,{{0,-7.3},{11,-7.3},{11,10.48},{10.6,10.91},{10.17,10.91},{9.93,10.46},{9.93,-6.9},{0,-6.9}});
 m.disk(POST,9.86,-6.9,-6.6,.12);
 for(int i=0;i<36;i++){
   for(int j=0;j<3;j++){m.B={V{0,y,-6.56}+unit(i*10+angle)*(6.1+1.06*j)};m.disk(BLACK,.245,-.03,.07,0,12);}
   if(i%12==0){m.B={V{0,y,0}+unit(i*10+angle)*9.84f,angle+i*10};m.lathe(BRASS,{{0,-6.57},{.93,-6.53},{.95,8.35},{.64,9},{0,9}},16);}
 }
 for(int j:{-1,1}){
   V A={j*12.84f,20.6,2},B={j*8.1f,y+9.68f,2};
   auto helix=[&](int i){return mix(A,B,i/96.f)+V{.93f,0,0}*cosf(30*RAD*i)+up*(.91*sinf(30*RAD*i));};
   for(int i=0;i<96;i++)rod(m,helix(i),helix(i+1),.21,BRASS);
   rod(m,helix(96),B,.28,BRASS);
   V low={j*13.7f,-20.66,4},high={j*8.f,y-9.58f,4};
   rod(m,low,high,.53,TOOL);rod(m,low,low+norm(high-low)*6,.93,RED);
   if(!front)continue;
   for(int k:{-1,1}){
    if(!rear)slab(m,{j*11.13f,y+k*6.11f,-13.99},4.78,1.67,.33,STEEL);
    V c={j*8.55f,y+k*6.11f,-10.4};
    if(rear){m.B={c};m.disk(INK,2.09,-4.1,-3.65,.11);}
    m.B={c};m.lathe(STEEL,{{.62,0},{1.32,0},{1.32,2.83},{.62,2.83},{.62,0}});m.B={c-up*pull,twist};m.disk(STEEL,.56,-5.45,2.67,.15);
    for(int i=0;i<144;i++){auto T=[&](int a,float h){V u=unit(a*10);return m.point(u*.615+up*(a*.0185+h-.15),u);};m.quad(T(i,0),T(i+1,0),T(i+1,.15),T(i,.15),THREAD);}
    m.disk(IVORY,1.25,-4.32,0,.12);m.disk(BLACK,1.89,-4.95,-4.29,.2);
    m.disk(AMBER,1.51,-5.23,-4.91,.08);m.disk(BRASS,1.18,-6.14,-5.2,.1,6);
   }
 }
}
vector<unsigned char> frame(int n,int w){
 Model m;float t=n/30.f;
 float k=S(0,1.76,t);float yaw=180*k;
 bool rear=true,front=true;float width=104,tilt=-7,ang=0,y=-1.48,move=0,pull=0,twist=0;V focus={0,-2,0};
 if(t<trip){pull=2.664*S(2.58,3.85,t)+8*S(3.85,trip,t);twist=-1440*S(2.58,3.85,t);width-=38*S(1.8,3.5,t);yaw+=23*S(1.8,3.52,t);}
 else if(t<spin){yaw=210+18*S(trip,spin,t);rear=false;move=1.7*expf(-.93*fmodf(t-trip,2.3))*sinf(8.2*(t-trip));}
 else if(t<lockAt){yaw=-16;front=false;ang=(t-spin)*215;pull=47;y+=1.38*sin((t-spin)*7);
   if(t>=spring){width=72;focus={2,7-16*S(spring+.85,spring+2.03,t),3};}}
 else if(t<removeAt){rear=false;yaw=213;move=.49*sinf(t*24);ang=t*260;width=91;}
 else {yaw=216;float a=S(removeAt+.54,removeAt+2.12,t);twist=-1440*a;pull=2.664*a+14*S(removeAt+2.12,save,t);width=92;focus={-4,-3,10};yaw+=17*S(removeAt,save,t);width-=17*S(save-.48,save+1.25,t);focus.x-=8*S(save-.48,save+1.25,t);}
 washer(m,front,yaw==0?0:ang,y,rear,pull,twist);
 auto rot=[&](V v){return v.zrot(90).xrot(yaw).zrot(-90);};
 for(auto&f:m.faces)for(Pt*p:{&f.a,&f.b,&f.c}){p->p=rot(p->p)+V{0,move};p->n=rot(p->n);}
 Surface s(w,Camera(focus,width,tilt,0,w));s.shade(m);
 if(t>1.7&&t<2.97)for(int j:{-1,1})for(int h:{-1,1})s.arc(rot({j*8.55f,y+h*6.11f,-16.5f}),2.45,0,360,.29,orange);
 if(t>=lockAt&&t<removeAt)for(int j:{-1,1}){V a=rot({j*8.55f,y+6.11f,-16.5f})+V{0,move};s.arc(a,2.2+.62*sin(15*t),0,360,.33,orange);}
 vector<unsigned char> out(w*s.h*3);auto dst=out.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=clamp(v,0.f,255.f);return out;
}
#include "writer.h"
