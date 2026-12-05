"""Tests for the TimeSeriesDB class."""

from datetime import UTC, datetime, timedelta

import pytest

from pytsdb import series as series_module
from pytsdb.aggregation import AggFunc
from pytsdb.database import TimeSeriesDB
from pytsdb.datapoint import DataPoint
from pytsdb.errors import DuplicateSeriesError, SeriesNotFoundError

YEAR_2024 = 2024
MONTH_JULY = 7
DAY_1 = 1
DAY_4 = 4
DAY_10 = 10
HOUR_9 = 9
HOUR_10 = 10
HOUR_11 = 11
HOUR_12 = 12
ONE_HOUR = timedelta(hours=1)
ONE_DAY = timedelta(days=1)
TEMP_LOW = 68.0
TEMP_MID = 72.5
TEMP_HIGH = 75.0
EXPECTED_AVG = 71.5
EXPECTED_RATE = 0.00125  # (72.5 - 68.0) / 3600


def _ts(hour: int, day: int = DAY_4) -> datetime:
    """Create a UTC timestamp in July 2024."""
    return datetime(YEAR_2024, MONTH_JULY, day, hour, 0, tzinfo=UTC)


class TestSeriesCRUD:
    """Test creating, listing, and deleting series."""

    def test_create_series(self) -> None:
        """Create a new series and verify it exists."""
        db = TimeSeriesDB()
        series = db.create_series("temp")
        assert series.name == "temp"
        assert db.series_count == 1

    def test_duplicate_series_raises(self) -> None:
        """Creating a series with a duplicate name should raise."""
        db = TimeSeriesDB()
        db.create_series("temp")
        with pytest.raises(DuplicateSeriesError):
            db.create_series("temp")

    def test_get_series(self) -> None:
        """Retrieve a series by name."""
        db = TimeSeriesDB()
        db.create_series("temp")
        series = db.get_series("temp")
        assert series.name == "temp"

    def test_get_missing_raises(self) -> None:
        """Getting a non-existent series should raise."""
        db = TimeSeriesDB()
        with pytest.raises(SeriesNotFoundError):
            db.get_series("nope")

    def test_delete_series(self) -> None:
        """Delete a series and verify it's gone."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.delete_series("temp")
        assert db.series_count == 0

    def test_delete_missing_raises(self) -> None:
        """Deleting a non-existent series should raise."""
        db = TimeSeriesDB()
        with pytest.raises(SeriesNotFoundError):
            db.delete_series("nope")

    def test_list_series(self) -> None:
        """List series names in alphabetical order."""
        db = TimeSeriesDB()
        db.create_series("humidity")
        db.create_series("temperature")
        db.create_series("pressure")
        assert db.list_series() == ["humidity", "pressure", "temperature"]


class TestDataOperations:
    """Test adding and querying data through the DB."""

    def test_add_and_query(self) -> None:
        """Add points and query them back."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10))
        db.add_point("temp", value=TEMP_MID, timestamp=_ts(HOUR_12))
        points = db.query("temp")
        assert len(points) == 2  # noqa: PLR2004

    def test_add_to_missing_raises(self) -> None:
        """Adding to a non-existent series should raise."""
        db = TimeSeriesDB()
        with pytest.raises(SeriesNotFoundError):
            db.add_point("nope", value=TEMP_LOW)

    def test_query_with_time_range(self) -> None:
        """Query with start/end bounds."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_9))
        db.add_point("temp", value=TEMP_MID, timestamp=_ts(HOUR_10))
        db.add_point("temp", value=TEMP_HIGH, timestamp=_ts(HOUR_11))
        result = db.query("temp", start=_ts(HOUR_10), end=_ts(HOUR_10))
        assert len(result) == 1
        assert result[0].value == TEMP_MID

    def test_query_with_tags(self) -> None:
        """Query filtering by tags."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10), tags={"room": "kitchen"})
        db.add_point("temp", value=TEMP_MID, timestamp=_ts(HOUR_11), tags={"room": "bedroom"})
        result = db.query("temp", tags={"room": "kitchen"})
        assert len(result) == 1
        assert result[0].value == TEMP_LOW


