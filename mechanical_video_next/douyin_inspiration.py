"""Recognized mobile observations and the Producer's screenshot inbox."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from scripts.common import ROOT, filehash

INBOX = ROOT / 'output/operations/topic-discovery/inbox'
ARCHIVE = INBOX.parent / 'screenshots'
IMAGE_TYPES = {'.jpg', '.jpeg', '.png', '.webp', '.heic'}
LABELS = {'高热播放', '高热涨粉', '高热点赞'}


def validate(row):
    from .pacing import text_fields

    if row['platform'] != 'douyin' or not text_fields(row, ('column', 'observation_basis')):
        raise ValueError('Mobile inspiration needs the visible column and observation basis')
    metrics = row.get('metrics', {})
    if not isinstance(metrics, dict):
        raise ValueError('Mobile inspiration metrics must be an object')
    labels = metrics.get('recommendation_labels', [])
    if (not isinstance(labels, list) or not all(isinstance(label, str) and label in LABELS for label in labels)
            or len(set(labels)) != len(labels)):
        raise ValueError('Preserve the visible recommendation labels')
    for field in ('works', 'participants', 'rank'):
        value = metrics.get(field)
        if value not in (None, 'UNKNOWN') and (type(value) is not int or value < (1 if field == 'rank' else 0)):
            raise ValueError(f'Mobile {field} needs an exact count or UNKNOWN')
    for field in ('views', 'attributed_followers', 'likes', 'growth', 'search_volume'):
        if metrics.get(field) not in (None, 'UNKNOWN'):
            raise ValueError('Recommendation labels cannot supply numeric performance')
    if row['observation_basis'] == 'screenshot':
        if not row.get('evidence'):
            raise ValueError('Screenshot observations require a bound screenshot')
    elif row['observation_basis'] != 'user_transcription' or row.get('evidence'):
        raise ValueError('Use a screenshot binding or identify a user transcription')


def preserve(path):
    """Store the exact screenshot bytes, including screenshots provided in chat."""
    if path.suffix.lower() not in IMAGE_TYPES:
        raise ValueError(f'Unsupported screenshot type: {path.suffix}')
    source_hash = filehash(path)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    target = ARCHIVE / (source_hash + path.suffix.lower())
    if target.is_file() and filehash(target) == source_hash:
        return target
    data = path.read_bytes()
    from hashlib import sha256

    if sha256(data).hexdigest() != source_hash:
        raise ValueError('Screenshot changed while copying')
    with NamedTemporaryFile(dir=ARCHIVE, delete=False) as temporary:
        temp = Path(temporary.name)
        try:
            temporary.write(data)
            temporary.close()
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)
    return target


def queue(recognized, *, folders=(), received=()):
    pending = {}
    errors = []
    shared = os.environ.get('MECHANICAL_DOUYIN_INBOX')
    folders = [INBOX, *folders] + ([Path(shared).expanduser()] if shared else [])
    sources = [*received]
    for folder in folders:
        try:
            sources.extend(path for path in sorted(folder.iterdir()) if path.suffix.lower() in IMAGE_TYPES)
        except FileNotFoundError:
            if folder != INBOX:
                errors.append(dict(path=str(folder), reason='Screenshot directory unavailable'))
        except OSError as error:
            errors.append(dict(path=str(folder), reason=str(error)))
    if ARCHIVE.is_dir():
        sources.extend(path for path in ARCHIVE.iterdir() if path.suffix.lower() in IMAGE_TYPES)
    for source in sources:
        try:
            archived = preserve(source)
        except (ValueError, OSError) as error:
            errors.append(dict(path=str(source), reason=str(error)))
            continue
        if archived.stem not in recognized:
            pending.setdefault(archived.stem, dict(path=str(archived), sha256=archived.stem))
    return dict(pending=list(pending.values()), errors=errors,
                producer_next='Use Codex vision to read pending screenshots and import the observed rows.'
                if pending else 'Reuse recognized observations. Capture dates remain as recorded.')


def publication(candidate, signals):
    if not candidate or not (copy := candidate.get('publication')):
        return None
    matches = []
    for key in copy['mobile_signal_ids']:
        signal = signals.get(key)
        if signal and signal['type'] == 'mobile_inspiration' and signal['freshness'] == 'CURRENT':
            matches.append(dict(topic=signal['original'], observed_at=signal['observed_at'],
                                observation_basis=signal['observation_basis']))
    if matches:
        return dict(title=copy['title'], body=copy['body'], tags=copy['tags'],
                    match_reason=copy['match_reason'], mobile_topics=matches)
    return None
