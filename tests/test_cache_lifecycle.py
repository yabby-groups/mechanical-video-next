"""Isolated safety tests; real FFmpeg, no Blender/CAD render or production mutations."""
import ast
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import clean
from mechanical_video_next import episode, qa_images


class LifecycleTests(unittest.TestCase):
    def publication(self, root, source, *, verified=True):
        evidence = root/'docs/plans/evidence/platform-export.json'
        clean.writejson(evidence, {'video_id': 'the-live-platform-id'})
        upload = clean.filehash(source)
        publication = dict(topic='episode', platform='douyin', video_id='the-live-platform-id',
                           title='Title', published_at='2026-12-16T12:00:00+08:00',
                           evidence=str(evidence.relative_to(root)), uploaded_sha256=upload)
        receipt = root/'publication.json'
        clean.writejson(receipt, publication)
        clean.writejson(root/'docs/topics/register.json', {'topics': [{'id': 'episode', 'history': [
            {'stage': 'formal_candidate', 'media_sha256': upload},
            dict(publication, stage='published', evidence_sha256=clean.filehash(evidence),
                 candidate_match='verified' if verified else 'UNKNOWN'),
        ]}]})
        return receipt

    def test_automatic_maintenance_requires_obsolete_qa_with_verified_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            folder = root/'work/qa-images'
            folder.mkdir(parents=True)
            source = root/'output/episode/film.mp4'
            source.parent.mkdir(parents=True)
            source.write_bytes(b'original')
            shot = root/'work/cache/shots'/('f'*64)
            shot.mkdir(parents=True)
            (shot/'complete.json').write_text('{}')
            os.utime(shot/'complete.json', (1, 1))
            source_digest = clean.filehash(source)
            for digit in 'abcde':
                image = folder/(digit*64+'.webp')
                image.write_bytes(digit.encode())
                marker = image.with_suffix('.json')
                original = folder/('e'*64+'.webp') if digit == 'b' else source
                original_digest = {'b': hashlib.sha256(b'e').hexdigest(),
                                   'c': '0'*64}.get(digit, source_digest)
                marker.write_text(json.dumps({
                    'qa_path': str(image), 'qa_sha256': clean.filehash(image),
                    'code_sha256': clean.filehash(qa_images.__file__) if digit == 'b' else '1'*64,
                    'source_path': str(original), 'source_sha256': original_digest,
                }))
                for path in (image, marker):
                    os.utime(path, (1, 1))
            treatment = root/'productions/episode/treatment.md'
            treatment.parent.mkdir(parents=True)
            treatment.write_text(f'For visual verification, see {folder/("d"*64+".webp")}')
            with patch.object(clean, 'ROOT', root):
                self.assertEqual(clean.cleanup(apply=True, automatic=True), [])
                self.assertTrue((folder/('a'*64+'.webp')).exists())
                receipt = self.publication(root, source, verified=False)
                with self.assertRaisesRegex(ValueError, 'missing a verified match'):
                    clean.cleanup(apply=True, automatic=True, publication_receipt=receipt, exported=source)
                receipt = self.publication(root, source)
                self.assertEqual(len(clean.cleanup(apply=True, automatic=True, publication_receipt=receipt,
                                                   exported=source)), 2)
                self.assertEqual(clean.cleanup(apply=True, automatic=True, publication_receipt=receipt,
                                               exported=source), [])
            self.assertTrue(shot.is_dir())
            self.assertEqual({p.stem for p in folder.iterdir()}, {c*64 for c in 'bcde'})
            self.assertEqual(len(list((root/'work/cleanup-reports').glob('*/publication.json'))), 1)

    def test_publication_cleanup_matches_episode_and_preserves_recovery_and_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root/'output/episode/film.mp4'
            source.parent.mkdir(parents=True)
            source.write_bytes(b'published-film')
            receipt = self.publication(root, source)
            review = {'preview': False, 'technical_status': 'PASS', 'edit_sha256': 'a'*64,
                      'media': {'sha256': clean.filehash(source)}, 'intervals': []}
            work = root/'work/episode/episode'
            folders = {}
            for digit in 'bcd':
                key = {'shot': 0, 'frames': 1, 'scene': digit*64, 'fps': 30}
                folder = folders[digit] = work/clean.digest(key)
                rendered = folder/'shot-0.mp4'
                frames = folder/'shot-0'
                frames.mkdir(parents=True)
                rendered.write_bytes(digit.encode())
                (frames/'00000.jpg').write_bytes(b'JPEG')
                (frames/'lighting.txt').write_bytes(b'Keep evidence')
                review['intervals'].append({'picture_sha256': clean.filehash(rendered)})
                attempt = 'blender-0-' + digit*32
                clean.writejson(folder/'render-progress.json', {
                    'attempt': attempt, 'binding': {'step': 1, 'media': key},
                })
                clean.writejson(folder/attempt/'result.json', {'status': 'FAIL' if digit == 'c' else 'PASS'})
            clean.writejson(source.with_suffix('.mechanics.json'), review)
            for index in range(3):
                preview = source.with_stem(f'film-preview-{index + 1}')
                preview.write_bytes(b'preview bytes')
                clean.writejson(preview.with_suffix('.mechanics.json'), dict(
                    review, preview=True, media={'filename': preview.name, 'sha256': clean.filehash(preview)}))
            (root/'docs/keep.md').write_text(f'Review points to film-preview-3.mp4 and {folders["d"]}')
            wrong = source.with_name('unrelated.mp4')
            wrong.write_bytes(b'different bytes')
            with patch.object(clean, 'ROOT', root):
                with self.assertRaisesRegex(ValueError, 'does not match the local MP4'):
                    clean.cleanup(apply=True, automatic=True, publication_receipt=receipt, exported=wrong)
                with (work/'.episode.lock').open('a') as lock:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    with self.assertRaisesRegex(RuntimeError, 'Resource already locked'):
                        clean.cleanup(apply=True, automatic=True, publication_receipt=receipt, exported=source)
                self.assertTrue(source.with_name('film-preview-2.mp4').exists())
                rows = clean.cleanup(apply=True, automatic=True, publication_receipt=receipt, exported=source)
            self.assertEqual({Path(row['path']).name for row in rows if row['delete']},
                             {'film-preview-2.mp4', '00000.jpg'})
            for digit in 'cd':
                self.assertTrue((folders[digit]/'shot-0/00000.jpg').exists())
            for digit in 'bcd':
                self.assertTrue((folders[digit]/'shot-0/lighting.txt').exists())
                self.assertTrue((folders[digit]/'shot-0.mp4').exists())
            self.assertTrue(source.is_file())

    def test_episode_encoding_leaves_unconsumed_evidence_and_keeps_frames_on_decode_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frames = root/'frames'
            frames.mkdir()
            for frame in (0, 4):
                Image.new('RGB', (64, 48), 'blue').save(frames/f'{frame:05}.jpg')
            evidence = frames/'lighting-check.txt'
            evidence.write_text('Keep this evidence')
            output = root/'shot.mp4'
            real_run = episode.run

            def fail_decode(args):
                if args[-1] == '-':
                    raise subprocess.CalledProcessError(1, args)
                real_run(args)

            with patch.object(episode, 'run', side_effect=fail_decode):
                with self.assertRaises(subprocess.CalledProcessError):
                    episode.encode_shot(frames, 8, output, preview_step=4)
            self.assertFalse(output.exists())
            self.assertEqual(len(list(frames.glob('*.jpg'))), 2)
            episode.encode_shot(frames, 8, output, preview_step=4)
            self.assertEqual(list(frames.iterdir()), [evidence])
            self.assertTrue(output.exists())

    def test_qa_references_and_protected_media_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            protected = ['assets/original.step', 'work/cache/audio/voice.wav',
                         'output/2d.mp4', 'output/2.5d.mp4', 'output/3d.mp4',
                         'output/cover-3x4.jpg', 'output/cover-4x3.jpg', 'output/growth.json']
            for name in protected:
                p = root/name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b'protected')
            for digit in ('a', 'b'):
                folder = root/'work/qa-images'; folder.mkdir(parents=True, exist_ok=True)
                image = folder/(digit*64+'.webp'); image.write_bytes(digit.encode())
                marker = image.with_suffix('.json')
                marker.write_text(json.dumps({'qa_path':str(image), 'qa_sha256':hashlib.sha256(image.read_bytes()).hexdigest()}))
                for p in (image, marker): os.utime(p, (1,1))
            (root/'output/qa.json').write_text(json.dumps({'qa_path':str(folder/('a'*64+'.webp'))}))
            with patch.object(clean, 'ROOT', root):
                rows = clean.cleanup(0, apply=True)
                self.assertEqual(sum(r['bytes'] for r in rows if r['delete']), 1+len(json.dumps({'qa_path':str(folder/('b'*64+'.webp')), 'qa_sha256':hashlib.sha256(b'b').hexdigest()})))
                self.assertEqual(clean.cleanup(0, apply=True), [])
            self.assertTrue((folder/('a'*64+'.webp')).exists())
            for name in protected: self.assertEqual((root/name).read_bytes(), b'protected')

    def test_unrelated_scene_geometry_camera_and_motion_functions_unchanged(self):
        old = subprocess.check_output(['git', 'show', 'HEAD:blender/scene.py']).decode()
        current = Path('blender/scene.py').read_text()
        def visual_tree(source):
            tree = ast.parse(source)
            return {n.name: ast.dump(n) for n in tree.body if isinstance(n, ast.FunctionDef)
                    # The user explicitly requested the opt-in rigid rotation
                    # repair; its old/default behavior and real subframes are
                    # exercised by blender_rotation_regression.py. Everything
                    # else remains protected against incidental scene changes.
                    and n.name not in {'render_chunked', 'savejson', 'prepare_data_tracks', 'render_shot'}}
        self.assertEqual(visual_tree(old), visual_tree(current))

    def chunk_function(self):
        source = Path('blender/scene.py').read_text()
        tree = ast.parse(source)
        node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'render_chunked')
        namespace = dict(json=json, time=time, subprocess=subprocess, os=os, hashlib=hashlib, Path=Path,
                         savejson=lambda p,d: Path(p).write_text(json.dumps(d)))
        exec(compile(ast.Module(body=[node], type_ignores=[]), 'chunk-test', 'exec'), namespace)
        return namespace

    def run_chunk(self, root, fail=False):
        ns = self.chunk_function()
        scene = SimpleNamespace(render=SimpleNamespace(filepath=None), frame_set=lambda f: None)
        ns['bpy'] = SimpleNamespace(ops=SimpleNamespace(render=SimpleNamespace(render=lambda **kw: Image.new('RGB',(32,32),'blue').save(scene.render.filepath))))
        args = SimpleNamespace(chunk_frames=2, video_output=root/'video.mp4', out=root/'frames', fps=30, width=32, height=32)
        if fail:
            with patch.object(subprocess, 'run', side_effect=subprocess.CalledProcessError(1,'ffmpeg')):
                with self.assertRaises(subprocess.CalledProcessError): ns['render_chunked'](scene, range(1,5), args)
        else:
            ns['render_chunked'](scene, range(1,5), args)
        return args

    def test_real_encoding_removes_only_owned_frames_and_chunks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); original=root/'original.png'; original.write_bytes(b'original')
            args=self.run_chunk(root)
            self.assertEqual(list(args.out.rglob('*.png')), [])
            self.assertEqual(list(args.out.rglob('chunk-*.mp4')), [])
            report=json.loads((args.out/'chunk-result.json').read_text())
            self.assertEqual(report['status'], 'PASS')
            self.assertEqual(report['deleted_files'], 7)
            self.assertGreater(report['deleted_bytes'], 0)
            self.assertEqual(original.read_bytes(), b'original')
            subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(args.video_output),'-f','null','-'], check=True)

    def test_resume_reuses_verified_chunk_after_later_encode_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ns = self.chunk_function()
            scene = SimpleNamespace(render=SimpleNamespace(filepath=None), frame_set=lambda f: None)
            renders = []
            def render(**kw):
                renders.append(scene.render.filepath)
                Image.new('RGB', (32,32), 'blue').save(scene.render.filepath)
            ns['bpy'] = SimpleNamespace(ops=SimpleNamespace(render=SimpleNamespace(render=render)))
            args = SimpleNamespace(chunk_frames=2, video_output=root/'video.mp4', out=root/'frames', fps=30, width=32, height=32)
            real_run = subprocess.run
            encodes = []
            def fail_second(argv, **kwargs):
                if '-framerate' in argv:
                    encodes.append(argv)
                    if len(encodes) == 2:
                        raise subprocess.CalledProcessError(1, argv)
                return real_run(argv, **kwargs)
            with patch.object(subprocess, 'run', side_effect=fail_second):
                with self.assertRaises(subprocess.CalledProcessError):
                    ns['render_chunked'](scene, range(1,5), args)
            ns['render_chunked'](scene, range(1,5), args)
            self.assertEqual(len(renders), 6)  # first successful block never rerendered
            self.assertEqual(json.loads((args.out/'chunk-result.json').read_text())['status'], 'PASS')

    def test_encoding_failure_retains_frames_for_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            args=self.run_chunk(Path(tmp), fail=True)
            self.assertEqual(len(list(args.out.rglob('*.png'))), 2)
            report=json.loads(next(args.out.rglob('report.json')).read_text())
            self.assertEqual(report['status'],'FAIL')

    def test_scene_edit_has_a_distinct_cache_identity_from_housekeeping_release(self):
        import common
        equivalence=json.loads(Path('config/cache-code-equivalence.json').read_text())['blender/scene.py']
        current = common.filehash(Path('blender/scene.py'))
        self.assertNotEqual(current, equivalence['current_sha256'])
        self.assertEqual(common.codehash('blender/scene.py'), common.digest({'blender/scene.py': current}))
