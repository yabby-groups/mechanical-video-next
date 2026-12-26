"""从现有作品行生成同源比率及可选的同批次对照。"""

import argparse
import json
import re
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path


COUNT_FIELDS = {
    "douyin": ("播放", "点赞", "吸粉量", "收藏", "分享"),
    "xiaohongshu": ("观看", "点赞", "涨粉", "收藏", "分享"),
    "wechat_channels": ("播放", "喜欢", "关注", "收藏", "分享"),
}
COUNT_ALIASES = {
    "播放": ("播放量", "播放数"),
    "观看": ("观看量", "观看数"),
    "曝光": ("曝光量", "曝光数"),
    "点赞": ("点赞量", "点赞数"),
    "喜欢": ("喜欢量", "喜欢数"),
    "吸粉量": ("涨粉量", "粉丝增量"),
    "涨粉": ("涨粉量",),
    "关注": ("关注量", "关注数"),
    "收藏": ("收藏量", "收藏数"),
    "分享": ("分享量", "分享数"),
    "评论": ("评论量", "评论数"),
    "脱粉": ("脱粉量", "取消关注"),
}
RATE_FIELDS = {
    "完播率%": ("完播率",),
    "封面点击率%": ("封面点击率",),
    "2秒退出%": ("2秒退出率", "2秒跳出率", "2s跳出率"),
    "5秒完播率%": ("5秒完播率", "5s完播率"),
    "5秒留存%": ("5秒留存率", "5s留存率"),
    "平均播放占比%": ("平均播放占比", "平均观看比例"),
    "推荐来源占比%": ("流量来源·推荐页", "推荐页", "推荐占比"),
    "搜索来源占比%": ("流量来源·搜索", "搜索", "搜索占比"),
}

REVIEW_WHEN_LOWER = {
    "完播率%": "核对片长、分段掉点、开场兑现与中后段新增知识，定位具体声画。",
    "点赞率%": "核对新知识、实际用途和可见的机械因果，结合评论与收藏分享。",
    "归因关注率%": "核对可复述知识、频道定位和后续观看价值，同时比较归因绝对量。",
}
COMPARE_FIELDS = (
    *REVIEW_WHEN_LOWER, "当行观看数", "每千次归因关注", "封面点击率%", "2秒退出%", "收藏率%", "分享率%", "评论率%", "5秒完播率%",
    "平均观看秒数", "平均播放占比%", "曝光", "推荐来源占比%", "搜索来源占比%",
)
COMBINED_REVIEWS = (
    ({"完播率%": 1, "点赞率%": -1}, "完播较高、点赞率较低，检查知识新鲜度和实用性。"),
    ({"点赞率%": 1, "归因关注率%": -1}, "点赞率较高、归因较低，检查可复述知识和持续关注价值。"),
    ({"当行观看数": 1, "收藏率%": -1, "分享率%": -1}, "观看较多、收藏与分享率较低，检查实用和转发价值。"),
    ({"2秒退出%": -1, "完播率%": -1}, "前段退出较低、完播较低，查中后段曲线和新知识出现时码。"),
    ({"封面点击率%": 1, "完播率%": -1}, "点击较高、完播较低，检查标题封面承诺和正片兑现。"),
    ({"封面点击率%": -1, "完播率%": 1, "点赞率%": 1}, "点击较低、完播和点赞率较高，检查题目和封面。"),
)


def metric(metrics, *fields):
    return next(((field, metrics[field]) for field in fields if field in metrics), (None, None))


def count(metrics, field):
    _, raw = metric(metrics, field, *COUNT_ALIASES.get(field, ()))
    value = str(raw).replace(",", "").strip()
    if not re.fullmatch(r"[0-9]+(?:\.0+)?", value):
        return None
    return int(Decimal(value))


def percent(value, unit=None):
    match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(%)?", str(value).strip())
    if not match or (not match[2] and unit != "ratio"):
        return None
    amount = Decimal(match[1]) * (1 if match[2] else 100)
    return float(amount) if amount <= 100 else None


def seconds(value):
    match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(?:s|秒)?", str(value).strip())
    return float(match[1]) if match else None


def revenue(metrics):
    """Keep original units and settlement scope. Missing is not zero."""
    return {name: value for name, value in metrics.items()
            if re.search(r'收益|收入|结算金额', name) and value not in ('', '-', '--', None)} or None


def account_window(batch):
    """Never add attributed follows from individual works to infer account net growth."""
    sheets = batch.get('sheets', {})
    if batch['platform'] == 'xiaohongshu':
        # Headline totals and trends in the same export must not be added together.
        totals = {name: value for title, rows in sheets.items() if title.startswith('账号总体')
                  for name, value in rows[1:] if '环比' not in name}
        return dict(totals, 收益原值=revenue(totals))
    if batch['platform'] != 'douyin':
        return {}
    rows = sheets.get('Sheet1') or []
    if not rows or not rows[0] or rows[0][0] != '日期':
        return {}
    try:
        start, stop = (date.fromisoformat(batch[key]) for key in ('window_start', 'window_end'))
        dates = [date.fromisoformat(str(row[0])[:10]) for row in rows[1:]]
    except (ValueError, TypeError, KeyError, IndexError):
        return {}
    expected = (stop - start).days + 1
    if not dates or len(dates) != expected or len(set(dates)) != expected or min(dates) != start or max(dates) != stop:
        return {'window_complete': False}
    daily = [dict(zip(rows[0], row)) for row in rows[1:]]
    result = {'window_complete': True, 'days': len(daily)}
    for field in ('总播放量', '总点赞量', '总评论量', '总分享量', '投稿量', '吸粉量', '脱粉量'):
        if field in rows[0]:
            cells = [count(row, field) for row in daily]
            result[field] = sum(cells) if None not in cells else None
    if '总粉丝量' in rows[0]:
        result['期末粉丝'] = count(daily[dates.index(stop)], '总粉丝量')
    if result.get('吸粉量') is not None and result.get('脱粉量') is not None:
        result['粉丝净增'] = result['吸粉量'] - result['脱粉量']
    result['收益原值'] = [dict(日期=row['日期'], **r) for row in daily if (r := revenue(row))] or None
    return result


