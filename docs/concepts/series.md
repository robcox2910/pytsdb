---
title: "Time Series -- A Week of Readings"
description: "A time series keeps every reading for one thing in time order, so binary search can find any time range quickly."
---

# Time Series -- A Week of Readings

## The Analogy

If a data point is one thermometer reading, a **time series** is an entire page in your logbook -- a whole week (or month, or year!) of readings for one thing you're measuring.

The series has a **name** (like "kitchen_temperature") and keeps all its data points sorted by time, oldest first. Two readings taken at the same moment stay in the order you added them. It's like keeping your diary entries in date order so you can quickly flip to any day.

## In Code

```python
from datetime import datetime, timezone
from pytsdb import TimeSeries

series = TimeSeries("temperature")

series.add_value(68.0, timestamp=datetime(2024, 7, 4, 8, 0, tzinfo=timezone.utc))
series.add_value(72.5, timestamp=datetime(2024, 7, 4, 10, 0, tzinfo=timezone.utc))
series.add_value(75.0, timestamp=datetime(2024, 7, 4, 12, 0, tzinfo=timezone.utc))

print(len(series))         # 3
print(series.first.value)  # 68.0 (earliest reading)
print(series.last.value)   # 75.0 (latest reading)
```

## Why Sorted Order Matters

When points are sorted, finding "all readings between 9 AM and 11 AM" is super fast. Instead of checking every single point, we can use **binary search** -- the same trick you use when looking up a word in a dictionary. You open to the middle, see if your word comes before or after, and keep halving until you find it.

Programmers write this as O(log n) time instead of O(n), where n is the number of points. O(n) means "the work grows in step with the number of points"; O(log n) means "the work grows only a little each time the number of points doubles". For a million points, finding where the range starts takes roughly 20 steps instead of 1,000,000! Handing back the k matching points then takes one step per point, which is O(k).

So a whole range query is O(log n + k): a few steps to find the window, then one step for each point you get back. In pytsdb, `TimeSeries.between(start, end)` does exactly this. It searches the series' own sorted list and copies only the points inside the window, so you can't change the stored points by accident and a small query stays quick even in a huge series.

## What's Next

Next, use that sorted order to ask questions: [Queries -- Checking Yesterday's Weather](queries.md).
