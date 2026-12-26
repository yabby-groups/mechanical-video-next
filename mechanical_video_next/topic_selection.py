"""Review the channel's topic register and its observed publication mix."""

from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
import json
from pathlib import Path
import re
from statistics import median
import unicodedata
from zoneinfo import ZoneInfo

from scripts.common import ROOT

from . import (content_experience, douyin_inspiration, feedback, operations_archive, product_research,
               reference_library, topic_discovery)
from .workflow import filehash

REGISTER = Path('docs/topics/register.json')
OBSERVATIONS = Path('output/creation-upgrade/operations-observations.json')
ACCOUNT_EVIDENCE = Path('output/audience-selection/latest.json')
ACCOUNT_EVIDENCE_VERSION = 3
PRIMARY_PLATFORM = 'douyin'
PORTFOLIO_ROLES = {'core', 'adjacent', 'exploration'}
ACTIVE = {'candidate', 'researching', 'selected'}
STATUSES = ACTIVE | {'in_production', 'completed', 'published', 'deferred'}
DIMENSIONS = ('applications', 'principles')
METRICS = ('views', 'bounce_2s', 'retention_5s', 'average_watch_seconds', 'completion_rate',
           'likes', 'comments', 'saves', 'shares', 'attributed_followers')
CHANNEL_TIMEZONE = ZoneInfo('Asia/Shanghai')


def add_arguments(parser):
    parser.add_argument('--operations-brief', action='store_true',
                        help='Print current platform data, issues, creative lessons and recent discovery only')
    parser.add_argument('--topic-register', type=Path, help='Use a different topic register')
    parser.add_argument('--observations', type=Path, action='append',
                        help='Read a feedback JSON export. Repeat to combine snapshots')
    parser.add_argument('--as-of', type=date.fromisoformat,
                        help='Last calendar day in the portfolio comparison (YYYY-MM-DD)')
    parser.add_argument('--account-evidence', type=Path,
                        help='Versioned local account evidence and editorial selection')
    parser.add_argument('--content-experience', type=Path, help='Use a different local operations store')
    parser.add_argument('--discovery-input', type=Path, action='append',
                        help='Append a local research or observation batch. Repeat to import more than one.')
    parser.add_argument('--offline-discovery', action='store_true',
                        help='Review saved discovery evidence without opening the browser')
    parser.add_argument('--update-topic-register', action='store_true',
                        help='Register an evidenced new production or append its verified media revision')
    parser.add_argument('--publication-receipt', type=Path, action='append',
                        help='Record a verified publication for an existing topic')
    parser.add_argument('--refresh-discovery', action='store_true',
                        help='Refresh the Douyin browser observations now')
    parser.add_argument('--mobile-inbox', action='append', type=Path,
                        help='Also check an existing local or shared screenshot directory')
    parser.add_argument('--mobile-screenshot', action='append', type=Path,
                        help='Queue a screenshot provided in this conversation')


def normalized(name):
    return ''.join(c for c in unicodedata.normalize('NFKC', name).casefold() if c.isalnum())


def names_for(topics):
    names = defaultdict(set)
    for topic in topics.values():
        for name in [topic['id'], topic['name'], *topic.get('aliases', [])]:
            if key := normalized(name):
                names[key].add(topic['id'])
    return names


def name_matches(name, names):
    key = normalized(name)
    if key in names:
        return names[key]
    matches = [(len(alias), ids) for alias, ids in names.items() if len(alias) >= 4 and alias in key]
    if not matches and len(key) >= 4:
        return {topic_id for alias, ids in names.items() if key in alias for topic_id in ids}
    longest = max((length for length, _ in matches), default=0)
    return {topic_id for length, ids in matches if length == longest for topic_id in ids}


def load_register(path):
    register = json.loads(path.read_text())
    return register, validate_register(register)


def validate_register(register):
    if register.get('version') != 1:
        raise ValueError('Unsupported topic register version')
    topics = {row['id']: row for row in register['topics']}
    if len(topics) != len(register['topics']):
        raise ValueError('Duplicate topic IDs')
    sources = register['sources']
    for topic in topics.values():
        if topic['status'] not in STATUSES:
            raise ValueError(f"{topic['id']} has an invalid status")
        for dimension in DIMENSIONS:
            labels = topic[dimension]
            if not labels or len(set(labels)) != len(labels) or set(labels) - set(register[dimension]):
                raise ValueError(f"{topic['id']} has invalid {dimension}")
        related = [row['topic'] for row in topic.get('similar', [])]
        if topic['id'] in related or set(related) - topics.keys():
            raise ValueError(f"{topic['id']} has invalid history links")
        if set(topic['sources']) - sources.keys():
            raise ValueError(f"{topic['id']} has unknown evidence sources")
    future = register['future']
    if len(future) != len(set(future)) or set(future) - topics.keys():
        raise ValueError('The candidate list contains duplicate or unknown topic IDs')
    return topics


