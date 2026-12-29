# Module 8 — Assignment (Class 1)

**REST API Ingestion** · due before Class 2

> Written materials are in English, as the batch asked.

---

## The job

Finish the nine TODOs so `ingest.py` runs end to end against the live
USGS API, then extend it. Everything is in `week-08/` in your own repo.

| Level | What | Time | For whom |
|---|---|---|---|
| 1 | TODOs 7–9 — the transform, tests green, no network | 30 min | everyone |
| 2 | TODOs 1–6 — the HTTP, retries, pagination | 40 min | everyone |
| 3 | Backfill, and one failure you cause on purpose | 25 min | if you are ahead |

**Finishing Level 2 counts as the assignment done.**

---

## Level 1 — the transform (30 min)

Do this first, before you touch the network. Build inward from data you
can already see.

```bash
python -m pytest week-08/tests -q
```

Twelve failures. Make them green. All offline, all in half a second.

Then prove the whole downstream path works without the internet:

```bash
python week-08/ingest.py --start 2026-11-01 --end 2026-11-08 --offline \
       --dest week-08/output/events
```

With the cached fixtures you should get **183 received, 1 duplicate
dropped, 182 kept, 7 parquet files, 7 events with no magnitude**. Those
numbers are fixed — the fixtures do not change. If yours differ, your
TODO 8 is doing something it should not.

---

## Level 2 — the HTTP (40 min)

TODOs 1–6. Then:

```bash
# prove your retry logic, against a server that misbehaves on request
python week-08/flaky_server.py            # second terminal
```

Write a short script that points `usgs.BASE` at
`http://127.0.0.1:8099` and hits `/flaky?fail=3`, `/ratelimited?fail=2`
and `/teapot`. Save its output to `week-08/output/retry_proof.txt`.

Your output must show three things:

1. the 503 waits getting **longer** each time (backoff)
2. the 429 waits being **exactly** what `Retry-After` asked for
3. the 418 failing **immediately**, with no retry at all

Then go live:

```bash
python week-08/ingest.py --start 2026-11-01 --end 2026-11-08 \
       --min-magnitude 4.5 --dest week-08/output/events
```

The summary must end `[balanced]`. If it does not, your offset is
wrong — start at 1, not 0.

---

## Level 3 — stretch (25 min)

**Backfill.** Add a `--backfill-days N` flag that walks back N days
from `--end`, one day per request, writing each day's partition as it
goes. Make it resumable: if a day's Parquet file already exists, skip
it unless `--force` is given.

> This is the shape of almost every real ingestion job. The interesting
> part is not the loop, it is what happens when it dies on day 14 of 30.

**Then break it on purpose.** Run your backfill, kill it with Ctrl-C
partway through, and run it again. It must pick up where it stopped and
not duplicate anything. Write down what you had to change to make that
true.

---

## What to submit

```
week-08/
  usgs.py  transform.py  ingest.py  flaky_server.py
  tests/
  README.md
  output/
    retry_proof.txt
    events/year=2026/month=11/day=01/events.parquet   (and the rest)
```

`README.md` must contain:

1. The exact commands to run it.
2. **Your reconciliation line**, pasted — the `expected vs received` one.
3. Which status codes you chose to retry, **and why you left the others
   out**. One sentence each. This is the question I will actually ask
   in review.
4. The two traps in the GeoJSON, in your own words, and how you would
   have caught each one if you had not been told. Be honest — "I would
   not have" is an acceptable answer and a better one than inventing a
   check you would not have written.

---

## How it is marked

| | |
|---|---|
| Tests green, runs from a clean clone | 20% |
| Reconciliation balances against the live API | 25% |
| Retry proof shows backoff, `Retry-After`, and no retry on 4xx | 25% |
| Partition tree correct and re-running is safe | 20% |
| Point 3 and 4 of the README | 10% |

---

## One rule

Set `--pause` to something civil and leave it there. USGS gives this
data away for free to the whole world. Fifty students hammering it with
no delay is how a public API gets an auth wall.

Be the kind of client you would want hitting your own server.
