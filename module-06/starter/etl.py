#!/usr/bin/env python3
"""
ThelaGari ETL — Module 6, Class 1 (starter)

This file WORKS right now. Run it first:

    python module-06/starter/etl.py

It cleans the CSV and prints a summary, exactly like Module 5. The
problem is the block marked HARD-CODED below: to point it at a
different file you have to open the file and edit the code. That is
fine for homework and unacceptable at work.

Your job is the five TODOs. After each one, run the script again and
check it still works. Do not do all five and then run.

Needs:  pip install -r module-06/requirements.txt
"""

import csv
import logging
import os
import time
from datetime import date

VERSION = "0.1.0"

# ==================================================================
# HARD-CODED  — this whole block is what you are going to delete
# ==================================================================
SOURCE = "module-06/data/sales_dirty.csv"
DEST = "module-06/output/clean.csv"
LOG_FILE = "module-06/output/etl.log"
LOG_LEVEL = "INFO"
MIN_AMOUNT = 0.0
RETRIES = 4
# ==================================================================

COLUMNS = ["order_id", "order_date", "customer_name", "item_name",
           "quantity", "amount", "payment", "status"]

log = logging.getLogger("thelagari")


class BadRecordError(Exception):
    """This row cannot be used."""


class MissingFieldError(BadRecordError):
    """Wrong number of fields, or a required field is empty."""


class BadValueError(BadRecordError):
    """The field is there, but the value makes no sense."""


class TransientError(Exception):
    """A temporary problem. Trying again may work."""


# ------------------------------------------------------------------
# TODO 4 — secrets
#
# Write mask(secret) so a key can be logged without being readable:
#     "sk-demo-0000-not-a-real-key-3f9a"  ->  "sk-demo...3f9a"
# Return "(not set)" for an empty value, and all stars for anything
# 11 characters or shorter (too short to show any of it safely).
# ------------------------------------------------------------------
def mask(secret):
    return "???"


def setup_logging(level_name, log_file):
    folder = os.path.dirname(log_file)
    if folder:
        os.makedirs(folder, exist_ok=True)

    log.setLevel(logging.DEBUG)
    log.handlers.clear()

    fmt = logging.Formatter("%(asctime)s  %(levelname)-8s  %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")

    to_file = logging.FileHandler(log_file, mode="w", encoding="utf-8")
    to_file.setLevel(logging.DEBUG)
    to_file.setFormatter(fmt)
    log.addHandler(to_file)

    to_screen = logging.StreamHandler()
    to_screen.setLevel(getattr(logging, level_name))
    to_screen.setFormatter(logging.Formatter("   %(levelname)-8s %(message)s"))
    log.addHandler(to_screen)


_attempts = {"count": 0}


def open_source(path):
    """Fails on purpose the first two times — stands in for a flaky API."""
    _attempts["count"] = _attempts["count"] + 1
    if _attempts["count"] <= 2:
        raise TransientError("could not reach the source")

    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


def with_retry(func, path, tries, base=0.2):
    for attempt in range(1, tries + 1):
        try:
            return func(path)
        except TransientError as err:
            if attempt == tries:
                log.critical("gave up after %d attempts", tries)
                raise
            wait = base * (2 ** (attempt - 1))
            log.warning("attempt %d failed (%s) — retrying in %.1fs",
                        attempt, err, wait)
            time.sleep(wait)


def parse_row(row):
    if len(row) != len(COLUMNS):
        raise MissingFieldError(
            f"expected {len(COLUMNS)} fields, got {len(row)}")

    rec = {}
    for name, value in zip(COLUMNS, row):
        rec[name] = value.strip()

    if not rec["order_id"]:
        raise MissingFieldError("order_id is empty")

    try:
        date.fromisoformat(rec["order_date"])
    except ValueError as err:
        raise BadValueError(f"bad date: {rec['order_date']!r}") from err

    try:
        rec["quantity"] = int(rec["quantity"])
    except ValueError as err:
        raise BadValueError(f"quantity is not a number: {rec['quantity']!r}") from err

    if rec["quantity"] <= 0:
        raise BadValueError(f"quantity is zero or negative: {rec['quantity']}")

    try:
        rec["amount"] = float(rec["amount"])
    except ValueError as err:
        raise BadValueError(f"amount is not a number: {rec['amount']!r}") from err

    return rec


