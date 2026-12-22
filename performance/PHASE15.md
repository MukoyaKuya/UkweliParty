# Phase 15 local results

The browser CI job runs scripts/browser.cjs on a disposable debug server
using Chrome at 390 and 1440 CSS pixels. It checks skip navigation, empty
form rejection and keyboard focus, plus seven axe rules on home and join.
External requests are blocked. This does not cover form completion,
screen readers, live integrations or full WCAG conformance.

Two 45-second production-mode trials used 10 homepage clients, one
readiness client and one liveness client, each waiting 100 ms between
responses. Redis was disconnected from its isolated Docker network for
seven seconds per run. The minimum number of completed liveness requests
in a full five-second window rose from 3 to 36 after setting one-second
cache socket timeouts and disabling client retries. All liveness results
were 200. Home and readiness returned 503 while unavailable and recovered
without restarting Gunicorn. Faster failures allowed more 503s during
the interruption. These counts measure responsiveness, not availability.

The timeout assumes low-latency Redis. Check timeout rates and rate-limit
behavior on the deployed network before rollout. Readiness logs identify
the failing dependency. Hosted CI and external alert delivery remain unverified.
