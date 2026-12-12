# Module 6 · Class 1 — Run Sheet

Exact commands, in order. Keep this open on a second screen during class.
Every command assumes you are at the top of the repo:

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
```

> Instructor note: everything here has been run start to finish. The
> numbers in the "expect" lines are what the terminal actually prints.

---

## 0 · Before class (2 min, do this alone)

```bash
git pull
deactivate 2>/dev/null          # leave any venv you are already in
```

---

## 1 · Why venv exists (5 min)

Show the mess first, then the fix.

```bash
which python3
python3 -c "import sys; print(sys.prefix)"
pip list | head -20
```

Point at the list: these packages belong to the whole machine. Two
projects wanting two different versions of the same package is the
problem venv solves.

---

## 2 · Make one from scratch (5 min)

```bash
python3 -m venv .venv-demo
ls .venv-demo
ls .venv-demo/bin | head
```

`ls` is the point here — a venv is a folder, not magic. Then:

```bash
source .venv-demo/bin/activate
which python3
python3 -c "import sys; print(sys.prefix)"
pip list
```

`pip list` is now almost empty. That is the whole idea.

```bash
deactivate
source .venv/bin/activate       # back to the real project venv
```

> Windows / WSL: students on WSL use `source .venv/bin/activate` like
> everyone else. Only native PowerShell uses
> `.venv\Scripts\Activate.ps1` — if someone is there, move them to WSL.

Clean up at the end of class: delete the `.venv-demo` folder (`rm -r .venv-demo`).
> Say the folder name out loud as you type it — a delete command with the
> wrong path typed in front of 40 people is a bad way to learn this lesson.

---

## 3 · pip and pinning (6 min)

```bash
cat module-06/requirements.txt
pip install -r module-06/requirements.txt
pip list | grep -iE "yaml|dotenv"
```

Expect:

```
python-dotenv            1.0.1
PyYAML                   6.0.2
```

Then the freeze-vs-hand-written point:

```bash
pip freeze | head
```

`pip freeze` dumps everything including things you never asked for.
Fine for locking a deploy, bad as the file humans edit.

---

## 4 · The problem with the starter (4 min)

```bash
python3 module-06/starter/etl.py
```

Expect: 20 rows read, 14 kept, 6 dropped, **BDT 9592.00**.

Now ask the room: point it at a different file. Watch them realise the
only way is to open the file and edit line 29. Then:

```bash
sed -n '25,35p' module-06/starter/etl.py
```

That block is what we are deleting today.

---

## 5 · .env and secrets (6 min)

```bash
cat module-06/.env.example
cp module-06/.env.example module-06/.env
git status
```

**The money moment.** `git status` does not list `module-06/.env`,
because `.gitignore` has it. Show why that line exists:

```bash
grep -A3 secrets .gitignore
```

Say out loud: the example file is committed, the real one never is. A
leaked key in git history stays in git history even after you delete
the file.

---

## 6 · argparse (8 min)

```bash
python3 module-06/solution/etl.py --help
python3 module-06/solution/etl.py --version
python3 module-06/solution/etl.py --log-level SHOUT
```

The third one fails on purpose:

```
etl.py: error: argument --log-level: invalid choice: 'SHOUT'
                (choose from 'DEBUG', 'INFO', 'WARNING', 'ERROR')
```

Nobody wrote that message. `choices=` did. That is what argparse buys
you.

---

## 7 · The lab payoff (10 min)

```bash
python3 module-06/solution/etl.py
```

Expect: kept 14, dropped 6, **BDT 9592.00**, and
`wrote 14 rows to module-06/output/clean.csv`.

```bash
head -3 module-06/output/clean.csv
wc -l module-06/output/clean.csv        # expect 15 (14 rows + header)
```

Now the same code, different behaviour, nothing edited:

```bash
python3 module-06/solution/etl.py \
    --source module-06/data/sales_dirty.csv \
    --dest module-06/output/clean.csv \
    --log-level DEBUG
```

Stop on these lines and read them aloud:

```
DEBUG    API key: sk-demo...3f9a
DEBUG    --- settings, and where each one came from ---
DEBUG        log_level    DEBUG            <- command line
DEBUG        source       ...              <- config.yaml
```

Two lessons in four lines: the key is masked, and every setting says
which layer it came from.

---

## 8 · Precedence, proved live (5 min)

Change nothing but the environment:

```bash
THELAGARI_LOG_LEVEL=DEBUG python3 module-06/solution/etl.py | head -8
```

`log_level` now says `<- env (THELAGARI_LOG_LEVEL)`.

Then add the flag back and watch the flag win:

```bash
THELAGARI_LOG_LEVEL=WARNING python3 module-06/solution/etl.py --log-level DEBUG | head -8
```

Still `<- command line`. The order is:

```
defaults  <  config.yaml  <  .env / environment  <  CLI flags
```

---

## 9 · Two more flags (4 min)

```bash
python3 module-06/solution/etl.py --min-amount 500 --dry-run
```

Expect: kept 8, dropped 6, **skipped 6**, BDT 7756.25, and
`dry run — nothing written`.

Check the file was really left alone:

```bash
wc -l module-06/output/clean.csv        # still 15, not 9
```

---

## 10 · Exit codes (3 min)

```bash
python3 module-06/solution/etl.py > /dev/null 2>&1 ; echo $?
```

Expect `1` — it ran, but rows were dropped.

```bash
python3 module-06/solution/etl.py --log-level SHOUT > /dev/null 2>&1 ; echo $?
```

Expect `2` — you called it wrong.

A scheduler reads that number. `print("error")` and exit 0 means a
broken job is reported as a successful one, every night, until someone
checks the data by hand.

---

## 11 · Wrap and assign (2 min)

```bash
cat module-06/assignments/module-06.md
```

Assignment is due before Class 2. Three levels, same rule as always:
Level 1 is the pass mark.

---

## If something breaks

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: yaml` | venv not active, or `pip install -r module-06/requirements.txt` not run |
| `No such file or directory: module-06/...` | you are not at the top of the repo — `cd ~/de-bootcamp/ostad-de-bootcamp` |
| `.env` shows up in `git status` | `git pull` again; the `.gitignore` line is new this week |
| `source: command not found` | you are in PowerShell, not Ubuntu |
| Script seems to hang for a second | that is the retry backoff from Module 5, 0.2s + 0.4s |
