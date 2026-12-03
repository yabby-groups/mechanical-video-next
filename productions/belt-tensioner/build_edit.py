"""Build the core proof segment using the official episode entry point."""
from pathlib import Path

from mechanical_video_next.episode_evidence import shot_signature
from scripts.common import filehash, writejson

HERE = Path(__file__).resolve().parent
SOURCE = ('https://www.gates.com/us/en/products/automotive-on-highway/belt-drive-components/'
          'belt-drive-pulleys-and-tensioners/drivealign-automatic-belt-tensioners/p/7808-000000-000000.html')


def bind(name):
    return dict(path=name, sha256=filehash(HERE / name))


def build():
    end = 360
    lines = (
        ('pivot', 0, 160, '看这个固定支点。松开皮带时，带轮跟着摆臂让开。',
         '固定轴和摆臂端', '保持固定轴的位置，跟随带轮中心移开。'),
        ('return', 191, 354, '手一松，弹簧把它压回来，顶在皮带背面。',
         '光面带轮和皮带背面', '压回时跟到接触位置，保留转轴参照。'),
    )
    research = bind('research.md')
    edit = dict(title='皮带张紧轮怎么让开', output='皮带张紧轮怎么让开-核心片段.mp4',
                composition='ffmpeg', timeline='timeline.json',
                bgm='assets/audio/bgm/君哥拆机器-V7.wav', preview_step=5,
                shots=[dict(id='arm', scene_shot=0, frames=end, mechanics={'evidence': research['path']},
                            labels=[[.2, 3.9, '附件皮带张紧器 · 静态台架示意']],
                            scene_inputs=['../quarter-turn-faucet/scene.py', '../../blender/product_visuals.py',
                                          '../../blender/observation_path.py'])])
    cut = edit['shots'][0]
    plan = dict(frame_count=end, shots=[dict(id='arm', start_frame=0, end_frame=end, source_start_frame=0,
                                          action_views={'arm': 0})],
                actions=[dict(id='arm', start_frame=0, end_frame=end, source_start_frame=0,
                              source=bind('scene.py'), start_state='带轮贴住带背',
                              end_state='摆臂回到工作位置', curve='让开和回位，平滑定性',
                              constraints='不模拟实际车辆上的冲击和阻尼')],
                narration=[dict(id=name, start_frame=a, deadline_frame=b, text=text, knowledge_ids=[name])
                           for name, a, b, text, _, _ in lines])
    creative = dict(phenomenon='张紧轮能沿圆弧让开', question='为什么有一个皮带轮可以整体移动？',
                    decision='固定支点和移动轮同框，放松时进入带背接触。',
                    research=research, treatment=bind('treatment.md'),
                    operations=dict(observations=[], uncertainty='这是跨题验证片段，具体作品反馈 UNKNOWN。',
                                    hypothesis='固定参照有助区分轴转动与整个轴心的移动。',
                                    verification='在实际片段上观察带轮与固定支点的运动关系。', shot_ids=['arm']),
                    discoveries=[dict(id=name, discovery=text, relevance='解释中心可移动的原因。',
                                      limitations='发动机停机的台架示意，几何和皮带路由为定性。',
                                      evidence=[dict(research, source=SOURCE, position='DriveAlign 产品系列及台架关系')])
                                 for name, _, _, text, _, _ in lines])
    pacing = dict(arm=dict(watch_task='注视固定支点及运动轴心', camera_reason='全景提供所在位置，连续运镜追到接触。',
                          exit_condition='带轮贴回皮带背面',
                          mechanical_event='摆臂带轮的圆弧移动',
                          increments=[dict(id=name, discovery=text, evidence='research.md', knowledge_id=name,
                                           frames=[a,b], speech_id=name, visual=dict(target=target, action=action,
                                           payoff=text, action_id='arm'))
                                      for name, a,b,text,target,action in lines], events=[], observation=[]))
    key = shot_signature(HERE, dict(cut, source_start_frame=0), 0, '\n'.join(line[3] for line in lines))
    review = dict(evidence=research, verifier_sha256=filehash(HERE / 'mechanics_review.py'),
                  claims={'pivot': dict(source=SOURCE, quote='张紧轮安装在摆臂上，摆臂绕固定支点移动',
                                        expectation='转轴固定，带轮中心走圆弧，回程贴住带背。')},
                  shots={key: dict(kind='core', relations={'pivot': dict(
                      channels=['gap', 'height'], source_events=[
                          dict(ranges={'gap': [-.018,.028]}, hold_frames=2),
                          dict(ranges={'gap': [.035,.33]}, hold_frames=2),
                          dict(ranges={'gap': [-.018,.028]}, hold_frames=2)])})})
    for name, obj in [('edit.json', edit), ('timeline.json', dict(plan=plan, creative=creative, pacing=pacing)),
                      ('mechanics-plan.json', review)]:
        writejson(HERE / name, obj)


if __name__ == '__main__':
    build()
