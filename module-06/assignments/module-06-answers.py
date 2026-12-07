#!/usr/bin/env python3
"""
Module 6 assignment — reference answers (all three levels)

INSTRUCTOR COPY. Do not hand this out before the deadline.

Run from the top of the repo:

    python3 module-06/assignments/module-06-answers.py
    python3 module-06/assignments/module-06-answers.py --by quantity --top 3
    python3 module-06/assignments/module-06-answers.py --group payment
    python3 module-06/assignments/module-06-answers.py --include-cancelled --group payment --top 1
    python3 module-06/assignments/module-06-answers.py --format json --top 2
    python3 module-06/assignments/module-06-answers.py --format csv --out /tmp/top_items.csv ; echo $?

Needs:  pip install -r module-06/requirements.txt
"""

import argparse
import csv
import json
import logging
import os
import sys
from datetime import date

VERSION = "1.0.0"

DEFAULTS = {
    "source": "module-06/data/sales_week3.csv",
    "top": 5,
    "by": "revenue",
    "group": "item",
}

ENV_MAP = {
    "REPORT_SOURCE": "source",
    "REPORT_TOP": "top",
    "REPORT_BY": "by",
    "REPORT_GROUP": "group",
}

COLUMNS = ["order_id", "order_date", "customer_name", "item_name",
           "quantity", "amount", "payment", "status"]

# --group says item, the CSV column is called item_name. Keep the
# mapping in one place so the user-facing word and the storage name can
# differ without a pile of if-statements.
GROUP_COLUMN = {
    "item": "item_name",
    "customer": "customer_name",
    "payment": "payment",
}

log = logging.getLogger("report")


class BadRecordError(Exception):
    """This row cannot be used."""


class ConfigError(Exception):
    """The settings are wrong, so there is nothing to run."""


# ------------------------------------------------------------------
# Level 2c — secrets
# ------------------------------------------------------------------
def mask(secret):
    if not secret:
        return "(not set)"
    if len(secret) <= 11:
        return "*" * len(secret)
    return secret[:7] + "..." + secret[-4:]


def load_env(path):
    if not os.path.exists(path):
        return "none found"
    try:
        from dotenv import load_dotenv
    except ImportError:
        raise ConfigError(
            "python-dotenv is not installed. Run:\n"
            "    pip install -r module-06/requirements.txt")
    load_dotenv(path, override=False)
    return path


# ------------------------------------------------------------------
# Level 2b — config.yaml
# ------------------------------------------------------------------
def load_yaml(path):
    if not path or not os.path.exists(path):
        return {}
    try:
        import yaml
    except ImportError:
        raise ConfigError(
            "PyYAML is not installed. Run:\n"
            "    pip install -r module-06/requirements.txt")

    with open(path, encoding="utf-8") as fh:
        try:
            # safe_load, never load. A config file must not be able to
            # run code.
            raw = yaml.safe_load(fh) or {}
        except yaml.YAMLError as err:
            raise ConfigError(f"{path} is not valid YAML: {err}") from err

    flat = {}
    for key in ("source", "top", "by", "group"):
        if key in raw:
            flat[key] = raw[key]
    return flat


# ------------------------------------------------------------------
# Level 2d — precedence
# ------------------------------------------------------------------
def resolve_settings(args):
    settings = dict(DEFAULTS)
    origin = {}
    for key in settings:
        origin[key] = "default"

    for key, value in load_yaml(args.config).items():
        settings[key] = value
        origin[key] = "config.yaml"

    for env_name, key in ENV_MAP.items():
        value = os.environ.get(env_name)
        if value:
            settings[key] = value
            origin[key] = "env (" + env_name + ")"

    from_cli = {
        "source": args.source,
        "top": args.top,
        "by": args.by,
        "group": args.group,
    }
    for key, value in from_cli.items():
        if value is not None:
            settings[key] = value
            origin[key] = "command line"

    try:
        settings["top"] = int(settings["top"])
    except (TypeError, ValueError) as err:
        raise ConfigError(f"top must be a whole number: {err}") from err
    if settings["top"] < 1:
        raise ConfigError("top must be at least 1")

    if settings["by"] not in ("revenue", "quantity"):
        raise ConfigError(
            "by was %r (from %s); use revenue or quantity"
            % (settings["by"], origin["by"]))

    if settings["group"] not in GROUP_COLUMN:
        raise ConfigError(
            "group was %r (from %s); use item, customer or payment"
            % (settings["group"], origin["group"]))

    return settings, origin


def setup_logging(level_name):
    log.setLevel(logging.DEBUG)
    log.handlers.clear()
    to_screen = logging.StreamHandler()
    to_screen.setLevel(getattr(logging, level_name))
    to_screen.setFormatter(logging.Formatter("   %(levelname)-8s %(message)s"))
    log.addHandler(to_screen)


# ------------------------------------------------------------------
# reading
# ------------------------------------------------------------------
def parse_row(row):
    if len(row) != len(COLUMNS):
        raise BadRecordError(f"expected {len(COLUMNS)} fields, got {len(row)}")

    rec = {}
    for name, value in zip(COLUMNS, row):
        rec[name] = value.strip()

    if not rec["order_id"]:
        raise BadRecordError("order_id is empty")

    try:
        date.fromisoformat(rec["order_date"])
    except ValueError as err:
        raise BadRecordError(f"bad date: {rec['order_date']!r}") from err

    try:
        rec["quantity"] = int(rec["quantity"])
    except ValueError as err:
        raise BadRecordError(
            f"quantity is not a number: {rec['quantity']!r}") from err

    if rec["quantity"] <= 0:
        raise BadRecordError(f"quantity is zero or negative: {rec['quantity']}")

    try:
        rec["amount"] = float(rec["amount"])
    except ValueError as err:
        raise BadRecordError(
            f"amount is not a number: {rec['amount']!r}") from err

    return rec