def summarize(platform, work, observed_at, rate_unit=None):
    metrics = work["metrics_original"]
    denominator, *fields = COUNT_FIELDS[platform]
    denominator_field, denominator_raw = metric(metrics, denominator, *COUNT_ALIASES.get(denominator, ()))
    views = count(metrics, denominator)
    result = {
        "作品号": work.get("platform_work_id"),
        "发布键": work.get("release_key"),
        "项目作品号": work.get("project_work_id"),
        "题目": work.get("title"),
        "观察时刻": work.get("observed_at", observed_at),
        "版本": work.get("release_version_candidate") or work.get("release_version"),
        "片长": work.get("displayed_duration"),
        "龄期小时": work.get("age_hours"),
        "分母字段": denominator_field or denominator,
        "分母原值": denominator_raw,
        "当行观看数": views,
        "曝光": count(metrics, "曝光"),
        "脱粉": count(metrics, "脱粉"),
        "收益原值": revenue(metrics),
        "平均观看秒数": seconds(metric(metrics, "平均播放时长", "平均观看时长", "人均观看时长")[1]),
    }
    for label, aliases in RATE_FIELDS.items():
        result[label] = percent(metric(metrics, *aliases)[1], rate_unit)
    # Creator pages round the displayed runtime. Keep this estimate separate
    # from the platform's own percentage and allow loops beyond one viewing.
    runtime = re.fullmatch(r"(?:(\d+):)?(\d+):([0-5]\d(?:\.\d+)?)", str(result["片长"]))
    if runtime and result["平均观看秒数"] is not None:
        hours, minutes, tail = runtime.groups()
        duration = int(hours or 0) * 3600 + int(minutes) * 60 + float(tail)
        if duration > 0 and (hours is None or int(minutes) < 60):
            result["按显示片长估算的平均观看比例%"] = round(result["平均观看秒数"] * 100 / duration, 3)
    for field, label in zip((*fields, "评论"), ("点赞率%", "归因关注率%", "收藏率%", "分享率%", "评论率%")):
        value = count(metrics, field)
        result[field] = value
        direct = percent(metrics.get(label[:-1]), rate_unit)
        result[label] = round(value * 100 / views, 5) if views and value is not None else direct
    follows = result[fields[1]]
    result["每千次归因关注"] = round(follows * 1000 / views, 5) if views and follows is not None else None
    return result


def diagnose(snapshots, compare):
    sources = defaultdict(list)
    for snapshot in snapshots:
        platform = snapshot["platform"]
        if platform not in COUNT_FIELDS:
            continue
        rows = [summarize(platform, work, snapshot.get("observed_at"), snapshot.get("rate_unit")) for work in snapshot["works"]]
        result = {key: snapshot.get(key) for key in ("platform", "source_view", "observed_at", "window")}
        if compare:
            source = (platform, result["source_view"], result["window"], snapshot.get("batch"))
            sources[source].extend(row for row in rows if (row["作品号"] or row["发布键"]) in compare)
        else:
            yield dict(result, 作品=rows)

    for (platform, source_view, window, batch), rows in sources.items():
        # 同一文件内的重复采样轮次用 batch 标识。批次内仍保留每篇的实际采样时刻。
        if len(rows) != 2 or {row["作品号"] or row["发布键"] for row in rows} != set(compare):
            continue
        first, second = sorted(rows, key=lambda row: compare.index(row["作品号"] or row["发布键"]))
        ages = [row["龄期小时"] for row in rows]
        if any(age is None for age in ages) or abs(ages[0] - ages[1]) > 6:
            continue
        differences = {
            field: round(first[field] - second[field], 5)
            for field in COMPARE_FIELDS
            if first[field] is not None and second[field] is not None
        }
        yield {
            "platform": platform, "source_view": source_view, "window": window, "batch": batch,
            "作品": [first, second], "前者减后者": differences,
            "待核查": [
                {"指标": field, "较低作品号": first["作品号"] if delta < 0 else second["作品号"], "检查": review}
                for field, review in REVIEW_WHEN_LOWER.items()
                if (delta := differences.get(field))
            ],
            "联合待核查": [
                {"作品号": row["作品号"], "检查": review}
                for row, side in ((first, 1), (second, -1))
                for conditions, review in COMBINED_REVIEWS
                if all(differences.get(field, 0) * side * sign > 0 for field, sign in conditions.items())
            ],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--compare", nargs=2, metavar=("作品号", "对照作品号"))
    args = parser.parse_args()
    snapshots = json.loads(args.snapshot.read_text(encoding="utf-8"))
    results = list(diagnose(snapshots, args.compare))
    if args.compare and not results:
        parser.error("未找到同平台、同来源、同统计窗口、同批次且龄期相差不超过六小时的两个作品")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
