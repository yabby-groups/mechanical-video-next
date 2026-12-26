"""Render an authored episode with Blender, measured narration, Remotion and FFmpeg."""

import inspect
import json
import math
from pathlib import Path
import shutil
from subprocess import CalledProcessError
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from uuid import uuid4
import wave

from mechanical_video_next import joint_timeline as joint
from mechanical_video_next import episode_evidence, pacing, video_review, visual_diagnosis
from mechanical_video_next.audio_acceptance import decode_aac, verified_cosyvoice_sentence
from mechanical_video_next.blender_runtime import (
    BlenderFailure, blender_executable, blender_slot, render_events, run_blender,
)
from mechanical_video_next.director_audio import aac_hash, mux_picture
from mechanical_video_next.remotion_build import VISUAL_SOURCES, check_render_text, render
from mechanical_video_next.visual_narrative import validate_graphic
from mechanical_video_next.workflow import lock
from .asset_import import asset_dependencies, prepare as prepare_asset, shot_records
from scripts.common import ROOT, digest, filehash, probe, run, writejson
from scripts import narration as speech_audio
from scripts.narration import srt_time
from .voice_engines import ENGINE, Synthesizer, load_profile

FPS = 30
MECHANICS_SCRIPT = ROOT / 'blender/episode_mechanics.py'
QUALITY_SCRIPT = ROOT / 'blender/episode_quality.py'
VISUAL_DEFAULTS_SCRIPT = ROOT / 'blender/episode_visual_defaults.py'
VIEWER_TEXT_SCRIPT = ROOT / 'blender/episode_viewer_text.py'
V7_CATALOG = ROOT / 'assets/audio/metadata/junge-theme-v7.json'

CINEMATIC_SCRIPT = ROOT / 'blender/cinematic.py'
FORMAL_QUALITY = {'standard', 'premium', 'hero'}
# These authored edits predate the automatic quality path.
LEGACY_NATIVE_EDITS = frozenset({
    'adjustable-wrench/edit.json',
    'adjustable-wrench/visual-edit.json',
    'braided-cable-grip/edit.json',
    'candy-glass/edit.json',
    'concrete-mixer-truck/edit.json',
    'crane-riten/edit.json',
    'cyclone-dust-separator/edit.json',
    'drawer-slide/audience-edit.json',
    'drawer-slide/edit.json',
    'drawer-slide/extended-edit.json',
    'drawer-slide/formal-edit.json',
    'drawer-slide/growth-edit.json',
    'drawer-slide/support-edit.json',
    'drawer-slide/value-edit.json',
    'drinking-bird/edit.json',
    'dt350-freehub/edit.json',
    'elevator-counterweight/edit.json',
    'fan-rollbag/edit.json',
    'fill-valve/edit-opening-line.json',
    'fill-valve/edit.json',
    'freight-train-air-brake/edit.json',
    'fuel-nozzle-autostop/edit.json',
    'glass-wheel-scoring/edit.json',
    'hard-drive/edit-neil.json',
    'hard-drive/edit-optimized.json',
    'hard-drive/edit.json',
    'jotter/edit.json',
    'kettle-steam-cutoff/edit.json',
    'light-in-water/edit.json',
    'locknlock-hpl816/edit.json',
    'm185-wheel/edit.json',
    'm185-wheel/recut-edit.json',
    'm185-wheel/value-edit.json',
    'multi-filament/edit-idler-detail.json',
    'multi-filament/edit.json',
    'mx-blue-switch/edit.json',
    'offshore-wind-pitch/edit.json',
    'oxo-swivel-peeler/contact-preview.json',
    'oxo-swivel-peeler/edit.json',
    'paper-feed/edit-optimized.json',
    'paper-feed/edit.json',
    'paris-pepper/detail-edit.json',
    'paris-pepper/edit.json',
    'paris-pepper/optimized-edit.json',
    'polarized-lcd/edit.json',
    'pop-up-toaster/edit.json',
    'pop-up-toaster/visual-edit.json',
    'prince-ruperts-drop/edit.json',
    'quarter-turn-faucet/edit.json',
    'scissor-jack/edit.json',
    'scissor-jack/revision-edit.json',
    'swashplate/edit-audience.json',
    'swashplate/edit.json',
})
FOLEY = {
    'press': (680, 72, .086),
    'mesh': (1850, 115, .066),
    'slide': (420, 48, .102),
    'contact': (980, 88, .085),
    'impact': (570, 67, .105),
    'latch': (1530, 85, .075),
    'release': (1270, 98, .075),
    'return': (840, 68, .091),
    'vibration': (295, 41, .125),
    'string_strike': (261.63, 3.4, .105),
}


def narration_blocks(episode, edit):
    return (episode / edit.get('narration', 'narration.txt')).read_text(
        encoding='utf-8').strip().split('\n\n')


def measure_narration(episode, edit, *, limit=None):
    blocks = narration_blocks(episode, edit)
    from scripts.narration import synthesize_shot
    speech = []
    with Synthesizer() as service:
        profile = load_profile()
        for block, shot in list(zip(blocks, edit['shots'], strict=True))[:limit]:
            lines = block.splitlines()
            if not lines or any(not line.strip() for line in lines):
                raise ValueError('Each shot needs narration with one subtitle per line')
            audio, cues, _, _ = synthesize_shot({'narration': lines}, profile, service=service)
            if not cues or not math.isfinite(shot['tail']) or shot['tail'] < 0:
                raise ValueError('Each narrated shot needs a nonnegative tail')
            needed = math.ceil((cues[-1]['end'] + shot['tail']) * FPS)
            frames = shot.get('frames', needed)
            if type(frames) is not int or frames < needed:
                raise ValueError('Narration and its tail extend beyond the shot')
            speech.append((audio, cues, frames))
    return speech


def load_directed_narration(episode, edit, work):
    reference = joint.binding(episode / edit['directed_timeline'])
    plan = joint.validate(json.loads(joint.bound(reference).read_text())['plan'])
    timeline = joint.receipt(plan, reference, directed=True)
    if timeline.get('actual_engine') != ENGINE:
        raise ValueError('Re-measure the archived narration with the production CosyVoice profile')
    narration = narration_blocks(episode, edit)
    if len(narration) != len(edit['shots']) or len(narration) != len(plan['shots']):
        raise ValueError('Directed timeline must have one picture interval per episode shot')
    speech, placed = [], []
    with wave.open(str(joint.bound(timeline['narration_audio'])), 'rb') as master:
        for index, (block, shot) in enumerate(zip(narration, plan['shots'], strict=True)):
            first, last = shot['start_frame'], shot['end_frame']
            frames = edit['shots'][index].get('frames', last - first)
            if type(frames) is not int or frames != last - first:
                raise ValueError(f'Edit frames differ from the directed timeline in shot {index + 1}')
            start, end = first * joint.SAMPLES_PER_FRAME, last * joint.SAMPLES_PER_FRAME
            rows = [row for row in timeline['speech'] if start <= row['start_sample'] < end]
            if [row['text'] for row in rows] != block.splitlines() or any(
                    row['end_sample'] > end for row in rows):
                raise ValueError(f'Directed speech differs from episode script in shot {index + 1}')
            placed.extend(row['id'] for row in rows)
            relative = [dict(cue, start=cue['start'] - first / FPS, end=cue['end'] - first / FPS)
                        for cue in joint.cues({'speech': rows})]
            path = work / f'directed-shot-{index}.wav'
            master.setpos(start)
            with wave.open(str(path), 'wb') as audio:
                audio.setparams(master.getparams())
                audio.writeframes(master.readframes(end - start))
            speech.append((path, relative, last - first))
    if placed != [row['id'] for row in timeline['speech']]:
        raise ValueError('Directed speech is outside the episode picture track')
    return speech


def load_joint_edit(episode, edit, *, local_preview=False):
    document = json.loads((episode / edit['timeline']).read_text(encoding='utf-8'))
    plan = joint.validate(document['plan'], source_root=episode, check_sources=False)
    if 'directed_timeline' in edit or 'narration' in edit:
        raise ValueError('A joint edit takes its script from the timeline')
    actions = {row['id']: row for row in plan['actions']}
    cuts = []
    for index, (cut, slot) in enumerate(zip(edit['shots'], plan['shots'], strict=True)):
        count = slot['end_frame'] - slot['start_frame']
        offset = slot.get('source_start_frame', 0)
        reference = cut.get('picture')
        graphic = 'graphic' in cut
        source_frames = cut.get('source_frames', count)
        if 'crop' in cut:
            crop = cut['crop']
            if (graphic or not isinstance(crop, list) or len(crop) != 4
                    or any(type(value) not in (int, float) or not 0 <= value <= 1 for value in crop)):
                raise ValueError(f"Invalid picture crop in {slot['id']}")
            x, y, width, height = crop
            if width <= 0 or width != height or x + width > 1 or y + height > 1:
                raise ValueError(f"Picture crop must preserve the output aspect ratio in {slot['id']}")
        if (cut.get('id') != slot['id'] or cut.get('frames', count) != count
                or type(source_frames) is not int
                or (not reference and source_frames < offset + count)
                or (reference and offset != reference.get('start_frame', 0))
                or (reference and reference.get('fallback_to_scene'))
                or (graphic and (offset or 'source_frames' in cut))):
            raise ValueError(f"Picture extent differs from the joint timeline in {slot['id']}")
        cuts.append(dict(cut, scene_shot=cut.get('scene_shot', index),
                         source_start_frame=0 if reference else offset))
        if graphic:
            del cuts[-1]['scene_shot']
    if local_preview:
        return document, cuts
    validate_joint_sources(episode, document, cuts, range(len(cuts)))
    direction = document.get('creative', {})
    treatment = direction.get('treatment', {})
    if Path(treatment.get('path', '')).suffix == '.json':
        from .product_research import discoveries

        story = json.loads(joint.bound(treatment, root=episode).read_text())
        if story.get('question') != direction.get('question'):
            raise ValueError('Treatment and Episode must share the audience question')
        facts = discoveries(direction.get('discoveries'), root=episode)
        document['pacing'] = pacing.place_treatment(plan, document['pacing'], story, facts)
    if design := document.get('pacing'):
        pacing.validate(plan, design)
    if any('clicks' in cut or 'subtitle_breaks' in cut for cut in cuts):
        raise ValueError('Joint edits place subtitles and mechanical sound on the timeline')
    for cue in document.get('sounds', ()):
        action = actions.get(cue.get('action_id'))
        frame, duration = joint.interval(cue, plan['frame_count'])
        witness = cue.get('witness', {})
        if (not action or not action['start_frame'] <= frame < duration <= action['end_frame']
                or cue.get('kind') not in FOLEY or not isinstance(cue.get('event'), str)
                or not cue['event'].strip() or not video_review.valid_sound_witness(witness)
                or not any(slot['start_frame'] <= frame < slot['end_frame']
                           and action['id'] in slot.get('action_views', {})
                           and 'mechanics' in cut and 'graphic' not in cut
                           for slot, cut in zip(plan['shots'], cuts, strict=True))):
            raise ValueError('Foley must identify a visible mechanical event and its output interval')
        if 'sample' in cue:
            joint.bound(cue['sample'])
    return document, cuts


