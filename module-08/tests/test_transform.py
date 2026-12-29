"""Tests for the cleaning, with no network anywhere.

This is the payoff for keeping HTTP out of transform.py: these run in
milliseconds, offline, on a plane, in CI. If your tests need the
internet, they are not tests, they are a weather report.

    python -m pytest module-08/tests -q
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

# Works from either module-08/tests or week-08/tests: look for the
# folder that actually holds transform.py.
_here = Path(__file__).resolve().parent
for _cand in (_here.parent / "solution", _here.parent, _here.parent.parent / "solution"):
    if (_cand / "transform.py").exists():
        sys.path.insert(0, str(_cand))
        break
else:                                                    # pragma: no cover
    raise RuntimeError("cannot find transform.py next to these tests")

from transform import clean, features_to_frame, write_partitioned  # noqa: E402


def feature(eid="us1", time_ms=1762000000000, mag=5.1, lon=140.0, lat=35.0,
            depth=42.0, felt=None):
    return {
        "type": "Feature", "id": eid,
        "properties": {"mag": mag, "place": "somewhere", "time": time_ms,
                       "magType": "mb", "felt": felt, "tsunami": 0, "sig": 400,
                       "status": "reviewed", "type": "earthquake",
                       "url": "https://example.test/e"},
        "geometry": {"type": "Point", "coordinates": [lon, lat, depth]},
    }


# ---------------------------------------------------------------- the traps
def test_coordinates_are_lon_lat_not_lat_lon():
    df = features_to_frame([feature(lon=140.0, lat=35.0)])
    assert df.loc[0, "longitude"] == 140.0
    assert df.loc[0, "latitude"] == 35.0


def test_time_is_milliseconds_not_seconds():
    # 1762000000000 ms == 2025-11-01T12:26:40Z. Read as seconds it
    # would land somewhere around the year 57,000.
    df = features_to_frame([feature(time_ms=1762000000000)])
    assert df.loc[0, "time_utc"].year == 2025


def test_time_is_timezone_aware_utc():
    df = features_to_frame([feature()])
    assert df.loc[0, "time_utc"].tzinfo is not None
    assert str(df.loc[0, "time_utc"].tz) == "UTC"


# ------------------------------------------------------------------ cleaning
def test_null_magnitude_is_kept_not_dropped():
    df = features_to_frame([feature(eid="a", mag=None), feature(eid="b", mag=5.0)])
    out, stats = clean(df)
    assert stats["kept"] == 2
    assert stats["no_magnitude"] == 1


def test_duplicate_ids_are_dropped():
    df = features_to_frame([feature(eid="same"), feature(eid="same"),
                            feature(eid="other")])
    out, stats = clean(df)
    assert stats["duplicates"] == 1
    assert stats["kept"] == 2


def test_rows_without_id_are_dropped():
    f = feature(eid=None)
    df = features_to_frame([f, feature(eid="good")])
    out, stats = clean(df)
    assert stats["no_id"] == 1
    assert stats["kept"] == 1


def test_output_is_sorted_by_time():
    df = features_to_frame([feature(eid="late", time_ms=1762000900000),
                            feature(eid="early", time_ms=1762000000000)])
    out, _ = clean(df)
    assert list(out["id"]) == ["early", "late"]


def test_empty_input_does_not_explode():
    df = features_to_frame([])
    out, stats = clean(df)
    assert stats["kept"] == 0
    assert out.empty


# -------------------------------------------------------------- partitioning
DAY = 86_400_000

def test_one_file_per_utc_day(tmp_path):
    base = 1762000000000
    df = features_to_frame([feature(eid=f"e{i}", time_ms=base + i * DAY)
                            for i in range(3)])
    out, _ = clean(df)
    paths = write_partitioned(out, tmp_path)
    assert len(paths) == 3
    assert all(p.name == "events.parquet" for p in paths)


def test_partition_folders_are_hive_style(tmp_path):
    df = features_to_frame([feature(time_ms=1762000000000)])
    out, _ = clean(df)
    p = write_partitioned(out, tmp_path)[0]
    parts = p.relative_to(tmp_path).parts
    assert parts[0].startswith("year=")
    assert parts[1].startswith("month=")
    assert parts[2].startswith("day=")


def test_rewriting_a_day_replaces_it(tmp_path):
    """Running twice must not double the rows. Idempotency is the whole
    reason you can re-run a failed pipeline without fear."""
    df = features_to_frame([feature(eid="a"), feature(eid="b")])
    out, _ = clean(df)
    write_partitioned(out, tmp_path)
    write_partitioned(out, tmp_path)
    files = list(tmp_path.rglob("*.parquet"))
    assert len(files) == 1
    assert len(pd.read_parquet(files[0])) == 2


def test_parquet_keeps_the_timestamp_type(tmp_path):
    df = features_to_frame([feature()])
    out, _ = clean(df)
    p = write_partitioned(out, tmp_path)[0]
    back = pd.read_parquet(p)
    assert str(back["time_utc"].dtype).startswith("datetime64")
    assert "UTC" in str(back["time_utc"].dtype)
