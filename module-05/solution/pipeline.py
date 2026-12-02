#!/usr/bin/env python3
"""
Class 9 - Lab solution

Run a pipeline over a dirty CSV file. Broken rows are written to the log,
the good rows keep going, and at the end we print a summary.

Run it (from the repo's main folder):

    python3 module-05/solution/pipeline.py
"""

import csv
import logging
import os
import time
from datetime import date

PATH = os.path.join("module-05", "data", "sales_dirty.csv")
OUTDIR = os.path.join("module-05", "output")
LOGFILE = os.path.join(OUTDIR, "pipeline.log")

COLUMNS = ["order_id", "order_date", "customer_name", "item_name",
           "quantity", "amount", "payment", "status"]


# ---------- Our own exceptions ----------
# Why our own? "ValueError" does not tell us if the problem is in the DATA
# or in our CODE. A clear name lets `except` catch exactly the right thing.
class BadRecordError(Exception):
    """This row cannot be used. The message says why."""


class MissingFieldError(BadRecordError):
    """Wrong number of columns, or a required column is empty."""


class BadValueError(BadRecordError):
    """The column is there, but the value inside makes no sense."""


class TransientError(Exception):
    """A temporary problem. Trying again later may work."""


# ---------- Logging setup ----------
def setup_logging():
    """Same log, two places: full detail in the file, only important lines on screen."""
    os.makedirs(OUTDIR, exist_ok=True)

    logger = logging.getLogger("thelagari")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()          # so lines are not printed twice if we run again

    fmt = logging.Formatter("%(asctime)s  %(levelname)-8s  %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")

    to_file = logging.FileHandler(LOGFILE, mode="w", encoding="utf-8")
    to_file.setLevel(logging.DEBUG)          # the file keeps EVERYTHING
    to_file.setFormatter(fmt)

    to_screen = logging.StreamHandler()
    to_screen.setLevel(logging.WARNING)      # the screen shows WARNING and above only
    to_screen.setFormatter(logging.Formatter("   %(levelname)s  %(message)s"))

    logger.addHandler(to_file)
    logger.addHandler(to_screen)
    return logger


log = setup_logging()


# ---------- Retry with exponential backoff ----------
_attempts_so_far = {"count": 0}          # only for the demo - not in real code


def open_source(path):
    """Try to read the file. The first two tries fail on purpose.

    In real life this is an API call or a database connection, which
    sometimes fails for a moment and then works again.
    """
    _attempts_so_far["count"] = _attempts_so_far["count"] + 1
    if _attempts_so_far["count"] <= 2:
        raise TransientError("could not reach the source")

    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


def with_retry(func, path, tries=4, base=0.2):
    """If it fails, try again - and wait twice as long each time.

    Waits: 0.2s -> 0.4s -> 0.8s. This is called exponential backoff.
    Why double? The server is already struggling. Hitting it again and
    again at the same speed only makes it worse.
    """
    for attempt in range(1, tries + 1):
        try:
            return func(path)
        except TransientError as err:
            if attempt == tries:
                log.critical("Still failing after %d tries - stopping", tries)
                raise
            wait = base * (2 ** (attempt - 1))
            log.warning("Attempt %d failed (%s) - retrying in %.1f seconds",
                        attempt, err, wait)
            time.sleep(wait)


# ---------- Check one row ----------
def parse_row(row):
    """Turn one row into a dictionary, or raise a BadRecordError."""
    if len(row) != len(COLUMNS):
        raise MissingFieldError(
            f"expected {len(COLUMNS)} columns, got {len(row)}")

    rec = {}
    for name, value in zip(COLUMNS, row):
        rec[name] = value.strip()

    if not rec["order_id"]:
        raise MissingFieldError("order_id is empty")

    try:
        date.fromisoformat(rec["order_date"])
    except ValueError as err:
        # 'from err' keeps the original error attached - we do not lose it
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


def main():
    log.info("Pipeline started - source: %s", PATH)

    rows = with_retry(open_source, PATH)
    header, data_rows = rows[0], rows[1:]
    log.info("Header columns: %s", ", ".join(header))
    log.info("File read - %d rows (without header)", len(data_rows))

    records = []
    failures = []
    seen = 0

    for offset, row in enumerate(data_rows):
        line_no = offset + 2                 # the header is line 1
        try:
            records.append(parse_row(row))
        except BadRecordError as err:
            failures.append((line_no, type(err).__name__, str(err)))
            log.error("Line %d skipped - %s: %s", line_no, type(err).__name__, err)
        except Exception as err:
            # a problem we did not expect - it still must not stop the pipeline
            failures.append((line_no, type(err).__name__, str(err)))
            log.exception("Line %d - unexpected problem", line_no)
        else:
            # else runs ONLY when try had no error
            log.debug("Line %d OK", line_no)
        finally:
            # finally ALWAYS runs - good row or bad row
            seen = seen + 1

    # seen must always equal the number of rows - no row may disappear
    if seen != len(data_rows):
        log.critical("Count mismatch: saw %d, expected %d", seen, len(data_rows))

    totals = {}
    for rec in records:
        key = rec["payment"]
        totals[key] = round(totals.get(key, 0.0) + rec["amount"], 2)

    grand = round(sum(totals.values()), 2)

    log.info("Finished - good %d, skipped %d, total Tk %.2f",
             len(records), len(failures), grand)

    # ---------- Summary ----------
    print()
    print("=" * 60)
    print("  ThelaGari pipeline - summary")
    print("=" * 60)
    print(f"  Total rows    : {len(data_rows)}")
    print(f"  Good rows     : {len(records)}")
    print(f"  Skipped rows  : {len(failures)}")
    print(f"  Total amount  : Tk {grand:.2f}")
    print()

    if failures:
        print("  Skipped rows")
        for line_no, kind, why in failures:
            print(f"    line {line_no:>3}  {kind:<18} {why}")
        print()

    print("  Totals by payment")
    for name in sorted(totals):
        print(f"    {name:<18} Tk {totals[name]:.2f}")
    print()
    print(f"  Full log: {LOGFILE}")
    print("=" * 60)

    # finish politely, no crash - but say so if something failed
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
