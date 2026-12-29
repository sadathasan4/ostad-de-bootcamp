#!/usr/bin/env python3
"""Pull earthquakes from USGS and store them as date-partitioned Parquet.

This file is COMPLETE. You do not edit it. It is the harness that calls
the functions you are writing in usgs.py and transform.py -- so the
moment your TODOs work, this runs.

    python solution/ingest.py --start 2026-11-01 --end 2026-11-08 --min-magnitude 4.5
    python solution/ingest.py --start 2026-11-01 --end 2026-11-08 --offline
    python solution/ingest.py --start 2026-11-01 --end 2026-11-08 --dry-run

--offline replays saved responses from module-08/data/, so the lab
works with no network at all.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from transform import clean, features_to_frame, write_partitioned   # noqa: E402
import usgs                                                          # noqa: E402

LOG = logging.getLogger("ingest")
CACHE = HERE.parent / "data" / "cached_pages"
if not CACHE.exists():
    CACHE = HERE.parent.parent / "module-08" / "data" / "cached_pages"


def offline_pages(page_size: int):
    """Replay the saved pages instead of calling the API."""
    files = sorted(CACHE.glob("page_*.json"))
    if not files:
        raise SystemExit(f"no cached pages in {CACHE} - run without --offline")
    for f in files:
        body = json.loads(f.read_text(encoding="utf-8"))
        feats = body.get("features", [])
        LOG.info("page %s: %d features (cached)", f.stem.split("_")[-1], len(feats))
        yield feats


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--start", required=True, help="UTC date, YYYY-MM-DD")
    p.add_argument("--end", required=True, help="UTC date, YYYY-MM-DD (exclusive-ish)")
    p.add_argument("--min-magnitude", type=float, default=4.5)
    p.add_argument("--page-size", type=int, default=500,
                   help="records per request (USGS allows up to 20000)")
    p.add_argument("--dest", type=Path, default=Path("module-08/output/events"))
    p.add_argument("--pause", type=float, default=0.2,
                   help="seconds between pages - be polite")
    p.add_argument("--offline", action="store_true",
                   help="replay saved responses, no network")
    p.add_argument("--dry-run", action="store_true",
                   help="fetch and clean, write nothing")
    p.add_argument("--log-level", default="INFO",
                   choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    a = p.parse_args(argv)

    logging.basicConfig(level=getattr(logging, a.log_level),
                        format="%(asctime)s %(levelname)-7s %(name)-9s %(message)s",
                        datefmt="%H:%M:%S")

    t0 = time.time()
    query = {"starttime": a.start, "endtime": a.end,
             "minmagnitude": a.min_magnitude}

    expected = None
    if a.offline:
        pages = offline_pages(a.page_size)
    else:
        session = requests.Session()
        try:
            expected = usgs.count(session, **query)
        except usgs.ApiError as e:
            LOG.error("could not reach the API: %s", e)
            LOG.error("try again, or run with --offline to use saved responses")
            return 1

        LOG.info("the API says %d events match this query", expected)
        if expected == 0:
            LOG.warning("nothing to do - widen the dates or lower --min-magnitude")
            return 0
        if expected >= usgs.HARD_CAP:
            LOG.error("%d events is at or over the %d cap; USGS will refuse. "
                      "Split the date range.", expected, usgs.HARD_CAP)
            return 2

        pages = usgs.fetch_pages(session, page_size=a.page_size,
                                 pause=a.pause, **query)

    frames, n_pages = [], 0
    for feats in pages:
        frames.append(features_to_frame(feats))
        n_pages += 1

    raw = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    df, stats = clean(raw)

    paths = []
    if a.dry_run:
        LOG.info("--dry-run: not writing")
    else:
        paths = write_partitioned(df, a.dest)

    print("\n" + "=" * 58)
    print("INGESTION SUMMARY")
    print("=" * 58)
    print(f"  window            : {a.start} .. {a.end}  (UTC)")
    print(f"  min magnitude     : {a.min_magnitude}")
    print(f"  pages fetched     : {n_pages}")
    if expected is not None:
        print(f"  API said          : {expected:,} events")
    print(f"  rows received     : {stats['received']:,}")
    print(f"  dropped, no id    : {stats['no_id']:,}")
    print(f"  dropped, duplicate: {stats['duplicates']:,}")
    print(f"  kept              : {stats['kept']:,}")
    print(f"  (no magnitude     : {stats['no_magnitude']:,}  kept anyway)")
    print(f"  parquet files     : {len(paths)}")
    print(f"  elapsed           : {time.time() - t0:.1f}s")

    if expected is not None:
        delta = stats["received"] - expected
        verdict = "balanced" if delta == 0 else f"OFF BY {delta:+,}"
        print(f"\n  {expected:,} expected vs {stats['received']:,} received  [{verdict}]")
        if delta:
            print("  A mismatch here almost always means the offset is wrong,")
            print("  or events were revised while you were paging.")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
