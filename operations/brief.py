"""Restore a small producer brief from the latest independent platform observations."""
import csv
import json
from pathlib import Path
import re

from .diagnose import COUNT_FIELDS, account_window, summarize


def restore(root: Path, *, as_of=None):
    archive = root / 'operations'
    observations = archive / 'observations'
    warnings = []
    platforms = {k: {} for k in COUNT_FIELDS}
    last = as_of.isoformat() if as_of else '9999-12-31'

    def batches(kind):
        files = observations.glob(f'????-??-??*-{kind}.json')
        for path in sorted(files, key=lambda p: p.name.removesuffix(f'-{kind}.json'), reverse=True):
            if path.name[:10] > last:
                continue
            try:
                rows = json.loads(path.read_text())
                if not isinstance(rows, list):
                    raise ValueError('Expected a list of snapshots')
                for row in rows:
                    if row.get('platform') in platforms and (row.get('observed_at') or '')[:10] <= last:
                        yield str(path.relative_to(root)), row
            except (OSError, ValueError, AttributeError, TypeError) as exc:
                warnings.append({'source': path.name, 'error': str(exc)})

    # Read dated tables newest first. Never blend a detail, export and account window.
    id_platforms = {}
    detail_source = {}
    complete_source = None
    for source, batch in batches('work-rows'):
        if complete_source and source != complete_source:
            break
        key, works = batch['platform'], batch.get('works') or []
        for work in works:
            if identifier := work.get('platform_work_id'):
                id_platforms.setdefault(str(identifier), set()).add(key)
        item = platforms[key]
        if batch.get('source_view', '').startswith('单篇'):
            for work in works:
                if not isinstance(work.get('metrics_original'), dict):
                    continue
                if detail_source.setdefault(key, source) != source:
                    continue
                details = item.setdefault('single_work_details', [])
                details.append(dict(source=source, view=batch['source_view'],
                                    observed_at=batch.get('observed_at'), batch=batch.get('batch'),
                                    id=work.get('platform_work_id'), work=work.get('project_work_id'),
                                    metrics=work['metrics_original']))
            continue
        if item.get('export') or not works:
            continue
        try:
            ordered = sorted((w for w in works if isinstance(w.get('metrics_original'), dict)),
                             key=lambda w: w.get('published_at') or '', reverse=True)
            rows = [summarize(key, work, batch.get('observed_at'), batch.get('rate_unit'))
                    for work in ordered]
        except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
            warnings.append({'source': source, 'error': str(exc)})
            continue
        if not rows:
            continue
        for row in rows:
            row['题目'] = (row['题目'] or '')[:48]
        bound = [r for r in rows if r['项目作品号']]
        ranked = sorted(bound, key=lambda r: r['当行观看数'] if r['当行观看数'] is not None else -1, reverse=True)
        item.update(export=source, observed_at=batch.get('observed_at'), source_view=batch.get('source_view'),
                    window=batch.get('window'), rows=len(rows), linked=len(bound),
                    latest=(bound or rows)[:3], high_reach=[r for r in ranked[:3] if r['当行观看数'] is not None])
        for work in ordered:
            if work.get('project_work_id'):
                break
            if work.get('published_at') and '视频' in (work.get('platform_format') or ''):
                item['newer_unlinked'] = {k: work.get(k) for k in (
                    'published_at', 'platform_work_id', 'release_key', 'title_sha256', 'source_row')}
                break
        if all(p.get('export') for p in platforms.values()):
            complete_source = source

    for item in platforms.values():
        if details := item.get('single_work_details'):
            details.sort(key=lambda d: d['observed_at'] or '', reverse=True)
            latest = details[0]
            key = latest['id'] or latest['work']
            item['single_work_details'] = [d for d in details
                                           if (d['id'] or d['work']) == key][:3] if key else [latest]

    # A point on a viewer curve is separate from five-second completion in the export.
    for path in sorted(observations.glob('????-??-??*-retention.csv'),
                       key=lambda p: p.name.removesuffix('-retention.csv'), reverse=True):
        if path.name[:10] > last:
            continue
        try:
            samples = {}
            with path.open(encoding='utf-8-sig') as stream:
                for row in csv.DictReader(stream):
                    stamp, point = row['导出时间'], row['时间']
                    if stamp[:10] > last or point not in {'00:02', '00:05', '00:15'}:
                        continue
                    # Older exports lack the platform column. Resolve only a unique
                    # cross-reference, never infer a platform from an ID's format.
                    matches = id_platforms.get(row['平台作品号'], set())
                    platform = row.get('platform') or (next(iter(matches)) if len(matches) == 1 else None)
                    key = (platform, row['平台作品号'], stamp, row['导出SHA-256'])
                    points = samples.setdefault(key, dict(id=key[1], work=row.get('项目作品号'),
                                                         observed_at=stamp, points={}))
                    points['points'][point] = [row['留存'], row.get('同类作品')]
            for (platform, *_), sample in samples.items():
                if platform in platforms and platforms[platform].get('curve_source', path.name) == path.name:
                    platforms[platform]['curve_source'] = path.name
                    platforms[platform].setdefault('curves', []).append(sample)
        except (OSError, KeyError, TypeError, csv.Error, UnicodeError) as exc:
            warnings.append({'source': path.name, 'error': str(exc)})

    for source, batch in batches('account'):
        item = platforms[batch['platform']]
        if item.get('account_source') and item['account_source'] != source:
            continue
        item['account_source'] = source
        info = {k: batch.get(k) for k in ('window_start', 'window_end', 'observed_at', 'source_view')}
        info['totals'] = account_window(batch)
        info['latest_rows'] = {}
        for name, sheet in batch.get('sheets', {}).items():
            if not isinstance(sheet, list) or len(sheet) < 2:
                continue
            if sheet[0][0] == '日期':
                # The two dashboards order daily rows in opposite directions.
                key = lambda row: tuple(map(int, re.findall(r'\d+', str(row[0]))[:3]))
                info['latest_rows'][name] = [sheet[0], max(sheet[1:], key=key)]
            else:
                info['latest_rows'][name] = sheet[:6]
        item.setdefault('account_windows', []).append(info)

    # A fall-back daily export retains its own source date. It is not a new observation.
    for path in sorted(observations.glob('????-??-??*-account-daily.csv'), reverse=True):
        if path.name[:10] > last:
            continue
        try:
            with path.open(encoding='utf-8-sig') as stream:
                for row in csv.DictReader(stream):
                    item = platforms.get(row.get('platform'))
                    if item is None or 'account_windows' in item:
                        continue
                    previous = item.get('last_archived_day', {}).get('platform_date_asia_shanghai', '')
                    if previous < row.get('platform_date_asia_shanghai', '') <= last:
                        item['last_archived_day'] = dict(row, source=str(path.relative_to(root)))
        except (OSError, TypeError, csv.Error, UnicodeError) as exc:
            warnings.append({'source': path.name, 'error': str(exc)})

    seen_comments = set()
    for source, batch in batches('comments'):
        item = platforms[batch['platform']]
        identifier = (batch['platform'], batch.get('platform_work_id') or batch.get('project_work_id'))
        if identifier in seen_comments or len(item.get('comments', [])) >= 8:
            continue
        seen_comments.add(identifier)
        item.setdefault('comment_source', source)
        texts = [str(c.get('text') or '')[:90] for c in batch.get('comments', []) if isinstance(c, dict)]
        examples = [c for c in texts if len(re.sub(r'\[[^\]]+\]|\s', '', c)) >= 3]
        item.setdefault('comments', []).append(dict(id=identifier[1], source=source,
                observed_at=batch.get('observed_at'), visible=len(texts), examples=examples[:2]))

    def lines(name):
        path = archive / name
        return path.read_text().splitlines() if path.exists() else []

    issues = []
    for line in lines('issues.md'):
        if line.startswith('| OPS-'):
            fields = [s.strip() for s in line.strip('|').split('|')]
            if len(fields) >= 5 and not fields[-1].startswith('**已解决**'):
                issues.append(dict(id=fields[0].split()[0], risk=fields[2][:110], check=fields[-1][:160]))
    research = [str(p.relative_to(root)) for p in sorted((archive / 'research').glob('????-??-??*.md'),
                                                        reverse=True) if p.name[:10] <= last]
    return dict(research=research[:5], research_index='operations/research/historical-source-index.json',
                work_index='operations/works.md',
                recent_productions=[line.split('|')[2].strip()[:96] for line in lines('works.md')
                                    if re.match(r'^\| [A-Z]+-\d+ \|', line)][-5:],
                experience=[line[:310] for line in lines('experience.md') if line.startswith('| ')][2:10],
                platforms=platforms, issue_source='operations/issues.md', open_issues=issues, warnings=warnings)
