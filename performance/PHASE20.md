# Phase 20 release configuration closeout

Production settings now require a public media bucket and a distinct private
media bucket. Missing values or using the same bucket fail during Django
startup. The Docker `collectstatic` build step supplies separate placeholder
bucket names, which are only used during the build command.

Local verification on the Phase 20 image:

- Production settings without bucket names failed during initialization.
- `check --deploy --fail-level WARNING` passed with distinct bucket names.
- `makemigrations --check --dry-run` reported no changes.
- The full Django suite passed, 148 tests.
- The offline Docker image build passed.
- A new CI guard rejects missing or shared bucket names, and it passed locally.

This does not verify live bucket IAM, a staging rollout, external availability,
hosted CI, alerting, or a cloud restore drill. Those require deployment
infrastructure and operational access. The overall engineering score should
not be raised to 9.5 based on local checks alone.
