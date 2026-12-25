#!/usr/bin/env python3
"""Module 7 assignment — reference solution.

    python report.py --group zone --top 5
    python report.py --group month --clock utc        # see the bug
    python report.py --group vehicle --format csv --out out/vehicle.csv

Every number this prints is reproducible from the three raw files.
Read it after you have had your own attempt, not before.
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd

LOG = logging.getLogger("report")

# Only a delivered parcel earns its fee. The other three statuses parse
# perfectly well — being readable and being revenue are different questions.
EARNING_STATUS = "delivered"


# ----------------------------------------------------------------- loading
def load(deliveries: Path, riders: Path, zones: Path):
    d = pd.read_csv(deliveries)
    r = pd.read_csv(riders)
    z = pd.read_json(zones)
    LOG.debug("loaded %d deliveries, %d rider rows, %d zones", len(d), len(r), len(z))
    return d, r, z


# ---------------------------------------------------------------- cleaning
def parse_money(s: pd.Series) -> pd.Series:
    """'BDT 1,240.50' / 'Tk 97.44' / '84.48'  ->  float."""
    # cod_amount has no currency words, so pandas already reads it as a
    # number and .str would raise. Only clean the column if it is text.
    if pd.api.types.is_numeric_dtype(s):
        return s.astype("float64")

    out = pd.to_numeric(
        s.str.replace(r"^(BDT|Tk)\s*", "", regex=True)
         .str.replace(",", "", regex=False)
         .str.strip(),
        errors="coerce",          # never raise — count the failures instead
    )
    # .astype keeps the result plain float64 whether pandas gave us the
    # old object dtype or the str dtype of pandas 3.
    return out.astype("float64")


def tidy_names(s: pd.Series) -> pd.Series:
    """Strip, collapse inner whitespace, then case. Case LAST."""
    return (s.str.strip()
             .str.replace(r"\s+", " ", regex=True)
             .str.title())


def clean(d: pd.DataFrame, r: pd.DataFrame, clock: str):
    stats = {"raw_rows": len(d), "raw_rider_rows": len(r)}

    # 1. exact duplicates -- an export that ran twice
    stats["exact_duplicates"] = int(d.duplicated().sum())
    d = d.drop_duplicates().copy()

    # 2. the expensive duplicate: a repeated key in the table we join TO.
    #    Leave these in and every one of their parcels is counted twice.
    stats["duplicate_rider_ids"] = int(r.duplicated(subset=["rider_id"]).sum())
    r = r.drop_duplicates(subset=["rider_id"]).copy()

    # 3. text that should be a number
    d["delivery_fee"] = parse_money(d["delivery_fee"])
    d["cod_amount"] = parse_money(d["cod_amount"])
    stats["unparseable_fee"] = int(d["delivery_fee"].isna().sum())

    # 4. messy names
    r["rider_name"] = tidy_names(r["rider_name"])

    # 5. timezone. The file is UTC; the business is in Dhaka, UTC+6.
    ts = pd.to_datetime(d["picked_at_utc"], format="%Y-%m-%dT%H:%M:%SZ", utc=True)
    local = ts.dt.tz_convert("Asia/Dhaka")
    stats["day_shifted"] = int((ts.dt.date != local.dt.date).sum())
    stats["month_shifted"] = int((ts.dt.strftime("%Y-%m") != local.dt.strftime("%Y-%m")).sum())
    d["picked_at"] = local
    d["month"] = (ts if clock == "utc" else local).dt.strftime("%Y-%m")

    # 6. small dtype win, and it makes value_counts honest
    for col in ("status", "zone_code"):
        d[col] = d[col].astype("category")

    return d, r, stats


# ------------------------------------------------------------------ joining
def join(d: pd.DataFrame, r: pd.DataFrame, z: pd.DataFrame, stats: dict):
    # how='left' on purpose: a parcel with an unknown rider is still revenue.
    # inner would delete it and say nothing.
    m = d.merge(r, on="rider_id", how="left", indicator="rider_match")
    stats["no_rider_match"] = int((m["rider_match"] == "left_only").sum())

    m = m.merge(z, on="zone_code", how="left", indicator="zone_match")
    stats["no_zone_match"] = int((m["zone_match"] == "left_only").sum())

    if len(m) != len(d):
        raise SystemExit(f"merge changed the row count: {len(d)} -> {len(m)}")
    return m


# -------------------------------------------------------------- aggregating
GROUPS = {
    "month":   "month",
    "zone":    "zone_name",
    "city":    "city",
    "rider":   "rider_name",
    "vehicle": "vehicle",
    "hub":     "hub",
}


def summarise(m: pd.DataFrame, by: str, min_parcels: int) -> pd.DataFrame:
    earned = m[m["status"] == EARNING_STATUS]
    key = GROUPS[by]

    out = (earned.groupby(key, observed=True)
                 .agg(parcels=("parcel_id", "size"),
                      revenue=("delivery_fee", "sum"),
                      avg_fee=("delivery_fee", "mean"),
                      avg_kg=("weight_kg", "mean"),
                      riders=("rider_id", "nunique"))
                 .round(2))
    out = out[out["parcels"] >= min_parcels]
    return out.sort_values("month" if by == "month" else "revenue",
                           ascending=(by == "month"))


def failure_rates(m: pd.DataFrame) -> pd.DataFrame:
    """Share of each status per zone type. The finding lives here."""
    t = pd.crosstab(m["zone_type"], m["status"], normalize="index") * 100
    return t.round(2)


# ------------------------------------------------------------------ output
def exclusions(m: pd.DataFrame, stats: dict) -> str:
    kept = int((m["status"] == EARNING_STATUS).sum())
    not_earning = len(m) - kept
    lines = [
        "EXCLUSIONS AND CAVEATS",
        "-" * 46,
        f"  raw delivery rows         : {stats['raw_rows']:>7,}",
        f"  exact duplicates removed  : {stats['exact_duplicates']:>7,}",
        f"  not delivered (excluded)  : {not_earning:>7,}",
        f"  rows earning a fee        : {kept:>7,}",
        "",
        f"  duplicate rider_id rows   : {stats['duplicate_rider_ids']:>7,}  (dropped before the merge)",
        f"  no matching rider         : {stats['no_rider_match']:>7,}  (kept - still revenue)",
        f"  no matching zone          : {stats['no_zone_match']:>7,}  (kept - absent from zone report)",
        f"  unparseable delivery_fee  : {stats['unparseable_fee']:>7,}",
        "",
        f"  timestamps moved a day    : {stats['day_shifted']:>7,}  UTC -> Asia/Dhaka",
        f"  timestamps moved a month  : {stats['month_shifted']:>7,}",
    ]
    total = stats["exact_duplicates"] + not_earning + kept
    lines.append("")
    lines.append(f"  {stats['raw_rows']:,} = {stats['exact_duplicates']:,} + "
                 f"{not_earning:,} + {kept:,}   "
                 f"[{'balanced' if total == stats['raw_rows'] else 'DOES NOT BALANCE'}]")
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Monthly courier revenue report from three raw files.")
    p.add_argument("--deliveries", type=Path, default=Path("module-07/data/deliveries_raw.csv"))
    p.add_argument("--riders", type=Path, default=Path("module-07/data/riders_raw.csv"))
    p.add_argument("--zones", type=Path, default=Path("module-07/data/zones_raw.json"))
    p.add_argument("--group", choices=sorted(GROUPS), default="month",
                   help="what to group the report by")
    p.add_argument("--clock", choices=["dhaka", "utc"], default="dhaka",
                   help="which clock decides the month (utc reproduces the bug)")
    p.add_argument("--top", type=int, default=0, help="show only the top N rows (0 = all)")
    p.add_argument("--min-parcels", type=int, default=0,
                   help="drop groups with fewer parcels than this")
    p.add_argument("--out", type=Path, help="write the table here as well as printing it")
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
    print(f"  cash collected    : BDT {earned['cod_amount'].sum():,.2f}  "
          f"<- the customer's money, not ours")

    print("\n" + "-" * 46)
    print("STATUS MIX BY ZONE TYPE (% of parcels)\n")
    print(failure_rates(m).to_string())

    print("\n" + exclusions(m, stats))

    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        if a.format == "parquet":
            table.to_parquet(a.out)
        else:
            table.to_csv(a.out)
        LOG.info("wrote %s (%d rows)", a.out, len(table))

    return 0


if __name__ == "__main__":
    sys.exit(main())
