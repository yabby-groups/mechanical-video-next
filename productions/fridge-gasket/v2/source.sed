s/frame(int num,int w)/shot(float t,int w)/
s/float t=num\/30.f;//
s/#include "writer.h"/#include "edit.h"/
s/shot(float t,int w)/shot(float t,int w,bool pair=false)/
 / Model m;$/i\
 if(pair){width=600;cx=114;yaw=48;aim=0;}
 / Model m;$/i\
 if(t<0){cut=false;card=true;py=924;cx=-72;aim=22;move=0;dx=6;yaw=34;tilt=82;width=1200;error=0;k=1;}
