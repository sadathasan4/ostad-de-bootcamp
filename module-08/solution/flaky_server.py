#!/usr/bin/env python3
"""A deliberately badly-behaved API, for practising retry logic.

    python solution/flaky_server.py            # serves on :8099

USGS is a well-run service. It will not hand you a 429 because you
asked nicely, and it will not fall over on cue -- which makes it a poor
place to learn what to do when an API misbehaves. This one misbehaves
on demand.

Endpoints:
    /ok                       always 200
    /flaky?fail=3             fails 3 times, then succeeds
    /ratelimited?fail=2       429 twice with Retry-After: 2, then 200
    /slow?seconds=5           sleeps, so you can watch a timeout work
    /garbage                  200 with a body that is not JSON
    /teapot                   418, which is not retryable
    /reset                    forget all the counters

Standard library only. No pip install.
"""
import json
import time
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = 8099
hits = defaultdict(int)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body=None, headers=None, raw=None):
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        payload = raw if raw is not None else json.dumps(body or {}).encode()
        self.send_header("Content-Type",
                         "text/plain" if raw is not None else "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        path = u.path
        hits[path] += 1
        n = hits[path]

        if path == "/reset":
            hits.clear()
            return self._send(200, {"reset": True})

        if path == "/ok":
            return self._send(200, {"ok": True, "attempt": n})

        if path == "/flaky":
            if n <= int(q.get("fail", 3)):
                return self._send(503, {"error": "service unavailable",
                                        "attempt": n})
            return self._send(200, {"ok": True, "attempts_taken": n})

        if path == "/ratelimited":
            if n <= int(q.get("fail", 2)):
                return self._send(429, {"error": "slow down", "attempt": n},
                                  headers={"Retry-After": q.get("retry_after", "2")})
            return self._send(200, {"ok": True, "attempts_taken": n})

        if path == "/slow":
            time.sleep(float(q.get("seconds", 5)))
            return self._send(200, {"ok": True, "slept": q.get("seconds", 5)})

        if path == "/garbage":
            return self._send(200, raw=b"<html>captive portal login</html>")

        if path == "/teapot":
            return self._send(418, {"error": "I will never be a coffee pot"})

        return self._send(404, {"error": "no such endpoint", "path": path})

    def log_message(self, fmt, *args):
        print(f"  [server] {self.address_string()} {fmt % args}")


if __name__ == "__main__":
    print(f"flaky API on http://127.0.0.1:{PORT}")
    print("  /ok  /flaky?fail=3  /ratelimited?fail=2  /slow?seconds=5")
    print("  /garbage  /teapot  /reset\n")
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
