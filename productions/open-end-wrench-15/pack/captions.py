from pathlib import Path
import re
times=[0,1.18,3,4.5,7,8.97,11.5,13.65,16,17.54,20,22.14,24.5,26.86,29,31.22,34.20,36]
subs=['扳手顶住了？','翻个面，接着拧','看这两根柱子','扳手在中间只能摆 30°','拿下来，原样退回去','开口刚好撞上螺母的尖角','六角螺母每隔 60°','才换到下一对平行的面','再看这把扳手','开口跟手柄偏了 15°','把手柄对齐，翻个面','开口就偏到了另一边','这边 15°，那边 15°','正好补上差的 30°','所以下次碰上这种窄缝','拧一下，抽出来，翻个面','看，第二下又拧上了']
def ts(t):return '00:00:%02d,%03d'%(int(t),round(t*1000)%1000)
def ass(t):return ts(t)[1:-1].replace(',','.')
text="""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Sub,Noto Sans CJK SC,96,&H00FFFFFF,&H00FFFFFF,&H0015110D,&H70201812,-1,0,0,0,100,100,2,0,1,3,2,2,40,40,68,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
srt=''
for i,line in enumerate(subs):
    a,b=times[i:i+2]
    srt+=f'{i+1}\n{ts(a)} --> {ts(b)}\n{line}\n\n'
    line=re.sub(r'(\d+°)',lambda m:r'{\c&H65D8FF&}'+m[0]+r'{\c&HFFFFFF&}',line)
    text+=f'Dialogue: 0,{ass(a)},{ass(b)},Sub,,0,0,0,,{line}\n'
Path('sub.ass').write_text(text)
Path('wrench.srt').write_text(srt.rstrip()+'\n')