def merge_discovery(register, topics, research, signals, revisions):
    """Apply reviewed discoveries as local additions to the same register."""
    known = names_for(topics)
    linked = {}
    sources = register['sources']
    for key, candidate in research.items():
        if key in topics:
            linked[key] = candidate
            continue
        if not (topic := candidate.get('topic')):
            raise ValueError('A new candidate needs its register entry: ' + key)
        topic_names = [topic['name'], *topic.get('aliases', [])]
        matches = set().union(*(known.get(normalized(name), set()) for name in topic_names))
        comparisons = compare_history(topic, topics.values())
        increment = {row['topic'] for row in comparisons if row['comparison']
                     and row['comparison'].get('new_value', '').strip()}
        duplicates = {row['topic'] for row in comparisons
                      if row['same_question'] or row['same_causal_mechanism']}
        duplicates.update(matches - increment)
        if duplicates:
            candidate['duplicate_of'] = sorted(duplicates)
            continue
        refs = topic_discovery.provenance(candidate, revisions)['signals']
        for ref in refs:
            signal = signals[ref]
            sources[ref] = dict(kind='url' if signal.get('url') else 'local',
                                title=signal['original'],
                                location=signal.get('url') or signal['batch']['path'],
                                finding=signal['scope'])
        topic = dict(topic, sources=list(dict.fromkeys([*topic.get('sources', []), *refs])))
        register['topics'].append(topic)
        register['future'].append(key)
        linked[key] = candidate
        for name in [key, *topic_names]:
            known[normalized(name)].add(key)
    return validate_register(register), linked


def compare_history(topic, history):
    """Surface written comparisons and possible matches for a Producer to judge."""
    annotated = {row['topic']: row for row in topic.get('similar', [])}
    results = []
    for previous in history:
        if previous['id'] == topic.get('id'):
            continue
        entry = annotated.get(previous['id'])
        shared = sorted(set(previous['principles']) & set(topic.get('principles', [])) - {'UNKNOWN'})
        previous_visual = previous.get('previous_visual', previous.get('first_discovery', 'UNKNOWN'))
        same_question = normalized(previous['question']) == normalized(topic['question'])
        same_visual = (previous_visual != 'UNKNOWN' and previous_visual ==
                       topic.get('first_discovery', topic.get('previous_visual')))
        same_cause = bool(previous.get('causal_mechanism') and
                          normalized(previous['causal_mechanism']) ==
                          normalized(topic.get('causal_mechanism', '')))
        same_machine = bool(previous.get('machine_family') and
                            previous['machine_family'] == topic.get('machine_family'))
        shared_knowledge = sorted(set(previous.get('depth', [])) & set(topic.get('depth', [])))
        if entry or shared or same_question or same_visual or same_cause or same_machine or shared_knowledge:
            results.append(dict(topic=previous['id'], name=previous['name'], status=previous['status'],
                                shared_principles=shared, previous_question=previous['question'],
                                previous_visual=previous_visual, same_question=same_question,
                                same_visual=same_visual, shared_knowledge=shared_knowledge,
                                same_causal_mechanism=same_cause, same_machine_family=same_machine,
                                history=previous.get('history', []), comparison=entry))
    return sorted(results, key=lambda row: (row['comparison'] is None, row['topic']))


def register_new_productions(persisted, register, linked, links):
    """Promote only a candidate bound to an actual local preview or completed cut."""
    existing = validate_register(persisted)
    for topic in register['topics']:
        key = topic['id']
        if key in existing or key not in links or key not in linked:
            continue
        candidate = linked[key]
        if candidate['batch']['sha256'] != links[key].get('candidate_sha256'):
            continue
        for ref in topic['sources']:
            source = dict(register['sources'][ref])
            if source.get('kind') == 'local' and Path(source['location']).is_absolute():
                local = Path(source['location']).resolve()
                source['location'] = str(local.relative_to(ROOT)) if local.is_relative_to(ROOT) else ref
            persisted['sources'].setdefault(ref, source)
        persisted['topics'].append(dict(topic))
    return validate_register(persisted)


def apply_production_links(topics, links):
    changed = []
    for key in sorted(links.keys() & topics.keys()):
        topic, link = topics[key], links[key]
        stage = link.get('status', 'in_production')
        event = dict(stage='formal_candidate' if stage == 'completed' else 'preview',
                     date=channel_day(link['recorded_at']).isoformat(),
                     evidence=link['timeline']['sha256'], media_sha256=link['media']['sha256'])
        history = topic.setdefault('history', [])
        if any(row.get('media_sha256') == event['media_sha256'] and row['stage'] == event['stage']
               for row in history):
            continue
        history.append(event)
        if topic['status'] in ACTIVE or (topic['status'] == 'in_production' and stage == 'completed'):
            topic['status'] = stage
        if stage == 'completed':
            topic['local_film_on'] = max(topic.get('local_film_on', ''), event['date'])
            media = Path(link['media'].get('path', '')).resolve()
            if media.is_file() and media.is_relative_to(ROOT) and event['date'] == topic['local_film_on']:
                topic['local_film'] = str(media.relative_to(ROOT))
        changed.append(key)
    return changed


