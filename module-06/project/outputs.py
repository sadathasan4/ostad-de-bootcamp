"""
The four artefacts every run produces.

A run that leaves behind only a cleaned file is not finished. Someone will
ask "what happened to the other rows?" and you need an answer that is not
"I think they were bad".

    clean.csv      the rows that survived, normalised
    rejected.csv   every row that did not, with the reason and its line number
    run.log        what happened, with timestamps
    summary.json   the counts, for a dashboard or the next job in the chain

Writing is all that happens here. No decisions about what is good data —
those live in rules.py.
"""

import csv
import json
import logging
import os

from rules import COLUMNS

log = logging.getLogger("cleancsv")


def setup_logging(level_name, log_path):
    """Detail to the file, only what matters to the screen."""
    folder = os.path.dirname(log_path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    log.setLevel(logging.DEBUG)
    log.handlers.clear()

    to_file = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    to_file.setLevel(logging.DEBUG)
    to_file.setFormatter(logging.Formatter(
        "%(asctime)s  %(levelname)-8s  %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
    log.addHandler(to_file)

    to_screen = logging.StreamHandler()
    to_screen.setLevel(getattr(logging, level_name))
    to_screen.setFormatter(logging.Formatter("   %(levelname)-8s %(message)s"))
    log.addHandler(to_screen)


def _ensure_folder(path):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)


def write_clean(path, records):
    _ensure_folder(path)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        for rec in records:
            writer.writerow(rec)
    log.info("wrote %d clean rows to %s", len(records), path)


def write_rejected(path, rejects):
    """rejects is a list of (line_no, category, message, original_row).

    Both the category and the full message go in the file: the category so
    you can pivot on it, the message so the person fixing the source system
    knows exactly which value was wrong.

    The original row goes out untouched. Whoever has to fix the source
    system needs to see what arrived, not your tidied version of it.
    """
    _ensure_folder(path)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        # reject_category, not category — the source data already has a
        # column called category. Two columns with the same name is a
        # bug waiting to bite whoever reads this file next.
        writer.writerow(["line_no", "reject_category", "reason"] + COLUMNS)
        for line_no, category, message, row in rejects:
            padded = list(row) + [""] * (len(COLUMNS) - len(row))
            writer.writerow([line_no, category, message] + padded[:len(COLUMNS)])
    log.info("wrote %d rejected rows to %s", len(rejects), path)


def write_summary(path, summary):
    _ensure_folder(path)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    log.info("wrote summary to %s", path)


def print_report(summary, rejects, fixes_count):
    """The human-readable version. The machine reads summary.json."""
    s = summary
    print()
    print("=" * 64)
    print("  Retail CSV cleaning — run report")
    print("=" * 64)
    print(f"  source            : {s['source']}")
    print()
    print(f"  rows read         : {s['rows_read']}")
    print(f"  cleaned           : {s['cleaned']}")
    print(f"  rejected          : {s['rejected']}")
    print(f"  {s['rows_read']} = {s['cleaned']} + {s['rejected']}  ->  "
          + ("balanced" if s["balanced"] else "ROWS LOST — INVESTIGATE"))
    print()
    print(f"  repairs applied   : {fixes_count}")
    print(f"  clean total       : BDT {s['clean_total']:,.2f}")
    print()

    print("  why rows were rejected")
    for reason, count in sorted(s["reject_reasons"].items(),
                                key=lambda kv: (-kv[1], kv[0])):
        print(f"    {count:>4}  {reason}")
    print()

    if s["repairs"]:
        print("  what was repaired")
        for fix, count in sorted(s["repairs"].items(),
                                 key=lambda kv: (-kv[1], kv[0])):
            print(f"    {count:>4}  {fix}")
        print()

    print("  files written")
    for key in ("clean", "rejected", "log", "summary"):
        print(f"    {key:<10} {s['outputs'][key]}")
    print("=" * 64)