def validate_joint_sources(episode, document, cuts, indices):
    plan = document['plan']
    actions = {row['id']: row for row in plan['actions']}
    locked = joint.integrity(plan)
    for index in indices:
        slot, cut = plan['shots'][index], cuts[index]
        views = slot.get('action_views', {})
        if views and 'graphic' not in cut and 'mechanics' not in cut:
            raise ValueError(f"Shot {slot['id']}: action view needs evaluated mechanics")
        inputs = {(episode / name).resolve() for name in
                  [cut.get('scene', 'scene.py'), *cut.get('scene_inputs', ())]}
        for key in views:
            try:
                path = joint.action_source(actions[key], locked=locked, source_root=episode).resolve()
                if 'graphic' not in cut and 'picture' not in cut and path not in inputs:
                    raise ValueError(f'Action source is absent from the scene inputs: {path}')
            except ValueError as error:
                raise ValueError(f"Shot {slot['id']}, action {key}: {error}") from error


def validate_cut_inputs(episode, cut, shot_id, visual_quality, visual_pipeline, *, local_preview=False):
    if shot_records(cut) and ('graphic' in cut or 'picture' in cut):
        raise ValueError(f'Shot {shot_id}: asset records apply to Blender scene shots')
    if 'render_quality' in cut:
        tiers = FORMAL_QUALITY | {'technical'} if visual_pipeline == 3 else FORMAL_QUALITY
        if not visual_quality or not isinstance(cut['render_quality'], str) or cut['render_quality'] not in tiers:
            raise ValueError(f'Shot {shot_id}: unsupported render_quality for this visual pipeline')
    if 'mechanics' in cut:
        mechanical = cut['mechanics']
        if not isinstance(mechanical, dict) or not isinstance(mechanical.get('evidence'), str):
            raise ValueError(f'Shot {shot_id}: a mechanical check requires a research evidence path')
        evidence = episode / mechanical['evidence']
        if not evidence.is_file():
            raise ValueError(f'Shot {shot_id}: mechanical evidence is missing: {evidence}')
    if 'graphic' in cut:
        if (not isinstance(cut['graphic'], dict) or
                {'picture', 'scene', 'scene_shot', 'scene_inputs'} & cut.keys()):
            raise ValueError(f'Shot {shot_id}: a graphic requires one graphic and no separate picture source')
        validate_graphic(cut['graphic'])
    if not local_preview:
        return
    reference = cut.get('picture')
    if not reference or (reference.get('fallback_to_scene') and not (episode / reference['path']).is_file()):
        if 'graphic' not in cut:
            for name in (cut.get('scene', 'scene.py'), *cut.get('scene_inputs', ())):
                if not (episode / name).is_file():
                    raise ValueError(f'Shot {shot_id}: scene input is missing: {episode / name}')
    else:
        try:
            joint.bound(reference, root=episode)
        except ValueError as error:
            raise ValueError(f'Shot {shot_id}: {error}') from error


def measure_joint_narration(episode, edit, plan, output):
    from .directed_narration import measure_production

    direction = None
    if 'voice_direction' in edit:
        direction = json.loads((episode / edit['voice_direction']).read_text(encoding='utf-8'))
        # A picture-only recut can move the entry to a different shot.
        for spec, row in zip(plan['narration'], direction['segments'], strict=True):
            row['scene_id'] = next(shot['id'] for shot in plan['shots']
                                   if shot['start_frame'] <= spec['start_frame'] < shot['end_frame'])
    return measure_production(plan, output, direction=direction, source_root=episode,
                              receipt=output.with_name('narration-timeline.json'))


def picture_sources(episode, speech, work, *, counts=None, shots=None, preview_step=None,
                    coverage=None, document=None, visual_quality=None, indices=None, stats=None,
                    findings_path=None):
    if counts is None:
        counts = [frames for _, _, frames in speech]
    shots = [{} for _ in counts] if shots is None else shots
    paths = []
    renders = []
    witnesses = []
    selected = set(range(len(counts))) if indices is None else set(indices)
    failures = {}

    def failed(index, phase, error):
        first = sum(counts[:index])
        row = {'index': index, 'shot_id': shots[index].get('id', f'shot-{index}'), 'phase': phase,
               'frame_range': [first, first + counts[index]], 'error': str(error)}
        blender = error if isinstance(error, BlenderFailure) else error.__cause__
        if isinstance(blender, BlenderFailure):
            row.update(classification=blender.result['classification'], report=blender.result['report'])
        failures[index] = (row, error)

    for index, (count, cut) in enumerate(zip(counts, shots, strict=True)):
        witnesses.append(None)
        if index not in selected:
            paths.append(None)
            continue
        observed = stats[index] if stats is not None else None
        reviewed = coverage[index] if coverage is not None else None
        if 'graphic' in cut:
            paths.append(None)  # Render only after the mechanical preflight.
            continue
        reference = cut.get('picture')
        if reference and (not reference.get('fallback_to_scene') or (episode / reference['path']).is_file()):
            paths.append(None)  # A recut also requires preflight before cache reuse.
            witnesses[-1] = picture_motion((episode / reference['path']).resolve(), current=True)
            continue
        scene = episode / cut.get('scene', 'scene.py')
        shot = cut.get('scene_shot', index)
        if type(shot) is not int or shot < 0:
            raise ValueError('scene_shot must be a nonnegative integer')
        source_count = cut.get('source_frames', count)
        mechanics = cut.get('mechanics')
        try:
            key = {'scene': filehash(scene), 'shot': shot, 'frames': source_count, 'fps': FPS}
            dependencies = asset_dependencies(episode, cut)
            if dependencies:
                key['scene_inputs'] = {name: filehash(episode / name) for name in dependencies}
            if mechanics is not None:
                executable = blender_executable()
                inputs = [scene, MECHANICS_SCRIPT, episode / mechanics['evidence']]
                inputs.extend(episode / name for name in dependencies)
                key['mechanics'] = {
                    'inputs': {str(path.resolve()): filehash(path) for path in inputs},
                    'blender': [str(executable), executable.stat().st_mtime_ns],
                }
        except OSError as error:
            failed(index, 'inputs', error)
            paths.append(None)
            continue
        quality = cut.get('render_quality', 'standard') if visual_quality else None
        if quality:
            key['quality'] = {'tier': quality, 'scripts': visual_quality, 'source_crf': 14}
            if VISUAL_DEFAULTS_SCRIPT.name in visual_quality:
                key['quality']['automatic'] = True
        filename = f'shot-{shot}.mp4'
        path = work / digest(key) / filename
        formal_picture = path.parent
        draft_step = None
        if preview_step is not None and not quality_cache_current(path, quality):
            draft_step = cut.get('preview_step', preview_step)
            if type(draft_step) is not int or draft_step < 1:
                raise ValueError('preview_step must be a positive integer')
            draft_key = dict(key, preview_step=draft_step)
            if quality:
                draft_key['quality'] = dict(key['quality'], tier='draft')
            path = work / digest(draft_key) / filename
        paths.append(path)
        if quality_cache_current(path, 'draft' if draft_step is not None and quality else quality) and mechanics is None:
            if observed is not None:
                observed['picture_cache_hit'] = True
            continue
        picture = path.parent
        picture.mkdir(exist_ok=True)
        timing = picture / 'timing.json'
        if mechanics is None:
            scene_counts = counts + [0] * max(0, shot + 1 - len(counts))
        else:
            scene_counts = [0] * (shot + 1)
        scene_counts[shot] = source_count
        command = ['--timing', str(timing), '--directory', str(picture), '--shot', str(shot)]
        motion = None
        verification = formal_picture
        legacy_verification = picture
        binding = key
        reviewer = None
        if reviewed and reviewed['kind'] == 'core':
            verifier = episode / episode_evidence.VERIFIER
            requirements = reviewed['relations']
            inputs = key['mechanics']['inputs'] | {
                str(file.resolve()): filehash(file)
                for file in (verifier, episode_evidence.RELATIONS_RUNNER)
            }
            binding = dict(key, mechanics=dict(key['mechanics'], inputs=inputs),
                           independent_relations=requirements)
            review_key = f"review-{digest(binding)}"
            verification /= review_key
            legacy_verification /= review_key
            reviewer = (verifier, json.dumps(sorted(requirements)))
        if mechanics is not None:
            started = monotonic()
            motion = cached_motion(verification, binding)
            if motion is None and reviewer:
                prior = picture_motion(path, current=True, draft=draft_step is not None)
                prior_binding = (prior or {}).get('binding', {})
                prior_rules = prior_binding.get('independent_relations', {})
                # Blender evaluates relation names for the whole source shot.
                # The authored windows are checked separately against those samples.
                if (prior_rules.keys() == requirements.keys()
                        and {k: v for k, v in prior_binding.items() if k != 'independent_relations'}
                        == {k: v for k, v in binding.items() if k != 'independent_relations'}
                        and episode_evidence.motion_covers(prior, requirements, 0, source_count, episode)):
                    prior_directory = formal_picture / f"review-{digest(prior_binding)}"
                    if cached_motion(prior_directory, prior_binding) == prior:
                        motion, verification = prior, prior_directory
            # Older draft caches stored the witness next to the draft render.
            if motion is None and legacy_verification != verification:
                legacy = cached_motion(legacy_verification, binding)
                if legacy is not None:
                    verification, motion = legacy_verification, legacy
            if motion is None:
                with lock(ROOT / 'work/production.lock', wait=True,
                          waiting=f"Mechanical preflight for {cut.get('id', index)} needs Blender"):
                    verification.mkdir(parents=True, exist_ok=True)
                    writejson(timing, scene_counts)
                    try:
                        motion = prepare_motion(scene, command, verification, binding, reviewer=reviewer,
                                                stats=observed)
                    except (CalledProcessError, OSError, ValueError) as error:
                        failed(index, 'preflight', error)
                        continue
            elif observed is not None:
                observed['mechanics_cache_hit'] = True
            if observed is not None:
                observed['mechanics_wall_seconds'] = round(monotonic() - started, 3)
            witnesses[-1] = motion
        renders.append((index, path, scene, command, timing, scene_counts, shot, source_count, draft_step,
                        motion, verification, key, reviewer, observed))

    reviewed_indices = selected - failures.keys() if failures or indices is not None else None
    findings, _ = video_review.episode_state_findings(shots, counts, witnesses, episode, coverage=coverage,
                                                       indices=reviewed_indices)
    formal = coverage is not None and preview_step is None
    rejected_ids = {row['shot_id'] for row in findings if blocking_finding(row, formal=formal)}
    rejected = {i for i in selected if f'shot-{i}' in rejected_ids}
    if document is not None:
        joint_findings = list(video_review.joint_action_findings(
            document, shots, witnesses, episode, indices=reviewed_indices))
        rejected_ids = {row['shot_id'] for row in joint_findings if blocking_finding(row, formal=formal)}
        rejected.update(i for i in selected if document['plan']['shots'][i]['id'] in rejected_ids)
        findings.extend(joint_findings)
    preflight_error = None
    try:
        block_mechanical_errors(findings, findings_path or work / 'mechanics-preflight-failure.json', formal=formal)
    except ValueError as error:
        preflight_error = error
    for index, (cut, count) in enumerate(zip(shots, counts, strict=True)):
        if paths[index] is not None or index not in selected or index in rejected or index in failures:
            continue
        try:
            if 'graphic' in cut:
                paths[index] = render_graphic(cut['graphic'], count, work, preview=preview_step is not None)
            else:
                recut_options = {'stats': stats[index]} if stats is not None else {}
                paths[index] = recut_picture(episode, cut['picture'], count, work, **recut_options)
        except (CalledProcessError, OSError, ValueError) as error:
            failed(index, 'picture', error)
    for (index, path, scene, args, timing, scene_counts, shot, count, draft_step, motion,
         verification, key, reviewer, stats_row) in renders:
        if index in rejected:
            continue
        try:
            render_scene_picture(path, scene, args, timing, scene_counts, shot, count, draft_step, motion,
                                 verification, key, reviewer, stats_row)
        except (CalledProcessError, OSError, ValueError) as error:
            failed(index, 'picture', error)
    if failures:
        failure_path = (findings_path or work / 'mechanics-preflight-failure.json').with_name(
            'picture-render-failure.json')
        video_review.write_report(failure_path, {'status': 'INCOMPLETE', 'shots': [row for row, _ in failures.values()],
                                                 'mechanical_preflight': str(preflight_error) if preflight_error else None})
        row, cause = next(iter(failures.values()))
        raise ValueError(f"Shot {row['shot_id']} {row['phase']} at {row['frame_range'][0] / FPS:.4f}s. "
                         f"{row['error']} See {failure_path}") from cause
    if preflight_error:
        raise preflight_error
    return paths


