# Phase 11 local comparison, 12 December 2026

Run `node performance/load.cjs 18963 100` followed by
`node performance/load.cjs 18964 100`. Both previews used the restored
Phase 10 database, two CPUs and 768 MiB each. Phase 11 used its own Redis
container. Each level made 400 anonymous gzip requests across four warm
routes. No errors occurred in 2,400 requests. The hit counter measures
an edge header and cannot measure Django cache hits.

| Clients | Old p95 ms | New p95 ms | Old requests/s | New requests/s |
| --- | --- | --- | --- | --- |
| 25 | 313 | 148 | 181 | 248 |
| 50 | 489 | 262 | 157 | 250 |
| 100 | 942 | 570 | 146 | 244 |

Run `python performance/redis-drill.py` only on this disposable setup.
It stops and restarts ukweli-phase11-redis. Liveness stayed at 200.
Readiness and home returned 503 with no-store during the outage and
200 on the check two seconds after restart. This drill covers anonymous
reads. Session writes and in-flight submissions still need staging tests.

The selected cloud project returned no matching staging or Ukweli services
or buckets. Cloud IAM, object recovery and production latency remain unverified.
