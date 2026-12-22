# Temporary Cloudflare tunnel browser trial

On 12 December 2026 a disposable Phase 20 image with synthetic data was
exposed through an account-less Cloudflare Quick Tunnel. Cloudflare connected
through its Johannesburg edge. The tunnel and container were stopped after
the trial. No named account tunnel credentials were available on the host.

The public home page and readiness endpoint returned HTTP 200. Chrome ran
the full browser registration, member card PDF download and unrelated-session
denial checks at 390 and 1440 pixels. All passed.

Lighthouse 13.8.0 results through the tunnel:

| Profile | Score | FCP | LCP | CLS | TBT | Server response |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mobile | 0.75 | 2.1 s | 2.9 s | 0.069 | 420 ms | 780 ms |
| Desktop | 0.78 | 1.8 s | 2.1 s | 0.004 | 0 ms | 210 ms |

A read-only 10-client, 120-request ramp returned 119 HTTP 200 responses and
one transport error, at about 5 requests per second. A 5-client, 40-request
repeat returned 40 HTTP 200 responses, with p50 613 ms, p95 1,113 ms and
about 7 requests per second.

These measurements include the account-less tunnel and this host's network,
Docker and debug server. Lighthouse performance scores and latency reflect
the tunnel path as well as the application. The short ramp is not a capacity
test. This is not a production deployment or production data test. Repeat
capacity and browser tests on a configured staging service before setting
traffic targets.