def publication_source(platform, path, *, root=None):
    root = root or ROOT
    if platform not in {*operations_archive.WORK_FILES, 'wechat_channels'}:
        raise ValueError('Unsupported publication platform')
    path = (root / path).resolve()
    if not path.is_file() or not any(path.is_relative_to((root / folder).resolve())
                                     for folder in (operations_archive.ARCHIVES, 'operations/observations')):
        raise ValueError('Publication requires an existing repository operations source')
    return path


def record_publication(topics, receipt, cutoff):
    event = json.loads(receipt.read_text())
    required = ('topic', 'platform', 'video_id', 'title', 'published_at', 'evidence')
    if (not isinstance(event, dict) or not all(isinstance(event.get(key), str)
            and event[key].strip() for key in required)):
        raise ValueError(f'Publication receipt requires {", ".join(required)}')
    topic = topics.get(event['topic'])
    if topic is None:
        raise ValueError('Use a registered topic and a supported publication platform')
    published = topic_discovery.timestamp(event['published_at'])
    evidence = publication_source(event['platform'], event['evidence'])
    if published > cutoff:
        raise ValueError('Publication requires an existing repository operations source and a past date')
    evidence_sha = filehash(evidence)
    expected = event.get('evidence_sha256')
    if expected and expected != evidence_sha:
        raise ValueError('Publication evidence changed')
    uploaded = event.get('uploaded_sha256')
    event = {key: event[key] for key in required if key != 'topic'} | dict(
        stage='published', date=published.astimezone(CHANNEL_TIMEZONE).date().isoformat(),
        evidence_sha256=evidence_sha)
    if uploaded is not None and (not isinstance(uploaded, str) or not re.fullmatch(r'[0-9a-f]{64}', uploaded)):
        raise ValueError('Invalid uploaded SHA-256')
    if uploaded:
        event['uploaded_sha256'] = uploaded
    event['candidate_match'] = ('verified' if uploaded and any(
        item.get('media_sha256') == uploaded and item['stage'] in {'formal_candidate', 'revised_candidate'}
        for item in topic.get('history', [])) else 'UNKNOWN')
    history = topic.setdefault('history', [])
    matched = None
    for row in topics.values():
        for index, previous in enumerate(row.get('history', [])):
            if previous['stage'] != 'published' or previous.get('platform') != event['platform']:
                continue
            same_time = topic_discovery.timestamp(previous['published_at']) == published
            if previous.get('video_id') == event['video_id'] and (row is not topic or not same_time):
                raise ValueError('Publication ID already has a different topic or publication time')
            if row is topic and same_time and (previous.get('video_id') == event['video_id'] or
                    (not previous.get('video_id') and previous.get('title') == event['title'])):
                if matched is not None:
                    raise ValueError('Publication matches multiple existing history entries')
                matched = index
    if matched is None:
        history.append(event)
    else:
        previous = history[matched]
        old_upload = previous.get('uploaded_sha256')
        if old_upload and uploaded and old_upload != uploaded:
            raise ValueError('Publication already has a different upload SHA-256')
        if not uploaded and old_upload:
            event['uploaded_sha256'] = old_upload
        if previous.get('candidate_match') == 'verified':
            event['candidate_match'] = 'verified'
        updated = {**previous, **event}
        if previous == updated:
            return False
        history[matched] = updated
    topic['status'] = 'published'
    return True


def clean_published(receipt, productions):
    """Publication is durable even if this machine lacks the exact film or is rendering."""
    from scripts.clean import cleanup
    try:
        event = json.loads(receipt.read_text())
        media = productions.get(event['topic'], {}).get('media', {})
        path = event.get('export') or media.get('path')
        if not event.get('uploaded_sha256') or not path:
            return dict(status='SKIPPED', reason='No exact local upload binding')
        rows = cleanup(automatic=True, apply=True, publication_receipt=receipt, exported=Path(path))
        return dict(status='CHECKED', deleted_bytes=sum(r.get('deleted_bytes', 0) for r in rows),
                    failures=[r['error'] for r in rows if 'error' in r])
    except (OSError, RuntimeError, TypeError, KeyError, ValueError) as error:
        return dict(status='SKIPPED', reason=str(error))


def bind_archived_publications(records, topics):
    matches = defaultdict(set)
    for topic in topics.values():
        for event in topic.get('history', []):
            if event['stage'] == 'published' and all(
                    event.get(field) for field in ('platform', 'title', 'published_at', 'video_id')):
                key = (event['platform'], event['title'], topic_discovery.timestamp(event['published_at']))
                matches[key].add((event['video_id'], topic['id']))
    for row in records:
        if row.get('archive_source') and row.get('published_at'):
            key = (row['platform'], row.get('title'), topic_discovery.timestamp(row['published_at']))
            bindings = matches.get(key, ())
            if len(bindings) == 1:
                video, topic = next(iter(bindings))
                if row['video_id'].startswith('export:'):
                    row = dict(row, export_video_id=row['video_id'], video_id=video,
                               id_basis='register_publication', topic_id=topic)
        yield row


