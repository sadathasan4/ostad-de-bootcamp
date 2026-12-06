#!/usr/bin/env python3
"""
Class 10 - Lab (starter)

The same dirty CSV from Class 9 - but now we build the pipeline from
classes:

    Extractor   -> reads the raw rows        (E)
    Transformer -> checks and cleans them    (T)
    Loader      -> writes the result         (L)
    Pipeline    -> HAS one of each and runs them in order

Run it (from the repo's main folder):

    python3 module-05/starter/oop_pipeline.py

The file runs from the start - it prints zeros. Fill in the TODOs one by
one and run again after each one. The parent classes (Extractor,
Transformer, Loader) are already written for you - read them first.
"""

import csv
import json
import logging
import os
from abc import ABC, abstractmethod
from datetime import date

SOURCE = os.path.join("module-05", "data", "sales_dirty.csv")
OUTDIR = os.path.join("module-05", "output")

COLUMNS = ["order_id", "order_date", "customer_name", "item_name",
           "quantity", "amount", "payment", "status"]


# ---------- Exceptions (same as Class 9 - already done) ----------
class BadRecordError(Exception):
    """This row cannot be used."""


class MissingFieldError(BadRecordError):
    """Wrong number of columns, or a required column is empty."""


class BadValueError(BadRecordError):
    """The column is there, but the value makes no sense."""


# ---------- Logging (already done) ----------
def setup_logging():
    os.makedirs(OUTDIR, exist_ok=True)
    logger = logging.getLogger("thelagari.oop")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()
    to_file = logging.FileHandler(os.path.join(OUTDIR, "oop_pipeline.log"),
                                  mode="w", encoding="utf-8")
    to_file.setFormatter(logging.Formatter(
        "%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"))
    logger.addHandler(to_file)
    return logger


log = setup_logging()


# =====================================================================
#  The three parent classes - the CONTRACTS (already written, just read)
# =====================================================================
class Extractor(ABC):
    """Every extractor MUST have extract(). You cannot create an Extractor
    object directly - only a child class that fills in extract()."""

    def __init__(self, source):
        self.source = source
        self.rows_read = 0

    @abstractmethod
    def extract(self):
        """Return a list of (line_no, row) pairs."""


class Transformer(ABC):
    """Every transformer MUST have transform()."""

    def __init__(self):
        self.rejected = []            # (line_no, reason) for every bad row

    @abstractmethod
    def transform(self, rows):
        """Take (line_no, row) pairs, return a list of clean dictionaries."""


class Loader(ABC):
    """Every loader MUST have load()."""

    def __init__(self, target):
        self.target = target
        self.rows_written = 0

    @abstractmethod
    def load(self, records):
        """Write the records somewhere."""


# =====================================================================
#  Step 1 - CsvExtractor
# =====================================================================
class CsvExtractor(Extractor):

    def extract(self):
        """Hint:
            with open(self.source, encoding="utf-8", newline="") as fh:
                rows = list(csv.reader(fh))

            data = []
            for offset, row in enumerate(rows[1:]):   # skip the header
                data.append((offset + 2, row))        # header is line 1

            self.rows_read = len(data)
            log.info(...)
            return data
        """
        # TODO
        return []


# =====================================================================
#  Step 2 - SalesTransformer
# =====================================================================
class SalesTransformer(Transformer):

    def parse_row(self, row):
        """Copy your Class 9 parse_row here. Two small changes:
            - add `self` as the first parameter (already done above)
            - nothing else! The body is the same.
        """
        # TODO
        return {}

    def transform(self, rows):
        """Hint:
            good = []
            for line_no, row in rows:
                try:
                    good.append(self.parse_row(row))
                except BadRecordError as err:
                    self.rejected.append((line_no, str(err)))
                    log.error("Line %d skipped - %s", line_no, err)
            return good
        """
        # TODO
        return []


# =====================================================================
#  Step 3 - CsvLoader and JsonLoader
# =====================================================================
class CsvLoader(Loader):

    def load(self, records):
        """Hint:
            os.makedirs(os.path.dirname(self.target), exist_ok=True)
            with open(self.target, "w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=COLUMNS)
                writer.writeheader()
                writer.writerows(records)
            self.rows_written = len(records)
        """
        # TODO
        pass


# TODO - write JsonLoader(Loader) yourself. Same idea as CsvLoader, but use
#        json.dump(records, fh, indent=2, ensure_ascii=False)


# =====================================================================
#  Step 4 - Pipeline (composition: it HAS the three parts)
# =====================================================================
class Pipeline:

    def __init__(self, extractor, transformer, loaders):
        self.extractor = extractor
        self.transformer = transformer
        self.loaders = loaders

    def run(self):
        """Hint - three lines of real work:
            rows = self.extractor.extract()
            records = self.transformer.transform(rows)
            for loader in self.loaders:
                loader.load(records)
            return records
        """
        # TODO
        return []

    def summary(self, records):
        """Already written - prints what happened."""
        rejected = self.transformer.rejected
        grand = round(sum(r["amount"] for r in records), 2)

        print("=" * 60)
        print("  ThelaGari OOP pipeline - summary")
        print("=" * 60)
        print(f"  Extractor     : {type(self.extractor).__name__}")
        print(f"  Transformer   : {type(self.transformer).__name__}")
        print(f"  Loaders       : {', '.join(type(l).__name__ for l in self.loaders)}")
        print()
        print(f"  Rows read     : {self.extractor.rows_read}")
        print(f"  Good rows     : {len(records)}")
        print(f"  Rejected rows : {len(rejected)}")
        print(f"  Total amount  : Tk {grand:.2f}")
        print()
        print("  Rejected")
        for line_no, why in rejected:
            print(f"    line {line_no:>3}  {why}")
        print()
        print("  Written")
        for loader in self.loaders:
            print(f"    {loader.rows_written:>3} rows -> {loader.target}")
        print("=" * 60)


def main():
    pipeline = Pipeline(
        extractor=CsvExtractor(SOURCE),
        transformer=SalesTransformer(),
        loaders=[
            CsvLoader(os.path.join(OUTDIR, "orders_clean.csv")),
            # TODO - after Step 3, add:
            # JsonLoader(os.path.join(OUTDIR, "orders_clean.json")),
        ],
    )
    records = pipeline.run()
    pipeline.summary(records)
    return 1 if pipeline.transformer.rejected else 0


if __name__ == "__main__":
    raise SystemExit(main())


# ---------- Check your answer ----------
#   Rows read 20  ·  Good 14  ·  Rejected 6  ·  Total Tk 9592.00
#   14 rows -> module-05/output/orders_clean.csv
#   14 rows -> module-05/output/orders_clean.json
#
# ---------- One question when you finish ----------
# You want to also send the clean rows to a database next month.
# Which class do you write? Which class do you NOT touch at all?
