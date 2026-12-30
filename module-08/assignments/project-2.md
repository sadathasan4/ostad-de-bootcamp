# PROJECT 2 — Two sources, one schema

**Module 8 · Class 2** · the second of the course's two projects

---

## The brief

Build one ingestion tool that:

1. pulls from **one API** — your USGS client from Class 1, reused
2. pulls from **one scraped source** — the bulletin site, politely
3. normalises both into **one common schema**
4. writes **date-partitioned Parquet**
5. logs **everything**, to a file you can read tomorrow
6. and tells the truth about what it could not work out

Point 6 is the one that makes this a project rather than an exercise.

---

## Setup

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
git pull
pip install -r module-08/requirements.txt

# serve the practice site in its own terminal
python -m http.server 8000 --directory module-08/site
```

Open `http://127.0.0.1:8000` and read it like a person before you write
a scraper. Read `robots.txt` too. That is not a formality — one page on
that site is disallowed, and whether your crawler touches it is part of
what is being marked.

```bash
cd ~/de-bootcamp/data-engineering-journey
cp -r ~/de-bootcamp/ostad-de-bootcamp/module-08/starter/* week-08/
```

---

## The TODOs

Class 1 left you nine. This adds nine more.

| | File | What |
|---|---|---|
| 10 | `scrape.py` | Fetch and parse `robots.txt`, before anything else |
| 11 | `scrape.py` | Parse all three date formats, return UTC |
| 12 | `scrape.py` | Select rows and cells — durably |
| 13 | `scrape.py` | Follow the Next link; stop when it is not a link |
| 14 | `scrape.py` | The polite crawl loop |
| 15 | `normalise.py` | API frame → the common schema |
| 16 | `normalise.py` | Scraped rows → the same schema |
| 17 | `normalise.py` | The duplicate review queue |
| 18 | `normalise.py` | Union, flag, merge nothing |

```bash
python -m pytest week-08/tests -q          # 28 tests
```

---

## The part that is actually hard

The two sources describe some of the same earthquakes. **They share no
key.** The API has coordinates; the bulletin does not. There is no
field that identifies the same physical event in both.

So matching has to guess. The guess shipped in `normalise.py` is: same
event if within 10 minutes *and* magnitude within 0.5.

Run it and measure it:

```bash
python week-08/ingest_all.py --offline --dest week-08/output/combined
```

On the fixture data it finds **9 candidate pairs**. Six real overlaps
exist. It finds five of them, invents four, and misses one.

```
precision 5/9 = 56%        recall 5/6 = 83%
```

### Your job

1. **Open `_review/duplicate_candidates.csv` and work out which four are
   wrong.** You have the places, the times and the magnitudes. The
   answer is in the data; you do not need to be told.

2. **Find the one it missed, and explain why.** Hint: compare the
   bulletin's magnitude against the API's for that event. Somebody
   typed something.

3. **Try to fix it with tuning.** Change `--window-minutes` and
   `--mag-tolerance`. Record what happens to precision and recall at
   three different settings. You will not find a good one. Show your
   working anyway — the point is to be able to say *why* not, with
   numbers.

4. **Then write the paragraph.** What should this pipeline do, given
   it cannot decide reliably? Defend your answer.

---

## What to submit

```
week-08/
  usgs.py  transform.py  scrape.py  normalise.py
  ingest.py  ingest_all.py
  tests/
  README.md
  output/
    combined/year=2026/month=11/day=01/events.parquet   (and the rest)
    combined/_review/duplicate_candidates.csv
    combined/_review/run.log
    tuning.md          your three settings and what they scored
```

`README.md` must contain:

1. The exact commands, copy-pasteable.
2. Your reconciliation line — `api + scraped = union [balanced]`.
3. **Which four candidates are false, with your reasoning.** One line each.
4. **The missed one**, and what went wrong at the source.
5. **One paragraph on what the pipeline should do.** Merge
   automatically, flag for review, or refuse to combine them at all —
   pick one and argue it. There is a defensible case for more than one
   answer. There is no defensible case for not having thought about it.
6. One line confirming your crawler did **not** fetch the disallowed
   path, and how you know.

---

## How it is marked

| | |
|---|---|
| Runs from a clean clone, tests green | 15% |
| robots.txt honoured — checked in your log | 15% |
| Both sources land in one schema, every row traceable to its source | 20% |
| Partitioned output and a readable run.log | 15% |
| The four false positives correctly identified | 15% |
| The paragraph in point 5 | 20% |

Note the weighting. The paragraph is worth more than the partitioning.
You already know how to write a Parquet file.

---

## A rule, and it is not negotiable

The practice site is on your own machine. Point your scraper at it and
nothing else.

Do not aim this at a real site "to see if it works". Not for testing,
not for curiosity. If you want to scrape something real afterwards,
read its robots.txt and its terms first, and come ask me if you are
unsure. That conversation is free and it is the whole point of tonight.
