#!/usr/bin/env -S uv run python
"""Lock-aware maintenance of production derivatives and reviewed cache entries."""
import argparse
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import re
import shutil
import os
import subprocess
from contextlib import ExitStack
import sys
import time

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.common import CleanupBusy, ROOT, treebytes, filehash, writejson, digest

REFERENCE_BASES = ('output', 'config', 'docs', 'productions', 'references', 'assets', 'work', 'operations',
                   'scripts', 'mechanical_video_next', 'blender', 'remotion/src', '.agents')
REFERENCE_SUFFIXES = {'.json', '.jsonl', '.md', '.txt', '.log', '.yaml', '.yml',
                      '.py', '.sh', '.toml', '.js', '.jsx', '.ts', '.tsx', '.csv', '.html', '.srt'}
REFERENCE_EXCLUSIONS = {'work/qa-images', 'work/cleanup-reports', 'work/uv-cache', 'work/npm-cache'}

@contextmanager
def production_lock():
    path = ROOT/'work/production.lock'
    if path.parent.is_symlink():
        raise ValueError('Refuse symlink work root')
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError('Refuse symlink production lock')
    with ExitStack() as stack:
        handle = stack.enter_context(path.open('a'))
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise CleanupBusy('Production busy; cleanup skipped') from error
        for other in sorted((ROOT/'work').rglob('*render*.lock')):
            if other.is_symlink():
                raise ValueError('Refuse symlink render lock')
            stream = stack.enter_context(other.open('a'))
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise CleanupBusy('Render busy; cleanup skipped') from error
        yield

def reference_hashes(bases):
    """Stream references with ripgrep; large compiled geometry JSON never enters Python memory."""
    return reference_matches(bases, [r'\b[0-9a-f]{64}\b'])


def reference_matches(bases, patterns, *, literal=False, excluded=()):
    files = []
    for base in bases:
        root = ROOT/base
        if root.is_symlink():
            raise ValueError('Refuse symlink reference root')
        if not root.exists():
            continue
        for directory, subdirs, names in os.walk(root, onerror=_raise_scan_error):
            folder = Path(directory)
            subdirs[:] = [name for name in subdirs
                          if (folder/name).relative_to(ROOT).as_posix() not in REFERENCE_EXCLUSIONS]
            for name in names:
                path = folder/name
                if path.suffix not in REFERENCE_SUFFIXES or path in excluded:
                    continue
                # Mix completion receipts contain their own cache key. External mixing
                # references live in the production's audio direction and output records.
                if name == 'complete.json' and (folder.parent == ROOT/'assets/audio/mixes'
                                                or folder.parent.name == 'audio-mixes'):
                    continue
                if path.is_symlink() and not path.resolve().is_relative_to(ROOT.resolve()):
                    raise ValueError('Refuse external symlink reference')
                if path.is_file():
                    files.append(str(path))
    result = set()
    command = ['rg', '--no-config', '--text', '--no-filename', '--only-matching']
    if literal:
        command.append('--fixed-strings')
    for pattern in patterns:
        command.extend(['-e', pattern])
    for start in range(0, len(files), 128):
        args = command + ['--'] + files[start:start+128]
        process = subprocess.run(args, capture_output=True, text=True)
        if process.returncode not in {0, 1}:
            raise RuntimeError('Reference scan failed; cleanup skipped: ' + process.stderr)
        result.update(process.stdout.splitlines())
    return result


def _raise_scan_error(error):
    raise error


def referenced_keys():
    return reference_hashes(REFERENCE_BASES)

