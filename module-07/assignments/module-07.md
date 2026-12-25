# Module 7 — Assignment

**Module 7 · Pandas** · covers Class 1 and Class 2 · due before Module 8 Class 1

> Written materials are in English, as the batch asked. Ask your
> questions in whichever language you think in.

---

## The situation

You have joined a courier company in Dhaka. They move parcels, they
charge a delivery fee, and they also collect cash from the customer at
the door on behalf of the shop.

Finance wants a monthly revenue report. Three files land on your desk.
Nobody tells you what is wrong with them.

Something is wrong with all three.

---

## New data — you have not seen these files

| File | Rows | What it is |
|---|---|---|
| `module-07/data/deliveries_raw.csv` | 9,035 | one row per parcel |
| `module-07/data/riders_raw.csv` | 151 | the people who deliver them |
| `module-07/data/zones_raw.json` | 18 | delivery areas and their type |

This is **not** the e-commerce dataset from the Class 2 lab. The lab
solution will not give you these answers. The problems are the same
*kinds* of problem, with different numbers and one new trap.

```
deliveries_raw.csv
  parcel_id, rider_id, zone_code, weight_kg,
  delivery_fee, cod_amount, picked_at_utc, status

riders_raw.csv
  rider_id, rider_name, hub, vehicle, joined_date

zones_raw.json
  zone_code, zone_name, city, zone_type
```

### One warning before you start

There are two money columns. **`delivery_fee` is what the company
earns. `cod_amount` is the customer's cash passing through the rider's
hands** — it belongs to the shop, not to you. Summing the wrong one
gives you a number about twelve times too big, and it will look
impressive right up until somebody asks what it is.

Read the column names before you write the groupby.

---

## What you are building

A command-line tool: `week-07/report.py`.

It reads the three raw files, cleans them, joins them, and prints a
revenue report grouped however the flags ask.

| Level | What | Time | For whom |
|---|---|---|---|
| 1 | Load and profile the three files | 25 min | everyone |
| 2 | Clean, join, aggregate — the report | 35 min | everyone |
| 3 | Pivot, parquet, and the exclusions block | 20 min | if you are ahead |

**Finishing Level 2 counts as the assignment done.**

---

