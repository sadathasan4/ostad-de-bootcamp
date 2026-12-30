"""Two sources, one schema. TODO 15-18 live here.

Two sources, one schema.

This is the file PROJECT 2 is really about. Pulling data is the easy
part; deciding what it MEANS when two sources describe the same event
differently is the job.

No HTTP, no HTML, no parsing. Dicts in, DataFrame out -- so it tests
offline in milliseconds.
"""
from __future__ import annotations

import logging
from datetime import timedelta

import pandas as pd

LOG = logging.getLogger("normalise")

# The common schema. Every source must produce exactly this, or the
# union is not a union -- it is two tables in a trench coat.
SCHEMA = [
    "event_id",         # our key, not theirs
    "source",           # which source this row came from
    "occurred_at_utc",  # always UTC, always tz-aware
    "place",
    "latitude",
    "longitude",
    "magnitude",
    "mag_scale",        # how it was measured, or 'reported' if unstated
    "depth_km",
    "severity",         # a text level, where a source gives one
    "districts",        # bulletin-only; null from the API
    "felt_reports",
    "source_url",
    "source_ids",       # every id this row was known by, comma-joined
]

# Where the two sources disagree on a number, this decides.
#   The API is an instrument reading. The bulletin is a human summary
#   written from it, often rounded and sometimes early. So the API wins
#   on measurements -- and the bulletin wins on the things only a human
#   records, like which districts felt it.
NUMERIC_PRECEDENCE = ["usgs", "bulletin"]


def from_usgs(df: pd.DataFrame) -> pd.DataFrame:
    """The API half -> common schema."""
    raise NotImplementedError("TODO 15: map the API frame onto SCHEMA")


def from_bulletin(rows: list[dict], parse_when, parse_magnitude,
                  parse_depth) -> pd.DataFrame:
    """The scraped half -> the same schema.

    The parsers are passed in rather than imported, so this module
    never has to know that the other source is HTML.
    """
    raise NotImplementedError("TODO 16: map the scraped rows onto SCHEMA")


def _merge_pair(a: pd.Series, b: pd.Series) -> pd.Series:
    """Combine two rows you have DECIDED are the same event.

    Numeric fields follow NUMERIC_PRECEDENCE. Everything else is
    coalesced -- first non-null wins -- so a field only one source has
    survives instead of being overwritten with a null.

    Note what this function does not do: decide. That is the caller's
    problem, and it is the hard part.
    """
    rows = {a["source"]: a, b["source"]: b}
    winner = next((rows[s] for s in NUMERIC_PRECEDENCE if s in rows), a)
    loser = next((r for s, r in rows.items() if r is not winner), b)

    merged = winner.copy()
    for col in SCHEMA:
        if col in ("source", "source_ids", "event_id", "match_confidence"):
            continue
        if pd.isna(merged.get(col)) or merged.get(col) is None:
            merged[col] = loser.get(col)

    merged["source"] = "+".join(sorted(rows))
    ids = [str(r["source_ids"]) for r in (a, b)]
    merged["source_ids"] = ",".join(sorted(set(",".join(ids).split(","))))
    merged["event_id"] = winner["event_id"]
    return merged


def find_duplicate_candidates(frame: pd.DataFrame, minutes: float = 10.0,
                              mag_tol: float = 0.5) -> pd.DataFrame:
    """Flag rows that MIGHT be the same event seen by both sources.

    Two rows are candidates when they occurred within `minutes` of each
    other and their magnitudes agree within `mag_tol`.

    Read this next part before you trust the output.

    These two sources share no key. The API gives coordinates; the
    bulletin does not. So there is no field that identifies the same
    physical event in both, and this function is guessing from time and
    magnitude alone.

    On the fixture data shipped with this module, that guess scores:

        6 real overlaps exist
        5 found          (one missed: the bulletin printed M6.3 for an
                          event the API measured at M4.8 -- a human
                          typed it wrong, and no tolerance that keeps
                          the false positives out will catch it)
        4 false positives (unrelated quakes, minutes apart, similar
                          magnitude, on opposite sides of the planet)

        precision 5/9 = 56%      recall 5/6 = 83%

    Tightening the window loses true matches. Widening it gains false
    ones. There is no setting that fixes this, because the information
    needed to decide is not present in the data.

    So this returns a REVIEW QUEUE, not an answer. A human looks at
    nine rows. That is a reasonable amount of work and an honest
    pipeline. Silently merging them is neither.
    """
    raise NotImplementedError("TODO 17: build the review queue")


def combine(frames: list[pd.DataFrame], minutes: float = 10.0,
            mag_tol: float = 0.5, auto_merge: bool = False
            ) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Union the sources. Returns (rows, review_queue, stats).

    By default this MERGES NOTHING. It stacks both sources, keeps the
    `source` column so every row can be traced home, and hands you a
    separate list of pairs a human should look at.

    `auto_merge=True` folds the candidates together anyway. It exists
    so you can measure how wrong it is, not because you should use it.
    """
    raise NotImplementedError("TODO 18: union, flag, merge nothing")


