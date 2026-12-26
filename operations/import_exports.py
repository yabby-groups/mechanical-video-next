"""Import de-identified operating observations from a creator export directory."""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from datetime import date, datetime
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from warnings import catch_warnings, filterwarnings
from zoneinfo import ZoneInfo
from zipfile import is_zipfile, BadZipFile

from openpyxl import load_workbook


ZONE = ZoneInfo("Asia/Shanghai")
DOUYIN_WORKS = "https://creator.douyin.com/creator-micro/content/manage"
DOUYIN_DETAIL = "https://creator.douyin.com/creator-micro/work-management/work-detail/"
XHS_WORKS = "https://creator.xiaohongshu.com/statistics/data-analysis"
WORK_EXPORTS = (
    ("douyin", "douyin-works.xlsx", DOUYIN_WORKS, "作品名称", "发布时间"),
    ("xiaohongshu", "xiaohongshu-works.xlsx", XHS_WORKS, "笔记标题", "首次发布时间"),
    ("wechat_channels", "wechat-channels-works.xlsx", "https://channels.weixin.qq.com/platform/statistic/post",
     "视频描述", "发布时间"),
)
ACCOUNT_EXPORTS = (
    ("douyin", ("douyin-account-0.xlsx", "douyin-account-1.xlsx")),
    ("xiaohongshu", ("xhs-views.xlsx", "xhs-followers.xlsx")),
)
DETAIL_FIELDS = (
    "播放量", "点赞量", "评论量", "分享量", "收藏量", "弹幕量", "完播率", "2s跳出率",
    "涨粉量", "脱粉量", "粉丝播放占比", "平均播放时长", "5s完播率", "平均播放占比",
    "点赞率", "评论率", "分享率", "收藏率", "不感兴趣率",
)
RATE_TOKEN = re.compile(r"(?:\d+(?:\.\d+)?%?|[-—]+)\Z")
TIME_TOKEN = re.compile(r"(?:\d+:)?\d{2}:\d{2}\Z")
COMMENT_TIME = re.compile(r"(?:\d{4}-\d{2}-\d{2}|\d{2}月\d{2}日) \d{2}:\d{2}\Z")
PUBLICATION_TOKEN = re.compile(r"\d{4}年\d{2}月\d{2}日\s+\d{2}:\d{2}\Z")
CONTACT = re.compile(
    r"https?://\S+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|@[\w.-]+|"
    r"(?<!\d)1[3-9]\d{9}(?!\d)|(?:微信号|手机号|QQ号|电话|身份证号)\s*[:：]?\s*[\w-]+",
    re.IGNORECASE,
)


