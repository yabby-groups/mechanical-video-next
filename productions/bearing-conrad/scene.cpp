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
void cage(Model&m,float phase,float lift){
 for(int j:{-1,1}){
 for(int i=0;i<8;i++){
  float a=phase+i*45;
  m.B={unit(a+22.5f)*R+up*(j*lift)};
  m.disk(BRASS,.85,-.67,.67,.21,30);
  m.B={};for(int k=-36;k<36;k++){
    auto P=[&](int u,float d){V v=unit(a+u*.625);float z=sqrtf(max(0.f,16.6f-sq(len(v*R-unit(a)*R))));
      return m.point(v*(R+d)+up*(j*(lift+z+.16f)),norm((v-unit(a))*R+up*(j*(z+.13f))));};
    m.quad(P(k,-1.02),P(k,1.02),P(k+1,1.02),P(k+1,-1.02),BRASS);
  }
 }}
}
vector<unsigned char> frame(int num,int w){
 float t=num/30.f;Model M;
 float e=5.25f*(.59f*S(1.14,2.30,t)+.41f*S(3.16,4.10,t))*(1-S(back,back+1.28,t)),spread=S(fan,fan+1.8,t);
 bool sec=t>=cut&&t<keep;
 float spin=max(0.f,t-keep-1.48f)*65;
 M.B={};ring(M,false,sec);M.B={{-e,0}};ring(M,true,sec);
 float z=18-8.10*S(0,.6,t)+2.0*S(.7,1.14,t)-11.90*S(4.21,5.12,t);
 float d=R-1.12*S(1.28,2.14,t)+1.12*S(5.12,5.68,t);
 if(t<feed)ball(M,{d,0,z},BRASS);
 else if(sec){if(t<17.6||t>=19.82)ball(M,{R,0,0},BRASS);ball(M,{-R,0,0},TOOL);}
 else{
  float step=(back-feed-.1)/8.f;
  for(int i=0;i<8;i++){
   float T=feed+i*step;
   if(i&&t<T)continue;
   float a=(i%2?-1:1)*(i%2?3-i/2:4-i/2)*23.25f;
   float bias=11.625f*S(back-.13,back+.45,t);
   float part=i?S(T+.5*step,T+1.16*step,t):S(T,T+.78*step,t);
   float pos=(a*part-bias)*(1-spread)+spread*(i%2?-1:1)*(3.5f-i/2)*45+spin;
   ball(M,unit(pos)*(R-(i?1.12f:0.f)*(1-part))+up*(i?16*(1-S(T,T+.5*step,t)):0),i?TOOL:BRASS);
  }
  if(t>=keep){cage(M,22.5+spin,15*(1-S(keep,keep+1.45,t)));M.B={unit(spin*2.484)*14.45f};M.disk(AZURE,.8,7.51,7.56,.02);}
 }
 float tilt=t<feed?42-38*S(.68,2.55,t):5;
 V center={0,-2.4,0};float width=110;
 if(t<1.22){width=68;center={12,-1,4};}
 else if(t<feed){width=110-52*S(3.54,feed,t);center={15*S(3.54,feed,t),-2,0};}
 if(sec){tilt=87;center={19,-2,-1};width=43-5*S(cut,keep,t);}
 if(t>=keep){tilt=21+11*S(keep,keep+5,t);width=106;}
 Surface s(w,Camera(center,width,tilt,0,w));s.shade(M);
 if(t>1.3&&t<feed-.5){s.arc({-e,0,7.6},14,-68,68,.43,cyan);s.arc({0,0,7.6},24,-45,45,.43,orange);}
 if(sec){float show=S(cut+.75,cut+1.4,t);
 for(int j:{-1,1})for(int i=-18;i<18;i++){
    auto edge=[&](int k){float a=k*acosf(h/r)/18;return V{R+j*r*cosf(a),0,r*sinf(a)};};
    s.line(edge(i),edge(i+1),.24,j<0?cyan:orange,show);
 }for(int j:{-1,1})s.line({R+j*h,0,3.2},{R+j*h,0,6.7},.24,orange,show);}
 vector<unsigned char> pix(3*s.col.size());auto dst=pix.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=max(0.f,min(255.f,v));return pix;
}
#include "writer.h"
