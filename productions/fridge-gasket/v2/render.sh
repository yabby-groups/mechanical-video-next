set -euo pipefail
cd "$(dirname "$0")"
w=../../../work/fridge-gasket/v2
src=../../open-end-wrench-15/visual/spanner.cpp
mkdir -p "$w"
sed '/^constexpr int duration/,$d' "$src" | sed 's/-7.5;$/-1.0;/;s/28,48,70/22,46,54/; /case BRASS:/c\
         case BRASS:case POST:{float h=pos.z+.44f*sinf(pos.x*.18f+pos.y*.09f)+.19f*sinf(pos.x*.4f+pos.y*.15f+pos.z);float grain=.044f*sinf(h*6+1.3f*sinf(h*1.3f))+.018f*sinf(h*22+pos.x*.57f)+.038f*sinf(pos.y*4+pos.x*.22f+pos.z);colour=(p.m==BRASS?V{185,141,98}:V{174,212,208})*(.79f+.17f*n.z-.07f*n.x+.085f*soft+grain);break;}
/case TOOL:colour/c\
         case TOOL:colour=V{190,203,211}*(.53f+.25f*lum+.105f*n.z+.007f*sinf(pos.z*2.7f)) + V{23,22,21}*soft;break;
/case STEEL:colour/c\
         case STEEL:colour=V{104,132,155}*(.59f+.37f*lum);break;
/case AMBER:colour/c\
         case AMBER:colour=V{255,184,49}*(.98f+.052f*n.z-.03f*n.x);break;
/case POST:colour/d; s/0,184,211/15,198,173/;s/249,75,35/199,70,22/' > "$w/studio.h"
sed -n '/^int main/,$p' "$src" > "$w/writer.h"
sed -f source.sed ../scene.cpp > "$w/scene.cpp"
g++-15 -std=c++17 -O3 -ffast-math -fopenmp -I"$w" -I. -I.. "$w/scene.cpp" -o "$w/scene"
export OMP_NUM_THREADS=5
"$w/scene" "$1" "$2" "$3" | ffmpeg -nostdin -loglevel error -y -f rawvideo -s "$1x$(($1*9/16))" -pix_fmt rgb24 -r 30 -i - -vf format=yuv420p -c:v libx264 -threads 3 -crf 13 -preset veryfast "$w/$4.mp4"
