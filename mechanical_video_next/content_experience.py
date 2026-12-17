"""Persist imported feedback and surface bounded editorial evidence to existing production."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import median
from tempfile import NamedTemporaryFile

from scripts.common import digest

from . import feedback, joint_timeline as joint
from .feedback_import import read_export

STORE = Path('output/operations/content-experience.json')
METRICS = ('views', 'bounce_2s', 'retention_5s', 'completion_rate', 'average_watch_seconds',
           'average_watch_ratio', 'like_rate', 'comment_rate', 'save_rate', 'share_rate',
           'attributed_followers', 'follows_per_thousand_views', 'saves', 'duration_seconds')
OUTCOMES = {'hypothesis', 'supported', 'mixed', 'unsuccessful', 'withdrawn'}
RANKINGS = {'high_views': 'views', 'high_follows': 'attributed_followers',
            'high_follow_efficiency': 'follows_per_thousand_views',
            'high_saves': 'saves', 'low_views': 'views'}
REACH_MILESTONES = (2000, 10000, 50000, 100000)
GROWTH_METRICS = ('views', 'attributed_followers', 'follows_per_thousand_views')


def read(path):
    data = json.loads(path.read_text())
    if data.get('version') != 1:
        raise ValueError('Unsupported content experience version')
    return data


def atomic_write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, mode='w', encoding='utf-8', delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write('\n')
            stream.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def report_row(row):
    fields = ('video_id', 'title', 'topic', 'published_at', 'observed_at', 'age_hours', 'duration_seconds',
              'content_family', 'principles', 'creative_strategy', 'upload_version', 'production_task',
              'traffic_source', 'local_media', 'published_media', 'export_id', 'export_row')
    return {key: row.get(key) for key in (*fields, *METRICS)}


def case_characteristics(rows):
    """Describe observed attributes of the selected cases and show coverage."""
    categories = {'domain': Counter(), 'principle': Counter(), 'strategy': Counter()}
    for row in rows:
        domain = (row.get('selection_domain') or {}).get('primary')
        if domain and domain != 'UNKNOWN':
            categories['domain'][domain] += 1
        principles = row.get('principles') or []
        for label in set([principles] if isinstance(principles, str) else principles) - {'UNKNOWN'}:
            categories['principle'][label] += 1
        if (strategy := row.get('creative_strategy')) and strategy != 'UNKNOWN':
            categories['strategy'][strategy] += 1
    return dict(samples=len(rows), labels={name: dict(sorted(values.items(), key=lambda pair: (-pair[1], pair[0]))[:5])
                                          for name, values in categories.items()},
                measured=feedback.observed_metrics(rows, ('bounce_2s', 'retention_5s',
                                                          'average_watch_ratio', 'save_rate',
                                                          'follows_per_thousand_views')))


def groups(rows, key):
    buckets = defaultdict(list)
    for row in rows:
        buckets[key(row) or 'UNKNOWN'].append(row)
    return {label: dict(posts=len(members), metrics=feedback.observed_metrics(members, METRICS))
            for label, members in sorted(buckets.items())}


def summarize(rows):
    rankings = {}
    for label, metric in RANKINGS.items():
        ordered = sorted((row for row in rows if row.get(metric) is not None),
                         key=lambda row: (row[metric], row['video_id']), reverse=label != 'low_views')
        cases = ordered[:5]
        rankings[label] = {'observed_posts': len(ordered), 'rows': [report_row(row) for row in cases],
                           'observed_characteristics': case_characteristics(cases)}
    measured_reach = [row for row in rows if row.get('views') is not None]
    return dict(
        posts=len(rows), metrics=feedback.observed_metrics(rows, METRICS), rankings=rankings,
        reach_milestones={
            str(threshold): dict(
                measured_posts=len(measured_reach),
                **growth_at_reach(measured_reach, threshold),
            )
            for threshold in REACH_MILESTONES
        },
        contrasts={
            'reach_and_follows': contrast_cases(rows, 'attributed_followers'),
            'reach_and_retention_5s': contrast_cases(rows, 'retention_5s'),
        },
        by_publication_month=groups(rows, lambda row: (row.get('published_at') or '')[:7]),
        by_publication_week=groups(rows, lambda row: publication_week(row.get('published_at'))),
        by_content=groups(rows, lambda row: (row.get('selection_domain') or {}).get('primary')
                          or row.get('content_family')),
        by_strategy=groups(rows, lambda row: row.get('creative_strategy')),
        by_duration_seconds=groups(rows, lambda row: duration_group(row.get('duration_seconds'))),
    )


def growth_at_reach(rows, threshold):
    # The account's original 2,000-play reference is strictly greater than 2,000.
    reached = [row for row in rows
               if row['views'] > threshold or (threshold != 2000 and row['views'] == threshold)]
    known_follows = [row['attributed_followers'] for row in reached
                     if row.get('attributed_followers') is not None]
    return dict(posts=len(reached), attributed_followers_known_posts=len(known_follows),
                attributed_followers_sum=sum(known_follows) if known_follows else None)


def contrast_cases(rows, metric):
    """Use paired medians to surface observed counterexamples for editorial review."""
    paired = [row for row in rows if row.get('views') is not None and row.get(metric) is not None]
    if not paired:
        return dict(measured_posts=0, higher_reach=[], higher_metric=[])
    view_median = median(row['views'] for row in paired)
    metric_median = median(row[metric] for row in paired)
    higher_reach = [row for row in paired if row['views'] > view_median and row[metric] < metric_median]
    higher_metric = [row for row in paired if row['views'] < view_median and row[metric] > metric_median]
    return dict(measured_posts=len(paired), view_median=view_median, metric_median=metric_median,
                higher_reach=[report_row(row) for row in sorted(higher_reach, key=lambda r: -r['views'])[:3]],
                higher_metric=[report_row(row) for row in sorted(higher_metric, key=lambda r: -r[metric])[:3]])


def publication_week(published):
    if published:
        year, week, _ = datetime.fromisoformat(published).isocalendar()
        return f'{year}-W{week:02d}'
    return None


def duration_group(seconds):
    if seconds is None:
        return None
    if seconds < 60:
        return '<60'
    if seconds < 120:
        return '60–<120'
    if seconds < 180:
        return '120–<180'
    return '180+'


def rows_at_latest(rows):
    latest = {}
    for row in rows:
        key = row['account_id'], row.get('format'), row['video_id']
        timestamp = datetime.fromisoformat(row['observed_at']).timestamp() if row.get('observed_at') else -1
        previous = latest.get(key)
        if previous is None or timestamp >= previous[0]:
            latest[key] = timestamp, row
    return [row for _, row in latest.values()]


def reconcile_export_ids(rows):
    """Match exact title and publication instant when an export omitted the platform ID."""
    verified = defaultdict(set)

    def publication_key(row):
        published, title = row.get('published_at'), row.get('title')
        if published and title:
            return row['platform'], row['account_id'], datetime.fromisoformat(published).timestamp(), title.strip()
        return None

    rows = list(rows)
    for row in rows:
        if not row['video_id'].startswith('export:') and (key := publication_key(row)):
            verified[key].add(row['video_id'])
    for row in rows:
        matches = verified.get(publication_key(row), ())
        if row['video_id'].startswith('export:') and len(matches) == 1:
            row = dict(row, video_id=next(iter(matches)), export_video_id=row['video_id'])
        yield row


def unique_snapshots(rows):
    """Coalesce repeated measurements while retaining actual later observations."""
    grouped = {}
    metrics = (*feedback.METRICS, *sorted(feedback.RATES), *feedback.AUDIENCE_METRICS, 'duration_seconds')
    for row in reconcile_export_ids(rows):
        observed = row.get('observed_at')
        instant = datetime.fromisoformat(observed).timestamp() if observed else None
        key = (row['platform'], row.get('account_id'), row['video_id'], instant,
               tuple(row.get(field) for field in metrics))
        previous = grouped.get(key)
        if previous is None:
            grouped[key] = row
        else:
            grouped[key] = {**row, **previous, 'observation_sources': sorted({
                *previous.get('observation_sources', []), *row.get('observation_sources', []),
                *(entry[field] for entry in (row, previous) for field in ('archive_source', 'export_id')
                  if entry.get(field)),
            })}
    return grouped.values()


def supplement_descriptions(rows):
    """Carry agreed topic labels across snapshots without carrying measured values."""
    fields = ('topic_id', 'topic', 'content_family', 'selection_domain', 'principles',
              'creative_strategy', 'upload_version', 'production_task')
    values = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        key = row['platform'], row['account_id'], row['video_id']
        for field in fields:
            if (value := row.get(field)) not in (None, '', 'UNKNOWN', []):
                values[key][field][digest(value)] = value
    for row in rows:
        key = row['platform'], row['account_id'], row['video_id']
        additions = {field: next(iter(observed.values()))
                     for field, observed in values[key].items()
                     if len(observed) == 1 and row.get(field) in (None, '', 'UNKNOWN', [])}
        yield dict(row, **additions)


def analyze(rows):
    accounts = defaultdict(list)
    for row in supplement_descriptions(list(reconcile_export_ids(rows))):
        accounts[(row['platform'], row['account_id'], row.get('format') or 'UNKNOWN')].append(row)
    results = []
    for (platform, account, form), members in sorted(accounts.items()):
        windows = feedback.observation_windows(members)
        latest = rows_at_latest(members)
        timed = [row for row in latest if row.get('observed_at')]
        unknown_age = [row for row in latest if not row.get('observed_at')]
        results.append(dict(
            platform=platform, account=account, format=form, snapshots=len(members),
            latest_cumulative_varied_age=summarize(timed),
            cumulative_observation_time_unknown=summarize(unknown_age),
            same_age_hours={str(hour): summarize([row for key, row in windows.items() if key[-1] == hour])
                            for hour in feedback.FOLLOW_UP_HOURS},
            mechanical_series=summarize([row for row in timed if row.get('content_family') == '机械系列']),
        ))
    return results


def validate_experiments(rows):
    if not isinstance(rows, list):
        raise ValueError('Experiments must be a JSON list')
    for row in rows:
        if (not isinstance(row, dict) or row.get('status') not in OUTCOMES
                or any(not isinstance(row.get(key), str) or not row[key].strip()
                       for key in ('id', 'hypothesis', 'basis', 'decision', 'measure'))
                or not isinstance(row.get('topics', []), list)
                or any(not isinstance(topic, str) for topic in row.get('topics', []))):
            raise ValueError('Experiments need ID, status, hypothesis, basis, decision and measure')
        if row['status'] != 'hypothesis' and not row.get('outcome_evidence'):
            raise ValueError('Experiment revisions need outcome evidence')
    return rows


def latest_experiments(revisions, topics):
    latest = {row['id']: row for row in revisions}
    entries = [row for row in latest.values()
               if not row.get('topics') or not topics or set(row['topics']) & set(topics)]
    return sorted(entries, key=lambda row: row.get('recorded_at', ''), reverse=True)[:6]


def editorial_digest(data, *, topics=()):
    cases = []
    for row in data['analysis']:
        if row['format'] not in {'video', 'UNKNOWN'}:
            continue
        baseline = row['latest_cumulative_varied_age']
        mechanical = row.get('mechanical_series', {})
        untimed = row['cumulative_observation_time_unknown']
        summary = baseline if baseline['posts'] else untimed
        cases.append({
            'platform': row.get('platform', 'UNKNOWN'), 'account': row['account'], 'format': row['format'],
            'ranking_scope': 'cumulative_varied_age' if baseline['posts'] else 'collection_time_unknown',
            'reach_milestones': summary.get('reach_milestones', {}),
            'mechanical_series_reach_milestones': mechanical.get('reach_milestones', {}),
            'contrasts': summary.get('contrasts', {}),
            'cases': {label: [brief_case(entry, RANKINGS[label]) for entry in ranking['rows'][:2]]
                      for label, ranking in summary['rankings'].items()},
            'case_characteristics': {label: ranking['observed_characteristics']['labels']
                                     for label, ranking in summary['rankings'].items()
                                     if 'observed_characteristics' in ranking},
            'recent_same_age_weeks': {
                str(hour): {week: window['by_publication_week'][week]['metrics']['views']
                            for week in sorted(set(window['by_publication_week']) - {'UNKNOWN'})[-3:]}
                for hour, window in row['same_age_hours'].items()
            },
            'recent_same_age_growth': {
                str(hour): {week: {metric: window['by_publication_week'][week]['metrics'][metric]
                                   for metric in GROWTH_METRICS}
                            for week in sorted(set(window['by_publication_week']) - {'UNKNOWN'})[-3:]}
                for hour, window in row['same_age_hours'].items()
            },
        })
    return {
        'version': 1,
        'built_at': data['updated_at'],
        'evidence_policy': '同龄组用于描述相关性。累计榜单与未知龄期样本用于发掘案例。创作假设由实际发布数据复验。',
        'coverage': [
            {'platform': row.get('platform', 'UNKNOWN'), 'account': row['account'],
             'format': row['format'], 'snapshots': row['snapshots'],
             'age_windows': {str(hour): {'posts': window['posts'], 'views': window['metrics']['views'],
                                        'attributed_followers': window['metrics']['attributed_followers'],
                                        'follows_per_thousand_views': window['metrics']['follows_per_thousand_views'],
                                        'reach_milestones': window.get('reach_milestones', {})}
                             for hour, window in row['same_age_hours'].items()},
             'unknown_collection_time_posts': row['cumulative_observation_time_unknown']['posts']}
            for row in data['analysis'] if row['format'] == 'video'
        ],
        'observations': cases,
        'experiments': latest_experiments(data['experiments'], topics),
    }


def brief_case(entry, metric):
    return {key: entry[key] for key in ('video_id', 'topic', 'content_family', 'age_hours', metric)
            if key in entry} | {'title': (entry.get('title') or '')[:85]}


def import_source(store, path, **options):
    from .workflow import lock

    experiments = options.pop('experiments', None)
    observations = None if path is None else read_export(path, **options)
    revisions = validate_experiments(json.loads(experiments.read_text())) if experiments else []
    if observations is None and not revisions:
        raise ValueError('Supply an export or experiment update')
    store.parent.mkdir(parents=True, exist_ok=True)
    with lock(store.with_suffix('.lock'), wait=True):
        data = read(store) if store.is_file() else dict(version=1, exports={}, snapshots=[], experiments=[])
        now = datetime.now(timezone.utc).isoformat()
        changed = False
        if observations is not None:
            provenance, rows = observations
            provenance['account'] = options['account']
            export_id = digest(provenance)
            if export_id not in data['exports']:
                data['exports'][export_id] = dict(provenance, imported_at=now)
                data['snapshots'].extend(dict(row, export_id=export_id) for row in rows)
                changed = True
        for revision in revisions:
            previous = next((row for row in reversed(data['experiments']) if row['id'] == revision['id']), None)
            if previous is None or any(previous.get(key) != value for key, value in revision.items()):
                data['experiments'].append(dict(revision, recorded_at=now))
                changed = True
        if changed:
            data.update(updated_at=now, analysis=analyze(data['snapshots']))
            atomic_write(store, data)
    return data


def check_episode(history, *, episode):
    if 'experience' not in history:
        return
    decision = history['experience']
    if (not isinstance(decision, dict) or
            any(not isinstance(decision.get(key), str) or not decision[key].strip()
                for key in ('strategy', 'decision'))):
        raise ValueError('Tie content experience to a strategy and an executable creative decision')
    evidence = read_digest(joint.bound(decision['source'], root=episode))
    if not any(row['id'] == decision['strategy'] and row['status'] not in {'unsuccessful', 'withdrawn'}
               for row in evidence['experiments']):
        raise ValueError('The creative decision must name an active strategy in its pinned experience excerpt')


def read_digest(path):
    data = json.loads(path.read_text())
    if data.get('version') != 1 or not isinstance(data.get('experiments'), list):
        raise ValueError('Invalid content experience excerpt')
    validate_experiments(data['experiments'])
    return data


def add_arguments(parser):
    parser.add_argument('export', nargs='?', type=Path)
    parser.add_argument('--store', type=Path, default=STORE)
    parser.add_argument('--account', default='channel-export')
    parser.add_argument('--observed-at', help='Actual collection time. Omit if unknown.')
    parser.add_argument('--timezone', default='Asia/Shanghai')
    parser.add_argument('--sheet')
    parser.add_argument('--source', help='Original export source or URL')
    parser.add_argument('--mapping', type=Path, help='JSON object from source headers to canonical fields')
    parser.add_argument('--columns', type=Path, help='JSON list of field labels for an export without headers')
    parser.add_argument('--experiments', type=Path, help='Append editorial experiment revisions from JSON')
    parser.add_argument('--excerpt', type=Path, help='Write the bounded experience excerpt for a production')
    parser.add_argument('--topic-id', action='append', default=[])


def run(args):
    if args.export or args.experiments:
        data = import_source(args.store, args.export, account=args.account, observed_at=args.observed_at,
                             timezone=args.timezone, sheet=args.sheet, source=args.source,
                             mapping=json.loads(args.mapping.read_text()) if args.mapping else None,
                             columns=json.loads(args.columns.read_text()) if args.columns else None,
                             experiments=args.experiments)
    else:
        data = read(args.store)
    compact = editorial_digest(data, topics=args.topic_id)
    if args.excerpt:
        atomic_write(args.excerpt, compact)
    print(json.dumps(compact, ensure_ascii=False, indent=2))
