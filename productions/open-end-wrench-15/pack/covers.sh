#!/usr/bin/env bash
set -euo pipefail
img=${1:-hero.png}
font=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc
mkdir -p covers
magick "$img" -resize 1920x1080^ -gravity center -extent 1920x1080 \
    \( -size 1920x470 gradient:'#0e1b2b00-#081424ff' \) -gravity south -compose over -composite \
    -gravity northwest -font "$font" -fill '#ffc545' -pointsize 104 -annotate +94+785 '开口扳手' \
    -fill white -annotate +94+900 '为什么偏了 15°？' -quality 95 covers/横版.jpg
for h in 1440 1920; do
    magick -size 1080x${h} gradient:'#12273e-#081221' \
    \( "$img" -resize x${h} -gravity west -crop 1080x${h}+$((h*53/100-540))+0 +repage \) -compose over -composite \
    \( -size 1080x620 gradient:'#0b192c00-#071320ff' \) -gravity south -compose over -composite \
    -gravity northwest -font "$font" -pointsize 106 -fill '#ffc545' -annotate +70+$((h-400)) '开口扳手' \
    -fill white -annotate +68+$((h-266)) '为什么偏了 15°？' -quality 95 covers/竖版-${h}.jpg
done
