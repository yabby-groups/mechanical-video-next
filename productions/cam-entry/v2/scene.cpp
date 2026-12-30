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
// Section through paired cam tracks. Enlarged clearance, schematic ramp.
// theta is the material angle measured from the open sector.
float drawIn(float theta){return .94f*S(65,118,theta);}
void track(Model&m,float a,float lo,float hi){
 m.B={};
 for(int i=29;i<151;i++){
  auto pt=[&](int j,bool outer,float z,float face){
   V n=unit(a+j); float r=outer?7.48f:5.02f-drawIn(j);
   return Pt{n*r+up*z,face?up*face:n*(outer?1:-1)};
  };
  for(bool b:{false,true})m.quad(pt(i,b,lo,0),pt(i,b,hi,0),pt(i+1,b,hi,0),pt(i+1,b,lo,0),AZURE);
  for(float z:{lo,hi}){float f=z==hi?1:-1;m.quad(pt(i,false,z,f),pt(i,true,z,f),pt(i+1,true,z,f),pt(i+1,false,z,f),AZURE);}
  if(i==29||i==150){int j=i==29?29:151;m.quad(pt(j,false,lo,0),pt(j,true,lo,0),pt(j,true,hi,0),pt(j,false,hi,0),AZURE);}
 }
}
vector<unsigned char> frame(int no,int w){
 float t=no/30.f;Model m;
 int k=0;while(k<9&&t>=cue[k+1])k++;
 float u=sat((t-cue[k])/(cue[k+1]-cue[k]));
 float lock=0,gap=.94,angle=180,width=57,tilt=25,cx=-8,cy=-1.2,cz=2.65,yaw=0,extension=0;
 bool reveal=k>=2&&k<9;
 switch(k){
 case 0:
  angle=270-90*S(.31,.57,u);
  gap=12-5.61f*S(0,.145,u)+4*S(.2,.31,u)-9.45f*S(.68,.93,u);
  width=55-8*S(.22,.58,u);break;
 case 1:
  lock=118*S(.12,.91,u);width=47+13*S(.36,.89,u);tilt=25+8*S(.24,.9,u);break;
 case 2:
  gap=11.4f-10.46f*S(.59,.94,u);width=40-6*S(.1,.56,u);cx=-6;
  tilt=22-14*S(0,.65,u);cz=1;break;
 case 3:
  angle=270-90*S(.79,.98,u);gap=11.3f-4.91f*S(.06,.26,u)+4.9f*S(.58,.78,u);
  width=37+10*S(.48,.82,u);tilt=10;cx=-8;cz=1;break;
 case 4:
  gap=11.3f-10.36f*S(.24,.45,u);lock=65*S(.48,.92,u);
  width=31+10*S(.18,.35,u)-13*S(.47,.7,u);cx=-12+9*S(.24,.58,u);tilt=24+47*S(.34,.64,u)-46*S(.76,.96,u);cz=1;break;
 case 5:
  lock=65;gap+=.025*S(.1,.22,u);width=32+16*S(.41,.93,u);cx=-4-4*S(.4,.93,u);tilt=9;cz=1;break;
 case 6:
  lock=65+53*S(.42,.97,u);width=33;tilt=0;cx=-1;cy=0;cz=0;break;
 case 7:
  lock=65+14*S(.05,.24,u)+39*S(.72,.97,u);width=42+14*S(.11,.45,u)-27*S(.47,.72,u);tilt=15+11*S(.1,.67,u);cx=-8-7*S(.15,.66,u);break;
 case 8:
  extension=3.15f*(1-S(.25,.68,u));gap=4.6f*(1-S(.69,.96,u))+.94;
  width=49;cx=-10;tilt=23;break;
 case 9:
  lock=118*S(.08,.39,u);width=51+42*S(.55,.98,u);cx=-7+5*S(.58,.98,u);
  tilt=28+9*S(.53,1,u);yaw=-16*S(.53,.99,u);break;
 }
 float a=angle-lock;gap-=drawIn(lock);
 float left=-16-gap;
 // Leaving a longitudinal section through the cross drilling exposes the bolt.
 box(m,{left-7.5f,0,0},7.5,22,7.5,BRASS);
 box(m,{9,0,-5.66},25,22,1.84,BRASS);
 box(m,{20.94f,0,1.78},13.06,22,5.55,BRASS);
 for(int j:{-1,1}){ if(k==4&&j<0)continue;
  box(m,{-4.05f,j*15.05f,1.78},11.95,6.95,5.55,BRASS);
  box(m,{-12.08f,j*5.55f,1.78},3.92,2.55,5.55,BRASS);
 }
 wall(m,k==4?0:-158,158,7.66,8.13,-3.86,7.32,BRASS);
 // Mill a circular pocket in the board face leaving the bolt approach exposed.
 for(int i=k==4?0:-158;i<158;i++){
  auto edge=[&](int a,bool outside){V v=unit(a);float l=outside?8.15f/max(abs(v.x),abs(v.y)):7.66f;return Pt{v*l+up*7.33,up};};
  m.quad(edge(i,0),edge(i,1),edge(i+1,1),edge(i+1,0),BRASS);
 }
 // Bolt axis along x, broad head forward, metal neck and polymer sleeve.
 m.B={{-4.06f-gap-extension,0,0},90,90};
 m.lathe(TOOL,{{0,-15},{1.46,-15},{1.46,-.05},{2.44,0},{2.6,.24},{2.6,2.55},{2.26,2.94},{0,2.94}});
 m.lathe(k==8?POST:BLACK,{{1.46,-11.94},{2.67,-11.94},{2.67,-6.86},{2.34,-6.48},{1.46,-6.48}});
 m.B={};m.disk(STEEL,7.5,-3.9,-3.1,.19);
 wall(m,a+150,a+332,5.9,7.49,-3.15,3.14,STEEL);
 for(int j:{-1,1})track(m,a,j>0?1.62:-3.12,j>0?3.12:-1.62);
 if(!reveal){
   m.B={};m.disk(TOOL,7.54,3.09,7.46,.26);m.lathe(POST,{{6.57,7.46},{6.64,7.48},{6.77,7.48},{6.89,7.46}});
   m.B={{0,0,7.5},a};m.forge({{-3.07,-.66},{3.07,-.66},{3.07,.66},{-3.07,.66}},INK,.04,.015);
   m.B.yaw+=90;m.forge({{-3.07,-.62},{3.07,-.62},{3.07,.62},{-3.07,.62}},INK,.045,.015);
   m.B.yaw=a;m.forge({{3.78,-1.87},{6.38,0},{3.78,1.87}},RED,.13,.04);
 }
 if(k==9){box(m,{-11.98,0,5.42},4,3.04,1.91,BRASS);box(m,{-23.5f-gap,0,18},7.5,22,10.5,BRASS);box(m,{41.5,0,10.5},7.5,22,18,BRASS);}
 Surface s(w,Camera({cx,cy,cz},width,tilt,yaw,w));s.shade(m);
 if(k==0&&u>.27&&u<.8){
  s.arc({-15.76,0,4.3},2.8,0,360,.32,cyan);
  V v=unit(a);s.line(v*6.4+up*7.6,v*10.26+up*7.6,.38,red);
  for(int j:{-1,1})s.line(v*10.26+up*7.6,v*8.94+unit(a+90)*j+up*7.6,.37,red);
 }
 if(k==2&&u<.58)for(int j:{-1,1})s.line({-9.f,j*4.9f,3.5f},{-7.15f,j*3.51f,3.5f},.23,cyan);
 if(k==3&&u>.25&&u<.56)s.arc({-7.5,0,2},2.47,0,360,.24,red);
 if(k==4&&u<.29)s.arc({-6.2f-gap,0,2.3},2.15,0,360,.19,orange);
 if(k==5&&u<.53){
  float x=-8-3*S(.02,.35,u);s.line({-6,0,3},{x,0,3},.25,orange);
  for(float j:{-1.f,1.f})s.line({x,0,3},{x+1.35f,j,3},.22,orange);
 }
 if(k==6){
  s.arc({},.22,0,360,.32,orange);
  V v=unit(a+117*(1-S(.04,.46,u)));s.line({},v*7.48,.13,white);s.arc({},7.5,0,360,.12,white,.75);
  s.line({},unit(180)*(5.02f-drawIn(lock)),.26,orange);
  s.arc({},5.02,157,203,.13,orange,.77);
 }
 if(k==7||k==1)for(float x:{-16.0f,-16.0f-gap})s.line({x,3,7.6},{x,8,7.6},.18,cyan);
 if(k==8&&u<.64)s.arc({-16-gap,0,3},3.26,0,360,.27,orange);
 vector<unsigned char> out(w*s.h*3);auto dst=out.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=clamp(v,0.f,255.f);return out;
}
#include "writer.h"
