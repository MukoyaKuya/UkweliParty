"""Run with manage.py shell on the isolated Docker trial only."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from statistics import median

from django.conf import settings
from django.db import connections
from django.test import Client
from core.models import County
from users.models import Member

if (settings.DATABASES["default"]["NAME"] != "ukweli_trial"
        or settings.DATABASES["default"]["HOST"] != "ukweli-perf-db"
        or Member.objects.exists()):
    raise RuntimeError("Requires an empty disposable trial membership table")

county = County.objects.first().pk


def register(i):
    client = Client(enforce_csrf_checks=True, HTTP_HOST="localhost",
                    REMOTE_ADDR=f"192.0.2.{i + 1}")
    try:
        client.get("/join/", secure=True)
        data = dict(surname="Synthetic", other_names="Trial", county=county,
                    id_number=str(81000000 + i), phone_number="0700000000",
                    csrfmiddlewaretoken=client.cookies["csrftoken"].value)
        start = time.perf_counter()
        response = client.post("/join/", data, secure=True, HTTP_ORIGIN="https://localhost")
        elapsed = (time.perf_counter() - start) * 1000
        if response.status_code != 302 or response.url != "/join/success/":
            raise RuntimeError(f"Unexpected registration response {response.status_code}")
        return elapsed
    finally:
        connections.close_all()


samples = []
started = time.monotonic()
with ThreadPoolExecutor(max_workers=4) as pool:
    for batch in range(60):
        samples.extend(pool.map(register, range(batch * 4, batch * 4 + 4)))
        time.sleep(max(0, started + batch + 1 - time.monotonic()))
count = Member.objects.count()
assert count == len(samples) == 240
print(json.dumps(dict(rows=count, seconds=time.monotonic() - started,
                      median_ms=median(samples), p95_ms=sorted(samples)[227])))
