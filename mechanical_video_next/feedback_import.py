"""Adapt creator exports to the existing feedback snapshot schema."""
import csv
from datetime import datetime, time, timedelta
import hashlib
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from . import feedback

ALIASES = {
    '作品ID': 'video_id', '视频ID': 'video_id', '作品名称': 'title', '作品标题': 'title', '视频标题': 'title',
    '选题': 'topic', '发布时间': 'published_at', '采集时间': 'observed_at', '体裁': 'format',
    '视频实际时长': 'duration_seconds', '视频时长': 'duration_seconds', '选题分类': 'content_family',
    '机械机构分类': 'principles', '视频制作版本': 'upload_version', '制作策略': 'creative_strategy',
    '播放量': 'views', '2s跳出率': 'bounce_2s', '2秒跳出率': 'bounce_2s',
    '5s完播率': 'retention_5s', '5秒完播率': 'retention_5s', '完播率': 'completion_rate',
    '平均播放时长': 'average_watch_seconds', '平均观看时长': 'average_watch_seconds',
    '点赞量': 'likes', '点赞数': 'likes', '评论量': 'comments', '评论数': 'comments',
    '收藏量': 'saves', '收藏数': 'saves', '分享量': 'shares', '分享数': 'shares',
    '粉丝增量': 'attributed_followers', '吸粉量': 'attributed_followers', '涨粉数': 'attributed_followers',
    '封面点击率': 'cover_click_rate', '流量来源': 'traffic_source', '观众画像': 'audience_profile',
    '制作任务': 'production_task',
    '笔记标题': 'title', '首次发布时间': 'published_at', '审核状态': 'publication_status',
    '观看量': 'views', '曝光': 'impressions', '点赞': 'likes', '评论': 'comments',
    '收藏': 'saves', '分享': 'shares', '涨粉': 'attributed_followers', '人均观看时长': 'average_watch_seconds',
}
SECONDS = {'average_watch_seconds', 'duration_seconds', *feedback.AUDIENCE_SECONDS}
NUMERIC = {*feedback.METRICS, *feedback.RATES, *feedback.AUDIENCE_METRICS, *SECONDS}
FIELDS = NUMERIC | {
    'video_id', 'title', 'topic', 'published_at', 'observed_at', 'format', 'content_family',
    'principles', 'upload_version', 'creative_strategy', 'traffic_source', 'audience_profile',
    'production_task', 'topic_id', 'attribution_scope', 'publication_status',
}
MISSING = {'', '-', '—', 'UNKNOWN', 'N/A'}


def markdown_rows(text):
    header = None
    for line_number, line in enumerate(text.splitlines(), 1):
        if '|' not in line:
            header = None
            continue
        first, _, last = line.strip().partition('|')
        if first or not last:
            continue
        cells = [part.strip() for part in re.split(r'(?<!\\)\|', last.rstrip('|'))]
        if all(re.fullmatch(r':?-{3,}:?', cell) for cell in cells):
            continue
        if header is None:
            header = cells
            yield line_number, header
            continue
        yield line_number, cells


def table(path, sheet, columns, *, skip_rows=0):
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as stream:
            rows = enumerate(csv.reader(stream), 1)
            yield from named_rows(rows, columns)
    elif path.suffix.lower() in {'.md', '.markdown'}:
        yield from named_rows(markdown_rows(path.read_text(encoding='utf-8-sig')), columns)
    elif path.suffix.lower() == '.xlsx':
        from openpyxl import load_workbook

        book = load_workbook(path, read_only=True, data_only=True)
        try:
            if sheet is None and len(book.worksheets) != 1:
                raise ValueError('Choose an Excel worksheet with --sheet')
            worksheet = book[sheet] if sheet else book.active
            rows = ((index, row) for index, row in enumerate(worksheet.values, 1) if index > skip_rows)
            yield from named_rows(rows, columns)
        finally:
            book.close()
    else:
        raise ValueError('Supported export formats are CSV, XLSX, Markdown and feedback JSON')


def named_rows(rows, columns):
    rows = iter((i, row) for i, row in rows if any(value is not None and value != '' for value in row))
    header = next(rows, None) if columns is None else (0, columns)
    if header is None:
        raise ValueError('The export has no header')
    names = [str(value).strip() if value is not None else '' for value in header[1]]
    named = [name for name in names if name]
    if len(named) != len(set(named)):
        raise ValueError('The export contains duplicate column headers')
    for index, row in rows:
        if len(row) > len(names):
            raise ValueError(f'Row {index} has more fields than its header')
        yield index, {name or f'column_{col}': value
                      for col, (name, value) in enumerate(zip(names, row), 1)}