def read_rows(path, include_cancelled):
    """Return (kept, dropped_count, cancelled_count)."""
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))

    kept = []
    dropped = 0
    cancelled = 0

    for offset, row in enumerate(rows[1:]):
        line_no = offset + 2
        try:
            rec = parse_row(row)
        except BadRecordError as err:
            dropped = dropped + 1
            log.error("line %d dropped — %s", line_no, err)
            continue

        # A cancelled row is valid data that we do not want. Readable
        # and wanted are two different tests.
        if rec["status"] != "delivered":
            cancelled = cancelled + 1
            if not include_cancelled:
                log.debug("line %d is %s — not counted", line_no, rec["status"])
                continue

        kept.append(rec)

    return kept, dropped, cancelled


# ------------------------------------------------------------------
# Level 1 — the ranking
# ------------------------------------------------------------------
def rank(records, group, by, top):
    column = GROUP_COLUMN[group]
    field = "amount" if by == "revenue" else "quantity"

    totals = {}
    for rec in records:
        key = rec[column]
        totals[key] = totals.get(key, 0) + rec[field]

    pairs = []
    for key in totals:
        value = totals[key]
        if by == "revenue":
            value = round(value, 2)
        pairs.append((key, value))

    # Sort by value descending, then by name, so a tie never reorders
    # itself between runs. Unstable output breaks diffs and tests.
    pairs.sort(key=lambda pair: (-pair[1], pair[0]))
    return pairs[:top]


# ------------------------------------------------------------------
# Level 3 — output formats
# ------------------------------------------------------------------
def as_table(pairs, group, by):
    lines = [f"{'rank':>4}  {group:<22}{by:>9}"]
    for index, pair in enumerate(pairs, start=1):
        name, value = pair
        cell = f"{value:>9.2f}" if by == "revenue" else f"{value:>9d}"
        lines.append(f"{index:>4}  {name:<22}{cell}")
    return "\n".join(lines)


def as_json(pairs, group, by):
    out = []
    for index, pair in enumerate(pairs, start=1):
        out.append({"rank": index, group: pair[0], by: pair[1]})
    return json.dumps(out, indent=2, ensure_ascii=False)


def as_csv(pairs, group, by):
    lines = ["rank," + group + "," + by]
    for index, pair in enumerate(pairs, start=1):
        name, value = pair
        # Quote the label — "cash on delivery" has no comma today, but
        # an item name will the first week someone adds one.
        lines.append(f'{index},"{name}",{value}')
    return "\n".join(lines)


RENDER = {"table": as_table, "json": as_json, "csv": as_csv}


def build_parser():
    parser = argparse.ArgumentParser(
        prog="report.py",
        description="Rank ThelaGari sales by revenue or quantity.",
        epilog="Settings: command line beats environment, environment beats "
               "config.yaml, config.yaml beats the built-in defaults.",
    )
    parser.add_argument("--source", metavar="CSV", help="sales CSV to read")
    parser.add_argument("--top", type=int, metavar="N",
                        help="how many rows to show (default 5)")
    parser.add_argument("--by", choices=["revenue", "quantity"],
                        help="what to rank on (default revenue)")
    parser.add_argument("--group", choices=["item", "customer", "payment"],
                        help="what to group by (default item)")
    parser.add_argument("--include-cancelled", action="store_true",
                        help="count cancelled orders as well")
    parser.add_argument("--format", choices=["table", "json", "csv"],
                        default="table", help="output shape (default table)")
    parser.add_argument("--out", metavar="FILE",
                        help="write the result here instead of the screen")
    parser.add_argument("--config", metavar="YAML",
                        default="module-06/assignments/report_config.yaml",
                        help="settings file (default: %(default)s)")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        default="WARNING", help="how much to show on screen")
    parser.add_argument("--version", action="version",
                        version="ThelaGari report " + VERSION)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    setup_logging(args.log_level)

    try:
        env_where = load_env("module-06/assignments/.env")
        settings, origin = resolve_settings(args)
    except ConfigError as err:
        print("config error: " + str(err), file=sys.stderr)
        return 2

    log.debug(".env: %s", env_where)
    log.debug("API key: %s", mask(os.environ.get("THELAGARI_API_KEY")))
    log.debug("--- settings, and where each one came from ---")
    for key in sorted(settings):
        log.debug("    %-8s %-36s  <- %s", key, settings[key], origin[key])

    if not os.path.exists(settings["source"]):
        print("source file not found: " + settings["source"], file=sys.stderr)
        return 2

    records, dropped, cancelled = read_rows(settings["source"],
                                            args.include_cancelled)
    pairs = rank(records, settings["group"], settings["by"], settings["top"])
    text = RENDER[args.format](pairs, settings["group"], settings["by"])

    total = round(sum(rec["amount"] for rec in records), 2)
    summary = (f"\n{len(records)} rows counted · {dropped} dropped · "
               f"{cancelled} cancelled · total BDT {total:.2f}")

    if args.out:
        folder = os.path.dirname(args.out)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        # Data to the file, summary to the screen. Never mix them: the
        # next program in the chain has to read that file.
        print("wrote " + args.out)
        print(summary.strip())
    else:
        print(text)
        print(summary)

    return 1 if dropped else 0


if __name__ == "__main__":
    raise SystemExit(main())