def display(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def source(path):
    resolved = path.resolve()
    try:
        locator = resolved.relative_to(Path.cwd()).as_posix()
    except ValueError:
        locator = path.name
    return {
        "source": locator,
        "source_sha256": sha256(path.read_bytes()).hexdigest(),
        "observed_at": datetime.fromtimestamp(path.stat().st_mtime, ZONE).isoformat(timespec="seconds"),
    }


def channel_daily_sources(evidence_root=Path("docs/plans/evidence"),
                          existing_daily=Path("operations/observations/2026-12-21-account-daily.csv")):
    """Read archived Channels daily CSVs without assigning an unknown capture time."""
    evidence_root, existing_daily = Path(evidence_root), Path(existing_daily)
    specs = (
        ("20261218", "wechat-video.csv", "traffic", "12/18 archive batch; exact CSV export time unavailable"),
        ("20261218", "wechat-fans.csv", "followers", "12/18 archive batch; exact CSV export time unavailable"),
        ("20261220", "wechat-video-30d.csv", "traffic", "12/20 archive batch; exact CSV export time unavailable"),
        ("20261220", "wechat-fans.csv", "followers", "12/20 archive batch; exact CSV export time unavailable"),
    )
    previous = {}
    if existing_daily.is_file():
        with existing_daily.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("platform") == "wechat_channels":
                    previous[row["platform_date_asia_shanghai"]] = row
    seen = {}
    snapshots = []
    for archive_day, filename, kind, time_basis in specs:
        path = evidence_root / ("operations-" + archive_day) / filename
        if not path.is_file():
            continue
        raw = path.read_bytes()
        text = None
        for encoding in ("utf-8-sig", "gb18030"):
            try:
                text = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise ValueError(f"Unknown CSV encoding: {path}")
        table = list(csv.reader(io.StringIO(text, newline="")))
        header_index = next((i for i, row in enumerate(table) if row and row[0].strip() == "时间"), None)
        if header_index is None:
            raise ValueError(f"Missing Channels daily header: {path}")
        headers = table[header_index]
        required = {"时间", "播放", "推荐", "喜欢", "评论", "分享", "关注"} if kind == "traffic" else {
            "时间", "净增关注", "新增关注", "取消关注", "关注者总数"}
        if not required <= set(headers):
            raise ValueError(f"Unexpected Channels daily columns: {path}")
        rows = []
        dates = set()
        for source_row, values in enumerate(table[header_index + 1:], header_index + 2):
            if not values or not any(str(value).strip() for value in values):
                continue
            values = values[:len(headers)] + [""] * max(0, len(headers) - len(values))
            raw_fields = dict(zip(headers, values, strict=True))
            stamp = as_time(raw_fields["时间"])
            if stamp is None:
                try:
                    stamp = datetime.strptime(raw_fields["时间"], "%Y/%m/%d").replace(tzinfo=ZONE)
                except ValueError:
                    stamp = None
            if stamp is None:
                raise ValueError(f"Invalid Channels daily date at {path}:{source_row}")
            day = stamp.date().isoformat()
            dates.add(day)
            signature = json.dumps([kind, day, raw_fields], ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":"))
            key = sha256(signature.encode()).hexdigest()
            duplicate = seen.get(key)
            if duplicate is None:
                seen[key] = {"source": path.as_posix(), "source_row": source_row}
            existing = previous.get(day)
            match_fields = []
            if existing:
                pairs = ({"播放": "traffic", "关注": "new_follows"} if kind == "traffic" else {
                    "净增关注": "net_follows", "新增关注": "new_follows",
                    "取消关注": "unfollows", "关注者总数": "follower_total"})
                match_fields = [native for native, field in pairs.items()
                                if raw_fields.get(native) != "" and str(existing.get(field, "")) ==
                                str(raw_fields.get(native, ""))]
            rows.append(dict(platform_date=day, source_row=source_row, source_row_id=key,
                             raw_fields=raw_fields,
                             existing_observation=(str(existing_daily) if match_fields else None),
                             existing_fields=match_fields,
                             duplicate_source_row=duplicate))
        if not rows:
            raise ValueError(f"No Channels daily data rows: {path}")
        resolved = path.resolve()
        try:
            locator = resolved.relative_to(Path.cwd()).as_posix()
        except ValueError:
            locator = path.as_posix()
        snapshots.append(dict(
            platform="wechat_channels", kind=kind, archive_date="2026-" + archive_day[4:6] + "-" + archive_day[6:],
            source=locator, source_sha256=sha256(raw).hexdigest(), source_bytes=len(raw),
            observed_at="UNKNOWN", time_basis=time_basis, headers=headers, rows=rows,
            window_start=min(dates), window_end=max(dates), row_count=len(rows)))
    if len(snapshots) != len(specs):
        raise ValueError("One or more archived Channels daily CSVs are unavailable")
    return dict(
        schema="mechanical_video_next.channels_daily_sources.v1", platform="wechat_channels",
        existing_daily_observation=str(existing_daily),
        deduplication="Identical metric/date/raw fields share source_row_id; each source snapshot and row pointer remains present.",
        snapshots=snapshots,
        summary=dict(snapshots=len(snapshots), source_rows=sum(row["row_count"] for row in snapshots),
                     unique_metric_date_rows=len(seen), duplicate_source_rows=sum(
                         row["duplicate_source_row"] is not None for snapshot in snapshots for row in snapshot["rows"]),
                     existing_core_matches=sum(bool(row["existing_fields"])
                                               for snapshot in snapshots for row in snapshot["rows"]),
                     added_to_existing_daily=0))


