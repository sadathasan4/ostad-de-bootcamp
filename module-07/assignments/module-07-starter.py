#!/usr/bin/env python3
"""Module 7 assignment — starter.

Copy this into your own repo as week-07/report.py and fill in the TODOs.

    cp module-07/assignments/module-07-starter.py week-07/report.py

Run it from the repo root so the default paths work:

    python week-07/report.py --group month

Right now it loads nothing and prints nothing useful. That is the job.
There are 9 TODOs. Finishing TODO 1-7 is the assignment done;
8 and 9 are the stretch.
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd

LOG = logging.getLogger("report")

# Only a delivered parcel earns its fee. Think about why the other three
# statuses are not just "bad rows to drop".
EARNING_STATUS = "delivered"

GROUPS = {
    "month":   "month",
    "zone":    "zone_name",
    "city":    "city",
    "rider":   "rider_name",
    "vehicle": "vehicle",
    "hub":     "hub",
}


# ----------------------------------------------------------------- loading
def load(deliveries: Path, riders: Path, zones: Path):
    """TODO 1 — read the three files.

    deliveries and riders are CSV. zones is JSON (a list of objects:
    pd.read_json handles it directly).

    Return them as three DataFrames, in that order.
    """
    raise NotImplementedError("TODO 1: load the three files")


# ---------------------------------------------------------------- cleaning
def parse_money(s: pd.Series) -> pd.Series:
    """TODO 2 — turn the money text into float64.

    The column holds three styles:   '84.48'   'Tk 97.44'   'BDT 1,240.50'

    Strip the currency word, remove the thousands comma, then convert.
    Use errors='coerce' so a value you did not anticipate becomes NaN
    instead of crashing the run — then you can COUNT the failures.
    """
    raise NotImplementedError("TODO 2: parse the money column")


def tidy_names(s: pd.Series) -> pd.Series:
    """TODO 3 — clean the rider names.

    They arrive padded, UPPER, lower, and with double spaces inside.
    Three .str calls. The order matters — work out which one has to be
    last and why.
    """
    raise NotImplementedError("TODO 3: tidy the names")


def clean(d: pd.DataFrame, r: pd.DataFrame, clock: str):
    """Return (deliveries, riders, stats). stats is a plain dict of counts
    you will print at the end — fill a key in as you handle each problem."""
    stats = {"raw_rows": len(d), "raw_rider_rows": len(r)}

    # TODO 4 — duplicates. There are two kinds and they are NOT the same
    #   problem.
    #   (a) byte-identical rows in deliveries: an export that ran twice.
    #   (b) a repeated rider_id in riders: harmless on its own, but it
    #       multiplies rows when you merge. Deal with it BEFORE the merge.
    #   Record both counts in stats as 'exact_duplicates' and
    #   'duplicate_rider_ids'.
    stats["exact_duplicates"] = 0           # <- replace
    stats["duplicate_rider_ids"] = 0        # <- replace

    # TODO 5 — apply parse_money to delivery_fee and cod_amount, and
    #   tidy_names to rider_name. Record how many fees failed to parse
    #   in stats['unparseable_fee'].
    stats["unparseable_fee"] = 0            # <- replace

    # TODO 6 — the timezone.
    #   picked_at_utc looks like '2026-01-31T20:30:00Z'. The Z means UTC.
    #   The company is in Dhaka, UTC+6.
    #     ts    = pd.to_datetime(..., format='%Y-%m-%dT%H:%M:%SZ', utc=True)
    #     local = ts.dt.tz_convert('Asia/Dhaka')
    #   Add a 'month' column as 'YYYY-MM'. Which clock it comes from
    #   depends on the --clock flag, so you can show the difference.
    #   Record in stats how many rows change CALENDAR DAY and how many
    #   change MONTH, as 'day_shifted' and 'month_shifted'.
    stats["day_shifted"] = 0                # <- replace
    stats["month_shifted"] = 0              # <- replace

    return d, r, stats


# ------------------------------------------------------------------ joining
def join(d: pd.DataFrame, r: pd.DataFrame, z: pd.DataFrame, stats: dict):
    """TODO 7 — join deliveries to riders (on rider_id), then to zones
    (on zone_code).

    Use how='left' and indicator=... on both, and count the misses into
    stats['no_rider_match'] and stats['no_zone_match'].

    Before you return, assert that the row count did not change. If it
    did, you skipped part of TODO 4 — and nothing else will tell you.
    """
    raise NotImplementedError("TODO 7: join the three tables")


# -------------------------------------------------------------- aggregating
def summarise(m: pd.DataFrame, by: str, min_parcels: int) -> pd.DataFrame:
    """TODO 8 — group and aggregate.

    Keep only rows whose status is EARNING_STATUS, then group by
    GROUPS[by] and produce these columns, using named aggregation:

        parcels   count of parcel_id
        revenue   sum of delivery_fee
        avg_fee   mean of delivery_fee
        avg_kg    mean of weight_kg
        riders    number of distinct rider_id

    Drop groups with fewer than min_parcels parcels. Sort by month when
    grouping by month, otherwise by revenue, descending.
    """
    raise NotImplementedError("TODO 8: group and aggregate")


def failure_rates(m: pd.DataFrame) -> pd.DataFrame:
    """TODO 9 (stretch) — a crosstab of zone_type against status,
    normalised across each row so you get percentages.

    One zone type is much worse than the others. Say so in your README.
    """
    raise NotImplementedError("TODO 9: status mix by zone type")


# ------------------------------------------------------------------ output
def exclusions(m: pd.DataFrame, stats: dict) -> str:
    """Already written for you. Do not change it — it is the thing that
    proves your pipeline did not lose rows. If the last line does not say
    'balanced', something upstream is wrong."""
    kept = int((m["status"] == EARNING_STATUS).sum())
    not_earning = len(m) - kept
    total = stats["exact_duplicates"] + not_earning + kept
    return "\n".join([
        "EXCLUSIONS AND CAVEATS",
        "-" * 46,
        f"  raw delivery rows         : {stats['raw_rows']:>7,}",
        f"  exact duplicates removed  : {stats['exact_duplicates']:>7,}",
        f"  not delivered (excluded)  : {not_earning:>7,}",
        f"  rows earning a fee        : {kept:>7,}",
        "",
        f"  duplicate rider_id rows   : {stats['duplicate_rider_ids']:>7,}",
        f"  no matching rider         : {stats['no_rider_match']:>7,}",
        f"  no matching zone          : {stats['no_zone_match']:>7,}",
        f"  unparseable delivery_fee  : {stats['unparseable_fee']:>7,}",
        "",
        f"  timestamps moved a day    : {stats['day_shifted']:>7,}",
        f"  timestamps moved a month  : {stats['month_shifted']:>7,}",
        "",
        f"  {stats['raw_rows']:,} = {stats['exact_duplicates']:,} + "
        f"{not_earning:,} + {kept:,}   "
        f"[{'balanced' if total == stats['raw_rows'] else 'DOES NOT BALANCE'}]",
    ])


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Monthly courier revenue report from three raw files.")
    p.add_argument("--deliveries", type=Path, default=Path("module-07/data/deliveries_raw.csv"))
    p.add_argument("--riders", type=Path, default=Path("module-07/data/riders_raw.csv"))
    p.add_argument("--zones", type=Path, default=Path("module-07/data/zones_raw.json"))
    p.add_argument("--group", choices=sorted(GROUPS), default="month")
    p.add_argument("--clock", choices=["dhaka", "utc"], default="dhaka")
    p.add_argument("--top", type=int, default=0)
    p.add_argument("--min-parcels", type=int, default=0)
    p.add_argument("--out", type=Path)
    p.add_argument("--format", choices=["csv", "parquet"], default="csv")
    p.add_argument("--log-level", default="INFO",
                   choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    a = p.parse_args(argv)

    logging.basicConfig(level=getattr(logging, a.log_level),
                        format="%(levelname)-7s %(message)s")

    for f in (a.deliveries, a.riders, a.zones):
        if not f.exists():
            LOG.error("file not found: %s", f)
            return 2

    d, r, z = load(a.deliveries, a.riders, a.zones)
    d, r, stats = clean(d, r, a.clock)
    m = join(d, r, z, stats)

    table = summarise(m, a.group, a.min_parcels)
    if a.top:
        table = table.head(a.top)

    earned = m[m["status"] == EARNING_STATUS]
    print(f"\nCOURIER REVENUE BY {a.group.upper()}   "
          f"(months on the {a.clock.upper()} clock)\n")
    print(table.to_string())
    print(f"\n  delivered parcels : {len(earned):,}")
    print(f"  revenue           : BDT {earned['delivery_fee'].sum():,.2f}")

    print("\n" + exclusions(m, stats))

    # TODO (stretch) — write the table out when --out is given, in the
    # format --format asks for. Create the parent folder if it is missing.

    return 0


if __name__ == "__main__":
    sys.exit(main())
