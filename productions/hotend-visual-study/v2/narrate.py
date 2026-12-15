import shutil
from pathlib import Path
from mechanical_video_next.voice_engines import Synthesizer, load_profile
from mechanical_video_next.voice_direction import DELIVERY
out=Path('work/hotend-visual-study/v2-audio'); out.mkdir(parents=True,exist_ok=True)
lines=['送料轮夹住丝材，把它推向喷嘴。','丝材在热端逐渐软化，熔融后被挤出，铺成细线。','可如果热量往上跑，丝材提前软化，就可能卡住。','热断减缓传热，散热片和风扇带走热量，让上游保持足够冷。']
with Synthesizer() as service:
    for i,line in enumerate(lines):
        row=dict(segment_id=f'hotend-v2-{i}',text=line,emphasis_words=[],speaking_rate=1.0,emotion_intensity=.3,emotion='explanatory',delivery_style=DELIVERY['explanatory'])
        path,receipt=service.synthesize(row,load_profile(),'cosyvoice3')
        shutil.copyfile(path,out/f'voice-{i}.wav')
        print(i,path,flush=True)
