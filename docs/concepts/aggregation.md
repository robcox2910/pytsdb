---
title: "Aggregation -- Weekly Average Temperature"
description: "Group readings into time buckets and summarise each one with an average, minimum, maximum, sum or count."
---

# Aggregation -- Weekly Average Temperature

## The Analogy

You recorded the temperature every hour for a whole week. That's 168 readings! Your teacher asks: "What was the average temperature each day?"

Instead of reading all 168 numbers, you:
1. **Group** them by day (7 groups of 24 readings)
2. **Summarise** each group (add them up and divide by 24)

That's aggregation! You pick a **window** (one day) and a **function** (average) and let the computer crunch the numbers.

## Available Functions

| Function | What it does                  | Example                          |
|----------|-------------------------------|----------------------------------|
| AVG      | Average of all values         | "Average temperature this hour"  |
| MIN      | Smallest value                | "Coldest reading today"          |
| MAX      | Largest value                 | "Hottest reading today"          |
| SUM      | Total of all values           | "Total rainfall this week"       |
| COUNT    | Number of readings            | "How many readings per hour?"    |

## In Code

```python
from datetime import datetime, timedelta, timezone
from pytsdb import TimeSeriesDB, AggFunc

db = TimeSeriesDB()
db.create_series("temp")
db.add_point("temp", value=14.0, timestamp=datetime(2024, 7, 4, 9, 0, tzinfo=timezone.utc))
db.add_point("temp", value=16.0, timestamp=datetime(2024, 7, 4, 9, 30, tzinfo=timezone.utc))
db.add_point("temp", value=19.0, timestamp=datetime(2024, 7, 4, 10, 0, tzinfo=timezone.utc))
db.add_point("temp", value=21.0, timestamp=datetime(2024, 7, 4, 10, 45, tzinfo=timezone.utc))

# Get the average temperature per hour
hourly_avg = db.aggregate("temp", window=timedelta(hours=1), func=AggFunc.AVG)
for bucket in hourly_avg:
    print(bucket.timestamp.strftime("%H:%M"), bucket.value)
# 09:00 15.0
# 10:00 20.0

# Get the max temperature per day
daily_max = db.aggregate("temp", window=timedelta(days=1), func=AggFunc.MAX)
print(daily_max[0].value)  # 21.0
```

Each answer is itself a data point: its timestamp is the start of the bucket and its value is the summary.

## How Time Buckets Work

Every data point's timestamp is mapped to a **bucket**. For a 1-hour window, all points from 10:00 up to (but not including) 11:00 go into the "10:00" bucket. The function is then applied to each bucket independently.

Buckets are counted in whole windows from midnight on 1 January 1970, in UTC (Coordinated Universal Time: the world's reference clock, the same as London time in winter). So a 1-day bucket always runs from midnight to midnight UTC.

## What's Next

Next, use the same idea to shrink old data: [Downsampling -- Monthly Summaries](downsampling.md).
