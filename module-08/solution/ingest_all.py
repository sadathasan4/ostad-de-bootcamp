#!/usr/bin/env python3
"""PROJECT 2 — one API, one scraped site, one schema, partitioned output.

    python solution/ingest_all.py --offline --dest module-08/output/combined
    python solution/ingest_all.py --site http://127.0.0.1:8000 --start 2026-11-01 --end 2026-11-08
    python solution/ingest_all.py --offline --auto-merge     # to measure how wrong it is

Writes:
    <dest>/year=.../month=.../day=.../events.parquet   the union
    <dest>/_review/duplicate_candidates.csv            the human queue
    <dest>/_review/run.log                             everything that happened
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from transform import clean, features_to_frame, write_partitioned   # noqa: E402
import normalise                                                     # noqa: E402
import scrape                                                        # noqa: E402
import usgs                                                          # noqa: E402

LOG = logging.getLogger("ingest_all")
CACHE = HERE.parent / "data" / "cached_pages"
SITE_DIR = HERE.parent / "site"


def setup_logging(level: str, logfile: Path | None):
    """Full logging means a file you can read tomorrow, not just a terminal
    you already closed."""
    fmt = "%(asctime)s %(levelname)-7s %(name)-11s %(message)s"
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if logfile:
        logfile.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(logfile, encoding="utf-8"))
    logging.basicConfig(level=getattr(logging, level), format=fmt,
                        datefmt="%H:%M:%S", handlers=handlers, force=True)


def pull_api(a, session) -> pd.DataFrame:
    if a.offline:
        feats = []
        for f in sorted(CACHE.glob("page_*.json")):
            feats += json.loads(f.read_text(encoding="utf-8"))["features"]
        LOG.info("api: %d features from cache", len(feats))
    else:
        feats = []
        for page in usgs.fetch_pages(session, page_size=a.page_size,
                                     pause=a.pause, starttime=a.start,
                                     endtime=a.end, minmagnitude=a.min_magnitude):
            feats += page
        LOG.info("api: %d features from USGS", len(feats))

    df, st = clean(features_to_frame(feats))
    LOG.info("api: %d kept, %d duplicates dropped", st["kept"], st["duplicates"])
    return normalise.from_usgs(df)


def pull_site(a, session) -> pd.DataFrame:
    rows = []
    if a.offline:
        if not SITE_DIR.exists():
            raise SystemExit(f"no local site at {SITE_DIR} - run site_src/_build_site.py")
        for page in scrape.crawl_local(SITE_DIR):
            rows += page
        LOG.info("site: %d rows read from disk", len(rows))
    else:
        for page in scrape.crawl(session, base=a.site, pause=a.crawl_delay):
            rows += page
        LOG.info("site: %d rows scraped from %s", len(rows), a.site)

    return normalise.from_bulletin(rows, scrape.parse_when,
                                   scrape.parse_magnitude, scrape.parse_depth)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--start", default="2026-11-01")
    p.add_argument("--end", default="2026-11-08")
    p.add_argument("--min-magnitude", type=float, default=4.5)
    p.add_argument("--page-size", type=int, default=500)
    p.add_argument("--site", default=scrape.BASE)
    p.add_argument("--crawl-delay", type=float, default=None,
                   help="override the site's own Crawl-delay (don't)")
    p.add_argument("--pause", type=float, default=0.2)
    p.add_argument("--dest", type=Path, default=Path("module-08/output/combined"))
    p.add_argument("--offline", action="store_true",
                   help="cached API pages + the site read off disk")
    p.add_argument("--auto-merge", action="store_true",
                   help="fold the candidate duplicates together. Measure it; don't trust it.")
    p.add_argument("--window-minutes", type=float, default=10.0)
    p.add_argument("--mag-tolerance", type=float, default=0.5)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--log-level", default="INFO",
                   choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    a = p.parse_args(argv)

    review = a.dest / "_review"
    setup_logging(a.log_level, None if a.dry_run else review / "run.log")

    t0 = time.time()
    LOG.info("run started  offline=%s  auto_merge=%s", a.offline, a.auto_merge)

    session = requests.Session()
    api = pull_api(a, session)
    site = pull_site(a, session)

    rows, queue, st = normalise.combine(
        [api, site], minutes=a.window_minutes,
        mag_tol=a.mag_tolerance, auto_merge=a.auto_merge)

    rows = rows.copy()
    rows["ingested_at_utc"] = datetime.now(timezone.utc)

    paths = []
    if a.dry_run:
        LOG.info("--dry-run: writing nothing")
    else:
        to_write = rows.rename(columns={"occurred_at_utc": "time_utc"})
        paths = write_partitioned(to_write, a.dest)
        review.mkdir(parents=True, exist_ok=True)
        queue.to_csv(review / "duplicate_candidates.csv", index=False)
        LOG.info("wrote %d parquet files and %d review rows", len(paths), len(queue))

    print("\n" + "=" * 62)
    print("COMBINED INGESTION SUMMARY")
    print("=" * 62)
    print(f"  api rows            : {len(api):,}")
    print(f"  scraped rows        : {len(site):,}")
    print(f"  union               : {st['input_rows']:,}")
    print(f"  duplicate candidates: {st['candidates']:,}   <- for a human to read")
    if a.auto_merge:
        print(f"  auto-merged pairs   : {st['merged_pairs']:,}")
    else:
        print(f"  rows flagged        : {st.get('flagged_rows', 0):,}")
        print(f"  rows merged         : 0   (by design - see normalise.py)")
    print(f"  rows written        : {st['output_rows']:,}")
    print(f"  parquet files       : {len(paths)}")
    print(f"  elapsed             : {time.time() - t0:.1f}s")
    print(f"\n  {len(api):,} + {len(site):,} = {st['input_rows']:,}  "
          f"[{'balanced' if len(api) + len(site) == st['input_rows'] else 'DOES NOT BALANCE'}]")
    if not a.dry_run:
        print(f"\n  review queue : {review / 'duplicate_candidates.csv'}")
        print(f"  full log     : {review / 'run.log'}")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
