"""Tests for the TimeSeries class."""

from datetime import UTC, datetime

import pytest

from pytsdb.datapoint import DataPoint
from pytsdb.errors import EmptySeriesError
from pytsdb.series import TimeSeries

TEMP_HIGH = 75.0
TEMP_MID = 72.5
TEMP_LOW = 68.0
EXPECTED_COUNT_TWO = 2
YEAR_2024 = 2024
MONTH_JULY = 7
DAY_4 = 4
HOUR_10 = 10
HOUR_12 = 12
HOUR_14 = 14


def _ts(hour: int) -> datetime:
    """Create a UTC timestamp on July 4, 2024 at the given hour."""
    return datetime(YEAR_2024, MONTH_JULY, DAY_4, hour, 0, tzinfo=UTC)


class TestTimeSeriesBasics:
    """Test basic TimeSeries operations."""

    def test_new_series_is_empty(self) -> None:
        """A freshly created series should have zero points."""
        series = TimeSeries("temp")
        assert len(series) == 0

    def test_add_point(self) -> None:
        """Adding a point should increase the length."""
        series = TimeSeries("temp")
        series.add(DataPoint(timestamp=_ts(HOUR_10), value=TEMP_MID))
        assert len(series) == 1

    def test_points_stay_sorted(self) -> None:
        """Points should be in chronological order regardless of insertion order."""
        series = TimeSeries("temp")
        series.add(DataPoint(timestamp=_ts(HOUR_14), value=TEMP_HIGH))
        series.add(DataPoint(timestamp=_ts(HOUR_10), value=TEMP_LOW))
        series.add(DataPoint(timestamp=_ts(HOUR_12), value=TEMP_MID))
        timestamps = [p.timestamp for p in series]
        assert timestamps == [_ts(HOUR_10), _ts(HOUR_12), _ts(HOUR_14)]

    def test_add_value_convenience(self) -> None:
        """The add_value helper should create and insert a point."""
        series = TimeSeries("temp")
        dp = series.add_value(TEMP_MID, timestamp=_ts(HOUR_10), tags={"room": "kitchen"})
        assert dp.value == TEMP_MID
        assert len(series) == 1

    def test_add_value_default_timestamp(self) -> None:
        """Omitting the timestamp should stamp the point with the current UTC time."""
        series = TimeSeries("temp")
        dp = series.add_value(TEMP_MID)
        assert dp.timestamp.tzinfo is not None
        assert len(series) == 1

    def test_add_value_rejects_naive_timestamp(self) -> None:
        """A naive timestamp should be rejected with a clear error."""
        series = TimeSeries("temp")
        with pytest.raises(ValueError, match="timezone-aware"):
            series.add_value(TEMP_MID, timestamp=datetime(YEAR_2024, MONTH_JULY, DAY_4))  # noqa: DTZ001

    def test_iteration(self) -> None:
        """Iterating should yield points in chronological order."""
        series = TimeSeries("temp")
        series.add_value(TEMP_HIGH, timestamp=_ts(HOUR_14))
        series.add_value(TEMP_LOW, timestamp=_ts(HOUR_10))
        values = [p.value for p in series]
        assert values == [TEMP_LOW, TEMP_HIGH]


class TestTimeSeriesFirstLast:
    """Test the first/last properties."""

    def test_first(self) -> None:
        """Return the oldest point."""
        series = TimeSeries("temp")
        series.add_value(TEMP_HIGH, timestamp=_ts(HOUR_14))
        series.add_value(TEMP_LOW, timestamp=_ts(HOUR_10))
        assert series.first.value == TEMP_LOW

    def test_last(self) -> None:
        """Return the newest point."""
        series = TimeSeries("temp")
        series.add_value(TEMP_HIGH, timestamp=_ts(HOUR_14))
        series.add_value(TEMP_LOW, timestamp=_ts(HOUR_10))
        assert series.last.value == TEMP_HIGH

    def test_first_empty_raises(self) -> None:
        """Raise EmptySeriesError when series has no points."""
        series = TimeSeries("temp")
        with pytest.raises(EmptySeriesError):
            _ = series.first

    def test_last_empty_raises(self) -> None:
        """Raise EmptySeriesError when series has no points."""
        series = TimeSeries("temp")
        with pytest.raises(EmptySeriesError):
            _ = series.last


