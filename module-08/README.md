# Module 8 — Ingestion from External Sources

**Class 1** · REST API Ingestion · HTTP methods, status codes, headers,
auth · requests, pagination, rate limiting, retries · JSON → DataFrame
→ date-partitioned Parquet

> Written materials are in English, as the batch asked. Classes are
> still taught in Bangla.

---

## The shift

For seven modules the data was already on your disk. Somebody had
already decided what a row was.

Tonight the data belongs to someone else, lives on their server, and
they will hand it to you five hundred rows at a time — if you ask
politely, and if you handle the times they say no.

That is ingestion, and it is where most real pipelines actually break.

---

## The API

[USGS Earthquake Catalog](https://earthquake.usgs.gov/fdsnws/event/1/)
— real, public, no key, no signup.

```
https://earthquake.usgs.gov/fdsnws/event/1/query
    ?format=geojson
    &starttime=2026-11-01
    &endtime=2026-11-08
    &minmagnitude=4.5
    &limit=500
    &offset=1
    &orderby=time-asc
```

Paste that in a browser first. Look at it before you write a line of
code against it — that is the habit, not the shortcut.

### What a feature looks like

```json
{
  "id": "us7000abcd",
  "properties": {
    "mag": 5.1, "place": "180 km SW of Vanuatu",
    "time": 1762000000000, "magType": "mb",
    "felt": null, "tsunami": 0, "sig": 400,
    "status": "reviewed", "type": "earthquake", "url": "..."
  },
  "geometry": { "type": "Point", "coordinates": [168.1, -16.4, 42.0] }
}
```

**Two traps, both silent:**

| | |
|---|---|
| `coordinates` | `[longitude, latitude, depth]` — **longitude first**. Every map in your life says lat, lon. Swap them and your earthquakes appear in the sea, and nothing errors. |
| `time` | epoch **milliseconds**, UTC. Not seconds. Read it as seconds and 2026 lands in 1970. |

---

## Setup

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
git pull
source .venv/bin/activate
pip install -r module-08/requirements.txt
```

Make room in your own repo:

```bash
cd ~/de-bootcamp/data-engineering-journey
mkdir -p week-08
cp -r ~/de-bootcamp/ostad-de-bootcamp/module-08/starter/* week-08/
```

---

## The nine TODOs

| | File | What |
|---|---|---|
| 1 | `usgs.py` | A real `User-Agent` with a contact address |
| 2 | `usgs.py` | Which status codes are worth retrying |
| 3 | `usgs.py` | Exponential backoff, with jitter, honouring `Retry-After` |
| 4 | `usgs.py` | The request loop — timeouts, 204, 400, non-JSON 200s |
| 5 | `usgs.py` | The `/count` endpoint, so you know before you pull |
| 6 | `usgs.py` | Pagination — and `offset` is **1-based** |
| 7 | `transform.py` | Flatten features, avoiding both traps above |
| 8 | `transform.py` | Clean, and count what you dropped |
| 9 | `transform.py` | Write one Parquet file per UTC day |

`ingest.py` is already written. You do not edit it — it is the harness
that calls your functions. When your TODOs work, it runs.

### Check yourself with the tests

```bash
python -m pytest week-08/tests -q
```

Twelve tests, all failing right now, all offline. Make them green one
at a time. They run in half a second because `transform.py` has no
`import requests` in it — and keeping it that way is the actual lesson
of this file.

---

## Running it

```bash
# see what you would pull, without writing anything
python week-08/ingest.py --start 2026-11-01 --end 2026-11-08 --dry-run

# the real thing
python week-08/ingest.py --start 2026-11-01 --end 2026-11-08 \
       --min-magnitude 4.5 --dest week-08/output/events

# watch every request and every retry
python week-08/ingest.py --start 2026-11-01 --end 2026-11-08 --log-level DEBUG
```

What you should end up with:

```
week-08/output/events/
  year=2026/month=11/day=01/events.parquet
  year=2026/month=11/day=02/events.parquet
  ...
```

And a summary that reconciles what the API said against what you kept:

```
  <n> expected vs <n> received  [balanced]
```

The actual number depends on your dates and magnitude filter, and it
moves as USGS revises events — so do not chase a figure somebody else
got. The two sides matching is the thing.

**That line is the deliverable.** Files on disk prove nothing; a count
that matches the source proves you did not drop a page.

---

## When the network is against you

Two safety nets, because a lab that needs the internet is a lab that
fails in a power cut.

### `--offline`

```bash
python week-08/ingest.py --start 2026-11-01 --end 2026-11-08 --offline
```

Replays saved responses from `module-08/data/cached_pages/`. Everything
downstream of the HTTP works exactly the same.

> These fixtures are **synthetic**. The schema is real — field names,
> types, epoch-millisecond timestamps, `[lon, lat, depth]` order — but
> the events were generated, not recorded. They are here so the lab
> runs with no network, not as a substitute for real data. They contain
> 183 features across 4 pages, including one deliberate duplicate and
> seven events with no magnitude.

### The flaky server

```bash
python week-08/flaky_server.py        # in a second terminal
```

USGS is well run. It will not hand you a 429 because you asked, and it
will not fall over on cue — which makes it a bad place to *learn* what
to do when an API misbehaves. This one misbehaves on request:

```
/ok                 always fine
/flaky?fail=3       503 three times, then 200
/ratelimited?fail=2 429 twice with Retry-After: 2, then 200
/slow?seconds=5     sleeps, so you can watch a timeout fire
/garbage            200 with a body that is not JSON
/teapot             418 — not retryable, should fail immediately
```

Point your `get()` at `http://127.0.0.1:8099` and prove your retry
logic works. Standard library only, no install.

---

## Three things worth remembering

**A `User-Agent` is not paperwork.** It is how the people running a
free service tell a polite client from a bot. `python-requests/2.x` is
how you get throttled first when the service is busy.

**Retrying a 400 is worse than not retrying at all.** 4xx means you
asked wrong. Hammering someone's server five times over your own bug is
how a free API stops being free.

**Jitter is not a detail.** Without it, every client that got a 429 at
the same moment comes back at the same moment, and you have rebuilt the
stampede you were trying to avoid.


---

# Class 2 — Web Scraping & PROJECT 2

HTML structure, BeautifulSoup, selectors · politeness and legality ·
when scraping is the wrong answer

## The practice site

```bash
python -m http.server 8000 --directory module-08/site
```

A small static site built for this class. **Not a real organisation,
generated data.** It is local on purpose:

- it cannot be redesigned at 8pm and break the lab
- there is no ToS to breach while we are teaching politeness
- fifty people hitting it at once is fine — it is your own laptop
- every number is reproducible, so your answer and mine match exactly

It is also deliberately messy: three date formats, magnitudes buried in
spans, padded cells, empty cells, pagination, and a `robots.txt` that
disallows `/internal/`. Whether your crawler respects that is part of
what PROJECT 2 marks.

## Two sources, one schema

`solution/normalise.py` maps both the API and the scraped bulletin onto
fourteen common columns, with a `source` column on every row.

Six events appear in both sources. They share **no key** — the API has
coordinates, the bulletin does not. The matcher guesses from time and
magnitude, and scores:

```
precision 5/9 = 56%        recall 5/6 = 83%
```

The highest-confidence pair in the queue is a false positive. No
tuning fixes this, because the information needed to decide is not in
the data.

So `combine()` **merges nothing by default**. It unions, flags, and
writes a review file for a human. That is the lesson.

```bash
python solution/ingest_all.py --offline --dest module-08/output/combined
python solution/ingest_all.py --offline --auto-merge    # to measure how wrong it is
```

## The project

`assignments/project-2.md`
