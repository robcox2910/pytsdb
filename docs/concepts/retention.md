---
title: "Retention -- Throwing Away Last Year's Newspapers"
description: "A retention policy throws away readings older than an age you choose, so the database doesn't grow forever."
---

# Retention -- Throwing Away Last Year's Newspapers

## The Analogy

Every morning a newspaper lands on your doorstep. After a while, the pile gets huge! So you make a rule: **throw away any newspaper older than 7 days**.

A **retention policy** is the same idea for data points. You tell the database "keep data for 30 days", and when you call `apply_retention()` it discards anything older. Nothing is removed until you call it, so call it regularly. This keeps your database from growing forever.

## In Code

```python
from datetime import datetime, timedelta, timezone
from pytsdb import TimeSeriesDB

db = TimeSeriesDB()
db.create_series("temperature")
# One reading at noon on each of 1 to 10 July
for day in range(1, 11):
    db.add_point("temperature", value=20.0,
                 timestamp=datetime(2024, 7, day, 12, 0, tzinfo=timezone.utc))

# Keep only the last 7 days of data
db.set_retention("temperature", max_age=timedelta(days=7))

# Actually remove the old points, pretending it is noon on 10 July
removed = db.apply_retention(now=datetime(2024, 7, 10, 12, 0, tzinfo=timezone.utc))
print(f"Removed {removed} expired points")  # Removed 2 expired points
```

The readings from 1 and 2 July are more than 7 days old, so they go. Normally you leave out `now=` and pytsdb uses the current time.

## Why Not Just Keep Everything?

1. **Storage**: A sensor recording every second generates 86,400 points per day. After a year, that's over 31 million points -- for just ONE sensor!
2. **Speed**: More data means slower queries.
3. **Relevance**: Do you really need the exact temperature at 3:42:17 AM from two years ago?

## Best Practice

Combine retention with downsampling:
1. Keep full-resolution data for the last week
2. Downsample to hourly and keep for a month
3. Downsample to daily and keep for a year
4. Delete anything older

This gives you the best of both worlds -- detailed recent data and long-term trends.

## What's Next

Next, keep your database when the program ends: [Saving Safely -- Never Half a File](saving-safely.md).