def render_scene_picture(path, scene, args, timing, scene_counts, shot, count, draft_step, motion,
                         verification, key, reviewer, stats_row):
    quality = key.get('quality', {}).get('tier')
    tier = 'draft' if draft_step is not None and quality else quality
    if (quality_cache_current(path, tier)
            and (motion is None or picture_motion(path, current=True, draft=draft_step is not None) == motion)):
        if stats_row is not None:
            stats_row['picture_cache_hit'] = True
        return
    with lock(ROOT / 'work/production.lock', wait=True,
              waiting=f'Picture render for {scene.name} scene shot {shot} needs Blender'):
        current = quality_cache_current(path, tier)
        bound = picture_motion(path, current=True, draft=draft_step is not None) if motion else None
        if current and (motion is None or bound == motion):
            if stats_row is not None:
                stats_row['picture_cache_hit'] = True
            return
        prior = picture_motion(path) if current and reviewer and draft_step is None else None
        previous_binding = (prior or {}).get('binding', {})
        previous_inputs = previous_binding.get('mechanics', {}).get('inputs', {})
        if (previous_binding and all(previous_binding.get(name) == value
                                     for name, value in key.items() if name != 'mechanics')
                and previous_binding['mechanics'].get('blender') == key['mechanics']['blender']
                and all(previous_inputs.get(name) == sha for name, sha in key['mechanics']['inputs'].items())):
            # Reuse the render only after independent replay and a comparison to its current dynamic witness.
            first, last = motion['preview_range']
            findings = video_review.pixel_findings(
                path, verification / 'motion-preview.mp4', first, last, 0, f'shot-{shot}')
            if not findings:
                video_review.write_report(path.with_suffix('.motion.json'), {
                    'picture_sha256': filehash(path), 'motion': motion, 'draft': False, 'preview_step': 1,
                })
                if stats_row is not None:
                    stats_row['picture_cache_hit'] = True
                return
        picture = path.parent
        frames = picture / f'shot-{shot}'
        quality_receipt = picture / 'render-quality.json'
        quarantine_render_files(path, path.with_suffix('.motion.json'), quality_receipt)
        if draft_step is not None:
            args = [*args, '--preview']
        launcher = VISUAL_DEFAULTS_SCRIPT if key.get('quality', {}).get('automatic') else QUALITY_SCRIPT
        progress = picture / 'render-progress.json'
        executable = blender_executable()
        binding = {
            'scene': str(scene.resolve()), 'media': key, 'timing': scene_counts, 'step': draft_step or 1,
            'blender': [str(executable), executable.stat().st_mtime_ns],
            'mechanics': digest(motion) if motion else None, 'viewer_guard': filehash(VIEWER_TEXT_SCRIPT),
        }
        expected = [frames / f'{frame:05}.jpg' for frame in range(0, count, draft_step or 1)]
        if stats_row is not None:
            stats_row.update(picture_cache_hit=False, blender_attempts=0, frames_reused=0)
        started = monotonic()
        for number in range(2):
            # An orphaned Blender child retains its runtime lock after its parent exits.
            with blender_slot():
                complete, observed, reused = recover_render_frames(progress, frames, expected, binding, tier,
                                                                    draft=draft_step is not None)
            if stats_row is not None:
                stats_row['frames_reused'] = reused
            if complete:
                break
            writejson(timing, scene_counts)
            attempt = picture / f'blender-{shot}-{uuid4().hex}'
            video_review.write_report(progress, {'binding': binding, 'attempt': attempt.name,
                                                  'prior_quality': observed, 'prior_complete': reused == len(expected)})
            prior_settings = observed
            prior_quality = observed if reused == len(expected) else None
            if stats_row is not None:
                stats_row['blender_attempts'] += 1
            try:
                if motion:
                    observed = run_checked_scene(scene, 'render', verification / 'evaluation.json',
                                                 args, picture, timeout=1800, reviewer=reviewer, tier=tier,
                                                 launcher=launcher, attempt=attempt, prior_quality=prior_quality)
                else:
                    prefix, operands = quality_command(tier, args, launcher=launcher)
                    result = run_blender(['--python-exit-code', '7', '--python', VIEWER_TEXT_SCRIPT,
                                          *prefix, '--python', scene, '--', *operands],
                                         name=f'episode-{shot}', directory=attempt, timeout=1800, progress_only=True)
                    observed = verify_render_tier(result, tier, prior=prior_quality)
                if prior_settings and observed != prior_settings:
                    quarantine_render_files(frames, progress)
                    if not number:
                        continue
                    raise ValueError(f'Blender render settings changed during recovery: {scene}')
                break
            except BlenderFailure as error:
                if number or not retryable_render_failure(error):
                    raise
        if stats_row is not None and stats_row['blender_attempts']:
            stats_row['blender_render_wall_seconds'] = round(monotonic() - started, 3)
        with TemporaryDirectory(prefix='.picture-', dir=picture) as staging:
            candidate = Path(staging) / path.name
            encode_shot(frames, count, candidate, preview_step=draft_step, retain_frames=True,
                        crf=14 if quality and draft_step is None else 16)
            if motion and draft_step is None:
                first, last = motion['preview_range']
                findings = video_review.pixel_findings(
                    candidate, verification / 'motion-preview.mp4', first, last, 0, f'shot-{shot}')
                if any(blocking_finding(row, formal=False) for row in findings):
                    quarantine_render_files(frames, progress)
                    block_mechanical_errors(findings, picture / 'mechanics-render-failure.json')
            if motion and not motion_inputs_current(motion):
                raise ValueError(f'Mechanical scene inputs changed during rendering: {scene}')
            picture_sha = filehash(candidate)
            if observed:
                video_review.write_report(quality_receipt, dict(observed, picture_sha256=picture_sha))
            if motion:
                video_review.write_report(path.with_suffix('.motion.json'), {
                    'picture_sha256': picture_sha, 'motion': motion, 'draft': draft_step is not None,
                    'preview_step': draft_step or 1,
                })
            candidate.replace(path)
        cleanup_frame_sequence(frames, expected)


def retryable_render_failure(error):
    result = error.result
    return result.get('process_reaped') and (
        result['status'] == 'TIMEOUT'
        or (result.get('process_crash') and result['classification'] == 'UNKNOWN_CRASH')
    )


def quarantine_render_files(*paths):
    existing = [path for path in paths if path.exists() or path.is_symlink()]
    if not existing:
        return
    destination = existing[0].parent / f'unverified-{uuid4().hex}'
    destination.mkdir()
    for path in existing:
        path.replace(destination / path.name)


def recover_render_frames(progress, frames, expected, binding, tier, *, draft):
    """Recover complete JPEGs from the same scene and Blender attempt."""
    from PIL import Image

    if not frames.exists() and not frames.is_symlink():
        return False, None, 0
    try:
        record = json.loads(progress.read_text())
        name = record['attempt']
        if (record['binding'] != binding or not name.startswith('blender-') or Path(name).name != name
                or frames.is_symlink() or not frames.is_dir()):
            raise ValueError('Unbound partial render')
        attempt = progress.with_name(name)
        receipt = attempt / 'result.json'
        if receipt.is_file():
            result = json.loads(receipt.read_text())
        else:
            result = {'events': render_events(attempt / 'stdout.log')}
        prior = record.get('prior_quality')
        observed = verify_render_tier(result, tier, prior=prior if record.get('prior_complete') else None)
        if prior and observed != prior:
            raise ValueError('Partial render quality differs from the previous attempt')
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        quarantine_render_files(frames, progress)
        return False, None, 0

    size = None if draft else (1920, 1080)
    invalid = []
    valid = 0
    for path in expected:
        if not path.exists() and not path.is_symlink():
            continue
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError('Aliased frame')
            with Image.open(path) as image:
                if image.format != 'JPEG' or (size is not None and image.size != size):
                    raise ValueError('Unexpected frame format or dimensions')
                image.load()
                size = image.size
        except (OSError, ValueError, Image.DecompressionBombError):
            invalid.append(path)
        else:
            valid += 1
    if draft:
        invalid.extend(set(frames.glob('*.jpg')) - set(expected))
    quarantine_render_files(*invalid)
    return result.get('status') == 'PASS' and valid == len(expected), observed if valid else None, valid


