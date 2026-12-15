"""Fetch Wikipedia pageviews for the followed topics and rebuild the summary.

Run daily by a GitHub Action, and by hand with `python src/fetch.py`. The API
needs no key: it is the public Wikimedia REST endpoint, rate limited by them
and called once per topic per run.

Data flow:
  data/history.json   {topic_key: {date: views}}  - appended, never rewritten
  data/summary.json   the rows the page reads, rebuilt from history each run
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import analytics
from src.topics import TOPICS

API = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
       "en.wikipedia/all-access/user/{article}/daily/{start}/{end}")
WINDOW_DAYS = 30
USER_AGENT = "Pagepulse/1.0 (https://github.com/sandeep-136/pagepulse)"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = os.path.join(ROOT, "data", "history.json")
SUMMARY = os.path.join(ROOT, "data", "summary.json")


def fetch_topic(article: str, start: str, end: str) -> dict:
    url = API.format(article=article, start=start, end=end)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as response:
        payload = json.load(response)
    out = {}
    for item in payload.get("items", []):
        day = item["timestamp"][:8]
        out[f"{day[:4]}-{day[4:6]}-{day[6:]}"] = item["views"]
    return out


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path) as fh:
        return json.load(fh)


def build_summary(history: dict) -> dict:
    rows = []
    for key, label, group in TOPICS:
        series = history.get(key, {})
        if series:
            rows.append(analytics.summarise_topic(key, label, group, series))
    rows = analytics.rank_topics(rows)
    movers = [r for r in rows if r.get("week")][:3]
    return {
        "generated": date.today().isoformat(),
        "source": "Wikimedia pageviews API, en.wikipedia, user access, daily",
        "window_days": WINDOW_DAYS,
        "rows": rows,
        "movers": movers,
        "anomalies": analytics.anomalies(rows),
        "totals": {
            "topics": len(rows),
            "views_latest_day": sum(r.get("views", 0) for r in rows),
            "history_days": max((len(history.get(k, {})) for k, _, _ in TOPICS), default=0),
        },
    }


def main() -> int:
    today = date.today()
    end = today - timedelta(days=1)          # yesterday: the API has no partial day
    start = end - timedelta(days=WINDOW_DAYS - 1)
    history = load_json(HISTORY, {})
    failures = []
    for key, label, _group in TOPICS:
        try:
            incoming = fetch_topic(key, start.strftime("%Y%m%d"), end.strftime("%Y%m%d"))
            history[key] = analytics.merge_series(history.get(key, {}), incoming)
            print(f"{label:28} {len(incoming):3} days")
        except (urllib.error.URLError, urllib.error.HTTPError, KeyError, ValueError) as exc:
            failures.append((key, str(exc)))
            print(f"{label:28} FAILED {exc}")
        time.sleep(0.4)                      # be polite to a free public API
    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    with open(HISTORY, "w") as fh:
        json.dump(history, fh, indent=1, sort_keys=True)
    summary = build_summary(history)
    summary["failures"] = failures
    with open(SUMMARY, "w") as fh:
        json.dump(summary, fh, indent=1)
    print(f"\nsummary: {summary['totals']}")
    print(f"failures: {len(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
