# Module 7 — Pandas

**Class 1** · Series and DataFrame · read_csv, read_json, to_parquet ·
loc / iloc / filtering / sorting · info, describe, value_counts, memory

> Written materials are in English, as the batch asked. Classes are
> still taught in Bangla.

---

## The shift

For six modules you processed data a row at a time: open the file, loop,
build a dictionary, write the result. That is worth knowing, because it
is what pandas does underneath.

From tonight you stop writing the loop.

---

## Open the notebook

**In Colab** — easiest, nothing to install:

1. Go to [colab.research.google.com](https://colab.research.google.com)
2. File → Open notebook → GitHub → paste `sadathasan4/ostad-de-bootcamp`
3. Open `module-07/notebooks/M7C1_Pandas_Fundamentals_LAB.ipynb`

The notebook finds the data on its own, whether you cloned the repo or
not.

**Locally** — if you prefer your own machine:

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
source .venv/bin/activate
pip install -r module-07/requirements.txt
jupyter notebook module-07/notebooks/
```

---

## Class 2 — Cleaning, Joining & Aggregating

Three raw files in, one report out.

```
data/
  orders_raw.csv      12,040 rows — 40 exact duplicates, amounts as text,
                      timestamps in UTC, some unknown customer ids
  customers_raw.csv      912 rows — 12 duplicate customer ids, messy names
  products_raw.json       21 rows — missing two SKUs that orders reference
notebooks/
  M7C2_Cleaning_Joining_LAB.ipynb        yours
  M7C2_Cleaning_Joining_SOLUTION.ipynb   mine — open it after you try
```

**Check yourself:** 11,124 delivered orders, BDT 7,281,601.00.
Higher means you did not dedupe the customer file before merging.

### The one to watch for

The timestamps are UTC and the business is in Dhaka (UTC+6). A third of
the orders fall on a different calendar day once converted, and 125 of
them cross a month boundary.

The yearly total is identical either way. Every month is wrong.

That is why the bug survives: a reconciliation at the total level — the
habit from Modules 5 and 6 — passes cleanly. Reconcile at the grain you
actually report on.

---

## Files

```
module-07/
  data/
    orders_2026.csv    50,000 orders, one full year, 15 columns
    products.json      the product catalogue, for read_json
  notebooks/
    M7C1_Pandas_Fundamentals_LAB.ipynb        yours — Part 5 is the lab
    M7C1_Pandas_Fundamentals_SOLUTION.ipynb   mine — open it after you try
  requirements.txt
```

---

## The dataset

One year of ThelaGari orders, January to December 2026.

| | |
|---|---|
| rows | 50,000 |
| delivered | 46,339 |
| customers | 4,189 |
| revenue (delivered) | BDT 30,363,070.75 |

Two columns have gaps on purpose. `delivery_minutes` is empty when an
order was never delivered, and `rating` is empty when the customer did
not leave one. Neither is corruption — both are information, and Q8 of
the lab depends on noticing the difference.

---

## The lab

Ten business questions in Part 5 of the notebook. Finish Q1–Q6 and the
lab counts as done; Q7–Q10 are where it gets interesting.

Q10 is in there on purpose and has no finding. Working out that there is
nothing to report, and saying so, is a complete answer — and a more
useful one than inventing a story from a 5% gap.

---

## Two things worth remembering

**`loc` is labels, `iloc` is positions.** And `loc` includes the end of
the range while `iloc` does not. This will catch you at least once.

**Parquet keeps your dtypes, CSV re-guesses them.** On this file parquet
is about 6× smaller and several times faster to read. Use CSV to receive
and to hand over, parquet for everything in between.

---

## The assignment

**`module-07/assignments/module-07.md`** — covers both classes, due
before Module 8 Class 1.

Three new files you have not seen, from a Dhaka courier company:

```
data/
  deliveries_raw.csv   9,035 rows — 35 exact duplicates, fees as text in
                       three styles, timestamps in UTC, two money columns
                       and only one of them is revenue
  riders_raw.csv         151 rows — 9 duplicated rider_ids, messy names
  zones_raw.json          18 rows — two zone codes the deliveries use
                       are missing from it
```

You build `week-07/report.py`: a pandas CLI that cleans, joins and
reports. The starter has nine TODOs; `EXPECTED_OUTPUT_module-07.txt`
has every number you should get, with a pointer to the step to revisit
if yours disagrees.

The headline to aim for:

```
REVENUE (delivered only)    BDT 846,892.72
9,035 = 35 + 1,339 + 7,661   [balanced]
```
