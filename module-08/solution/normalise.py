"""Two sources, one schema.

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
    if df.empty:
        return pd.DataFrame(columns=SCHEMA)
    out = pd.DataFrame({
        "event_id": df["id"],
        "source": "usgs",
        "occurred_at_utc": df["time_utc"],
        "place": df["place"],
        "latitude": df["latitude"],
        "longitude": df["longitude"],
        "magnitude": df["magnitude"],
        "mag_scale": df["mag_type"].fillna("unknown"),
        "depth_km": df["depth_km"],
        "severity": None,              # the API does not editorialise
        "districts": None,             # nor does it know about districts
        "felt_reports": df["felt_reports"],
        "source_url": df["url"],
        "source_ids": df["id"],
    })
    return out[SCHEMA]


def from_bulletin(rows: list[dict], parse_when, parse_magnitude,
                  parse_depth) -> pd.DataFrame:
    """The scraped half -> the same schema.

    The parsers are passed in rather than imported, so this module
    never has to know that the other source is HTML.
    """
    if not rows:
        return pd.DataFrame(columns=SCHEMA)

    recs = []
    for r in rows:
        recs.append({
            "event_id": r["bulletin_id"],
            "source": "bulletin",
            "occurred_at_utc": parse_when(r["when_text"]),
            "place": " ".join((r["place"] or "").split()),
            "latitude": None,          # the bulletin gives no coordinates
            "longitude": None,
            "magnitude": parse_magnitude(r["magnitude_text"]),
            "mag_scale": "reported",   # it never says which scale
            "depth_km": parse_depth(r["depth_text"]),
            "severity": r["level"] or None,
            "districts": r["districts"] or None,
            "felt_reports": None,      # 'Yes'/'No', not a count - see below
            "source_url": r["source_url"],
            "source_ids": r["bulletin_id"],
        })

    out = pd.DataFrame(recs)
    out["occurred_at_utc"] = pd.to_datetime(out["occurred_at_utc"], utc=True)
    return out[SCHEMA]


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
    f = frame.sort_values("occurred_at_utc").reset_index(drop=True)
    window = timedelta(minutes=minutes)
    pairs = []

    for i in range(len(f)):
        a = f.loc[i]
        for j in range(i + 1, len(f)):
            b = f.loc[j]
            gap = b["occurred_at_utc"] - a["occurred_at_utc"]
            if gap > window:
                break
            if b["source"] == a["source"]:
                continue
            if pd.isna(a["magnitude"]) or pd.isna(b["magnitude"]):
                continue
            dmag = abs(a["magnitude"] - b["magnitude"])
            if dmag <= mag_tol:
                pairs.append({
                    "left_id": a["event_id"], "left_source": a["source"],
                    "right_id": b["event_id"], "right_source": b["source"],
                    "minutes_apart": round(gap.total_seconds() / 60, 1),
                    "magnitude_delta": round(dmag, 2),
                    "left_place": a["place"], "right_place": b["place"],
                    # a weak score, and labelled as weak
                    "confidence": round(
                        (1 - gap.total_seconds() / (minutes * 60)) * 0.5
                        + (1 - dmag / mag_tol) * 0.5, 2),
                })
    return pd.DataFrame(pairs)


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
    usable = [f for f in frames if not f.empty]
    if not usable:
        return (pd.DataFrame(columns=SCHEMA), pd.DataFrame(),
                {"input_rows": 0, "output_rows": 0, "candidates": 0})

    all_rows = pd.concat(usable, ignore_index=True)
    all_rows = all_rows.sort_values("occurred_at_utc").reset_index(drop=True)
    stats = {"input_rows": len(all_rows),
             "by_source_in": all_rows["source"].value_counts().to_dict()}

    queue = find_duplicate_candidates(all_rows, minutes, mag_tol)
    stats["candidates"] = len(queue)

    if not auto_merge:
        flagged = set(queue["left_id"]) | set(queue["right_id"]) if len(queue) else set()
        all_rows["review_needed"] = all_rows["event_id"].isin(flagged)
        stats["output_rows"] = len(all_rows)
        stats["flagged_rows"] = int(all_rows["review_needed"].sum())
        stats["merged_pairs"] = 0
        return all_rows[SCHEMA + ["review_needed"]], queue, stats

    used, out_rows, merged = set(), [], 0
    pair_map = {}
    for _, p in queue.iterrows():
        pair_map.setdefault(p["left_id"], p["right_id"])

    idx = {r["event_id"]: i for i, r in all_rows.iterrows()}
    for i, a in all_rows.iterrows():
        if i in used:
            continue
        partner_id = pair_map.get(a["event_id"])
        j = idx.get(partner_id) if partner_id else None
        if j is not None and j not in used and j != i:
            out_rows.append(_merge_pair(a, all_rows.loc[j]))
            used.add(j); merged += 1
        else:
            out_rows.append(a)
        used.add(i)

    out = pd.DataFrame(out_rows).reset_index(drop=True)
    out["review_needed"] = False
    stats["merged_pairs"] = merged
    stats["output_rows"] = len(out)
    stats["by_source_out"] = out["source"].value_counts().to_dict()
    return out[SCHEMA + ["review_needed"]], queue, stats
