#!/usr/bin/env python3
"""
ক্লাস ৯ — ল্যাবের সমাধান

একটা নোংরা CSV নিয়ে pipeline চালানো। যে সারিগুলো ভাঙা, সেগুলো log-এ লিখে
রেখে বাকিগুলো নিয়ে এগিয়ে যাওয়া — আর শেষে একটা সারাংশ।

চালান:  python3 module-05/solution/pipeline.py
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


# ---------- নিজের বানানো exception ----------
class BadRecordError(Exception):
    """এই সারিটা নেওয়া যাবে না — কারণটা message-এ থাকবে।"""


class MissingFieldError(BadRecordError):
    """ঘরের সংখ্যা মেলেনি, বা জরুরি ঘর ফাঁকা।"""


class BadValueError(BadRecordError):
    """ঘর আছে, কিন্তু ভেতরের মানটা অর্থহীন।"""


class TransientError(Exception):
    """সাময়িক সমস্যা — আবার চেষ্টা করলে হয়তো হয়ে যাবে।"""


# ---------- log-এর ব্যবস্থা ----------
def setup_logging():
    """একই log দুই জায়গায় — ফাইলে বিস্তারিত, পর্দায় শুধু জরুরিটা।"""
    os.makedirs(OUTDIR, exist_ok=True)

    logger = logging.getLogger("thelagari")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()          # বারবার চালালে যেন লাইন ডাবল না হয়

    fmt = logging.Formatter("%(asctime)s  %(levelname)-8s  %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")

    to_file = logging.FileHandler(LOGFILE, mode="w", encoding="utf-8")
    to_file.setLevel(logging.DEBUG)
    to_file.setFormatter(fmt)

    to_screen = logging.StreamHandler()
    to_screen.setLevel(logging.WARNING)      # পর্দায় শুধু WARNING আর তার উপরে
    to_screen.setFormatter(logging.Formatter("   %(levelname)s  %(message)s"))

    logger.addHandler(to_file)
    logger.addHandler(to_screen)
    return logger


log = setup_logging()


# ---------- retry আর exponential backoff ----------
_attempts_so_far = {"count": 0}          # ডেমোর জন্য — বাস্তবে এটা থাকবে না


def open_source(path):
    """ফাইলটা পড়ার চেষ্টা। প্রথম দুইবার ইচ্ছা করে ব্যর্থ হবে।

    বাস্তবে এই জায়গায় থাকে একটা API কল বা database connection — যেটা
    মাঝেমধ্যে এমনিতেই ব্যর্থ হয়।
    """
    _attempts_so_far["count"] = _attempts_so_far["count"] + 1
    if _attempts_so_far["count"] <= 2:
        raise TransientError("উৎসে পৌঁছানো গেল না")

    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


def with_retry(func, path, tries=4, base=0.2):
    """ব্যর্থ হলে আবার চেষ্টা — প্রতিবার অপেক্ষা দ্বিগুণ।

    অপেক্ষা: 0.2s → 0.4s → 0.8s. একে বলে exponential backoff.
    কেন দ্বিগুণ? সার্ভার এমনিতেই চাপে আছে। সমান সময় পরপর ধাক্কা দিলে
    চাপটা আরো বাড়ে।
    """
    for attempt in range(1, tries + 1):
        try:
            return func(path)
        except TransientError as err:
            if attempt == tries:
                log.critical("%d বার চেষ্টার পরেও হলো না — থামছি", tries)
                raise
            wait = base * (2 ** (attempt - 1))
            log.warning("চেষ্টা %d ব্যর্থ (%s) — %.1f সেকেন্ড পরে আবার",
                        attempt, err, wait)
            time.sleep(wait)


# ---------- একটা সারিকে যাচাই করা ----------
def parse_row(row):
    """একটা সারিকে dictionary বানায়, নইলে BadRecordError ছোড়ে।"""
    if len(row) != len(COLUMNS):
        raise MissingFieldError(
            f"ঘর থাকার কথা {len(COLUMNS)}টা, পেলাম {len(row)}টা")

    rec = {}
    for name, value in zip(COLUMNS, row):
        rec[name] = value.strip()

    if not rec["order_id"]:
        raise MissingFieldError("order_id ফাঁকা")

    try:
        date.fromisoformat(rec["order_date"])
    except ValueError as err:
        # আসল ভুলটা হারাতে দিচ্ছি না — 'from err' দিয়ে জুড়ে দিলাম
        raise BadValueError(f"তারিখ পড়া গেল না: {rec['order_date']!r}") from err

    try:
        rec["quantity"] = int(rec["quantity"])
    except ValueError as err:
        raise BadValueError(f"quantity সংখ্যা না: {rec['quantity']!r}") from err

    if rec["quantity"] <= 0:
        raise BadValueError(f"quantity শূন্য বা ঋণাত্মক: {rec['quantity']}")

    try:
        rec["amount"] = float(rec["amount"])
    except ValueError as err:
        raise BadValueError(f"amount সংখ্যা না: {rec['amount']!r}") from err

    return rec


def main():
    log.info("pipeline শুরু — উৎস: %s", PATH)

    rows = with_retry(open_source, PATH)
    header, data_rows = rows[0], rows[1:]
    log.info("হেডারের ঘর: %s", ", ".join(header))
    log.info("ফাইল পড়া হলো — %dটা সারি (হেডার বাদে)", len(data_rows))

    records = []
    failures = []
    seen = 0

    for offset, row in enumerate(data_rows):
        line_no = offset + 2                 # হেডার ১ নম্বর লাইন
        try:
            records.append(parse_row(row))
        except BadRecordError as err:
            failures.append((line_no, type(err).__name__, str(err)))
            log.error("লাইন %d বাদ — %s: %s", line_no, type(err).__name__, err)
        except Exception as err:
            # যেটা ধরার কথা ভাবিনি, সেটাও যেন pipeline না থামায়
            failures.append((line_no, type(err).__name__, str(err)))
            log.exception("লাইন %d — অপ্রত্যাশিত সমস্যা", line_no)
        else:
            # else চলে শুধু তখনই, যখন try-তে কোনো ভুল হয়নি
            log.debug("লাইন %d ঠিক আছে", line_no)
        finally:
            # finally সবসময় চলে — ঠিক হোক, ভুল হোক
            seen = seen + 1

    # seen আর len(data_rows) সবসময় সমান হতে হবে — একটাও সারি যেন হারিয়ে না যায়
    if seen != len(data_rows):
        log.critical("গোনায় গণ্ডগোল: দেখলাম %d, থাকার কথা %d", seen, len(data_rows))

    totals = {}
    for rec in records:
        key = rec["payment"]
        totals[key] = round(totals.get(key, 0.0) + rec["amount"], 2)

    grand = round(sum(totals.values()), 2)

    log.info("শেষ — ঠিক %d, বাদ %d, মোট ৳%.2f", len(records), len(failures), grand)

    # ---------- সারাংশ ----------
    print()
    print("=" * 56)
    print("  ThelaGari pipeline — সারাংশ")
    print("=" * 56)
    print(f"  মোট সারি      : {len(data_rows)}")
    print(f"  হিসাবে ধরা    : {len(records)}")
    print(f"  বাদ পড়েছে     : {len(failures)}")
    print(f"  মোট টাকা      : ৳{grand:.2f}")
    print()

    if failures:
        print("  যে সারিগুলো বাদ পড়লো")
        for line_no, kind, why in failures:
            print(f"    লাইন {line_no:>3}  {kind:<18} {why}")
        print()

    print("  payment ধরে হিসাব")
    for name in sorted(totals):
        print(f"    {name:<18} ৳{totals[name]:.2f}")
    print()
    print(f"  বিস্তারিত log: {LOGFILE}")
    print("=" * 56)

    # crash না করে ভদ্রভাবে শেষ — কিন্তু ব্যর্থতা থাকলে সেটা জানিয়ে
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