def candidates(older_hours, only_keys=None):
    if older_hours < 0:
        raise ValueError('Age must be nonnegative')
    selected = None if only_keys is None else set(only_keys)
    if selected is not None and any(not re.fullmatch(r'[0-9a-f]{64}', key) for key in selected):
        raise ValueError('Only-key must be a complete lowercase SHA256 cache key')
    root = ROOT/'work/cache'
    if root.is_symlink():
        raise ValueError('Refuse symlink cache root')
    cutoff=time.time()-older_hours*3600
    result=[]
    for parent in (root/'shots', root/'compositions', ROOT/'assets/audio/mixes'):
        if parent.is_symlink(): raise ValueError('Refuse symlink category')
        for folder in parent.glob('*'):
            if folder.is_symlink() or not folder.is_dir(): continue
            if selected is not None and folder.name not in selected: continue
            if any(p.name in {'.lock', '.protected'} for p in folder.rglob('*')): continue
            marker=folder/'complete.json'
            if marker.is_file() and max(marker.stat().st_mtime, (folder/'.last-used').stat().st_mtime if (folder/'.last-used').exists() else 0)<cutoff:
                # Content-addressed folders generated by this pipeline only.
                if len(folder.name)==64 and all(c in '0123456789abcdef' for c in folder.name):
                    if any(p.is_symlink() for p in folder.rglob('*')):
                        raise ValueError('Refuse cache entry containing symlink')
                    result.append(folder)
    if not result:
        return result
    protected = referenced_keys()
    return [folder for folder in result if folder.name not in protected]

def qa_candidates(older_hours=168, *, obsolete_only=False, source_media=None):
    """Only paired compressed images produced by qa_images; all external references pin them."""
    root = ROOT/'work/qa-images'
    if root.is_symlink():
        raise ValueError('Refuse symlink QA cache')
    cutoff = time.time() - older_hours * 3600
    current_code = filehash(Path(__file__).resolve().parents[1]/'mechanical_video_next/qa_images.py')
    result = []
    derived_sources = set()
    for marker in root.glob('*.json'):
        if marker.is_symlink() or not re.fullmatch(r'[0-9a-f]{64}', marker.stem):
            continue
        try:
            data = json.loads(marker.read_text())
            source = Path(data.get('source_path', ''))
            if source.parent == root:
                derived_sources.add(source.stem)
            if source_media is not None and source != source_media:
                continue
            if marker.stat().st_mtime >= cutoff:
                continue
            image = Path(data['qa_path'])
            if image.parent != root or image.stem != marker.stem or image.suffix not in {'.webp', '.jpg'}:
                continue
            if image.is_symlink() or not image.is_file():
                continue
            if image.stat().st_mtime >= cutoff:
                continue
            if obsolete_only:
                code = data.get('code_sha256', '')
                if (not re.fullmatch(r'[0-9a-f]{64}', code) or code == current_code
                        or not source.is_absolute() or not source.resolve().is_relative_to(ROOT.resolve())
                        or source.resolve().is_relative_to(root.resolve())
                        or not source.is_file() or filehash(source) != data['source_sha256']):
                    continue
            if filehash(image) == data['qa_sha256']:
                result.append((marker, image, data['qa_sha256']))
        except (ValueError, KeyError, OSError, TypeError, AttributeError):
            continue
    if not result:
        return []
    refs = referenced_keys() | derived_sources
    return [path for marker, image, digest in result if not {marker.stem, digest} & refs
            for path in (image, marker)]


def verified_publication(receipt, exported):
    """Bind the exact local film to the publication already verified in the topic register."""
    from mechanical_video_next.topic_selection import publication_source

    exported = ROOT / exported
    if (exported.suffix != '.mp4' or exported != exported.resolve() or not exported.is_file()
            or not exported.is_relative_to(ROOT / 'output')):
        raise ValueError('Publication cleanup requires a regular MP4 under output/')
    event = json.loads((ROOT / receipt).read_text())
    register = json.loads((ROOT / 'docs/topics/register.json').read_text())
    uploaded = filehash(exported)
    fields = ('platform', 'video_id', 'title', 'published_at', 'evidence')
    if (not isinstance(event, dict) or event.get('uploaded_sha256') != uploaded
            or not all(isinstance(event.get(key), str) and event[key].strip() for key in fields)):
        raise ValueError('Publication receipt does not match the local MP4')
    evidence = publication_source(event['platform'], event['evidence'], root=ROOT)
    evidence_sha = filehash(evidence)
    for topic in register['topics']:
        if topic['id'] != event.get('topic'):
            continue
        history = topic.get('history', [])
        if (any(row['stage'] in {'formal_candidate', 'revised_candidate'}
                and row.get('media_sha256') == uploaded for row in history)
                and any(row['stage'] == 'published' and row.get('candidate_match') == 'verified'
                        and row.get('uploaded_sha256') == uploaded and row.get('evidence_sha256') == evidence_sha
                        and all(row.get(key) == event[key] for key in fields) for row in history)):
            return exported, uploaded
    raise ValueError('Publication receipt is missing a verified match in the topic register')


