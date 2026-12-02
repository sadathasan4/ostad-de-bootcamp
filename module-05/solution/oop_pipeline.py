#!/usr/bin/env python3
"""
Class 10 - Lab solution

The same dirty CSV from Class 9 - but now the pipeline is built from
classes:

    Extractor   -> reads the raw rows        (E)
    Transformer -> checks and cleans them    (T)
    Loader      -> writes the result         (L)
    Pipeline    -> HAS one of each and runs them in order

Run it (from the repo's main folder):

    python3 module-05/solution/oop_pipeline.py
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


# ---------- Exceptions (same as Class 9) ----------
class BadRecordError(Exception):
    """This row cannot be used."""


class MissingFieldError(BadRecordError):
    """Wrong number of columns, or a required column is empty."""


class BadValueError(BadRecordError):
    """The column is there, but the value makes no sense."""


# ---------- Logging (short version of Class 9) ----------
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
#  E - Extractor
# =====================================================================
class Extractor(ABC):
    """The CONTRACT for every extractor: it must have an extract() method.

    ABC = Abstract Base Class. You cannot make an object of Extractor
    itself - only of a child class that fills in extract().
    """

    def __init__(self, source):
        self.source = source          # where to read from
        self.rows_read = 0            # a counter every extractor keeps

    @abstractmethod
    def extract(self):
        """Return a list of (line_no, row) pairs."""


class CsvExtractor(Extractor):
    """Reads rows from a CSV file. A child of Extractor (inheritance)."""

    def extract(self):
        with open(self.source, encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh))

        data = []
        for offset, row in enumerate(rows[1:]):      # skip the header
            data.append((offset + 2, row))           # header is line 1

        self.rows_read = len(data)
        log.info("Extracted %d rows from %s", self.rows_read, self.source)
        return data


# =====================================================================
#  T - Transformer
# =====================================================================
class Transformer(ABC):
    """The contract for every transformer: it must have transform()."""

    def __init__(self):
        self.rejected = []            # (line_no, reason) for every bad row

    @abstractmethod
    def transform(self, rows):
        """Take (line_no, row) pairs, return a list of clean dictionaries."""


class SalesTransformer(Transformer):
    """Checks every sales row. Bad rows are logged and kept aside."""

    def parse_row(self, row):
        """Exactly the Class 9 parse_row - now living inside the class."""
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
            raise BadValueError(f"bad date: {rec['order_date']!r}") from err

        try:
            rec["quantity"] = int(rec["quantity"])
        except ValueError as err:
            raise BadValueError(
                f"quantity is not a number: {rec['quantity']!r}") from err

        if rec["quantity"] <= 0:
            raise BadValueError(f"quantity is zero or negative: {rec['quantity']}")

        try:
            rec["amount"] = float(rec["amount"])
        except ValueError as err:
            raise BadValueError(f"amount is not a number: {rec['amount']!r}") from err

        return rec

    def transform(self, rows):
        good = []
        for line_no, row in rows:
            try:
                good.append(self.parse_row(row))
            except BadRecordError as err:
                self.rejected.append((line_no, str(err)))
                log.error("Line %d skipped - %s", line_no, err)
        log.info("Transformed: %d good, %d rejected", len(good), len(self.rejected))
        return good


# =====================================================================
#  L - Loader
# =====================================================================
class Loader(ABC):
    """The contract for every loader: it must have load()."""

    def __init__(self, target):
        self.target = target
        self.rows_written = 0

    @abstractmethod
    def load(self, records):
        """Write the records somewhere."""


class CsvLoader(Loader):
    """Writes the clean records to a CSV file."""

    def load(self, records):
        os.makedirs(os.path.dirname(self.target), exist_ok=True)
        with open(self.target, "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(records)
        self.rows_written = len(records)
        log.info("CsvLoader wrote %d rows to %s", self.rows_written, self.target)


class JsonLoader(Loader):
    """Writes the clean records to a JSON file. Same contract, new format."""

    def load(self, records):
        os.makedirs(os.path.dirname(self.target), exist_ok=True)
        with open(self.target, "w", encoding="utf-8") as fh:
            json.dump(records, fh, indent=2, ensure_ascii=False)
        self.rows_written = len(records)
        log.info("JsonLoader wrote %d rows to %s", self.rows_written, self.target)


# =====================================================================
#  The Pipeline - built by COMPOSITION
# =====================================================================
class Pipeline:
    """A pipeline HAS an extractor, a transformer and some loaders.

    It does not care WHICH ones - any Extractor, any Transformer, any Loader
    will do. That is why we can swap CSV for JSON without touching this class.
    """

    def __init__(self, extractor, transformer, loaders):
        self.extractor = extractor
        self.transformer = transformer
        self.loaders = loaders

    def run(self):
        log.info("Pipeline started")
        rows = self.extractor.extract()
        records = self.transformer.transform(rows)
        for loader in self.loaders:
            loader.load(records)
        log.info("Pipeline finished")
        return records

    def summary(self, records):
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
            JsonLoader(os.path.join(OUTDIR, "orders_clean.json")),
        ],
    )
    records = pipeline.run()
    pipeline.summary(records)
    return 1 if pipeline.transformer.rejected else 0


if __name__ == "__main__":
    raise SystemExit(main())