def blocking_finding(row, *, formal):
    return (row['status'] == 'FAIL'
            or (formal and row['status'] == 'UNKNOWN' and row.get('scope') == 'mechanical'))


def block_mechanical_errors(findings, path, *, formal=False):
    failures = [row for row in findings if blocking_finding(row, formal=formal)]
    if failures:
        writejson(path, failures)
        first = failures[0]
        raise ValueError(f"{first['code']} at {first['time_range']}s: {first['evidence']}. See {path}")


def motion_inputs_current(motion):
    inputs = motion['binding'].get('mechanics', {}).get('inputs', {})
    return bool(inputs) and all(Path(path).is_file() and filehash(path) == sha for path, sha in inputs.items())


def picture_motion(path, *, current=False, draft=False, include_record=False):
    receipt = path.with_suffix('.motion.json')
    if not path.is_file() or not receipt.is_file():
        return None
    try:
        record = json.loads(receipt.read_text())
        motion = record['motion']
        if record.get('draft', False) and not draft:
            return None
        if record['picture_sha256'] == filehash(path) and (not current or motion_inputs_current(motion)):
            return record if include_record else motion
    except (OSError, ValueError, KeyError, TypeError):
        return None


def quality_command(tier, args, *, launcher=QUALITY_SCRIPT):
    if tier is None:
        return [], args
    return ['--python', launcher], [tier, *args]


def verify_render_tier(result, tier, *, prior=None):
    if tier is None:
        return
    for row in result['events']:
        if row.get('phase') == 'episode_quality_error':
            raise ValueError(row['error'])
    matches = [row for row in result['events'] if row.get('phase') == 'episode_quality']
    if not matches and prior and quality_matches(prior, tier):
        return prior
    if len(matches) != 1 or not quality_matches(matches[0], tier):
        raise ValueError(f'Blender scene did not apply the requested {tier} quality tier')
    return matches[0]


def quality_matches(receipt, tier):
    engine = receipt.get('engine')
    permitted = {'BLENDER_WORKBENCH'} if tier == 'technical' else {'BLENDER_EEVEE', 'CYCLES'}
    if tier == 'draft':
        permitted.add('BLENDER_WORKBENCH')
    return (receipt.get('quality') == tier and engine in permitted
            and (engine == 'BLENDER_WORKBENCH' or receipt.get('view_transform') == 'AgX'))


def quality_cache_current(path, tier):
    if not path.is_file():
        return False
    if tier is None:
        return True
    try:
        receipt = json.loads((path.parent / 'render-quality.json').read_text())
        return quality_matches(receipt, tier) and receipt['picture_sha256'] == filehash(path)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def run_checked_scene(scene, phase, receipt, args, picture, *, timeout, reviewer=None, tier=None,
                      launcher=QUALITY_SCRIPT, attempt=None, prior_quality=None):
    failure = receipt.with_suffix(f'.{phase}.failure.json')
    if failure.is_file():
        failure.rename(picture / f'{phase}-failure-{uuid4().hex}.json')
    script = episode_evidence.RELATIONS_RUNNER if reviewer else MECHANICS_SCRIPT
    try:
        prefix, operands = quality_command(tier, [*(reviewer or ()), scene, phase, receipt, *args],
                                           launcher=launcher)
        text_guard = ['--python', VIEWER_TEXT_SCRIPT] if phase == 'render' else []
        result = run_blender(['--python-exit-code', '7', *text_guard, *prefix,
                              '--python', script, '--', *operands],
                             directory=attempt or picture / f'blender-{phase}-{uuid4().hex}', timeout=timeout,
                             progress_only=True)
        return verify_render_tier(result, tier, prior=prior_quality)
    except BlenderFailure as error:
        if failure.is_file():
            raise ValueError(json.loads(failure.read_text())['error'] + f' [{scene}]') from error
        raise


def cached_motion(picture, binding):
    evaluation = picture / 'evaluation.json'
    preview = picture / 'motion-preview.mp4'
    manifest = picture / 'motion-inputs.json'
    try:
        record = json.loads(manifest.read_text())
        if (record == {'binding': binding, 'evaluation': filehash(evaluation), 'preview': filehash(preview)}
                and motion_inputs_current({'binding': binding})):
            return dict(json.loads(evaluation.read_text()), binding=binding, preview_sha256=record['preview'])
    except (OSError, ValueError):
        pass


def prepare_motion(scene, args, picture, binding, *, reviewer=None, stats=None):
    # Stage receipt and dynamic preview together. A partial attempt never becomes a cache hit.
    evaluation = picture / 'evaluation.json'
    preview = picture / 'motion-preview.mp4'
    manifest = picture / 'motion-inputs.json'
    motion = cached_motion(picture, binding)
    if stats is not None:
        stats['mechanics_cache_hit'] = motion is not None
    if motion is not None:
        return motion
    with TemporaryDirectory(prefix='preflight-', dir=picture) as folder:
        stage = Path(folder)
        candidate = stage / evaluation.name
        for number in range(2):
            try:
                run_checked_scene(scene, 'preflight', candidate, args, picture, timeout=300, reviewer=reviewer)
                break
            except BlenderFailure as error:
                if number or not retryable_render_failure(error):
                    raise
            except ValueError:
                failure = candidate.with_suffix('.preflight.failure.json')
                if failure.is_file():
                    failure.replace(picture / f'preflight-failure-{uuid4().hex}.json')
                raise
        motion = json.loads(candidate.read_text())
        run(['ffmpeg', '-v', 'error', '-xerror', '-framerate', FPS,
             '-i', stage / 'motion-preview-frames/%05d.jpg', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2',
             '-c:v', 'libx264', '-crf', 16, '-pix_fmt', 'yuv420p', stage / preview.name])
        record = {'binding': binding, 'evaluation': filehash(candidate), 'preview': filehash(stage / preview.name)}
        candidate.replace(evaluation)
        (stage / preview.name).replace(preview)
        writejson(manifest, record)
    return dict(motion, binding=binding, preview_sha256=record['preview'])


def render_graphic(graphic, count, work, *, preview):
    """Render an original explanatory graphic into the same picture track as Blender."""
    seconds = count / FPS
    props = {'title': '', 'width': 1920, 'height': 1080, 'fps': FPS, 'duration': seconds,
             'frameCount': count, 'cues': [],
             'shots': [{'id': 'graphic', 'seconds': seconds, 'graphic': graphic}]}
    key = digest({'props': props, 'preview': preview,
                  'sources': {name: filehash(ROOT / name) for name in VISUAL_SOURCES}})
    output = work / key / 'graphic.mp4'
    if not output.is_file():
        output.parent.mkdir(exist_ok=True)
        props_path = output.parent / 'graphic.json'
        writejson(props_path, props)
        with TemporaryDirectory(dir=output.parent) as staging:
            candidate = Path(staging) / output.name
            render(props_path, candidate, output.parent / 'remotion.log', preview=preview, visual=True)
            video = next(row for row in probe(candidate)['streams'] if row['codec_type'] == 'video')
            size = (960, 540) if preview else (1920, 1080)
            if ((video['width'], video['height']) != size or video['r_frame_rate'] != '30/1'
                    or int(video['nb_frames']) != count):
                raise ValueError('Rendered graphic differs from its authored picture interval')
            candidate.replace(output)
    return output


def recut_picture(episode, reference, count, work, *, stats=None):
    """Use an at-speed interval of an existing original picture render."""
    if type(count) is not int or count < 1:
        raise ValueError('Picture requires a positive frame count')
    source = (episode / reference['path']).resolve()
    if filehash(source) != reference['sha256']:
        raise ValueError(f'Original picture render hash differs: {source}')
    start = reference.get('start_frame', 0)
    if type(start) is not int or start < 0:
        raise ValueError('Picture start_frame must be a nonnegative integer')
    video = next((row for row in probe(source)['streams'] if row['codec_type'] == 'video'), {})
    available = int(video['nb_frames']) if str(video.get('nb_frames', '')).isdigit() else 0
    if ((video.get('width'), video.get('height'), video.get('avg_frame_rate')) != (1920, 1080, '30/1')
            or start + count > available):
        raise ValueError(f'Recut requires a complete 1080p30 frame interval: {source}')
    if start == 0 and count == available:
        if stats is not None:
            stats['picture_cache_hit'] = True
        return source
    key = digest({'picture_sha256': reference['sha256'], 'start_frame': start, 'frames': count})
    target = work / key / 'recut.mp4'
    if target.is_file():
        if stats is not None:
            stats['picture_cache_hit'] = True
        return target
    if stats is not None:
        stats['picture_cache_hit'] = False
    target.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as staging:
        candidate = Path(staging) / target.name
        run(['ffmpeg', '-v', 'error', '-xerror', '-i', source, '-map', '0:v:0',
             '-vf', f'trim=start_frame={start}:end_frame={start + count},setpts=PTS-STARTPTS',
             '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', 16, '-pix_fmt', 'yuv420p', candidate])
        if int(probe(candidate)['streams'][0]['nb_frames']) != count or filehash(source) != reference['sha256']:
            raise ValueError(f'Recut is incomplete or its source changed: {source}')
        candidate.replace(target)
    return target


def encode_shot(frames, count, output, *, preview_step=None, crf=16, retain_frames=False):
    candidate = output.with_suffix('.tmp.mp4')
    consumed = [frames / f'{frame:05}.jpg' for frame in range(0, count, preview_step or 1)]
    if frames.is_symlink() or not all(path.is_file() and not path.is_symlink() for path in consumed):
        raise ValueError(f'Incomplete or aliased picture sequence: {frames}')
    source = ['-framerate', FPS, '-start_number', '0', '-start_number_range', '1',
              '-i', frames / '%05d.jpg']
    if preview_step is not None:
        if sorted(frames.glob('*.jpg')) != consumed:
            raise ValueError(f'Preview requires regular frame samples every {preview_step} frames: {frames}')
        source = ['-framerate', f'{FPS}/{preview_step}', '-pattern_type', 'glob', '-i',
                  frames / '*.jpg', '-vf',
                  f'scale=trunc(iw/2)*2:trunc(ih/2)*2,fps={FPS},tpad=stop_mode=clone:stop={count}']
    run(['ffmpeg', '-v', 'error', '-xerror', '-y', *source,
         '-frames:v', count, '-c:v', 'libx264', '-preset', 'fast', '-crf', crf,
         '-pix_fmt', 'yuv420p', '-movflags', '+faststart', candidate])
    picture = probe(candidate)['streams'][0]
    if ((picture['r_frame_rate'], int(picture['nb_frames'])) != ('30/1', count)
            or (preview_step is None and (picture['width'], picture['height']) != (1920, 1080))):
        raise ValueError(f'Incomplete picture sequence: {frames}')
    run(['ffmpeg', '-v', 'error', '-xerror', '-i', candidate, '-map', '0:v:0', '-f', 'null', '-'])
    candidate.replace(output)
    if not retain_frames:
        cleanup_frame_sequence(frames, consumed)