def read_review(path):
    if path.is_symlink() or not path.is_file():
        return {}
    try:
        row = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return row if isinstance(row, dict) else {}


def publication_candidates(exported, uploaded, owned):
    if (exported.parent / '.protected').exists():
        return {}
    planned = {path: 'obsolete QA derivative of the published film'
               for path in qa_candidates(obsolete_only=True, source_media=exported)}
    final = read_review(exported.with_suffix('.mechanics.json'))
    if (final.get('media', {}).get('sha256') != uploaded or final.get('preview') is not False
            or final.get('technical_status') != 'PASS'):
        return planned

    # Treat one full preview as evidence. Only remove additional byte-identical copies.
    copies = {}
    for candidate in sorted(exported.parent.glob('*-preview-*.mp4')):
        if candidate.is_symlink() or not candidate.is_file() or candidate == exported:
            continue
        marker = candidate.with_suffix('.mechanics.json')
        review = read_review(marker)
        media = review.get('media', {})
        if (review.get('preview') is True and review.get('technical_status') == 'PASS'
                and review.get('edit_sha256') and review['edit_sha256'] == final.get('edit_sha256')
                and all(review.get(key) in {None, 'UNKNOWN'} for key in (
                    'independent_acceptance', 'continuous_viewing', 'perceptual_listening'))
                and media.get('filename') == candidate.name and media.get('sha256') == filehash(candidate)):
            copies.setdefault(media['sha256'], []).append((candidate, marker))

    duplicates = {sha: entries for sha, entries in copies.items() if len(entries) > 1}
    if duplicates:
        names = [path.name for entries in duplicates.values() for path, _ in entries]
        used = reference_matches((*REFERENCE_BASES, 'work/qa-images'), [*duplicates, *names], literal=True,
                                 excluded={marker for entries in duplicates.values() for _, marker in entries})
        for sha, entries in duplicates.items():
            if sha not in used:
                for candidate, _ in entries[1:]:
                    if candidate.name not in used:
                        planned[candidate] = 'byte-identical duplicate of a retained preview for the published edit'

    picture_hashes = {row.get('picture_sha256') for row in final.get('intervals', [])}
    frames_by_key = {}
    receipts = set()
    for folder in owned.iterdir() if owned.is_dir() else ():
        if (folder.is_symlink() or not re.fullmatch(r'[0-9a-f]{64}', folder.name)
                or any((folder / name).exists() for name in ('.lock', '.protected'))):
            continue
        progress = folder / 'render-progress.json'
        binding = read_review(progress)
        attempt = binding.get('attempt', '')
        media = binding.get('binding', {}).get('media', {})
        shot, count = media.get('shot'), media.get('frames')
        if (not isinstance(attempt, str) or not re.fullmatch(r'blender-[0-9]+-[0-9a-f]{32}', attempt)
                or type(shot) is not int or shot < 0 or type(count) is not int or count < 1
                or binding['binding'].get('step') != 1 or digest(media) != folder.name
                or (folder / attempt).is_symlink()):
            continue
        result = folder / attempt / 'result.json'
        picture = folder / f'shot-{shot}.mp4'
        directory = picture.with_suffix('')
        if (read_review(result).get('status') != 'PASS' or directory.is_symlink() or not directory.is_dir()
                or picture.is_symlink() or not picture.is_file() or filehash(picture) not in picture_hashes):
            continue
        frames = [path for path in directory.glob('*.jpg') if not path.is_symlink() and path.is_file()
                  and re.fullmatch(r'[0-9]{5}', path.stem) and int(path.stem) < count
                  and path.stat().st_mtime_ns <= result.stat().st_mtime_ns]
        if frames:
            frames_by_key[folder.name] = frames
            receipts.update([progress, result, folder / attempt / 'stdout.log', folder / attempt / 'stderr.log'])
    if frames_by_key:
        used = reference_matches((*REFERENCE_BASES, 'work/qa-images'), [r'\b[0-9a-f]{64}\b'], excluded=receipts)
        for key, frames in frames_by_key.items():
            if key not in used:
                local_names = reference_matches(((owned / key).relative_to(ROOT),),
                                                [r'\b[0-9]{5}\.jpg\b'], excluded=receipts)
                planned.update({path: 'consumed temporary frame with retained verified shot and film'
                                for path in frames if path.name not in local_names and filehash(path) not in used})
    return planned


