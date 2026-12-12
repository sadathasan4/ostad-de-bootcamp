# Module 6 — Assignment

**Module 6 · Class 1** · due before Class 2

> From Module 6 the shared materials are in English, as the batch asked.
> The class is still delivered in Bangla — ask questions in whichever
> language you think in.

---

## New data

A new file this week: **`module-06/data/sales_week3.csv`** — 24 rows,
six of them broken, and one row with `status` set to `cancelled`.

That cancelled row is the trap. A cancelled order parses perfectly —
every field is valid — it just should not be counted as revenue. A row
being *readable* and a row being *wanted* are two different questions.

| Level | What | Time | For whom |
|---|---|---|---|
| 1 | A reporting CLI with `argparse` | 25 min | everyone |
| 2 | Config file, `.env`, and precedence | 25 min | everyone |
| 3 | Output formats and exit codes | 20 min | if you are ahead |

**Finishing Level 2 counts as the assignment done.**

---

## Step 0 — get the files

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
git pull
source .venv/bin/activate
pip install -r module-06/requirements.txt
```

Make room in your own repo:

```bash
cd ~/de-bootcamp/data-engineering-journey
mkdir -p week-06
```

A starter is provided if you want it:
`module-06/assignments/module-06-starter.py`

```bash
cp ~/de-bootcamp/ostad-de-bootcamp/module-06/assignments/module-06-starter.py week-06/report.py
```

---

## Level 1 — a reporting CLI (25 min)

Write `week-06/report.py`. It reads the sales CSV and prints a ranked
table. No hard-coded paths anywhere.

Flags:

| Flag | Type | Default | Does |
|---|---|---|---|
| `--source` | path | `module-06/data/sales_week3.csv` | file to read |
| `--top` | int | `5` | how many rows to show |
| `--by` | choice: `revenue` \| `quantity` | `revenue` | what to rank on |
| `--group` | choice: `item` \| `customer` \| `payment` | `item` | what to group by |
| `--include-cancelled` | flag | off | count cancelled orders too |

Rules:

- Skip broken rows the way Module 5 taught — log them, do not crash.
- Exclude `cancelled` rows unless `--include-cancelled` is given.
- Use `argparse`. If you find yourself touching `sys.argv`, stop.

Check yourself against these:

```bash
python3 week-06/report.py
```

```
   ERROR    line 10 dropped — quantity is not a number: 'five'
   ERROR    line 13 dropped — order_id is empty
   ERROR    line 15 dropped — bad date: '20-11-2026'
   ERROR    line 17 dropped — quantity is zero or negative: 0
   ERROR    line 21 dropped — amount is not a number: 'ninety'
   ERROR    line 24 dropped — expected 8 fields, got 7
rank  item                    revenue
   1  Ilish 1kg               4560.00
   2  Miniket Chal 5kg        4341.75
   3  Apel 1kg                1657.50
   4  Soybean Oil 2L          1400.00
   5  Chaa Pata 400g           696.75

17 rows counted · 6 dropped · 1 cancelled · total BDT 14030.75
```

Those six ERROR lines belong there — dropped rows are reported, not
hidden. They appear in every run below too; only the table is shown
from here on.

```bash
python3 week-06/report.py --by quantity --top 3
```

```
rank  item                   quantity
   1  Miniket Chal 5kg              7
   2  Doodh 1L                      6
   3  Soybean Oil 2L                4
```

Notice what just happened. By revenue the top item is Ilish; by
quantity it is Miniket Chal, and Ilish drops to fourth. Three fish at
1,520 each beats seven bags of rice. Same data, same code, two
different right answers — which is exactly why this is a flag and not
a line of code you edit.

```bash
python3 week-06/report.py --group payment
```

```
rank  payment                 revenue
   1  bkash                   7087.50
   2  card                    2828.00
   3  nagad                   2468.75
   4  cash on delivery        1240.50
   5  rocket                   406.00
