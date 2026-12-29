"""Everything that knows about the USGS API lives in this one file.

Keeping the HTTP in one module and the cleaning in another is not
tidiness for its own sake: it is what lets you test the cleaning
without a network, and swap the source without touching the pipeline.

API docs: https://earthquake.usgs.gov/fdsnws/event/1/
"""
from __future__ import annotations

import logging
import random
import time
from typing import Iterator

import requests

LOG = logging.getLogger("usgs")

BASE = "https://earthquake.usgs.gov/fdsnws/event/1"

# A real User-Agent with a way to reach you is not optional. It is how
# the people running a free public API tell a polite client from a bot,
# and it is the difference between being throttled and being blocked.
HEADERS = {
    "User-Agent": "ostad-de-bootcamp/1.0 (student exercise; contact: your-email@example.com)",
    "Accept": "application/geo+json",
}

# Statuses worth trying again. Everything else is your fault, not theirs.
RETRY_ON = {429, 500, 502, 503, 504}

# USGS refuses any query that would return more than this many events.
HARD_CAP = 20_000


class ApiError(RuntimeError):
    """The API said no in a way that retrying will not fix."""


def _sleep_for(attempt: int, response: requests.Response | None) -> float:
    """Exponential backoff with jitter, and respect Retry-After if sent.

    Jitter matters more than people expect. Without it, fifty clients
    that all got a 429 at the same moment all retry at the same moment.
    """
    if response is not None:
        hdr = response.headers.get("Retry-After")
        if hdr:
            try:
                return min(float(hdr), 60.0)
            except ValueError:
                pass
    return min(2 ** attempt, 32) + random.uniform(0, 1)


def get(session: requests.Session, path: str, params: dict,
        max_attempts: int = 5, timeout: float = 30.0) -> dict:
    """One GET, with retries. Returns parsed JSON.

    Every branch here exists because of a specific way this goes wrong
    in production. Read them as a list of things that have happened to
    somebody.
    """
    url = f"{BASE}/{path}"

    for attempt in range(max_attempts):
        try:
            r = session.get(url, params=params, headers=HEADERS, timeout=timeout)
        except requests.Timeout:
            wait = _sleep_for(attempt, None)
            LOG.warning("timeout, attempt %d/%d, sleeping %.1fs",
                        attempt + 1, max_attempts, wait)
            time.sleep(wait)
            continue
        except requests.ConnectionError as e:
            wait = _sleep_for(attempt, None)
            LOG.warning("connection error (%s), attempt %d/%d, sleeping %.1fs",
                        type(e).__name__, attempt + 1, max_attempts, wait)
            time.sleep(wait)
            continue

        # 204: the query was valid and matched nothing. Not an error.
        if r.status_code == 204:
            LOG.debug("204 no content for %s", params)
            return {"type": "FeatureCollection", "features": [],
                    "metadata": {"count": 0, "status": 204}}

        if r.status_code in RETRY_ON:
            wait = _sleep_for(attempt, r)
            LOG.warning("HTTP %d, attempt %d/%d, sleeping %.1fs",
                        r.status_code, attempt + 1, max_attempts, wait)
            time.sleep(wait)
            continue

        if r.status_code == 400:
            # USGS puts a human-readable reason in the body. Print it --
            # 'Bad Request' on its own tells you nothing.
            raise ApiError(f"400 Bad Request: {r.text.strip()[:400]}")

        if not r.ok:
            raise ApiError(f"HTTP {r.status_code}: {r.text.strip()[:200]}")

        try:
            return r.json()
        except ValueError:
            # A 200 that is not JSON usually means a proxy or a captive
            # portal answered instead of the API.
            raise ApiError(f"200 but body was not JSON: {r.text[:200]!r}")

    raise ApiError(f"gave up after {max_attempts} attempts: {url} {params}")


def count(session: requests.Session, **query) -> int:
    """Ask how many events match BEFORE pulling them.

    Two reasons to do this. It tells you whether you are about to hit
    the 20,000 cap, and it gives you a number to reconcile against at
    the end -- which is the only way to know your pagination did not
    quietly drop a page.
    """
    params = {"format": "geojson", **query}
    body = get(session, "count", params)
    return int(body.get("count", 0))


def fetch_pages(session: requests.Session, page_size: int = 500,
                pause: float = 0.2, **query) -> Iterator[list[dict]]:
    """Yield one page of features at a time.

    USGS paginates with limit + offset, and **offset is 1-based**:
    offset=1 is the first record, not the second. Getting this wrong
    duplicates or skips exactly one row per page, which is small enough
    that nobody notices for months.

    A generator, not a list, so a long pull does not have to fit in
    memory all at once.
    """
    offset = 1
    page_no = 0

    while True:
        params = {"format": "geojson", "limit": page_size,
                  "offset": offset, "orderby": "time-asc", **query}
        body = get(session, "query", params)
        feats = body.get("features", [])
        page_no += 1

        LOG.info("page %d: %d features (offset %d)", page_no, len(feats), offset)
        if not feats:
            return

        yield feats

        # A short page means there is no next one. Asking anyway costs
        # you a request and gets you an empty page -- harmless, but
        # being able to stop is the point.
        if len(feats) < page_size:
            return

        offset += page_size
        time.sleep(pause)   # be a good guest on somebody's free API
