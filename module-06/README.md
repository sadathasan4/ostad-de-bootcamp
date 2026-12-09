# Module 6 — Environments, Config & CLI Tools

**Class 1** · venv · pip & pinning · `.env` and secrets · YAML config · `argparse`

> From Module 6 the written materials are in English, as the batch
> asked. Classes are still taught in Bangla.

---

## The one idea

For five modules you edited code to change behaviour. From today you
edit **settings** to change behaviour, and the code stops moving.

That is the difference between a script and a tool. A script is
something you run. A tool is something someone else can run.

---

## Files

```
module-06/
  README.md          this
  RUN_SHEET.md       exact commands for the live class
  requirements.txt   pinned dependencies
  config.yaml        default settings (committed)
  .env.example       which secrets exist (committed — values never)
  data/
    sales_dirty.csv  the Module 5 file, 20 rows, 6 broken
    sales_week3.csv  assignment data, 24 rows, 6 broken, 1 cancelled
  starter/etl.py     works, but hard-coded — you fix it in the lab
  solution/etl.py    the finished config-driven CLI
  solution/EXPECTED_OUTPUT.txt
  assignments/       the assignment, a starter, and instructor answers
  project/           Project 1 — the CSV cleaning CLI tool
    PROJECT_BRIEF.md the spec, the rubric, and the self-check numbers
    README.md        the reference README — the standard yours must match
    clean_retail.py  reference solution: the CLI
    rules.py         reference solution: what good data is
    outputs.py       reference solution: the four output files
    tests/           20 tests that run in 4 ms
    starter/         scaffold to copy into your own repo
```

---

## Class 2 — Project 1

`project/PROJECT_BRIEF.md` is the full spec. One messy retail CSV in,
four files out — clean rows, rejected rows with reasons, a log, and a
JSON summary — packaged as a documented GitHub repository.

```bash
cd module-06/project
pip install -r requirements.txt
python clean_retail.py
python -m unittest discover -s tests -v
```

Expect **325 = 280 + 45**, balanced, and a clean total of
**BDT 259,241.25**.

---

## Setup

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
git pull
source .venv/bin/activate
pip install -r module-06/requirements.txt
```

You have been typing `source .venv/bin/activate` since Module 1
without being told what it does. Today you find out.

---

## The lab

Turn `starter/etl.py` into `solution/etl.py`: five TODOs, running the
script after each one.

```bash
python3 module-06/starter/etl.py           # works, hard-coded
python3 module-06/solution/etl.py --help   # the finished interface
```

The target:

```bash
python3 module-06/solution/etl.py \
    --source module-06/data/sales_dirty.csv \
    --dest module-06/output/clean.csv \
    --log-level DEBUG
```

Expect 20 rows read, 14 kept, 6 dropped, **BDT 9592.00** — the same
total as Module 5, because the logic did not change. Only the way you
talk to it did.

---

## The rule worth memorising

```
built-in defaults  <  config.yaml  <  .env / environment  <  CLI flags
```

Read it right to left: the flag wins because the flag is what the
person typing right now actually asked for. The default is last
because nobody chose it.

Run with `--log-level DEBUG` and the tool tells you which layer each
setting came from:

```
DEBUG    log_level    DEBUG                       <- command line
DEBUG    source       module-06/data/...csv       <- config.yaml
```

That one log line answers "why is it reading the wrong file?" in ten
seconds. Without it, twenty minutes.

---

## Secrets — the short version

| Do | Don't |
|---|---|
| Commit `.env.example` with the key *names* | Commit `.env` |
| Read secrets from the environment | Type them into `config.yaml` |
| Log `sk-demo...3f9a` | Log the whole key |
| Check `git status` before committing | Assume `.gitignore` covers it |

A key pushed to a public repo is found by automated scanners within
minutes. Deleting the file afterwards does not remove it from git
history — the key has to be rotated. That is a bad afternoon, and it
starts with one careless `git add .`.

---

## Exit codes

| Code | Means |
|---|---|
| 0 | ran, nothing wrong |
| 1 | ran, but something was wrong |
| 2 | you called it wrong |

Schedulers read that number, not your `print` statements. A pipeline
that prints "ERROR" and exits 0 is reported as successful every night
until a human notices the data is wrong.

---

## Assignment

`assignments/module-06.md` — three levels, due before Class 2. Level 2
is full marks.