def worksheet_rows(path):
    if path.name == "wechat-channels-works.xlsx" and not is_zipfile(path):
        # Channels has also served CSV from the same download control.
        raw = path.read_bytes()
        for encoding in ("utf-8-sig", "gb18030"):
            try:
                return {"CSV": list(csv.reader(io.StringIO(raw.decode(encoding))))}
            except UnicodeDecodeError:
                continue
        raise ValueError("Unrecognized Channels export encoding")
    with catch_warnings():
        filterwarnings("ignore", message="Workbook contains no default style", module="openpyxl")
        workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        return {
            sheet.title: [list(map(display, row)) for row in sheet.values]
            for sheet in workbook
        }
    finally:
        workbook.close()


def as_time(value):
    if not value:
        return None
    text = str(value).replace("年", "-").replace("月", "-").replace("日", " ")
    text = " ".join(text.replace("时", ":").replace("分", ":").replace("秒", "").split())
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(ZONE) if stamp.tzinfo else stamp.replace(tzinfo=ZONE)


def age_hours(published, observed):
    if not published:
        return None
    hours = (datetime.fromisoformat(observed) - datetime.fromisoformat(published)).total_seconds() / 3600
    return round(hours, 4) if hours >= 0 else None


def title_key(value):
    headline = re.split(r"[？?！!。\n#]", value, maxsplit=1)[0]
    return "".join(char for char in headline.casefold() if char.isalnum())


def match_key(platform, title, published):
    if not title or not published or "T" not in published:
        return None
    return platform, title_key(title), published[:16]


def batch_time(prefix):
    return datetime.strptime(prefix, "%Y-%m-%d-%H%M%S" if len(prefix) > 10 else "%Y-%m-%d")


def prior_bindings(directory, prefix):
    index = defaultdict(list)
    release_index = directory / "historical-release-index.jsonl"
    releases_by_id = {}
    if release_index.is_file():
        for line in release_index.read_text().splitlines():
            row = json.loads(line)
            platform, published = row["platform"], row.get("first_published_at")
            record = {
                "project_work_id": row.get("topic_id"),
                "platform_work_id": row.get("platform_work_id"),
                "release_key": row["uid"],
            }
            if row.get("platform_work_id"):
                releases_by_id[platform, row["platform_work_id"]] = record
            if row.get("kind") != "频道机械视频":
                continue
            titles = [row.get("published_title"), row.get("title"), *row.get("evidence_titles", [])]
            for title in titles:
                if key := match_key(platform, title, published):
                    index[key].append(record)
    cutoff = batch_time(prefix)
    for path in sorted(directory.glob("*-work-rows.json")):
        found = re.fullmatch(r"(\d{4}-\d{2}-\d{2}(?:-\d{6})?)-work-rows\.json", path.name)
        if not found or batch_time(found[1]) >= cutoff:
            continue
        for batch in json.loads(path.read_text()):
            for work in batch["works"]:
                if not work.get("project_work_id") and not work.get("platform_work_id"):
                    continue
                key = match_key(batch["platform"], work.get("title"), work.get("published_at"))
                if key:
                    index[key].append(work)
    return index, releases_by_id


def binding(index, platform, title, published):
    rows = index.get(match_key(platform, title, published), ())
    result = {}
    for field in ("project_work_id", "platform_work_id", "release_key"):
        values = {row[field] for row in rows if row.get(field)}
        result[field] = next(iter(values)) if len(values) == 1 else None
    return result


