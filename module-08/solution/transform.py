"""GeoJSON features -> a flat DataFrame -> date-partitioned Parquet.

No HTTP in this file. That is deliberate: every function here can be
tested with a dict you typed by hand, which is why the tests run in
milliseconds and work on a plane.
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

LOG = logging.getLogger("transform")

# The columns we keep. A raw USGS feature has about 26 properties and
# most of them are internal bookkeeping. Choosing is part of the job.
KEEP = ["id", "time_utc", "magnitude", "mag_type", "place", "depth_km",
        "latitude", "longitude", "felt_reports", "tsunami", "significance",
        "status", "event_type", "url"]


def features_to_frame(features: list[dict]) -> pd.DataFrame:
    """Flatten GeoJSON features into one row each.

    Two things in here catch everybody once.
    """
    rows = []
    for f in features:
        p = f.get("properties") or {}
        geom = (f.get("geometry") or {}).get("coordinates") or [None, None, None]

        # TRAP 1: GeoJSON coordinates are [longitude, latitude, depth].
        # Longitude FIRST. Every other mapping tool in your life says
        # lat, lon. Swap these and your earthquakes land in the sea.
        lon, lat = geom[0], geom[1]
        depth = geom[2] if len(geom) > 2 else None

        rows.append({
            "id": f.get("id"),
            "time_ms": p.get("time"),
            "magnitude": p.get("mag"),          # can be null, legitimately
            "mag_type": p.get("magType"),
            "place": p.get("place"),
            "depth_km": depth,
            "latitude": lat,
            "longitude": lon,
            "felt_reports": p.get("felt"),      # null means nobody reported
            "tsunami": p.get("tsunami"),
            "significance": p.get("sig"),
            "status": p.get("status"),
            "event_type": p.get("type"),
            "url": p.get("url"),
        })

    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=KEEP)

    # TRAP 2: 'time' is epoch MILLISECONDS, in UTC. Not seconds.
    # Read it as seconds and your 2026 earthquakes land in 1970.
    df["time_utc"] = pd.to_datetime(df["time_ms"], unit="ms", utc=True)

    return df[KEEP]


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Drop what cannot be used, keep what is merely missing.

    The difference matters. A row with no id is unusable -- we cannot
    deduplicate it or point at it later. A row with no magnitude is
    perfectly good data about an event that was detected but not sized.
    """
    stats = {"received": len(df)}

    if df.empty:
        stats.update(no_id=0, duplicates=0, no_magnitude=0, kept=0)
        return df, stats

    before = len(df)
    df = df[df["id"].notna()].copy()
    stats["no_id"] = before - len(df)

    # The API can hand you the same event twice across page boundaries
    # if events are revised mid-pull. Deduplicate on the stable key.
    before = len(df)
    df = df.drop_duplicates(subset=["id"], keep="last")
    stats["duplicates"] = before - len(df)

    # Counted, not dropped -- see docstring.
    stats["no_magnitude"] = int(df["magnitude"].isna().sum())

    df = df.sort_values("time_utc").reset_index(drop=True)
    stats["kept"] = len(df)
    return df, stats


def write_partitioned(df: pd.DataFrame, root: Path,
                      compression: str = "snappy") -> list[Path]:
    """Write one Parquet file per UTC day, Hive-style.

        root/year=2026/month=11/day=03/events.parquet

    Why partition at all? So that 'give me November 3rd' reads one small
    file instead of scanning the lot. The folder names are not
    decoration -- DuckDB, Spark and pandas all read them as columns and
    skip the folders they do not need.

    Why UTC? Because the source is UTC, and a partition key that
    depends on who is reading it is not a key. Convert for display,
    never for storage.
    """
    root = Path(root)
    written: list[Path] = []
    if df.empty:
        LOG.warning("nothing to write")
        return written

    day = df["time_utc"].dt.floor("D")
    for d, chunk in df.groupby(day, sort=True):
        folder = root / f"year={d.year:04d}" / f"month={d.month:02d}" / f"day={d.day:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "events.parquet"

        # Idempotent on purpose: re-running the same day replaces that
        # day's file instead of appending a second copy. A pipeline you
        # cannot safely run twice is a pipeline you will be afraid of.
        chunk.drop(columns=[]).to_parquet(path, compression=compression, index=False)
        written.append(path)
        LOG.debug("wrote %-46s %4d rows", str(path), len(chunk))

    return written