def cleanup_frame_sequence(frames, consumed):
    for path in consumed:
        try:
            if not path.is_symlink():
                path.unlink(missing_ok=True)
        except OSError as error:
            print(f'Frame cleanup deferred: {error}', file=sys.stderr)
    try:
        if not any(frames.iterdir()):
            frames.rmdir()
    except OSError as error:
        print(f'Frame directory cleanup deferred: {error}', file=sys.stderr)


def subtitle_cues(words, breaks):
    for index, cue in enumerate(words):
        text = cue['text']
        start = cue['start']
        for end, prefix in breaks.get(str(index), []):
            if not prefix or not text.startswith(prefix) or not start < end < cue['end']:
                raise ValueError(f'Invalid subtitle break in {cue["text"]}')
            yield dict(cue, start=start, end=end, text=prefix)
            start = end
            text = text[len(prefix):]
        if not text:
            raise ValueError(f'Subtitle break leaves no text in {cue["text"]}')
        yield dict(cue, start=start, text=text)


def edit_props(edit, pictures, speech, public, asset_prefix, *, measured=None, counts=None):
    shots, cues, labels, clicks = [], [], [], []
    subtitle_positions = edit.get('subtitle_center_y', {})
    subtitle_windows = []
    if measured is None:
        counts = [frames for _, _, frames in speech]
    else:
        master = joint.bound(measured['narration_audio'])
        shutil.copyfile(master, public / 'narration.wav')
        duration = sum(counts) / FPS
        cues = [dict(cue, end=min(cue['end'], duration))
                for cue in joint.cues(measured) if cue['start'] < duration]
    cursor = 0
    for i, (shot, media, frames) in enumerate(zip(edit['shots'], pictures, counts, strict=True)):
        shutil.copyfile(media, public / f'{i}.mp4')
        row = {'id': shot.get('id', f'shot-{i}'), 'seconds': frames / FPS, 'media': f'{asset_prefix}/{i}.mp4'}
        start = cursor / FPS
        if measured is None:
            audio, words, _ = speech[i]
            audio_name = f'{i}{Path(audio).suffix}'
            shutil.copyfile(audio, public / audio_name)
            row['audio'] = f'{asset_prefix}/{audio_name}'
            cues.extend(dict(cue, start=cue['start'] + start, end=cue['end'] + start)
                        for cue in subtitle_cues(words, shot.get('subtitle_breaks', {})))
        else:
            row['mediaStartFrame'] = shot['source_start_frame']
            if 'crop' in shot:
                row['crop'] = shot['crop']
        shots.append(row)
        for first, last, text in shot.get('labels', ()):
            if measured is None:
                left, right = start + first, start + last
            else:
                left = (cursor + math.ceil(first * FPS - 1e-6)) / FPS
                right = (cursor + math.ceil(last * FPS - 1e-6)) / FPS
            if left < right:
                labels.append({'layer': 'part', 'start': left, 'end': right, 'text': text})
        clicks.extend(start + seconds for seconds in shot.get('clicks', ()))
        cursor += frames
        if row['id'] in subtitle_positions:
            subtitle_windows.append((start, cursor / FPS, subtitle_positions[row['id']]))
    for cue in cues:
        # Keep a cue that crosses a cut at the default position for its whole duration.
        for start, end, center in subtitle_windows:
            if start <= cue['start'] and cue['end'] <= end:
                cue['center_y'] = center
                break
    props = {'title': edit['title'], 'width': 1920, 'height': 1080, 'fps': FPS,
             'duration': cursor / FPS, 'frameCount': cursor, 'shots': shots, 'cues': cues,
             'annotations': labels}
    if measured is not None:
        props['narrationTrack'] = f'{asset_prefix}/narration.wav'
    return props, clicks


