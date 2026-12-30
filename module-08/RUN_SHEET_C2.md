# Run sheet — Module 8 Class 2: Web Scraping & PROJECT 2

**Batch 1 · 30 December · Instructor copy**

---

## Before you share your screen

```bash
cd ~/de-bootcamp/ostad-de-bootcamp && source .venv/bin/activate
pip install beautifulsoup4            # new tonight

# 1. site server, in its own terminal, LEAVE IT RUNNING
python -m http.server 8000 --directory module-08/site

# 2. prove the whole thing runs
python module-08/solution/ingest_all.py --offline --dest /tmp/demo

# 3. tests
python -m pytest module-08/tests -q          # 28 passed
```

Everything is local tonight. No internet needed at any point.

---

## Act 1 — the difference (5 min)

> "Tuesday we asked an API for data. Tonight we take it from somewhere
> that never offered.
>
> An API is a front door — someone built it so you could come in.
> There is a contract and it is documented.
>
> Scraping is reading the furniture through the window. Nobody
> promised the furniture would stay where it is."

Everything else follows from that.

---

## Act 2 — HTML and selectors (12 min)

Open `http://127.0.0.1:8000/bulletins/page-1.html`, then DevTools →
Elements. Hover a row, show the tree.

Then the pair that matters:

```python
soup.select("table tr td:nth-child(4)")   # brittle
soup.select("tr.event td.magnitude")      # durable
```

> "The first one says 'the fourth box'. The day somebody adds a column,
> it returns the wrong data. Not an error — wrong data. That is worse.
>
> The second says 'the box whose job is magnitude'. Add columns,
> reorder them, restyle the whole site — it still works."

Then show `data-bulletin-id` on the row:

> "Best of all. Those attributes exist to be read."

---

## Act 3 — politeness and legality (12 min)

```
http://127.0.0.1:8000/robots.txt
```

> "No lock. Nothing stops you ignoring this. That is exactly why
> honouring it matters — it is the one signal a site owner has."

Show `Disallow: /internal/`, then open
`http://127.0.0.1:8000/internal/draft-revisions.html` **in the browser**
(you are a person, not a crawler) and read what it says out loud. It
tells the reader their scraper failed the test. It gets a laugh and it
sticks.

Then the five politeness rules from the slide, and the legal slide —
**say clearly that you are not a lawyer**. It is on the slide too.

---

## Act 4 — when scraping is the wrong answer (8 min)

Slow down here. Six bullets, a beat after each.

The last one is the real test:

> "If you would be embarrassed to explain to the site owner what you
> are doing — you already know the answer.
>
> 'Can I' and 'should I' are different questions. Ask the second one."

---

## Act 5 — PROJECT 2 (20 min)

```bash
python module-08/solution/ingest_all.py --offline --dest /tmp/demo
```

```
api rows            : 182
scraped rows        : 48
union               : 230
duplicate candidates: 9     <- for a human to read
rows merged         : 0     (by design)
182 + 48 = 230  [balanced]
```

Then open the review file and go through it on screen:

```bash
column -s, -t /tmp/demo/_review/duplicate_candidates.csv | head
```

**The sequence that lands the lesson — do it in this order:**

1. "Six real overlaps exist. The matcher found five, invented four,
   missed one. Precision 56%, recall 83%."

2. "Now look at the most confident row." — `BGS-2026-1104-L8` /
   `us70000061`, 3.2 minutes apart, magnitude delta **0.00**,
   confidence 0.84, top of the queue.

3. "It is wrong. Two unrelated earthquakes, three minutes apart, on
   opposite sides of the planet, that happened to measure the same."

4. "So the confidence score is not just unhelpful. It is actively
   misleading."

5. "And no tuning fixes it. Tighten the window, lose real matches.
   Widen it, gain false ones. The bulletin has no coordinates — there
   is no field that identifies the same event in both. That is a fact
   about the sources, not a bug in the code."

6. "Which is why `combine()` merges nothing. Union, flag, hand nine
   rows to a person. Nine rows is twenty minutes of somebody's
   attention. A silent wrong merge is a number nobody can ever audit."

If you want to show the alternative:

```bash
python module-08/solution/ingest_all.py --offline --auto-merge --dest /tmp/bad
```

> "Nine pairs folded. Four of them wrong, and now invisible."

---

## Act 6 — the lab

TODOs 10–18 in `week-08/`. Order:

1. 11, 12, 13 first — pure parsing, `pytest` goes green, no server needed
2. then 10 and 14 — robots.txt and the crawl loop
3. then 15–18 — the schema and the review queue

PROJECT 2 brief is `module-08/assignments/project-2.md`. Point them at
the marking table — the paragraph is worth more than the partitioning.

---

## If it breaks

| Problem | Do this |
|---|---|
| `ModuleNotFoundError: bs4` | `pip install beautifulsoup4` |
| Port 8000 in use | `--bind 127.0.0.1 8001` and pass `--site http://127.0.0.1:8001` |
| Someone can't run a server | `--offline` reads the same site straight off disk |
| "Why not Selenium?" | "When the page renders with JavaScript. But needing it is a signal — check the Network tab first, there is often an API behind the page you could have called." |
| "Why not scrapy?" | "Good for big crawls. Tonight you need to understand what is happening. Learn the thing before the framework." |

---

## Two things not to do on screen

- Do not point anything at a real website, even to "just check".
  Tonight's whole topic is why not.
- No bank files, tabs or terminal history while sharing.

---

## Forward link

Module 8 is done after tonight. Send me Module 9's topics and I will
have the next one ready.