def cleanup(older_hours=720, apply=False, only_keys=None, task=None, pressure=False, *, automatic=False,
            publication_receipt=None, exported=None, work_dir=None):
    """Serialize with production and retain locks, handoff references and failed work."""
    rows = []
    if automatic and publication_receipt is None and exported is None and work_dir is None:
        return rows
    if (publication_receipt is not None or exported is not None or work_dir is not None) and (
            not automatic or publication_receipt is None or exported is None):
        raise ValueError('Use automatic cleanup with both a publication receipt and its local MP4')
    with production_lock(), ExitStack() as locks:
        planned = [] if automatic else candidates(older_hours, only_keys)
        reasons = {}
        if automatic:
            from mechanical_video_next.workflow import lock

            exported, uploaded = verified_publication(publication_receipt, exported)
            owned = ROOT / work_dir if work_dir else (
                ROOT / 'work' / exported.parent.relative_to(ROOT / 'output') / 'episode')
            if owned != owned.resolve() or not owned.is_relative_to(ROOT / 'work') or owned == ROOT / 'work':
                raise ValueError('Publication cleanup work directory must be below work/')
            if owned.is_dir():
                if (owned / '.episode.lock').is_symlink():
                    raise ValueError('Refuse symlink episode lock')
                locks.enter_context(lock(owned / '.episode.lock'))
            output_lock = ROOT / 'work/episode-locks' / digest(str(exported.parent))
            if output_lock.is_symlink() or output_lock.parent.is_symlink():
                raise ValueError('Refuse symlink export lock')
            locks.enter_context(lock(output_lock))
            reasons = publication_candidates(exported, uploaded, owned)
            planned = list(reasons)
        elif only_keys is None:
            planned += qa_candidates()
        # Legacy entries have no reliable task ownership: task filtering must fail closed.
        if task is not None:
            planned = [p for p in planned if p.is_dir() and (p/'ownership.json').is_file() and json.loads((p/'ownership.json').read_text()).get('task_id') == task]
        if planned and (ROOT/'.git').exists():
            tracked = subprocess.check_output(
                ['git', 'ls-files', '-z'], cwd=ROOT)
            protected = {Path(os.fsdecode(name)) for name in tracked.split(b'\0') if name}
            tracked_parents = {parent for entry in protected for parent in entry.parents}
            # A tracked QA receipt also pins its same-key image, and vice versa.
            protected_qa = {p.stem for p in protected if p.parent == Path('work/qa-images')}
            planned = [p for p in planned if
                       p.relative_to(ROOT) not in protected
                       and p.relative_to(ROOT) not in tracked_parents
                       and not (p.parent == ROOT/'work/qa-images' and p.stem in protected_qa)]
        if pressure:
            planned.sort(key=lambda p: (0 if p.suffix in {'.webp', '.jpg', '.json'} else 1, -(treebytes(p) if p.is_dir() else p.stat().st_size)))
        # Recheck symlinks immediately before the deletion plan is persisted.
        for p in planned:
            if p.is_symlink() or any((ROOT/parent).is_symlink() for parent in p.relative_to(ROOT).parents):
                raise ValueError('Refuse symlink ancestor')
        if automatic and planned and filehash(exported) != uploaded:
            raise ValueError('Published local MP4 changed during cleanup planning')
        audit = ROOT/'work/cleanup-reports'/str(time.time_ns())
        save_audit = apply and bool(planned)
        if save_audit:
            audit.mkdir(parents=True)
            (audit/'plan.json').write_text(json.dumps([str(p.relative_to(ROOT)) for p in planned]))
            if automatic:
                writejson(audit/'publication.json', {'receipt': str(publication_receipt),
                                                    'export': str(exported), 'uploaded_sha256': uploaded})
        for p in planned:
            row = {'path':str(p.relative_to(ROOT)), 'bytes':(treebytes(p) if p.is_dir() else p.stat().st_size), 'delete':False, 'reason':reasons.get(p, 'unreferenced completed regenerable cache'), 'lifecycle':('OBSOLETE' if automatic else 'REUSABLE')}
            if apply:
                row['deleted_bytes'] = 0
                row['deleted_files'] = 0
                try:
                    if p.parent == ROOT/'assets/audio/mixes':
                        with (p.parent / (p.name + '.lock')).open('a') as handle:
                            try:
                                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                            except BlockingIOError:
                                continue
                            if ((p/'.last-used').is_file() and
                                    (p/'.last-used').stat().st_mtime >= time.time() - older_hours * 3600):
                                continue
                            if p.name in referenced_keys():
                                continue
                            if any(path.is_symlink() for path in p.rglob('*')):
                                raise ValueError('Refuse cache entry containing symlink')
                            files = sum(file.is_file() for file in p.rglob('*'))
                            shutil.rmtree(p)
                            row.update(delete=True, deleted_files=files, deleted_bytes=row['bytes'])
                            rows.append(row)
                            if save_audit:
                                (audit/'result.json').write_text(json.dumps(rows, indent=2))
                            continue
                    owned = sorted(p.rglob('*')) if p.is_dir() else [p]
                    for file in owned:
                        if file.is_symlink():
                            raise ValueError('Refuse symlink during deletion')
                        if file.is_file():
                            size = file.stat().st_size
                            file.unlink()
                            row['deleted_bytes'] += size
                            row['deleted_files'] += 1
                    if p.is_dir():
                        for directory in sorted((f for f in owned if f.is_dir()), key=lambda f:len(f.parts), reverse=True):
                            directory.rmdir()
                        p.rmdir()
                    row['delete'] = True
                except (OSError, ValueError) as exc:
                    row['error'] = str(exc)
            rows.append(row)
            if save_audit:
                (audit/'result.json').write_text(json.dumps(rows, indent=2))
    return rows

