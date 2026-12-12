"""
Writing the four artefacts. Nothing in here decides what good data is.

    clean.csv      surviving rows, normalised
    rejected.csv   rejected rows as they arrived, + line number and reason
    run.log        timestamped
    summary.json   counts, for the next job in the chain
"""

import logging

log = logging.getLogger("cleancsv")


def setup_logging(level_name, log_path):
    """TODO two handlers: everything to the file, level_name to the screen."""
    raise NotImplementedError


def write_clean(path, records):
    """TODO csv.DictWriter with fieldnames=COLUMNS. Make the folder first."""
    raise NotImplementedError


def write_rejected(path, rejects):
    """TODO keep the original row untouched — whoever fixes the source
    system needs to see what actually arrived, not your tidied version.

    Careful with the header: the source data already has a column called
    `category`, so name yours `reject_category`.
    """
    raise NotImplementedError


def write_summary(path, summary):
    """TODO json.dump, indent=2, ensure_ascii=False."""
    raise NotImplementedError


def print_report(summary, rejects, fixes_count):
    """TODO the human version. Must include the reconciliation line:

        325 = 280 + 45  ->  balanced
    """
    raise NotImplementedError