def summarize(rows):
    metrics = {}
    for metric in METRICS:
        values = [row[metric] for row in rows if row.get(metric) is not None]
        metrics[metric] = dict(n=len(values), median=median(values) if values else None)
    return dict(posts=len(rows), metrics=metrics)


def label_counts(rows):
    return {dimension: dict(sorted(Counter(label for topic in rows for label in topic[dimension]).items()))
            for dimension in DIMENSIONS}


def channel_day(timestamp):
    return datetime.fromisoformat(timestamp).astimezone(CHANNEL_TIMEZONE).date()


def production_mix(topics, as_of):
    first = as_of - timedelta(days=13)
    recent = as_of - timedelta(days=6)
    periods = {'prior': [], 'recent': []}
    for topic in topics.values():
        if completed_on := topic.get('local_film_on'):
            completed = date.fromisoformat(completed_on)
            if first <= completed <= as_of:
                periods['recent' if completed >= recent else 'prior'].append(topic)
    return dict(as_of=as_of.isoformat(), **{
        period: dict(topics=[row['id'] for row in rows], **label_counts(rows))
        for period, rows in periods.items()
    })


def publication_mix(records, topics, as_of):
    """Two seven-day publication periods with platform-specific age windows."""
    names = names_for(topics)
    first = as_of - timedelta(days=13)
    recent = as_of - timedelta(days=6)
    latest = {}
    eligible = []
    for row in records:
        if not row.get('published_at') or not row.get('observed_at'):
            continue
        published = channel_day(row['published_at'])
        observed = channel_day(row['observed_at'])
        if first <= published <= as_of and observed <= as_of:
            eligible.append(row)
            key = (row['platform'], row.get('account_id'), row['video_id'])
            if key not in latest or row['age_hours'] >= latest[key]['age_hours']:
                latest[key] = row
    windows = feedback.observation_windows(eligible)
    groups = defaultdict(list)
    coverage = defaultdict(lambda: dict(classified=0, unresolved=[]))
    publications = []
    for key, row in latest.items():
        period = 'recent' if channel_day(row['published_at']) >= recent else 'prior'
        cohort = (row['platform'], row.get('account_id') or 'UNKNOWN', row.get('format') or 'UNKNOWN', period)
        topic_id = row.get('topic_id')
        if not topic_id:
            matches = name_matches(row.get('topic') or '', names)
            if not matches:
                matches = name_matches(row.get('title') or '', names)
            if len(matches) == 1:
                topic_id = next(iter(matches))
        publications.append(dict(platform=cohort[0], account_id=cohort[1], format=cohort[2], period=period,
                                 video_id=row['video_id'], topic=topic_id if topic_id in topics else 'UNKNOWN',
                                 published_at=row['published_at'], observed_at=row['observed_at']))
        if topic_id not in topics:
            coverage[cohort]['unresolved'].append(row['video_id'])
            continue
        coverage[cohort]['classified'] += 1
        topic = topics[topic_id]
        for dimension in DIMENSIONS:
            for label in topic[dimension]:
                groups[(*cohort, dimension, label)].append((key, row))

    cohorts = []
    for keys, items in sorted(groups.items()):
        platform, account, form, period, dimension, label = keys
        counts = coverage[keys[:4]]
        cohorts.append(dict(platform=platform, account_id=account, format=form, period=period,
                            dimension=dimension, label=label,
                            share=len(items) / (counts['classified'] + len(counts['unresolved'])),
                            latest=summarize([row for _, row in items]),
                            by_age_hours={hour: summarize([windows[(*key, hour)] for key, _ in items
                                                           if (*key, hour) in windows])
                                          for hour in feedback.FOLLOW_UP_HOURS}))
    return dict(prior=[first.isoformat(), (recent - timedelta(days=1)).isoformat()],
                recent=[recent.isoformat(), as_of.isoformat()], cohorts=cohorts, publications=publications,
                coverage=[dict(platform=p, account_id=a, format=f, period=w, **counts)
                          for (p, a, f, w), counts in sorted(coverage.items())])


def read_account_evidence(path):
    from .joint_timeline import bound

    path = path.resolve()
    evidence = json.loads(path.read_text())
    if evidence.get('version') not in (1, 2, ACCOUNT_EVIDENCE_VERSION):
        raise ValueError('Unsupported account evidence version')
    observed = datetime.fromisoformat(evidence['observed_at'])
    if observed.utcoffset() is None:
        raise ValueError('Account evidence timestamp needs timezone')
    for source in evidence['sources'].values():
        bound(source, root=path.parent)
    observations = [bound(source, root=path.parent) for source in evidence['observations']]
    decision = evidence.get('decision') or {}
    if discovery := decision.get('discovery'):
        topic_discovery.validate_provenance(decision['topic'], discovery, root=path.parent,
                                            decided_at=decision['decided_at'])
    return evidence, observations


