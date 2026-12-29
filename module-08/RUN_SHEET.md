# Run sheet — Module 8 Class 1: REST API Ingestion

**Batch 1 · 29 December · Instructor copy**

---

## Before you share your screen

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
source .venv/bin/activate
pip install -r module-08/requirements.txt

# 1. prove the API is reachable from YOUR network, tonight
curl -s "https://earthquake.usgs.gov/fdsnws/event/1/count?format=geojson&starttime=2026-11-01&endtime=2026-11-08&minmagnitude=4.5"

# 2. prove the offline path works even if (1) failed
python module-08/solution/ingest.py --start 2026-11-01 --end 2026-11-08 \
       --offline --dest /tmp/demo

# 3. tests green
python -m pytest module-08/tests -q          # 12 passed
```

If step 1 returns a count, run the class live. If it does not, run the
whole class with `--offline` and say so plainly once — "the API is
having a bad night, so we are replaying saved responses; the code is
identical." Nobody minds. Silence while you debug is what loses a room.

---

## Act 1 — HTTP, in the browser (8 min)

Do not open an editor yet. Open a browser tab.

```
https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime=2026-11-01&endtime=2026-11-02&minmagnitude=5
```

> "This is the whole API. A URL. You just did a GET request, and your
> browser is the client."

Then open DevTools → Network, reload, and point at:

- the **method** (GET)
- the **status** (200)
- the **request headers** — especially `User-Agent`
- the **response headers** — `Content-Type`, and any `X-RateLimit-*`

**Status codes that matter**, and say it as three groups, not twenty numbers:

| | |
|---|---|
| **2xx** | it worked. 200 has a body, 204 means "valid question, no matches" — not an error. |
| **4xx** | *you* asked wrong. 400 bad params, 401 no auth, 403 not allowed, 404 wrong URL, **429 slow down**. |
| **5xx** | *they* broke. 500, 502, 503, 504. Not your fault, and worth trying again. |

> "Retrying a 4xx is asking the same wrong question louder. The only
> 4xx worth a retry is 429, because that one is a request to wait."

**Auth types** — one line each, no demo needed, USGS needs none:

- API key in a header (`X-API-Key: ...`) or a query param — the query param version leaks into logs
- Bearer token (`Authorization: Bearer ...`) — expires, needs refresh
- Basic (`Authorization: Basic base64(user:pass)`) — only ever over HTTPS
- OAuth2 — a dance to get a token, then the same as Bearer

> "A key in a query string ends up in server logs, browser history and
> your terminal scrollback. Headers only. And never in the repo —
> that is what `.env` was for in Module 6."

---

## Act 2 — pagination, and the off-by-one (10 min)

```bash
python module-08/solution/ingest.py --start 2026-11-01 --end 2026-11-08 \
       --min-magnitude 4.5 --log-level DEBUG --dry-run
```

Let the page log scroll. Then stop on this:

```python
offset = 1          # NOT 0
```

> "USGS counts from one. Start at zero and you duplicate one row per
> page, or skip one. At five hundred per page that is a fifth of a
> percent — invisible, and wrong in every number you publish."

**The `/count` call before the pull.** Explain why it is worth an extra
request:

- it warns you before the 20,000 cap bites
- it gives you a number to reconcile against at the end

> "Files on disk prove nothing. A count that matches the source proves
> you did not lose a page. That is the only line in the output I
> actually read."

---

## Act 3 — retries, on a server that misbehaves on cue (12 min)

This is the part USGS cannot teach, because it is too well run.

```bash
python module-08/solution/flaky_server.py       # second terminal
```

Then, with `usgs.BASE` pointed at `http://127.0.0.1:8099`, show these
four. **The numbers below are measured, not estimated:**

| What you run | What they see |
|---|---|
| `/ok` | 200 immediately |
| `/flaky?fail=3` | 503, 503, 503, then 200 — sleeping **1.6s → 2.7s → 4.9s** |
| `/ratelimited?fail=2` | 429, 429, then 200 — sleeping **2.0s → 2.0s** |
| `/teapot` | 418, fails immediately, **no retry** |

**Stop on rows two and three together.** That contrast is the lesson:

> "Look at the waits. On the 503 the gaps double — one and a bit, two
> and a bit, nearly five. That is my backoff guessing.
>
> On the 429 both waits are exactly two seconds. Because the server
> sent `Retry-After: 2` and my code stopped guessing and did what it
> was told. The server knows. I am guessing. When it tells me, I obey."

