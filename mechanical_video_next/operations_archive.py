"""Read the channel's versioned creator exports through the feedback importer."""
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile
from zoneinfo import ZoneInfo

from . import content_experience, feedback
from .feedback_import import ALIASES, NUMERIC, normalized_value, read_export, table

ARCHIVES = Path('docs/plans/evidence')
TZ = ZoneInfo('Asia/Shanghai')
ROOT = Path(__file__).resolve().parents[1]
BROWSER = Path('/Users/lmj/.local/bin/ego-browser')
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


def creator_page_rows(platform, payload):
    if platform == 'xiaohongshu':
        header, *rows = payload
        for values in rows:
            row = dict(zip(header, values, strict=True))
            title, marker, stamp = row['笔记基础信息'].rpartition('\n发布于')
            if not marker:
                raise ValueError('Missing Xiaohongshu publication time')
            row['人均观看时长'] = row['人均观看时长'].removesuffix('s')
            yield dict(row, title=title, published_at=stamp, **{'观看量': row['观看']})
        return

    work = re.compile(
        r'^(?P<duration>\d{2}:\d{2})\n(?P<title>.*?)\n编辑作品\n设置权限\n'
        r'(?:作品置顶|取消置顶)\n分享\n删除作品\n'
        r'(?P<stamp>\d{4}年\d{2}月\d{2}日 \d{2}:\d{2})\n'
        r'(?P<metrics>(?:(?:播放|点赞|评论|分享|收藏|完播率|2秒跳出率|吸粉量)\n[^\n]+\n?)+)',
        re.MULTILINE | re.DOTALL)
    for match in work.finditer(payload):
        fields = match['metrics'].splitlines()
        row = dict(zip(fields[::2], fields[1::2], strict=True))
        views = row.pop('播放')
        yield dict(row, title=match['title'], views_display=views,
                   views=float(views[:-1]) * 10_000 if views.endswith('万') else views,
                   duration_seconds=match['duration'], format='video',
                   published_at=datetime.strptime(match['stamp'], '%Y年%m月%d日 %H:%M'))


def read_creator_page(path, platform, source_format):
    if source_format == 'creator_page' and platform in {'douyin', 'xiaohongshu'}:
        data = json.loads(path.read_text())
        timestamp = normalized_value('observed_at', data['capturedAt'], TZ)
        rows = creator_page_rows(platform, data['data'])
    elif source_format == 'wechat_rolling_week' and platform == 'wechat':
        timestamp = None
        rows = (dict(row, title=row['视频描述'].strip(), format='video',
                     published_date=date.fromisoformat(row['发布时间'].replace('/', '-')).isoformat(),
                     attribution_scope='platform_work_last_7d',
                     attributed_followers=row['关注量'], likes=row['喜欢'])
                for _, row in table(path, None, None))
    else:
        raise ValueError('Unsupported archive work export format')

    records = []
    for index, row in enumerate(rows, 1):
        publication = normalized_value('published_at', row.get('published_at'), TZ)
        identity = json.dumps([publication or row.get('published_date'), row['title']], ensure_ascii=False)
        values = {field: normalized_value(field, value, TZ) for key, value in row.items()
                  if (field := ALIASES.get(key, key)) in NUMERIC}
        values.update({key: row[key] for key in ('format', 'published_date', 'views_display',
                                                'attribution_scope') if key in row})
        records.append(feedback.ingest(dict(
            values, platform=platform, account_id='channel-export', title=row['title'],
            published_at=publication, observed_at=timestamp, export_row=index,
            video_id='export:' + sha256(identity.encode()).hexdigest()[:24])))
    if not records:
        raise ValueError('The export contains no work rows')
    return {'sha256': sha256(path.read_bytes()).hexdigest()}, records, timestamp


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
        exports = metadata.get('work_exports', {})
        for platform in dict.fromkeys((*WORK_FILES, *exports)):
            path = folder
            try:
                options = exports.get(platform, {})
                if not isinstance(options, dict):
                    raise ValueError('Work export options must be an object')
                filename = options.get('file', WORK_FILES.get(platform))
                if not isinstance(filename, str) or filename != Path(filename).name:
                    raise ValueError('Work export must name a file in its archive folder')
                path = folder / filename
                if 'file' not in options and not path.is_file():
                    continue
                timestamp = options.get('observed_at')
                if source_format := options.get('source_format'):
                    provenance, imported, timestamp = read_creator_page(path, platform, source_format)
                else:
                    provenance, imported = read_export(
                        path, account='channel-export', platform=platform, observed_at=timestamp,
                        skip_rows=int(platform == 'xiaohongshu'), source=str(path),
                        missing_metrics=options.get('missing_metrics'))
                if timestamp:
                    stamp = datetime.fromisoformat(timestamp)
                    if stamp.utcoffset() is None or stamp.astimezone(TZ).date() != day:
                        raise ValueError('Work export timestamp does not match the archive day')
                sources.append(dict(path=str(path), sha256=provenance['sha256'], platform=platform,
                                    archive_date=str(day), observed_at=timestamp,
                                    time_basis=options.get('time_basis', 'UNKNOWN'),
                                    metadata=str(descriptor) if options else None,
                                    rows=len(imported)))
                records.extend(dict(row, archive_source=str(path), archive_date=str(day),
                                    attribution_scope=row.get('attribution_scope',
                                                              'platform_work_cumulative'))
                               for row in imported)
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
            for platform in dict.fromkeys((*WORK_FILES, *(row['platform'] for row in sources)))},
        work_exports=sources, account_windows=accounts, errors=errors)