```

```bash
python3 week-06/report.py --include-cancelled --group payment --top 1
```

bkash becomes `7382.00` — the cancelled row is 294.50 of bkash.
If your number does not move by exactly 294.50, your filter is wrong.

Also confirm `--help` reads like something a stranger could use, and
that `--top abc` is rejected by argparse, not by your code.

---

## Level 2 — config and secrets (25 min)

### 2a · your own requirements.txt

```bash
cd ~/de-bootcamp/data-engineering-journey
```

Create `requirements.txt` with your two dependencies pinned with `==`,
not `>=`. Then prove it works from nothing:

```bash
python3 -m venv .venv-test
source .venv-test/bin/activate
pip install -r requirements.txt
python3 -c "import yaml, dotenv; print('both imported')"
deactivate
rm -rf .venv-test
```

If that fails, your requirements.txt is incomplete — which is the
single most common way a working project refuses to run on a
colleague's machine.

### 2b · config.yaml

Write `week-06/config.yaml` holding the defaults for `source`, `top`,
`by` and `group`. Load it with `yaml.safe_load`.

Use `safe_load`, never `load`. `yaml.load` on a file you did not write
can execute code. It is a config file, not a program.

### 2c · .env

Create `week-06/.env.example` with one key:

```
THELAGARI_API_KEY=sk-demo-0000-not-a-real-key-3f9a
```

Copy it to `week-06/.env`, load it with `python-dotenv`, and print the
key **masked** — first 7 characters, then `...`, then the last 4:

```
API key: sk-demo...3f9a
```

Then add `.env` to your `.gitignore` and prove it:

```bash
git status
```

`week-06/.env` must not be listed. `week-06/.env.example` must be.
Put a screenshot of that `git status` in your submission.

### 2d · precedence

Make the layers resolve in this order, last one winning:

```
built-in defaults  <  config.yaml  <  environment  <  CLI flags
```

Prove it with three commands whose output you paste into your README:

```bash
python3 week-06/report.py --top 2                      # flag wins
REPORT_TOP=3 python3 week-06/report.py                 # env wins over yaml
REPORT_TOP=3 python3 week-06/report.py --top 2         # flag still wins
```

Add a line at `DEBUG` level that prints where each setting came from.
You will use it more than you expect.

---

## Level 3 — formats and exit codes (20 min)

Add two more flags:

| Flag | Does |
|---|---|
| `--format table \| json \| csv` | how to print the result, default `table` |
| `--out FILE` | write to a file instead of the screen |

And make the exit code mean something:

| Code | When |
|---|---|
| `0` | ran, nothing dropped |
| `1` | ran, but some rows were dropped |
| `2` | bad settings or bad flags |

Test it:

```bash
python3 week-06/report.py --format json --top 2
python3 week-06/report.py --format csv --out week-06/top_items.csv ; echo $?
```

The second one should print `1` — six rows were dropped — and
`top_items.csv` should have a header plus five data rows.

One thing to get right: when `--out` is given, the data goes to the
file and the human-readable summary still goes to the screen. A tool
that writes its log into its own output file makes the output file
unusable by the next program in the chain.

---

## What to submit

In `week-06/`:

```
report.py
config.yaml
.env.example          (not .env)
requirements.txt      (at the repo root is fine)
README.md
```

`README.md` needs:

1. The exact commands to run your tool, from a fresh clone
2. Your three precedence commands and their output
3. The `git status` screenshot from 2c
4. Two or three sentences: which setting did you nearly hard-code, and
   what made you stop?

Then:

```bash
git add week-06 requirements.txt .gitignore
git commit -m "Module 6: config-driven reporting CLI"
git push
```

Paste the repo link in the class group.

---

## Marking

| | |
|---|---|
| Level 1 complete, numbers match | pass |
| Level 2 complete | full marks |
| Level 3 complete | full marks + mentioned in class |
| A real key committed anywhere | returned, redo |

That last row is not a joke. Check `git status` before every commit
this week. A key in a public repo is found by automated scanners in
minutes, and deleting the file afterwards does not remove it from the
history.

---

## Hints, if you are stuck

**"How do I tell whether the user typed a flag?"** Give it no
`default`. argparse then hands you `None`, and `None` means not given.
A default of `5` makes "the user asked for 5" and "the user said
nothing" look identical.

**"min_amount came out as a string."** YAML and `.env` give you text.
Convert once, in one place, right after merging the layers — not
sprinkled through the code at every use.

**"Which came first, env or config?"** Apply them in the order of the
list. The later `settings[key] = value` wins, so the order you write
the four blocks *is* the precedence rule.

**"argparse turns `--log-level` into what?"** `args.log_level` — dashes
become underscores.
