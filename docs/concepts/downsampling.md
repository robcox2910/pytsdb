---
title: "Downsampling -- Monthly Summaries"
description: "Swap lots of detailed readings for fewer summary ones, keeping the big picture in much less space."
---

# Downsampling -- Monthly Summaries

## The Analogy

Imagine you've been writing in your diary every single minute for a year. That's over half a million entries! You don't need minute-by-minute detail from six months ago -- a daily summary would be fine.

**Downsampling** is like rewriting your diary at a lower resolution:
- Minute data becomes hourly averages
- Hourly data becomes daily averages
- Daily data becomes weekly averages

You lose the tiny details but keep the big picture -- and save a ton of space!

## In Code

Here the series holds a computer's CPU usage (how busy its processor, the Central Processing Unit, is) once a minute for two hours:

```python
from datetime import datetime, timedelta, timezone
from pytsdb import TimeSeriesDB, AggFunc

db = TimeSeriesDB()
db.create_series("cpu")
start = datetime(2024, 7, 4, 9, 0, tzinfo=timezone.utc)
for minute in range(120):
    db.add_point("cpu", value=float(minute % 60), timestamp=start + timedelta(minutes=minute))

# Convert 120 minute readings to hourly averages
hourly = db.downsample("cpu", target_interval=timedelta(hours=1))
print(len(hourly), [point.value for point in hourly])  # 2 [29.5, 29.5]

# Convert to daily maximums
daily_peaks = db.downsample("cpu", target_interval=timedelta(days=1), func=AggFunc.MAX)
print(len(daily_peaks), daily_peaks[0].value)  # 1 59.0
```

`downsample` hands back a new list and leaves the series as it was. If you want to keep only the summaries, store them in another series.

## When to Downsample

- **Recent data**: Keep full resolution (every second or minute)
- **Last month**: Downsample to hourly
- **Last year**: Downsample to daily
- **Older than a year**: Maybe just keep weekly summaries

Real monitoring setups use the same idea. Prometheus doesn't downsample its own data, so add-ons like Thanos keep hourly and five-minute summaries for long-term storage. Grafana is the dashboard that draws the charts from that data.

## Downsampling vs Aggregation

They're closely related! Downsampling *is* aggregation -- it just emphasises the idea of **reducing resolution** rather than answering a one-off question. Under the hood, pytsdb uses the same aggregation engine for both.

## What's Next

Next, decide how long to keep readings at all: [Retention -- Throwing Away Last Year's Newspapers](retention.md).
