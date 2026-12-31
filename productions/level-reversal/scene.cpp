// SPDX-License-Identifier: GPL-3.0-or-later
#include "studio.h"
#include "timing.h"
V pitchV(V p,float a){return V{p.x,p.z,-p.y}.zrot(a).xrot(90);}
void rect(Model&m,V o,float a,float b,float c,int mat,float r=.05){
 m.B={o};m.forge({{-a,-b},{a,-b},{a,b},{-a,b}},mat,c,min(r,min(c*.65f,b*.69f)));m.B={};
}
void transform(Model&m,size_t first,V origin,float deg){
 for(int i=int(first);i<(int)m.faces.size();i++){
  auto&f=m.faces[i];for(auto p:{&f.a,&f.b,&f.c}){p->p=pitchV(p->p,deg)+origin;p->n=pitchV(p->n,deg);}
 }
}
void window(Model&m,float X,float angle,float pos){
 size_t before=m.faces.size();
 // Clear front sight with a barrel-shaped bubble against the upper wall.
 m.B={{0,0,0},-90,-90};
 m.lathe(AZURE,{{0,-2.04},{.9,-2.04},{1,-1.92},{1.04,0},{1,1.92},{.9,2.04},{0,2.04}},52);
 for(float a:{-1.f,1.f}){
   m.disk(BLACK,1.18,a*2.04f-.18f,a*2.04f+.18f,.04);
   m.disk(INK,1.06,a*.84f-.033f,a*.84f+.033f,.01);
 }
 for(float f:{-1.f,1.f}){
   m.B={{pos,f*1.036f,.22f-.023f*pos*pos},0,f>0?-90.f:90.f};
   m.lathe(INK,{{0,0},{.49,0},{.52,.02},{0,.03}},48);
   m.lathe(IVORY,{{0,.025},{.455,.025},{.453,.052},{.34,.13},{0,.16}},48);
 }
 transform(m,before,{X,0,3.18f},angle);
}
void instrument(Model&m,float phi,float lift,float bias,float slope,float bubble){
 size_t start=m.faces.size();
 for(float z:{.3f,6.05f})rect(m,{0,0,z},29.4,1.54,.30,RED,.12);
 rect(m,{0,0,.038},29.2,1.36,.038,STEEL,.016);
 for(auto bounds:vector<pair<float,float>>{{-29,-23},{-17,-15},{-5,-3},{3,17},{23,29}}){
  float l=bounds.first,r=bounds.second;
  rect(m,{(r+l)/2,0,3.16f},(r-l)/2,.35,2.6,RED);
 }
 for(float f:{-1.f,1.f}){
   rect(m,{f*29.34f,0,3.17f},.66f,1.64,3.17,BLACK,.23);
   for(int k=0;k<4;k++)rect(m,{f*29.45f,0,.84f+k*1.51f},.55f,1.73,.28,STEEL);
   rect(m,{f*25,0,3.18f},.51,.42,1.52,BLACK,.20);
   // A small marker identifies the same physical end after reversal.
   rect(m,{-27.1f,f*.46f,3.15f},.43,.095,2.6,AMBER);
 }
 for(float x:{-20.f,0.f,20.f}){
   for(float f:{-1.f,1.f}){
     rect(m,{x+f*2.7f,0,3.18f},.42,1.38,2.54,BLACK,.21);
     rect(m,{x,0,3.18f+f*2.08f},2.49,1.38,.56,BLACK,.23);
   }
   window(m,x,x==0?bias:x<0?45:90,x==0?bubble:x<0?1.18f:1.23f);
 }
 for(int i=start;i<(int)m.faces.size();i++){
   auto&f=m.faces[i];for(auto p:{&f.a,&f.b,&f.c}){p->p=p->p.zrot(phi)+up*lift;p->n=p->n.zrot(phi);}
 }
 transform(m,start,{},slope);
}
vector<unsigned char> frame(int num,int w){
 float t=num/30.f;int k=0;while(k<9&&t>=cue[k+1])++k;
 float u=(t-cue[k])/(cue[k+1]-cue[k]);
 auto E=[&](float a,float b){return S(a,b,u);};
 float slope=1.3f,bias=-1.3f,rotate=0,W=76,tilt=75,Z=3.1f,az=0;
 bool marks=k>=2;int detail=0;
 switch(k){
 case 0:{
   rotate=E(.48,.69);
   if(u<.42||u>.71){W=u<.42?15-5*E(.08,.40):12-3*E(.74,1);tilt=88;}
   else{tilt=53;Z=5;}break;}
 case 1:{
   rotate=1;W=76;az=9-9*E(.12,.84);tilt=68+15*E(.12,.82);if(u<.39){W=10+5*E(.02,.39);tilt=88;};break;}
 case 2:{
   W=83;tilt=59;Z=3;marks=u>.65;break;}
 case 3:{W=12-4*E(.14,.66);tilt=89;break;}
 case 4:{rotate=E(.08,.52);tilt=49+35*E(.54,.87);W=80-13*E(.65,.91);break;}
 case 5:{
   bias=0;rotate=E(.50,.71);
   if(u>.25&&u<.49||u>.73){W=11;tilt=88;}
   else{W=77;tilt=u>.49?53:81;}break;}
 case 6:{
   W=71-57*E(.06,.32);tilt=87;detail=1;
   bias=-1.3f*E(.31,.68);break;}
 case 7:{
   rotate=E(.03,.33);detail=2;
   if(u<.37){tilt=58;W=76;}else{tilt=88;W=14-4*E(.53,.88);}break;}
 case 8:{
   bias=0;rotate=E(.38,.57);W=12;tilt=89;
   if(u>.345&&u<.60){W=78;tilt=49;}break;}
 default:{
   rotate=E(.17,.48);W=11;tilt=88;
   if(u>.14&&u<.51){W=77;tilt=54;}if(u>.81){W=77;tilt=80;}break;}
 }
 float lift=5.6f*sinf(rotate*RAD*180),a=rotate*180;
 float pos=.445f*(slope*cosf(a*RAD)+bias);
 if(k==0)pos-=.88f*(1-E(0,.18));
 if(k==3)pos+=.25f*(1-E(0,.21));
 Model m;size_t j=m.faces.size();rect(m,{0,0,-1.7f},60,35,1.7,BRASS,.19);
 for(int i=-2;i<=2;i++)rect(m,{0,6.6f+12*i,-.02f},60,.025,.025,BLACK,.005);
 if(marks)for(float f:{-1.f,1.f})rect(m,{30.13f*f,0,.021f},.13,5.3,.02,INK,.001);
 transform(m,j,{},slope);
 instrument(m,a,lift,bias,slope,pos);
 Camera C({0,0,Z},W,tilt,az,w);Surface s(w,C);s.shade(m);
 auto line=[&](float x1,float z1,float x2,float z2,V c,float alpha=1){
    s.line({x1,-1.4f,z1},{x2,-1.4f,z2},W*.005f,c,alpha);};
 if(k==2&&u<.64){float X=-29+58*E(.13,.61);line(X-3,-1+X*.023,X+3,-1+X*.023,cyan,E(.10,.18)*(1-E(.55,.64)));}
 if(k==2&&marks)for(float f:{-1.f,1.f}){
   float z=30.13f*f*sinf(slope*RAD);line(f*30.13f,z-3.1,f*30.13f,z,cyan,E(.65,.79));
 }
 if(k==4&&u>.52)line(-28,-.64,28,.64,cyan,E(.53,.69));
 if(W>40){V Q=pitchV(V{-27.1f,0,6.4f}.zrot(a)+up*lift,slope);s.line(Q+up*2.7,Q,1,orange);}
 if(W<20){
   float off=pos*cosf(a*RAD);
   float mark=off-.07f;
   if(k==0||k==3||k==5||k==8||k==9){
    line(mark,4.79,mark,4.07,orange);
    for(float f:{-1.f,1.f})line(mark,4.07,mark+f*.19,4.32,orange);
   }
   if(detail){
    float rad=(slope+bias*cosf(a*RAD))*RAD;
    line(-2.6,2.1f-2.6f*rad,2.6,2.1f+2.6f*rad,cyan,.98f);
    line(-3.8,1.12f-3.8f*slope*RAD,3.8,1.12f+3.8f*slope*RAD,orange,.9f);
   }
 }
 // PAIR
 if(k>=8 && !(k==9&&u>.81f)){
   // Same bench and observer, before and after. No further live turn.
   for(int panel=0;panel<2;panel++){
     Model half;
     float yaw=panel?180:0,err=k==8?0:-1.3f;
     instrument(half,yaw,0,err,1.3f,.445f*((panel?-1.3f:1.3f)+err));
     Camera close({0,0,3.18f},10.2,89,0,w);
     Surface view(w,close);view.shade(half);
     float a=panel?E(.34,.49):E(.06,.24),dx=.445f*(1.3f+(panel?-err:err));
     view.line({0,-1,2.35f},{dx*a,-1,2.35f},.064f,k==9?orange:cyan,a);
     view.line({0,-1,2.18f},{0,-1,2.52f},.045f,white,a);
     view.line({dx,-1,2.18f},{dx,-1,2.52f},.045f,white,a);
     for(int y=0;y<s.h;y++)for(int x=w/4;x<3*w/4;x++)
       s.col[y*w+x-w/4+panel*w/2]=view.col[y*w+x];
   }
   for(int y=0;y<s.h;y++)for(int i=-2;i<=2;i++)s.col[y*w+w/2+i]=ink;
 }
 vector<unsigned char> pix(3*s.col.size());unsigned char *dst=pix.data();
 for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=max(0.f,min(255.f,v));
 return pix;
}
#include "writer.h"
