import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import analytics, fetch


def week_series(start="2026-11-01", days=56, base=1000, weekday_boost=None, tail=None,
                noise=0):
    """A series with an optional weekday shape, small noise and a tail override."""
    out = {}
    day = dt.date.fromisoformat(start)
    for i in range(days):
        d = day + dt.timedelta(days=i)
        value = base
        if weekday_boost:
            value += weekday_boost.get(d.weekday(), 0)
        if noise:
            value += (i % 5 - 2) * noise
        out[d.isoformat()] = value
    if tail:
        out.update(tail)
    return out


def test_weekday_profile_separates_the_calendar():
    series = week_series(days=28, weekday_boost={5: -400, 6: -500})
    profile = analytics.weekday_profile(series)
    assert profile[5] == 600 and profile[6] == 500
    assert profile[0] == 1000


def test_expected_for_uses_the_same_weekday_only():
    series = week_series(days=35)
    day = "2026-12-05"  # a Saturday
    expected = analytics.expected_for(series, day)
    assert expected == 1000


def test_zscore_flags_a_spike_and_ignores_a_normal_day():
    series = week_series(days=63, noise=15, tail={"2026-12-05": 5000, "2026-12-06": 1000})
    assert analytics.zscore(series, "2026-12-05") > 3
    assert abs(analytics.zscore(series, "2026-12-06")) < 3


def test_week_change_compares_seven_day_totals():
    series = week_series(days=28, tail={"2026-11-28": 3000})
    change = analytics.week_change(series, "2026-11-28")
    assert change["this_week"] - change["last_week"] == 2000
    assert change["pct"] > 20


def test_week_change_is_none_without_a_full_previous_week():
    series = {"2026-12-01": 10, "2026-12-02": 12}
    assert analytics.week_change(series, "2026-12-02") is None


def test_trend_labels_rising_and_steady():
    rising = week_series(days=28, tail={d: 2000 for d in
                                       [(dt.date(2026, 11, 22) + dt.timedelta(days=i)).isoformat()
                                        for i in range(7)]})
    assert analytics.trend(rising, "2026-11-28")["label"] == "rising"
    steady = week_series(days=28)
    assert analytics.trend(steady, "2026-11-28")["label"] == "steady"


def test_merge_series_keeps_old_days_and_takes_new_values():
    merged = analytics.merge_series({"2026-12-01": 10, "2026-12-02": 20},
                                    {"2026-12-02": 25, "2026-12-03": 30})
    assert merged == {"2026-12-01": 10, "2026-12-02": 25, "2026-12-03": 30}
    assert list(merged) == sorted(merged)


def test_rank_topics_puts_the_biggest_mover_first_and_unknowns_last():
    rows = [
        {"key": "a", "views": 100, "week": {"pct": 4.0}},
        {"key": "b", "views": 50, "week": {"pct": 40.0}},
        {"key": "c", "views": 10, "week": None},
    ]
    ranked = analytics.rank_topics(rows)
    assert [r["key"] for r in ranked] == ["b", "a", "c"]


def test_anomalies_only_returns_past_the_threshold():
    rows = [{"key": "a", "z": 2.5}, {"key": "b", "z": -2.2}, {"key": "c", "z": 1.0},
            {"key": "d", "z": None}]
    found = analytics.anomalies(rows, threshold=2.0)
    assert [r["key"] for r in found] == ["a", "b"]


def test_summarise_topic_reports_latest_day_and_context():
    series = week_series(days=35)
    row = analytics.summarise_topic("Artificial_intelligence", "Artificial intelligence",
                                    "ai", series)
    assert row["day"] == "2026-12-05"
    assert row["views"] == 1000
    assert row["expected"] == 1000
    assert row["trend"]["label"] == "steady"
    assert len(row["spark"]) == 30


def test_build_summary_reports_totals_and_movers():
    history = {k: week_series(days=35) for k, _, _ in fetch.TOPICS}
    summary = fetch.build_summary(history)
    assert summary["totals"]["topics"] == len(fetch.TOPICS)
    assert len(summary["movers"]) == 3
    assert summary["totals"]["history_days"] == 35