def compose_ffmpeg(props, output, log, *, preview, formal_crf=17, picture_only=False):
    """Compose authored picture, speech and timed text without browser capture."""
    from PIL import Image, ImageDraw

    from . import text_layout

    width, height = (960, 540) if preview else (1920, 1080)
    style = text_layout.scaled_style(width, height)
    items = [dict(cue, layer='subtitle') for cue in props['cues']] + props['annotations']
    items = [dict(item, box=style[item['layer']]['safe_box']) for item in items]
    for item in items:
        if item['layer'] == 'subtitle' and 'center_y' in item:
            left, top, right, bottom = item['box']
            offset = item['center_y'] * height - (top + bottom) / 2
            item['box'] = [left, top + offset, right, bottom + offset]
    errors = text_layout.validate_layout(items, width=width, height=height, movable_subtitles=True)
    if errors:
        raise ValueError(f'Invalid text layout: {errors}')

    command = ['ffmpeg', '-v', 'error', '-xerror', '-y']
    filters = []
    shots = props['shots']
    master = props.get('narrationTrack')
    size = (f'scale={width}:{height}:force_original_aspect_ratio=decrease,'
            f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=0x223139')
    for index, shot in enumerate(shots):
        frames = round(shot['seconds'] * FPS)
        samples = frames * joint.SAMPLES_PER_FRAME
        source = index if master else 2 * index
        start = shot.get('mediaStartFrame', 0)
        command += ['-i', ROOT / 'remotion/public' / shot['media']]
        crop = video_review.crop_filter(shot.get('crop'))
        filters.append(f'[{source}:v]{crop}{size},setsar=1,trim=start_frame={start}:end_frame={start + frames},'
                       f'setpts=PTS-STARTPTS[v{index}]')
        if not master:
            command += ['-i', ROOT / 'remotion/public' / shot['audio']]
            filters.append(f'[{source + 1}:a]aresample=48000,aformat=channel_layouts=stereo,'
                           f'apad,atrim=end_sample={samples},asetpts=PTS-STARTPTS[a{index}]')
    if master:
        segments = ''.join(f'[v{index}]' for index in range(len(shots)))
        filters.append(f'{segments}concat=n={len(shots)}:v=1:a=0[v0o]')
        if not picture_only:
            command += ['-i', ROOT / 'remotion/public' / master]
            samples = props['frameCount'] * joint.SAMPLES_PER_FRAME
            filters.append(f'[{len(shots)}:a]atrim=end_sample={samples},asetpts=PTS-STARTPTS[voice]')
    else:
        segments = ''.join(f'[v{index}][a{index}]' for index in range(len(shots)))
        filters.append(f'{segments}concat=n={len(shots)}:v=1:a=1[v0o][voice]')
    media_inputs = len(shots) + int(not picture_only) if master else 2 * len(shots)

    with TemporaryDirectory(prefix='mvn-episode-text-') as folder:
        stroke = round(style['stroke_width'])
        for index, item in enumerate(items):
            font = text_layout.measured_font(style[item['layer']]['font_size'], style)
            x0, y0, x1, y1 = font.getbbox(item['text'], stroke_width=stroke)
            label = Image.new('RGBA', (x1 - x0, y1 - y0))
            ImageDraw.Draw(label).text((-x0, -y0), item['text'], font=font, fill=style['fill'],
                                       stroke_width=stroke, stroke_fill=style['stroke'])
            path = Path(folder) / f'{index}.png'
            label.save(path)
            command += ['-i', path]
            left, top, right, bottom = map(round, item['box'])
            x = (left + right - label.width) // 2 if item['layer'] == 'subtitle' else left
            y = (top + bottom - label.height) // 2
            start, end = (math.ceil(item[key] * FPS - 1e-10) for key in ('start', 'end'))
            filters.append(f"[v{index}o][{media_inputs + index}:v]overlay={x}:{y}:"
                           f"enable='between(n,{start},{end - 1})'[v{index + 1}o]")
        audio_args = ['-an'] if picture_only else ['-map', '[voice]', '-c:a', 'aac', '-b:a', '192k']
        run([*command, '-filter_complex_threads', '2', '-filter_complex', ';'.join(filters),
             '-map', f'[v{len(items)}o]', *audio_args, '-c:v', 'libx264', '-preset', 'fast',
             '-crf', '23' if preview else str(formal_crf), '-threads', '4', '-pix_fmt', 'yuv420p',
             '-movflags', '+faststart', output], log)


def v7_loop(bgm, duration):
    """Use the published V7 loop interval and crossfade if the film exceeds the source."""
    catalog = json.loads(V7_CATALOG.read_text())
    if bgm.resolve() != (ROOT / catalog['source']['path']).resolve():
        return None
    joint.bound(catalog['source'])
    with wave.open(str(bgm), 'rb') as music:
        source_samples = music.getnframes()
        if music.getframerate() != joint.SAMPLE_RATE:
            raise ValueError('V7 loop sample positions require 48 kHz PCM')
    samples = round(duration * joint.SAMPLE_RATE)
    if samples <= source_samples:
        return None
    start, stop = catalog['loop_samples']
    overlap = catalog['loop_crossfade_samples']
    if not 0 <= start < stop <= source_samples or not 0 < overlap < stop - start:
        raise ValueError('V7 catalog has an invalid crossfade or loop interval')
    repeats = math.ceil((samples - stop) / (stop - start - overlap))
    return start, stop, overlap, repeats


def mix(picture, bgm, duration, clicks, destination, *, sounds=()):
    # A single measured gain keeps the V7 bed at a consistent level across speech and gaps.
    if duration <= 0:
        raise ValueError('Audio mix needs a positive duration')
    processing = load_profile()['processing']
    source_lufs = float(speech_audio.measure_loudness(bgm, processing)['input_i'])
    if not math.isfinite(source_lufs):
        raise ValueError('Background music is silent')
    gain = -28 - source_lufs
    fade_out = min(.8, duration / 2)
    # Quiet mechanical transients are synthesized for the authored contact frames.
    transient = 'aevalsrc=0.14*sin(2*PI*1530*t)*exp(-85*t):s=48000:d=0.075'
    loop = v7_loop(Path(bgm), duration)
    args = ['ffmpeg', '-v', 'error', '-xerror', '-y', '-i', picture]
    filters = ['[0:a]aformat=sample_rates=48000:channel_layouts=stereo[voice]']
    music_source = '[1:a]'
    if loop:
        start, stop, overlap, repeats = loop
        labels = ''.join(f'[part{index}]' for index in range(repeats + 1))
        filters.append(f'{music_source}asplit={repeats + 1}{labels}')
        filters.append(f'[part0]atrim=end_sample={stop},asetpts=PTS-STARTPTS[bed0]')
        for index in range(1, repeats + 1):
            filters.extend([
                f'[part{index}]atrim=start_sample={start}:end_sample={stop},asetpts=PTS-STARTPTS[tail{index}]',
                f'[bed{index - 1}][tail{index}]acrossfade=ns={overlap}:c1=tri:c2=tri[bed{index}]',
            ])
        music_source = f'[bed{repeats}]'
    else:
        args.extend(['-stream_loop', '-1'])
    args.extend(['-i', bgm])
    filters.append(f'{music_source}atrim=duration={duration},'
                   'aformat=sample_rates=48000:channel_layouts=stereo,'
                   f'volume={gain:.6f}dB,afade=d={min(.45, duration / 2):.6f},'
                   f'afade=t=out:st={duration - fade_out:.6f}:d={fade_out:.6f}[music]')
    buses = ['[voice]', '[music]']
    effects = [(str(round(time * 1000)), transient, None) for time in clicks]
    for cue in sounds:
        delay = f"{cue['start_frame'] * joint.SAMPLES_PER_FRAME}S"
        if 'sample' in cue:
            effects.append((delay, joint.bound(cue['sample']),
                            (cue['end_frame'] - cue['start_frame']) * joint.SAMPLES_PER_FRAME))
            continue
        pitch, decay, scale = FOLEY[cue['kind']]
        seconds = (cue['end_frame'] - cue['start_frame']) / FPS
        partial = 2.003 if cue['kind'] == 'string_strike' else 1.37
        effect = (f'aevalsrc={scale}*(sin(2*PI*{pitch}*t)+0.3*sin(2*PI*{partial*pitch}*t))'
                  f'*exp(-{decay}*t):s=48000:d={seconds:.8f}')
        effects.append((delay, effect, None))
    for i, (delay, effect, limit) in enumerate(effects, start=2):
        args.extend(['-f', 'lavfi', '-i', effect] if limit is None else ['-i', effect])
        trim = f'atrim=end_sample={limit},' if limit is not None else ''
        filters.append(f'[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,'
                       f'{trim}asetpts=PTS-STARTPTS,adelay={delay}:all=1[c{i}]')
        buses.append(f'[c{i}]')
    filters.append(''.join(buses) + f'amix=inputs={len(buses)}:normalize=0,'
                   'alimiter=limit=0.85:level=false:latency=true[out]')
    run([*args, '-filter_complex', ';'.join(filters), '-map', '[out]', '-t', duration,
         '-ar', 48000, '-c:a', 'aac', '-b:a', '192k', destination])
    return dict(policy='constant_gain', source_lufs=source_lufs, gain_db=gain, target_lufs=-28,
                loop=loop)


def mix_joint_cached(voice, bgm, duration, clicks, destination, sounds):
    """A picture-only revision can keep the verified joint-timeline mix."""
    def inputs():
        return {
            'voice': filehash(voice), 'bgm': joint.binding(bgm), 'duration': duration,
            'clicks': clicks, 'sounds': sounds, 'catalog': filehash(V7_CATALOG),
            'processing': load_profile()['processing'], 'ffmpeg': pacing.ffmpeg_identity(),
            'mixer': [inspect.getsource(mix), inspect.getsource(v7_loop), FOLEY, FPS, joint.SAMPLE_RATE,
                      joint.SAMPLES_PER_FRAME], 'loudness': filehash(speech_audio.__file__),
        }

    for cue in sounds:
        if 'sample' in cue:
            joint.bound(cue['sample'])
    key = digest(inputs())
    receipt = destination.with_suffix('.inputs.json')
    try:
        record = json.loads(receipt.read_text())
        if record['key'] == key and record['sha256'] == filehash(destination):
            return dict(record['bed'], cache_hit=True)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    with TemporaryDirectory(dir=destination.parent) as staging:
        candidate = Path(staging) / destination.name
        bed = mix(voice, bgm, duration, clicks, candidate, sounds=sounds)
        for cue in sounds:
            if 'sample' in cue:
                joint.bound(cue['sample'])
        if digest(inputs()) != key:
            raise ValueError('Audio inputs changed during composition')
        staged_receipt = candidate.with_suffix('.inputs.json')
        writejson(staged_receipt, {'key': key, 'sha256': filehash(candidate), 'bed': bed})
        candidate.replace(destination)
        staged_receipt.replace(receipt)
    return dict(bed, cache_hit=False)


def review_export(candidate, episode, edit, pictures, speech, props, public, *, preview, coverage=None,
                  measured=None, document=None):
    motions, sources, audio_hashes, diagnostics = [], [], [], []
    for index, (cut, picture) in enumerate(zip(edit['shots'], pictures, strict=True)):
        reference = cut.get('picture')
        recut = bool(reference and (episode / reference['path']).is_file())
        if recut:
            source = (episode / reference['path']).resolve()
            if filehash(source) != reference['sha256']:
                raise ValueError(f'Recut source changed during production: {source}')
            offset = reference.get('start_frame', 0)
            motion_source = source
        else:
            source, offset = public / f'{index}.mp4', cut.get('source_start_frame', 0)
            motion_source = picture
        record = picture_motion(motion_source, current=True, draft=preview, include_record=True)
        motion = record['motion'] if record else None
        step = record.get('preview_step', 1 if not record.get('draft') else None) if record else None
        if record and step is None:
            # Older draft receipts predate the step field. Verify the cache key
            # against the step used by the original preview entry point.
            step = cut.get('preview_step', edit.get('preview_step', 5))
            if motion_source.parent.name != digest(dict(motion['binding'], preview_step=step)):
                step = None
        diagnostics.append(visual_diagnosis.shot_binding(
            cut, motion, episode, direct=not recut and not offset,
            preview_step=step, crop=cut.get('crop')))
        if 'mechanics' in cut and 'graphic' not in cut and motion is None:
            raise ValueError(f'Shot {index}: the rendered picture or evaluated scene inputs changed')
        motions.append(motion)
        sources.append((source, offset, filehash(source)))
        if filehash(picture) != filehash(public / f'{index}.mp4'):
            raise ValueError(f'Picture changed during composition: {picture}')
        if measured is None:
            audio = speech[index][0]
            sha = filehash(public / f'{index}{Path(audio).suffix}')
            if filehash(audio) != sha:
                raise ValueError(f'Narration changed during composition: {audio}')
            audio_hashes.append(sha)
    if measured is not None:
        sha = filehash(joint.bound(measured['narration_audio']))
        if filehash(public / 'narration.wav') != sha:
            raise ValueError('Continuous narration changed during composition')
        audio_hashes.append(sha)
    findings, cuts = video_review.episode_state_findings(
        edit['shots'], [round(row['seconds'] * FPS) for row in props['shots']],
        motions, episode, coverage=coverage)
    if document is not None:
        findings.extend(video_review.joint_action_findings(document, edit['shots'], motions, episode))
    picture_findings, intervals = [], []
    for index, (cut, motion, (source, offset, sha)) in enumerate(zip(cuts, motions, sources, strict=True)):
        authored = edit['shots'][index].get('mechanics', {})
        first, last = cut['start_frame'], cut['end_frame']
        regions = [None, *authored.get('regions', ())]
        crop = edit['shots'][index].get('crop')
        for region in regions:
            source_region = video_review.compose_region(crop, region)
            picture_findings.extend(video_review.pixel_findings(
                candidate, source, first, last, offset, cut['id'], region=region, source_region=source_region))
        if filehash(source) != sha:
            raise ValueError(f'Picture source changed during final review: {source}')
        if motion and not motion_inputs_current(motion):
            raise ValueError(f"Shot {index}: mechanical scene inputs changed during final review")
        intervals.append(dict(cut, picture_sha256=sha, evaluated_motion=motion,
                              compared_regions=regions, **diagnostics[index]))
    report = {
        'media': {'filename': candidate.name, 'sha256': filehash(candidate)},
        'edit_sha256': digest(edit), 'composition_props_sha256': digest(props),
        'narration_sha256': filehash(episode / edit.get('timeline', edit.get('narration', 'narration.txt'))),
        'audio_sha256': audio_hashes,
        'intervals': intervals, 'preview': preview,
        'technical_status': 'FAIL' if any(
            blocking_finding(row, formal=not preview) for row in findings + picture_findings) else 'PASS',
        'decoded_picture_status': video_review.status(picture_findings),
        'continuous_viewing': 'UNKNOWN', 'perceptual_listening': 'UNKNOWN',
        'independent_acceptance': 'UNKNOWN',
        'findings': findings + picture_findings,
    }
    if edit.get('visual_pipeline') in (2, 3):
        slots = document['plan']['shots'] if document else []
        report['cut_points'] = video_review.episode_cut_points(intervals, slots, picture_findings)
    return report


def assemble(episode, edit, pictures, speech, work, *, preview_shots=None,
             coverage=None, mechanical_plan=None, document=None, measured=None, counts=None,
             production_stats=None, coverage_issues=()):
    public = ROOT / 'remotion/public/cache'
    public.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix='episode-', dir=public) as folder:
        directory = Path(folder)
        props, clicks = edit_props(edit, pictures, speech, directory, f'cache/{directory.name}',
                                   measured=measured, counts=counts)
        props_path = work / 'edit-props.json'
        writejson(props_path, props)
        composition = edit.get('composition', 'remotion')
        if composition not in ('ffmpeg', 'remotion'):
            raise ValueError(f'Unknown episode composition: {composition}')
        intermediate = work / f'{composition}.mp4'
        if composition == 'ffmpeg':
            compose_ffmpeg(props, intermediate, work / 'ffmpeg.log', preview=preview_shots is not None,
                           formal_crf=15 if edit.get('visual_pipeline') in (2, 3) else 17,
                           picture_only=measured is not None)
            video = next(stream for stream in probe(intermediate)['streams'] if stream['codec_type'] == 'video')
            if int(video['nb_frames']) != props['frameCount']:
                raise ValueError('FFmpeg picture frames differ from the authored timeline')
        else:
            render(props_path, intermediate, work / 'remotion.log', visual=True,
                   preview=preview_shots is not None)
        track = work / 'mix.m4a'
        bgm = ROOT / edit['bgm']
        bgm_sha256 = filehash(bgm)
        sounds = [dict(cue, end_frame=min(cue['end_frame'], props['frameCount']))
                  for cue in (document or {}).get('sounds', ()) if cue['start_frame'] < props['frameCount']]
        voice = directory / 'narration.wav' if measured is not None else intermediate
        if measured is None:
            bed = mix(voice, bgm, props['duration'], clicks, track, sounds=sounds)
        else:
            bed = mix_joint_cached(voice, bgm, props['duration'], clicks, track, sounds)
        if filehash(bgm) != bgm_sha256:
            raise ValueError(f'BGM changed during composition: {bgm}')
        output = ROOT / 'output' / episode.name / edit['output']
        if preview_shots is not None:
            output = output.with_stem(f'{output.stem}-preview-{preview_shots}')
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='.export-', dir=output.parent) as staging:
            candidate = Path(staging) / output.name
            mux_picture(intermediate, track, candidate, encoded=True)
            video = joint.validate_rendered_film(candidate, {'frame_count': props['frameCount']})
            audio_sha256 = aac_hash(candidate)
            if audio_sha256 != aac_hash(track):
                raise ValueError('MP4 audio differs from the encoded episode mix')
            review = review_export(candidate, episode, edit, pictures, speech, props, directory,
                                   preview=preview_shots is not None, coverage=coverage, measured=measured,
                                   document=document)
            if document is not None:
                review['timeline'] = {'shots': document['plan']['shots'][:preview_shots],
                                      'actions': [row for row in document['plan']['actions']
                                                  if row['start_frame'] < props['frameCount']],
                                      'speech': props['cues'], 'sounds': sounds}
                review['editing'] = pacing.episode_diagnostics(
                    joint.binding(candidate), document, props['frameCount'], measured, review['intervals'])
                sample_count = props['frameCount'] * joint.SAMPLES_PER_FRAME
                samples, audio = decode_aac(candidate, sample_count)
                playback = [dict(row, end_sample=min(row['end_sample'], sample_count))
                            for row in measured['speech'] if row['start_sample'] < sample_count]
                review['audio_playback'] = dict(audio, sample_peak=max(map(abs, samples)),
                                                narration=playback, bed=bed,
                                                narration_cache_hit=measured.get('cache_hit', False),
                                                engine=measured.get('actual_engine'),
                                                voice_profile_sha256=measured.get('voice_profile_sha256'))
                if measured.get('actual_engine') == ENGINE:
                    voice_profile = load_profile()
                    processing = voice_profile['processing']
                    from .channel_narration import BASIS, specs
                    utterance_plan = measured['plan']
                    utterance_specs = (specs(utterance_plan, voice_profile['channel_narration']['pronunciations'])
                                       if measured.get('synthesis_basis') == BASIS else utterance_plan['narration'])
                    utterances = {spec['id']: spec for spec in utterance_specs}
                    review['audio_playback']['verified_utterances'] = [
                        verified_cosyvoice_sentence(row, speech_audio, processing,
                                                    utterances[row['id']].get('spoken_text', row['text']),
                                                    voice=voice_profile,
                                                    pinned=utterances[row['id']].get('subtitle_audio_sha256')
                                                    == row['audio']['sha256'])
                        for row in measured['speech'] if row['start_sample'] < sample_count
                    ]
                    levels = speech_audio.measure_loudness(candidate, processing)
                    review['audio_playback']['encoded_levels'] = levels
                    if float(levels['input_tp']) > processing['loudness']['true_peak_dbtp']:
                        raise ValueError('Episode AAC exceeds the production narration true-peak ceiling')
            review['bgm_sha256'] = bgm_sha256
            review['aac_packets_sha256'] = audio_sha256
            review['decoded_frame_count'] = int(video['nb_frames'])
            review['findings'].extend(coverage_issues)
            if production_stats is not None:
                review['picture_production'] = production_stats
            block_mechanical_errors(review['findings'], work / 'mechanics-export-failure.json',
                                    formal=preview_shots is None and coverage is not None)
            presentation = (mechanical_plan or {}).get('presentation', {}).get(review['media']['sha256'])
            reviewed_shots = [i for i, row in enumerate(coverage or ())
                              if row and row['kind'] in {'core', 'graphic'}]
            presentation_pass = (bool(reviewed_shots) and isinstance(presentation, dict)
                                 and all(isinstance(presentation.get(str(i)), str) and presentation[str(i)].strip()
                                         for i in reviewed_shots))
            qualified = (preview_shots is None and coverage and all(coverage) and not coverage_issues
                         and presentation_pass)
            review['mechanical_status'] = 'PASS' if qualified else 'UNKNOWN'
            review['mechanical_presentation'] = presentation if presentation_pass else 'UNKNOWN'
            review['mechanical_plan_sha256'] = digest(mechanical_plan) if mechanical_plan else None
            if preview_shots is None and not qualified:
                output = output.with_stem(f'{output.stem}-candidate')
            srt = candidate.with_suffix('.srt')
            srt.write_text('\n'.join(
                f'{i}\n{srt_time(cue["start"])} --> {srt_time(cue["end"])}\n{cue["text"]}\n'
                for i, cue in enumerate(props['cues'], start=1)), encoding='utf-8')
            with lock(ROOT / 'work/episode-locks' / digest(str(output.parent)), wait=True,
                      waiting='Export verified; saving the MP4 and its sidecars'):
                if output.exists() and filehash(output) != review['media']['sha256']:
                    output = output.with_stem(f"{output.stem}-{review['media']['sha256']}")
                review['media']['filename'] = output.name
                if document is not None:
                    review['editing']['media']['path'] = str(output.resolve())
                    if direction := review['editing'].get('direction'):
                        direction['media']['path'] = str(output.resolve())
                receipt = candidate.with_suffix('.mechanics.json')
                writejson(receipt, review)
                srt.replace(output.with_suffix('.srt'))
                candidate.replace(output)
                receipt.replace(output.with_suffix('.mechanics.json'))
    return output


