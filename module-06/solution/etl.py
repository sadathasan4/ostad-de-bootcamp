#!/usr/bin/env python3
"""
ThelaGari ETL — Module 6, Class 1 (solution)

The same cleaning logic as Module 5, with one difference: nothing is
hard-coded any more. Paths, log level and filters all come from
settings, and settings come from four places in a fixed order.

    built-in defaults  <  config.yaml  <  .env / environment  <  CLI flags

The flag always wins, because the flag is what the person typing right
now actually asked for.

Run it:

    python module-06/solution/etl.py --help
    python module-06/solution/etl.py
    python module-06/solution/etl.py --log-level DEBUG
    python module-06/solution/etl.py \
        --source module-06/data/sales_dirty.csv \
        --dest module-06/output/clean.csv \
        --log-level DEBUG

Needs:  pip install -r module-06/requirements.txt
"""

import argparse
import csv
import logging
import os
import sys
import time
from datetime import date

VERSION = "1.0.0"

# Layer 1 — built-in defaults. The script must run with no config file,
# no .env and no flags at all. A tool that crashes when a config file is
# missing is a tool nobody can try.
DEFAULTS = {
    "source": "module-06/data/sales_dirty.csv",
    "dest": "module-06/output/clean.csv",
    "log_file": "module-06/output/etl.log",
    "log_level": "INFO",
    "min_amount": 0.0,
    "retries": 4,
}

COLUMNS = ["order_id", "order_date", "customer_name", "item_name",
           "quantity", "amount", "payment", "status"]

# Which environment variable feeds which setting.
ENV_MAP = {
    "THELAGARI_SOURCE": "source",
    "THELAGARI_DEST": "dest",
    "THELAGARI_LOG_LEVEL": "log_level",
    "THELAGARI_MIN_AMOUNT": "min_amount",
}

log = logging.getLogger("thelagari")


# ------------------------------------------------------------------
# errors (carried over from Module 5)
# ------------------------------------------------------------------
class BadRecordError(Exception):
    """This row cannot be used. The reason is in the message."""


class MissingFieldError(BadRecordError):
    """Wrong number of fields, or a required field is empty."""


class BadValueError(BadRecordError):
    """The field is there, but the value inside it makes no sense."""


class TransientError(Exception):
    """A temporary problem. Trying again may work."""


class ConfigError(Exception):
    """The settings themselves are wrong, so there is nothing to run."""


# ------------------------------------------------------------------
# secrets
# ------------------------------------------------------------------
def mask(secret):
    """Turn a credential into something safe to print.

    Never log a key, token or password in full. Not in a file, not on
    screen, not 'just this once while debugging' — log files get mailed
    around, pasted into tickets and committed by accident.
    """
    if not secret:
        return "(not set)"
    if len(secret) <= 11:
        return "*" * len(secret)
    return secret[:7] + "..." + secret[-4:]


def load_env(env_path):
    """Read .env into the environment, if python-dotenv is installed.

    Falls back to a tiny hand-rolled parser so the lab still runs for a
    student whose pip install failed. Real projects just use dotenv.
    """
    if not os.path.exists(env_path):
        return "none found"

    try:
        from dotenv import load_dotenv
        load_dotenv(env_path, override=False)
        return "python-dotenv"
    except ImportError:
        pass

    with open(env_path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    return "fallback parser"


# ------------------------------------------------------------------
# settings
# ------------------------------------------------------------------
def load_yaml(path):
    """Layer 2 — config.yaml. A missing file is fine; a broken one is not."""
    if not os.path.exists(path):
        log.debug("no config file at %s — using defaults", path)
        return {}

    try:
        import yaml
    except ImportError:
        raise ConfigError(
            "PyYAML is not installed. Run:\n"
            "    pip install -r module-06/requirements.txt"
        )

    with open(path, encoding="utf-8") as fh:
        try:
            raw = yaml.safe_load(fh) or {}
        except yaml.YAMLError as err:
            # A typo in YAML must stop the run with a clear message,
            # not silently fall back to defaults and process the wrong file.
            raise ConfigError(f"{path} is not valid YAML: {err}") from err

    flat = {}
    paths = raw.get("paths") or {}
    for key in ("source", "dest", "log_file"):
        if key in paths:
            flat[key] = paths[key]

    run = raw.get("run") or {}
    for key in ("log_level", "min_amount", "retries"):
        if key in run:
            flat[key] = run[key]

    return flat


def resolve_settings(args):
    """Merge the four layers and remember where every value came from.

    The 'origin' half is what makes the precedence rule teachable: run
    with --log-level DEBUG and the log tells you which layer won for
    each setting, instead of you having to guess.
    """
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
        "dest": args.dest,
        "log_level": args.log_level,
        "min_amount": args.min_amount,
    }
    for key, value in from_cli.items():
        if value is not None:
            settings[key] = value
            origin[key] = "command line"

    # Values from YAML and .env arrive as text. Convert once, here, so the
    # rest of the script can trust the types.
    try:
        settings["min_amount"] = float(settings["min_amount"])
        settings["retries"] = int(settings["retries"])
    except (TypeError, ValueError) as err:
        raise ConfigError(f"min_amount and retries must be numbers: {err}") from err

    settings["log_level"] = str(settings["log_level"]).upper()
    allowed = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
    if settings["log_level"] not in allowed:
        raise ConfigError(
            "log_level was %r (from %s). Use one of: %s"
            % (settings["log_level"], origin["log_level"], ", ".join(allowed))
        )

    if settings["min_amount"] < 0:
        raise ConfigError("min_amount cannot be negative")

    return settings, origin


