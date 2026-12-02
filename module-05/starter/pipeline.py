#!/usr/bin/env python3
"""
Class 9 - Lab (starter)

In Module 4 we worked with a clean file. Real files are never clean.
Today's file has 20 rows, and 6 of them are broken - each for a different
reason.

Today's pipeline has three rules:

  1. One broken row must NOT stop the whole program
  2. Every broken row is written to a log file - with line number and reason
  3. At the end it prints a summary instead of crashing

Run it (from the repo's main folder):

    python3 module-05/starter/pipeline.py

Fill in the places marked TODO. Do one step at a time, and run the file
after every step. The file runs from the start - it just does nothing yet.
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


# ---------- Step 1: make your own exceptions ----------
# Why our own? "ValueError" does not tell us if the problem is in the DATA
# or in our CODE. A clear name lets `except` catch exactly the right thing.
#
# Hint:
#   class BadRecordError(Exception):
#       """This row cannot be used."""
#
#   class MissingFieldError(BadRecordError): ...
#   class BadValueError(BadRecordError): ...
#   class TransientError(Exception): ...

# TODO - write the four classes above here.
# Until you do, these placeholder lines keep the file running.
# Delete them when your own classes are written.
BadRecordError = ValueError
TransientError = OSError


# ---------- Step 2: logging setup ----------
def setup_logging():
    """Full detail in the file, only the important lines on screen.

    Hint:
        os.makedirs(OUTDIR, exist_ok=True)
        logger = logging.getLogger("thelagari")
        logger.setLevel(logging.DEBUG)
        logger.handlers.clear()

        fmt = logging.Formatter("%(asctime)s  %(levelname)-8s  %(message)s",
                                datefmt="%Y-%m-%d %H:%M:%S")

        to_file = logging.FileHandler(LOGFILE, mode="w", encoding="utf-8")
        to_file.setLevel(logging.DEBUG)
        to_file.setFormatter(fmt)

        to_screen = logging.StreamHandler()
        to_screen.setLevel(logging.WARNING)
        to_screen.setFormatter(logging.Formatter("   %(levelname)s  %(message)s"))

        logger.addHandler(to_file)
        logger.addHandler(to_screen)
        return logger

    Why two different levels? The file keeps everything - useful later when
    you search for a problem. The screen shows only what you must see now,
    otherwise the important lines get lost.
    """
    # TODO
    os.makedirs(OUTDIR, exist_ok=True)
    return logging.getLogger("thelagari")


log = setup_logging()


# ---------- Step 3: retry with exponential backoff ----------
FLAKY = False                          # set this to True in Step 3
_attempts_so_far = {"count": 0}        # only for the demo - not in real code


def open_source(path):
    """Try to read the file. With FLAKY = True, the first two tries fail.

    In real life this is an API call or a database connection, which
    sometimes fails for a moment and then works again.
    """
    _attempts_so_far["count"] = _attempts_so_far["count"] + 1
    if FLAKY and _attempts_so_far["count"] <= 2:
        raise TransientError("could not reach the source")

    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


def with_retry(func, path, tries=4, base=0.2):
    """If it fails, try again - and wait twice as long each time.

    Hint:
        for attempt in range(1, tries + 1):
            try:
                return func(path)
            except TransientError as err:
                if attempt == tries:
                    log.critical(...)
                    raise
                wait = base * (2 ** (attempt - 1))
                log.warning(...)
                time.sleep(wait)

    Why double the wait, not the same wait? The server is already
    struggling. Hitting it again and again at the same speed makes it worse.
    """
    # TODO
    return func(path)


# ---------- Step 4: check one row ----------
def parse_row(row):
    """If the row is good, return a dictionary. If not, raise BadRecordError.

    What to check:
      - exactly 8 columns?               -> MissingFieldError
      - order_id empty?                  -> MissingFieldError
      - date in YYYY-MM-DD format?       -> BadValueError
      - quantity a number, and above 0?  -> BadValueError
      - amount a number?                 -> BadValueError

    Hint - checking the date:
        try:
            date.fromisoformat(rec["order_date"])
        except ValueError as err:
            raise BadValueError(f"bad date: {rec['order_date']!r}") from err

    Look at `from err`. It keeps the original error, so the traceback
    shows both: your message AND the real cause.
    """
    # TODO
    return {}


def main():
    log.info("Pipeline started - source: %s", PATH)

    rows = with_retry(open_source, PATH)
    header, data_rows = rows[0], rows[1:]

    records = []
    failures = []
    seen = 0

    for offset, row in enumerate(data_rows):
        line_no = offset + 2               # the header is line 1

        # ---------- Step 5: try / except / else / finally ----------
        # Hint:
        #   try:
        #       records.append(parse_row(row))
        #   except BadRecordError as err:
        #       failures.append((line_no, type(err).__name__, str(err)))
        #       log.error("Line %d skipped - %s: %s", line_no, type(err).__name__, err)
        #   except Exception as err:
        #       failures.append((line_no, type(err).__name__, str(err)))
        #       log.exception("Line %d - unexpected problem", line_no)
        #   else:
        #       log.debug("Line %d OK", line_no)
        #   finally:
        #       seen = seen + 1
        #
        # When does else run?    Only when try had NO error.
        # When does finally run? ALWAYS.

        # TODO
        pass

    # ---------- Step 6: totals ----------
    # Hint: the same pattern from Module 4
    #   totals[key] = round(totals.get(key, 0.0) + rec["amount"], 2)
    totals = {}

    # TODO

    grand = round(sum(totals.values()), 2)

    # ---------- Step 7: summary ----------
    print()
    print("=" * 60)
    print("  ThelaGari pipeline - summary")
    print("=" * 60)
    print(f"  Total rows    : {len(data_rows)}")
    print(f"  Good rows     : {len(records)}")
    print(f"  Skipped rows  : {len(failures)}")
    print(f"  Total amount  : Tk {grand:.2f}")
    print()

    # TODO: print the skipped rows
    # TODO: print the totals by payment

    print(f"  Full log: {LOGFILE}")
    print("=" * 60)

    # failures -> exit code 1. Not a crash, but not silent either.
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())


# ---------- Check your answer ----------
#   Total rows 20  ·  Good 14  ·  Skipped 6
#   Total amount Tk 9592.00
#
#   The six skipped rows:
#     line  5  quantity is not a number: 'three'
#     line  8  order_id is empty
#     line 10  expected 8 columns, got 7
#     line 13  quantity is zero or negative: -2
#     line 15  bad date: '08/11/2026'
#     line 17  amount is not a number: 'N/A'
#
# ---------- One question when you finish ----------
# Is 'rocket' in the totals-by-payment list?
# If not - why not? And is that a problem?
# (We discuss the answer in class)