def select_visual_pipeline(episode, edit, *, edit_file='edit.json'):
    if 'visual_pipeline' in edit:
        version = edit['visual_pipeline']
        if type(version) is not int or version not in (1, 2, 3):
            raise ValueError('Unsupported episode visual_pipeline')
        if version != 1:
            return version
    productions = ROOT / 'productions'
    authored_edit = (episode / edit_file).resolve()
    if authored_edit.is_relative_to(productions) and authored_edit.relative_to(productions).as_posix() in LEGACY_NATIVE_EDITS:
        return 1
    return 3


def reference_learning(episode, document):
    """Bind optional observed techniques to the actual joint picture clock."""
    learning = document.get('reference_learning')
    if learning is None:
        return None
    from .viral import validate_directed_analysis, validate_reference_direction, reference_shot_map

    analysis = json.loads(joint.bound(learning['analysis'], root=episode).read_text())
    treatment = json.loads(joint.bound(learning['treatment'], root=episode).read_text())
    validate_directed_analysis(analysis, require_techniques=True)
    validate_reference_direction(treatment, analysis)
    return reference_shot_map(treatment, {
        'timeline': document['plan'],
        'reference_principles': learning['reference_principles'],
    })


def reference_review_template(mapping, output, *, shot_limit=None):
    """Create honest, media-bound placeholders for an actual sensory review."""
    from .viral import validate_reference_effects

    shots = mapping['shots'][:shot_limit]
    shot_ids = {shot['shot_id'] for shot in shots}
    principles = [dict(row, shot_ids=[s for s in row['shot_ids'] if s in shot_ids])
                  for row in mapping['reference_principles']]
    principles = [row for row in principles if row['shot_ids']]
    scoped = dict(reference_principles=principles, shots=shots)
    digest = filehash(output)
    spans = {shot['shot_id']: shot['time_range'] for shot in shots}
    effects = [dict(reference_id=row['reference_id'], technique_id=row['technique_id'],
                    shot_id=shot, time_range=spans[shot], media_sha256=digest,
                    status='UNKNOWN', observation='尚未对实际动态画面进行感知复查',
                    limitation='需要实际观察本媒体及其参考片段')
               for row in principles for shot in row['shot_ids']]
    report = dict(media_sha256=digest, reference_effects=effects)
    validate_reference_effects(scoped, report, digest)
    return report


def shot_coverage(episode, plan, cut, index, script, baseline):
    row, reason = episode_evidence.coverage(episode, plan, cut, index, script)
    if reason != episode_evidence.NO_COVERAGE or index >= len(baseline):
        return row, reason, False
    original = baseline[index]
    visual_fields = {'scene', 'scene_inputs', 'crop', 'render_quality'}
    if any(cut.get(key) != original.get(key) for key in (cut.keys() | original.keys()) - visual_fields):
        return row, reason, False
    # Run the original source-reviewed relations on the revised picture. Its
    # exact presentation still needs a review tied to the new exported media.
    rules, original_reason = episode_evidence.coverage(episode, plan, original, index, script)
    return rules, original_reason or reason, rules is not None


def preview_selection(episode, edit, cuts, document, work, visual_quality, visual_pipeline,
                      shot_ids, time_range, baseline=()):
    """Render the selected pictures on the original shot clock without measuring speech."""
    if document is None:
        counts = [cut.get('frames') for cut in cuts]
        if any(type(count) is not int or count <= 0 for count in counts):
            raise ValueError('Local preview needs a joint timeline or explicit frames in each edit shot')
    else:
        counts = [slot['end_frame'] - slot['start_frame'] for slot in document['plan']['shots']]
    spans = {}
    cursor = 0
    for index, (cut, count) in enumerate(zip(cuts, counts, strict=True)):
        shot_id = cut.get('id', f'shot-{index}')
        if shot_id in spans:
            raise ValueError(f'Duplicate shot ID: {shot_id}')
        spans[shot_id] = (index, cursor, cursor + count)
        cursor += count
    if time_range is not None:
        start, end = time_range
        if not 0 <= start < end <= cursor / FPS:
            raise ValueError('--preview-range must be within the episode picture duration')
        shot_ids = [name for name, (_, first, last) in spans.items()
                    if first / FPS < end and last / FPS > start]
    missing = set(shot_ids) - spans.keys()
    if missing:
        raise ValueError(f"Unknown preview shot IDs: {', '.join(sorted(missing))}")
    selected = {index: (name, first, last) for name, (index, first, last) in spans.items()
                if name in shot_ids}
    if document is not None:
        validate_joint_sources(episode, document, cuts, selected)
    for index, (name, _, _) in selected.items():
        validate_cut_inputs(episode, cuts[index], name, visual_quality, visual_pipeline, local_preview=True)
    stats = {index: {} for index in selected}
    plan = episode_evidence.load(episode)
    coverage = [None] * len(cuts)
    issues = []
    blocks = narration_blocks(episode, edit) if document is None else None
    if blocks is not None and len(blocks) != len(cuts):
        raise ValueError('Without a joint timeline, local preview needs one narration block per edit shot')
    for index, (name, first, last) in selected.items():
        script = blocks[index] if blocks is not None else '\n'.join(
            row['text'] for row in document['plan']['narration']
            if row['start_frame'] < last and row['deadline_frame'] > first)
        coverage[index], reason, _ = shot_coverage(episode, plan, cuts[index], index, script, baseline)
        if reason and reason != episode_evidence.NO_COVERAGE:
            raise ValueError(f'Shot {name}: {reason}')
        if reason:
            issues.append(video_review.finding('mechanical_coverage_unreviewed', first, last, reason,
                                               shot=name, status='UNKNOWN'))
    for name in dict.fromkeys(name for index in selected for name in shot_records(cuts[index])):
        prepare_asset(episode / name)
    pictures = picture_sources(episode, None, work, counts=counts, shots=cuts,
                               preview_step=edit.get('preview_step', 5), coverage=coverage,
                               document=document, visual_quality=visual_quality, indices=selected,
                               stats=stats, findings_path=work / 'preview/local-mechanics-failure.json')
    rows = []
    for index, (name, first, last) in selected.items():
        source = pictures[index]
        cut = cuts[index]
        offset = cut.get('source_start_frame', 0)
        playback = joint.binding(source)
        if offset or cut.get('source_frames', counts[index]) != counts[index] or cut.get('crop'):
            filters = video_review.crop_filter(cut.get('crop'))
            filters += f'trim=start_frame={offset}:end_frame={offset + counts[index]},setpts=PTS-STARTPTS'
            playback = pacing._encode_playback(pacing.opening_analysis(source), work / 'preview/local',
                                              ['-vf', filters])
        rows.append({'id': name, 'frame_range': [first, last], 'picture': playback, **stats[index]})
    report = {'requested_seconds': list(time_range) if time_range is not None else None, 'shots': rows,
              'coverage_issues': issues, 'scope': 'picture only; cut continuity and final audio unchecked'}
    path = work / 'preview' / f'local-{digest(report)}.json'
    video_review.write_report(path, report)
    return path


