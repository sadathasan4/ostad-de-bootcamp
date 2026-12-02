# Module 5 Assignment

**Module 5 · Class 9 + Class 10** · Submit before Module 6 starts

---

## The new data

In class we used `sales_dirty.csv` (20 rows, 6 broken).

This assignment uses a **new, bigger file**: **`module-05/data/sales_week3_dirty.csv`** —
30 rows, and **8 of them are broken**. Some of the problems are **new** — things we did not check in class.

| Level | What | Class | Time | Who |
|---|---|---|---|---|
| 1 | A pipeline that survives the dirty file — exceptions + logging | Class 9 | 40 min | everyone |
| 2 | The same job, rebuilt with Extractor / Transformer / Loader classes | Class 10 | 40 min | everyone |
| 3 | Retry + a new loader, without changing the pipeline | both | 30 min | the fast ones |

**Finishing Level 2 = assignment complete.**

---

## Step 0 — get the files

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
git pull
```

Make a place in your own repo:

```bash
cd ~/de-bootcamp/data-engineering-journey
mkdir -p week-05/output
cp ~/de-bootcamp/ostad-de-bootcamp/module-05/data/sales_week3_dirty.csv week-05/
```

A starter file is provided if you want it: `module-05/assignments/module-05-starter.py`
(it runs from the start and prints zeros — fill the TODOs one by one).

---

## The rules for a row

A row is **good** only if **all** of these are true. Otherwise it is **rejected**.

| Check | If it fails, raise |
|---|---|
| exactly 8 columns | `MissingFieldError` |
| `order_id` is not empty | `MissingFieldError` |
| `customer_name` is not empty **(new)** | `MissingFieldError` |
| `order_id` was not already seen earlier in the file **(new)** | `DuplicateOrderError` |
| `order_date` is a real `YYYY-MM-DD` date | `BadValueError` |
| `quantity` is a whole number above 0 | `BadValueError` |
| `amount` is a number | `BadValueError` |
| `payment` is one of `bkash, nagad, rocket, card, cash on delivery` **(new)** | `BadValueError` |

And one business rule from Module 4: **`cancelled` orders are good rows, but their money is not counted in sales.**

---

# Level 1 — a pipeline that does not crash

**File:** `week-05/robust_report.py`

1. Create the exception classes: `BadRecordError` (parent), and its children
   `MissingFieldError`, `BadValueError`, `DuplicateOrderError`.
2. Set up `logging` with **two handlers**: everything (DEBUG) into `week-05/output/pipeline.log`,
   only WARNING and above on the screen.
3. Write `parse_row(row, seen_ids)` that applies **all** the rules above.
4. Loop over every row with `try / except / else`. Bad row → log an ERROR with the **line number and reason**, keep going.
5. Write all rejected rows to `week-05/output/rejected.csv` (`line_no, error_type, reason`).
6. Print a summary like the one below — including the **failure rate**, and a warning if it is above **5%**.

### Hints

- **Duplicates:** keep a `set()` of order ids you have **accepted**. Check `if rec["order_id"] in seen_ids` before accepting a row, and `seen_ids.add(...)` only in the `else:` block.
- **`2026-11-31`** looks like a correct format, but November has only 30 days. `date.fromisoformat()` catches it for you.
- **`"2.5"`** — what does `int("2.5")` do? Try it.

### What to print

```
  Total rows     : 30
  Good rows      : 22  (of which cancelled: 2)
  Rejected rows  : 8
  Sales amount   : Tk 19564.25   (cancelled not counted)
  ...
  Failure rate   : 26.7%  (limit 5%) -> ABOVE LIMIT - check before publishing
```

### Check yourself — the 8 rejected lines

`4, 7, 9, 12, 16, 20, 25, 28` — the full expected output is in
`module-05/assignments/EXPECTED_OUTPUT_module-05.txt`.

---

# Level 2 — the same job, built from classes

**File:** `week-05/etl_classes.py`

Rebuild Level 1 as classes. **The numbers must be exactly the same.**

| Class | Kind | Job |
|---|---|---|
| `Extractor`, `Transformer`, `Loader` | abstract (`ABC`) | the contracts — use `@abstractmethod` |
| `CsvExtractor(Extractor)` | concrete | reads the file, returns `(line_no, row)` pairs, sets `rows_read` |
| `WeekTransformer(Transformer)` | concrete | applies the rules, keeps `self.rejected`, keeps `self.seen_ids` |
| `CsvLoader(Loader)` | concrete | writes the good rows to `week-05/output/orders_week3_clean.csv` |
| `RejectLoader(Loader)` | concrete | writes the rejected rows to `week-05/output/rejected.csv` |
| `Pipeline` | composition | **has** an extractor, a transformer, a list of loaders and a reject loader; `run()` calls them in order |

### Hints

- `WeekTransformer` needs **both** the parent's `self.rejected` **and** its own `self.seen_ids`. Use `super().__init__()` first, then add `self.seen_ids = set()`.
- `Pipeline.run()` should be about **five lines**. If it is longer, some work belongs inside a class.
- You can call your Level 1 `parse_row` from inside `WeekTransformer.transform()` — reusing it is the point.

### Check yourself

Same 8 rejected lines. Same `Tk 19564.25`. 22 rows in the clean CSV.

---

# Level 3 — for the fast ones

**Same file, add to the bottom.**

1. Write `FlakyCsvExtractor(CsvExtractor)` whose `extract()` raises `TransientError` the first **two** times it is called, and works on the third.
2. Write `RetryingExtractor(Extractor)`. It **has** another extractor inside (`self.inner`) and calls `self.inner.extract()` with **retry + exponential backoff** (0.1s, 0.2s, 0.4s…). It must give up after 4 tries.
3. Write `JsonLoader(Loader)`.
4. Run a `Pipeline` with `RetryingExtractor(FlakyCsvExtractor(...))` and **both** `CsvLoader` and `JsonLoader`.

**The rule:** you may **not** change `Pipeline`, `WeekTransformer` or `CsvLoader` at all.

### Expected

```
   WARNING  Attempt 1 failed (network drive not available) - retrying in 0.1 s
   WARNING  Attempt 2 failed (network drive not available) - retrying in 0.2 s
   ...
  Level 3: 30 rows read after 3 attempts, 22 good rows
```

### Think about it (write 2–3 lines in your README)

`RetryingExtractor` is an `Extractor` (inheritance) **and** it has an `Extractor` (composition). Why is this useful?
Could you put a `RetryingExtractor` around a future `ApiExtractor` without changing anything?

---

## How to submit

```bash
cd ~/de-bootcamp/data-engineering-journey
git add week-05/
git commit -m "Module 5 assignment - robust pipeline and ETL classes"
git push
```

Send your repo link in the class group. **Don't** commit the `output/` folder — add it to `.gitignore`.

## How it is checked

| | Marks |
|---|---|
| Level 1 runs, does not crash, numbers match | 40 |
| Log file has every rejected line with its reason | 10 |
| Level 2 uses ABCs, inheritance and a composed `Pipeline` — numbers match Level 1 | 40 |
| Clean code: clear names, docstrings, no bare `except:` | 10 |
| Level 3 | bonus |
