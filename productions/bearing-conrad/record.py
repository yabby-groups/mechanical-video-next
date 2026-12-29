from pathlib import Path
import json
from mechanical_video_next.directed_narration import measure_production
p=Path('productions/bearing-conrad').resolve()
w=Path('work/bearing-conrad').resolve()
lines=p.joinpath('narration.txt').read_text().strip().splitlines()
plan=dict(shots=[],actions=[],narration=[])
cursor=0
for i,(k,t) in enumerate(zip(['fit','offset','spread','race','cage'],lines)):
    stop=cursor+len(t)*11+24
    plan['narration'].append(dict(id=f'line-{i+1:02}',text=t,knowledge_ids=[k],start_frame=cursor,deadline_frame=stop))
    plan['shots'].append(dict(id=k,start_frame=cursor,end_frame=stop,source_start_frame=0))
    cursor=stop
plan['frame_count']=cursor
r=measure_production(plan,w/'recorded.wav',source_root=p)
(w/'recorded.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
