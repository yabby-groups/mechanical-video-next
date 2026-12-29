// SPDX-License-Identifier: GPL-3.0-or-later
// Original parametric demonstration. Dimensions in mm; all shot angles in degrees.
// Build and run with bash render.sh. No models, image textures or fonts required.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <array>
#include <numeric>
#include <string>
#include <omp.h>
using namespace std;
constexpr float RAD=3.14159265359f/180;
float sq(float x){return x*x;}
float sat(float x){return min(1.f,max(0.f,x));}
float S(float a,float b,float t){float u=sat((t-a)/(b-a));return u*u*(3-2*u);}
struct V{
 float x=0,y=0,z=0;
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(float k)const{return{x*k,y*k,z*k};}
 V zrot(float a)const{float c=cosf(a*RAD),s=sinf(a*RAD);return{c*x-s*y,s*x+c*y,z};}
 V xrot(float a)const{float c=cosf(a*RAD),s=sinf(a*RAD);return{x,c*y-s*z,s*y+c*z};}
 V xy()const{return{x,y,0};}
 V perp()const{return{y,-x,0};}
};
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
float area(V a,V b){return a.x*b.y-a.y*b.x;}
float len(V a){return sqrtf(dot(a,a));}
V norm(V a){return a*(1.f/sqrtf(dot(a,a)+1e-15f));}
V unit(float a){return V{1}.zrot(a);}
V mix(V a,V b,float t){return a+(b-a)*t;}
using Path=vector<V>;
struct Pose{
 V p;float yaw=0,roll=0;
 V dir(V w)const{return w.xrot(roll).zrot(yaw);}
 V at(V w)const{return p+dir(w);}
};
struct Pt{V p,n;};
struct Face{Pt a,b,c;int m;};
enum {FLOOR,BRASS,TOOL,BLACK,STEEL,POST,AZURE,AMBER,RED,INK,IVORY,THREAD};
const V white{246,251,255},cyan{54,239,250},orange{255,172,47},red{255,77,60},green{89,250,151},ink{6,14,23};
const V up{0,0,1};
const float postX=42,postY=(11+postX*sinf(RAD*15))/cosf(RAD*15),floorZ=-7.5;
struct Model{
 vector<Face> faces;
 Pose B{};
 Pt point(V p,V n){return {B.at(p),B.dir(n)};}
 void tri(Pt a,Pt b,Pt c,int m){faces.push_back({a,b,c,m});}
 void quad(Pt a,Pt b,Pt c,Pt d,int m){tri(a,b,c,m);tri(c,d,a,m);}
 // Lathe profile in radius-height pairs, optionally a regular polygon.
 void lathe(int m,Path profile,int n=112,float yaw=0){
   for(int i=0;i<n;i++){
     V a=unit(yaw+360.f*i/n),b=unit(yaw+360.f*(i+1)/n);
     V l=n<=24?norm(a+b):a,r=n<=24?l:b;
     for(size_t k=1;k<profile.size();k++){
       V p=profile[k-1],q=profile[k],s=norm((q-p).perp());
       V ln=l*s.x+up*s.y,rn=r*s.x+up*s.y;
       quad(point(a*p.x+up*p.y,ln),point(b*p.x+up*p.y,rn),
            point(b*q.x+up*q.y,rn),point(a*q.x+up*q.y,ln),m);
     }
   }
 }
 void disk(int m,float r,float z1,float z2,float b=0,int n=112){
   lathe(m,{{0,z1},{r-b,z1},{r,z1+b},{r,z2-b},{r-b,z2},{0,z2}},n);
 }
 // Ear clipping for the concave, rolled edge of the forged head.
 void cap(Path v,int m,float z){
   int n=v.size(); vector<int> id(n);iota(id.begin(),id.end(),0);
   V N=up*(z>0?1:-1);
   while(id.size()>2){
     n=id.size();bool ok=false;
     for(int i=0;i<n;i++){
       int ia=id[(i+n-1)%n],ib=id[i],ic=id[(i+1)%n];
       V a=v[ia],b=v[ib],c=v[ic];
       if(area(b-a,c-b)<1e-7) continue;
       bool empty=true;
       for(int j:id)if(j!=ia&&j!=ib&&j!=ic&&area(b-a,v[j]-a)>=0&&area(c-b,v[j]-b)>=0&&area(a-c,v[j]-c)>=0){empty=false;break;}
       if(!empty) continue;
       tri(point(a+up*z,N),point(b+up*z,N),point(c+up*z,N),m);
       id.erase(id.begin()+i);ok=true;break;
     }
     if(!ok)break;
   }
 }
 void forge(Path v,int m,float h,float bevel){
   int n=v.size();Path N(n),mit(n),inside(n);
   for(int i=0;i<n;i++){
     V a=norm((v[i]-v[(i+n-1)%n]).perp()),b=norm((v[(i+1)%n]-v[i]).perp());
     N[i]=norm(a+b);mit[i]=N[i]*(1.f/max(.4f,dot(a,N[i])));
     inside[i]=v[i]-mit[i]*bevel;
   }
   for(float side:{-1.f,1.f})cap(inside,m,side*h);
   for(int i=0;i<n;i++){
     int j=(i+1)%n;V f=norm((v[j]-v[i]).perp());
     V a=dot(f,N[i])<.975f?f:N[i],b=dot(f,N[j])<.975f?f:N[j];
     quad(point(v[i]-up*(h-bevel),a),point(v[j]-up*(h-bevel),b),
          point(v[j]+up*(h-bevel),b),point(v[i]+up*(h-bevel),a),m);
     for(float side:{-1.f,1.f})for(int t=0;t<4;t++){
       auto P=[&](int k,V n,float angle){
         V q=unit(angle);return point(inside[k]+mit[k]*(bevel*q.x)+up*(side*(h-bevel+bevel*q.y)),n*q.x+up*(side*q.y));};
       quad(P(i,a,t*22.5),P(j,b,t*22.5),P(j,b,(t+1)*22.5),P(i,a,(t+1)*22.5),m);
     }
   }
 }
 void wrench(Pose pose){
   B=pose;
   // Parallel flats 15.02 mm apart. Before the roll the slot axis is -15°.
   auto J=[](float x,float y){return V{x,y}.zrot(-15);};
   Path v{J(-10.1,-7.51),J(-11,-8.41),J(-11,-9.65)};
   auto curve=[&](V a,V b,V c,int n){
     V p=v.back(); for(int i=1;i<=n;i++){float u=float(i)/n,s=1-u;
       v.push_back(p*(s*s*s)+a*(3*s*s*u)+b*(3*s*u*u)+c*(u*u*u));}};
   curve(J(-6.3,-16.9),J(6.5,-18.6),{15,-8.5},24);
   curve({18,-5.85},{19.5,-5},{24,-5},10);
   v.push_back({160,-5});v.push_back({160,5});v.push_back({24,5});
   curve({20,5},{17.3,6.1},{14,9.5},12);
   curve({8.8,14.9},J(-4,19),J(-11,9.65),25);
   v.push_back(J(-11,8.41));v.push_back(J(-10.1,7.51));v.push_back(J(6.0,7.51));
   curve(J(8.8,7.51),J(10.4,3.9),J(10.4,0),14);
   curve(J(10.4,-3.9),J(8.8,-7.51),J(6,-7.51),14);
   forge(v,TOOL,2.75,.65);
   // A coloured witness stripe on each face lets the viewer follow the roll.
   for(float d:{-1.f,1.f}){
     auto inlay=[&](float x,float w,float z,int m){
       Path a;for(int k=0;k<=16;k++)a.push_back(V{x,0}+unit(90+180.f*k/16)*w);
       a.push_back({150,-w});a.push_back({150,w});
       cap(a,m,d*z);};
     inlay(21,3.28,2.76,BLACK);inlay(21,3.02,2.78,STEEL);
     inlay(21,2.68,2.80,d==1?AZURE:AMBER);
     for(int k=0;k<3;k++){
       float x=23+2*k;cap({{x-1,-1.76},{x,-1.76},{x+1.7f,1.76},{x+.7f,1.76}},IVORY,d*2.82);
     }
   }
 }
 void nut(float angle,bool isolated){
   B={{0,0,angle*1.25f/360},angle};
   float r=15/sqrtf(3);
   lathe(BRASS,{{r-.55f,-4.3},{r,-3.66},{r,3.48},{r-.66f,4.24}},6);
   lathe(BRASS,{{4.88,4.24},{4.48,3.82},{4.48,-3.86},{4.82,-4.3}});
   for(int i=0;i<6;i++)for(int k=0;k<24;k++){
     V a=unit(60*i),b=unit(60*i+60);
     V aa=mix(a,b,k/24.f),bb=mix(a,b,(k+1)/24.f);
     auto top=[&](V v,float r){return point(v*r+up*4.24,up);};
     quad(top(aa,r-.66f),top(bb,r-.66f),top(norm(bb),4.88),top(norm(aa),4.88),BRASS);
   }
   if(isolated){
     for(int k=0;k<700;k++){
       auto p=[&](int i,float dz,float r,float slope){
         V u=unit(i*3.f); return point(u*r+up*(-3.75f+i*(1.25f/120)+dz),norm(u*(-1)+up*slope));};
       for(int j:{-1,1})quad(p(k,.09*j,3.93,j),p(k+1,.09*j,3.93,j),p(k+1,.57*j,4.49,j),p(k,.57*j,4.49,j),BRASS);
     }
   }
   // Small contrasting witness mark turns with the nut, not the stud.
   B.p=B.at({6.1,0,4.24});disk(INK,.86,0,.035,.018,48);disk(IVORY,.52,.035,.05,0,48);
   if(isolated)return;
   B={};lathe(STEEL,{{4.1,-7.5},{11,-7.5},{11.5,-7},{11.5,-5.2},{11.1,-4.8},{4.1,-4.8}});
   disk(BLACK,4.05,-7.5,6.5,.15);
   disk(THREAD,4.21,5.8,6.79,.28);
   lathe(STEEL,{{3.36,6.79},{3.4,6.81},{3.49,6.81},{3.52,6.79}});
   for(int k=0;k<400;k++){
     auto p=[](int i,float dz,float r,float slope){
       V u=unit(i*3.f); return Pt{u*r+up*(2.4f+i*(1.25f/120)+dz),norm(u+up*slope)};};
     for(int j:{-1,1})quad(p(k,.10*j,4.49,j),p(k+1,.10*j,4.49,j),p(k+1,.56*j,4.03,j),p(k,.56*j,4.03,j),STEEL);
   }
 }
 void posts(){
   for(int i:{-1,1}){
     B={{postX,postY*i,0}};
     disk(BLACK,8,-7.52,-5.84,.65);disk(STEEL,7.3,-6.1,-5.1,.36);
     disk(POST,6,-5.14,14.2,.52);
     for(float z:{-3.8f,9.4f,12.8f})disk(BLACK,6.015,z,z+.4,.03);
     disk(RED,6.012,9.96,12.51,.1);
     disk(RED,5.42,14.18,14.27,.07);
     disk(BLACK,3.96,14.26,14.38,.085);
     disk(STEEL,3.4,14.37,14.56,.17);
     disk(INK,1.85,14.54,14.58,0,6);
   }
 }
};
struct Camera{
 V center,eye,x,y; float k;
 Camera(V c,float width,float tilt,float a,int w):center(c),eye(up.xrot(tilt).zrot(a)),x(unit(a)),y(V{0,1}.xrot(tilt).zrot(a)),k(w/width){}
 V project(V p)const{V d=p-center;return {k*dot(x,d),-k*dot(y,d),dot(d,eye)};}
};
struct Pixel{float z=-1000;V n;int m=0;};
struct Surface{
 int w,h;Camera C;vector<Pixel> g;vector<V> col;
 Surface(int W,Camera c):w(W),h(w*9/16),C(c),g(w*h),col(w*h){}
 V P(V a){return C.project(a)+V{.5f*w,.5f*h};}
 void raster(Face f){
   V a=P(f.a.p),b=P(f.b.p),c=P(f.c.p),u=b-a,v=c-a;
   float d=area(u,v);if(fabsf(d)<.0001f)return;
   int x0=max(0,int(min({a.x,b.x,c.x}))),x1=min(w-1,int(max({a.x,b.x,c.x})));
   int y0=max(0,int(min({a.y,b.y,c.y}))),y1=min(h-1,int(max({a.y,b.y,c.y})));
   if(x1<x0||y1<y0)return;
   float sx=v.y/d,sy=-u.y/d;
   for(int y=y0;y<=y1;y++){
     float s0=-(y-a.y)*v.x/d,t0=(y-a.y)*u.x/d;
     for(int x=x0;x<=x1;x++){
       float s=s0+(x-a.x)*sx,t=t0+(x-a.x)*sy,r=1-s-t;
       if(s<-.00001f||t<-.00001f||r<-.00001f)continue;
       float z=a.z+s*u.z+t*v.z;
       Pixel &p=g[y*w+x];
       if(z>=p.z)p={z,f.a.n*r+f.b.n*s+f.c.n*t,f.m};
     }
   }
 }
 // A projected soft shadow on the cast bed from the actual geometry.
 void shade(const Model &M){
   constexpr int sw=480,sh=288; constexpr float dk=3.6;
   vector<float> mask(sw*sh),buf(sw*sh);
   auto Q=[](V p){return V{(p.x+.28f*(p.z-floorZ))*dk+165,(p.y-.32f*(p.z-floorZ))*dk+144};};
   for(auto &f:M.faces){
     V a=Q(f.a.p),b=Q(f.b.p),c=Q(f.c.p);
     float d=area(b-a,c-a);if(fabsf(d)<1e-5)continue;
     int x0=max(0,int(min({a.x,b.x,c.x}))),x1=min(sw-1,int(max({a.x,b.x,c.x})));
     int y0=max(0,int(min({a.y,b.y,c.y}))),y1=min(sh-1,int(max({a.y,b.y,c.y})));
     for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
       V v=V{float(x),float(y)}-a;float s=area(v,c-a)/d,t=area(b-a,v)/d;
       if(s>=0&&t>=0&&s+t<=1)mask[y*sw+x]=1;
     }
   }
   for(int r:{5,6,6}){
     for(int y=0;y<sh;y++){float s=0;for(int x=-r;x<sw;x++){
       s+=mask[y*sw+min(sw-1,x+r)];if(x>r)s-=mask[y*sw+x-r-1];if(x>=0)buf[y*sw+x]=s/(2*r+1);}}
     for(int x=0;x<sw;x++){float s=0;for(int y=-r;y<sh;y++){
       s+=buf[min(sh-1,y+r)*sw+x];if(y>r)s-=buf[(y-r-1)*sw+x];if(y>=0)mask[y*sw+x]=s/(2*r+1);}}
   }
   for(auto &f:M.faces)raster(f);
   const float dx=1/C.k;V eye=C.eye;
   #pragma omp parallel for schedule(static)
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
     int i=y*w+x;auto p=g[i];
     V pos=C.center+C.x*((x-.5f*w)*dx)+C.y*((.5f*h-y)*dx);
     unsigned hash=x*175761u+y*986703u;hash=(hash^(hash>>15))*0x56ef21au;
     float rough=(int(hash>>24)-128)*.023f;
     float fall=1.03f-.63f*(sq((x-.46f*w)/w)+sq((y-.42f*h)/w));
     V colour;
     if(!p.m){
       pos=pos+eye*((floorZ-pos.z)/eye.z);V a=Q(pos);
       int ix=int(a.x),iy=int(a.y);float shadow=0;
       if(ix>=0&&ix<sw-1&&iy>=0&&iy<sh-1){
         float *m=mask.data()+iy*sw+ix;float f=a.x-ix,t=a.y-iy;
         shadow=(m[0]*(1-f)+m[1]*f)*(1-t)+(m[sw]*(1-f)+m[sw+1]*f)*t;
       }
       float light=1.08f-.67f*shadow-.42f*sat((pos.x-pos.y+25)*.01f);
       auto grid=[&](float v){float d=fabsf(v-roundf(v*.1f)*10);return sat((dx+.028f-d)/dx);};
       colour=V{28,48,70}*(light+.043f*(grid(pos.x)+grid(pos.y))+rough*.014f)+V{3,4,7};
     }else{
       pos=pos+eye*p.z;V n=norm(p.n);
       float facing=dot(n,eye);V r=n*(2*facing)-eye;
       // Studio strip boxes reflected in satin metal. Approximate near-field
       // reflections vary across a flat part with world position.
       float u=.85f*r.x+.41f*r.y+.36f*r.z+(pos.x-.44f*pos.y)*.018f;
       float v=.46f*r.x-.86f*r.y+.15f*r.z+.015f*(pos.y+.5f*pos.x);
       auto box=[](float a){return 1.f/(1+sq(sq(a)));};
       float soft=box((u-.23f)*3.6f),top=box((v+.44f)*5.2f);
       float rim=box((u+.5f)*13)+box((u-.86f)*12)+box((v-.76f)*12);
       float lum=.36f+.18f*n.z+.18f*n.y-.14f*n.x+.36f*soft+.26f*top+.61f*rim+.15f*r.z;
       float ao=0;
       int b=max(1,int(C.k*.58f));
       if(x>2*b&&x<w-2*b&&y>2*b&&y<h-2*b){
         for(int off:{-w,1,w,-1,-w-1,w+1,-w+1,w-1}){
           ao+=sat((g[i+off*b].z-p.z-.18f)*.7f)+.52f*sat((g[i+off*b*2].z-p.z-.4f)*.4f);
         }
       }
       float k=1-.057f*ao;
       switch(p.m){
         case TOOL:colour=V{193,205,218}*lum+V{20,11,3}*soft;break;
         case BRASS:colour=V{256,169,49}*(.22f+.86f*lum)+V{24,51,108}*sat(2*(lum-.92f));break;
         case STEEL:colour=V{134,154,179}*lum;break;
         case THREAD:colour=V{110,131,150}*(lum*.8f+.05f*sinf(len(pos.xy())*17));break;
         case POST:colour=V{83,100,116}*(.34f+lum)+V{55,50,42}*rim;break;
         case AZURE:colour=V{0,184,211}*(lum*.42f+.57f);break;
         case AMBER:colour=V{250,137,12}*(lum*.42f+.57f);break;
         case BLACK:colour=V{34,45,59}*(lum+.14f);break;
         case RED:colour=V{249,75,35}*(lum*.48f+.55f);break;
         case INK:colour=ink;break;
         default:colour=white;break;
       }
       colour=colour*k+V{1,1,1}*rough;
     }
     col[i]=colour*fall;
   }
 }
 // Anti-aliased annotation strokes in camera space.
 void stroke(V a,V b,float wmm,V c,float alpha=1){
   a=P(a).xy();b=P(b).xy();V u=b-a;float d=1/(dot(u,u)+.00001f);
   float r=wmm*C.k*.5f;
   int x0=max(0,int(min(a.x,b.x)-r-1)),x1=min(w-1,int(max(a.x,b.x)+r+1));
   int y0=max(0,int(min(a.y,b.y)-r-1)),y1=min(h-1,int(max(a.y,b.y)+r+1));
   for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
     V p=V{float(x),float(y)}-a;float dist=len(p-u*sat(dot(p,u)*d));
     V &k=col[y*w+x];k=mix(k,c,sat(r+.5f-dist)*alpha);
   }
 }
 void line(V a,V b,float t,V c,float alpha=1){
   stroke(a,b,t*1.52f,ink,.65f*alpha);stroke(a,b,t,c,alpha);
 }
 void arc(V p,float r,float a,float b,float t,V c,float alpha=1){
   int count=max(1,int(fabsf(b-a)*.65f));
   for(int i=0;i<count;i++)stroke(p+unit(a+(b-a)*i/count)*r,p+unit(a+(b-a)*(i+1)/count)*r,t,c,alpha);
 }
 void label(V center,int value,float h,V colour,float alpha=1){
   stroke(center-C.x*(.58*h),center+C.x*(.58*h),1.52*h,ink,.94f*alpha);
   for(int pass:{0,1}){
     float weight=h*(pass?.126f:.22f);V c=pass?colour:ink;
     auto point=[&](float x,float y){return center+C.x*((x-.78f)*h)+C.y*((y-.5f)*h);};
     for(int k=0;k<2;k++){
       int digit=k?value%10:value/10;float x=k*.75f;
       auto L=[&](float a,float b,float u,float v){stroke(point(x+a,b),point(x+u,v),weight,c,alpha);};
       auto A=[&](float cx,float cy,float r,float a,float b){
         V p=unit(a);for(int j=1;j<=20;j++){V q=unit(a+(b-a)*j/20);L(cx+r*p.x,cy+r*p.y,cx+r*q.x,cy+r*q.y);p=q;}};
       if(digit==1){L(.075,.8,.32,1);L(.32,1,.32,0);L(.1,0,.55,0);}
       if(digit==5){L(.54,1,.095,1);L(.095,1,.07,.52);L(.07,.52,.27,.56);A(.27,.28,.28,90,-142);}
       if(digit==3){A(.24,.755,.245,145,-90);A(.24,.255,.255,90,-145);}
       if(digit==0){A(.27,.73,.27,0,180);A(.27,.27,.27,180,360);L(0,.27,0,.73);L(.54,.27,.54,.73);}
       if(digit==6){A(.27,.27,.27,0,360);L(0,.27,0,.69);A(.31,.69,.31,180,58);}
       if(k==1)A(.89,.9,.118,0,360);
     }
   }
 }
};
constexpr int duration[]={90,120,135,135,120,135,135,210};
vector<unsigned char> frame(int num,int w){
 int shot=1;
 while(shot<8&&num>=duration[shot-1])num-=duration[shot++-1];
 float t=float(num)/(duration[shot-1]-1);
 auto E=[&](float a,float b){return S(a,b,t);};
 float width=100,tilt=0,yaw=0,angle=0;
 V center{18,-3};
 Pose wrench{};
 Model M;
 bool solo=shot>=5&&shot<=7;
 if(shot==1||shot==8){
   bool first=shot==1;
   float move1=first?E(-.1,.18):E(.258,.426),flip=first?E(.36,.66):E(.534,.704);
   float out=first?E(.235,.42)-E(.635,.79):E(.422,.546)-E(.70,.818);
   float lift=first?E(.31,.466)-E(.56,.694):E(.46,.588)-E(.639,.756);
   float move2=first?E(.801,.983):E(.828,.98);
   wrench={{22.5f*out,0,10.6f*lift},-15+30*(move1-flip+move2),180*flip};
   angle=-30+30*(move1+move2);
   width=first?98-7*t:106-18*E(.71,1);
   tilt=first?19-8*t:25-16*E(.05,.65)+14*E(.76,1);
   yaw=first?2+4*t:9-8*E(0,.72)+2*E(.74,1);
   center={19-3*move2,-1.6f-1.6f*move2,2+5*lift};
 }else if(shot==2){
   angle=-30+30*E(.365,.827);wrench.yaw=angle+15;
   width=128-5*t;tilt=18*(1-E(0,.44));center={27,-4,3};
 }else if(shot==3){
   float lift=E(0,.23),back=E(.19,.436),down=E(.44,.562);
   width=99-44*E(.15,.705)-4*t;tilt=25-25*E(.29,.71);
   center={16-15*E(.15,.705),-2,7};wrench={{0,0,11.9f*lift-4.93f*down},15-30*back,0};
 }else if(shot==4){
   width=44-1*E(.21,.74);tilt=27*(1-E(0,.37));center={0,-1.5,1};
 }else{
   width=82-6*E(0,1);center={10,-3.2,4};
   if(shot==5){tilt=36*(1-E(0,.47));yaw=-9*(1-E(0,.47));}
   float roll=shot==5?0:shot==6?E(.195,.55):1;
   if(shot==6)tilt=18*(E(.073,.27)-E(.38,.64));
   wrench={{0,0,4+8*4*roll*(1-roll)},0,180*roll};
   center.z=wrench.p.z;
 }
 if(!solo)M.nut(angle,shot==4);
 if(shot!=4)M.wrench(wrench);
 if(!solo&&shot!=4)M.posts();
 Surface s(w,Camera(center,width,tilt,yaw,w));s.shade(M);
 auto pulse=[&](V p,float r,float u,V c){
   if(u<0||u>1)return;
   s.arc(p,r*(.8f+.72f*u),0,360,width*.0052f,c,1-sq(u));
 };
 if(shot==1||shot==8){
   float z=shot==1?.17:.412;
   pulse(V{postX,postY,14.4f},6.5f,(t-z)*8,orange);
   if(shot==8){
     for(float d:{-1.f,1.f})pulse({postX,postY*d,14.4},6.5,(t-.035f-.06f*d)*6,orange);
     if(t>.79)for(float d:{-1.f,1.f}){
       auto axis=unit(angle),n=unit(angle+90);
       s.line(axis*(-4.4)+n*(7.5*d)+up*2.8,axis*4.4+n*(7.5*d)+up*2.8,.63,green,E(.792,.827)*(1-E(.934,1)));
     }
   }
 }else if(shot==2){
   for(int j:{-1,1})pulse({postX,postY*j,14.4},6,(t-.135f-.078f*j)*4.3,orange);
   V p=up*3;
   for(int j:{-1,1}){
     V u=unit(j*15);
     for(int i=0;i<19;i++)s.line(p+u*(10+3.2*i),p+u*(11.8+3.2*i),.36,white,E(.267,.446));
   }
   float a=wrench.yaw;
   if(a>-14.9)s.arc(p,64,-15,a,.81,cyan);
   s.label({76,0,3},30,5.85,cyan,E(.686,.831));
 }else if(shot==3){
   for(float j:{-1.f,1.f}){
     V p=V{4.330127f,-7.5f}*j+up*4.24;
     pulse(p,1.48,(t-.548f)*4.4,red);
     pulse(p,1.48,(t-.766f)*4.4,red);
     s.arc(p,1.26,0,360,.32,red,E(.55,.59));
     V a=unit(-30)*5.8f,b=unit(-120)*7.51f*j+up*4.24;
     s.line(b-a,b+a,.235,red,E(.58,.685));
   }
 }else if(shot==4){
   float k=E(.225,.624),a=60*k;
   for(int j:{-1,1}){
     auto face=[&](float t,V c,float alpha){
       V e=unit(t)*4.24f,u=unit(t+90)*7.5f*j+up*3.48f;
       s.line(u-e,u+e,.62,c,alpha);
     };
     face(0,cyan,E(0,.12));
     face(60,green,E(.53,.68));
     V p=up*3.48f;
     s.line(p+unit(0)*(j*1),p+unit(0)*(j*14.5),.13,cyan,E(.11,.25));
     s.line(p+unit(a)*float(j),p+unit(a)*(j*11.8),.15,orange,E(.23,.31));
   }
   s.arc(up*3.48,10.15,0,a,.32,orange,E(.22,.39));
   s.label({13,6.15,3.48},60,2.3,orange,E(.385,.52));
   for(int j:{-1,1}){
     V b=unit(150)*(7.5f*j)+up*3.48f;
     pulse(b,1.6,(t-.625f)*3,green);
   }
 }else{
   V p=wrench.p+up*3;
   float ax=shot==5?E(.27,.435):1;
   for(int i=-8;i<15;i++)s.line(p+V{3.2f*i},p+V{3.2f*i+1.82f},.24,white,ax);
   auto measure=[&](int sign,V c,float alpha,float labels){
     V u=unit(sign*15);
     s.line(p-u*25,p+u*31,.29,c,alpha);
     for(float j:{1.f,-1.f}){
       V v=unit(sign*15+90)*7.51f*j;
       if(shot!=7)s.line(p-u*10+v,p+u*6+v,.34,c,alpha);
     }
     s.arc(p,23,0,sign*15,.43,c,alpha);
     s.label(p+V{35,8.f*sign},15,3.62,c,labels);
   };
   if(shot==5)measure(-1,cyan,E(.365,.609),E(.608,.755));
   if(shot==6){
     measure(-1,cyan,1-E(.116,.221),1-E(.116,.221));
     measure(1,orange,E(.52,.721),E(.72,.85));
   }
   if(shot==7){
     float e=E(.45,.69);
     measure(-1,cyan,E(0,.19),E(.02,.19)*(1-e));
     measure(1,orange,1,1-e);
     s.arc(p,28,-15,-15+30*E(.49,.834),.57,green,e);
     s.label(p+V{35,0},30,4.39,green,E(.627,.794));
   }
 }
 vector<unsigned char> pix(3*s.col.size());unsigned char *dst=pix.data();
 for(auto p:s.col)for(float v:{p.x,p.y,p.z})*dst++=max(0.f,min(255.f,v));
 return pix;
}
int main(int argc,char **argv){
 int width=argc>1?atoi(argv[1]):1920,start=argc>2?atoi(argv[2]):0,end=argc>3?atoi(argv[3]):1080,step=argc>4?atoi(argv[4]):1;
 int batch=min(7,omp_get_max_threads());
 for(int b=start;b<end;b+=batch*step){
   vector<vector<unsigned char>> out(batch);
   #pragma omp parallel for num_threads(batch)
   for(int j=0;j<batch;j++)if(b+j*step<end)out[j]=frame(b+j*step,width);
   for(auto &x:out)if(!x.empty())fwrite(x.data(),1,x.size(),stdout);
   if((b-start)%(batch*step*6)==0)fprintf(stderr,"rendered frame %d of %d\n",b,end);
 }
}
