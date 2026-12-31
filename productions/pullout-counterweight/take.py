import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from pathlib import Path
from mechanical_video_next.voice_engines import ENGINE,Synthesizer,load_profile
from mechanical_video_next.channel_narration import RECOVERY_TAKE,spoken
p=Path('productions/pullout-counterweight')
w=Path('work/pullout-counterweight')
lines=p.joinpath('narration.txt').read_text().strip().splitlines()
profile=load_profile()
c=profile['channel_narration']
with Synthesizer(diagnostics=w/'voice-diagnostics') as synth:
    for i in (1,4):
        request=dict(segment_id=f'line-{i:02}',text=spoken(lines[i-1],c['pronunciations']),channel_instruction=c['instruction'],take=RECOVERY_TAKE)
        wav,cache=synth.synthesize(request,profile,ENGINE)
        with (w/"take.log").open("a") as out: print(i,wav,file=out)
        print(i,"recorded",flush=True)
