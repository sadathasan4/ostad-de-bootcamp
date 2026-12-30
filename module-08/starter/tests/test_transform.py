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


# ============================================================
#  Class 2 — scraping and normalising
# ============================================================
from datetime import datetime, timezone                              # noqa: E402
import scrape                                                        # noqa: E402
import normalise                                                     # noqa: E402


# ----------------------------------------------------------- date formats
@pytest.mark.parametrize("text,expect_hour_utc", [
    ("03 November 2026, 14:25", 8),      # BST 14:25 -> UTC 08:25
    ("2026-11-03 14:25", 8),
    ("03/11/2026 02:25 PM", 8),
    ("  03 November 2026, 14:25  ", 8),  # padded, same answer
])
def test_three_date_formats_all_land_on_the_same_utc_hour(text, expect_hour_utc):
    got = scrape.parse_when(text)
    assert got is not None, f"failed to parse {text!r}"
    assert got.tzinfo is not None
    assert got.hour == expect_hour_utc


def test_unparseable_date_returns_none_not_a_crash():
    assert scrape.parse_when("last Tuesday-ish") is None


def test_magnitude_is_pulled_out_of_the_text():
    assert scrape.parse_magnitude("M 5.4") == 5.4
    assert scrape.parse_magnitude("5.4") == 5.4
    assert scrape.parse_magnitude("") is None


def test_depth_strips_the_unit():
    assert scrape.parse_depth("42.0 km") == 42.0


# --------------------------------------------------------------- selectors
SAMPLE = """
<table id="events"><tbody>
  <tr class="event" data-bulletin-id="BGS-1">
    <td class="bid">BGS-1</td><td class="when">2026-11-03 14:25</td>
    <td class="loc">  Sylhet basin  </td>
    <td class="magnitude"><span class="mag">M 5.4</span></td>
    <td class="level lvl-Strong">Strong</td><td class="depth">42.0 km</td>
    <td class="districts">Sylhet, Dhaka</td><td class="felt"></td>
  </tr>
</tbody></table>
<p class="pager"><a href="page-2.html">Next &raquo;</a></p>
"""


def test_whitespace_is_stripped_from_cells():
    row = scrape.parse_rows(SAMPLE, "http://x/page-1.html")[0]
    assert row["place"] == "Sylhet basin"


def test_empty_cell_becomes_none_not_empty_string():
    row = scrape.parse_rows(SAMPLE, "http://x/page-1.html")[0]
    assert row["felt"] is None


def test_next_page_is_followed_when_it_is_a_link():
    assert scrape.next_page_url(SAMPLE, "http://x/page-1.html").endswith("page-2.html")


def test_no_next_link_means_stop():
    last = SAMPLE.replace('<a href="page-2.html">Next &raquo;</a>', "Next &raquo;")
    assert scrape.next_page_url(last, "http://x/page-4.html") is None


# -------------------------------------------------------------- normalise
def _bulletin_frame(**over):
    row = {"bulletin_id": "BGS-1", "when_text": "2026-11-03 14:25",
           "place": " Sylhet ", "magnitude_text": "M 5.4", "level": "Strong",
           "depth_text": "42 km", "districts": "Sylhet", "felt": None,
           "source_url": "http://x"}
    row.update(over)
    return normalise.from_bulletin([row], scrape.parse_when,
                                   scrape.parse_magnitude, scrape.parse_depth)


def test_both_sources_produce_the_same_columns():
    b = _bulletin_frame()
    u = normalise.from_usgs(features_to_frame([feature()]))
    assert list(b.columns) == normalise.SCHEMA
    assert list(u.columns) == normalise.SCHEMA


def test_combine_merges_nothing_by_default():
    """The whole point of Class 2: a union is honest, a silent merge is not."""
    b = _bulletin_frame()
    u = normalise.from_usgs(features_to_frame([feature(time_ms=1762180000000)]))
    rows, queue, stats = normalise.combine([u, b])
    assert stats["merged_pairs"] == 0
    assert stats["output_rows"] == len(u) + len(b)


def test_every_row_can_be_traced_back_to_its_source():
    b = _bulletin_frame()
    u = normalise.from_usgs(features_to_frame([feature()]))
    rows, _, _ = normalise.combine([u, b])
    assert set(rows["source"]) <= {"usgs", "bulletin"}
    assert rows["source"].notna().all()


def test_candidates_need_BOTH_time_and_magnitude_to_agree():
    when = "2026-11-03 14:25"
    u = normalise.from_usgs(features_to_frame(
        [feature(time_ms=int(datetime(2026, 11, 3, 8, 26,
                                      tzinfo=timezone.utc).timestamp() * 1000),
                 mag=5.4)]))
    close = _bulletin_frame(when_text=when, magnitude_text="M 5.5")
    far_mag = _bulletin_frame(when_text=when, magnitude_text="M 9.9")

    assert len(normalise.combine([u, close])[1]) == 1       # time + mag agree
    assert len(normalise.combine([u, far_mag])[1]) == 0     # mag disagrees


def test_a_source_is_never_folded_into_itself():
    b1 = _bulletin_frame(bulletin_id="BGS-1")
    b2 = _bulletin_frame(bulletin_id="BGS-2")
    _, queue, _ = normalise.combine([b1, b2])
    assert len(queue) == 0