def detail_heading(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for number, line in enumerate(lines):
        if number >= 2 and PUBLICATION_TOKEN.fullmatch(line) and TIME_TOKEN.fullmatch(lines[number - 2]):
            timestamp = as_time(line)
            return lines[number - 1], timestamp.isoformat(timespec="minutes"), lines[number - 2]
    return None, None, None


def detail_metrics(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    fields = {}
    for number, line in enumerate(lines[:-1]):
        candidate = lines[number + 1]
        if line in DETAIL_FIELDS and line not in fields and RATE_TOKEN.fullmatch(candidate):
            unit = lines[number + 2] if number + 2 < len(lines) else ""
            # Preserve displayed scale units. In particular, "2.39" followed by
            # "万" is a rounded display value, not an exact integer denominator.
            fields[line] = candidate + unit if unit in ("%", "秒", "万", "亿") else candidate
    if "流量来源" in lines:
        channels = lines[lines.index("流量来源") + 1 :]
        for number, line in enumerate(channels[:-1]):
            if line in ("推荐页", "朋友页", "个人主页", "其他", "搜索", "关注页", "同城页"):
                candidate = channels[number + 1]
                if candidate.endswith("%") and RATE_TOKEN.fullmatch(candidate):
                    fields[f"流量来源·{line}"] = candidate
    return fields


def work_record(platform, title, published, observed, assigned, metrics, **details):
    return {
        **assigned,
        "title": title,
        "published_at": published,
        "age_hours": age_hours(published, observed),
        "metrics_original": metrics,
        **details,
    }


def export_batches(directory, bindings, details_by_id):
    batches = []
    for platform, filename, url, title_column, date_column in WORK_EXPORTS:
        path = directory / filename
        if not path.is_file():
            continue
        provenance = source(path)
        works = []
        try:
            sheets = worksheet_rows(path)
        except (BadZipFile, ValueError, OSError):
            continue
        for sheet, rows in sheets.items():
            header = None
            for row_number, row in enumerate(rows, 1):
                if title_column in row and date_column in row:
                    header = row
                    continue
                if header is None or not any(cell is not None and cell != "" for cell in row):
                    continue
                values = dict((key, value) for key, value in zip(header, row) if key)
                raw_title, raw_date = values.pop(title_column, None), values.pop(date_column, None)
                if not isinstance(raw_title, str) or not raw_title.strip():
                    continue
                stamp = as_time(raw_date)
                published = stamp.isoformat() if stamp else None
                media_format = values.pop("体裁", "视频" if platform == "wechat_channels" else None)
                state = values.pop("审核状态", None)
                assigned = binding(bindings, platform, raw_title, published) if "视频" in (media_format or "") else {
                    "project_work_id": None, "platform_work_id": None, "release_key": None,
                }
                if platform == "wechat_channels" and values.get("视频ID"):
                    assigned["platform_work_id"] = str(values.pop("视频ID"))
                title = CONTACT.sub("[联系信息已隐去]", raw_title) if any(assigned.values()) else None
                detail = details_by_id.get(assigned["platform_work_id"], {}) if platform == "douyin" else {}
                works.append(work_record(
                    platform, title, published, provenance["observed_at"], assigned, values,
                    title_sha256=sha256(raw_title.encode()).hexdigest(), platform_format=media_format,
                    platform_status=state, published_at_original=raw_date, source_sheet=sheet,
                    source_row=row_number, platform_work_id_evidence=detail.get("source"),
                    displayed_duration=detail.get("displayed_duration"),
                ))
        batches.append({
            "platform": platform, **provenance, "platform_source": url,
            "source_view": {"douyin": "创作者中心作品数据导出", "xiaohongshu": "创作服务平台笔记数据导出",
                            "wechat_channels": "视频号助手视频数据导出"}[platform],
            "window": "平台导出时显示的作品累计", "rate_unit": "ratio", "works": works,
        })
    return batches


def collect_details(directory, bindings, releases):
    details = []
    latest = {}
    grouped = defaultdict(list)
    for path in sorted(directory.glob("dy-*.txt")):
        if match := re.fullmatch(r"dy-(\d+)-(overview|traffic(?:-settled)?)\.txt", path.name):
            grouped[match[1]].append((match[2], path))
    for work_id, files in grouped.items():
        preferred = next((path for kind, path in files if kind == "overview"), files[0][1])
        title, published, duration = detail_heading(preferred.read_text())
        assigned = {
            **binding(bindings, "douyin", title, published),
            **releases.get(("douyin", work_id), {}),
            "platform_work_id": work_id,
        }
        heading_source = {**source(preferred), "platform_source": DOUYIN_DETAIL + work_id}
        latest[work_id] = {"title": title, "published_at": published, "displayed_duration": duration,
                           "binding": assigned, "source": heading_source}
        if key := match_key("douyin", title, published):
            bindings[key].append(assigned)
        for kind, path in files:
            provenance = source(path)
            metrics = detail_metrics(path.read_text())
            if metrics:
                details.append({
                    "platform": "douyin", **provenance, "platform_source": DOUYIN_DETAIL + work_id,
                    "source_view": f"单篇{('总览' if kind == 'overview' else '流量分析')}",
                    "window": "后台单篇当前显示", "works": [work_record(
                        "douyin", CONTACT.sub("[联系信息已隐去]", title) if title else None,
                        published, provenance["observed_at"], assigned, metrics,
                        displayed_duration=duration, platform_format="视频",
                    )],
                })
    return details, latest


def account_batches(directory):
    results = []
    for platform, filenames in ACCOUNT_EXPORTS:
        for filename in filenames:
            path = directory / filename
            if not path.is_file():
                continue
            sheets = worksheet_rows(path)
            days = {
                stamp.date().isoformat()
                for rows in sheets.values() for row in rows
                if row and (stamp := as_time(row[0]))
            }
            results.append({
                "platform": platform, **source(path), "source_view": "账号日粒度官方导出",
                "window_start": min(days, default=None), "window_end": max(days, default=None),
                "sheets": sheets,
            })
    return results


def retention_data(directory, works):
    header = ("平台作品号", "项目作品号", "导出时间", "时间", "留存", "同类作品", "导出SHA-256", "源表行", "platform")
    rows, batches = [], []
    for path in sorted(directory.glob("dy-*-retention.xlsx")):
        match = re.fullmatch(r"dy-(\d+)-retention\.xlsx", path.name)
        if not match:
            continue
        work_id = match[1]
        known = works.get(work_id, {})
        provenance = source(path)
        assigned = known.get("binding") or {"platform_work_id": work_id, "project_work_id": None}
        for sheet, sheet_rows in worksheet_rows(path).items():
            if not sheet_rows:
                continue
            columns = sheet_rows[0]
            for line, row in enumerate(sheet_rows[1:], 2):
                values = dict(zip(columns, row))
                if all(key in values for key in ("时间", "留存", "同类作品")):
                    if values["时间"] is not None:
                        rows.append((work_id, assigned["project_work_id"], provenance["observed_at"],
                                     values["时间"], values["留存"], values["同类作品"], provenance["source_sha256"],
                                     line, "douyin"))
                elif {"完播率", "5s完播率"} <= values.keys():
                    batches.append({
                        "platform": "douyin", **provenance, "platform_source": DOUYIN_DETAIL + work_id,
                        "source_view": "单篇内容吸引力官方导出", "window": "后台单篇当前显示",
                        "works": [work_record(
                            "douyin", CONTACT.sub("[联系信息已隐去]", known["title"]) if known.get("title") else None,
                            known.get("published_at"), provenance["observed_at"], assigned, values,
                            displayed_duration=known.get("displayed_duration"), platform_format="视频",
                            source_sheet=sheet, source_row=line,
                        )],
                    })
    payload = io.StringIO(newline="")
    writer = csv.writer(payload, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return payload.getvalue(), batches, len(rows)


def comments_data(directory, works):
    results = []
    for path in sorted(directory.glob("dy-*-comments.json")):
        match = re.fullmatch(r"dy-(\d+)-comments\.json", path.name)
        if not match:
            continue
        raw = json.loads(path.read_text())
        if str(raw.get("id")) != match[1]:
            continue
        work_id = match[1]
        known = works.get(work_id, {})
        comments = [
            {"displayed_time": row["time"] if COMMENT_TIME.fullmatch(str(row.get("time"))) else None,
             "text": CONTACT.sub("[联系信息已隐去]", row["text"])}
            for row in raw.get("comments", ()) if isinstance(row.get("text"), str) and row["text"].strip()
        ]
        count = raw.get("count")
        results.append({
            "platform": "douyin", **source(path), "platform_source": DOUYIN_DETAIL + work_id,
            "platform_work_id": work_id, "project_work_id": (known.get("binding") or {}).get("project_work_id"),
            "displayed_total": count if str(count).isdigit() else None, "comments": comments,
            "scope": "可见评论采样，昵称及个人标识不入档",
        })
    return results


def write_atomic(destination, contents):
    with NamedTemporaryFile("w", encoding="utf-8", dir=destination.parent, delete=False) as temporary:
        path = Path(temporary.name)
        try:
            temporary.write(contents)
            temporary.close()
            try:
                os.link(path, destination)
            except FileExistsError:
                if destination.read_text() != contents:
                    raise ValueError(f"Existing observation differs. Use a new batch prefix: {destination.name}") from None
        finally:
            path.unlink(missing_ok=True)


def import_exports(input_dir: Path, observations_dir: Path, date: str) -> dict:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:-\d{6})?", date):
        raise ValueError("date must use YYYY-MM-DD or YYYY-MM-DD-HHMMSS")
    batch_time(date)
    if not input_dir.is_dir():
        raise ValueError("input directory is missing")
    provenance_bindings, releases = prior_bindings(observations_dir, date)
    detail, details_by_id = collect_details(input_dir, provenance_bindings, releases)
    batches = export_batches(input_dir, provenance_bindings, details_by_id)
    account = account_batches(input_dir)
    retention, retention_batches, retention_count = retention_data(input_dir, details_by_id)
    comments = comments_data(input_dir, details_by_id)
    batches.extend(detail)
    batches.extend(retention_batches)
    if not (batches or account or comments or retention_count):
        return {"status": "no_recognized_exports", "outputs": {}}
    for index, batch in enumerate(batches):
        batch["batch"] = index
    files = {
        f"{date}-work-rows.json": (batches, len(batches)),
        f"{date}-account.json": (account, len(account)),
        f"{date}-comments.json": (comments, len(comments)),
        f"{date}-retention.csv": (retention, retention_count),
    }
    observations_dir.mkdir(exist_ok=True, parents=True)
    outputs, pending = {}, {}
    for name, (value, count) in files.items():
        if not count:
            continue
        path = observations_dir / name
        contents = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2) + "\n"
        pending[path] = contents
        outputs[name] = count
    conflicts = [path.name for path, contents in pending.items() if path.is_file() and path.read_text() != contents]
    if conflicts:
        raise ValueError("Existing observations differ. Use a new batch prefix: " + ", ".join(conflicts))
    for path, contents in pending.items():
        if not path.is_file():
            write_atomic(path, contents)
    return {
        "status": "imported",
        "outputs": outputs,
        "work_rows": sum(len(batch["works"]) for batch in batches),
        "comments": sum(len(batch["comments"]) for batch in comments),
        "work_batches_by_platform": {platform: sum(batch["platform"] == platform for batch in batches)
                                     for platform in sorted({batch["platform"] for batch in batches})},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--observations-dir", type=Path, default=Path("operations/observations"))
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    print(json.dumps(import_exports(args.input_dir, args.observations_dir, args.date), ensure_ascii=False))


if __name__ == "__main__":
    main()
