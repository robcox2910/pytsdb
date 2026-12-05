---
title: "Build your own time-series database in Python"
---

# PyTSDB: Build your own time-series database in Python

## The Weather Station Logbook

Imagine you run a weather station in your backyard. Every hour, you walk outside with a thermometer, read the temperature, and write it down in a logbook:

| Time        | Temperature |
|-------------|-------------|
| 8:00 AM     | 65°F        |
| 9:00 AM     | 68°F        |
| 10:00 AM    | 72°F        |
| 11:00 AM    | 75°F        |

That logbook **is** a time-series database! Each row has:
- **When** you took the reading (the *timestamp*)
- **What** the reading was (the *value*)

A time-series database is just a really smart logbook that can:
- Store millions of readings without getting slow
- Answer questions like "What was the hottest day last week?"
- Throw away readings older than an age you choose, whenever you ask it to

## Why Does This Matter?

Time-series data is *everywhere*:
- **Fitness trackers** record your heart rate every second
- **Stock markets** track prices every millisecond
- **Weather apps** store temperature, humidity, and wind speed
- **Video games** log player scores over time
- **Servers** monitor CPU usage, memory, and network traffic

Regular databases (like the ones that store your user profile) aren't great at handling millions of timestamped readings. That's why engineers built specialised tools like InfluxDB, Prometheus, and TimescaleDB.

**pytsdb** is a tiny version of those tools, built from scratch in Python so you can learn how they work!

## What You'll Learn

By exploring pytsdb you'll understand:

1. How data points are kept in time order, and how binary search (a quick way to find your place in a sorted list) uses that order
2. How time-range queries find "all the readings between 9 and 11" without reading the whole logbook
3. How aggregation turns thousands of readings into useful summaries, like an average for each hour
4. How downsampling swaps lots of detailed readings for fewer summary ones, so you keep the big picture in less space
5. How retention policies throw away old readings so your database doesn't grow forever
6. How to save your data to a file and load it back, using JSON (a simple text format for storing data)

## Where to Start

Want to build one yourself first? The
[step-by-step tutorial](tutorial.md) has you write a tiny time-series
database, with range queries, hourly summaries and a retention limit, in
about 70 lines of plain Python.

Then read the concept pages in order, starting with
[Data Points](concepts/datapoints.md), the single readings that everything
else is built from.

## Install

PyTSDB needs Python 3.14 or newer. Install it with pip, Python's package installer:

```bash
pip install fromscratch-pytsdb
```

Then try it in Python:

```python
from pytsdb import TimeSeriesDB

db = TimeSeriesDB()
db.create_series("temperature")
db.add_point("temperature", value=72.5)
print(len(db.query("temperature")))  # 1
```

Or get the whole series at once with `pip install fromscratch-pystack`. To read the code or run the tests, clone it from [GitHub](https://github.com/robcox2910/pytsdb).
