# Module 5 — Broken data and object-oriented pipelines

> **From this module on, all course material is in English.**

In Module 4 we worked with a clean file. Real files are never clean. In this module we learn
how to keep a pipeline running when some rows are broken — and then how to build that
pipeline from classes, the way real data tools are built.

**Today's class (Wednesday) covers both Class 9 and Class 10.**

---

## 🚀 Interactive notebook — run it in your browser

Everything from both classes in one place, so you can run it and learn by doing.
**Nothing to install** — you only need a Google account.

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/sadathasan4/ostad-de-bootcamp/blob/main/module-05/ThelaGari_Python_Lab_Module5.ipynb)

```
https://colab.research.google.com/github/sadathasan4/ostad-de-bootcamp/blob/main/module-05/ThelaGari_Python_Lab_Module5.ipynb
```

> **Special note:** some cells **break on purpose**. When you see red text, don't panic —
> reading that red text is part of the lesson.

---

## Class 9 — Exception handling, logging and retries

### What we learn

- How one broken row can ruin a whole night's run
- `try` / `except` / `else` / `finally` — the four parts, and when each one runs
- The common exception types (`ValueError`, `KeyError`, `IndexError`, `TypeError`, `FileNotFoundError`…)
- Which exceptions to catch, which not to — and why a bare `except:` is dangerous
- Making your own exceptions, and `raise ... from err`
- `logging` — five levels, writing to a file, and why `print()` is not enough
- Retry with **exponential backoff** — trying again for temporary problems
- **The silently wrong pipeline** — the biggest idea of the day

### Lab 1

Run a pipeline over a dirty CSV. 20 rows, 6 of them broken — each for a different reason.
The pipeline must **log every failed row, continue, and finish with a summary** instead of crashing.

| File | What |
|---|---|
| `data/sales_dirty.csv` | 20 rows, 6 broken |
| `starter/pipeline.py` | seven TODO steps — you fill these in class |
| `solution/pipeline.py` | the solution — look after you try |
| `solution/EXPECTED_OUTPUT_class9.txt` | exactly what should be printed |
| `solution/sample_pipeline.log` | what the log file should look like |

Run it (from the repo's **main folder**):

```bash
python3 module-05/starter/pipeline.py
```

### The six rows that get skipped

| Line | Why |
|---|---|
| 5 | `quantity` is not a number — `'three'` |
| 8 | `order_id` is empty |
| 10 | 7 columns instead of 8 |
| 13 | `quantity` is negative — `-2` |
| 15 | date is not `YYYY-MM-DD` — `'08/11/2026'` |
| 17 | `amount` is not a number — `'N/A'` |

### Numbers that must match

```
Total rows    : 20
Good rows     : 14
Skipped rows  : 6
Total amount  : Tk 9592.00

bkash              Tk 4424.50
card               Tk 2586.50
cash on delivery   Tk 588.25
nagad              Tk 1992.75
```

> **A question for after the lab:** the raw file had five payment methods. The list above
> has four. Where did `rocket` go — and is that a problem?

---

## Class 10 — Classes, objects and object-oriented pipelines

### What we learn

- Classes and objects — a blueprint and the things made from it
- `__init__`, `self`, attributes and methods
- Inheritance — a child class gets everything from its parent, and can override it
- Abstract base classes — a contract every child class **must** follow
- Composition — an object that **has** other objects
- Why pipelines are naturally object-oriented: Extract → Transform → Load

### Lab 2

Write `Extractor`, `Transformer` and `Loader` classes and run the same dirty CSV through them.

| File | What |
|---|---|
| `starter/oop_pipeline.py` | parent classes given; four TODO steps |
| `solution/oop_pipeline.py` | the solution |
| `solution/EXPECTED_OUTPUT_class10.txt` | exactly what should be printed |

```bash
python3 module-05/starter/oop_pipeline.py
```

Same numbers as Lab 1: **20 read · 14 good · 6 rejected · Tk 9592.00**, written to both
`output/orders_clean.csv` and `output/orders_clean.json`.

```
              ┌─────────────────────────── Pipeline ───────────────────────────┐
 sales_dirty  │  CsvExtractor  ──►  SalesTransformer  ──►  CsvLoader            │
    .csv  ───►│  (Extractor)        (Transformer)          JsonLoader (Loader)  │
              │                      └─ rejected rows ─► log                    │
              └────────────────────────────────────────────────────────────────┘
```

---

## Five ideas to take home

1. **One broken row must not stop the pipeline** — skip it, log the reason, keep going.
2. **Catch only the errors you know how to handle** — a bare `except:` hides errors instead of fixing them.
3. **A silently wrong pipeline is the most dangerous kind** — always count rows in, out and skipped.
4. **One class, one job** — an extractor reads, a transformer checks, a loader writes.
5. **New source or new target = one new class** — the pipeline itself does not change.

---

## Assignment

One per module, covering both classes: **`assignments/module-05.md`**

| File | What |
|---|---|
| `data/sales_week3_dirty.csv` | 30 rows, 8 broken — some in new ways |
| `assignments/module-05.md` | the task — 3 levels |
| `assignments/module-05-starter.py` | optional starter — runs from the start |
| `assignments/module-05-answers.py` | answers — only after you try |
| `assignments/EXPECTED_OUTPUT_module-05.txt` | what the answers print |

Still owe Module 4? `module-04/assignments/module-04.md`

---

## Folder

```
module-05/
  ThelaGari_Python_Lab_Module5.ipynb   the notebook (both classes)
  data/           dirty CSVs (class + assignment)
  starter/        TODO files — you fill them in
  solution/       solutions, expected output, sample log
  assignments/    the module assignment
  output/         created when you run code (not in git)
```