def normalized_value(field, value, tz):
    if value is None or isinstance(value, str) and value.strip() in MISSING:
        return None
    if field in {'published_at', 'observed_at'}:
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, str) and '年' in value:
            parsed = datetime.strptime(value.strip(), '%Y年%m月%d日%H时%M分%S秒')
        else:
            stamp = str(value).strip()
            if 'T' not in stamp and ' ' not in stamp:
                raise ValueError('Use a real date and clock time for snapshot timestamps')
            parsed = datetime.fromisoformat(stamp)
        return (parsed if parsed.tzinfo else parsed.replace(tzinfo=tz)).isoformat()
    if field == 'video_id' and isinstance(value, int | float):
        if abs(value) >= 10**15 or int(value) != value:
            raise ValueError('Import long video IDs as text to preserve Excel precision')
        return str(int(value))
    if field == 'format':
        label = str(value).strip().lower()
        if label == 'video' or '视频' in label:
            return 'video'
        if label in {'image', 'photo', 'image_text'} or '图文' in label or '张图' in label:
            return 'image_text'
        return None
    if field not in NUMERIC:
        return str(value).strip()
    if field in SECONDS and isinstance(value, timedelta):
        return value.total_seconds()
    if field in SECONDS and isinstance(value, time):
        return value.hour*3600 + value.minute*60 + value.second + value.microsecond/1_000_000
    raw = str(value).strip().replace(',', '').removesuffix('秒').strip()
    if field in SECONDS and ':' in raw and re.fullmatch(r'\d+(?::[0-5]?\d){1,2}(?:\.\d+)?', raw):
        return sum(float(part)*60**position for position, part in enumerate(reversed(raw.split(':'))))
    if raw.endswith('%') and (field in feedback.RATES or field in feedback.AUDIENCE_RATES):
        return float(raw[:-1]) / 100
    return float(raw)


def read_export(path, *, account, observed_at=None, timezone='Asia/Shanghai', mapping=None,
                columns=None, sheet=None, source=None, platform='douyin', skip_rows=0,
                missing_metrics=None):
    if not isinstance(account, str) or not account.strip():
        raise ValueError('Provide the account for this export')
    mapping = mapping or {}
    if not isinstance(mapping, dict) or any(value is not None and
                                            (not isinstance(value, str) or value not in FIELDS)
                                            for value in mapping.values()):
        raise ValueError('Map each source header to a documented field or null')
    if columns is not None and (not isinstance(columns, list) or
                                any(not isinstance(name, str) for name in columns)):
        raise ValueError('Headerless columns require a JSON array of names')
    tz = ZoneInfo(timezone)
    observed_at = normalized_value('observed_at', observed_at, tz) if observed_at else None
    provenance = {'source': source or str(path.resolve()), 'filename': path.name,
                  'local_path': str(path.resolve()),
                  'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'sheet': sheet,
                  'reported_observed_at': observed_at, 'timezone': timezone, 'mapping': mapping,
                  'headerless_columns': columns}
    records = []
    if path.suffix.lower() == '.json':
        rows = json.loads(path.read_text())
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError('Feedback JSON must contain a list of snapshots')
        for index, row in enumerate(rows, 1):
            if row.get('platform') not in (None, platform) or row.get('account_id') not in (None, account):
                raise ValueError(f'Row {index} does not match the declared {platform} account')
            records.append(feedback.ingest(dict(
                row, platform=platform, account_id=account,
                video_id=normalized_value('video_id', row.get('video_id'), tz),
                format=normalized_value('format', row.get('format'), tz),
                published_at=normalized_value('published_at', row.get('published_at'), tz),
                observed_at=normalized_value('observed_at', row.get('observed_at'), tz) or observed_at,
                export_row=index), root=path.parent))
        if not records:
            raise ValueError('The export contains no work rows')
        return provenance, records
    for index, original in table(path, sheet, columns, skip_rows=skip_rows):
        try:
            values, unknown = {}, {}
            for name, raw in original.items():
                field = mapping.get(name, ALIASES.get(name, name if name in FIELDS else None))
                if field is None:
                    if raw is not None and raw != '':
                        unknown[name] = str(raw)
                    continue
                value = normalized_value(field, raw, tz)
                if field == 'format' and value is None and raw not in (None, ''):
                    unknown[name] = str(raw)
                if value is not None:
                    if field in values and values[field] != value:
                        raise ValueError(f'Conflicting columns for {field}')
                    values[field] = value
            if not (values.get('video_id') or values.get('title') or values.get('topic')):
                raise ValueError('A work row needs a platform ID, title or topic')
            title = values.get('title') or values.get('topic')
            for field in (missing_metrics or {}).get(title, ()):
                values.pop(field, None)
            identity = values.get('published_at') or provenance['sha256']
            if 'video_id' not in values:
                key = json.dumps([identity, title], ensure_ascii=False).encode()
                values['video_id'] = 'export:' + hashlib.sha256(key).hexdigest()[:24]
                values['id_basis'] = 'exact_title_and_publication' if values.get('published_at') else 'source_row_title'
            else:
                values['id_basis'] = 'platform'
            observed = values.pop('observed_at', observed_at)
            values.update(platform=platform, account_id=account, observed_at=observed,
                          title=title, export_row=index, unmapped_fields=unknown)
            records.append(feedback.ingest(values))
        except (TypeError, ValueError) as error:
            raise ValueError(f'{path.name} row {index}: {error}') from error
    if not records:
        raise ValueError('The export contains no work rows')
    return provenance, records