class TestAggregation:
    """Test aggregation through the DB."""

    def test_hourly_avg(self) -> None:
        """Aggregate hourly averages."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10))
        db.add_point("temp", value=TEMP_HIGH, timestamp=_ts(HOUR_10))
        result = db.aggregate("temp", window=ONE_HOUR, func=AggFunc.AVG)
        assert len(result) == 1
        assert result[0].value == pytest.approx(EXPECTED_AVG)

    def test_aggregate_empty_returns_empty(self) -> None:
        """Aggregating an empty series should return empty list."""
        db = TimeSeriesDB()
        db.create_series("temp")
        result = db.aggregate("temp", window=ONE_HOUR)
        assert result == []


class TestDownsampling:
    """Test downsampling through the DB."""

    def test_downsample(self) -> None:
        """Downsample through the DB facade."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10))
        db.add_point("temp", value=TEMP_HIGH, timestamp=_ts(HOUR_10))
        result = db.downsample("temp", target_interval=ONE_HOUR)
        assert len(result) == 1


class TestRateOfChange:
    """Test rate-of-change computation."""

    def test_basic_rate(self) -> None:
        """Compute rate between two points (units per second)."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10))
        db.add_point("temp", value=TEMP_MID, timestamp=_ts(HOUR_11))
        result = db.rate_of_change("temp")
        assert len(result) == 1
        assert result[0].value == pytest.approx(EXPECTED_RATE)

    def test_empty_series(self) -> None:
        """Rate of change on empty series returns empty list."""
        db = TimeSeriesDB()
        db.create_series("temp")
        assert db.rate_of_change("temp") == []

    def test_single_point(self) -> None:
        """Rate of change with one point returns empty list."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10))
        assert db.rate_of_change("temp") == []


class TestRetention:
    """Test retention policy through the DB."""

    def test_apply_retention(self) -> None:
        """Old points should be removed after applying retention."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10, day=DAY_1))
        db.add_point("temp", value=TEMP_MID, timestamp=_ts(HOUR_10, day=DAY_10))
        db.set_retention("temp", max_age=timedelta(days=5))
        now = _ts(HOUR_10, day=DAY_10)
        removed = db.apply_retention(now=now)
        assert removed == 1
        series = db.get_series("temp")
        assert len(series) == 1

    def test_set_retention_missing_raises(self) -> None:
        """Setting retention on a missing series should raise."""
        db = TimeSeriesDB()
        with pytest.raises(SeriesNotFoundError):
            db.set_retention("nope", max_age=ONE_DAY)

    def test_delete_series_removes_retention(self) -> None:
        """Deleting a series should also remove its retention policy."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.set_retention("temp", max_age=ONE_DAY)
        db.delete_series("temp")
        # Re-create and verify no retention set
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10, day=DAY_1))
        removed = db.apply_retention(now=_ts(HOUR_10, day=DAY_10))
        assert removed == 0


