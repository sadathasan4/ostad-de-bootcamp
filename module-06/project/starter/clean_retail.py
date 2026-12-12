#!/usr/bin/env python3
"""
clean_retail.py — the CLI.

Keep this file boring. Settings in, three things wired together, report
out. Every judgement about data belongs in rules.py.
"""

import argparse
import sys

VERSION = "0.1.0"

DEFAULTS = {
    "source": "../data/retail_messy.csv",
    "outdir": "out",
    "log_level": "INFO",
    "fail_over": 0.25,
}


def build_parser():
    """TODO --source --outdir --config --log-level --dry-run --version

    Give --source, --outdir and --log-level no default, so None can mean
    "the user did not type this" and config.yaml gets its turn.
    """
    raise NotImplementedError


def resolve_settings(args):
    """TODO defaults < config.yaml < environment < command line.

    Return (settings, origin) and log the origins at DEBUG. You will use
    that log more than you expect.
    """
    raise NotImplementedError


def main(argv=None):
    """TODO read, loop, collect, write, report.

    Exit codes: 0 clean, 1 ran but something is wrong, 2 called wrong.
    """
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit(main())
