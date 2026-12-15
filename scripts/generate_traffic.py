#!/usr/bin/env python3
"""Generate realistic traffic against Snip: normal requests plus some errors.

Usage:  python3 scripts/generate_traffic.py [--base-url URL] [--seconds N]
Only the Python standard library is used, so no install is needed.
"""

import argparse
import json
import random
import time
import urllib.error
import urllib.request
from collections import Counter

SITES = [
    "https://github.com",
    "https://grafana.com/docs",
    "https://prometheus.io/docs/introduction/overview/",
    "https://docs.docker.com/compose/",
    "https://www.nisantasi.edu.tr",
]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # we only want to see the 307, not follow it


opener = urllib.request.build_opener(NoRedirect)


def call(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        with opener.open(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, None
    except OSError as e:  # connection refused/reset, timeouts (app restarting)
        print(f"connection failed: {e}")
        time.sleep(1)
        return 0, None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default="http://localhost:8000")
    p.add_argument("--seconds", type=int, default=60)
    p.add_argument("--rps", type=float, default=8, help="requests per second (approx.)")
    a = p.parse_args()

    codes, stats = [], Counter()
    end = time.time() + a.seconds
    print(f"Sending traffic to {a.base_url} for {a.seconds}s ...")
    while time.time() < end:
        roll = random.random()
        if roll < 0.25 or not codes:  # create a link (may hit injected 500s)
            status, body = call("POST", f"{a.base_url}/api/links", {"url": random.choice(SITES)})
            if status == 201:
                codes.append(body["code"])
        elif roll < 0.70:  # follow an existing link (may be slow)
            status, _ = call("GET", f"{a.base_url}/r/{random.choice(codes)}")
        elif roll < 0.85:  # read stats
            status, _ = call("GET", f"{a.base_url}/api/links/{random.choice(codes)}")
        elif roll < 0.93:  # unknown code -> 404 warning
            status, _ = call("GET", f"{a.base_url}/r/does-not-exist-{random.randint(1, 99)}")
        else:  # invalid input -> 422 warning
            status, _ = call("POST", f"{a.base_url}/api/links", {"url": "not-a-url"})
        stats[status] += 1
        time.sleep(random.expovariate(a.rps))

    print("Status code summary:", dict(sorted(stats.items())))


if __name__ == "__main__":
    main()
