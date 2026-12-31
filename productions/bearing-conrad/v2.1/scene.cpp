// SPDX-License-Identifier: GPL-3.0-or-later
// Use the original MV-004 rasterizer, lighting and frame writer.
#include "studio.h"
#include "timing.h"
constexpr float R=19.25f,r=3.75f,h=2.80f;
void ring(Model &m,bool inner,bool section){
 float sign=inner?-1:1,lip=R+sign*h,edge=inner?12.5f:26.f;
 Path p={{lip,7.16},{lip+sign*.32f,7.5},{edge-sign*.6f,7.5},{edge,6.9},{edge,-6.9},{edge-sign*.6f,-7.5},{lip+sign*.32f,-7.5},{lip,-7.16}};
 float theta=acos(h/r);
 for(int j=0;j<=40;j++){float a=theta*(j/20.f-1);p.push_back({R+sign*r*cosf(a),r*sinf(a)});}
 p.push_back(p.front()); if(!inner)reverse(p.begin(),p.end());
 if(section){
   for(int j=0;j<2;j++){
    float f=j?-1:1; V N={0,-1};
    for(size_t k=1;k<p.size();k++){
     V a=p[k-1],b=p[k];
     auto P=[&](V v){return m.point({v.x*f,0,v.y},N);};
     m.tri(P({(edge+lip)*.5f,0}),P(a),P(b),inner?AZURE:STEEL);
    }
   }
 }
 size_t start=m.faces.size();m.lathe(inner?TOOL:STEEL,p,192);
 if(section)m.faces.resize(start+(m.faces.size()-start)/2);
}
void ball(Model &m,V c,int mat){
 m.B={c};for(int j=-12;j<12;j++)for(int i=0;i<48;i++){
  auto P=[&](int a,int b){V n=V{1}.zrot(a*7.5).xrot(0);n=n*cosf(b*7.5*RAD)+up*sinf(b*7.5*RAD);return m.point(n*r,n);};
  m.quad(P(i,j),P(i+1,j),P(i+1,j+1),P(i,j+1),mat);
 }
}
void cage(Model&m,float phase,float lift,bool cut){
 for(int j:{-1,1}){
 for(int i=0;i<8;i++){
  float a=phase+i*45;if(cut&&j==1&&unit(a).y<-.99f)continue;
  m.B={unit(a+22.5f)*R+up*(j*lift)};
  m.disk(STEEL,.85,-.67,.67,.21,30);
  m.B={};for(int k=-36;k<36;k++){
    auto P=[&](int u,float d){V v=unit(a+u*.625);float z=sqrtf(max(0.f,16.6f-sq(len(v*R-unit(a)*R))));
      return m.point(v*(R+d)+up*(j*(lift+z+.16f)),norm((v-unit(a))*R+up*(j*(z+.13f))));};
    m.quad(P(k,-1.02),P(k,1.02),P(k+1,1.02),P(k+1,-1.02),STEEL);
  }
 }}
}
// Alternate filling-slot design, section through the opposed reliefs.
void slotted(Model&m,bool inner,float yaw){
 float sign=inner?-1:1,lip=R+sign*h,edge=inner?12.5f:26.f;
 for(int i=-180;i<180;i++){
  auto point=[&](int j,int q){
   float d=R*sinf(j*RAD), relief=abs(j)<14?max(0.f,sqrtf(max(0.f,4.03f*4.03f-d*d))-h):0;
   float z=q==0?-7.4:q==1?7.4:q==2?7.4:q==3?0:-7.4;
   float x=q<2?edge:q==2?lip+sign*relief:q==3?R+sign*r:lip;
   return Pt{unit(j+yaw)*x+up*z,q==1||q==2?up:unit(j+yaw)*sign};
  };
  for(int q=0;q<5;q++)m.quad(point(i,q),point(i+1,q),point(i+1,(q+1)%5),point(i,(q+1)%5),inner?TOOL:STEEL);
 }
}
// MV-005 2.1. Shots 5 and 7 use the full-resolution camera originals.
vector<unsigned char> frame(int num,int w){
 float t=num/30.f;Model M;int k=0;while(k<7&&t>=cue[k+1])k++;
 float u=sat((t-cue[k])/(cue[k+1]-cue[k]));
 float e=5.25f,tilt=20,width=94,spread=0,yaw=0,bias=0;
 V center={0,-1,0};bool sec=k==4;
 float feed=cue[1]+1.14f,back=cue[2]+.06f,fan=cue[2]+(cue[3]-cue[2])*.43f;
 if(k==0){
   float widen=S(.30,.71,u);
   e=5.25*S(.65,.985,u); tilt=42-22*widen; width=49+45*widen;
   center={15-15*widen,-1,5-5*widen};
 }else if(k==1){
   float q=S(.31,.85,u);width=94+3*q;tilt=20-4*q;
 }else if(k==2||k==3){
   e=5.25*(1-S(back,fan-.18,t));spread=S(fan,cue[3]-.32,t);tilt=16;width=97;
   bias=11.625f*S(back-.16,back+.42,t);
   if(k==3){yaw=-22.5*S(.08,.49,u);tilt=16+37*S(.25,.87,u);width=97-10*S(.1,.71,u);}
 }else if(sec){
   tilt=84;e=0;center={-19,-1,0};width=46-20*S(.03,.36,u)+6*S(.65,.95,u);
 }else if(k==6){
   // Revisit the clearance from the other side, before the cage is fitted.
   spread=1-S(.065,.30,u);bias=11.625f*(1-S(.45,.54,u));
   e=5.25*S(.335,.522,u);tilt=16-6*S(.51,.72,u);
   float move=S(.5,.7,u)-.77f*S(.80,.98,u);
   width=96-49*move;center.x=-18*move;
 }else abort();
 M.B={};ring(M,false,sec);M.B={{-e,0}};ring(M,true,sec);
 if(t<feed){
   float z=k==0?16-6.10*S(0,.268,u)+2*S(.365,.565,u):11.9f*(1-S(cue[1],feed,t));
   ball(M,{R-1.12f*S(2.78,4.1,t),0,z},BRASS);
 }else if(sec){
   if(u<.128||u>.377)ball(M,{-R,0,0},BRASS);
   ball(M,{R,0,0},TOOL);
 }else{
   float step=(cue[2]-feed-.11f)/8;
   for(int i=0;i<8;i++){
     float T=feed+i*step;if(i&&t<T)continue;
     float a=(i%2?-1:1)*(i%2?3-i/2:4-i/2)*23.25f;
     float part=i?S(T+.5*step,T+1.16*step,t):S(T,T+.78*step,t);
     float pos=(a*part-bias)*(1-spread)+spread*(i%2?-1:1)*(3.5f-i/2)*45;
     float rad=R-1.12f*(1-part);
     ball(M,unit(pos)*rad+up*(i?16*(1-S(T,T+.5*step,t)):0),i?TOOL:BRASS);
   }
 }
 Surface s(w,Camera(center,width,tilt,yaw,w));s.shade(M);
 if(k==0||t<feed){
   s.arc({-e,0,7.6},16.4,-42,42,.32,cyan);s.arc({0,0,7.6},22.14,-33,33,.32,orange);
 }
 if(k==2)s.arc({},R,0,360,.18,cyan,.52);
 if(k==3)for(int j:{-1,1})s.arc(up*7.42,R+j*h,123,192,.24,cyan,S(.45,.72,u));
 if(sec){
   float show=S(.12,.25,u);
   for(int j:{-1,1}){
    for(int i=-18;i<18;i++){
     auto edge=[&](int k){float a=k*acosf(h/r)/18;return V{-R-j*r*cosf(a),0,r*sinf(a)};};
     s.line(edge(i),edge(i+1),.24,j<0?cyan:orange,show);
    }
    s.line({-R-j*h,0,3.2},{-R-j*h,0,6.7},.24,orange,show);
   }
   if(u>.685)for(float j:{-1.f,1.f}){
    float z=j*(3.8+2.5*S(.685,.83,u));s.line({-R,0,j*2.8f},{-R,0,z},.19,red);
    for(float i:{-1.f,1.f})s.line({-R,0,z},{-R+i*.67f,0,z-j*.81f},.18,red);
   }
 }
 if(k==6){
   float o=S(.49,.60,u);
   s.arc({-e,0,7.6},16.45,148,212,.27,cyan,o);s.arc({0,0,7.6},22.1,148,212,.27,orange,o);
   s.arc({-19.25,0,9},r,0,360,.25,red,S(.59,.70,u));
 }
 vector<unsigned char> pix(3*s.col.size());auto dst=pix.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=max(0.f,min(255.f,v));return pix;
}
#include "writer.h"
