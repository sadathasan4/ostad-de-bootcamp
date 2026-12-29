"""TODO 7-9: GeoJSON -> DataFrame -> date-partitioned Parquet.

Notice there is no `import requests` in this file, and there must not
be. Keeping HTTP out of here is what lets the tests run offline in half
a second. Run them with:

    python -m pytest week-08/tests -q
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

LOG = logging.getLogger("transform")

KEEP = ["id", "time_utc", "magnitude", "mag_type", "place", "depth_km",
        "latitude", "longitude", "felt_reports", "tsunami", "significance",
        "status", "event_type", "url"]


def features_to_frame(features: list[dict]) -> pd.DataFrame:
    """TODO 7 - flatten the features into one row each.

    A feature looks like:

        {"id": "us7000abcd",
         "properties": {"mag": 5.1, "place": "...", "time": 1762000000000,
                        "magType": "mb", "felt": null, "tsunami": 0,
                        "sig": 400, "status": "reviewed", "type": "earthquake",
                        "url": "..."},
         "geometry": {"type": "Point", "coordinates": [140.0, 35.0, 42.0]}}

    TWO TRAPS, and both of them are silent:

      1. coordinates is [longitude, latitude, depth]. LONGITUDE FIRST.
         Every map you have ever used says lat, lon. Swap them and your
         earthquakes appear in the ocean and nothing errors.

      2. 'time' is epoch MILLISECONDS, UTC. Not seconds. Use
         pd.to_datetime(..., unit='ms', utc=True). Treat it as seconds
         and your 2026 data lands in 1970.

    Return the columns in KEEP, in that order. Empty input must return
    an empty frame with those columns, not a crash.
    """
    raise NotImplementedError("TODO 7: flatten the features")


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """TODO 8 - return (cleaned_frame, stats_dict).

    stats must carry: received, no_id, duplicates, no_magnitude, kept.

    Decide, and be able to defend it in review:

      - a row with no `id`        -> drop it. You cannot deduplicate or
                                     reference what has no key.
      - the same `id` twice       -> keep one. This really happens: an
                                     event gets revised while you are
                                     paging, and shows up on two pages.
      - a row with no `magnitude` -> KEEP IT, and count it. The event
                                     was detected but not sized. That
                                     is information, not corruption.

    Sort by time before returning. Future you will thank present you.
    """
    raise NotImplementedError("TODO 8: clean and count")


def write_partitioned(df: pd.DataFrame, root: Path,
                      compression: str = "snappy") -> list[Path]:
    """TODO 9 - one Parquet file per UTC day, Hive-style:

        root/year=2026/month=11/day=03/events.parquet

    Zero-pad month and day, or '2026/month=9' sorts after 'month=10'
    and every listing you ever do is in the wrong order.

    Partition on the UTC day, not local time. A partition key that
    changes depending on who is reading is not a key. (Module 7 Class 2,
    if you want to relive it.)

    Make it IDEMPOTENT: running the same day twice must replace that
    day's file, not add a second one. A pipeline you cannot safely
    re-run is a pipeline you will be afraid of at 2am.

    Return the list of paths you wrote.
    """
    raise NotImplementedError("TODO 9: partitioned write")
