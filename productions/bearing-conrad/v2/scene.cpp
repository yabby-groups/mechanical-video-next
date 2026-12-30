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
vector<unsigned char> frame(int num,int w){
 float t=num/30.f;Model M;int k=0;while(k<11&&t>=cue[k+1])k++;
 float u=sat((t-cue[k])/(cue[k+1]-cue[k]));
 float e=5.25f,tilt=22,width=96,spin=0,spread=0,yaw=0;
 V center={0,-1,0};bool sec=k==7||k==8;
 float feed=cue[2]+1.17,back=cue[5]+.06,fan=cue[5]+(cue[6]-cue[5])*.43;
 if(k==0){
  e=5.25*S(.50,.89,u);tilt=44-25*S(.33,.74,u);width=53+45*S(.35,.88,u);
  center={15-15*S(.35,.88,u),-1,6-6*S(.28,.79,u)};
 }else if(k==1){
  e=5.25*(1-S(.02,.28,u)+S(.42,.79,u));width=97-36*S(.64,.96,u);center.x=15*S(.64,.96,u);tilt=23-12*S(.11,.66,u);
 }else if(k==2){
  width=61+37*S(.08,.5,u);center.x=15*(1-S(.08,.5,u));tilt=15+7*S(.16,.81,u);
 }else if(k==3||k==4){
  float l=k==3?S(.27,.74,u):1-S(.14,.52,u);
  width=98-49*l;center.x=-18*l;tilt=22-9*l;
 }else if(k>=5){
  e=5.25*(1-S(back,fan-.18,t));spread=S(fan,cue[6]-.3,t);tilt=17;width=100;
 }
 if(k==6){yaw=22.5*S(.08,.49,u);tilt=17+35*S(.25,.87,u);width=98-10*S(.1,.71,u);}
 if(sec){tilt=84;center={19,-1,0};width=k==7?47-21*S(.04,.6,u):26+7*S(.42,.94,u);}
 if(k==9){tilt=43-20*S(.19,.66,u);width=85-26*S(.1,.41,u)+37*S(.59,.91,u);center.x=(94-width)*.45;spin=115*S(.57,1,u);}
 if(k==10){width=82;tilt=22;center={0,-7,0};spin=112.5;}
 if(k==11){
  width=53-16*S(.25,.86,u);center={15,-1,4};tilt=47-33*S(.15,.7,u);
  slotted(M,false,0);slotted(M,true,0);ball(M,unit(38*S(.58,.78,u))*R+up*(18*(1-S(.34,.58,u))),BRASS);
 }else{
  M.B={};ring(M,false,sec);M.B={{-e,0}};ring(M,true,sec);
  if(k<2||t<feed){
   float z=k==0?16-6.1*S(0,.27,u)+2*S(.33,.51,u):11.9;
   if(k==2)z*=1-S(cue[2],feed,t);
   ball(M,{R-1.12f*S(cue[1]-.9,cue[1],t)*(1-S(feed-.29,feed,t)),0,z},BRASS);
  }else if(sec){
   if(k!=7||u<.22||u>.47)ball(M,{R,0,0},BRASS);
   ball(M,{-R,0,0},TOOL);
  }else{
   float step=(cue[3]-feed-.08)/8;
   for(int i=0;i<8;i++){
    float T=feed+i*step;if(i&&t<T)continue;
    float a=(i%2?-1:1)*(i%2?3-i/2:4-i/2)*23.25f;
    float bias=11.625f*S(back-.13,back+.45,t);
    float part=i?S(T+.5*step,T+1.16*step,t):S(T,T+.78*step,t);
    float pos=(a*part-bias)*(1-spread)+spread*(i%2?-1:1)*(3.5f-i/2)*45+spin;
    ball(M,unit(pos)*(R-(i?1.12f:0.f)*(1-part))+up*(i?16*(1-S(T,T+.5*step,t)):0),k==10?(unit(pos).y<-.99f?BRASS:TOOL):(i?TOOL:BRASS));
   }
   if(k>=9){cage(M,22.5+spin,14*(1-S(cue[9]+.09*(cue[10]-cue[9]),cue[9]+.41*(cue[10]-cue[9]),t)),k==10);
    M.B={unit(spin*2.484)*14.45f};M.disk(AZURE,.8,7.51,7.56,.02);}
   if(k==10){M.B={};M.disk(POST,12.48,-8,8,.35);}
  }
 }
 Surface s(w,Camera(center,width,tilt,yaw,w));s.shade(M);
 if(k==0||k==1){s.arc({-e,0,7.6},16.4,-42,42,.32,cyan);s.arc({0,0,7.6},22.14,-33,33,.32,orange);}
 if(k==3||k==4){
  float o=k==3?S(.32,.64,u):1-S(.21,.46,u);
  s.arc({-e,0,7.6},16.45,148,212,.27,cyan,o);s.arc({0,0,7.6},22.1,148,212,.27,orange,o);
  s.arc({-19.25,0,9},r,0,360,.25,red,o);
  if(k==4)s.arc({},19.25,-90,-90+180*S(.43,.88,u),.43,orange);
 }
 if(k==5)s.arc({},R,0,360,.18,cyan,.52);
 if(k==6)for(int j:{-1,1})s.arc(up*7.42,R+j*h,-35,35,.24,cyan,S(.45,.72,u));
 if(sec){float show=k==7?S(.16,.34,u):1;
 for(int j:{-1,1})for(int i=-18;i<18;i++){
    auto edge=[&](int k){float a=k*acosf(h/r)/18;return V{R+j*r*cosf(a),0,r*sinf(a)};};
    s.line(edge(i),edge(i+1),.24,j<0?cyan:orange,show);
 }for(int j:{-1,1})s.line({R+j*h,0,3.2},{R+j*h,0,6.7},.24,orange,show);}
 if(k==8)for(float j:{-1.f,1.f}){
  float z=j*(3.8+2.5*S(.04,.39,u));s.line({R,0,j*2.8f},{R,0,z},.19,red);
  for(float i:{-1.f,1.f})s.line({R,0,z},{R+i*.67f,0,z-j*.81f},.18,red);
 }
 if(k==10){
  float y=-25*S(.04,.84,u);s.line({0,6,9},{0,y,9},.56,orange);
  for(int j:{-1,1})s.line({0,y,9},{j*2.f,y+3,9},.55,orange);
  s.arc({0,-R,4},4.38,0,360,.4,cyan,S(.36,.51,u));
 }
 if(k==11)for(float j:{-1.f,1.f})s.arc({R,0,7.65},4.05,j>0?-46:134,j>0?46:226,.23,cyan,S(.09,.27,u));
 vector<unsigned char> pix(3*s.col.size());auto dst=pix.data();for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=max(0.f,min(255.f,v));return pix;
}
#include "writer.h"
