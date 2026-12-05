---
title: "Build your own time-series database in Python"
description: "Build your own time-series database in Python: timestamped readings, time-range queries with binary search, tags, aggregation, downsampling and retention policies, explained for learners."
---

# PyTSDB: Build your own time-series database in Python

A time-series database is a logbook for readings taken over time, like a weather station that writes down the temperature every hour. PyTSDB is a small one written in plain Python, so you can see how it stores readings in time order, finds the ones you ask for and keeps the logbook from growing forever.

## What You'll Learn

By exploring pytsdb you'll understand:

1. How data points are kept in time order, and how binary search (a quick way to find your place in a sorted list) uses that order
2. How time-range queries find "all the readings between 9 and 11" without reading the whole logbook
3. How aggregation turns thousands of readings into useful summaries, like an average for each hour
4. How downsampling swaps lots of detailed readings for fewer summary ones, so you keep the big picture in less space
5. How retention policies throw away old readings so your database doesn't grow forever
6. How to save your data to a file and load it back, using JSON (a simple text format for storing data)

## Where to Start

1. Build one yourself in the [step-by-step tutorial](tutorial.md): a tiny time-series database, with range queries, hourly summaries and a retention limit, in about 70 lines of plain Python.
2. Read the first concept page, [Data Points -- Thermometer Readings](concepts/datapoints.md), about the single readings everything else is built from.
3. Then follow the menu in order. Each page ends with a link to the next one.

## Install

You need Python 3.14 or newer. Install PyTSDB with pip, Python's package installer:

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

Or get the whole series at once with `pip install fromscratch-pystack`.

To read the code or run the tests, clone it from [GitHub](https://github.com/robcox2910/pytsdb). Working from a clone, you'll need [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs everything with `uv sync --all-extras`; then `uv run pytest` runs the tests.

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

This project is part of the [From scratch in Python](https://robcox2910.github.io/) series.
