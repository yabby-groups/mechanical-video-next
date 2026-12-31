// SPDX-License-Identifier: GPL-3.0-or-later
// Looking down on the free edge, x points out of the refrigerator, y into it.
#include "studio.h"
#include "timing.h"
void box(Model&m,V o,float x,float y,float h,int mat,float r=.08f,float yaw=0){
 m.B={o,yaw};m.forge({{-x,-y},{x,-y},{x,y},{-x,y}},mat,h,min(r,.65f*min(h,min(x,y))));m.B={};
}
// Sweep a closed cross section between two heights. Cut faces use the
// material of the wall, leaving the central void open at both ends.
void wall(Model&m,Path a,Path b,int mat,float z0,float z1){
 for(int i=1;i<int(a.size());i++){
  auto A=a[i-1],B=a[i],C=b[i],D=b[i-1];
  auto triad=[&](V a,V b,V c,V d,V n){
    m.quad({a,n},{b,n},{c,n},{d,n},mat);};
  V lo=up*z0,hi=up*z1;
  triad(A+hi,B+hi,C+hi,D+hi,up);
  triad(A+lo,D+lo,C+lo,B+lo,up*(-1));
  triad(A+lo,B+lo,B+hi,A+hi,norm((B-A).perp()));
  triad(D+lo,D+hi,C+hi,C+lo,norm((D-C).perp()));
  if(i==1)triad(A+lo,A+hi,D+hi,D+lo,norm((A-D).perp()));
  if(i+1==a.size())triad(B+lo,C+lo,C+hi,B+hi,norm((C-B).perp()));
 }
}
void gasket(Model&m,float gap,float thickness,bool light=false){
 float h=min(14.5f,gap-thickness),squeeze=14.5f-h;
 int rubber=light?AZURE:POST;
 Path outer,inner;
 for(int i=0;i<=96;i++){
  float t=i*2*3.14159265f/96,co=cosf(t),si=sinf(t);
  float x=(8.95f+.51f*squeeze)*co;
  float y=h*sat(.46f+si*(.57f+.022f*squeeze));
  outer.push_back({x,y-gap});
  inner.push_back({x*.885f,.98f+(h-1.96f)*y/h-gap});
 }
 wall(m,outer,inner,rubber,-19,0);
 for(float side:{-1.f,1.f}){
  Path a,b;
  for(int i=0;i<=24;i++){
   float f=i/24.f;
   float x=5.f+8*f,y=1.0f+5.86f*f-9.72f*f*f;
   a.push_back({side*x,y-gap});b.push_back({side*(x-.35f),y-gap-1.10f+.67f*f});
  }
  wall(m,a,b,rubber,-19,0);
 }
 auto feet=[&](Path a){for(V&v:a)v.y-=gap;return a;};
 wall(m,feet({{-2.5f,0},{-2.5f,-1.7},{-3.8f,-1.7},{-1.55f,-6.1},{0,-6.9},{1.55f,-6.1},{3.8f,-1.7},{2.5f,-1.7},{2.5f,0}}),
        feet({{-1.48f,0},{-1.48f,-1.7},{-1.83f,-2.4},{-.82f,-5.2},{0,-5.72},{.82f,-5.2},{1.83f,-2.4},{1.48f,-1.7},{1.48f,0}}),POST,-19,0);
}
void cutaway(Model&m,float gap,float slip,bool hot,bool rail,bool paper=true){
 // Section through the local door liner with a recessed retaining groove.
 box(m,{0,-gap-16.2f,-9.5},59,8.7,9.5,BLACK,.24);
 for(float side:{-1.f,1.f}){
  box(m,{side*31.7f,-gap-5.76f,-9.5},27.5,1.74,9.5,STEEL,.12);
  box(m,{side*3.49f,-gap-.69f,-9.5},.76,.69,9.5,STEEL,.08);
  box(m,{side*31.7f,-gap-3.78f,-9.5},27.5,.26,9.5,STEEL,.1);
  box(m,{side*36.55f,-gap-1.84f,-9.5},22.65,1.84,9.5,STEEL,.12);
 }
 box(m,{-12,8,-9.5},44,7.37,9.5,BLACK,.13);
 box(m,{-12,.35f,-9.5},44,.35,9.5,rail?AZURE:TOOL,.07);
 box(m,{31.63,3.4,-9.5},.37,2.9,9.5,TOOL,.1);
 if(paper){
  box(m,{slip,-.245f,-9.3f},40,.245,9.5,AMBER,.038);
  for(int i=-5;i<=5;i++)box(m,{slip+i*7.f,-.245f,.21f},.16,.236,.016,INK,.003);
 }
 gasket(m,gap,paper?.49f:0,hot);
}
void refrigerator(Model&m,float degrees,float high,float slip,float error,bool card=true){
 // Full scale in mm. Opening hinge is on the left. Right jamb x=0.
 box(m,{-315,311,837},340,310,827,STEEL,6);
 box(m,{-315,.85,837},339,.85,823,BLACK,.5);
 box(m,{1,.07,837},23,.09,816,TOOL,.05);
 box(m,{-315,-39,1387},340,49,276,TOOL,5);
 box(m,{-315,-59,1114},333,21,5,BLACK,2.3);
 for(float x:{-610.f,-30.f}){
  box(m,{x,38,7},23,24,7,BLACK,3);
  box(m,{x,-7,1109},18,14,3,BLACK,1.6);
 }
 // Contact model varies along height when the door is out of alignment.
 int start=m.faces.size();
 box(m,{-315,-57,557},340,45,545,TOOL,5);
 box(m,{-315,-16,557},330,6,535,BLACK,3);
 for(float x:{0.f,-630.f})box(m,{x,-8,557},12,4,523,POST,2.55);
 for(float z:{34.f,1080.f})box(m,{-315,-8,z},303,4,12,POST,2.2);
 box(m,{-315,-64,1099},307,22,3.2,INK,1.3);
 V hinge{-638,-10,55};
 for(size_t j=start;j<m.faces.size();j++){
   Face&f=m.faces[j];for(Pt*q:{&f.a,&f.b,&f.c}){
     V a=q->p;
     if(f.m==POST&&a.y>-7.99f)a.y+=(3.81f-1.6f*sat((a.z-80)/920)*error)*sat((a.y+8)/4);
     q->p=hinge+(a-hinge).xrot(error*.5f).zrot(-degrees);q->n=q->n.xrot(error*.5f).zrot(-degrees);
   }
 }
 if(card){
   // Sheet against the jamb, one registration stroke at the exposed end.
   box(m,{25+slip,-.17f,high},106,.17,43,AMBER,.08);
   for(float dx:{69.f,75.f})box(m,{25+slip+dx,-.385f,high},1.18,.055,42,RED,.017);
 }
 // Kitchen cabinet edge, wood countertop, toe kick and tile returns.
 box(m,{-166,310,-22},1480,1399,22,BRASS,1);
 box(m,{-417,661,803},1330,12,947,BLACK,2);
 box(m,{355,325,430},285,285,425,BRASS,3);
 box(m,{355,324,867},292,310,17,BRASS,4);
 for(int j=0;j<3;j++){
  box(m,{354,32,187.f+262*j},276,9,128,BLACK,3);
  box(m,{354,17,282.f+262*j},85,8,4,TOOL,2);
 }
 box(m,{344,637,1320},372,14,444,POST,1.4);
 for(int j=0;j<7;j++)box(m,{344,621,901.f+j*124},372,1,2,STEEL,.3);
}
vector<unsigned char> frame(int num,int w){
 float t=num/30.f;int k=0;while(k<10&&t>=cue[k+1])k++;
 float a=t-cue[k],u=a/(cue[k+1]-cue[k]);
 auto E=[&](float l,float r){return S(l,r,u);};
 bool cut=false,hot=false,rail=false,card=true;
 float yaw=51,tilt=80,width=388,py=982,dx=0,move=0,error=0;
 float gap=11.55,slip=0,lift=0,aim=0,cx=22;
 switch(k){
 case 0:
    error=1;
    if(u<.60){dx=178*E(.03,.51);width=430-44*E(.09,.42);aim=17;cx+=.51f*dx;}
    else{py=174;dx=16*E(.63,.87)+13*E(.89,.98);yaw=48;aim=-12;cx=42;width=330;}
    break;
 case 1:
    if(u<.42){py=980;width=3330-336*E(.04,.4);yaw=26;aim=-139;cx=-186;tilt=84;}
    else{cut=true;gap=21-9.45f*E(.64,.95);width=87-31*E(.43,.88);}
    break;
 case 2:cut=true;gap=14.96;rail=u<.48;hot=!rail;width=61-7*E(.51,.89);lift=rail?1.6:0;break;
 case 3:cut=true;gap=20-8.45f*E(.28,.71);width=55-10*E(.34,.99);break;
 case 4:cut=true;width=45+11*E(.36,.8);slip=29*E(.43,.97);break;
 case 5:
    if(u<.4){py=962;dx=127*E(.1,.34);error=1;width=452;cx+=dx*.37f;}
    else{cut=true;gap=11.55+5.25*E(.65,.91);width=52;}
    break;
 case 6:cut=true;gap=u<.49?11.55:16.8;slip=u<.49?4*E(.15,.45):52*E(.60,.92);width=49;break;
 case 7:
    py=624;move=8*(1-E(.46,.55));dx=153*(1-E(.28,.43))+59*E(.8,.99);
    cx=32+.38f*dx;width=596-231*E(.59,.79);yaw=54;break;
 case 8:{
    float v=fmodf(u*3,1);py=u<.3333f?876:u<.66667f?547:165;
    move=5*(1-S(.19,.43,v));dx=127*(1-S(.02,.21,v))+37*S(.56,.94,v);
    width=1910;tilt=86;cx=-132;aim=531-py;yaw=32;break;}
 case 9:
    py=911;move=14*E(.25,.45)*(1-E(.86,.92));dx=176*E(.05,.24)*(1-E(.80,.86))+24*E(.93,1);
    width=444+300*E(.29,.57)-271*E(.81,.94);yaw=58;cx=26+.34f*dx;card=u<.29||u>.79;
    break;
 case 10:
    py=966;error=1;dx=145*E(.02,.21);
    if(u>.30&&u<.658){cut=true;gap=16.8-5.25*E(.32,.56);width=54;card=false;}
    else{cx+=dx*.36f;width=497+112*E(.78,1);yaw=45;}
    break;
 }
 Model m;
 if(cut){
   cutaway(m,gap,slip,hot,rail,card);
   yaw=k<=3?-8*(1-E(.04,.45)):0;tilt=k<=3?17-14*E(.02,.58):5;py=0;aim=0;cx=0;
 }else{
   refrigerator(m,move,py,dx,error,card);
   if(k==9&&u>.59&&u<.795){
     float z=py-139+258*E(.59,.79);
     box(m,{7,-15,z},41,15,47,AZURE,8);
     for(int layer=0;layer<3;layer++)
       box(m,{7,-5.f-layer*10,z},46.f-layer*1.6f,5,49,AZURE,3.2);
     for(int i=0;i<3;i++)
       box(m,{7,-30.1f,z+28+4*i},38,.4,.86,IVORY,.15);
   }
 }
 V focus=cut?V{cx,-.48f*gap+lift,0}:V{cx,-23,py+aim};
 Camera cam(focus,width,tilt,yaw,w);Surface s(w,cam);s.shade(m);
 auto arrow=[&](V p,V d,V c,float b){
    V q=p+d*b,z=norm(d),n=z.perp();
    s.line(p,q,.32,c,b);
    for(float i:{-1.f,1.f})s.line(q,q-z*1.12+n*(.64f*i),.27,c,b);
 };
 if(k==0||k==5&&u<.4f||k==7||k==9){
    // Locator against the full door. Keep the indicator fixed to the measured height.
    auto mapPt=[&](float x,float y){return focus+cam.x*(width*x)+cam.y*(width*y);};
    for(int n=0;n<=25;n++)
      s.line(mapPt(-.449f+n*.0036f,-.099f),mapPt(-.449f+n*.0036f,.119f),width*.004,ink,.82);
    auto edge=[&](float x,float y,float xx,float yy,V c){s.line(mapPt(x,y),mapPt(xx,yy),width*.0034f,c);};
    for(float x:{-.449f,-.359f})edge(x,-.099f,x,.119f,white);
    for(float y:{-.099f,.046f,.119f})edge(-.449f,y,-.359f,y,white);
    float h=-.099f+py*.000132f;
    edge(-.385f,h,-.33f,h,orange);
    for(int n=-2;n<=2;n++)edge(-.359f+.004f*n,h-.011f,-.359f+.004f*n,h+.011f,orange);
 }
 if(k==3)for(float side:{-1.f,1.f})arrow({side*10.2f,-6,0},{side*5.2f,0},orange,E(.64,.94));
 if(k==4){
  if(u<.42){arrow({0,-7.2,0},{0,5.6},cyan,E(.03,.26));arrow({0,5.6,0},{0,-4.5},cyan,E(.07,.31));}
  else{
   arrow({9,-.2f,0},{11,0},cyan,E(.41,.56));
   for(float i:{-1.f,1.f})arrow({4,1.47f*i-.2f,0},{-8,0},red,E(.54,.69));
  }
 }
 if((k==10&&!cut)||k==8){
   V o{25,-.6f,py};float radius=58;
   if(k==8)radius=95;
   V old=o+cam.x*radius;
   for(int j=1;j<=64;j++){
     float a=j*6.283185f/64;
     V q=o+(cam.x*cosf(a)+cam.y*sinf(a))*radius;
     s.line(old,q,width*.005f,orange,S(0,.12,u));old=q;
   }
 }
 if((k==5&&u>=.4)||k==6){
   for(int i=0;i<2;i++){
     float pinch=(i?5.25f:0)*(k==5?E(.58,.795):1);
     float shift=k==6?(i?61*E(.67,.95):7*E(.67,.96)):0;
     float G=11.55f+pinch;
     Model section;cutaway(section,G,shift,false,false);
     Camera top({0,-7.6,0},76,6,0,w);
     Surface half(w,top);half.shade(section);
     if(i&&pinch>4.6f&&shift<30){
       float a=S(4.6,5.25,pinch)*(1-S(8,30,shift));
       half.line({-4,-1.36,0},{4,-1.36,0},.63,orange,a);
       half.line({5,-1.36,0},{12,-4,0},.24,orange,a);
     }
     for(int y=0;y<s.h;y++)for(int x=0;x<w/2;x++)
       s.col[y*w+x+i*w/2]=half.col[y*w+x+w/4];
   }
   for(int y=0;y<s.h;y++)for(int x=-2;x<=2;x++)s.col[y*w+w/2+x]=ink;
 }
 vector<unsigned char> pix(3*s.col.size());unsigned char *dst=pix.data();
 for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=max(0.f,min(255.f,v));
 return pix;
}
#include "writer.h"