def retain_composition_export(folder, exported, *, remove_duplicate=False, apply=True):
    """Keep a decoded export as the cache source; caller owns production lock."""
    folder, exported = Path(folder), Path(exported)
    parent = ROOT/'work/cache/compositions'
    if (folder.is_symlink() or folder.parent.resolve() != parent.resolve()
            or not re.fullmatch(r'[0-9a-f]{64}', folder.name)
            or any(p.is_symlink() for p in (ROOT/'work', ROOT/'work/cache', parent))):
        raise ValueError('Expected an owned composition cache directory')
    if (exported.is_symlink() or not exported.is_file()
            or not exported.resolve().is_relative_to((ROOT/'output').resolve())
            or any(p.is_symlink() for p in exported.parents if p.is_relative_to(ROOT))):
        raise ValueError('Expected a regular protected output file')
    props = folder/'props.json'
    if props.is_symlink() or not props.is_file():
        raise ValueError('Composition props missing or unsafe')
    digest = filehash(exported)
    duplicate = folder/'video.mp4'
    size = 0
    if remove_duplicate:
        marker = json.loads((folder/'complete.json').read_text())
        if (duplicate.is_symlink() or not duplicate.is_file()
                or marker.get('video.mp4') != digest or filehash(duplicate) != digest):
            raise ValueError('Composition copy differs from the protected export; preserve evidence')
        size = duplicate.stat().st_size
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(exported), '-f', 'null', '-'],
                   check=True, capture_output=True)
    receipt = dict(schema_version=1, media=dict(path=str(exported.resolve()), sha256=digest),
                   props=dict(path=str(props.resolve()), sha256=filehash(props)), decode='PASS')
    result = dict(path=str(folder.relative_to(ROOT)), kind='verified_composition_export',
                  preserved_export=receipt['media'], candidate_bytes=size, bytes=size,
                  deleted_bytes=0, deleted_files=0, delete=False)
    if apply:
        writejson(folder/'external-media.json', receipt)
        if remove_duplicate:
            duplicate.unlink()
            result.update(deleted_bytes=size, deleted_files=1, delete=True)
        if remove_duplicate:
            audit = ROOT/'work/cleanup-reports'/str(time.time_ns())
            writejson(audit/'composition-export.json', result)
    return result


