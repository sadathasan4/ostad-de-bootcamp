"""The scraped half. TODO 10-14 live here.

A static bulletin site, read politely.

Everything that knows about HTML lives here. Same rule as usgs.py --
the parsing is separate from the normalising, so the normaliser can be
tested with a dict you typed by hand.

BeautifulSoup only. No Selenium, no browser. If a page needs a browser
to render, that is a signal to stop and think, not a reason to reach
for a heavier tool.
"""
from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

LOG = logging.getLogger("scrape")

BASE = "http://127.0.0.1:8000"
DHAKA = timezone(timedelta(hours=6))      # the site publishes local time

HEADERS = {
    "User-Agent": "ostad-de-bootcamp/1.0 (student exercise; contact: your-email@example.com)",
    "Accept": "text/html",
}

# Three date formats on one site. This is not unusual; it is normal.
DATE_FORMATS = [
    "%d %B %Y, %H:%M",      # 03 November 2026, 14:25
    "%Y-%m-%d %H:%M",       # 2026-11-03 14:25
    "%d/%m/%Y %I:%M %p",    # 03/11/2026 02:25 PM
]


class ScrapeError(RuntimeError):
    pass


# ------------------------------------------------------------- politeness
def robots_for(base: str, session: requests.Session) -> RobotFileParser:
    """Fetch and parse robots.txt. Do this FIRST, before anything else.

    robots.txt is not a security control -- nothing stops you ignoring
    it. That is exactly why honouring it matters. It is the one signal
    a site owner has, and respecting it is the difference between a
    professional and a nuisance.
    """
    # TODO 10 - fetch robots.txt, parse it into the RobotFileParser,
    #   and fall back to allow_all if it is missing or unreachable.
    #   Do this BEFORE any other request. Every time.
    rp = RobotFileParser()
    url = urljoin(base, "/robots.txt")
    try:
        r = session.get(url, headers=HEADERS, timeout=10)
        if r.ok:
            rp.parse(r.text.splitlines())
            LOG.info("read robots.txt from %s", url)
        else:
            LOG.warning("no robots.txt (HTTP %d) - assuming allowed", r.status_code)
            rp.allow_all = True
    except requests.RequestException as e:
        LOG.warning("could not fetch robots.txt (%s) - assuming allowed", e)
        rp.allow_all = True
    return rp


def crawl_delay(rp: RobotFileParser, default: float = 1.0) -> float:
    """Use the site's own Crawl-delay if it published one."""
    try:
        d = rp.crawl_delay(HEADERS["User-Agent"])
        if d:
            return float(d)
    except Exception:
        pass
    return default


def may_fetch(rp: RobotFileParser, url: str) -> bool:
    return rp.can_fetch(HEADERS["User-Agent"], url)


# ----------------------------------------------------------------- parsing
def parse_when(text: str) -> datetime | None:
    """Try each known format. Return a timezone-AWARE UTC datetime.

    The site prints Bangladesh time and says so in the footer. Nothing
    in the string itself tells you that -- you had to read the page.
    Store UTC; convert for display only. (Module 7, Class 2.)
    """
    raise NotImplementedError("TODO 11: parse the three date formats, return UTC")


def parse_magnitude(text: str) -> float | None:
    """'M 5.4' -> 5.4. Pull the number out, do not trust the layout."""
    m = MAG_RE.search(text or "")
    return float(m.group(1)) if m else None


def parse_depth(text: str) -> float | None:
    """'42.0 km' -> 42.0"""
    m = MAG_RE.search(text or "")
    return float(m.group(1)) if m else None


def parse_rows(html: str, page_url: str) -> list[dict]:
    """Pull one dict per <tr class="event">.

    Selectors here are chosen to survive small changes: a class on the
    row and a class on each cell, not 'the fourth td'. Positional
    selectors break the first time someone inserts a column.
    """
    raise NotImplementedError("TODO 12: select the rows and cells")


def next_page_url(html: str, page_url: str) -> str | None:
    """Follow the 'Next' link, if it is a link and not plain text.

    On the last page the site renders 'Next »' without an <a>. That is
    your stop condition, and it is more reliable than counting pages.
    """
    raise NotImplementedError("TODO 13: follow the Next link")


# ------------------------------------------------------------------ crawl
def crawl(session: requests.Session, start: str = "/bulletins/page-1.html",
          base: str = BASE, max_pages: int = 50, pause: float | None = None):
    """Walk the bulletin pages, politely, yielding rows per page."""
    raise NotImplementedError("TODO 14: the polite crawl loop")


def crawl_local(root: Path, start: str = "bulletins/page-1.html"):
    """Read the same site straight off disk, no server, no network.

    Useful when the lab machine cannot run a server, and for tests.
    """
    root = Path(root)
    rel = start
    seen = set()
    while rel and rel not in seen:
        seen.add(rel)
        f = root / rel
        if not f.exists():
            return
        html = f.read_text(encoding="utf-8")
        yield parse_rows(html, f"file://{f}")
        nxt = next_page_url(html, "x/" + rel)
        rel = nxt.replace("x/", "", 1) if nxt else None
