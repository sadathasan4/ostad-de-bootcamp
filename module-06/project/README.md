# clean_retail

Turn a messy retail CSV export into something you can trust — and say
exactly what happened to every row that did not make it.

```bash
python clean_retail.py --source ../data/retail_messy.csv --outdir out
```

---

## Why this exists

A retail export arrives every morning. Some rows are fine. Some have a
quantity written as a word, an amount that disagrees with
`quantity × unit_price`, or a date that could be the 5th of November or
the 11th of May.

Loading the file as-is gives you a number that is wrong and no warning.
Dropping the bad rows silently gives you a number that is wrong in the
other direction, and still no warning. This tool does neither: it repairs
what can be repaired safely, rejects what cannot, and writes down both.

---

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Python 3.9 or newer. One dependency, PyYAML, pinned.

---

## Usage

```bash
python clean_retail.py                       # uses config.yaml
python clean_retail.py --source other.csv    # one-off override
python clean_retail.py --outdir runs/monday
python clean_retail.py --log-level DEBUG     # shows where each setting came from
python clean_retail.py --dry-run             # do the work, write nothing
python clean_retail.py --help
```

| Flag | Default | Does |
|---|---|---|
| `--source CSV` | from `config.yaml` | the messy file to read |
| `--outdir DIR` | `out` | where the four output files go |
| `--config YAML` | `config.yaml` | settings file |
| `--log-level` | `INFO` | `DEBUG`, `INFO`, `WARNING` or `ERROR` |
| `--dry-run` | off | run and report, write nothing |
| `--version` | — | print the version |

Settings resolve in this order, last one winning:

```
built-in defaults  <  config.yaml  <  environment  <  command-line flags
```

Run with `--log-level DEBUG` and the log tells you which layer each
setting came from.

---

## What a run produces

Four files in `--outdir`:

| File | What is in it |
|---|---|
| `clean.csv` | the rows that survived, normalised |
| `rejected.csv` | every rejected row, untouched, with its line number, a category and the full reason |
| `run.log` | timestamped record of the run |
| `summary.json` | counts, totals and the reconciliation, for the next job in the chain |

And a report on screen:

```
  rows read         : 325
  cleaned           : 280
  rejected          : 45
  325 = 280 + 45  ->  balanced

  repairs applied   : 90
  clean total       : BDT 259,241.25
```

That `325 = 280 + 45` line is the point of the tool. Every row is
accounted for. Nothing disappeared quietly.

---

## Repaired vs rejected

The distinction that matters most, and the one that takes judgement.

**Repaired** — the value is unambiguous, so fixing it adds no risk. Each
repair is counted and logged.

| Problem | Becomes |
|---|---|
| `"  Rahim Uddin "` | `"Rahim Uddin"` |
| `"BKASH"`, `"Bkash"` | `"bkash"` |
| `"1,240.50"`, `"BDT 350.00"` | `1240.5`, `350.0` |
| `"05-Nov-2026"` | `"2026-11-05"` |

**Rejected** — fixing would mean guessing, and a silent guess is worse
than a loud failure.

| Problem | Why not repair it |
|---|---|
| `quantity` is `"two"` | which two? Probably 2. Probably is not good enough for money. |
| `05/11/2026` | 5 November or 11 May. The file does not say. |
| `amount` ≠ `quantity × unit_price` | one of the three is wrong and nothing says which |
| duplicate `order_id` | the second copy may be a genuine second order with a reused id |
| `payment` is `"bkassh"` | obviously bkash. Acting on obviously is how bad data spreads. |
| missing `order_id` or `sku` | the row has no identity; it cannot be matched to anything |

Tolerance on the amount check is 1 paisa, so honest rounding passes.

---

## Exit codes

| Code | Means |
|---|---|
| `0` | ran, everything balanced, rejects under the limit |
| `1` | ran, but rows went missing or too many were rejected |
| `2` | bad settings, bad flags, or the source file is not there |

`fail_over` in `config.yaml` sets the limit, default `0.25`. A file that
is 40% broken is not a cleaning job, it is an incident, and the scheduler
should hear about it.

---

## Project layout

```
clean_retail.py    the CLI — reads settings, wires things together, reports
rules.py           what good data is: repair it, reject it, or accept it
outputs.py         writing the four files
config.yaml        default settings
requirements.txt   pinned dependencies
tests/
  test_rules.py    20 tests, no files or network needed
```

`rules.py` does no I/O at all — every function takes values and returns
values. That is why the tests run in four milliseconds, and it is the
single most useful structural decision in this project.

---

## Tests

```bash
python -m unittest discover -s tests -v
```

20 tests, all under a second. Each one is a bug somebody will actually
hit: the comma in `1,240.50`, the ambiguous slash date, the row whose
amount does not match its own arithmetic, the duplicate id that only
shows up on second sight.

---

## Known limits

- One file per run. No globbing, no directory mode.
- The whole file is read into memory. Fine to a few hundred thousand
  rows; past that this needs to stream.
- `rejected.csv` keeps the raw row as it arrived, so a row with the wrong
  number of fields is padded to fit the header.
- No database output yet. `clean.csv` is the handoff.
