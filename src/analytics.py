"""The maths behind Pagepulse.

Everything here works on plain dicts of {date: views} so it can be tested
without a network call. The point of the project is that each number on the
page has a stated method, so the functions are small and named after what they
measure.
"""

import datetime as dt
import math

WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def parse_date(value: str) -> dt.date:
    return dt.date.fromisoformat(value[:10])


def series_values(series: dict) -> list[int]:
    """Views in date order."""
    return [series[d] for d in sorted(series)]


def weekday_profile(series: dict, exclude_last: int = 0) -> dict[int, float]:
    """Mean views per weekday over the series, optionally ignoring the last n days.

    Wikipedia traffic has a strong weekly shape (weekends are quieter), so a
    raw day-over-day comparison mostly measures the calendar. Comparing a day
    with its own weekday average is the fix.
    """
    dates = sorted(series)
    if exclude_last:
        dates = dates[:-exclude_last] if exclude_last < len(dates) else []
    buckets: dict[int, list[int]] = {}
    for d in dates:
        buckets.setdefault(parse_date(d).weekday(), []).append(series[d])
    return {wd: (sum(v) / len(v)) for wd, v in buckets.items()}


def expected_for(series: dict, day: str, lookback_days: int = 56) -> float | None:
    """What this weekday usually gets, measured on the days before `day`."""
    target = parse_date(day)
    window = {}
    for d, v in series.items():
        age = (target - parse_date(d)).days
        if 0 < age <= lookback_days and parse_date(d).weekday() == target.weekday():
            window[d] = v
    if len(window) < 3:
        return None
    return sum(window.values()) / len(window)


def zscore(series: dict, day: str, lookback_days: int = 56) -> float | None:
    """How unusual this day is against the same weekday, in standard deviations."""
    target = parse_date(day)
    window = [v for d, v in series.items()
              if 0 < (target - parse_date(d)).days <= lookback_days
              and parse_date(d).weekday() == target.weekday()]
    if len(window) < 4:
        return None
    mean = sum(window) / len(window)
    var = sum((v - mean) ** 2 for v in window) / (len(window) - 1)
    if var <= 0:
        return None
    return (series[day] - mean) / math.sqrt(var)


def window_sum(series: dict, end: str, days: int) -> int | None:
    """Total views over the `days` days ending on `end`, inclusive."""
    end_date = parse_date(end)
    total = 0
    for i in range(days):
        d = (end_date - dt.timedelta(days=i)).isoformat()
        if d not in series:
            return None
        total += series[d]
    return total


def week_change(series: dict, end: str) -> dict | None:
    """This week against last week, both as 7-day totals."""
    this_week = window_sum(series, end, 7)
    last_end = (parse_date(end) - dt.timedelta(days=7)).isoformat()
    last_week = window_sum(series, last_end, 7)
    if this_week is None or last_week is None or last_week == 0:
        return None
    return {"this_week": this_week, "last_week": last_week,
            "delta": this_week - last_week,
            "pct": round((this_week - last_week) / last_week * 100, 1)}


def trend(series: dict, end: str) -> dict | None:
    """7-day mean against the 28-day mean: is attention rising or falling?"""
    short = window_sum(series, end, 7)
    long_ = window_sum(series, end, 28)
    if short is None or long_ is None or long_ == 0:
        return None
    short_mean = short / 7
    long_mean = long_ / 28
    ratio = short_mean / long_mean
    label = "rising" if ratio >= 1.05 else ("falling" if ratio <= 0.95 else "steady")
    return {"short_mean": round(short_mean, 1), "long_mean": round(long_mean, 1),
            "ratio": round(ratio, 3), "label": label}


def last_day(series: dict) -> str | None:
    return max(series) if series else None


def summarise_topic(key: str, label: str, group: str, series: dict) -> dict:
    """One row of the dashboard: the latest day plus its context."""
    day = last_day(series)
    if not day:
        return {"key": key, "label": label, "group": group, "views": 0}
    return {
        "key": key,
        "label": label,
        "group": group,
        "day": day,
        "views": series[day],
        "expected": round(expected_for(series, day) or 0, 1) or None,
        "z": round(zscore(series, day), 2) if zscore(series, day) is not None else None,
        "week": week_change(series, day),
        "trend": trend(series, day),
        "spark": series_values(series)[-30:],
    }


def rank_topics(rows: list[dict], by: str = "week_pct") -> list[dict]:
    """Sort rows by week-over-week change, biggest movers first.

    Rows without enough history to compute the change go last rather than
    being shown as zero.
    """
    def key(row):
        week = row.get("week")
        if not week:
            return (1, 0)
        return (0, -week["pct"] if by == "week_pct" else -row.get("views", 0))
    return sorted(rows, key=key)


def anomalies(rows: list[dict], threshold: float = 2.0) -> list[dict]:
    """Topics whose latest day is more than `threshold` deviations from normal."""
    found = [r for r in rows if r.get("z") is not None and abs(r["z"]) >= threshold]
    return sorted(found, key=lambda r: -abs(r["z"]))


def merge_series(existing: dict, incoming: dict) -> dict:
    """Merge a fetched window into stored history without losing old days.

    Later fetches win for a date they both cover: the API revises recent days
    slightly, and the newest read is the better one.
    """
    merged = dict(existing)
    merged.update(incoming)
    return dict(sorted(merged.items()))
