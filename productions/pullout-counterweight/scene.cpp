// SPDX-License-Identifier: GPL-3.0-or-later
#include "studio.h"
#include "timing.h"
void slab(Model&m,V c,float x,float y,float z,int mat){
 m.B={c};m.forge({{-x,-y},{x,-y},{x,y},{-x,y}},mat,z,min(.16f,z*.4f));m.B={};
}
void bend(Model&m,V o,float r,float start,float end,float tube,int mat){
 int n=72;
 for(int i=0;i<n;i++)for(int j=0;j<32;j++){
   auto pt=[&](int k,int h){
    float a=(start+(end-start)*k/n)*RAD;
    V e{cosf(a),0,sinf(a)},f=unit(360.f*h/32),N=e*f.x+V{0,f.y,0};
    return Pt{o+e*r+N*tube,N};};
   m.quad(pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1),mat);
 }
}
constexpr float stop=11.6f,stroke=20,deck=-49;
void sink(Model&m,float d,bool trace){
 // Cabinet bottom, tile seams, counter and lip of basin, open front cut.
 slab(m,{0,0,-50},36,13,1,BRASS);
 slab(m,{-34,0,-25},1,13,24,BRASS);
 slab(m,{34,0,-25},1,13,24,BRASS);
 slab(m,{0,13,-25},34,.5,24,POST);
 for(int x=-6;x<=6;x++)for(int i=0;i<5;i++)slab(m,{x*9.f,14,4.f+8*i},4.45,.5,3.95,POST);
 slab(m,{-17,0,-1.25},23,12,1.25,BRASS);
 slab(m,{24,11.5,-1.25},18,1,1.25,BRASS);
 slab(m,{40,0,-1.25},3,12,1.25,BRASS);
 slab(m,{6.2,0,-8},.35,11,8,STEEL);
 slab(m,{36,0,-8},.35,11,8,STEEL);
 slab(m,{21,10.6,-8},15,.4,8,STEEL);
 slab(m,{21,0,-16},15,11,.5,STEEL);
 m.B={};m.lathe(TOOL,{{0,0},{3.45,0},{3.45,.38},{3.3,.58},{2.8,.64},{2.7,1},{2.4,4},{2.25,9},{1.8,11},{1.48,13},{1.48,22}},80);
 m.disk(BLACK,2.415,4,4.16,.02);
 m.B={{0,-1.8f,6},0,90};m.disk(STEEL,2.1,0,2,.17);m.disk(TOOL,2,2,3.3,.23);
 m.B={{0,-4.4,6},-12,-15};m.lathe(TOOL,{{0,0},{.77,0},{.59,5},{.4,6.2},{0,6.2}});
 m.B={};bend(m,{10,0,22},10,0,180,1.48,TOOL);
 m.B={{20,0,22}};m.disk(TOOL,1.48,-4,0);m.disk(BLACK,1.49,-4.25,-4);
 m.B={{20,0,18-d}};m.disk(BLACK,.59,-1,d+.4);m.disk(STEEL,1.34,-1.6,0,.06);
 m.lathe(TOOL,{{0,-7.75},{2.25,-7.75},{2.34,-7.55},{1.92,-5.35},{1.64,-3.22},{1.52,-.42},{1.47,-.16},{0,-.16}});
 m.disk(BLACK,2.2,-7.99,-7.72,.06);
 m.B={{20,-1.83f,14-d},0,90};m.disk(BLACK,.84,0,.26,.12);
 m.B={};
 if(trace){
   m.B={{20,0,0}};m.disk(AMBER,.61,18-d,22);m.B={};
   bend(m,{10,0,22},10,0,180,.6,AMBER);m.disk(AMBER,.6,-3,22);
   m.faces.erase(remove_if(m.faces.begin(),m.faces.end(),[](Face f){
    V p=(f.a.p+f.b.p+f.c.p)*(1.f/3);return p.y<0&&p.z>0&&p.y>-3.8&&p.x<22&&p.x>-3&&f.m==TOOL;}),m.faces.end());
 }
}
void cabinet(Model&m,float d,float bottle,float flash){
 const float low=-44.25f+.5f*d,weight=-41.6f+d;
 m.B={{-8,0,0}};m.disk(STEEL,.78,-14,-6);m.disk(TOOL,1.19,-16,-13,.14,6);m.disk(BLACK,1.05,-17,-16,.1);
 m.B={};bend(m,{-4,0,-6},4,90,180,.78,STEEL);m.B={{-4,0,-2},90,90};m.disk(STEEL,.78,0,2.8);m.B={{-8,0,0}};
 m.disk(AZURE,.55,low,-17);m.B={};bend(m,{-4,0,low},4,180,360,.55,AZURE);
 m.disk(AZURE,.55,low,-2);
 // Material markers on each straight leg; left fixed and right moves with the head.
 for(int i=0;i<28;i++){
   float z=-47+i*2.f;
   if(z>low&&z< -17.15f){m.B={{-8,0,z}};m.disk(STEEL,.57,0,.12,0,20);}
   if(z+d>low&&z+d< -2.2f){m.B={{0,0,z+d}};m.disk(STEEL,.57,0,.12,0,20);}
 }
 m.B={{0,0,weight}};m.lathe(flash>.2?AMBER:STEEL,{{.61,0},{2.26,0},{2.43,.24},{2.43,4.65},{2.18,4.9},{.61,4.9},{.61,0}});
 for(int i=0;i<3;i++)m.disk(BLACK,2.44,1.6f+i*.44f,1.71f+i*.44f,.025);
 m.disk(AMBER,.84,-.45,0,.07);
 slab(m,{-.75f,0,weight-.22f},.24,.35,.23,AMBER);
 // Pump spout reaches the outer annulus only, clear of the hose.
 float x=6.4f+bottle;
 m.B={{x,0,deck}};
 m.lathe(AZURE,{{0,0},{3.85,0},{4.1,.43},{4.15,2.1},{4,8.7},{3.8,10.3},{3.22,11.75},{2.83,12.4},{1.58,13.35},{1.53,14.4},{0,14.4}});
 m.disk(IVORY,4.16,3,8.7,.11);m.disk(AMBER,1.68,14,15.9,.2);m.disk(IVORY,.79,15.9,18.4);
 slab(m,{x-1.77f,0,-30.5f},3.1,1,.5,IVORY);
 m.B={};
}
vector<unsigned char> frame(int num,int w){
 float t=num/30.f;int k=0;while(k<7&&t>=cue[k+1])k++;
 float u=(t-cue[k])/(cue[k+1]-cue[k]);auto E=[&](float a,float b){return S(a,b,u);};
 float d=0,b=15,flash=0,tilt=85,az=-6,W=58,x=0,z=-32;
 bool trace=false;
 switch(k){
 case 0:{
   float out=E(.465,.68);d=stop+(stroke-stop)*(1-E(0,.17))+4*E(.33,.445)-(stop+4)*E(.72,.95);
   b=15*out;
   if(u<.32||u>.71){x=13;z=10;W=88;tilt=78;az=15;}
   else{W=63;z=-34;flash=1;}
   break;}
 case 1:{
   d=stroke*E(.44,.87);flash=E(.61,.83);
   if(u<.33){W=67;x=12;z=16;az=13;tilt=79;}
   else{W=91;z=-27+8*E(.42,.91);az=-10+10*E(.33,.8);}
   break;}
 case 2:{
   d=stroke-10*E(.78,.98);trace=u>.18&&u<.6;
   x=11-14*E(.26,.69);z=12-43*E(.4,.7)+9*E(.79,.98);
   W=99-35*E(.49,.78);az=0;tilt=88;
   break;}
 case 3:{
   d=10+10*E(.21,.52)-20*E(.63,.89);flash=E(.09,.26);
   if(u>.84){x=16;z=12;W=65;az=12;tilt=77;}
   else{z=-34+.53f*d;W=52+30*E(.28,.49);az=-8+8*E(.12,.42);}break;}
 case 4:{
   d=20*E(.05,.38)-(20-stop)*E(.66,.80);b=15*(1-E(.395,.64));flash=E(.12,.4);
   z=-30;W=80-48*E(.63,.9);x=3;az=-5;
   break;}
 case 5:{
   float e=E(.40,.72);d=20*e;W=87;az=0;tilt=89;z=-33;x=-2;break;}
 case 6:{
   d=20-20*E(.03,.32)+10*E(.42,.72);W=87;az=0;tilt=89;z=-33;x=-3;break;}
 default:{
   d=10+10*E(.015,.28)-20*E(.38,.87);W=90;z=-26;az=-9+9*E(.21,.8);flash=E(.33,.5);
   if(u<.31||u>.84){x=12;z=9;W=92;tilt=76;az=13;}
 }
 }
 Model m;sink(m,d,trace);cabinet(m,d,b,flash);
 Camera C({x,0,z},W,tilt,az,w);Surface s(w,C);s.shade(m);
 auto line=[&](float X,float Z,float Y,float H,V c,float a=1){s.line({X,0,Z},{Y,0,H},.005f*W,c,a);};
 auto measure=[&](float X,float Z,float H,V c){
  line(X,Z,X,H,c);for(float h:{Z,H})line(X-1.4,h,X+1.4,h,c);};
 if(k==0&&u<.32)measure(26,18,18-d,orange);
 if(k==4&&u>.725){float e=E(.73,.82);line(8,-26,2,-30,orange,e);line(2,-30,3,-28,orange,e);line(2,-30,4.4,-30,orange,e);}
 if(k==5||k==6){
   float H=-48.25f+d*.5f;
   measure(-15,-48.25,H,cyan);
   line(-15,H,-4,H,cyan);
   measure(7,-41.6,-41.6+d,orange);
   line(2.4,-41.6+d,7,-41.6+d,orange);
   if(k==6){for(float X:{-8.f,0.f})line(X,-44.25f,X,-44.25f+.5f*d,green);}
 }
 vector<unsigned char> pix(3*s.col.size());unsigned char *dst=pix.data();
 for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=max(0.f,min(255.f,v));
 return pix;
}
#include "writer.h"