def validate_decision(decision, evidence, topics=None):
    from .pacing import text_fields

    if not text_fields(decision, ('topic', 'mode', 'decided_at', 'stock_hypothesis',
                                  'growth_hypothesis', 'verification', 'uncertainty')):
        raise ValueError('Record both audience hypotheses, verification and evidence gaps')
    mode = decision['mode']
    if mode not in {'open_discovery', 'user_specified', 'exploration'}:
        raise ValueError('Invalid topic decision mode')
    made = datetime.fromisoformat(decision['decided_at'])
    if made.utcoffset() is None or (evidence and made < datetime.fromisoformat(evidence['observed_at'])):
        raise ValueError('The topic decision must follow the evidence it uses')
    sources = (evidence or {}).get('sources', {})
    if mode == 'open_discovery' and not decision.get('evidence_ids'):
        raise ValueError('An audience-based decision needs evidence references')
    if not set(decision.get('evidence_ids', [])) <= sources.keys():
        raise ValueError('Unknown audience evidence reference')
    options = decision.get('compared', [])
    if not isinstance(options, list) or any(
        not text_fields(row, ('topic', 'content', 'feasibility', 'disposition')) for row in options
    ):
        raise ValueError('Compare content and production feasibility separately')
    ids = {row['topic'] for row in options}
    if mode != 'user_specified' and (len(ids) < 2 or decision['topic'] not in ids):
        raise ValueError('Open topic selection needs competing topics and their disposition')
    if len(ids) != len(options) or (topics is not None and not ids <= topics.keys()):
        raise ValueError('Duplicate or unknown topics in comparison')

    if (evidence or {}).get('version') == ACCOUNT_EVIDENCE_VERSION:
        validate_unified_decision(decision, sources, topics)


def validate_unified_decision(decision, sources, topics):
    from .pacing import text_fields

    def has_sources(row):
        references = row.get('evidence_ids')
        return (isinstance(references, list) and bool(references)
                and all(isinstance(reference, str) and reference in sources for reference in references))

    if decision.get('primary_platform') != PRIMARY_PLATFORM or 'operating_goals' in decision:
        raise ValueError('Record one topic and one Douyin operating goal')
    goal = decision.get('operating_goal')
    if (not text_fields(goal, ('stage', 'objective', 'core_audience_evidence', 'metric', 'reason'))
            or not has_sources(goal)):
        raise ValueError('Bind the Douyin operating goal, audience evidence and rationale')
    supporting = decision.get('supporting_observations', [])
    if not isinstance(supporting, list) or any(
        not text_fields(row, ('platform', 'finding')) or row['platform'] == PRIMARY_PLATFORM
        or set(row) != {'platform', 'finding', 'evidence_ids'} or not has_sources(row)
        for row in supporting
    ):
        raise ValueError('Supporting platforms contribute evidence only')
    portfolio = decision.get('portfolio')
    if not isinstance(portfolio, list) or not portfolio or any(
        not text_fields(row, ('topic', 'role', 'stock_hypothesis', 'growth_hypothesis',
                             'mechanical_discovery', 'verification'))
        or row['role'] not in PORTFOLIO_ROLES for row in portfolio
    ):
        raise ValueError('Record one ordered candidate portfolio with hypotheses and verification')
    planned = [row['topic'] for row in portfolio]
    if planned[0] != decision['topic'] or len(set(planned)) != len(planned):
        raise ValueError('The selected topic must lead the single candidate portfolio')
    if topics is not None and any(topic not in topics for topic in planned):
        raise ValueError('The candidate portfolio must reference known topics')


def validate_episode_selection(selection, *, episode):
    from .joint_timeline import bound

    evidence = None
    if source := selection.get('account_evidence'):
        evidence, _ = read_account_evidence(bound(source, root=episode))
    decision = selection['decision']
    if (decision.get('discovery') or (evidence and decision['mode'] == 'open_discovery')) and (
            not evidence or decision != evidence.get('decision')):
        raise ValueError('The episode topic decision differs from the versioned account decision')
    validate_decision(decision, evidence)


