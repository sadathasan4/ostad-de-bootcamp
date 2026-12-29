"""TODO 1-4 live here: everything that talks to the API.

Copy this folder into your own repo as week-08/ and fill in the TODOs.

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

# TODO 1 - identify yourself.
#   A free public API has no idea who you are except from this header.
#   Put the project name and a contact address in it. "python-requests/2.x"
#   is how you get rate-limited first when the service is busy.
HEADERS = {
    "User-Agent": "CHANGE-ME",
    "Accept": "application/geo+json",
}

# TODO 2 - which statuses are worth retrying?
#   Think about it before you fill it in: retrying a 404 just means
#   asking the same wrong question five times. Retrying a 400 is worse,
#   because you are hammering someone over YOUR bug.
RETRY_ON = set()          # <- replace

HARD_CAP = 20_000


class ApiError(RuntimeError):
    """The API said no in a way that retrying will not fix."""


def _sleep_for(attempt: int, response: requests.Response | None) -> float:
    """TODO 3 - how long to wait before trying again.

    Two rules:
      a) Exponential backoff. 1s, 2s, 4s, 8s... and cap it, or your
         fifth retry waits half a minute.
      b) Add a little randomness ("jitter"). Without it, fifty clients
         that all got a 429 at the same moment all come back at the
         same moment, and you have rebuilt the stampede.

    And one override: if the response carries a Retry-After header, the
    server has told you how long to wait. Use that number instead of
    your own. It knows and you are guessing.
    """
    raise NotImplementedError("TODO 3: backoff")


def get(session: requests.Session, path: str, params: dict,
        max_attempts: int = 5, timeout: float = 30.0) -> dict:
    """TODO 4 - one GET, with retries. Return parsed JSON.

    Handle these, in roughly this order. Every one of them is a real
    thing that happens:

      requests.Timeout        -> wait and retry
      requests.ConnectionError-> wait and retry (wifi dropped, DNS blip)
      204 No Content          -> valid query, zero matches. NOT an error.
                                 Return an empty FeatureCollection.
      status in RETRY_ON      -> wait and retry
      400 Bad Request         -> raise. USGS explains why in the BODY,
                                 so include r.text in your message --
                                 "400 Bad Request" alone tells you nothing.
      any other 4xx/5xx       -> raise
      200 but r.json() raises -> raise. A 200 that is not JSON is
                                 usually a captive portal or a proxy
                                 answering instead of the API.

    After max_attempts, raise ApiError. Never return None -- a caller
    that gets None will write an empty file and call it a success.
    """
    raise NotImplementedError("TODO 4: the request loop")


def count(session: requests.Session, **query) -> int:
    """TODO 5 - ask how many events match, before pulling any.

    GET {BASE}/count with format=geojson and the same filters. The body
    is {"count": N}.

    Two reasons this is worth a whole extra request:
      - it warns you before you hit the 20,000 cap
      - it gives you a number to check your final row count against,
        which is the only way to know pagination did not drop a page
    """
    raise NotImplementedError("TODO 5: the count endpoint")


def fetch_pages(session: requests.Session, page_size: int = 500,
                pause: float = 0.2, **query) -> Iterator[list[dict]]:
    """TODO 6 - yield one page of features at a time.

    USGS paginates with `limit` and `offset`.

    Read this twice: **offset is 1-based**. offset=1 is the FIRST
    record. If you start at 0 or step wrong, you duplicate or skip
    exactly one row per page -- too small for anyone to notice, big
    enough to make every number you publish wrong.

    Loop:
      - request a page (limit=page_size, offset=offset, orderby=time-asc)
      - if it came back empty, stop
      - yield it
      - if it came back SHORTER than page_size, that was the last one
      - otherwise advance the offset and sleep `pause` seconds

    Make it a generator (yield), not a list. A long pull should not
    have to fit in memory all at once.
    """
    raise NotImplementedError("TODO 6: pagination")
