"""Build the audience-review edit with the original motion and recorded speech."""
import json
from pathlib import Path

from mechanical_video_next.episode import load_joint_edit
from mechanical_video_next.episode_evidence import coverage, shot_signature
from mechanical_video_next.voice_direction import validate
from mechanical_video_next.voice_engines import load_profile
from scripts.common import writejson

HERE = Path(__file__).resolve().parent
NEW_SCENES = {'use', 'drive', 'compare'}
RECAP = 'part-4-1'


def read(name):
    return json.loads((HERE / name).read_text())


def shot_script(plan, shot):
    return '\n'.join(row['text'] for row in plan['narration']
                     if shot['start_frame'] <= row['start_frame'] < shot['end_frame'])


def build():
    edit, document = read('edit.json'), read('timeline.json')
    voice, mechanics = read('voice_direction.json'), read('mechanics-plan.json')
    shots = document['plan']['shots']
    narration = document['plan']['narration']
    original_signatures = [
        shot_signature(HERE, dict(cut, source_start_frame=0), index, shot_script(document['plan'], slot))
        for index, (cut, slot) in enumerate(zip(edit['shots'], shots, strict=True))
    ]

    for cut in edit['shots']:
        if cut['id'] in NEW_SCENES:
            cut['scene'] = 'revision_scene.py'
            cut['scene_inputs'].append('scene.py')

    use, drive, compare, _, stow, support = edit['shots']
    use['labels'] = [[.17, .93, '剪式千斤顶'], [.93, 5.78, '刚离地，为什么最难摇？']]
    drive['labels'] = [[1.76, 4.04, '右侧 · 止推端'], [4.04, 6.20, '左侧 · 螺母端']]
    compare['labels'] = [[.2, 10.67, '各转一圈　·　蓝线为横移量（放大）　·　黄线为抬升量']]

    recap = next(row for row in narration if row['id'] == RECAP)
    old_end = shots[-2]['end_frame']
    new_end = recap['start_frame'] + 1
    removed = old_end - new_end
    for cut, count in ((stow, stow['frames'] - removed), (support, support['frames'] - 12)):
        cut['source_frames'], cut['frames'] = cut['frames'], count
        cut['labels'][0][1] = count / 30 - .13
    shots[-2]['end_frame'] = new_end
    shots[-1]['start_frame'] = new_end
    shots[-1]['end_frame'] = new_end + support['frames']
    document['plan']['frame_count'] = shots[-1]['end_frame']
    document['plan']['actions'][-1]['end_frame'] = new_end

    for row in narration:
        if row['start_frame'] >= old_end:
            row['start_frame'] -= removed
            row['deadline_frame'] -= removed
    narration.remove(recap)
    voice['segments'] = [row for row in voice['segments'] if row['segment_id'] != RECAP]
    stow_note = document['pacing']['stow']
    stow_note['exit_condition'] = '等到可见收拢后的净空与进车底说明结束。'
    stow_note['increments'][0]['frames'][1] = new_end - 4
    support_note = document['pacing']['support']
    support_note['increments'][0]['frames'] = [new_end + 7, shots[-1]['end_frame'] - 4]
    document['creative']['decision'] += (
        '离地时给出问题，近景按解说依次点亮止推端和螺母端。'
        '并排示意按同一倍率显示两端间距缩短量，保留托头真实的对比幅度。'
        '收拢结果和支架的承重用途直接相接。'
    )

    edit.update(output='剪式千斤顶为什么刚顶起来最费劲-优化版.mp4',
                timeline='revision-timeline.json', voice_direction='revision-voice.json')
    for index, (cut, slot, before) in enumerate(zip(edit['shots'], shots, original_signatures, strict=True)):
        signature = shot_signature(HERE, dict(cut, source_start_frame=0), index,
                                   shot_script(document['plan'], slot))
        mechanics['shots'][signature] = mechanics['shots'][before]

    validate(voice, document['plan'], load_profile(), source_root=HERE)
    writejson(HERE / edit['timeline'], document)
    _, cuts = load_joint_edit(HERE, edit)
    for index, (cut, slot) in enumerate(zip(cuts, shots, strict=True)):
        _, reason = coverage(HERE, mechanics, cut, index, shot_script(document['plan'], slot))
        if reason:
            raise ValueError(f"{slot['id']}: {reason}")
    writejson(HERE / edit['voice_direction'], voice)
    writejson(HERE / 'revision-edit.json', edit)
    writejson(HERE / 'mechanics-plan.json', mechanics)
    (HERE / 'revision-narration.txt').write_text('\n\n'.join(
        shot_script(document['plan'], shot) for shot in shots) + '\n')


if __name__ == '__main__':
    build()