def collect_current(now, *, force=False):
    """Capture private creator exports and append a timestamped public observation."""
    from .workflow import lock

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('now must be timezone-aware')
    store = ROOT / 'output/operations/live-capture'
    receipt = store / 'latest.json'
    with lock(ROOT / 'work/creator-observations.lock', wait=True):
        previous = {}
        if receipt.is_file():
            try:
                previous = json.loads(receipt.read_text())
            except (OSError, ValueError):
                previous = {}
        attempted = previous.get('attempted_at')
        if attempted and not force:
            try:
                age = now - datetime.fromisoformat(attempted)
            except ValueError:
                age = timedelta(days=3650)
            interval = timedelta(hours=6) if previous.get('status') in ('OBSERVED', 'PARTIAL') else timedelta(minutes=10)
            if timedelta(0) <= age < interval:
                return dict(status='COOLDOWN', attempted_at=attempted,
                            last_status=previous.get('status'),
                            observations=previous.get('observations', {}),
                            platforms=previous.get('platforms', {}))

        if not BROWSER.is_file():
            outcome = dict(status='UNAVAILABLE', attempted_at=now.isoformat(), reason='ego-browser unavailable')
        else:
            stamp = now.astimezone(TZ).strftime('%Y-%m-%d-%H%M%S')
            raw = store / stamp
            raw.mkdir(parents=True, exist_ok=True, mode=0o700)
            source = (ROOT / 'scripts/creator_observations.js').read_text()
            script = source.replace('OUTPUT_DIR', json.dumps(str(raw)))
            try:
                process = subprocess.run([str(BROWSER), 'nodejs', '-e', script],
                                         capture_output=True, text=True, timeout=220)
                prefix = 'CREATOR_CAPTURE '
                line = next((row[len(prefix):] for row in (process.stdout + '\n' + process.stderr).splitlines()
                             if row.startswith(prefix)), None)
                if process.returncode or line is None:
                    outcome = dict(status='UNAVAILABLE', attempted_at=now.isoformat(),
                                   reason=f'creator snapshot unavailable (exit {process.returncode})')
                else:
                    captured = json.loads(line)
                    if captured.get('status') != 'OBSERVED':
                        outcome = dict(status=captured.get('status', 'UNAVAILABLE'),
                                       attempted_at=now.isoformat(), platforms=captured.get('platforms', {}))
                    else:
                        from operations.import_exports import import_exports

                        imported = import_exports(raw, ROOT / 'operations/observations', stamp)
                        incomplete = any(event.get('status') != 'OBSERVED'
                                         for rows in captured.get('platforms', {}).values() for event in rows)
                        state = 'PARTIAL' if incomplete else 'OBSERVED'
                        outcome = dict(status=state if imported.get('status') == 'imported' else 'UNAVAILABLE',
                                       attempted_at=now.isoformat(),
                                       platforms=captured.get('platforms', {}), observations=imported,
                                       source_dir=str(raw.relative_to(ROOT)))
            except (subprocess.SubprocessError, *IMPORT_ERRORS) as error:
                outcome = dict(status='UNAVAILABLE', attempted_at=now.isoformat(),
                               reason=type(error).__name__)
            if outcome.get('status') == 'UNAVAILABLE' and any(raw.iterdir()):
                available = tuple(p.name for p in sorted(raw.iterdir()) if p.is_file())
                try:
                    from operations.import_exports import import_exports

                    imported = import_exports(raw, ROOT / 'operations/observations', stamp)
                except IMPORT_ERRORS:
                    imported = {'status': 'unavailable', 'outputs': {}}
                outcome = dict(status='PARTIAL' if imported.get('status') == 'imported' else 'UNAVAILABLE',
                               attempted_at=now.isoformat(), reason=outcome.get('reason', 'incomplete collection'),
                               captured_files=available, observations=imported,
                               source_dir=str(raw.relative_to(ROOT)))
        store.mkdir(parents=True, exist_ok=True, mode=0o700)
        content_experience.atomic_write(receipt, outcome)
        return outcome