def review(args):
    path = args.topic_register or REGISTER
    register, topics = load_register(path)
    now = datetime.now(CHANNEL_TIMEZONE)
    cutoff = datetime.combine(args.as_of, time.max, CHANNEL_TIMEZONE) if args.as_of else now
    capture = {'status': 'NOT_REQUESTED'}
    accounts = {'status': 'NOT_REQUESTED'}
    if not args.next_topic and not (args.as_of or args.topic_register
                                    or not hasattr(args, 'offline_discovery')
                                    or getattr(args, 'offline_discovery', False)):
        if not (args.account_evidence or args.observations or getattr(args, 'publication_receipt', None)):
            accounts = operations_archive.collect_current(now, force=args.refresh_discovery)
        capture = topic_discovery.collect(topic_discovery.STORE, now, force=args.refresh_discovery)
        cutoff = datetime.now(CHANNEL_TIMEZONE)
    for batch in getattr(args, 'discovery_input', None) or []:
        topic_discovery.import_batch(batch, topic_discovery.STORE)
    signals, research, revisions, discovery_errors = topic_discovery.review(
        topic_discovery.STORE, as_of=cutoff, archive=topic_discovery.ARCHIVE
    ) if not args.topic_register else ({}, {}, {}, [])
    peer_works = topic_discovery.recent_douyin_works(signals, as_of=cutoff)
    topics, linked = merge_discovery(register, topics, research, signals, revisions)
    productions = (topic_discovery.production_links(topic_discovery.STORE, as_of=cutoff)
                   if not args.topic_register else {})
    receipts = getattr(args, 'publication_receipt', None) or []
    if getattr(args, 'update_topic_register', False) or receipts:
        if args.as_of or args.topic_register:
            raise ValueError('Update the current repository register without replay options')
        from .workflow import lock
        with lock(ROOT / 'work/topic-register.lock', wait=True):
            persisted, registered = load_register(path)
            if getattr(args, 'update_topic_register', False):
                registered = register_new_productions(persisted, register, linked, productions)
            changed = apply_production_links(registered, productions)
            publications = [record_publication(registered, receipt, cutoff) for receipt in receipts]
            if changed or any(publications):
                persisted['updated_at'] = max(persisted['updated_at'], cutoff.date().isoformat())
                content_experience.atomic_write(path, persisted)
            for key, row in registered.items():
                topics[key].update(row)
    apply_production_links(topics, productions)
    mobile = {'status': 'NOT_REQUESTED'}
    if not args.topic_register and not args.as_of and (not args.next_topic or getattr(args, 'mobile_screenshot', None)):
        recognized = {row['evidence']['sha256'] for versions in revisions.values() for row in versions.values()
                      if row['type'] == 'mobile_inspiration' and row.get('evidence')}
        mobile = douyin_inspiration.queue(recognized, folders=getattr(args, 'mobile_inbox', None) or [],
                                        received=getattr(args, 'mobile_screenshot', None) or [])
    use_archive = not (args.topic_register or args.account_evidence or args.observations)
    archived, archived_experiments, archive = operations_archive.load(args.as_of) if use_archive else ([], [], {})
    evidence_path = args.account_evidence or (ACCOUNT_EVIDENCE if ACCOUNT_EVIDENCE.is_file() else None)
    evidence, evidence_observations = {}, []
    local_notes = []
    if evidence_path:
        try:
            evidence, evidence_observations = read_account_evidence(evidence_path)
        except (OSError, ValueError, KeyError, TypeError) as error:
            if not use_archive or not archived:
                raise
            local_notes.append(dict(source=str(evidence_path), error=str(error)))
    archive_day = archive.get('latest_archive_date')
    if archive_day and evidence and channel_day(evidence['observed_at']).isoformat() < archive_day:
        local_notes.append(dict(source=str(evidence_path), status='older_than_repository_archive',
                                observed_at=evidence['observed_at']))
        evidence = {}
    roots = {source.resolve(): source.parent for source in evidence_observations}
    explicit_paths = {source.resolve() for source in args.observations or []}
    paths = {source.resolve(): source for source in [*evidence_observations, *(args.observations or [])]}
    if not paths and not args.account_evidence and OBSERVATIONS.is_file() and (use_archive or not archived):
        paths = {OBSERVATIONS.resolve(): OBSERVATIONS}
    records = []
    unavailable_media = []
    unverified = Counter()
    seen = set()
    for resolved, source in paths.items():
        data = json.loads(source.read_text())
        if not isinstance(data, list):
            raise ValueError(f'{source} must contain a list of feedback observations')
        for row in data:
            root = roots.get(resolved, Path('.'))
            # Local retrospective exports can reference another checkout. A missing source
            # disqualifies that observation only. Explicit replay still verifies every row.
            ref = row.get('platform_evidence') or {}
            if (source == OBSERVATIONS and resolved not in explicit_paths and not args.account_evidence
                    and ref.get('path') and ref.get('sha256') and not (root / ref['path']).is_file()):
                unverified[ref['sha256']] += 1
                continue
            try:
                observation = feedback.ingest(row, root=root)
            except ValueError as error:
                media = row.get('local_media') or {}
                if (args.account_evidence or resolved in explicit_paths
                        or str(error) != 'Missing or changed local_media binding'
                        or not media.get('path') or not media.get('sha256')
                        or (root / media['path']).exists()):
                    raise
                # The built-in archive can outlive its local analysis copies.
                # Keep platform measurements without reusing those picture claims.
                metrics = {key: value for key, value in row.items()
                           if key not in {'local_media', 'creative_features'}}
                observation = feedback.ingest(metrics, root=root)
                unavailable_media.append(dict(platform=row['platform'], video_id=row['video_id'],
                                              path=media['path'], source=str(source)))
            key = json.dumps(observation, sort_keys=True, ensure_ascii=False)
            if key not in seen:
                records.append(observation)
                seen.add(key)
    if unverified:
        local_notes.append(dict(source=str(OBSERVATIONS), status='missing_platform_evidence_excluded',
                                rows_by_source_sha256=dict(unverified)))
    names = names_for(topics)
    experience_path = getattr(args, 'content_experience', None) or content_experience.STORE
    experience_rows = []
    result_experience = None
    known_topics = name_matches(args.next_topic, names) if args.next_topic else ()
    if experience_path.is_file() or archived:
        experience = dict(experiments=[], snapshots=[], updated_at=None)
        if experience_path.is_file():
            try:
                experience = content_experience.read(experience_path)
            except (OSError, ValueError, KeyError, TypeError) as error:
                if not archived or getattr(args, 'content_experience', None):
                    raise
                local_notes.append(dict(source=str(experience_path), error=str(error)))
        experience_rows = [row for row in experience['snapshots']
                           if not row.get('observed_at') or channel_day(row['observed_at']) <=
                           (args.as_of or date.max)]
        if args.as_of:
            experience = dict(experience, experiments=[row for row in experience['experiments']
                                           if channel_day(row['recorded_at']) <= args.as_of])
        experience = dict(experience,
                          updated_at=archive_day or experience['updated_at'],
                          experiments=sorted([*experience['experiments'], *archived_experiments],
                                             key=lambda row: row['recorded_at']),
                          analysis=[])
    # An explicit observation set still controls a replay. In the default
    # path, dated imports extend both the portfolio and the account history.
    imported = []
    if not (explicit_paths or args.topic_register) or getattr(args, 'content_experience', None):
        imported = [row for row in experience_rows if row.get('observed_at')]
    records.extend([*imported, *archived])
    observation_days = [channel_day(row['observed_at']) for row in records if row.get('observed_at')]
    if evidence:
        observation_days.append(channel_day(evidence['observed_at']))
    if archive_day:
        observation_days.append(date.fromisoformat(archive_day))
    as_of = args.as_of or max(observation_days, default=date.fromisoformat(register['operations_as_of']))
    records = [row for row in records
               if not row.get('observed_at') or channel_day(row['observed_at']) <= as_of]
    records = list(content_experience.unique_snapshots(bind_archived_publications(records, topics)))
    for row in records:
        topic_id = row.get('topic_id')
        if not topic_id:
            matches = name_matches(row.get('topic') or row.get('title') or '', names)
            if len(matches) == 1:
                topic_id = next(iter(matches))
        if (topic := topics.get(topic_id)) and row.get('content_family') in (None, '机械系列'):
            row.update(topic_id=topic_id, **{dimension: topic[dimension] for dimension in DIMENSIONS})
    if experience_path.is_file() or archived:
        analysis_rows = records if use_archive else experience_rows
        result_experience = content_experience.editorial_digest(
            dict(experience, analysis=content_experience.analyze(analysis_rows)), topics=known_topics)
    film_as_of = args.as_of or max(as_of, date.fromisoformat(register['updated_at']))
    proposed = [topics[topic_id] for topic_id in register['future'] if topics[topic_id]['status'] in ACTIVE]
    history = [row for row in topics.values() if row['id'] not in register['future']
               or row['status'] not in ACTIVE]
    status_groups = defaultdict(list)
    for row in topics.values():
        status_groups[row['status']].append(row)
    result = dict(
        creative_manifesto=(ROOT / 'CREATIVE_MANIFESTO.md').read_text(encoding='utf-8'),
        creative_references=reference_library.creative_cases(),
        register=str(path), register_updated_at=register['updated_at'],
        observations=[str(path) for path in paths.values()] or 'UNKNOWN',
        observation_count=len(records),
        publication_mix=publication_mix(records, topics, as_of),
        documented_local_films=production_mix(topics, film_as_of),
        register_mix={status: dict(topics=len(rows), **label_counts(rows))
                      for status, rows in sorted(status_groups.items())},
        sources=register['sources'], account_history=list(feedback.account_history(records)),
        account_observations=archive.get('account_windows') or evidence.get('accounts', 'UNKNOWN'),
        audience_strategy=evidence.get('strategy', 'UNKNOWN'),
    )
    if archive:
        result['operations_archive'] = archive
    if use_archive and not args.as_of:
        from operations.brief import restore
        result['operations'] = dict(restore(ROOT), collection=accounts)
    if receipts:
        result['publication_cleanup'] = [clean_published(r, productions) for r in receipts]
    if local_notes:
        result['local_operations_notes'] = local_notes
    if unavailable_media:
        result['unavailable_local_media'] = unavailable_media
    if result_experience is not None:
        result['content_experience'] = result_experience
    if imported:
        result['imported_observations'] = str(experience_path)
    outcome_records = content_experience.reconcile_export_ids([*records, *experience_rows])
    outcomes = topic_discovery.outcomes(outcome_records, productions)
    result['discovery'] = dict(
        douyin_works=peer_works, douyin_work_evidence='OBSERVED' if peer_works else 'UNKNOWN',
        capture=capture, mobile=mobile, signals=signals, research=research, errors=discovery_errors,
        productions=productions, outcomes=outcomes, source_cohorts=topic_discovery.compare_outcomes(outcomes),
        producer_next=(
            'Follow the content design and production scope in docs/production-contract.md. '
            'Use operations.platforms, open_issues, experience and research first. Keep samples and platforms separate. '
            'For open selection, start with recent Douyin videos across mechanical science, everyday phenomena, '
            'engineering and product design before choosing a product. Watch breakout and ordinary same-author '
            'or comparable works, record visible metrics, age and viewing coverage, and mark unavailable data UNKNOWN. '
            'Treat search indices as search demand. Use WeChat Channels as the other core platform. '
            'Develop original questions from what audiences stopped to see, then use the register to check for duplication. '
            'Honor a user-specified topic. '
            'Start from what viewers already know and find a question whose answer changes what they understand. '
            'Use market evidence to identify curiosity. Seek original answers in reliable sources. '
            'Follow the facts into relevant science, history, use or design, even after you have enough '
            'evidence to model the machine. Revise the starting question when the research uncovers something better. '
            'Decide what the camera can reveal and what still needs spoken explanation. Write and revise the complete '
            'original narration and research in the episode directory alongside this visual thinking. '
            'For a content-only request, deliver narration.txt and research.md and stop. When asked to continue, '
            'reuse the same directory and confirmed script. For a full-video request, make that content decision '
            'yourself before starting formal visual design or voice production. Use early visual feasibility '
            'checks as needed and choose assets after deciding what viewers need to see. '
            'Use the existing account evidence and episode handoff when preparing production.'
        ),
    )
    if args.next_topic:
        matches = name_matches(args.next_topic, names_for(topics))
        matched = [topics[topic_id] for topic_id in sorted(matches)]
        match_status = {0: 'UNKNOWN', 1: 'matched'}.get(len(matched), 'ambiguous')
        result.update(mode='user_specified', requested_topic=args.next_topic, matches=matched,
                      match_status=match_status,
                      history={row['id']: compare_history(row, history) for row in matched},
                      research_handoff=[product_research.topic_handoff(row, register['sources'])
                                        for row in matched])
        if len(matched) == 1:
            result['publication'] = douyin_inspiration.publication(linked.get(matched[0]['id']), signals)
        return result
    decision = evidence.get('decision')
    candidate_ids = {row['id'] for row in proposed}
    if decision:
        try:
            validate_decision(decision, evidence, topics)
        except ValueError as error:
            if args.account_evidence:
                raise
            result.setdefault('local_operations_notes', []).append(
                dict(source=str(evidence_path), status='decision_needs_review', error=str(error)))
            decision = None
    unified = bool(decision and evidence.get('version') == ACCOUNT_EVIDENCE_VERSION)
    current = False
    if unified:
        cutoff = datetime.fromisoformat(evidence['observed_at'])
        research_refs = decision.get('discovery')
        chosen = linked.get(decision['topic'])
        provenance_current = chosen is None or topic_discovery.same_provenance(
            research_refs, topic_discovery.provenance(chosen, revisions))
        current = bool(
            not unavailable_media
            and provenance_current
            and all(not item.get('observed_at') or datetime.fromisoformat(item['observed_at']) <= cutoff
                    for item in result.get('operations', {}).get('platforms', {}).values())
            and decision['topic'] in candidate_ids
            and all(row['topic'] in candidate_ids for row in decision['portfolio'])
            and channel_day(evidence['observed_at']) <= as_of
            and all(row['platform'] != PRIMARY_PLATFORM or not row.get('observed_at')
                    or datetime.fromisoformat(row['observed_at']) <= cutoff
                    for row in [*records, *experience_rows])
        )
    if decision and not unified:
        decision = {key: decision[key] for key in ('topic', 'decided_at')}
        result['audience_strategy'] = 'UNKNOWN'
    result.update(mode='open_discovery', last_decision=decision or 'UNKNOWN',
                  decision_needs_review=not current,
                  candidates=[dict(row, discovery=linked.get(row['id']),
                                   production_basis=product_research.production_basis(row),
                                   research_handoff=product_research.topic_handoff(row, register['sources']))
                              for row in proposed],
                  candidate_mix=label_counts(proposed),
                  existing_research=[row for row in history if row['status'] in ACTIVE],
                  historical_comparisons={row['id']: compare_history(row, history) for row in proposed})
    if current:
        result['episode_topic_selection'] = dict(
            decision=decision,
            account_evidence=dict(path=str(evidence_path.resolve()), sha256=filehash(evidence_path)),
        )
        result['research_handoff'] = product_research.topic_handoff(
            topics[decision['topic']], register['sources'])
        result['publication'] = douyin_inspiration.publication(chosen, signals)
    for key, candidate in research.items():
        candidate['register_status'] = topics[key]['status'] if key in linked else 'NOT_REGISTERED'
        candidate['selected'] = bool(current and decision['topic'] == key)
        candidate['production_status'] = topics[key]['status'] if key in linked and (
            topics[key]['status'] in {'in_production', 'completed', 'published'}) else 'UNKNOWN'
    return result
