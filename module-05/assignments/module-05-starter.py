#!/usr/bin/env python3
"""
Module 5 assignment - starter

This file runs from the start - it prints zeros. Fill in the TODOs one by
one and run the file after each TODO.

Run it (from the repo's main folder):

    python3 module-05/assignments/module-05-starter.py

When you move it to your own repo, change PATH and OUTDIR.
"""

import csv
import logging
import os
from abc import ABC, abstractmethod
from datetime import date

PATH = os.path.join("module-05", "data", "sales_week3_dirty.csv")
OUTDIR = os.path.join("module-05", "output", "assignment")

COLUMNS = ["order_id", "order_date", "customer_name", "item_name",
           "quantity", "amount", "payment", "status"]
PAYMENTS = {"bkash", "nagad", "rocket", "card", "cash on delivery"}


# ========== Exceptions ==========
class BadRecordError(Exception):
    """This row cannot be used."""


# TODO - add MissingFieldError, BadValueError and DuplicateOrderError,
#        all three as children of BadRecordError.


# ========== Logging ==========
def setup_logging():
    """TODO - two handlers, like Class 9:
         file   -> OUTDIR/pipeline.log, level DEBUG
         screen -> level WARNING
    """
    os.makedirs(OUTDIR, exist_ok=True)
    return logging.getLogger("thelagari.assignment")


log = setup_logging()


# ========== LEVEL 1 ==========
def parse_row(row, seen_ids):
    """Return a clean dictionary, or raise a BadRecordError child.

    TODO - apply every rule in the table in module-05.md, in this order:
      1. 8 columns                    -> MissingFieldError
      2. order_id not empty           -> MissingFieldError
      3. customer_name not empty      -> MissingFieldError
      4. order_id not in seen_ids     -> DuplicateOrderError
      5. real date                    -> BadValueError
      6. quantity whole number > 0    -> BadValueError
      7. amount is a number           -> BadValueError
      8. payment in PAYMENTS          -> BadValueError
    """
    return {}


def level_1():
    with open(PATH, encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    data_rows = rows[1:]

    records = []
    rejected = []          # (line_no, error_type, reason)
    seen_ids = set()

    for line_no, row in enumerate(data_rows, start=2):
        # TODO - try / except BadRecordError / else
        #   except: add to rejected, log.error(...) with line number and reason
        #   else:   add to records, and add the order_id to seen_ids
        pass

    # TODO - write `rejected` to OUTDIR/rejected.csv

    # TODO - sales totals by payment, NOT counting status == "cancelled"
    totals = {}
    grand = round(sum(totals.values()), 2)

    print("=" * 60)
    print("  Level 1 - ThelaGari week 3")
    print("=" * 60)
    print(f"  Total rows     : {len(data_rows)}")
    print(f"  Good rows      : {len(records)}")
    print(f"  Rejected rows  : {len(rejected)}")
    print(f"  Sales amount   : Tk {grand:.2f}")
    # TODO - print the rejected rows, the totals by payment,
    #        and the failure rate with a warning above 5%
    print("=" * 60)
    return grand


# ========== LEVEL 2 ==========
class Extractor(ABC):
    def __init__(self, source):
        self.source = source
        self.rows_read = 0

    @abstractmethod
    def extract(self):
        """Return a list of (line_no, row) pairs."""


# TODO - write Transformer(ABC) and Loader(ABC) the same way.
#        Transformer.__init__ makes self.rejected = []
#        Loader.__init__ keeps self.target and self.rows_written = 0


# TODO - write CsvExtractor(Extractor)
# TODO - write WeekTransformer(Transformer)  (remember super().__init__())
# TODO - write CsvLoader(Loader) and RejectLoader(Loader)


class Pipeline:
    def __init__(self, extractor, transformer, loaders, reject_loader):
        self.extractor = extractor
        self.transformer = transformer
        self.loaders = loaders
        self.reject_loader = reject_loader

    def run(self):
        """TODO - extract, transform, load each loader, load the rejects."""
        return []


def level_2():
    # TODO - when your classes are ready, build and run the Pipeline here:
    #
    # pipeline = Pipeline(
    #     extractor=CsvExtractor(PATH),
    #     transformer=WeekTransformer(),
    #     loaders=[CsvLoader(os.path.join(OUTDIR, "orders_week3_clean.csv"))],
    #     reject_loader=RejectLoader(os.path.join(OUTDIR, "rejected.csv")),
    # )
    # records = pipeline.run()
    print("Level 2 - not done yet")


if __name__ == "__main__":
    level_1()
    print()
    level_2()


# ---------- Check yourself ----------
#   Total 30 · Good 22 (2 cancelled) · Rejected 8 · Sales Tk 19564.25
#   Rejected lines: 4, 7, 9, 12, 16, 20, 25, 28
#   Failure rate 26.7% -> above the 5% limit