class TestDatabaseSerialization:
    """Test to_dict / from_dict round-trip."""

    def test_round_trip(self) -> None:
        """Serialize and deserialize the full database."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10))
        db.set_retention("temp", max_age=ONE_DAY)

        restored = TimeSeriesDB.from_dict(db.to_dict())
        assert restored.list_series() == ["temp"]
        points = restored.query("temp")
        assert len(points) == 1
        assert points[0].value == TEMP_LOW

    def test_from_dict_bad_series_type(self) -> None:
        """Raise TypeError if series is not a dict."""
        with pytest.raises(TypeError, match="series"):
            TimeSeriesDB.from_dict({"series": "bad"})

    def test_from_dict_bad_retention_type(self) -> None:
        """Raise TypeError if retention is not a dict."""
        with pytest.raises(TypeError, match="retention"):
            TimeSeriesDB.from_dict({"series": {}, "retention": "bad"})


class TestNoSharedTags:
    """Regressions: tags handed out by the database used to be its own stored dicts."""

    def test_editing_a_queried_points_tags_leaves_the_database_alone(self) -> None:
        """Scribbling on the tags of a point from query() doesn't change what's stored."""
        db = TimeSeriesDB()
        db.create_series("t")
        db.add_point("t", value=TEMP_LOW, timestamp=_ts(10), tags={"room": "kitchen"})
        db.query("t")[0].tags["room"] = "hall"
        assert db.query("t")[0].tags == {"room": "kitchen"}

    def test_editing_the_added_points_tags_leaves_the_database_alone(self) -> None:
        """Scribbling on the tags of the point add_point() returns doesn't change what's stored."""
        db = TimeSeriesDB()
        db.create_series("t")
        added = db.add_point("t", value=TEMP_LOW, timestamp=_ts(10), tags={"room": "kitchen"})
        added.tags["room"] = "hall"
        assert db.query("t")[0].tags == {"room": "kitchen"}

    def test_editing_series_reads_leaves_the_series_alone(self) -> None:
        """first, last, iterating and points all hand out copies too."""
        db = TimeSeriesDB()
        series = db.create_series("t")
        series.add_value(TEMP_LOW, timestamp=_ts(10), tags={"room": "kitchen"})
        series.first.tags["a"] = "1"
        series.last.tags["b"] = "2"
        next(iter(series)).tags["c"] = "3"
        series.points[0].tags["d"] = "4"
        assert db.query("t")[0].tags == {"room": "kitchen"}


BIG_SERIES_SIZE = 1000
WINDOW_FIRST = 500
WINDOW_LAST = 502
WINDOW_SIZE = WINDOW_LAST - WINDOW_FIRST + 1


def _minute(n: int) -> datetime:
    """Return a timestamp *n* minutes after midnight on 4 July 2024."""
    return _ts(0) + timedelta(minutes=n)


def _big_db() -> TimeSeriesDB:
    """Return a database whose ``temp`` series has one reading a minute."""
    db = TimeSeriesDB()
    db.create_series("temp")
    for n in range(BIG_SERIES_SIZE):
        db.add_point("temp", value=float(n), timestamp=_minute(n))
    return db


class TestQueryCopiesOnlyMatches:
    """A range query copies only the points it returns, so it stays O(log n + k)."""

    def test_query_copies_only_the_matching_points(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Querying three points out of a thousand makes three copies, not a thousand."""
        db = _big_db()
        copies: list[DataPoint] = []
        real_copy = series_module._copy  # pyright: ignore[reportPrivateUsage]

        def counting_copy(point: DataPoint) -> DataPoint:
            """Count the copy, then make it."""
            copies.append(point)
            return real_copy(point)

        monkeypatch.setattr(series_module, "_copy", counting_copy)
        result = db.query("temp", start=_minute(WINDOW_FIRST), end=_minute(WINDOW_LAST))
        assert [p.value for p in result] == [float(n) for n in range(WINDOW_FIRST, WINDOW_LAST + 1)]
        assert len(copies) == WINDOW_SIZE

    def test_bounds_are_inclusive(self) -> None:
        """Points exactly on start and end are included."""
        db = _big_db()
        result = db.query("temp", start=_minute(0), end=_minute(BIG_SERIES_SIZE - 1))
        assert len(result) == BIG_SERIES_SIZE

    def test_window_between_points_is_empty(self) -> None:
        """A window that falls between two readings matches nothing."""
        db = _big_db()
        start = _minute(WINDOW_FIRST) + timedelta(seconds=1)
        end = _minute(WINDOW_FIRST) + timedelta(seconds=59)
        assert db.query("temp", start=start, end=end) == []

    def test_window_outside_the_series_is_empty(self) -> None:
        """Windows entirely before or after the series match nothing."""
        db = _big_db()
        assert db.query("temp", end=_minute(-1)) == []
        assert db.query("temp", start=_minute(BIG_SERIES_SIZE)) == []

    def test_start_after_end_is_empty(self) -> None:
        """A backwards window matches nothing."""
        db = _big_db()
        assert db.query("temp", start=_minute(WINDOW_LAST), end=_minute(WINDOW_FIRST)) == []

    def test_open_ended_queries(self) -> None:
        """Leaving out start or end means no bound on that side."""
        db = _big_db()
        assert len(db.query("temp", start=_minute(WINDOW_FIRST))) == BIG_SERIES_SIZE - WINDOW_FIRST
        assert len(db.query("temp", end=_minute(WINDOW_FIRST))) == WINDOW_FIRST + 1

    def test_queried_points_are_copies(self) -> None:
        """Changing a returned point's tags leaves the stored point alone."""
        db = TimeSeriesDB()
        db.create_series("temp")
        db.add_point("temp", value=TEMP_LOW, timestamp=_ts(HOUR_10), tags={"room": "kitchen"})
        first = db.query("temp", start=_ts(HOUR_10), end=_ts(HOUR_10))[0]
        first.tags["room"] = "garage"
        assert db.query("temp")[0].tags == {"room": "kitchen"}
