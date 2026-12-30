// SPDX-License-Identifier: GPL-3.0-or-later
#include "studio.h"
#include "timing.h"
void fitting(Model &m){
 m.B={};m.lathe(BRASS,{{8.1,-7.45},{13.5,-7.45},{14.4,-6.7},{14.4,-2.7},{13.6,-2},{8.1,-2}},6,30);
 m.lathe(BRASS,{{7,-7.4},{10.8,-2.1},{11.75,-1.9},{11.75,-1.1},{10.4,-.66},{9.5,0},{9.15,13.9},{8.55,14.5},{7.18,14.5},{6.8,14.15},{6.8,-7.4}});
 for(int i=0;i<910;i++){
   auto P=[&](int j,float h,float side){float z=.13+j*.015;V u=unit(j*3.f);float r=10.37-z*.025;
    return m.point(u*(r-h*.98)+up*(z+side*(.11+.69*h)),norm(u*.68+up*side));};
   for(int k:{-1,1})m.quad(P(i,0,k),P(i+1,0,k),P(i+1,1,k),P(i,1,k),BRASS);
   m.quad(P(i,0,1),P(i+1,0,1),P(i+1,0,-1),P(i,0,-1),BRASS);
 }
}
void band(Model&m,float deg,float lift,int sense,bool spool,bool badedge){
 float A=-135+deg*sense;
 auto P=[&](float a,float h){float l=lift*S(deg-77,deg,a);V u=unit(-135+a*sense);
    float z=8.95+h*5.45f+l*(1.3f-.95f*h); u=unit(-135+a*sense+-35*l);
    return m.point(u*(10.32f-.024f*z+.0005f*a+.096f*cosf((z*200+135-a*sense)*RAD)+l*l*5.4f)+up*z,norm(u+up*(.25f*sinf((z*200+135-a*sense)*RAD))));};
 for(float a=0;a<deg;a+=3)for(int j=-12;j<12;j++){
    float h=j/12.f,b=min(deg,a+3),n=(j+1)/12.f;
    m.quad(P(a,h),P(b,h),P(b,n),P(a,n),(!spool&&a>deg-16)?(badedge?RED:AZURE):IVORY);}
 if(!spool)return;
 V u=unit(A),v=unit(A+sense*90);V a=u*(10.4+.0005*deg)+up*8.95,b=a+v*12;
 m.quad({a-up*5.45,u},{b-up*5.45,u},{b+up*5.45,u},{a+up*5.45,u},IVORY);
 m.B={b+u*6.6};m.lathe(IVORY,{{3.9,-5.45},{6.6,-5.45},{6.6,5.45},{3.9,5.45}});
 for(int j:{-1,1}){m.B.p=b+u*6.6+up*(j*5.9f);m.lathe(AZURE,{{3.2,-.4},{7.2,-.4},{7.45,0},{7.2,.4},{3.2,.4},{3.2,-.4}});}
 m.lathe(AZURE,{{3.2,-11.8},{3.65,-11.8},{3.65,0},{3.2,0}});
}
void sleeve(Model &m,float phase){
 // A 72 degree sector through the brass nut. Thread rises 1.8 per revolution.
 m.B={};
 for(int j=0;j<5;j++)for(int i=0;i<72;i++){
   auto P=[&](int k,int h){
     float A=313+k-103*phase;
     float z=9.13+j*1.8f+(A-270)*.005f+h*.9f;
     V u=unit(A);float r=h==1?10.25f:10.91f;
     return m.point(u*r+up*z,norm(u*(-1)+up*(h==1?0.f:1.f)));};
   auto Q=[&](int k,int h){auto v=P(k,h);return Pt{norm(v.p.xy())*13.25+up*v.p.z,norm(v.p.xy())};};
   for(int k=0;k<2;k++){
    m.quad(P(i,k),P(i+1,k),P(i+1,k+1),P(i,k+1),TOOL);
    m.quad(Q(i,k),Q(i+1,k),Q(i+1,k+1),Q(i,k+1),POST);
    if(i==0||i==71){int e=i==0?0:72;m.quad(P(e,k),Q(e,k),Q(e,k+1),P(e,k+1),AZURE);}
   }
   if(j==0)m.quad(P(i,0),P(i+1,0),Q(i+1,0),Q(i,0),STEEL);
   if(j==4)m.quad(P(i,2),P(i+1,2),Q(i+1,2),Q(i,2),TOOL);
 }
}
// Axial slice. Magnified clearance at flattened thread crests.
void gapView(Model&m,float close,float fill){
 auto edge=[&](int i,int part){
   float y=i*.024f,a=abs(y/1.8f-roundf(y/1.8f));
   float x=clamp((a-.25f)*2.8f,-.54f,.38f);
   float gap=clamp((a-.25f)*2.8f,-.32f,.6f)-x;
   float wall=x+gap+.93f*(1-close)+.028f;
   return Pt{{part==0?-4:part==1?x:part==2?wall:part==3?4:x+(wall-x)*fill,y,0},up};
 };
 for(int i=-225;i<225;i++){
  auto strip=[&](int a,int b,int mat){m.quad(edge(i,a),edge(i,b),edge(i+1,b),edge(i+1,a),mat);};
  strip(0,1,BRASS);strip(2,3,STEEL);if(fill>.001)strip(1,4,IVORY);
 }
}
void gasket(Model&m,float squeeze){
 // Two sectioned end faces with a captured O-ring.
 float gap=5.1f-4.87f*squeeze;
 m.B={};
 auto half=[&](int mat,Path pts){size_t start=m.faces.size();m.lathe(mat,pts,120);m.faces.resize(start+(m.faces.size()-start)/2);};
 half(BRASS,{{5,-7},{11,-7},{11,0},{9,0},{9,-1.51},{6.3,-1.51},{6.3,0},{5,0},{5,-7}});
 m.B.p.z=gap;half(TOOL,{{5,0},{11,0},{11,7},{5,7},{5,0}});
 m.B={};Path torus;
 float q=S(.92,1,squeeze);
 for(int i=0;i<=48;i++){V v=unit(i*7.5f);torus.push_back({7.65f+v.x*(1.02f+.16f*q),-.49f-.15f*q+v.y*(1.02f-.15f*q)});}
 half(RED,torus);
}
vector<unsigned char> frame(int frameNo,int w){
 Model m;float t=frameNo/30.f;int k=0;while(k<9&&t>=cue[k+1])k++;
 float u=sat((t-cue[k])/(cue[k+1]-cue[k]));
 float tilt=3,width=91,q=0,deg=675;V center={0,0,7};
 bool compare=k==0||k==3||k==4||k==5,wrong=k==0||k==5;
 if(k<=5||k==9||(k==7&&u<.52))fitting(m);
 if(compare){
  if(k==0)q=S(.05,.7,u);
  if(k==4)q=.41*S(.12,.53,u)+.59*S(.53,.96,u);
  if(k==5)q=.41*S(.16,.49,u)+.59*S(.5,.97,u);
  center={-1,-9,10};width=k==0?46-9*S(.46,.85,u):k==3?70-25*S(.2,.92,u):44-11*S(.31,.69,u);tilt=k==3?22+38*S(.02,.71,u):62;
  band(m,wrong?765:675,wrong?S(.416,.9,q):0,wrong?1:-1,false,wrong);
  if(k!=3||u>.43)sleeve(m,wrong?min(q,.418f)+.308f*S(.416f,.9f,q):q);
 }else if(k==1||k==2){
  deg=k==1?85+558*u:52+623*S(.38,.99,u);
  tilt=k==1?5+170*S(.29,.71,u):3;width=k==1?91:62+29*S(.11,.49,u);
  if(k==2&&u<.18)band(m,0,0,-1,false,false);
  else band(m,deg,0,-1,true,false);
 }else if(k==6||k==7){
  if(k==7&&u<.52){width=43;tilt=69;center={0,-4,8};}
  else{tilt=0;width=10;center={0,0,0};gapView(m,k==6?S(.25,.56,u):1,k==7?S(.54,.96,u):0);}
 }else if(k==8){
  float a=S(.15,.59,u);gasket(m,a);width=46-22*S(.16,.75,u);tilt=77;center={6*S(.2,.68,u),0,1};
 }else{
  width=99-42*S(.48,.79,u);tilt=24-23*S(.41,.78,u);
  if(u<.57)band(m,75+600*S(.01,.57,u),0,-1,true,false);
  else band(m,675,0,-1,false,false);
 }
 Surface s(w,Camera(center,width,tilt,0,w));s.shade(m);
 if(k==1||k==2){
  float b=k==1?105-260*u:105-287*S(.20,.99,u);
  s.arc(up*(k==1&&tilt>90?-7.6:14.8),4.68,b,105,.65,cyan);
  V a=unit(b)*4.68+up*(k==1&&tilt>90?-7.6:14.8);
  for(int j:{-1,1})s.line(a,a+unit(b+90+j*34)*1.76,.53,cyan);
 }
 if(compare){
  float l=wrong?S(.416f,.9f,q):0;
  V corner=unit(-90-35*l)*(10.31+5.4*l*l)+up*(10.03+l*1.12);
  V anchor={10,-10,14};float alpha=wrong?1:1-S(.4,.51,q);s.line(anchor,corner,.26,wrong?red:green,alpha);
  s.arc(corner,1.06,0,360,.24,wrong?red:green,alpha);
 }
 if(k==6&&u>.63){for(int j:{-1,0,1})s.arc({.63f,.9f+1.8f*j,0},.32,0,360,.047,cyan,S(.64,.8,u));}
 if(k==7&&u<.52){
  for(int i=0;i<int(730*S(0,.5,u));i++){
   auto path=[&](int a){return unit(a)*10.4+up*(5.53f+a*.005f);};
   if(i%360>=180||(i%13<6))s.line(path(i),path(i+1),.22,cyan);
  }
 }
 if(k==8){s.arc({7.65,0,-.45},1.62,0,360,.17,orange,S(.06,.32,u));if(u>.51)for(float j:{-1.f,1.f}){s.line({10,0,j*4},{10,0,j*1.15f},.24,cyan);for(float h:{-1.f,1.f})s.line({10,0,j*1.15f},{10+h*.55f,0,j*1.85f},.19,cyan);}}
 if(k==9&&u>.64)s.arc(up*14.8,6.9,0,360*S(.64,.95,u),.33,green);
 vector<unsigned char> out(w*s.h*3);auto dst=out.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=clamp(v,0.f,255.f);return out;
}
#include "writer.h"
