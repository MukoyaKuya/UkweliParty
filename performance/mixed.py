"""Run inside the disposable web14 container with python via stdin."""

import os
from concurrent.futures import ThreadPoolExecutor
from math import ceil
from time import perf_counter

import requests

if os.getenv("DB_HOST") != "db14" or os.getenv("DB_NAME") != "trial14":
    raise RuntimeError("Requires the Phase 14 sandbox")

base = "http://localhost:8080"


def visitor(i):
    samples = []
    with requests.Session() as client:
        client.headers.update({"X-Forwarded-Proto": "https", "X-Forwarded-For": f"192.0.2.{i+1}"})
        for j in range(24):
            # Loopback emulates a TLS terminator. Forward secure cookies locally.
            for cookie in client.cookies:
                cookie.secure = False
            start = perf_counter()
            if j == 8:
                page = client.get(base + "/join/", timeout=10)
                page.raise_for_status()
                for cookie in client.cookies:
                    cookie.secure = False
                data = dict(surname="Synthetic", other_names="Trial", county=1,
                            id_number=str(81000000 + i + int(os.environ["OFFSET"])),
                            phone_number="0700000000", csrfmiddlewaretoken=client.cookies["csrftoken"])
                start = perf_counter()
                r = client.post(base + "/join/", data=data, timeout=10, allow_redirects=False,
                                headers={"Origin": "https://localhost:8080"})
                if r.status_code != 302 or r.headers["Location"] != "/join/success/":
                    raise RuntimeError(f"Registration failed {r.status_code}")
                kind = "post"
            else:
                path = ("/", "/news/", "/counties/", "/about/")[j % 4]
                r = client.get(base + path, timeout=10, allow_redirects=False)
                if r.status_code != 200:
                    raise RuntimeError(f"Read failed {r.status_code}")
                kind = "get"
            samples.append((kind, (perf_counter() - start) * 1000))
    return samples


with ThreadPoolExecutor(20) as pool:
    results = [item for group in pool.map(visitor, range(40)) for item in group]
for kind in ("get", "post"):
    times = sorted(t for k, t in results if k == kind)
    print(kind, len(times), "p95 ms", round(times[ceil(len(times) * .95) - 1]))
