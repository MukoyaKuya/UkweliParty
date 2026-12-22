# Local release drill, 12 December 2026

Image b5c75f726fc3, 2 CPUs, 768 MiB, DEBUG=False, PostgreSQL 16, Redis DB 14.
The app used a separate restored database and read-only copy of private files on loopback.

PostgreSQL pg_restore took 5.72 seconds excluding dump, provisioning and file copy.
Counts matched 240 members and 200,000 applications. Recursive diff matched
the source volume (one synthetic PDF). The registering session received
PDF bytes with private and no-store. Another session and the public media
path returned 404. This covers local filesystem access only.

Warm direct Gunicorn GETs via performance/load.cjs on port 18963,
limited to the first three levels, 400 requests each across home, news,
counties and about. No HTTP failures.

| Clients | Requests/s | p50 ms | p95 ms | p99 ms |
| --- | --- | --- | --- | --- |
| 25 | 133 | 161 | 328 | 713 |
| 50 | 153 | 307 | 500 | 530 |
| 100 | 141 | 698 | 937 | 998 |

Headless Chrome, one navigation per viewport, disabled browser cache,
HTTPS subrequests blocked, no throttling, four-second observation.
At 390×900 TTFB was 25 ms, LCP 468 ms and summed layout shifts 0.072.
At 1440×900 these were 70 ms, 756 ms and zero. No interaction sample.

Provisional engineering judgment using ENGINEERING_PLAN.md weights
is 7.8/10. Security 8 (local access checks, bucket policies unverified),
operations 7 (local restore only), change safety 8 (140 tests, hosted CI
unverified), architecture 8 (separate domain services), quality 8
(partial lint/type coverage), stack fit 9 (current workload supported).
Repeat on staging with real asset delivery, object restoration, anonymous
bucket access checks, interactive mobile journeys and sustained mixed traffic.