# ------------------------------------------------------------------
# logging
# ------------------------------------------------------------------
def setup_logging(level_name, log_file):
    """Detail to the file, only what matters to the screen."""
    folder = os.path.dirname(log_file)
    if folder:
        os.makedirs(folder, exist_ok=True)

    log.setLevel(logging.DEBUG)
    log.handlers.clear()

    fmt = logging.Formatter("%(asctime)s  %(levelname)-8s  %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")

    to_file = logging.FileHandler(log_file, mode="w", encoding="utf-8")
    to_file.setLevel(logging.DEBUG)
    to_file.setFormatter(fmt)
    log.addHandler(to_file)

    to_screen = logging.StreamHandler()
    to_screen.setLevel(getattr(logging, level_name))
    to_screen.setFormatter(logging.Formatter("   %(levelname)-8s %(message)s"))
    log.addHandler(to_screen)


# ------------------------------------------------------------------
# read, with retry
# ------------------------------------------------------------------
_attempts = {"count": 0}


def open_source(path):
    """Read the file. Fails on purpose the first two times.

    In a real pipeline this is an API call or a database connection —
    something that fails now and then for no reason of yours.
    """
    _attempts["count"] = _attempts["count"] + 1
    if _attempts["count"] <= 2:
        raise TransientError("could not reach the source")

    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


def with_retry(func, path, tries, base=0.2):
    """Retry on failure, doubling the wait each time (exponential backoff)."""
    for attempt in range(1, tries + 1):
        try:
            return func(path)
        except TransientError as err:
            if attempt == tries:
                log.critical("gave up after %d attempts", tries)
                raise
            wait = base * (2 ** (attempt - 1))
            log.warning("attempt %d failed (%s) — retrying in %.1fs",
                        attempt, err, wait)
            time.sleep(wait)


# ------------------------------------------------------------------
# validate one row
# ------------------------------------------------------------------
def parse_row(row):
    """Return the row as a dict, or raise BadRecordError."""
    if len(row) != len(COLUMNS):
        raise MissingFieldError(
            f"expected {len(COLUMNS)} fields, got {len(row)}")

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
        raise BadValueError(f"quantity is not a number: {rec['quantity']!r}") from err

    if rec["quantity"] <= 0:
        raise BadValueError(f"quantity is zero or negative: {rec['quantity']}")

    try:
        rec["amount"] = float(rec["amount"])
    except ValueError as err:
        raise BadValueError(f"amount is not a number: {rec['amount']!r}") from err

    return rec