## Step 0 — get the files

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
git pull
source .venv/bin/activate
pip install -r module-07/requirements.txt
```

Make room in your own repo:

```bash
cd ~/de-bootcamp/data-engineering-journey
mkdir -p week-07
cp ~/de-bootcamp/ostad-de-bootcamp/module-07/assignments/module-07-starter.py week-07/report.py
```

The starter has nine TODOs and a working `--help`. Run it now:

```bash
python week-07/report.py --help
python week-07/report.py --group month      # fails at TODO 1, as it should
```

---

## Level 1 — load and profile (25 min)

This is Class 1 material. Before you clean anything, look at what you
have. Do this part in a notebook or the REPL if you prefer — it does not
have to live in the script.

Answer these in your README:

1. How many rows and columns in each of the three files?
2. What dtype does pandas give `delivery_fee`? Why is that a problem?
3. Run `.describe()` on `weight_kg`. What is the heaviest parcel?
4. `value_counts()` on `status`. How many distinct statuses are there,
   and which ones should earn revenue?
5. `value_counts()` on `zone_code`. Compare that list against the zone
   codes in `zones_raw.json` — are there any in the deliveries that are
   not in the zone file?
6. How much memory does the deliveries DataFrame use? Convert `status`
   and `zone_code` to `category` and measure again.

Then implement **TODO 1** in the script.

---

## Level 2 — clean, join, report (35 min)

This is Class 2 material and it is the assignment proper. TODOs 2 to 8.

### Cleaning

**TODO 2 — `delivery_fee` is text.** Three styles in one column:

```
84.48          Tk 97.44          BDT 1,240.50
```

Strip the currency word, drop the thousands comma, convert. Use
`errors='coerce'` and then *count* the NaNs — a conversion that fails
silently is worse than one that crashes.

**TODO 3 — rider names are a mess.** Padded, UPPER, lower, double
spaces inside. Three `.str` calls will do it. One of them has to come
last; work out which, and write one line in your README saying why.

**TODO 4 — two kinds of duplicate.** They are not the same problem.

- Byte-identical rows in `deliveries_raw.csv`. An export that ran twice.
  Drop them.
- A repeated `rider_id` in `riders_raw.csv`. On its own it is harmless.
  The moment you merge on that key, every parcel belonging to those
  riders is counted **twice**.

Handle the second one *before* the merge, not after. If you skip it your
revenue comes out about 5.9% high — not wild enough for anyone to
question, which is exactly what makes it dangerous.

**TODO 5 — apply 2 and 3**, and record the parse failures in `stats`.

**TODO 6 — the timezone.** `picked_at_utc` looks like
`2026-01-31T20:30:00Z`. The `Z` means UTC. The company is in Dhaka,
UTC+6.

```python
ts    = pd.to_datetime(d['picked_at_utc'], format='%Y-%m-%dT%H:%M:%SZ', utc=True)
local = ts.dt.tz_convert('Asia/Dhaka')
```

Count how many rows change calendar day, and how many change month.
Then run your finished report both ways with `--clock utc` and
`--clock dhaka` and compare.

You will find the **year total is identical** either way, and the
monthly split is not. A reconciliation at the total level passes
cleanly and catches nothing. Watch for a month that exists on one clock
and not the other.

### Joining

**TODO 7 — two merges.** Deliveries to riders on `rider_id`, then to
zones on `zone_code`.

Use `how='left'` on both, and `indicator=` on both. A parcel whose rider
has left the company is still revenue — `inner` would delete it and tell
you nothing. Count the misses.

Then assert the row count did not change. That one assert is the whole
defence against TODO 4(b), and nothing else will warn you.

### Aggregating

**TODO 8 — the report.** Filter to delivered parcels, group by whatever
`--group` asks for, and produce `parcels`, `revenue`, `avg_fee`,
`avg_kg`, `riders` using named aggregation.

```bash
python week-07/report.py --group month
python week-07/report.py --group zone --top 5
python week-07/report.py --group vehicle
```

---

## Level 3 — stretch (20 min)

**TODO 9** — a `pd.crosstab` of `zone_type` against `status`,
normalised per row, in percent. One zone type is much worse than the
other two. Say which, and by how much, in your README.

Then:

- Make `--out` actually write the table, honouring `--format csv` and
  `--format parquet`. Create the parent folder if it does not exist.
- Add a `--pivot` flag that shows revenue as a month × city grid using
  `pivot_table` instead of the long format.
- Make sure the exclusions block at the end prints `[balanced]`.

---

## Checking your work

`module-07/assignments/EXPECTED_OUTPUT_module-07.txt` has every number
your run should produce, with a note next to each saying which step to
revisit if yours disagrees.

Use it to check, not to copy. The headline you are aiming for:

```
REVENUE (delivered only)    BDT 846,892.72
9,035 = 35 + 1,339 + 7,661   [balanced]
```

A reference solution is in `module-07-answers.py`. Open it after you
have your own version running, not before — and if you do open it early,
you will still have to explain your code in review.

---

## What to submit

In `week-07/` in your own repo:

```
week-07/
  report.py          your CLI
  README.md          see below
  output/
    monthly.csv      the month report
    by_zone.csv      the zone report
```

`README.md` must contain:

1. How to run it — the exact commands, copy-pasteable.
2. The six Level 1 answers.
3. **Three findings in plain language**, each one sentence, each with
   the number next to it. Not "revenue was calculated" — something a
   manager could act on. The zone type result is one. Gulshan against
   Mirpur is another. There is a third in the vehicle table, and it has
   a trap in it: look at `avg_kg` before you write your conclusion.
4. One paragraph: **which bug in this dataset would have survived your
   own review**, and what check you would add to catch it next time.

Point 4 is the one I will actually read.

Push to GitHub. Paste the link in the group.

---

## How it is marked

| | |
|---|---|
| Runs from a clean clone with the documented command | 25% |
| Numbers match the expected output | 25% |
| Row count survives the merge, and the block balances | 20% |
| Three findings, stated in business language | 20% |
| The honest paragraph in point 4 | 10% |

Nothing here rewards clever code. It rewards a number somebody else can
trust.

---

## If you get stuck

Bring the error to the group with: the command you ran, the full
traceback, and what you expected to happen. That is three lines and it
gets you an answer in minutes. "It's not working" gets you a question
back.
