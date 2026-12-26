"""Restore a small producer brief from the latest independent platform observations."""
import json
from pathlib import Path
import re

from .diagnose import COUNT_FIELDS, summarize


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
    for source, batch in batches('work-rows'):
        key, works = batch['platform'], batch.get('works') or []
        item = platforms[key]
        if item.get('export') or not works or batch.get('source_view', '').startswith('单篇'):
            continue
        try:
            rows = [summarize(key, work, batch.get('observed_at'), batch.get('rate_unit'))
                    for work in sorted(works, key=lambda w: w.get('published_at') or '', reverse=True)
                    if isinstance(work.get('metrics_original'), dict)]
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
        if all(platforms.values()):
            break

    for source, batch in batches('account'):
        item = platforms[batch['platform']]
        if item.get('account_source') and item['account_source'] != source:
            continue
        item['account_source'] = source
        info = {k: batch.get(k) for k in ('window_start', 'window_end', 'observed_at', 'source_view')}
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
    for source, batch in batches('comments'):
        item = platforms[batch['platform']]
        if item.get('comment_source') and item['comment_source'] != source:
            continue
        item['comment_source'] = source
        item.setdefault('comments', []).append(dict(id=batch.get('platform_work_id'),
                                                   observed_at=batch.get('observed_at'),
                                                   visible=len(batch.get('comments', []))))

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
