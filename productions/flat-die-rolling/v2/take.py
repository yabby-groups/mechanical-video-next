from pathlib import Path
from mechanical_video_next.voice_engines import ENGINE,Synthesizer,load_profile
from mechanical_video_next.channel_narration import RECOVERY_TAKE,spoken
p=Path('productions/flat-die-rolling/v2')
w=Path('work/flat-die-rolling/v2')
lines=p.joinpath('narration.txt').read_text().strip().splitlines()
profile=load_profile()
c=profile['channel_narration']
with Synthesizer(diagnostics=w/'voice-diagnostics') as synth:
    for i in (2,6,8,11,):
        request=dict(segment_id=f'line-{i:02}',text=spoken(lines[i-1],c['pronunciations']),channel_instruction=c['instruction'],take=RECOVERY_TAKE)
        wav,cache=synth.synthesize(request,profile,ENGINE)
        print(i,wav)
