#!/usr/bin/env python3
"""
clean_retail.py — turn a messy retail export into something you can trust.

    python clean_retail.py --source data/retail_messy.csv --outdir out
    python clean_retail.py --help

Four files come out of every run: the clean rows, the rejected rows with
reasons, a log, and a JSON summary.

Notice how little this file does. It reads settings, wires three things
together, and reports. Every decision about what counts as good data is in
rules.py; every decision about file formats is in outputs.py. An entry
point should be boring — when it is, you can read it in a minute and know
what the program does.

Needs:  pip install -r requirements.txt   (PyYAML, for config.yaml)
"""

import argparse
import csv
import os
import sys
from collections import Counter

import outputs
import rules

VERSION = "1.0.0"

DEFAULTS = {
    "source": "../data/retail_messy.csv",
    "outdir": "out",
    "log_level": "INFO",
    "fail_over": 0.25,        # exit non-zero if more than this share is rejected
}

ENV_MAP = {
    "CLEAN_SOURCE": "source",
    "CLEAN_OUTDIR": "outdir",
    "CLEAN_LOG_LEVEL": "log_level",
}


class ConfigError(Exception):
    """The settings are wrong, so there is nothing to run."""


def load_yaml(path):
    if not path or not os.path.exists(path):
        return {}
    try:
        import yaml
    except ImportError:
        raise ConfigError("PyYAML is not installed. Run: "
                          "pip install -r requirements.txt")
    with open(path, encoding="utf-8") as fh:
        try:
            raw = yaml.safe_load(fh) or {}
        except yaml.YAMLError as err:
            raise ConfigError(f"{path} is not valid YAML: {err}") from err

    flat = {}
    for key in ("source", "outdir", "log_level", "fail_over"):
        if key in raw:
            flat[key] = raw[key]
    return flat


def resolve_settings(args):
    """defaults < config.yaml < environment < command line."""
    settings = dict(DEFAULTS)
    origin = {key: "default" for key in settings}

    for key, value in load_yaml(args.config).items():
        settings[key] = value
        origin[key] = "config.yaml"

    for env_name, key in ENV_MAP.items():
        value = os.environ.get(env_name)
        if value:
            settings[key] = value
            origin[key] = f"env ({env_name})"

    for key, value in (("source", args.source), ("outdir", args.outdir),
                       ("log_level", args.log_level)):
        if value is not None:
            settings[key] = value
            origin[key] = "command line"

    try:
        settings["fail_over"] = float(settings["fail_over"])
    except (TypeError, ValueError) as err:
        raise ConfigError(f"fail_over must be a number: {err}") from err
    if not 0 <= settings["fail_over"] <= 1:
        raise ConfigError("fail_over must be between 0 and 1")

    settings["log_level"] = str(settings["log_level"]).upper()
    if settings["log_level"] not in ("DEBUG", "INFO", "WARNING", "ERROR"):
        raise ConfigError(
            f"log_level was {settings['log_level']!r} (from "
            f"{origin['log_level']}); use DEBUG, INFO, WARNING or ERROR")

    return settings, origin


def build_parser():
    p = argparse.ArgumentParser(
        prog="clean_retail.py",
        description="Clean a messy retail CSV and report exactly what happened.",
        epilog="Settings: command line beats environment, environment beats "
               "config.yaml, config.yaml beats the built-in defaults.")
    p.add_argument("--source", metavar="CSV", help="the messy file to read")
    p.add_argument("--outdir", metavar="DIR", help="where the four output files go")
    p.add_argument("--config", metavar="YAML", default="config.yaml",
                   help="settings file (default: %(default)s)")
    p.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                   help="how much to show on screen")
    p.add_argument("--dry-run", action="store_true",
                   help="do the work, report it, write nothing")
    p.add_argument("--version", action="version",
                   version="clean_retail " + VERSION)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)

    try:
        settings, origin = resolve_settings(args)
    except ConfigError as err:
        print("config error: " + str(err), file=sys.stderr)
        return 2

    paths = {
        "clean": os.path.join(settings["outdir"], "clean.csv"),
        "rejected": os.path.join(settings["outdir"], "rejected.csv"),
        "log": os.path.join(settings["outdir"], "run.log"),
        "summary": os.path.join(settings["outdir"], "summary.json"),
    }

    outputs.setup_logging(settings["log_level"], paths["log"])
    log = outputs.log

    log.info("clean_retail %s starting", VERSION)
    for key in sorted(settings):
        log.debug("    %-10s %-34s <- %s", key, settings[key], origin[key])

    if not os.path.exists(settings["source"]):
        log.critical("source file not found: %s", settings["source"])
        return 2

    with open(settings["source"], encoding="utf-8", newline="") as fh:
        raw_rows = list(csv.reader(fh))

    if not raw_rows:
        log.critical("the source file is empty")
        return 2

    header, data_rows = raw_rows[0], raw_rows[1:]
    log.info("read %d rows from %s", len(data_rows), settings["source"])
    log.debug("header: %s", ", ".join(header))

    clean = []
    rejects = []
    seen_ids = set()
    reasons = Counter()
    repairs = Counter()

    for offset, row in enumerate(data_rows):
        line_no = offset + 2            # the header is line 1
        try:
            rec, fixes = rules.parse_row(row, seen_ids)
        except rules.RejectError as err:
            rejects.append((line_no, err.category, err.message, row))
            reasons[err.category] += 1
            log.warning("line %d rejected — %s", line_no, err.message)
        else:
            seen_ids.add(rec["order_id"])
            clean.append(rec)
            for fix in fixes:
                repairs[fix] += 1
            if fixes:
                log.debug("line %d repaired — %s", line_no, "; ".join(fixes))

    clean_total = round(sum(r["amount"] for r in clean), 2)
    rejected_share = len(rejects) / len(data_rows) if data_rows else 0.0

    summary = {
        "tool": "clean_retail",
        "version": VERSION,
        "source": settings["source"],
        "rows_read": len(data_rows),
        "cleaned": len(clean),
        "rejected": len(rejects),
        "balanced": len(data_rows) == len(clean) + len(rejects),
        "rejected_share": round(rejected_share, 4),
        "clean_total": clean_total,
        "reject_reasons": dict(reasons),
        "repairs": dict(repairs),
        "outputs": paths,
        "dry_run": bool(args.dry_run),
    }

    if args.dry_run:
        log.warning("dry run — no files written")
    else:
        outputs.write_clean(paths["clean"], clean)
        outputs.write_rejected(paths["rejected"], rejects)
        outputs.write_summary(paths["summary"], summary)

    outputs.print_report(summary, rejects, sum(repairs.values()))

    if not summary["balanced"]:
        log.critical("rows went missing — %d read, %d + %d accounted for",
                     len(data_rows), len(clean), len(rejects))
        return 1

    if rejected_share > settings["fail_over"]:
        log.error("%.1f%% of rows were rejected, over the %.1f%% limit",
                  rejected_share * 100, settings["fail_over"] * 100)
        return 1

    log.info("done — %d clean, %d rejected", len(clean), len(rejects))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