def write_clean(path, records):
    """Write the good rows out as a clean CSV."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        for rec in records:
            writer.writerow(rec)


# ------------------------------------------------------------------
# the command line
# ------------------------------------------------------------------
def build_parser():
    """Describe the interface once; argparse does the rest.

    --help, type checking, the usage line and the error message for a
    wrong flag are all free. Hand-parsing sys.argv gives you none of it.
    """
    parser = argparse.ArgumentParser(
        prog="etl.py",
        description="Clean a ThelaGari sales CSV and write the good rows out.",
        epilog="Settings: command line beats .env, .env beats config.yaml, "
               "config.yaml beats the built-in defaults.",
    )

    parser.add_argument("--source", metavar="CSV",
                        help="input file to read (default: from config)")
    parser.add_argument("--dest", metavar="CSV",
                        help="where to write the cleaned rows")
    parser.add_argument("--config", metavar="YAML",
                        default="module-06/config.yaml",
                        help="settings file (default: %(default)s)")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        help="how much to show on screen")
    parser.add_argument("--min-amount", type=float, metavar="TK",
                        help="skip rows below this amount")
    parser.add_argument("--dry-run", action="store_true",
                        help="do everything except write the output file")
    parser.add_argument("--version", action="version",
                        version="ThelaGari ETL " + VERSION)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    env_source = load_env("module-06/.env")

    try:
        settings, origin = resolve_settings(args)
    except ConfigError as err:
        # Settings are wrong, so no run is possible. Say so on stderr and
        # exit 2 — the shell convention for "you used this tool wrong".
        print("config error: " + str(err), file=sys.stderr)
        return 2

    setup_logging(settings["log_level"], settings["log_file"])

    log.info("ThelaGari ETL %s starting", VERSION)
    log.debug(".env: %s", env_source)
    log.debug("API key: %s", mask(os.environ.get("THELAGARI_API_KEY")))
    log.debug("--- settings, and where each one came from ---")
    for key in sorted(settings):
        log.debug("    %-12s %-34s  <- %s", key, settings[key], origin[key])

    if not os.path.exists(settings["source"]):
        log.critical("source file not found: %s", settings["source"])
        return 1

    rows = with_retry(open_source, settings["source"], settings["retries"])
    header, data_rows = rows[0], rows[1:]
    log.info("read %d rows (excluding the header)", len(data_rows))
    log.debug("header: %s", ", ".join(header))

    records = []
    failures = []
    skipped = 0

    for offset, row in enumerate(data_rows):
        line_no = offset + 2
        try:
            rec = parse_row(row)
        except BadRecordError as err:
            failures.append((line_no, type(err).__name__, str(err)))
            log.error("line %d dropped — %s: %s", line_no, type(err).__name__, err)
        except Exception as err:
            failures.append((line_no, type(err).__name__, str(err)))
            log.exception("line %d — unexpected problem", line_no)
        else:
            if rec["amount"] < settings["min_amount"]:
                skipped = skipped + 1
                log.debug("line %d below min_amount — skipped", line_no)
            else:
                records.append(rec)
                log.debug("line %d ok", line_no)

    totals = {}
    for rec in records:
        key = rec["payment"]
        totals[key] = round(totals.get(key, 0.0) + rec["amount"], 2)
    grand = round(sum(totals.values()), 2)

    if args.dry_run:
        log.warning("dry run — nothing written to %s", settings["dest"])
    else:
        write_clean(settings["dest"], records)
        log.info("wrote %d rows to %s", len(records), settings["dest"])

    log.info("done — kept %d, dropped %d, skipped %d, total %.2f",
             len(records), len(failures), skipped, grand)

    print()
    print("=" * 60)
    print("  ThelaGari ETL — summary")
    print("=" * 60)
    print(f"  source           : {settings['source']}")
    print(f"  destination      : {settings['dest']}"
          + ("   (dry run — not written)" if args.dry_run else ""))
    print(f"  rows read        : {len(data_rows)}")
    print(f"  kept             : {len(records)}")
    print(f"  dropped (broken) : {len(failures)}")
    print(f"  skipped (filter) : {skipped}")
    print(f"  total            : BDT {grand:.2f}")
    print()

    if failures:
        print("  dropped rows")
        for line_no, kind, why in failures:
            print(f"    line {line_no:>3}  {kind:<18} {why}")
        print()

    print("  totals by payment method")
    for name in sorted(totals):
        print(f"    {name:<18} BDT {totals[name]:.2f}")
    print()
    print(f"  full log: {settings['log_file']}")
    print("=" * 60)

    # Exit code is part of the interface too. 0 = clean, 1 = ran but
    # something was wrong, 2 = you called it wrong. Schedulers read this.
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
