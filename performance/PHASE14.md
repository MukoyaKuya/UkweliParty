# Phase 14 local evidence, 12 December 2026

Image d4d60e60d879, PostgreSQL 16, Redis 7, two Gunicorn workers, two CPUs,
768 MiB. The isolated network had no public ports. The Python load client
shared the web container CPU and emulated a TLS terminator on loopback.
It sent secure cookies locally and supplied the HTTPS origin and proxy headers.
Two setup attempts received CSRF denials before that correction.

| Threads per worker | 920 GETs p95 | 40 registration POSTs p95 | DB connections after run including observer |
| --- | ---: | ---: | ---: |
| 4 | 476 ms | 525 ms | 9 |
| 2 | 367 ms | 313 ms | 5 |

Each run used 20 concurrent clients, 40 visitors, and 40 additional
untimed CSRF form fetches. Run mixed.py via stdin inside web14 with
OFFSET=0 then 100 on a fresh trial14 database with county 1.
All 80 registrations persisted. Four threads ran first. Cache warming,
small sample size and a single county limit conclusions. Repeat in both
orders on staging before changing the default. The duplicate ID lookup
used an existing index-only scan. No additional index was justified.

Two Celery worker processes handled duplicate deliveries for eight members.
All 16 jobs returned, with eight distinct PDF files. With writes stopped,
run the following on the isolated network with disposable credentials.

```sh
docker run --rm --network ukweli14 -e PGHOST=db14 -e PGPASSWORD=trial -e POSTGRES_DB=trial14 -v docs14:/docs:ro -v "$PWD/performance/restore14.sh:/restore.sh:ro" postgres:16-alpine sh /restore.sh
```

The script creates a fresh database on db14, compares member UUIDs and
card paths, checks copied bytes and verifies PDF headers. Eight passed.
The drill does not establish recovery from losing the database host or
cloud storage. Use disposable infrastructure only.

The installed Python package audit fell from 73 advisory entries across
five packages to zero after upgrades. npm production audit returned zero.
Hosted CI and live bucket permissions remain unverified.

## Engineering judgment

Using the engineering plan weights, the provisional score is 8.3/10.

| Area | Weight | Score | Evidence and remaining gap |
| --- | ---: | ---: | --- |
| Security | 25% | 8.5 | Runtime audit, proxy fallback and access tests. Cloud IAM pending. |
| Reliability and operations | 25% | 8 | Local restore and duplicate jobs passed. Cross-host recovery pending. |
| Change safety | 20% | 8.5 | 148 tests passed in the image. Hosted CI and browser journeys pending. |
| Architecture | 15% | 8 | Modular Django services. Shared cache and throttle dependency persists. |
| Code quality | 10% | 8 | Five typed modules. Wider coverage still needed. |
| Stack fit | 5% | 9 | PostgreSQL and Redis handled the local mix. Peak production demand unknown. |
