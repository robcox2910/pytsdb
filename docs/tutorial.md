---
title: "Build your own time-series database in Python, step by step"
description: "A hands-on tutorial: build a tiny time-series database in plain Python, with sorted readings, fast time-range queries using bisect, hourly downsampling, delta-encoded timestamps and a retention limit."
---

# Build your own time-series database, step by step

In this tutorial you'll write a tiny time-series database from nothing, in
about 70 lines of plain Python plus a short demo. No libraries, nothing to
install: just Python 3.10 or newer and a text editor.

Think of the weather station logbook from the [home page](index.md). Every
15 minutes you read the thermometer and write down the time and the
temperature. Your program will keep that logbook for you. It will keep the
readings in time order even when one turns up late, find all the readings
between two times without reading the whole book, boil each hour down to an
average, a minimum and a maximum, and throw away readings once they get too
old. Along the way you'll see one of the tricks real time-series databases
use to squeeze their data down.

There's no real clock anywhere in the program. Times are whole numbers of
minutes since midnight, so 480 means 08:00 and 570 means 09:30. That way it
prints exactly the same thing every time you run it. PyTSDB, the full
project these docs describe, is the grown-up version of what you're about
to write.

Make a new file called `tiny_tsdb.py` and build it up as you go.

## Step 1: Keep the Readings in Order

A reading is a pair: when you took it, and what the thermometer said. A
series is one page of the logbook, all the readings of one thing, like the
temperature. It keeps two lists side by side, one of times and one of
values, so `times[3]` and `values[3]` belong to the same reading.

