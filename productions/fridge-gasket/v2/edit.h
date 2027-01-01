#include <cstring>
// Keep both pulls on screen. Match the left/right order in the following sections.
#include "cuts.h"
vector<unsigned char> frame(int num,int w){
 const float t=num/30.f;
 if(num==1801)return shot(-1.f,w);
 for (auto &c:cuts) if(t<c[1]){
   float u=max(0.f,min(.999999f,(t-c[0])/(c[1]-c[0])));
   if(c[2]<0){
     auto hi=shot(.01f+3.56f*S(.02,.54,u),w,true);
     auto lo=shot(3.62f+2.38f*S(.47,.98,u),w,true);
     for(int y=0;y<w*9/16;y++){
       auto row=hi.data()+3*y*w;
       memmove(row,row+3*(w/4),3*w/2);
       memcpy(row+3*w/2,lo.data()+3*(y*w+w/4),3*w/2);
       memset(row+3*(w/2-2),22,12);
     }
     return hi;
   }
   auto pix=shot(c[2]+(c[3]-c[2])*u,w);
   if(c[2]>=38.30f && c[2]<49.84f){
     for(int y=0;y<w*9/16;y++){
       auto left=pix.begin()+3*y*w;
       swap_ranges(left,left+3*w/2,left+3*w/2);
       fill(left+3*(w/2-2),left+3*(w/2+2),22);
     }
   }
   return pix;
 }
 return shot(80.80f,w);
}
#include "writer.h"
