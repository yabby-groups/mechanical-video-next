// SPDX-License-Identifier: GPL-3.0-or-later
#include "studio.h"
#include "timing.h"
constexpr float pitch=2.4f, thick=14.4f, initial=2.4f;
void screw(Model&m,float z,float a,bool driven){
 m.B={{0,0,z},a};
 // SPAX 1191010400403, millimetres. Relief teeth omitted; short four-sided point.
 m.lathe(TOOL,{{0,-36},{1.30,-36},{1.30,-3.1},{1.35,-2.91},{3.95,-.37},{4,-.26},{4,-.08},{3.92,0},{1.71,0}},88);
 m.lathe(STEEL,{{0,-40},{1.08,-37.7},{1.3,-36},{0,-36}},4,45);
 m.disk(BLACK,1.72,-.96,-.9);
 auto star=[](float u){return unit(u)*(1.42f+.22f*cosf(6*RAD*u));};
 for(int i=0;i<96;i++){
   float u=i*3.75f,v=u+3.75f;
   V b=star(u),c=star(v),n=norm((c-b).perp())*(-1);
   m.quad(m.point(b,up),m.point(unit(u)*1.71f,up),m.point(unit(v)*1.71f,up),m.point(c,up),TOOL);
   m.quad(m.point(b,n),m.point(c,n),m.point(c-up*.91,n),m.point(b-up*.91,n),STEEL);
   if(driven)m.quad(m.point(b-up*.85,n*-1),m.point(c-up*.85,n*-1),m.point(c+up*3,n*-1),m.point(b+up*3,n*-1),BLACK);
 }
 if(driven){
   m.lathe(STEEL,{{1.37,2.8},{1.72,3.5},{2.2,4.4},{2.2,6.5},{3.2,8.2},{3.2,22}},6,30);
   m.disk(AZURE,3.24,9,11.8,.06,6);m.disk(BLACK,3.25,12,14,.06,6);
 }
 // Right-handed single helix. Positive local angle increases local height.
 for(int j=0;j<14*64+37;j++){
   auto tooth=[&](int i,float h,float dr,float side){
     float d=5+pitch*i/64;V e=unit(-360.f*i/64);
     float f=sat((40-d)/4);
     return m.point(e*((1.29f+dr*.71f)*f)-up*(d+h*f),norm(e*.39f+up*side-e.perp()*(-.22f*side)));
   };
   for(float side:{-1.f,1.f}){
     auto q=[&](int i,float dr){return tooth(i,side*(.316f-.28f*dr),dr,side);};
     m.quad(q(j,0),q(j+1,0),q(j+1,1),q(j,1),side>0?TOOL:STEEL);
   }
 }
 m.B={V{0,0,z}+unit(a)*2.88f,a};
 m.disk(AMBER,.36,.006,.036,.01,32);
 m.B={};
}
// Radial section of a board. The front half can be cut away, exposing the
// tooth flanks where the pilot hole meets the actual helix.
void board(Model&m,float lo,float hi,float bore,int mat,bool cut,float head,float yaw,bool engaged){
 const int N=cut?64:128;
 auto at=[&](float t,float z,float r){return unit(t)*r+up*z;};
 for(int i=0;i<N;i++){
   float a=i*360.f/128,b=(i+1)*360.f/128;
   auto outer=[](float t){V e=unit(t);return min(32.f/(abs(e.x)+1e-7f),17.f/(abs(e.y)+1e-7f));};
   auto R=[&](float t,float z){
     float r=bore;
     if(engaged&&z>head-39.6f&&z<head-4.7f){
       float h=head-z+(t-yaw)/360*pitch-5;
       float x=fabsf(h-pitch*roundf(h/pitch));
       r=max(r,1.31f+.71f*sat((.33f-x)/.28f)*sat((z-head+40)/4));
     }
     return mat==BRASS?max(r,min(4.f,4.34f-(hi-z))):r;
   };
   auto top=[&](float t,float z,bool out,V n){return Pt{at(t,z,out?outer(t):R(t,z)),n};};
   for(float z:{lo,hi}){
     V n=up*(z==lo?-1:1);
     m.quad(top(a,z,0,n),top(b,z,0,n),top(b,z,1,n),top(a,z,1,n),mat);
   }
   V n=norm((at(b,hi,outer(b))-at(a,hi,outer(a))).perp());
   m.quad(top(a,lo,1,n),top(a,hi,1,n),top(b,hi,1,n),top(b,lo,1,n),mat);
   int count=(cut&&(i==0||i==N-1))?int((hi-lo)*22):int(hi-lo)*2;
   for(int k=0;k<count;k++){
     float z=lo+(hi-lo)*k/count,Z=lo+(hi-lo)*(k+1)/count;
     V l=unit(a)*-1,r=unit(b)*-1;
     m.quad(top(a,z,0,l),top(b,z,0,r),top(b,Z,0,r),top(a,Z,0,l),mat);
     if(cut&&(i==0||i==N-1)){
       float t=i==0?0:180;V f{0,-1,0};
       m.quad(top(t,z,0,f),top(t,z,1,f),top(t,Z,1,f),top(t,Z,0,f),mat);
     }
   }
 }
}
vector<unsigned char> frame(int num,int w){
 float t=num/30.f;int k=0;while(k<9&&t>=cue[k+1])k++;
 float u=(t-cue[k])/(cue[k+1]-cue[k]);
 auto E=[&](float a,float b){return S(a,b,u);};
 float gap=initial,above=0,az=0,tilt=85,width=51,z=8,offset=0;
 bool through=k>=5,bottom=true,top=true,bit=false,cut=true,show=true,wrong=false;
 float sweep=0;
 switch(k){
 case 0:{
   float a=E(0,.225),b=E(.68,.94);through=u>.51;bit=true;
   gap=initial*(1-b);above=through?2.4f*(1-E(.51,.68)):4.8f*(1-a);
   tilt=81;z=9;width=53-5*E(.23,.48);break;}
 case 1:{
   width=51-28*E(.05,.8);tilt=82+6*E(.1,.7);z=9-7*E(.08,.8);
   above=4.8f-2.4f*E(.46,.89);bit=true;break;}
 case 2:{
   above=pitch*(2-E(.20,.56));bit=true;tilt=88;
   width=29;z=1.3f+2.6f*E(.59,.81);break;}
 case 3:{
   width=26+17*E(.12,.74);z=1.2f+2.8f*E(.09,.67);tilt=88;
   above=pitch*(1-E(.05,.54));bit=true;break;}
 case 4:{
   bit=true;tilt=74+12*E(.22,.39);width=32+34*E(.3,.69);
   z=16-8*E(.43,.78);above=43.2f*E(.605,.877);
   gap=initial*(1-E(.89,.97));break;}
 case 5:{
   show=false;gap=initial+5*E(.03,.38);width=72-23*E(.41,.93);
   az=-12+12*E(0,.42);tilt=50+31*E(.21,.83);z=10-6*E(.55,.94);break;}
 case 6:{
   bottom=false;gap=0;above=29-19*E(.76,.96);
   tilt=55+30*E(.17,.56);width=24+4*E(.6,.87);z=10-4*E(.6,.92);
   if(u<.57){above=4.8f*(1-E(.28,.52));z=16;tilt=58;width=29;cut=u>.20;}
   break;}
 case 7:{
   top=false;above=27.f-9.6f*E(.40,.72);show=u>.36;gap=0;
   tilt=77+10*E(.13,.47);width=29-9*E(.24,.7);z=-2-3*E(.3,.7);break;}
 case 8:{
   bit=true;float b=E(.68,.92);gap=initial*(1-b);
   above=4.8f*(1-E(.02,.48));width=58-34*E(.48,.69);z=9-8*E(.48,.69);
   tilt=83+6*E(.5,.69);break;}
 default:{
   wrong=u>.49;show=wrong;tilt=84;width=47-17*E(.29,.78);z=6-6*E(.29,.71);
   above=wrong?3.6f:0;sweep=E(.51,.96)*-1080;break;}
 }
 float head=gap+thick+above;
 float yaw=(k==6||k==9)?sweep:360*(head-thick)/pitch;
 Model m;m.faces.reserve(53000);
 if(top)board(m,gap,gap+thick,through?2.28f:1.32f,BRASS,cut,head,yaw,show&&!through);
 if(bottom)board(m,-32,0,wrong?2.28f:1.32f,POST,cut,head,yaw,show&&!wrong);
 if(show)screw(m,head,yaw,bit);
 Camera C({offset,0,z},width,tilt,az,w);
 Surface s(w,C);s.shade(m);
 auto bar=[&](float x,float h,float X,float H,V c,float a=1){
   s.line({x,0,h},{X,0,H},width*(k==2?.008f:.0055f),c,a);
 };
 auto pointer=[&](float x,float h,float X,float H,V c,float a=1){
    bar(x,h,X,H,c,a);
    V d=norm(V{x-X,0,h-H})*(width*.037f);
    for(float f:{-.45f,.45f})bar(X,H,X+d.x+f*d.z,H+d.z-f*d.x,c,a);
 };
 auto bracket=[&](float x,float base,float span,V c,float a){
    bar(x,base,x,base+span,c,a);
    for(float h:{base,base+span})bar(x-.86,h,x+.86,h,c,a);
 };
 if(k==0||k==3||k==8){
   float x=width*.19f;
   V c=(gap<.05f)?green:(through?cyan:orange);
   bar(x-2,0,x+4,0,c);bar(x-2,gap,x+4,gap,c);
   if(gap>.1)bracket(x+3,0,gap,c,1);
   else{bar(x,.5,x+.58,-.04,c);bar(x+.58,-.04,x+1.65,1.29,c);}
 }
 if(k==1){
   pointer(-9,8,-1.9,5.9,orange,E(.4,.62));
   pointer(8,-2.7,1.9,-1.05,cyan,E(.6,.8));
 }
 if(k==2){
   float e=E(.2,.56);
   for(int i:{0,1}){
     float a=i?.93f+.07f*E(.53,.72):1-.62f*E(.57,.75);
     float H=i?6.45f:-.75f;V c=i?V{12,46,77}:cyan;
     bracket(6,H-pitch,pitch,c,a);
     bar(2.1,H-e*pitch,6,H-e*pitch,c,a);
   }
 }
 if(k==4&&u>.76){
   for(float f:{-1.f,1.f})pointer(f*17,23,f*17,gap+thick+.3,cyan,E(.76,.84));
 }
 if((k==5&&u>.5)||(k==9&&!wrong)){
   for(float f:{-1.f,1.f}){
     bar(f*2.28,gap+.2,f*2.28,gap+9,orange);
     bar(f*1.32,-.1,f*1.32,-6,cyan);
   }
 }
 if(k==6&&u>.57)pointer(-7,13,-7,13-7*E(.76,.96),cyan,E(.44,.55));
 if(k==6&&u>.57){for(float f:{-1.f,1.f})bar(f*2.28,2,f*2.28,12,cyan);}
 if(k==7){for(float f:{-1.f,1.f})bar(f*1.32,0,f*1.32,-9,cyan,1-E(.41,.65));pointer(7,-3,1.35,-4,orange,E(.12,.31));}
 if(wrong){
   for(float f:{-1.f,1.f})bar(f*2.28,0,f*2.28,-6,red,E(.51,.65));
 }
 vector<unsigned char> pix(3*s.col.size());unsigned char *dst=pix.data();
 for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=max(0.f,min(255.f,v));
 return pix;
}
#include "writer.h"
