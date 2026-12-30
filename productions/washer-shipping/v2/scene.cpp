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
void washer(Model &m,bool front,float angle,float y,bool rear,float pull,float twist,bool load,bool fixed){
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
 if(load)for(int j=0;j<9;j++){float a=angle+47+j*8; m.B={V{0,y,3.2f}+unit(a)*(7.5f+.42f*sinf(j*3)),a};m.lathe(j<5?IVORY:BRASS,{{0,-4},{1.2,-4},{1.66,-2},{1.22,1},{1.48,3.5f+.64f*cosf(j*3)},{1.09,4.4f+.65f*cosf(j*3)},{0,4.9f+.65f*cosf(j*3)}},24);}
 for(int j:{-1,1}){
   V A={j*12.84f,20.6,2},B={j*8.1f,y+9.68f,2};
   auto helix=[&](int i){return mix(A,B,i/96.f)+V{.93f,0,0}*cosf(30*RAD*i)+up*(.91*sinf(30*RAD*i));};
   for(int i=0;i<96;i++)rod(m,helix(i),helix(i+1),.21,BRASS);
   rod(m,helix(96),B,.28,BRASS);
   V low={j*13.7f,-20.66,4},high={j*8.f,y-9.58f,4};
   rod(m,low,high,.53,TOOL);rod(m,low,low+norm(high-low)*6,.93,RED);
   if(!fixed)continue;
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
 Model m;float t=n/30.f;int k=0;while(k<10&&t>=cue[k+1])k++;
 float u=sat((t-cue[k])/(cue[k+1]-cue[k]));
 float yaw=0,width=91,tilt=5,ang=0,y=-1.48,move=0,pull=0,twist=0;V focus={0,-2,0};
 bool rear=true,front=true,load=false,fixed=true;
 float bump=sin(8.2*t),vib=sinf(23*t);
 switch(k){
 case 0:
  move=.56*vib*(1-S(.24,.36,u));yaw=-12+192*S(.33,.59,u);width=85+14*S(.24,.39,u)-40*S(.58,.84,u);focus.y+=1.5*S(.6,.9,u);break;
 case 1:
  yaw=207;rear=false;move=1.32*bump*(1-S(.31,.52,u));width=72;
  if(u>.54){fixed=false;front=false;yaw=-16;y+=1.45*bump*S(.53,.77,u);}
  break;
 case 2:
  front=false;fixed=false;yaw=-23+30*S(.31,.94,u);width=73-25*S(.06,.4,u)+13*S(.63,.9,u);
  ang=154*S(.12,.87,u);focus={0,-3,4};break;
 case 3:
  yaw=185+47*S(.09,.49,u);rear=false;width=55-9*S(.26,.66,u);focus={-4,4,9};
  pull=9*(1-S(.04,.33,u))+2.664*(1-S(.33,.47,u));twist=1440*S(.33,.47,u);break;
 case 4:{
  front=false;fixed=u<.48;yaw=-6;width=88;
  float b=4.2*powf(sinf(3.14159f*S(.04,.44,u)),2)+4.2*powf(sinf(3.14159f*S(.58,.96,u)),2);
  move=b;y-=b*S(.48,.55,u);break;}
 case 5:
  front=false;fixed=false;load=true;yaw=-11;ang=-130+880*S(.36,1,u);
  width=69-21*S(.16,.38,u)+27*S(.44,.9,u);y+=1.32*sinf((ang+76)*RAD)*S(.42,.69,u);break;
 case 6:
  front=false;fixed=false;yaw=-14;focus={9,13,3};width=42-11*S(.13,.54,u);
  y-=2.45*S(.32,.58,u)-2.45*S(.58,.91,u);break;
 case 7:
  front=false;fixed=false;yaw=-11;width=38+35*S(.11,.31,u)-35*S(.38,.56,u)+36*S(.77,.98,u);
  focus={8,11-27*S(.15,.49,u)+13*S(.75,.98,u),3};y+=2.23*bump*expf(-5*max(0.f,u-.53f));break;
 case 8:
  rear=false;yaw=205+24*S(.05,.64,u);width=60+29*S(.44,.8,u);move=.53*vib*S(.12,.47,u)*(1-S(.84,1,u));break;
 case 9:
  yaw=180;width=83-27*S(.06,.36,u)+29*S(.38,.61,u);focus={0,-1,11};break;
 case 10:
  yaw=210+23*S(.22,.63,u);width=74;focus={-6,-1,9};
  twist=-1440*S(.07,.29,u);pull=2.664*S(.07,.29,u)+13*S(.29,.48,u);
  focus.x-=7*S(.31,.57,u);width-=9*S(.5,.69,u);
  if(u>.69){front=rear=fixed=false;focus={0,-1,0};width=42;yaw=0;tilt=15;
   slab(m,{0,2,-3.2},14,9,.6,POST);for(int i=0;i<4;i++){
    m.B={{-8.4f+5.6f*i,2+3*(1-S(.69+.04*i,.8+.04*i,u)),0},0,90};
    m.disk(STEEL,.58,-6,3,.15);m.disk(IVORY,1.28,-4.34,0,.11);m.disk(BLACK,1.89,-4.91,-4.29,.16);m.disk(BRASS,1.28,-6.12,-4.91,.08,6);
   }}
  break;
 }
 bool tray=k==10&&u>.69;
 if(k==3&&u>.57){
   yaw=270;tilt=0;focus={-10,-.45,0};width=21;
   slab(m,{0,0,-14},1,5,.36,POST);
   slab(m,{0,0,-10.13},1,5,.34,AZURE);
   slab(m,{0,0,-7.18},1,5,.14,STEEL);
   for(float j:{-1.f,1.f}){slab(m,{-1.2f,j*1.1f,-9.04f},1.15,.42,1.3,AZURE,.14);slab(m,{-1.2f,j*.96f,-12.3f},1.15,.36,1.88,IVORY,.14);}
   m.B={{-2,0,-10.4}};m.disk(STEEL,.56,-5.45,2.67,.12);m.disk(BLACK,1.89,-4.95,-4.29,.2);m.disk(BRASS,1.18,-6.14,-4.91,.1,6);
 }else if(!tray)washer(m,front,ang,y,rear,pull,twist,load,fixed);
 if(k==9||k==0)for(int i:{-1,1})for(int j:{-1,1}){m.B={{i*14.6f,j*15.5f,-14.25f}};m.disk(TOOL,.52,-.4,.1,.06,6);}
 auto rot=[&](V v){return v.zrot(90).xrot(yaw).zrot(-90);};
 for(auto&f:m.faces)for(Pt*p:{&f.a,&f.b,&f.c}){p->p=rot(p->p)+V{0,move};p->n=rot(p->n);}
 if(!tray&&!(k==3&&u>.57)){slab(m,{0,-24.3f,0},56,1.12,28,POST);for(int i=-3;i<=3;i++)slab(m,{i*22.f,1,-30},10.92,33,.28,IVORY);}
 Surface s(w,Camera(focus,width,tilt,0,w));s.shade(m);
 if((k==0&&u>.57)||k==9)for(int j:{-1,1})for(int h:{-1,1})s.arc(rot({j*8.55f,y+h*6.11f,-16.5f}),2.46,0,360,.26,orange);
 if(k==3&&u>.57){s.arc({-7.73,0,2},.89,0,360,.12,orange);s.line({-7.18,-3,2},{-7.18,3,2},.15,cyan);}
 if(k==8||(k==3&&u<=.57))for(int j:{-1,1}){V a=rot({j*8.55f,y+6.11f,-16.5f-pull})+V{0,move};s.arc(a,2.6,0,360,.23,orange);}
 if(k==4&&u>.48){float lo=-20.45+move,hi=y-12.69+move;s.line({0,lo,12},{0,hi,12},.38,orange);for(float z:{lo,hi})s.line({-2,z,12},{2,z,12},.36,orange);}
 if(k==2)s.arc(rot({0,y,10.94}),u<.66?10.61:12.59,30,150,.23,u<.66?orange:cyan);
 if(k==6||k==7){
  V p=rot(k==6?V{8.1f,y+9.68f,2}:V{13.7f,-20.66,4}+norm(V{-5.7f,y+11.08f,0})*6);
  s.arc(p,1.24,0,360,.17,cyan);
 }
 vector<unsigned char> out(w*s.h*3);auto dst=out.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=clamp(v,0.f,255.f);return out;
}
#include "writer.h"
