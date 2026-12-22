# Ukweli preview engineering audit

## Follow-up trial on 12 December 2026

The read-only trial runs at http://127.0.0.1:18982/ with 47 synthetic counties and 30 articles. The earlier results below remain the baseline.

- With two Gunicorn workers, four threads each and keep-alive increased to ten seconds, two direct ramps on port 18963 completed 3,400 requests without resets. At 100 clients p95 was 804 and 871 ms. At 250 it rose to 2548 and 2154 ms. Both runs stopped there. This isolates connection reuse as a plausible contributor, without proving the cause. See trial-1.jsonl and trial-2.jsonl. The temporary port 18963 server was stopped after testing.
- The new default uses these worker settings and a 60-second timeout. Validate database connection limits and memory before applying this profile on smaller instances.
- Two warm mobile Lighthouse audits scored 96 with a CPU warning. LCP was about 2.5 seconds and CLS 0.069. These miss the stricter internal budgets. See after-mobile.json and repeat-mobile.json. One trace attempt failed before the successful runs. Browser measurements used a read-only Nginx cache. Do not extrapolate to external networks.
- The 60-second Django client test used four concurrent submissions each second with separate synthetic clients and CSRF checks. All 240 committed. Median POST 54.7 ms and p95 197.5 ms exclude GET setup, Gunicorn and network time. See registration.py and registration.json. Run only on a fresh disposable trial clone.
- Kombu rejected redis-py 5.2.1 at worker startup. After updating to 6.4.0, one task remained queued in Redis during worker downtime. Restarting the worker produced one PDF. This tests queued work and graceful downtime, not a crash during execution.
- The host PostgreSQL container restored a custom-format dump to a separate database. Source and restored ordered member row checksums matched across 240 rows. An independent volume restored from a tar archive supplied the referenced PDF to Django. Verified SHA-256 bce67efed86333199641ec007d0deecfcb0555f5e9b4fb3aa0d43d6c636bfc38. This was a local restore, with no cloud failover.
- Nginx now re-resolves its upstream through Docker DNS after an application restart. Production sign-off still requires an authorized external path, sustained network write tests, controlled failure testing and a capacity target.

## Earlier engineering audit

12 December 2026. Local synthetic data, 47 counties and 30 news posts. The Docker preview at http://127.0.0.1:18952/ uses a read-only Nginx allowlist. Cloudflare exposure was blocked by the execution policy. No public latency, real-user interactions or write throughput were measured.

## Decision

The preview is suitable for local review. Hold production capacity sign-off. Direct Gunicorn traffic failed at 100 clients on both runs. At 25 and 50 clients there were no errors, but p95 exceeded the 100 ms cached server goal. A sample showed the web container using 198% CPU with two CPUs allocated. Investigate CPU profiles, keep-alive expiry and socket reuse under load before increasing concurrency. Connection resets were observed, and their cause is unconfirmed.

## Reproduce the load test

With the preview running, use `node performance/load.cjs 18953` for Gunicorn or `node performance/load.cjs 18952` for Nginx. Run them separately. The image uses Python 3.12, Gunicorn with two workers and four threads each, PostgreSQL 16 and Redis 7. The preview overrides the Dockerfile worker defaults. The verified image layers the final frontend onto the successfully built runtime and reruns collectstatic. The cache configuration is preview-only. Do not apply it to authenticated or personalized traffic.

The driver warms four routes, then loops through home, news, counties and about. Each client waits for one response before requesting another. The stages use at least 400 requests or two per client. These are short bursts. p95 measures successful response completion in milliseconds. Errors, p95 above 1 s or low free memory stop escalation. The first run records counts, and the repeat also records transport errors.

| Clients | Gunicorn p95, first / repeat | Nginx p95, first / repeat |
| ---: | ---: | ---: |
| 25 | 257 / 378 | 69 / 98 |
| 50 | 418 / 677 | 105 / 283 |
| 100 | 932 / 806, failures on both | 257 / 599 |
| 250 | stopped | 551 / 1015 |
| 500 | stopped | 1940 / stopped |

All 4,400 Nginx responses were cache hits. The first direct 100-client stage had 3 failures of 400. The repeat ended early after 7 resets in 103 attempts. The uncached registration workload needs a separate staging test.

## Browser and release checks

Three clean Chrome contexts per viewport on Docker, no CPU or network throttling. Median desktop FCP and LCP were both 1056 ms, CLS 0.0495. Mobile emulation produced 696 ms FCP, 864 ms LCP and zero observed shift. The observation window was 3.5 seconds after DOMContentLoaded. A welcome modal can obscure content. No INP sample was collected.

Lighthouse summaries cover the optimized Waitress preview with Docker-backed data services. Mobile scored 91 with a CPU warning and desktop scored 99. Docker Lighthouse failed twice with NO_NAVSTART. Rerun on controlled staging hardware. Check page visibility after dismissing the modal and collect field measurements before claiming the target.

137 Django tests passed locally. The container passed deployment, dependency, readiness and migration checks. Public tunnel verification, sustained traffic, production storage permissions, worker recovery and backup restoration remain open.
