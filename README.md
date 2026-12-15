# Pagepulse

Daily Wikipedia attention on twelve AI and software topics, measured against each topic's own weekly rhythm.

Live: https://sandeep-136.github.io/pagepulse/

## What it is

A scheduled GitHub Action reads the public Wikimedia pageviews API once a day for twelve English Wikipedia articles, merges the counts into a stored history in `data/history.json`, and rebuilds `data/summary.json`. The page is static and reads that summary, so every number on it was produced by the job.

Three screens: an overview ranked by week-over-week change with the biggest movers and any unusual days; a topic screen with a thirty-day chart against the weekday baseline; and a method screen that states each measure and the limits.

## How to run it

```bash
python src/fetch.py            # fetches 30 days for every topic, rebuilds data/summary.json
python -m pytest tests -q      # 11 tests, no network
python3 -m http.server 8000    # then open http://localhost:8000
```

The page needs to be served over http: it fetches `data/summary.json`, which `file://` blocks.

## How the numbers are made

- **Views** — yesterday's count for the article, from the API's `all-access / user` series.
- **Expected** — the average of the same weekday over the previous eight weeks, so a Sunday is compared with Sundays.
- **z** — the day's distance from that expected value in standard deviations of the same-weekday history; |z| ≥ 2 is flagged.
- **This week** — the last seven days against the seven before, as a percentage.
- **Trend** — seven-day mean against twenty-eight-day mean: rising above 1.05, falling below 0.95, steady between.

## Limits

- Twelve articles chosen by hand. They say something about attention on these topics, not about Wikipedia or the world.
- A pageview is a request, not a reader: refreshes, shared links and news spikes all count.
- The API publishes no partial day, so the newest point is always yesterday.
- Two standard deviations is a convention, not a test. Following twelve topics daily, roughly one flag a week is what chance alone produces.
- z is measured against each topic's own variance: a very steady weekday pattern produces a large z for a modest percentage change, and a volatile topic produces a small z for a big one. The views and expected columns keep it in proportion.
- Expected values and trends need four weeks of history before they mean anything; the page says so until then.

A project by Sandeep Sagar
