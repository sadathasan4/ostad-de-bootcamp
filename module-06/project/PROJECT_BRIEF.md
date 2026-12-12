# Project 1 — CSV Cleaning CLI Tool

**Module 6 · Class 2** · everything from Modules 4, 5 and 6 in one tool
**Due:** before Module 7 Class 1

---

## The situation

You have joined a retail company. Every morning a CSV lands from the
store systems. Nobody trusts it, and the reason nobody trusts it is that
the last person to load it just ran `pd.read_csv` and reported the total.

Your job is to replace that with a tool anyone on the team can run, that
says exactly what it did.

Input: **`module-06/data/retail_messy.csv`** — 325 rows, 12 columns, and a
realistic mix of problems.

---

## What you must deliver

A CLI tool that, in one run, produces **four** files:

| File | Must contain |
|---|---|
| `clean.csv` | the surviving rows, normalised, same 12 columns |
| `rejected.csv` | every rejected row **as it arrived**, plus its line number and the reason |
| `run.log` | a timestamped log of the run |
| `summary.json` | counts, totals and the reconciliation, machine-readable |

Plus a readable summary printed to the screen.

And a **GitHub repository** that someone else can clone and run without
asking you a single question.

---

## The rule that matters most

Every row must be accounted for:

```
rows read  =  cleaned  +  rejected
```

Print it. Put it in `summary.json`. If it ever fails to balance, exit
non-zero and say so loudly. A pipeline that cannot prove this is one
nobody should trust — including you.

---

## Repair or reject

This is the real work of the project, and the part that takes judgement.

**Repair** when the right value is unambiguous. Count every repair and
report the totals.

- leading and trailing spaces
- inconsistent case in `payment` and `category`
- money written as `1,240.50`, `BDT 350.00`, `Tk 99`
- dates written as `05-Nov-2026`

**Reject** when repairing would mean guessing.

- wrong number of fields
- `order_id` or `sku` missing
- `quantity` not a whole number, or zero or negative
- `unit_price` or `amount` not a number
- a date like `05/11/2026` — November 5th or May 11th? The file does not say
- `amount` disagreeing with `quantity × unit_price` by more than 1 paisa
- a duplicate `order_id`
- a `payment` or `status` value not in the known list

> The hardest one to accept is `"bkassh"`. It is obviously bkash. Reject
> it anyway. The moment your tool starts acting on *obviously*, you have
> built something that quietly invents data, and you will not find out
> for months.

---

## Self-check — your numbers must match these

Run against `retail_messy.csv`:

```
rows read         : 325
cleaned           : 280
rejected          :  45
325 = 280 + 45  ->  balanced

repairs applied   :  90
clean total       : BDT 259,241.25
```

Rejects by category:

| Category | Count |
|---|---|
| amount disagrees with quantity × price | 6 |
| order_id missing | 6 |
| quantity zero or negative | 6 |
| duplicate order_id | 5 |
| quantity not a number | 5 |
| unreadable date | 5 |
| sku missing | 4 |
| unit_price not a number | 4 |
| wrong field count | 4 |
| **total** | **45** |

> These numbers are here so you can debug yourself, not so you can
> arrive at them. **Hardcoding any of them scores zero.** Your tool will
> be run against a second file you have not seen, and the reconciliation
> line has to balance on that one too.

---

## Structure

Do not put this in one file. Minimum three modules:

```
clean_retail.py    the CLI — settings, wiring, reporting. Nothing clever.
rules.py           what counts as good data. No file reading, no printing.
outputs.py         writing the four files. No decisions about data quality.
```

The constraint on `rules.py` is not style. If it does no I/O, you can
test it without a CSV file, and your tests run in milliseconds instead of
seconds. Try writing the tests first and you will feel why.

Also required:

```
config.yaml        defaults — source, outdir, log level
requirements.txt   pinned with ==
tests/             at least 8 tests that actually run
README.md          see the standard below
.gitignore         .venv, __pycache__, out/, .env
```

---

## README standard

Your README is the only thing a reviewer reads before deciding whether
your project is any good. Mine has nine sections; yours needs at least
these six:

1. **One line** saying what the tool does
2. **Install** — exact commands, from nothing to working
3. **Usage** — the common commands, and a table of every flag
4. **Outputs** — what the four files contain, with a sample of the screen report
5. **Repair vs reject** — your rules, in a table, with the *reasoning* for two or three of them
6. **Known limits** — what it does not do

The sixth is the one people skip and the one reviewers notice. A README
that admits "the whole file is read into memory, so this breaks past a
few hundred thousand rows" reads as written by someone who has thought
about their own work. One with no limits section reads as untested.

Do not write "this project was made for the Ostad bootcamp" anywhere in
it. Write it as if the tool is real, because the repository is going in
front of employers.

---

## Marking

| | Weight |
|---|---|
| Runs from a clean clone, first try, following only your README | 25% |
| Four outputs correct, reconciliation balances | 25% |
| Repair vs reject handled sensibly, repairs reported | 20% |
| Structure — three modules, `rules.py` free of I/O, tests pass | 20% |
| README to the standard above | 10% |

Automatic fail: a hardcoded expected number, a committed `.env`,
a committed `.venv`, or a repository that does not run.

---

## Code review — what I will look for

Your tool gets read, not just run. The checklist:

- Does `clean_retail.py` read top to bottom in under a minute?
- Can I find the rule for one specific field without searching?
- Is every rejection reason useful to the person who has to fix the
  source system? "invalid row" is not. "quantity is not a whole number:
  'two'" is.
- Do rejection reasons have a **category** as well as a message? Forty
  unique messages means forty categories of one, and a summary that
  tells nobody anything.
- Are the magic numbers named? `0.01` floating in the middle of a
  function is a question. `AMOUNT_TOLERANCE = 0.01` is an answer.
- Does anything print from inside `rules.py`? It should not.
- Would a new teammate know which settings exist without reading the code?

---

## Submitting

```bash
git add .
git commit -m "Project 1: retail CSV cleaning CLI"
git push
```

Post the repository link in the class group. In the message, add two
sentences: **which rule you argued with yourself about, and what you
decided.** That sentence tells me more about your thinking than the rest
of the project does.

---

## If you get stuck

Start with `rules.py` and its tests. Get `parse_row` correct against ten
rows you type by hand before you ever open the real CSV. Everything else
is plumbing around it — and plumbing is easy once the rules are right.