class TestTimeSeriesClear:
    """Test clearing a series."""

    def test_clear(self) -> None:
        """Clear should remove all points."""
        series = TimeSeries("temp")
        series.add_value(TEMP_MID, timestamp=_ts(HOUR_10))
        series.clear()
        assert len(series) == 0


class TestTimeSeriesSerialization:
    """Test to_dict / from_dict round-trip."""

    def test_round_trip(self) -> None:
        """Serialising and deserialising should preserve data."""
        series = TimeSeries("temp")
        series.add_value(TEMP_MID, timestamp=_ts(HOUR_10), tags={"room": "kitchen"})
        series.add_value(TEMP_HIGH, timestamp=_ts(HOUR_14))

        restored = TimeSeries.from_dict(series.to_dict())
        assert restored.name == "temp"
        assert len(restored) == EXPECTED_COUNT_TWO
        assert restored.first.value == TEMP_MID

    def test_from_dict_bad_name(self) -> None:
        """Raise TypeError if name is not a string."""
        with pytest.raises(TypeError, match="name"):
            TimeSeries.from_dict({"name": 123, "points": []})

    def test_from_dict_bad_points(self) -> None:
        """Raise TypeError if points is not a list."""
        with pytest.raises(TypeError, match="points"):
            TimeSeries.from_dict({"name": "temp", "points": "bad"})

    def test_from_dict_bad_point_item(self) -> None:
        """Raise TypeError if a point entry is not a dict."""
        with pytest.raises(TypeError, match="each point"):
            TimeSeries.from_dict({"name": "temp", "points": ["bad"]})


def test_readings_at_the_same_moment_stay_in_arrival_order() -> None:
    """Regression: same-moment readings used to be sorted by value, not kept as they came."""
    series = TimeSeries("temp")
    series.add_value(TEMP_HIGH, timestamp=_ts(HOUR_10))
    series.add_value(TEMP_LOW, timestamp=_ts(HOUR_10))
    series.add_value(TEMP_MID, timestamp=_ts(HOUR_10))
    assert [point.value for point in series] == [TEMP_HIGH, TEMP_LOW, TEMP_MID]


class TestTimeSeriesBetween:
    """Test range look-ups straight on a series."""

    def test_between_returns_inclusive_window(self) -> None:
        """Points on the start and end times are included."""
        series = TimeSeries("temp")
        for hour, value in ((HOUR_10, TEMP_LOW), (HOUR_12, TEMP_MID), (HOUR_14, TEMP_HIGH)):
            series.add(DataPoint(timestamp=_ts(hour), value=value))
        assert [p.value for p in series.between(_ts(HOUR_10), _ts(HOUR_12))] == [TEMP_LOW, TEMP_MID]

    def test_between_with_no_bounds_returns_everything(self) -> None:
        """No start and no end means the whole series."""
        series = TimeSeries("temp")
        series.add(DataPoint(timestamp=_ts(HOUR_10), value=TEMP_LOW))
        series.add(DataPoint(timestamp=_ts(HOUR_12), value=TEMP_MID))
        assert len(series.between()) == EXPECTED_COUNT_TWO

    def test_between_on_empty_series(self) -> None:
        """An empty series has nothing in any window."""
        assert TimeSeries("temp").between(_ts(HOUR_10), _ts(HOUR_12)) == []

    def test_between_hands_out_copies(self) -> None:
        """Editing a returned point's tags leaves the series alone."""
        series = TimeSeries("temp")
        series.add(DataPoint(timestamp=_ts(HOUR_10), value=TEMP_LOW, tags={"room": "kitchen"}))
        series.between()[0].tags["room"] = "garage"
        assert series.first.tags == {"room": "kitchen"}
