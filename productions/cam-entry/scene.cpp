// SPDX-License-Identifier: GPL-3.0-or-later
#include "studio.h"
#include "timing.h"
void box(Model&m,V c,float a,float b,float h,int mat){
 m.B={c};m.forge({{-a,-b},{a,-b},{a,b},{-a,b}},mat,h,.12);
}
void wall(Model&m,float a,float b,float r,float q,float lo,float hi,int mat){
 m.B={};
 int N=ceilf((b-a)/2);
 for(int i=0;i<N;i++){
  auto P=[&](int j,float R,float h,V n){float e=a+(b-a)*j/N;return Pt{unit(e)*R+up*h,n.z?n:unit(e)*n.x};};
  for(float h:{lo,hi}){V n=up*(h==hi?1:-1);m.quad(P(i,r,h,n),P(i,q,h,n),P(i+1,q,h,n),P(i+1,r,h,n),mat);}
  for(float R:{r,q}){V n={R==r?-1.f:1.f};m.quad(P(i,R,lo,n),P(i,R,hi,n),P(i+1,R,hi,n),P(i+1,R,lo,n),mat);}
  for(int j:{0,N})if(i==0){V n=unit((j?b:a)+(j?90:-90));auto pt=[&](float R,float h){return Pt{unit(j?b:a)*R+up*h,n};};m.quad(pt(r,lo),pt(q,lo),pt(q,hi),pt(r,hi),mat);}
 }}
vector<unsigned char> frame(int no,int w){
 float t=no/30.f;Model m;bool reveal=t>=under;
 float open=S(orient,enter-.35,t),lock=S(turn,turn+1.59,t);
 float a=270-90*open-117*lock;
 float gap=15-8.63f*S(0,1.25,t)+4.55f*S(orient-.85,orient,t)-10.92f*S(enter,under-.34,t);
 if(reveal)gap=9.7*(1-S(under+3.45,together+.43,t))+.282f*S(check,check+.42,t);
 float left=-16-gap;
 // Leaving a longitudinal section through the cross drilling exposes the bolt.
 box(m,{left-7.5f,0,0},7.5,22,7.5,BRASS);
 box(m,{9,0,-5.66},25,22,1.84,BRASS);
 box(m,{20.94f,0,1.78},13.06,22,5.55,BRASS);
 for(int j:{-1,1}){
  box(m,{-4.05f,j*15.05f,1.78},11.95,6.95,5.55,BRASS);
  box(m,{-12.08f,j*5.55f,1.78},3.92,2.55,5.55,BRASS);
 }
 wall(m,-158,158,7.66,8.13,-3.86,7.32,BRASS);
 // Mill a circular pocket in the board face leaving the bolt approach exposed.
 for(int i=-158;i<158;i++){
  auto edge=[&](int a,bool outside){V v=unit(a);float l=outside?8.15f/max(abs(v.x),abs(v.y)):7.66f;return Pt{v*l+up*7.33,up};};
  m.quad(edge(i,0),edge(i,1),edge(i+1,1),edge(i+1,0),BRASS);
 }
 // Bolt axis along x, broad head forward, metal neck and polymer sleeve.
 m.B={{-4.06f-gap,0,0},90,90};
 m.lathe(TOOL,{{0,-14},{1.46,-14},{1.46,-.05},{2.44,0},{2.6,.24},{2.6,2.55},{2.26,2.94},{0,2.94}});
 m.lathe(BLACK,{{1.46,-11.94},{2.67,-11.94},{2.67,-6.86},{2.34,-6.48},{1.46,-6.48}});
 m.B={};m.disk(STEEL,7.5,-3.9,-3.1,.19);
 wall(m,a+150,a+332,5.9,7.49,-3.15,3.14,STEEL);
 for(int j:{-1,1})wall(m,a+29,a+151,4.71,7.48,j>0?1.62:-3.12,j>0?3.12:-1.62,AZURE);
 if(!reveal){
   m.B={};m.disk(TOOL,7.54,3.09,7.46,.26);m.lathe(POST,{{6.57,7.46},{6.64,7.48},{6.77,7.48},{6.89,7.46}});
   m.B={{0,0,7.5},a};m.forge({{-3.07,-.66},{3.07,-.66},{3.07,.66},{-3.07,.66}},INK,.04,.015);
   m.B.yaw+=90;m.forge({{-3.07,-.62},{3.07,-.62},{3.07,.62},{-3.07,.62}},INK,.045,.015);
   m.B.yaw=a;m.forge({{3.78,-1.87},{6.38,0},{3.78,1.87}},RED,.13,.04);
 }
 float width=reveal?47:63-12*S(2.6,4.96,t)+12*S(6.3,7.8,t),tilt=reveal?18:28;
 if(t>=together){tilt=18-15*S(together,turn,t);width=47-9*S(turn,turn+2,t);}
 Surface s(w,Camera({reveal?-6.f:-8.f,-1.3f,2.7},width,tilt,0,w));s.shade(m);
 if(t>4.68&&t<enter+.34){
   s.arc({-15.76,0,4.3},2.9,0,360,.35,cyan);
 }
 if(!reveal&&t>orient-.1&&t<enter+.36){
    V v=unit(a);s.line(v*6.4+up*7.6,v*10.26+up*7.6,.38,red);
    for(int j:{-1,1})s.line(v*10.26+up*7.6,v*8.94+unit(a+90)*j+up*7.6,.37,red);
 }
 if(t>=under&&t<under+3.4){
   V v={-1,0};float L=3.7+4*S(under+.7,under+2.37,t);
   s.line(v*2+up*3.1,v*L+up*3.1,.38,red);
   for(int j:{-1,1})s.line(v*L+up*3.1,v*(L-1.4)+V{0,float(j),3.1},.35,red);
 }
 if(reveal&&t<turn){
   float v=S(under+.21,under+1.5,t);
   for(int j:{-1,1})s.line({-8.65f,j*4.85f,3.32f},{-7.1f,j*3.56f,3.32f},.3,cyan,v);
 }
 if(t>check-.87){
    for(int j:{-1,1})s.line({-4.26f,j*1.93f,3.5f},{-4.87f,j*2.42f,3.5f},.39,orange);
 }
 if(t>=turn&&t<check){float x=151-117*lock;s.arc(up*5,9,x,153,.32,ink);for(int j:{-1,1})s.line(unit(x)*9+up*5,unit(x)*9+up*5+unit(x+90+j*38)*1.5,.3,ink);}
 vector<unsigned char> out(w*s.h*3);auto dst=out.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=clamp(v,0.f,255.f);return out;
}
#include "writer.h"