def retain_shot_export(folder, exported, *, apply=False):
    """Remove only an identical decoded native-shot duplicate; caller owns lock.

    Keep all scene/input/check/failure evidence. A missing cached MP4 is a normal
    future cache miss, not a claim that the original renderer can reuse an absent
    file. The protected export remains the authoritative delivered source clip.
    """
    folder, exported = Path(folder).absolute(), Path(exported).absolute()
    parent = ROOT/'work/cache/shots'
    if (folder.is_symlink() or folder.parent.resolve()!=parent.resolve()
            or not re.fullmatch(r'[0-9a-f]{64}',folder.name)
            or any(p.is_symlink() for p in (ROOT/'work',ROOT/'work/cache',parent))
            or any(p.is_symlink() for p in folder.rglob('*'))):
        raise ValueError('Expected an owned regular native-shot cache')
    if (exported.is_symlink() or not exported.is_file()
            or not exported.resolve().is_relative_to((ROOT/'output').resolve())
            or any(p.is_symlink() for p in exported.parents if p.is_relative_to(ROOT))):
        raise ValueError('Expected a regular protected output export')
    marker=json.loads((folder/'complete.json').read_text())
    duplicate=folder/'media.mp4'
    digest=filehash(exported)
    if not duplicate.is_file() or marker.get('media.mp4')!=digest or filehash(duplicate)!=digest:
        raise ValueError('Native-shot duplicate differs; preserve all evidence')
    checks=folder/'checks.json'
    if marker.get('checks.json')!=filehash(checks):
        raise ValueError('Native-shot checks changed')
    native=json.loads(checks.read_text())
    for key in ('source_shot','scene_artifact'):
        binding=native[key]
        if not Path(binding['path']).is_file() or filehash(binding['path'])!=binding['sha256']:
            raise ValueError('Native scene/input must remain intact')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(exported),'-f','null','-'],check=True,capture_output=True)
    size=duplicate.stat().st_size
    result=dict(path=str(folder.relative_to(ROOT)),kind='verified_native_shot_export',
                preserved_export=dict(path=str(exported.resolve()),sha256=digest),
                checks=dict(path=str(checks),sha256=filehash(checks)),decode='PASS',
                bytes=size,deleted_bytes=0,delete=False,cache_reuse=False)
    if apply:
        writejson(folder/'export-archive.json',result)
        duplicate.unlink()
        result.update(deleted_bytes=size,delete=True)
        writejson(ROOT/'work/cleanup-reports'/str(time.time_ns())/'shot-export.json',result)
    return result


