---
title: "Saving Safely -- Never Half a File"
description: "Save the database to a JSON file in a way that never leaves half a file behind, and refuse damaged files when loading."
---

# Saving Safely -- Never Half a File

pytsdb keeps everything in memory, so it's gone when your program ends.
To keep it, you save the database to a file in JSON (a plain-text format
for storing data that you can open in any text editor), and load it back
later:

```python
from datetime import datetime, timezone
from pytsdb import TimeSeriesDB, load, save

db = TimeSeriesDB()
db.create_series("temperature")
db.add_point("temperature", value=72.5,
             timestamp=datetime(2024, 7, 4, 8, 0, tzinfo=timezone.utc))

save(db, "weather.json")
again = load("weather.json")
print(again.list_series())  # ['temperature']
```

The simple way to save -- wipe the file, then write it out again -- has a
nasty problem: if the computer crashes halfway through, you're left with half
a file, and your data is gone.

So saving works like a careful student copying out their homework:

1. Write the new version on a **fresh sheet** -- a temporary file right next
   to the real one.
2. Make sure the **ink is dry** -- `fsync` pushes the bytes out of the
   computer's memory and onto the disk.
3. **Swap** the fresh sheet in for the old one in a single instant step.

At every moment there's a complete file: the old one or the new one, never
half of each. Lots of programs save whole files this way; Redis, for
example, writes its snapshot file to a temporary file and then swaps it in.
The code lives in `atomic.py`.

## When a Save File Is Damaged

Loading is careful too. If the file is missing, isn't valid JSON, or isn't
one of our save files at all, `load` raises a `PersistenceError`
that names the file. It never quietly hands back an empty database -- that
would be like a game starting a brand-new save and then overwriting your
old one the next time you pressed "save".

## What's Next

Next, see how PyTSDB is tested with thousands of made-up logbooks: [Property Testing -- No Reading Left Behind](../property-testing.md).
