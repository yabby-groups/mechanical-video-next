"""Bind the episode's existing mechanical evidence to the current edit."""
import json
from pathlib import Path

from build_edit import SHOTS
from measure import lines
from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
ASME = 'https://www.asme.org/about-asme/engineering-history/landmarks/273-westinghouse-automatic-air-brake'
FRA = 'https://www.govinfo.gov/content/pkg/FR-2008-10-16/html/E8-22549.htm'
TSB = 'https://www.tsb.gc.ca/eng/rapports-reports/rail/2019/r19c0015/r19c0015.html'
CLAIMS = {
    'train': (FRA, '气压变化沿长管传播需要时间，前后制动时差会造成车钩由拉向压的纵向冲动。', '检查相邻车间距、各车制动指示、排气和命令的示意状态；距离和时差不是实测值。'),
    'direct': (ASME, '早期直通式制动由机车送气使车厢刹车。软管分离后，后部车辆失去这一路供气。', '检查车厢相对位移、闸瓦运动、连接及送气状态。'),
    'valve': (TSB, '典型货车的控制阀根据列车管与辅助储气筒的压差换位。', '核对功能示意压力条与活塞、阀位；压力条不代表真实压强。'),
    'gear': (TSB, '施加制动时，储气进入制动缸，通过活塞和杠杆把闸瓦压向车轮。', '核对活塞杆和杠杆的铰接、固定支点与闸瓦接近轮面。'),
}
CHANNELS = {
 'train': ['first_gap','second_gap','front_shoe','rear_shoe','front_brake','rear_brake','vent_count','charging_count','command_visible','command_relative'],
 'direct': ['gap','shoe_relative','hose_connected','air_visible'],
 'valve': ['pipe','tank','cylinder','rod','slide'],
 'gear': ['piston','shoe_gap','rod_length','link_length'],
}
# Each list describes ordered states that must occur in the evaluated shot.
STATES = {
 0: ('train', [{'second_gap': [-.01,.01], 'rear_brake':[0,0]}, {'vent_count':[10,10]},
               {'second_gap':[1.4,1.5], 'front_brake':[1,1], 'rear_brake':[1,1]}]),
 1: ('train', [{'second_gap':[1.4,1.5], 'vent_count':[10,10]}, {'vent_count':[0,0]}]),
 2: ('direct', [{'shoe_relative':[-1.725,-1.715], 'air_visible':[1,1]}, {'gap':[1.25,1.31], 'shoe_relative':[-1.785,-1.775], 'hose_connected':[0,0], 'air_visible':[0,0]}]),
 3: ('train', [{'charging_count':[1,100]}]),
 4: ('valve', [{'pipe':[1.79,1.82], 'cylinder':[.007,.02]}, {'pipe':[.92,.95], 'cylinder':[1.29,1.33]}]),
 5: ('gear', [{'shoe_gap':[.20,.24]}, {'shoe_gap':[-.001,.005]}]),
 6: ('train', [{'second_gap':[-.01,.01]}, {'second_gap':[2.7,2.8], 'rear_brake':[1,1]}]),
 7: ('train', [{'front_brake':[1,1], 'rear_brake':[0,0]}, {'front_brake':[1,1], 'rear_brake':[1,1]}]),
 8: ('train', [{'first_gap':[-.01,.01]}, {'first_gap':[-.201,-.19]}]),
 9: ('train', [{'vent_count':[5,20], 'front_brake':[1,1], 'rear_brake':[0,0]}, {'rear_brake':[1,1]}]),
 10: ('valve', [{'pipe':[.92,.95], 'cylinder':[1.31,1.35]}, {'pipe':[1.79,1.82], 'cylinder':[.007,.02], 'tank':[1.64,1.72]}]),
 11: ('train', [{'command_visible':[1,1]}, {'front_brake':[1,1], 'rear_brake':[1,1]}]),
 12: ('valve', [{'pipe':[1.77,1.80], 'cylinder':[1.40,1.45], 'tank':[1.26,1.29]}, {'pipe':[1.77,1.80], 'cylinder':[1.40,1.45], 'tank':[1.73,1.76]}]),
 13: ('train', [{'command_visible':[1,1]}, {'front_brake':[1,1], 'rear_brake':[1,1], 'charging_count':[1,200]}]),
}


def main():
    edit = json.loads((HERE/'edit.json').read_text())
    narration = lines()
    notes = (HERE/'research.md').read_text()
    claims = {}
    for key, (source, quote, expectation) in CLAIMS.items():
        if quote not in notes:
            raise ValueError(f'Missing research anchor: {key}')
        claims[key] = dict(source=source, quote=quote, expectation=expectation)
    shots = {}
    for index, (cut, (_, first, last, _)) in enumerate(zip(edit['shots'], SHOTS, strict=True)):
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), index,
                                   '\n'.join(narration[first-1:last]))
        name, events = STATES[index]
        shots[signature] = dict(kind='core', relations={name: dict(
            channels=CHANNELS[name], events=[dict(ranges=event) for event in events])})
    writejson(HERE/'mechanics-plan.json', dict(evidence=dict(path='research.md', sha256=filehash(HERE/'research.md')),
              claims=claims, shots=shots, verifier_sha256=filehash(HERE/'mechanics_review.py')))
    print(f'Bound {len(shots)} shots to current research, scene and narration')


if __name__ == '__main__':
    main()
