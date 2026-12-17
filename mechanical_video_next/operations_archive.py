"""Read the channel's versioned creator exports through the feedback importer."""
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import re
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile
from zoneinfo import ZoneInfo

from . import content_experience
from .feedback_import import read_export, table

ARCHIVES = Path('docs/plans/evidence')
TZ = ZoneInfo('Asia/Shanghai')
WORK_FILES = {'douyin': 'douyin-works.xlsx', 'xiaohongshu': 'xhs-works.xlsx'}
IMPORT_ERRORS = (OSError, ValueError, KeyError, TypeError, BadZipFile, ParseError)
DAILY_FILES = {
    'douyin': [
        ('douyin-daily-30d.xlsx', None, {'views': '总播放量'}),
        ('douyin-fans-30d.xlsx', None, {'total_followers': '总粉丝量',
                                       'net_followers': '粉丝净增', 'new_followers': '吸粉量',
                                       'unfollows': '脱粉量'}),
    ],
    'xiaohongshu': [
        ('xhs-views-30d.xlsx', '观看趋势', {'views': '数值'}),
        ('xhs-views-30d.xlsx', '曝光趋势', {'impressions': '数值'}),
        ('xhs-fans-30d.xlsx', '净涨粉趋势', {'net_followers': '数值'}),
        ('xhs-fans-30d.xlsx', '新增关注趋势', {'new_followers': '数值'}),
        ('xhs-fans-30d.xlsx', '取消关注趋势', {'unfollows': '数值'}),
    ],
}


def account_windows(folder, platform, archive_day):
    daily = {}
    sources = []
    for filename, sheet, fields in DAILY_FILES[platform]:
        path = folder / filename
        if not path.is_file():
            continue
        values = {}
        for _, row in table(path, sheet, None):
            raw = row['日期']
            observed = (raw.date() if isinstance(raw, datetime) else
                        date.fromisoformat(str(raw)) if '年' not in str(raw) else
                        datetime.strptime(raw, '%Y年%m月%d日').date())
            if observed < archive_day:
                values[observed] = {key: int(row[column]) for key, column in fields.items()
                                    if row.get(column) not in (None, '', '-')}
        for day, measures in values.items():
            daily.setdefault(day, {}).update(measures)
        sources.append(dict(path=str(path), sheet=sheet, fields=fields))
    complete = {day for day, row in daily.items()
                if {'views', 'new_followers', 'unfollows', 'net_followers'} <= row.keys()}
    if not complete:
        return None
    last = max(complete)
    windows = []
    for end in (last - timedelta(days=7), last):
        days = [end - timedelta(days=offset) for offset in range(6, -1, -1)]
        if not set(days) <= complete:
            continue
        fields = ('views', 'new_followers', 'unfollows', 'net_followers', 'impressions')
        values = {field: sum(daily[day][field] for day in days) for field in fields
                  if all(field in daily[day] for day in days)}
        windows.append(dict(start=str(days[0]), end=str(days[-1]), **values,
                            total_followers=daily[end].get('total_followers'),
                            new_followers_per_thousand_views=round(
                                1000 * values['new_followers'] / values['views'], 2)
                            if values['views'] else None))
    if windows:
        return dict(scope='account_daily_export', platform=platform, archive_date=str(archive_day),
                    view_metric='播放量' if platform == 'douyin' else '观看量',
                    windows=windows, sources=sources)
    return None


def load(as_of=None, *, archive_root=ARCHIVES):
    records, sources, errors, experiments, accounts = [], [], [], [], {}
    folders = []
    for folder in sorted(archive_root.glob('operations-*')):
        match = re.fullmatch(r'operations-(\d{8})(?:-.+)?', folder.name)
        if folder.is_dir() and match:
            try:
                day = date.fromisoformat(match[1])
            except ValueError as error:
                errors.append(dict(source=str(folder), error=str(error)))
                continue
            if as_of is None or day <= as_of:
                folders.append((day, folder))
    for day, folder in folders:
        review = folder.parent.parent / f'operations-growth-review-{day:%Y%m%d}.md'
        descriptor = folder / 'import.json'
        metadata = {}
        if descriptor.is_file():
            try:
                descriptor_data = json.loads(descriptor.read_text())
                if not isinstance(descriptor_data, dict) or not isinstance(
                        descriptor_data.get('work_exports', {}), dict):
                    raise ValueError('Archive descriptor requires a work_exports object')
                metadata = descriptor_data
            except (OSError, ValueError) as error:
                errors.append(dict(source=str(descriptor), error=str(error)))
        for platform, filename in WORK_FILES.items():
            path = folder / filename
            if not path.is_file():
                continue
            try:
                options = metadata.get('work_exports', {}).get(platform, {})
                if not isinstance(options, dict):
                    raise ValueError('Work export options must be an object')
                timestamp = options.get('observed_at')
                if timestamp:
                    stamp = datetime.fromisoformat(timestamp)
                    if stamp.utcoffset() is None or stamp.astimezone(TZ).date() != day:
                        raise ValueError('Work export timestamp does not match the archive day')
                provenance, imported = read_export(
                    path, account='channel-export', platform=platform, observed_at=timestamp,
                    skip_rows=int(platform == 'xiaohongshu'), source=str(path),
                    missing_metrics=options.get('missing_metrics'))
                sources.append(dict(path=str(path), sha256=provenance['sha256'], platform=platform,
                                    archive_date=str(day), observed_at=timestamp,
                                    time_basis=options.get('time_basis', 'UNKNOWN'),
                                    metadata=str(descriptor) if options else None,
                                    rows=len(imported)))
                records.extend(dict(row, archive_source=str(path), archive_date=str(day),
                                    attribution_scope='platform_work_cumulative') for row in imported)
            except IMPORT_ERRORS as error:
                errors.append(dict(source=str(path), error=str(error)))
        for platform in DAILY_FILES:
            try:
                window = account_windows(folder, platform, day)
                previous = accounts.get(platform)
                if window and (not previous or window['windows'][-1]['end'] >= previous['windows'][-1]['end']):
                    accounts[platform] = window
            except IMPORT_ERRORS as error:
                errors.append(dict(source=str(folder), platform=platform, error=str(error)))
        experience_path = folder / 'content-experience.json'
        if experience_path.is_file():
            try:
                experiments.extend(dict(row, recorded_at=datetime.combine(day, datetime.min.time(), TZ).isoformat(),
                                        archive_source=str(experience_path))
                                   for row in content_experience.validate_experiments(
                                       json.loads(experience_path.read_text())))
            except (OSError, ValueError) as error:
                errors.append(dict(source=str(experience_path), error=str(error)))
        if review.is_file() and any(row['archive_date'] == str(day) for row in sources):
            for source in sources:
                if source['archive_date'] == str(day):
                    source['review'] = str(review)
    return records, experiments, dict(
        latest_archive_date=max((row['archive_date'] for row in sources), default=None),
        latest_discovered_date=str(folders[-1][0]) if folders else None,
        latest_work_archive_dates={platform: max(
            (row['archive_date'] for row in sources if row['platform'] == platform), default=None)
            for platform in WORK_FILES},
        work_exports=sources, account_windows=accounts, errors=errors)