Then the jitter point:

> "The waits are 1.6 and 2.7, not 1 and 2. That extra bit is random on
> purpose. If fifty of you got a 429 at the same second and all waited
> exactly one second, you would all come back at the same second and
> knock the thing over again."

And row four:

> "418 is a 4xx. I asked wrong. Retrying means asking the same wrong
> question five times, and the only thing it achieves is annoying
> somebody who is giving me data for free."

---

## Act 4 — JSON → DataFrame → partitioned Parquet (15 min)

Open `transform.py` and go straight to the two traps.

```python
lon, lat = geom[0], geom[1]      # longitude FIRST
```

> "GeoJSON puts longitude first. Every map app you have ever used says
> latitude first. Swap them and your earthquakes land in the ocean —
> and nothing crashes, nothing warns, the file writes fine."

```python
pd.to_datetime(df["time_ms"], unit="ms", utc=True)
```

> "Milliseconds. Not seconds. Use seconds and your 2026 earthquakes
> arrive in 1970 — and again, nothing errors."

**What gets dropped and what gets kept** — ask the room before you answer:

- no `id` → dropped. You cannot deduplicate what has no key.
- duplicate `id` → one kept. Real: events get revised mid-pull and appear on two pages.
- no `magnitude` → **kept and counted**. Detected but not sized. Information, not corruption.

> "Same distinction as the cancelled orders in Module 6. Readable and
> wanted are different questions."

### Then the write

```bash
python module-08/solution/ingest.py --start 2026-11-01 --end 2026-11-08 \
       --offline --dest /tmp/demo
find /tmp/demo -name "*.parquet" | sort
```

With the cached fixtures you get exactly:

```
7 parquet files   183 received   1 duplicate dropped   182 kept   7 with no magnitude
```

Show the tree, then say why the folder names are not decoration:

> "`year=2026/month=11/day=03`. DuckDB, Spark and pandas all read those
> folder names as columns. Ask for one day and they open one small
> file instead of scanning the lot. You met this on Saturday from the
> other side — this is where those files come from."

Zero-padding:

> "`month=09`, not `month=9`. Otherwise September sorts after October
> in every listing for the rest of the project's life."

Idempotency — run it twice:

> "Same files, same row counts. Re-running replaces the day instead of
> appending a second copy. A pipeline you cannot safely run twice is a
> pipeline you will be frightened of at two in the morning."

---

## Act 5 — the tests (6 min)

```bash
python -m pytest module-08/tests -q        # 12 passed in ~0.4s
```

> "Half a second, and no internet. That is only possible because
> `transform.py` has no `import requests` in it. The HTTP lives in one
> file and the thinking lives in another.
>
> If your tests need the network, they are not tests. They are a
> weather report."

---

## The lab (rest of class)

Nine TODOs, in `week-08/`. Tell them the order:

1. TODO 7 and 8 first — `pytest` goes green, offline, no API needed
2. then 1–6, and run with `--offline`
3. only then point it at the real API

> "Build inward from the data you can see. The network is the last
> thing you add, not the first."

---

## If it breaks

| Problem | Do this |
|---|---|
| USGS slow or unreachable | `--offline`. Say it once, keep moving. |
| `429` live on screen | Perfect. Let it retry on camera — that is the lesson. |
| Someone's `pip install requests` fails | `--offline` still needs requests imported… have them `pip install requests==2.32.3`, or pair them with a neighbour. |
| "Why not just `pd.read_json(url)`" | Great question. Ask them what it does on page two, on a 503, and on a 429. |
| Asked about async / httpx | "Correct instinct, wrong week. One request at a time until the logic is right; concurrency multiplies bugs you have not found yet." |

---

## Two things not to do on screen

- No bank files, tabs or terminal history while sharing.
- No real API key visible, ever — not even for a second. It persists in
  the recording. If you demo auth at all, use `X-API-Key: demo-not-real`.

---

## Forward link

End by pointing forward — but keep it general, since I have not been
given the Class 2 topics yet:

> "Tonight you pulled from a source that *wanted* to be read — public,
> documented, designed to be queried. Not every source is like that.
> Next class we go after the ones that are not."

**Send me the Class 2 topics and I will make this specific.**