The times must always stay sorted, oldest first. Usually a new reading is
the newest one and goes on the end, but sometimes a reading arrives late (perhaps the station's Wi-Fi dropped out for a bit).
Python's `bisect` module finds the right place to slot it in by binary
search, the same way you'd find a word in a dictionary: open it in the
middle, see whether your word comes before or after, and keep halving.

There's also a little helper that turns minutes back into a clock time, so
the output is easy to read:

```python
import bisect


def clock(time):
    """Turn minutes since midnight into a clock time like 09:30."""
    return f"{time // 60:02}:{time % 60:02}"


class Series:
    """One page of the logbook: readings of one thing, kept in time order."""

    def __init__(self, name):
        self.name = name
        self.times = []
        self.values = []

    def add(self, time, value):
        """Slot a reading into the right place, so the times stay sorted."""
        spot = bisect.bisect_right(self.times, time)
        self.times.insert(spot, time)
        self.values.insert(spot, value)
```

`bisect_right` puts a reading after any others with the same time, so two
readings taken at the same moment stay in the order you added them.

The database itself is just a dictionary of series, one for each thing you
measure. Writing to a series that doesn't exist yet makes it. Put this
class at the bottom of the file, below `Series`:

```python
class TinyTSDB:
    """A tiny time-series database: one named series for each thing you measure."""

    def __init__(self):
        self.series = {}

    def write(self, name, time, value):
        """Add one reading to a series, making the series if it's new."""
        self.series.setdefault(name, Series(name)).add(time, value)
```

Try it with a morning of readings, every 15 minutes from 08:00 to 11:45.
The 09:30 reading is missing from the list and only gets written at the end:

```python
readings = [
    (480, 65), (495, 66), (510, 66), (525, 67),
    (540, 68), (555, 69), (585, 71),
    (600, 72), (615, 74), (630, 73), (645, 73),
    (660, 75), (675, 76), (690, 77), (705, 78),
]
db = TinyTSDB()
for time, temp in readings:
    db.write("temperature", time, temp)
db.write("temperature", 570, 70)  # The 09:30 reading turns up late.
temperature = db.series["temperature"]
print([clock(time) for time in temperature.times[4:8]])
```

```text
['09:00', '09:15', '09:30', '09:45']
```

The late reading went straight into its proper place between 09:15 and
09:45.

## Step 2: Ask About a Stretch of Time

Most questions you'll ask a time-series database come down to "what
happened between this time and that time?" Because the times are sorted, you don't
need to look at every reading to answer it. Two binary searches find where
the stretch starts and where it ends, and everything in between is the
answer.

`bisect_left` finds the first reading at or after `start`, and
`bisect_right` finds the spot just after the last reading at or before
`end`, so both ends are included. Add this to `Series`:

<!-- fmt:off -->
```python
    def query(self, start, end):
        """Return the (time, value) readings from start to end, both included."""
        first = bisect.bisect_left(self.times, start)
        last = bisect.bisect_right(self.times, end)
        return list(zip(self.times[first:last], self.values[first:last]))
```
<!-- fmt:on -->

Try it:

```python
for time, temp in temperature.query(540, 600):
    print(clock(time), temp)
```

```text
09:00 68
09:15 69
09:30 70
09:45 71
10:00 72
```

With 16 readings that's no big deal. With a million, a binary search needs
about 20 looks to find its place, where checking every reading would need a
million.

## Step 3: Squash Each Hour Into a Summary

Nobody wants to look through a reading from every 15 minutes for a whole
year. For
older data, an hourly or daily summary tells you nearly as much and takes
far less room. Making a series coarser like this is called downsampling.

The idea is to drop each reading into a bucket. For one-hour buckets,
everything from 09:00 up to 09:59 goes into the 09:00 bucket. Taking away
the remainder after dividing by the bucket width (`time % width`) gives the
start of the bucket. Then each bucket is boiled down to three numbers: the
average, the lowest and the highest. Add this to `Series`:

<!-- fmt:off -->
```python
    def downsample(self, width):
        """Squash the readings into buckets `width` minutes wide: (start, average, min, max)."""
        buckets = {}
        for time, value in zip(self.times, self.values):
            bucket_start = time - time % width
            buckets.setdefault(bucket_start, []).append(value)
        return [
            (start, round(sum(values) / len(values), 1), min(values), max(values))
            for start, values in buckets.items()
        ]
```
<!-- fmt:on -->

The readings are already in time order, so the buckets get made in time
order too, and a Python dictionary remembers the order its keys were added.

Try it:

```python
for start, average, low, high in temperature.downsample(60):
    print(clock(start), "average", average, "min", low, "max", high)
```

```text
08:00 average 66.0 min 65 max 67
09:00 average 69.5 min 68 max 71
10:00 average 73.0 min 72 max 74
11:00 average 76.5 min 75 max 78
```

Sixteen readings became four lines, and you can still see the morning
get warmer hour by hour.

## Step 4: Store the Gaps Between the Times

Real timestamps are big numbers. Many systems count seconds since the start
of 1970, which today is a ten-digit number. But readings from a station
usually arrive at a steady pace, so the gap from one reading to the next is
small and nearly always the same.

So instead of storing every time, store the first one and then only the
gaps. This is called delta encoding (delta is the Greek letter mathematicians
use for "a change in"). To get the times back, add the gaps up again. Put
these two functions at the bottom of the file:

```python
def delta_encode(times):
    """Keep the first time, then only the gap before each one after it."""
    return times[:1] + [later - earlier for earlier, later in zip(times, times[1:])]


def delta_decode(deltas):
    """Add the gaps back up to get the original times."""
    times = []
    for delta in deltas:
        times.append(times[-1] + delta if times else delta)
    return times
```

Try it:

```python
deltas = delta_encode(temperature.times)
print(deltas)
print(delta_decode(deltas) == temperature.times)
```

```text
[480, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15]
True
```

A list of small, repeated numbers like that packs down into far fewer bytes
than the original times. Real databases go one step further. Facebook's
Gorilla database, described in a 2015 paper, stores the change in the gap
(a "delta of deltas"), which for steady readings is zero almost every time
and can be written in a single bit. Prometheus's storage engine borrowed
the same idea.

## Step 5: Throw Away Old Readings

A thermometer that reports every 15 minutes writes 96 readings a day, and
a database that never forgets anything just keeps growing. A retention limit
fixes that: anything older than a certain age gets thrown away, like
clearing out last week's newspapers.

You tell the series what time it is now and how old a reading may be. One
more binary search finds the first reading young enough to keep, and
everything before it goes. Because the old readings are all together at the
front of the lists, that's a single slice to delete. Add this to `Series`:

<!-- fmt:off -->
```python
    def drop_older_than(self, now, max_age):
        """Forget every reading taken more than max_age before now, and say how many went."""
        cutoff = bisect.bisect_left(self.times, now - max_age)
        del self.times[:cutoff]
        del self.values[:cutoff]
        return cutoff
```
<!-- fmt:on -->

Say it's 11:45 now and you only keep the last two hours:

```python
dropped = temperature.drop_older_than(705, 120)
print(dropped, "dropped, oldest left is", clock(temperature.times[0]))
```

```text
7 dropped, oldest left is 09:45
```

Two hours before 11:45 is 09:45, so that reading stays and the seven before
it go.

## The Whole Program

Here's everything together, with a demo at the bottom that also writes one
humidity reading, to show the database keeping a separate series for each
thing it measures. Save it as `tiny_tsdb.py` and run `python tiny_tsdb.py`:

<!-- tutorial:program:start -->
```python
import bisect


def clock(time):
    """Turn minutes since midnight into a clock time like 09:30."""
    return f"{time // 60:02}:{time % 60:02}"


class Series:
    """One page of the logbook: readings of one thing, kept in time order."""

    def __init__(self, name):
        self.name = name
        self.times = []
        self.values = []

    def add(self, time, value):
        """Slot a reading into the right place, so the times stay sorted."""
        spot = bisect.bisect_right(self.times, time)
        self.times.insert(spot, time)
        self.values.insert(spot, value)

    def query(self, start, end):
        """Return the (time, value) readings from start to end, both included."""
        first = bisect.bisect_left(self.times, start)
        last = bisect.bisect_right(self.times, end)
        return list(zip(self.times[first:last], self.values[first:last]))

    def downsample(self, width):
        """Squash the readings into buckets `width` minutes wide: (start, average, min, max)."""
        buckets = {}
        for time, value in zip(self.times, self.values):
            bucket_start = time - time % width
            buckets.setdefault(bucket_start, []).append(value)
        return [
            (start, round(sum(values) / len(values), 1), min(values), max(values))
            for start, values in buckets.items()
        ]

    def drop_older_than(self, now, max_age):
        """Forget every reading taken more than max_age before now, and say how many went."""
        cutoff = bisect.bisect_left(self.times, now - max_age)
        del self.times[:cutoff]
        del self.values[:cutoff]
        return cutoff


class TinyTSDB:
    """A tiny time-series database: one named series for each thing you measure."""

    def __init__(self):
        self.series = {}

    def write(self, name, time, value):
        """Add one reading to a series, making the series if it's new."""
        self.series.setdefault(name, Series(name)).add(time, value)


def delta_encode(times):
    """Keep the first time, then only the gap before each one after it."""
    return times[:1] + [later - earlier for earlier, later in zip(times, times[1:])]


def delta_decode(deltas):
    """Add the gaps back up to get the original times."""
    times = []
    for delta in deltas:
        times.append(times[-1] + delta if times else delta)
    return times


if __name__ == "__main__":
    readings = [
        (480, 65), (495, 66), (510, 66), (525, 67),
        (540, 68), (555, 69), (585, 71),
        (600, 72), (615, 74), (630, 73), (645, 73),
        (660, 75), (675, 76), (690, 77), (705, 78),
    ]
    db = TinyTSDB()
    for time, temp in readings:
        db.write("temperature", time, temp)
    db.write("temperature", 570, 70)  # The 09:30 reading turns up late.
    db.write("humidity", 480, 81)
    temperature = db.series["temperature"]
    print(len(temperature.times), "temperature readings, series:", list(db.series))

    print("From 09:00 to 10:00:")
    for time, temp in temperature.query(540, 600):
        print(" ", clock(time), temp)

    print("Hourly summary:")
    for start, average, low, high in temperature.downsample(60):
        print(" ", clock(start), "average", average, "min", low, "max", high)

    deltas = delta_encode(temperature.times)
    print("Times as gaps:", deltas)
    print("Decodes back exactly:", delta_decode(deltas) == temperature.times)

    dropped = temperature.drop_older_than(705, 120)
    print("Dropped", dropped, "old readings, oldest left is", clock(temperature.times[0]))
```
<!-- tutorial:program:end -->

<!-- tutorial:output:start -->
```text
16 temperature readings, series: ['temperature', 'humidity']
From 09:00 to 10:00:
  09:00 68
  09:15 69
  09:30 70
  09:45 71
  10:00 72
Hourly summary:
  08:00 average 66.0 min 65 max 67
  09:00 average 69.5 min 68 max 71
  10:00 average 73.0 min 72 max 74
  11:00 average 76.5 min 75 max 78
Times as gaps: [480, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15]
Decodes back exactly: True
Dropped 7 old readings, oldest left is 09:45
```
<!-- tutorial:output:end -->

The late 09:30 reading landed in its proper place, the range query found
five readings with two binary searches, four hourly lines summed up the
whole morning, the times shrank to a list of 15s, and the retention limit
cleared out everything from before 09:45.

## Make It Better

Your database works, but real ones do a lot more. PyTSDB, the full project
these docs describe, shows several of the next steps:

- Use real times. PyTSDB timestamps are proper `datetime` objects that must
  carry a timezone, and each reading can have tags such as
  `sensor="kitchen"`. See [data points](concepts/datapoints.md).
- Filter by tags as well as time. A query first finds the time range by
  binary search, then keeps only the readings whose tags match. See
  [queries](concepts/queries.md) and [time series](concepts/series.md).
- Choose how to summarise. As well as average, minimum and maximum, PyTSDB
  can add up a bucket or count its readings, with buckets of any size. See
  [aggregation](concepts/aggregation.md) and
  [downsampling](concepts/downsampling.md).
- Give each series its own retention limit and apply them all in one go.
  See [retention](concepts/retention.md).
- Save to a file without ever leaving half a file behind if the computer
  crashes. See [saving safely](concepts/saving-safely.md).

Or install PyTSDB and compare it with yours: `pip install fromscratch-pytsdb`.

<!-- series:next-tutorial:start -->
## What's Next

Want to go deeper? The [PyTSDB docs](index.md) explain every idea from this tutorial in more detail and show what the full project can do.

Next tutorial: [PyVecDB](https://robcox2910.github.io/pyvecdb/tutorial/): you'll build a song database that describes each song with numbers, then finds the songs most like the one you pick.

Or pick any other tutorial from the [Build It Yourself](https://robcox2910.github.io/tutorials/) page. Each one stands on its own, so you can start wherever you like.
<!-- series:next-tutorial:end -->