# ------------------------------------------------------------------
# TODO 5 — write the cleaned rows out
#
# Write write_clean(path, records): make the folder if needed, then use
# csv.DictWriter with fieldnames=COLUMNS, write the header, write every
# record. Right now the script computes the good rows and throws them
# away — an ETL with no L.
# ------------------------------------------------------------------
def write_clean(path, records):
    pass


# ------------------------------------------------------------------
# TODO 1 — the command line
#
# Write build_parser() returning an argparse.ArgumentParser with:
#     --source CSV        input file
#     --dest CSV          output file
#     --config YAML       default "module-06/config.yaml"
#     --log-level         choices DEBUG INFO WARNING ERROR
#     --min-amount TK     type=float
#     --dry-run           action="store_true"
#     --version           action="version", version="ThelaGari ETL " + VERSION
#
# Leave --source, --dest, --log-level and --min-amount with NO default.
# They must come back as None when the user did not type them, so TODO 3
# can tell "not given" apart from "given this value".
#
# Then check it:   python module-06/starter/etl.py --help
# ------------------------------------------------------------------


# ------------------------------------------------------------------
# TODO 2 — read config.yaml
#
# Write load_yaml(path) that returns {} if the file is missing, and
# otherwise returns a flat dict with the keys source, dest, log_file,
# log_level, min_amount, retries pulled out of the nested YAML.
# import yaml inside the function, and raise a clear error if PyYAML
# is not installed.
# ------------------------------------------------------------------


# ------------------------------------------------------------------
# TODO 3 — merge the layers
#
# Write resolve_settings(args) returning (settings, origin).
# Apply in this order, each one overwriting the last:
#     1. the DEFAULTS dict      -> origin "default"
#     2. load_yaml(args.config) -> origin "config.yaml"
#     3. os.environ, for THELAGARI_SOURCE, THELAGARI_DEST,
#        THELAGARI_LOG_LEVEL, THELAGARI_MIN_AMOUNT
#     4. the flags, but only where the value is not None -> "command line"
#
# Then convert min_amount to float and retries to int, because YAML and
# .env hand you text. Reject a log_level that is not a real level.
#
# The origin dict is not decoration. Logging it at DEBUG is how you
# answer "why is this thing reading the wrong file?" in ten seconds
# instead of twenty minutes.
# ------------------------------------------------------------------


def main():
    # After TODO 1 this becomes:  args = build_parser().parse_args()
    # After TODO 3:               settings, origin = resolve_settings(args)
    # and every SOURCE / DEST / LOG_LEVEL below becomes settings["..."].
    setup_logging(LOG_LEVEL, LOG_FILE)

    log.info("ThelaGari ETL %s starting", VERSION)

    if not os.path.exists(SOURCE):
        log.critical("source file not found: %s", SOURCE)
        return 1

    rows = with_retry(open_source, SOURCE, RETRIES)
    header, data_rows = rows[0], rows[1:]
    log.info("read %d rows (excluding the header)", len(data_rows))

    records = []
    failures = []
    skipped = 0

    for offset, row in enumerate(data_rows):
        line_no = offset + 2
        try:
            rec = parse_row(row)
        except BadRecordError as err:
            failures.append((line_no, type(err).__name__, str(err)))
            log.error("line %d dropped — %s: %s", line_no, type(err).__name__, err)
        else:
            if rec["amount"] < MIN_AMOUNT:
                skipped = skipped + 1
            else:
                records.append(rec)

    totals = {}
    for rec in records:
        key = rec["payment"]
        totals[key] = round(totals.get(key, 0.0) + rec["amount"], 2)
    grand = round(sum(totals.values()), 2)

    # TODO 5 turns this into a real write
    log.info("done — kept %d, dropped %d, skipped %d, total %.2f",
             len(records), len(failures), skipped, grand)

    print()
    print("=" * 60)
    print("  ThelaGari ETL — summary")
    print("=" * 60)
    print(f"  source           : {SOURCE}")
    print(f"  rows read        : {len(data_rows)}")
    print(f"  kept             : {len(records)}")
    print(f"  dropped (broken) : {len(failures)}")
    print(f"  skipped (filter) : {skipped}")
    print(f"  total            : BDT {grand:.2f}")
    print()

    if failures:
        print("  dropped rows")
        for line_no, kind, why in failures:
            print(f"    line {line_no:>3}  {kind:<18} {why}")
        print()

    print("  totals by payment method")
    for name in sorted(totals):
        print(f"    {name:<18} BDT {totals[name]:.2f}")
    print()
    print(f"  full log: {LOG_FILE}")
    print("=" * 60)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
