#!/usr/bin/env python3
"""
Module 5 assignment - ANSWERS

Look at this only after you have tried yourself.

Run it (from the repo's main folder):

    python3 module-05/assignments/module-05-answers.py
"""

import csv
import json
import logging
import os
import time
from abc import ABC, abstractmethod
from datetime import date

PATH = os.path.join("module-05", "data", "sales_week3_dirty.csv")
OUTDIR = os.path.join("module-05", "output", "assignment")

COLUMNS = ["order_id", "order_date", "customer_name", "item_name",
           "quantity", "amount", "payment", "status"]
PAYMENTS = {"bkash", "nagad", "rocket", "card", "cash on delivery"}


# =====================================================================
#  Exceptions
# =====================================================================
class BadRecordError(Exception):
    """This row cannot be used."""


class MissingFieldError(BadRecordError):
    """Wrong number of columns, or a required column is empty."""


class BadValueError(BadRecordError):
    """The column is there, but the value makes no sense."""


class DuplicateOrderError(BadRecordError):
    """This order_id was already seen earlier in the file."""


class TransientError(Exception):
    """A temporary problem - trying again may work."""


# =====================================================================
#  Logging
# =====================================================================
def setup_logging(filename):
    os.makedirs(OUTDIR, exist_ok=True)
    logger = logging.getLogger("thelagari.assignment")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()

    to_file = logging.FileHandler(os.path.join(OUTDIR, filename),
                                  mode="w", encoding="utf-8")
    to_file.setLevel(logging.DEBUG)
    to_file.setFormatter(logging.Formatter(
        "%(asctime)s  %(levelname)-8s  %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))

    to_screen = logging.StreamHandler()
    to_screen.setLevel(logging.WARNING)
    to_screen.setFormatter(logging.Formatter("   %(levelname)s  %(message)s"))

    logger.addHandler(to_file)
    logger.addHandler(to_screen)
    return logger


log = setup_logging("level1.log")


# =====================================================================
#  Checking one row (shared by Level 1 and Level 2)
# =====================================================================
def parse_row(row, seen_ids):
    """Return a clean dictionary, or raise a BadRecordError.

    seen_ids is a set of order_ids already accepted - for the duplicate check.
    """
    if len(row) != len(COLUMNS):
        raise MissingFieldError(f"expected {len(COLUMNS)} columns, got {len(row)}")

    rec = {}
    for name, value in zip(COLUMNS, row):
        rec[name] = value.strip()

    if not rec["order_id"]:
        raise MissingFieldError("order_id is empty")
    if not rec["customer_name"]:
        raise MissingFieldError("customer_name is empty")
    if rec["order_id"] in seen_ids:
        raise DuplicateOrderError(f"order_id {rec['order_id']} appears twice")

    try:
        date.fromisoformat(rec["order_date"])
    except ValueError as err:
        raise BadValueError(f"bad date: {rec['order_date']!r}") from err

    try:
        rec["quantity"] = int(rec["quantity"])
    except ValueError as err:
        raise BadValueError(f"quantity is not a whole number: {rec['quantity']!r}") from err
    if rec["quantity"] <= 0:
        raise BadValueError(f"quantity is zero or negative: {rec['quantity']}")

    try:
        rec["amount"] = float(rec["amount"])
    except ValueError as err:
        raise BadValueError(f"amount is not a number: {rec['amount']!r}") from err

    rec["payment"] = rec["payment"].lower()
    if rec["payment"] not in PAYMENTS:
        raise BadValueError(f"unknown payment method: {rec['payment']!r}")

    return rec


def print_summary(title, total, records, rejected):
    """Shared printing, so Level 1 and Level 2 look the same."""
    sales = [r for r in records if r["status"] != "cancelled"]
    cancelled = len(records) - len(sales)

    totals = {}
    for rec in sales:
        totals[rec["payment"]] = round(totals.get(rec["payment"], 0.0) + rec["amount"], 2)
    grand = round(sum(totals.values()), 2)

    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)
    print(f"  Total rows     : {total}")
    print(f"  Good rows      : {len(records)}  (of which cancelled: {cancelled})")
    print(f"  Rejected rows  : {len(rejected)}")
    print(f"  Sales amount   : Tk {grand:.2f}   (cancelled not counted)")
    print()
    print("  Rejected")
    for line_no, kind, why in rejected:
        print(f"    line {line_no:>3}  {kind:<20} {why}")
    print()
    print("  Sales by payment")
    for name in sorted(totals):
        print(f"    {name:<18} Tk {totals[name]:.2f}")
    print()
    rate = len(rejected) / total
    flag = "ABOVE LIMIT - check before publishing" if rate > 0.05 else "ok"
    print(f"  Failure rate   : {rate:.1%}  (limit 5%) -> {flag}")
    print("=" * 60)
    return grand


def write_rejected(path, rejected):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["line_no", "error_type", "reason"])
        for item in rejected:
            writer.writerow(item)


