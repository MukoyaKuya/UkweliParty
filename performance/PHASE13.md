# Phase 13 local measurements

On 12 December 2026, each run used two Gunicorn workers, two CPUs,
768 MiB, the phase10 PostgreSQL restore and Redis database 12.
Run `node performance/load.cjs 18965 100 12` against the local preview.
The final argument sets seconds per concurrency level. Each client waits
for each response. The four warm GET routes use gzip. The runner exits
with failure on request errors, p95 above one second or low host memory.

| Image and threads per worker | Clients | Successful requests | Requests/s | p95 ms |
| --- | ---: | ---: | ---: | ---: |
| Phase 12, four | 25 | 3106 | 255 | 153 |
| Phase 12, four | 50 | 2974 | 244 | 355 |
| Phase 12, four | 100 | 2964 | 239 | 588 |
| Phase 12, two | 25 | 3617 | 300 | 117 |
| Phase 12, two | 50 | 3453 | 284 | 274 |
| Phase 12, two | 100 | 3178 | 260 | 472 |
| Phase 13, two | 25 | 3696 | 307 | 121 |
| Phase 13, two | 50 | 3474 | 285 | 238 |
| Phase 13, two | 100 | 3431 | 277 | 471 |

All runs completed without request errors. The two-thread setting is
available through WEB_THREADS. Four remains the default pending longer
mixed traffic measurements including uploads, slow clients and writes.

MasterCheck now records route patterns and omits request parameters,
forwarded IPs and raw exception messages for new request exceptions.
Existing events, explicit diagnostic messages and external logs require
separate review. No matching staging project was found in the visible
project list. Bucket IAM and deployed recovery remain unverified.