def produce(episode, *, work_dir=None, env_file=None, edit_file=None, preview_shots=None,
            preview_ids=(), preview_range=None, review_material=None, allow_short=False):
    episode = Path(episode).resolve()
    edit = json.loads((episode / (edit_file or 'edit.json')).read_text(encoding='utf-8'))
    if Path(edit['output']).name != edit['output'] or not edit['output'].endswith('.mp4'):
        raise ValueError('Episode output must be an MP4 filename')
    if 'subtitle_center_y' in edit:
        positions = edit['subtitle_center_y']
        shot_ids = {shot.get('id', f'shot-{i}') for i, shot in enumerate(edit['shots'])}
        if (edit.get('composition') != 'ffmpeg' or not isinstance(positions, dict)
                or positions.keys() - shot_ids or any(type(y) not in (int, float) or not 0 < y < 1
                                                       for y in positions.values())):
            raise ValueError('FFmpeg subtitle_center_y requires shot IDs mapped to fractions of frame height')
    local_preview = bool(preview_ids) or preview_range is not None
    joint_options = {'local_preview': True} if local_preview else {}
    document, cuts = load_joint_edit(episode, edit, **joint_options) if 'timeline' in edit else (None, edit['shots'])
    def check_length(frames):
        if not local_preview and preview_shots is None:
            from .production_contract import FORMAL_DURATION_VERSION, validate_formal_duration
            validate_formal_duration({'formal_duration_version': FORMAL_DURATION_VERSION}, frames / FPS)

    if document is not None:
        check_length(document['plan']['frame_count'])
    elif all(type(cut.get('frames')) is int for cut in cuts):
        check_length(sum(cut['frames'] for cut in cuts))
    check_render_text(cuts)
    if document is not None:
        for utterance in document['plan'].get('narration', ()):
            captions = utterance.get('subtitles') or [
                {'text': utterance.get('subtitle', utterance['text'])}]
            check_render_text({'subtitle': ''.join(caption['text'] for caption in captions)})
    if sum((bool(preview_ids), preview_range is not None, preview_shots is not None)) > 1:
        raise ValueError('Choose one preview selector')
    if review_material and preview_shots != len(cuts):
        raise ValueError('--preview-review-material requires a full --preview-shots preview')
    reference_mapping = (reference_learning(episode, document)
                         if document is not None and not local_preview else None)
    ending_start = edit.get('ending_start_frame')
    if ending_start is not None and (document is None or type(ending_start) is not int
                                     or not 0 <= ending_start < document['plan']['frame_count']):
        raise ValueError('ending_start_frame must locate the final observation on the joint timeline')
    visual_pipeline = select_visual_pipeline(episode, edit, edit_file=edit_file or 'edit.json')
    visual_quality = None
    if visual_pipeline in (2, 3):
        launcher = VISUAL_DEFAULTS_SCRIPT if visual_pipeline == 3 else QUALITY_SCRIPT
        visual_quality = {p.name: filehash(p) for p in (launcher, CINEMATIC_SCRIPT,
                                                       ROOT / 'blender/render_preflight.py')}
    if not local_preview:
        for index, cut in enumerate(cuts[:preview_shots]):
            validate_cut_inputs(episode, cut, cut.get('id', f'shot-{index}'), visual_quality, visual_pipeline)
        if preview_shots is None and cuts and all('graphic' in cut for cut in cuts):
            raise ValueError('An episode needs original 3D shots for its mechanical content')
    if preview_shots is not None and not 1 <= preview_shots <= len(edit['shots']):
        raise ValueError('preview_shots must select a nonempty prefix of the episode')
    if document is None:
        if 'directed_timeline' in edit:
            timeline = joint.read_input_json(episode / edit['directed_timeline'])
            check_render_text(joint.cues(timeline))
        else:
            check_render_text({'narration': narration_blocks(episode, edit)})
    baseline = []
    if document is not None and edit_file not in (None, 'edit.json') and (episode / 'edit.json').is_file():
        original = json.loads((episode / 'edit.json').read_text(encoding='utf-8'))
        if original.get('timeline') == edit['timeline']:
            _, baseline = load_joint_edit(episode, original, local_preview=True)

    def render_into(work, preview_shots):
        assembly = work / 'preview' if preview_shots is not None else work
        assembly.mkdir(exist_ok=True)
        speech = measured = None
        if document is None:
            speech = (load_directed_narration(episode, edit, assembly) if 'directed_timeline' in edit
                      else measure_narration(episode, edit, limit=preview_shots))[:preview_shots]
            counts = [frames for _, _, frames in speech]
            narration = narration_blocks(episode, edit)[:preview_shots]
        else:
            timeline = document['plan']
            slots = timeline['shots'][:preview_shots]
            counts = [slot['end_frame'] - slot['start_frame'] for slot in slots]
            measured = measure_joint_narration(episode, edit, timeline, assembly / 'narration.wav')
            if not measured.get('cache_hit'):
                writejson(assembly / 'narration-timeline.json', measured)
            from .channel_narration import BASIS
            if measured.get('synthesis_basis') == BASIS:
                # Review the authored claims for each picture window. Caption
                # boundaries are measured separately from the recordings.
                narration = ['\n'.join(joint.overlapping_texts(timeline, slot['id'])) for slot in slots]
            else:
                words = measured['speech']
                narration = ['\n'.join(row['text'] for row in words
                                       if row['start_sample'] < slot['end_frame'] * joint.SAMPLES_PER_FRAME
                                       and row['end_sample'] > slot['start_frame'] * joint.SAMPLES_PER_FRAME)
                             for slot in slots]
        check_length(sum(counts))
        selected = dict(edit, shots=cuts[:preview_shots])
        if visual_pipeline == 3:
            selected['visual_pipeline'] = visual_pipeline
        plan = episode_evidence.load(episode)
        coverage = []
        missing = []
        cursor = 0
        for index, (cut, script, frames) in enumerate(zip(selected['shots'], narration, counts, strict=True)):
            row, reason, reviewed_rules = shot_coverage(episode, plan, cut, index, script, baseline)
            coverage.append(row)
            if reason:
                missing.append(dict(video_review.finding(
                    'mechanical_coverage_unreviewed', cursor, cursor + frames, reason,
                    shot=cut.get('id', f'shot-{index}'), status='UNKNOWN'),
                    scope='viewing' if reviewed_rules else 'mechanical'))
            cursor += frames
        step = edit.get('preview_step', 5) if preview_shots is not None else None
        block_mechanical_errors(missing, assembly / 'mechanics-preflight-failure.json',
                                formal=preview_shots is None)
        writejson(assembly / 'timing.json', counts)
        joint_args = {} if document is None else {'counts': counts, 'document': document}
        if visual_quality:
            joint_args['visual_quality'] = visual_quality
        stats = {index: {'id': cut.get('id', f'shot-{index}')} for index, cut in enumerate(selected['shots'])}
        pictures = picture_sources(episode, speech, work, shots=selected['shots'],
                                   preview_step=step, coverage=coverage, stats=stats, **joint_args)
        return assemble(episode, selected, pictures, speech, assembly, preview_shots=preview_shots,
                        coverage=coverage, mechanical_plan=plan,
                        document=document, measured=measured, counts=counts,
                        production_stats=list(stats.values()), coverage_issues=missing)

    def produce_into(work):
        if local_preview:
            return preview_selection(episode, edit, cuts, document, work, visual_quality, visual_pipeline, preview_ids,
                                     preview_range, baseline)
        asset_records = dict.fromkeys(name for shot in cuts[:preview_shots] for name in shot_records(shot))
        asset_results = {name: prepare_asset(episode / name) for name in asset_records}
        if asset_records:
            writejson(work / 'visual-assets.json', asset_results)
        output = render_into(work, preview_shots)
        if reference_mapping is not None:
            review = reference_review_template(reference_mapping, output, shot_limit=preview_shots)
            review_path = output.with_suffix(f".reference-effects-{review['media_sha256']}.json")
            if not review_path.exists():
                writejson(review_path, review)
            else:
                from .viral import validate_reference_effects

                ids = {shot['shot_id'] for shot in reference_mapping['shots'][:preview_shots]}
                rows = [dict(row, shot_ids=[shot for shot in row['shot_ids'] if shot in ids])
                        for row in reference_mapping['reference_principles']]
                scoped = dict(shots=reference_mapping['shots'][:preview_shots],
                              reference_principles=[row for row in rows if row['shot_ids']])
                validate_reference_effects(scoped, json.loads(review_path.read_text()), review['media_sha256'])
        if document is not None and preview_shots == len(cuts) and review_material is not False:
            report = json.loads(output.with_suffix('.mechanics.json').read_text())
            analysis = pacing.producer_preview(
                output, work / 'preview', cut_points=report.get('cut_points'),
                direction=report.get('editing', {}).get('direction'),
                ending_start_frame=ending_start,
            )
            writejson(work / 'preview/audience-analysis.json', analysis)
        return output

    if work_dir is None:
        productions = ROOT / 'productions'
        location = (episode.relative_to(productions) if episode.is_relative_to(productions)
                    else Path('external-episodes') / episode.name / digest(str(episode)))
        work_dir = ROOT / 'work' / location / 'episode'
    work_dir = Path(work_dir).resolve()
    work_dir.mkdir(exist_ok=True, parents=True)
    with lock(work_dir / '.episode.lock', wait=True, waiting='Preparing episode in the same work directory'):
        return produce_into(work_dir)
