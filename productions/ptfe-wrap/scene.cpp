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
    m.quad(P(a,h),P(b,h),P(b,n),P(a,n),(!spool&&a>deg-16)?(badedge?RED:AMBER):IVORY);}
 if(!spool)return;
 V u=unit(A),v=unit(A+sense*90);V a=u*(10.4+.0005*deg)+up*8.95,b=a+v*12;
 m.quad({a-up*5.45,u},{b-up*5.45,u},{b+up*5.45,u},{a+up*5.45,u},IVORY);
 m.B={b+u*6.6};m.lathe(IVORY,{{3.9,-5.45},{6.6,-5.45},{6.6,5.45},{3.9,5.45}});
 for(int j:{-1,1}){m.B.p=b+u*6.6+up*(j*5.9f);m.lathe(AZURE,{{3.2,-.4},{7.2,-.4},{7.45,0},{7.2,.4},{3.2,.4},{3.2,-.4}});}
 m.lathe(AZURE,{{3.2,-11.8},{3.65,-11.8},{3.65,0},{3.2,0}});
}
void sleeve(Model &m,float phase){
 // A 72 degree window through the brass nut. Thread rises 1.8 per revolution.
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
vector<unsigned char> frame(int frameNo,int w){
 float t=frameNo/30.f-.48f*S(0,3.3f,frameNo/30.f);Model m;fitting(m);float tilt=35,width=113;
 V center={0,-2,7};bool compare=t>=tail&&t<last,wrong=t>=bad;
 float p=S(face,wrap+1.75,t),deg=55+570*p;
 if(t<face){deg=58+208*S(0,1.55,t)-156*S(1.9,3.32,t);tilt=32-29*S(1.65,face,t);}
 else if(t<tail){tilt=3;deg=102+573*S(face+.1,tail-.13,t);width=113;}
 if(compare){
    float q=wrong?S(bad+.03,last-.3,t):S(engage,bad-.24,t);
    center={0,-9,9};width=53;tilt=60;
    band(m,wrong?765:675,wrong?S(.416f,.9f,q):0,wrong?1:-1,false,wrong);
    sleeve(m,wrong?min(q,.57f):q);
 }else if(t>=last){
    float j=S(last,last+2.25,t);tilt=48-47*j;width=65;band(m,675,0,-1,false,false);
 }else band(m,deg,0,-1,true,false);
 Surface s(w,Camera(center,width,tilt,0,w));s.shade(m);
 if(t>=face&&t<tail){
    float b=110-265*S(face+.3,wrap+1.8,t);
    s.arc(up*14.8,4.68,b,110,.89,cyan);
    V a=unit(b)*4.68+up*14.8;
    for(int j:{-1,1})s.line(a,a+unit(b+90+j*34)*1.88,.65,cyan);
 }
 if(compare){
     float b=wrong?S(bad+.03,last-.3,t):S(engage,bad-.24,t);
     b=S(.416f,.9f,b);V corner=unit(-90-35*b)*(10.31+5.4*b*b)+up*(10.03+b*1.12);
     if(!wrong)corner={0,-10.31,10.03};
     V anchor={17,-10,12};
     s.line(anchor,corner,.30,wrong?red:green);
     s.arc(corner,1.16,0,360,.29,wrong?red:green);
 }
 if(t>=last+1.3)s.arc(up*14.8,6.9,0,360*S(last+1.3,stopAt-.4,t),.32,green);
 vector<unsigned char> out(w*s.h*3);auto dst=out.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=clamp(v,0.f,255.f);return out;
}
#include "writer.h"