# =====================================================================
#  LEVEL 1 - Class 9: functions + exceptions + logging
# =====================================================================
def level_1():
    with open(PATH, encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    data_rows = rows[1:]

    records, rejected, seen_ids = [], [], set()
    log.info("Level 1 started - %d rows", len(data_rows))

    for line_no, row in enumerate(data_rows, start=2):
        try:
            rec = parse_row(row, seen_ids)
        except BadRecordError as err:
            rejected.append((line_no, type(err).__name__, str(err)))
            log.error("Line %d rejected - %s: %s", line_no, type(err).__name__, err)
        else:
            records.append(rec)
            seen_ids.add(rec["order_id"])
            log.debug("Line %d OK", line_no)

    write_rejected(os.path.join(OUTDIR, "rejected_level1.csv"), rejected)
    log.info("Level 1 finished - good %d, rejected %d", len(records), len(rejected))
    return print_summary("Level 1 - ThelaGari week 3", len(data_rows), records, rejected)


# =====================================================================
#  LEVEL 2 - Class 10: the same job, built from classes
# =====================================================================
class Extractor(ABC):
    def __init__(self, source):
        self.source = source
        self.rows_read = 0

    @abstractmethod
    def extract(self):
        """Return a list of (line_no, row) pairs."""


class Transformer(ABC):
    def __init__(self):
        self.rejected = []

    @abstractmethod
    def transform(self, rows):
        """Return a list of clean dictionaries."""


class Loader(ABC):
    def __init__(self, target):
        self.target = target
        self.rows_written = 0

    @abstractmethod
    def load(self, records):
        """Write the records somewhere."""


class CsvExtractor(Extractor):
    def extract(self):
        with open(self.source, encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh))
        data = []
        for offset, row in enumerate(rows[1:]):
            data.append((offset + 2, row))
        self.rows_read = len(data)
        log.info("CsvExtractor read %d rows", self.rows_read)
        return data


class WeekTransformer(Transformer):
    def __init__(self):
        super().__init__()
        self.seen_ids = set()          # the object remembers ids between rows

    def transform(self, rows):
        good = []
        for line_no, row in rows:
            try:
                rec = parse_row(row, self.seen_ids)
            except BadRecordError as err:
                self.rejected.append((line_no, type(err).__name__, str(err)))
                log.error("Line %d rejected - %s: %s", line_no, type(err).__name__, err)
            else:
                good.append(rec)
                self.seen_ids.add(rec["order_id"])
        return good


class CsvLoader(Loader):
    def load(self, records):
        with open(self.target, "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(records)
        self.rows_written = len(records)


class RejectLoader(Loader):
    def load(self, records):
        write_rejected(self.target, records)
        self.rows_written = len(records)


class Pipeline:
    def __init__(self, extractor, transformer, loaders, reject_loader):
        self.extractor = extractor
        self.transformer = transformer
        self.loaders = loaders
        self.reject_loader = reject_loader

    def run(self):
        rows = self.extractor.extract()
        records = self.transformer.transform(rows)
        for loader in self.loaders:
            loader.load(records)
        self.reject_loader.load(self.transformer.rejected)
        return records


def level_2():
    global log
    log = setup_logging("level2.log")

    pipeline = Pipeline(
        extractor=CsvExtractor(PATH),
        transformer=WeekTransformer(),
        loaders=[CsvLoader(os.path.join(OUTDIR, "orders_week3_clean.csv"))],
        reject_loader=RejectLoader(os.path.join(OUTDIR, "rejected_level2.csv")),
    )
    records = pipeline.run()
    grand = print_summary("Level 2 - same job, built from classes",
                          pipeline.extractor.rows_read, records,
                          pipeline.transformer.rejected)
    for loader in pipeline.loaders + [pipeline.reject_loader]:
        print(f"  {type(loader).__name__:<12} {loader.rows_written:>3} rows -> {loader.target}")
    return grand


# =====================================================================
#  LEVEL 3 - for the fast ones: retry + a new loader, nothing else changed
# =====================================================================
class FlakyCsvExtractor(CsvExtractor):
    """Fails the first `fail_times` calls - pretends to be a shaky network drive."""

    def __init__(self, source, fail_times=2):
        super().__init__(source)
        self.fail_times = fail_times
        self.calls = 0

    def extract(self):
        self.calls = self.calls + 1
        if self.calls <= self.fail_times:
            raise TransientError("network drive not available")
        return super().extract()


class RetryingExtractor(Extractor):
    """Wraps ANY extractor (composition) and retries it with exponential backoff."""

    def __init__(self, inner, tries=4, base=0.1):
        super().__init__(inner.source)
        self.inner = inner
        self.tries = tries
        self.base = base

    def extract(self):
        for attempt in range(1, self.tries + 1):
            try:
                data = self.inner.extract()
                self.rows_read = self.inner.rows_read
                return data
            except TransientError as err:
                if attempt == self.tries:
                    log.critical("Gave up after %d tries", self.tries)
                    raise
                wait = self.base * (2 ** (attempt - 1))
                log.warning("Attempt %d failed (%s) - retrying in %.1f s", attempt, err, wait)
                time.sleep(wait)


class JsonLoader(Loader):
    def load(self, records):
        with open(self.target, "w", encoding="utf-8") as fh:
            json.dump(records, fh, indent=2, ensure_ascii=False)
        self.rows_written = len(records)


def level_3():
    global log
    log = setup_logging("level3.log")

    pipeline = Pipeline(
        extractor=RetryingExtractor(FlakyCsvExtractor(PATH, fail_times=2)),
        transformer=WeekTransformer(),
        loaders=[CsvLoader(os.path.join(OUTDIR, "orders_week3_clean.csv")),
                 JsonLoader(os.path.join(OUTDIR, "orders_week3_clean.json"))],
        reject_loader=RejectLoader(os.path.join(OUTDIR, "rejected_level3.csv")),
    )
    records = pipeline.run()
    print(f"  Level 3: {pipeline.extractor.rows_read} rows read after "
          f"{pipeline.extractor.inner.calls} attempts, {len(records)} good rows")
    for loader in pipeline.loaders:
        print(f"  {type(loader).__name__:<12} {loader.rows_written:>3} rows -> {loader.target}")


if __name__ == "__main__":
    g1 = level_1()
    print()
    g2 = level_2()
    assert g1 == g2, "Level 1 and Level 2 must give the same total"
    print()
    level_3()
