"""Append-only evidence for the existing topic register and account decision."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import unicodedata
from urllib.parse import urlsplit

from scripts.common import ROOT, digest

from . import content_experience, douyin_inspiration, feedback, joint_timeline as joint

STORE = ROOT / 'output/operations/topic-discovery/batches'
ARCHIVE = ROOT / 'docs/plans/evidence'
BROWSER = Path('/Users/lmj/.local/bin/ego-browser')
COLLECTOR = ROOT / 'scripts/douyin_topic_discovery.js'
ORIGINS = {'douyin_mobile', 'douyin_demand', 'peer_work', 'account_extension', 'original_exploration', 'other_platform'}


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError('Discovery evidence needs a timestamp')
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError('Discovery timestamps need a timezone')
    return parsed


def signal_id(row):
    key = unicodedata.normalize('NFKC', row['key']).casefold()
    identity = [row['platform'], row['type'], ' '.join(key.split())]
    if row['type'] == 'mobile_inspiration':
        identity.append(row['column'])
    return 'signal-' + digest(identity)[:24]


def read_batch(path):
    from .pacing import text_fields

    batch = json.loads(path.read_text())
    if batch.get('version') != 1:
        raise ValueError('Unsupported discovery batch version')
    recorded = timestamp(batch.get('recorded_at'))
    if not all(isinstance(batch.get(field, []), list) for field in ('signals', 'candidates')):
        raise ValueError('Discovery batch requires lists of signals and candidates')
    ids = set()
    for row in batch.get('signals', []):
        if not text_fields(row, ('key', 'platform', 'type', 'original', 'scope', 'credibility')):
            raise ValueError('Discovery signal needs identity, original wording, scope and credibility')
        stamp = timestamp(row.get('observed_at'))
        if stamp > recorded or (row.get('expires_at') and timestamp(row['expires_at']) < stamp):
            raise ValueError('Invalid discovery observation or expiry time')
        if row['type'] == 'mobile_inspiration':
            douyin_inspiration.validate(row)
        if row.get('url') or row['type'] != 'mobile_inspiration':
            url = urlsplit(row.get('url') or '')
            if url.scheme not in ('https', 'http') or not url.hostname or url.username or url.password:
                raise ValueError('Discovery signal needs its original page or an evidence link')
        if not isinstance(row.get('metrics', {}), dict):
            raise ValueError('Keep platform metrics and UNKNOWN fields in an object')
        if row['type'] == 'peer_work' and row.get('published_at') not in (None, 'UNKNOWN'):
            if timestamp(row['published_at']) > stamp:
                raise ValueError('A peer work cannot be published after its observation')
        if row.get('evidence'):
            joint.bound(row['evidence'], root=path.parent)
            row['evidence']['path'] = str((path.parent / row['evidence']['path']).resolve())
        identity = signal_id(row), stamp
        if identity in ids:
            raise ValueError('Duplicate signal at the same observation time')
        ids.add(identity)

    ids = set()
    for row in batch.get('candidates', []):
        if not text_fields(row, ('id', 'origin', 'audience', 'conversion', 'feasibility', 'disposition')):
            raise ValueError('Record the audience, creative conversion, feasibility and disposition')
        if row['origin'] not in ORIGINS or row['id'] in ids:
            raise ValueError('Invalid source group or duplicate discovery candidate')
        refs = row.get('signal_ids', [])
        if not isinstance(refs, list) or len(set(refs)) != len(refs):
            raise ValueError('Discovery signal references must be unique')
        if not refs and row['origin'] not in {'original_exploration', 'account_extension'}:
            raise ValueError('External candidates need a signal')
        if row.get('topic') and row['topic']['id'] != row['id']:
            raise ValueError('Candidate and register topic IDs differ')
        if copy := row.get('publication'):
            if (not text_fields(copy, ('title', 'body', 'match_reason'))
                    or not isinstance(copy.get('tags'), list)
                    or not all(isinstance(tag, str) and tag.strip() for tag in copy['tags'])
                    or not isinstance(copy.get('mobile_signal_ids'), list)
                    or not set(copy['mobile_signal_ids']) <= set(refs)):
                raise ValueError('Publication copy needs an editorial match and bound mobile topics')
        ids.add(row['id'])
    for row in batch.get('productions', []):
        if not text_fields(row, ('topic', 'format')) or not row.get('timeline') or not row.get('media'):
            raise ValueError('Link a production to its timeline and media')
        if row.get('status', 'in_production') not in {'in_production', 'completed'}:
            raise ValueError('A production batch can record a preview or a formal candidate')
        for field in ('timeline', 'media'):
            source = joint.bound(row[field], root=path.parent)
            row[field]['path'] = str(source.resolve())
    return batch


def import_batch(path, store):
    batch = read_batch(path)
    for row in batch.get('signals', []):
        if row['type'] == 'mobile_inspiration' and row.get('evidence'):
            row['evidence'] = joint.binding(douyin_inspiration.preserve(Path(row['evidence']['path'])))
    target = store / (digest(batch) + '.json')
    if not target.exists():
        content_experience.atomic_write(target, batch)
    return target


def collect(store, now, *, force=False):
    # This is a bounded UI snapshot. Keep the last useful observations even if
    # the current page is unavailable or its visible layout changes.
    from .workflow import lock

    with lock(store / 'browser.lock', wait=True):
        receipt = store / 'browser-latest.json'
        previous = json.loads(receipt.read_text()) if receipt.is_file() else {}
        interval = timedelta(hours=6) if previous.get('status') == 'OBSERVED' else timedelta(minutes=10)
        if previous and not force and now - timestamp(previous['attempted_at']) < interval:
            return previous
        outcome = dict(status='UNAVAILABLE', attempted_at=now.isoformat())
        try:
            if not BROWSER.is_file():
                raise ValueError('ego-browser executable unavailable')
            process = subprocess.run([str(BROWSER), 'nodejs', '-e', COLLECTOR.read_text()],
                                     capture_output=True, text=True, timeout=40)
            if process.returncode:
                # Keep diagnostics local with the collection receipt.
                outcome['diagnostic'] = process.stderr[-1500:]
                raise ValueError(f'ego-browser exited with status {process.returncode}')
            prefix = 'DOUYIN_TOPIC_DISCOVERY '
            payload = next((line[len(prefix):] for line in
                            (process.stdout + '\n' + process.stderr).splitlines()
                            if line.startswith(prefix)), None)
            if payload is None:
                raise ValueError('ego-browser did not return a ranking snapshot')
            batch = json.loads(payload)
            path = store / 'browser-capture.json'
            content_experience.atomic_write(path, batch)
            result = import_batch(path, store)
            outcome.update(status='OBSERVED', batch=str(result), signals=len(batch['signals']))
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            outcome['reason'] = str(error) if isinstance(error, ValueError) else type(error).__name__
        content_experience.atomic_write(receipt, outcome)
        return outcome


def review(store, *, as_of, archive=None):
    observations = defaultdict(dict)
    research = {}
    errors = []
    local = sorted(store.glob('*.json'))
    versioned = sorted(archive.glob('operations-*/topic-discovery*.json')) if archive else []
    for path in [*local, *versioned]:
        if path.stem.startswith('browser-'):
            continue
        try:
            batch = read_batch(path)
            if path.parent == store and path.stem != digest(batch):
                raise ValueError('Discovery batch content differs from its stored identity')
        except (ValueError, OSError, KeyError, TypeError) as error:
            errors.append(dict(path=str(path), reason=str(error)))
            continue
        recorded = timestamp(batch['recorded_at'])
        if recorded > as_of:
            continue
        binding = joint.binding(path)
        for row in batch.get('signals', []):
            stamp = timestamp(row['observed_at'])
            observations[signal_id(row)][stamp] = dict(row, batch=binding)
        for row in batch.get('candidates', []):
            old = research.get(row['id'])
            if old is None or recorded >= timestamp(old['recorded_at']):
                research[row['id']] = dict(row, batch=binding, recorded_at=batch['recorded_at'])
    signals = {}
    versions = {}
    for key, revisions in observations.items():
        history = [row for _, row in sorted(revisions.items())]
        latest = history[-1]
        expires = latest.get('expires_at')
        signals[key] = dict(latest, freshness=('EXPIRED' if expires and timestamp(expires) <= as_of
                                               else 'CURRENT' if expires else 'NO_EXPIRY_RECORDED'),
                            observations=len(history), first_observed_at=history[0]['observed_at'],
                            history=history[:-1])
        versions[key] = revisions
    return signals, research, versions, errors


def recent_douyin_works(signals, *, as_of):
    """Surface dated video observations separately from search demand."""
    works = {}
    for key, row in signals.items():
        if row['platform'] != 'douyin' or row['type'] != 'peer_work' or row['freshness'] == 'EXPIRED':
            continue
        url = urlsplit(row['url'])
        if url.hostname not in {'www.douyin.com', 'douyin.com'} or not url.path.startswith('/video/'):
            continue
        published = row.get('published_at')
        if published in (None, 'UNKNOWN'):
            continue
        age = as_of - timestamp(published)
        if timedelta(0) <= age <= timedelta(days=30):
            works[key] = row
    return works


def provenance(candidate, revisions):
    made = timestamp(candidate['recorded_at'])
    bindings = {}
    for key in candidate.get('signal_ids', []):
        seen = [stamp for stamp in revisions.get(key, {}) if stamp <= made]
        if not seen:
            raise ValueError('Candidate references a signal without an observation at its research time: ' + key)
        bindings[key] = revisions[key][max(seen)]['batch']
    return dict(candidate=candidate['batch'], signals=bindings, origin=candidate['origin'])


def validate_provenance(topic_id, ref, *, root, decided_at):
    candidate_path = joint.bound(ref['candidate'], root=root)
    batch = read_batch(candidate_path)
    made = timestamp(batch['recorded_at'])
    candidate = next((row for row in batch['candidates'] if row['id'] == topic_id), None)
    if (candidate is None or made > timestamp(decided_at) or candidate['origin'] != ref['origin']
            or set(candidate.get('signal_ids', [])) != ref['signals'].keys()):
        raise ValueError('Topic decision does not match the bound discovery research')
    for key, source in ref['signals'].items():
        observed = read_batch(joint.bound(source, root=root))
        if not any(signal_id(row) == key and timestamp(row['observed_at']) <= made
                   for row in observed.get('signals', [])):
            raise ValueError('Bound discovery batch does not contain the referenced signal')


def same_provenance(left, right):
    """Compare verified batches even when an episode retains a portable copy."""
    return bool(left and left['origin'] == right['origin']
                and left['candidate']['sha256'] == right['candidate']['sha256']
                and {key: ref['sha256'] for key, ref in left['signals'].items()}
                == {key: ref['sha256'] for key, ref in right['signals'].items()})


OUTCOME_METRICS = ('views', 'likes', 'comments', 'saves', 'shares',
                   'attributed_followers', 'follows_per_thousand_views')


def outcomes(records, research):
    """Use explicit publication topic IDs and the existing real observation windows."""
    metrics = (*OUTCOME_METRICS, 'nonfan_view_share', 'bounce_2s', 'retention_5s',
               'average_watch_seconds', 'completion_rate', 'search_share',
               'recommendation_share', 'duration_seconds')
    rows = [row for row in records if row.get('topic_id') in research]
    return [
        dict(platform=platform, video_id=video, account_id=account, format=row.get('format'),
             target_age_hours=hour, age_hours=feedback.age_hours(row), observed_at=row['observed_at'],
             topic=row['topic_id'], origin=research[row['topic_id']]['origin'],
             publication_topics=row.get('publication_topics'),
             **{key: row.get(key) for key in metrics})
        for (platform, account, video, hour), row in feedback.observation_windows(rows).items()
    ]


def compare_outcomes(rows):
    cohorts = defaultdict(list)
    for row in rows:
        key = (row['platform'], row['account_id'], row['format'] or 'UNKNOWN', row['target_age_hours'],
               content_experience.duration_group(row['duration_seconds']) or 'UNKNOWN', row['origin'])
        cohorts[key].append(row)
    return [
        dict(platform=platform, account_id=account, format=form, target_age_hours=hour,
             duration_group=duration, origin=origin, posts=len(members),
             metrics=feedback.observed_metrics(members, OUTCOME_METRICS))
        for (platform, account, form, hour, duration, origin), members in sorted(cohorts.items())
    ]


def production_links(store, *, as_of):
    results = {}
    for path in store.glob('*.json'):
        if path.stem.startswith('browser-'):
            continue
        try:
            contents = json.loads(path.read_text())
            if not contents.get('productions'):
                continue
            batch = read_batch(path)
            recorded = timestamp(batch['recorded_at'])
            if path.stem != digest(batch) or recorded > as_of:
                continue
            for row in batch['productions']:
                timeline = Path(row['timeline']['path'])
                document = json.loads(timeline.read_text())
                selection = document['creative']['topic_selection']
                decision = selection['decision']
                discovery = decision['discovery']
                if decision['topic'] != row['topic']:
                    raise ValueError('Production topic differs from the bound timeline')
                source = selection.get('account_evidence')
                evidence_root = joint.bound(source, root=timeline.parent).parent if source else ROOT
                validate_provenance(row['topic'], discovery, root=evidence_root,
                                    decided_at=decision['decided_at'])
                old = results.get(row['topic'])
                if old is None or recorded >= timestamp(old['recorded_at']):
                    results[row['topic']] = dict(row, status=row.get('status', 'in_production'),
                                                 origin=discovery['origin'], recorded_at=batch['recorded_at'],
                                                 candidate_sha256=discovery['candidate']['sha256'])
        except (ValueError, OSError, KeyError, TypeError):
            continue
    return results
