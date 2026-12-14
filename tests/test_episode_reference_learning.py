import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mechanical_video_next import episode, joint_timeline, viral
from tests.test_viral import ScreeningTests


class EpisodeReferenceLearningTests(ScreeningTests):
    def test_episode_maps_observed_method_to_exact_media_and_preview(self):
        candidate = self.candidate()
        candidate.update(observations=['The base stays visible during the reveal.'],
                         transfer_rationale='Retain context in the original reveal.',
                         techniques=[dict(id='base', source_range=[4, 8], visual_method='Hold base',
                                          use_condition='A reveal', viewer_effect='Locate base',
                                          implementation='Keep base visible')])
        analysis = self.data([candidate]) | {'selected_ids': ['1']}
        principle = dict(reference_id='1', technique_id='base', principle='Keep context',
                         production_requirement='Retain base', expected_observable_effect='Base is visible')
        treatment = dict(scenes=[dict(id='scene')],
                         reference_principles=[dict(principle, scene_ids=['scene'])])
        root = Path(self.tmp.name)
        for name, value in [('analysis.json', analysis), ('treatment.json', treatment)]:
            (root / name).write_text(json.dumps(value))
        cuts = [dict(id='intro', scene_id='scene', start_frame=0, end_frame=30),
                dict(id='reveal', scene_id='scene', start_frame=30, end_frame=60)]
        document = dict(plan=dict(shots=cuts), reference_learning=dict(
            analysis=joint_timeline.binding(root / 'analysis.json'),
            treatment=joint_timeline.binding(root / 'treatment.json'),
            reference_principles=[dict(principle, shot_ids=['reveal'])]))
        mapping = episode.reference_learning(root, document)
        media = root / 'film.mp4'
        media.write_bytes(b'fixture media; not perceptual evidence')
        report = episode.reference_review_template(mapping, media)
        self.assertEqual(report['reference_effects'][0]['status'], 'UNKNOWN')
        self.assertEqual(report['reference_effects'][0]['time_range'], [1, 2])
        self.assertEqual(episode.reference_review_template(mapping, media, shot_limit=1)['reference_effects'], [])
        media.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'exact-media'):
            viral.validate_reference_effects(mapping, report, joint_timeline.binding(media)['sha256'])
        (root / 'analysis.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'missing or changed'):
            episode.reference_learning(root, document)

    def test_produce_writes_media_bound_review_and_preserves_it(self):
        root = Path(self.tmp.name)
        (root / 'edit.json').write_text(json.dumps({'output': 'film.mp4', 'timeline': 'timeline.json',
                                                   'shots': [{'id': 's'}]}))
        document = {'plan': {'shots': [{'id': 's', 'start_frame': 0, 'end_frame': 30}]}}
        mapping = {'shots': [{'shot_id': 's', 'time_range': [0, 1]}],
                   'reference_principles': [{'reference_id': 'r', 'technique_id': 't', 'shot_ids': ['s']}]}
        film = root / 'film.mp4'
        film.write_bytes(b'fixture output')
        measured = {'speech': []}
        with patch.object(episode, 'load_joint_edit', return_value=(document, [{'id': 's'}])), \
             patch.object(episode, 'reference_learning', return_value=mapping) as learning, \
             patch.object(episode, 'select_visual_pipeline', return_value=1), \
             patch.object(episode, 'measure_joint_narration', return_value=measured), \
             patch.object(episode.episode_evidence, 'load', return_value={}), \
             patch.object(episode.episode_evidence, 'coverage', return_value=({}, None)), \
             patch.object(episode, 'picture_sources', return_value=[]), \
             patch.object(episode, 'assemble', return_value=film):
            episode.produce(root, work_dir=root, allow_short=True)
            learning.assert_called_once()
            report_path = next(root.glob('film.reference-effects-*.json'))
            report = json.loads(report_path.read_text())
            self.assertEqual(report['reference_effects'][0]['status'], 'UNKNOWN')
            report['reference_effects'][0]['observation'] = 'Human observation retained'
            report_path.write_text(json.dumps(report))
            episode.produce(root, work_dir=root, allow_short=True)
            self.assertEqual(json.loads(report_path.read_text())['reference_effects'][0]['observation'],
                             'Human observation retained')