def cleanup_npm_cache(apply=False):
    """Explicitly clear disposable npm download data, never installed modules."""
    target = ROOT/'work/npm-cache'
    with production_lock():
        if target.is_symlink() or any(p.is_symlink() for p in target.rglob('*')):
            raise ValueError('Refuse npm cache containing symlink')
        row = {'path': str(target.relative_to(ROOT)), 'bytes': treebytes(target),
               'delete': apply, 'kind': 'regenerable_npm_download_cache'}
        if apply and target.exists():
            shutil.rmtree(target)
        return [row]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--older-hours',type=float,default=720)
    ap.add_argument('--apply',action='store_true',help='Apply to reviewed --only-key entries or an explicit cache operation')
    ap.add_argument('--auto',action='store_true',help='Clean proven derivatives of an exact verified publication')
    ap.add_argument('--npm-cache-only', action='store_true',
                    help='Explicit disposable npm download cache only; leaves node_modules and media intact')
    ap.add_argument('--archive-composition', help='Cache key whose exact decoded export replaces its duplicate video')
    ap.add_argument('--export', type=Path, help='Protected identical MP4 under output/')
    ap.add_argument('--publication-receipt', type=Path, help='Publication receipt recorded in the topic register')
    ap.add_argument('--work-dir', type=Path, help='Existing episode work directory for publication cleanup')
    ap.add_argument('--only-key', action='append', default=None,
                    help='Restrict eligible entries to this SHA256 key; repeat for multiple keys. Age, completion, locks, protections and references still apply')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--task')
    ap.add_argument('--expired', action='store_true')
    ap.add_argument('--pressure', action='store_true')
    ap.add_argument('--report', action='store_true')
    args=ap.parse_args()
    if args.older_hours<0: ap.error('Age must be nonnegative')
    if args.auto and (args.only_key or args.task or args.archive_composition or args.npm_cache_only):
        ap.error('--auto cannot be combined with an explicit cache selection')
    if (args.publication_receipt or args.work_dir or (args.auto and args.export)) and (
            not args.auto or not args.publication_receipt or not args.export):
        ap.error('Publication cleanup requires --auto --publication-receipt RECEIPT --export MP4')
    if args.apply and not (args.dry_run or args.auto or args.only_key or args.archive_composition or args.npm_cache_only):
        ap.error('Review a dry run, then select confirmed obsolete entries with --only-key or use --auto')
    try:
        if args.archive_composition:
            if not args.export:
                ap.error('--archive-composition requires --export')
            with production_lock():
                rows = [retain_composition_export(ROOT/'work/cache/compositions'/args.archive_composition,
                        args.export, remove_duplicate=True, apply=args.apply and not args.dry_run)]
        else:
            rows = (cleanup_npm_cache(args.apply and not args.dry_run) if args.npm_cache_only else
                    cleanup(args.older_hours, (args.apply or args.auto) and not args.dry_run,
                            args.only_key, args.task, args.pressure, automatic=args.auto,
                            publication_receipt=args.publication_receipt, exported=args.export if args.auto else None,
                            work_dir=args.work_dir))
    except (RuntimeError, OSError, ValueError, KeyError, TypeError) as exc:
        if not args.auto and not isinstance(exc, RuntimeError):
            raise
        print(json.dumps({'status':'SKIPPED', 'reason':str(exc), 'deleted_bytes':0}))
        return
    if args.report:
        status = ('SKIPPED' if args.auto and not args.publication_receipt
                  else 'APPLIED' if (args.apply or args.auto) and not args.dry_run else 'DRY_RUN')
        print(json.dumps({'status':status,
                          'candidates':len(rows), 'candidate_bytes':sum(r['bytes'] for r in rows),
                          'deleted_bytes':sum(r.get('deleted_bytes', 0) for r in rows),
                          'failures':[r for r in rows if 'error' in r]}))
    for row in rows:
        print(json.dumps(row))

if __name__=='__main__': main()
