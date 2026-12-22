# Ukweli engineering plan

## Phase 7 implementation notes

- Keep HTTP input, messages and redirects in users/views.py. Both registration forms share validation. The service in users/registration.py owns the transaction and schedules aggregate cache invalidation after commit.
- Keep homepage queries in core/selectors.py and presentation in templates/partials/core/home/. Reuse the existing query budgets when adding relations. The directory query follows the same convention in aspirants/selectors.py.
- config/settings.py assembles database and cache configuration from the environment. Database selection and admin UI configuration live in config/database.py and config/admin_ui.py.
- Install requirements-quality.txt alongside the runtime requirements. Run `python -m mypy` for the four typed modules in pyproject.toml. Ruff checks eight modules listed in the quality workflow. Extend those lists as additional modules are reviewed. Django ORM behavior and generated model fields still require runtime tests.

Keep the Django modular monolith. The main risks are inconsistent deployment settings, personal documents crossing public storage boundaries, and work that runs inside HTTP requests. M-PESA stays outside this programme and remains a mock.

## 1. Release and data protection

The first implementation adds build checks, reconciles migrations, separates private PDFs, restricts browser caching and guards downloads. The following rollout still needs a staging environment.

1. Build from a clean checkout including core migrations 0062 through 0064. Verify the image excludes uploads and secrets. Run the image with PostgreSQL, Redis and separate public and private buckets. The checked-in service.yaml includes separate bucket settings and contains project, image and domain placeholders. Supply actual runtime settings through deployment configuration. Verify anonymous reads of a synthetic private object fail.
2. Back up the database and object inventory. Freeze document generation during cutover. Restrict legacy member_cards/, aspirants/profiles/ and reports/ at the public origin. If bucket policy cannot isolate prefixes, move those objects behind private access before reopening traffic. Nginx rules alone cannot protect cloud URLs.
3. From the new image run python manage.py migrate --noinput and python manage.py migrate_member_cards --include-reports. Resolve any missing or conflicting files before switching traffic. Rerun and expect zero copies. Verify authenticated downloads, denied unrelated sessions, offline behavior after logout, and no public access. Inventory orphan objects separately. Remove public originals only after verification and backup approval.
4. On failure keep public access blocked and pause downloads. Restore from the private backup or roll forward with corrected storage configuration. Never switch back to a writer that publishes personal PDFs.

## 2. Boundaries and code quality

| Area | Change | Acceptance evidence |
| --- | --- | --- |
| Domain ownership | Move membership decisions into users and aspirant submission transitions into aspirants. Extract core monitoring and editorial code behind explicit interfaces. Keep existing URL names. | Import checks prevent new cycles. Route and transaction tests cover success, duplicate and rollback paths. |
| Settings | Separate build, test and runtime configuration. Consolidate Docker entrypoint, legacy start.sh and service configuration. | One documented launch command passes a clean build and staging startup. Invalid runtime configuration fails before serving requests. |
| Frontend | Extract inline scripts from base and registration templates. Use shared field components and versioned assets. | Browser tests cover keyboard navigation, validation, draft resume, uploads and offline fallback. Enforce CSP after checking reports. |
| Privacy | Replace broad staff access with explicit report permissions. Review ID fields, logs, admin exports, backups and retention with data owners. | Role matrix tests cover each sensitive route. Synthetic personal data stays out of telemetry and public storage. |

## 3. Reliability and operations

- Exercise Redis loss and recovery in staging. Sessions use the database. Throttles and page caching still depend on Redis. Confirm recovery without duplicate submissions.
- Measure PDF duration, request latency and memory. Deploy a worker with retries, timeouts, deduplication and job status before disabling eager mode. Dispatch after database commit. Test a worker restart and repeated delivery.
- Capture query counts and p95 latency for home, county listings, registration and reports with representative synthetic data. Set budgets from expected peak traffic. Compare cold and warm caches and verify invalidation after edits.
- Add readiness checks, release identifiers and alerts for error rates, queue age, storage failures and database saturation. Assign incident owners. Agree recovery targets and time a database and object restore.

## 4. Change safety and scoring

Extend CI with PostgreSQL, Redis, a real Celery worker, browser journeys, dependency review and incremental lint and type checks. Test both empty database setup and upgrades from the previous release. Track branch coverage on authorization and state transitions. Require regression tests for production defects.

Proposed score weights are security 25%, reliability and operations 25%, tests and change safety 20%, architecture 15%, code quality 10% and stack fit 5%. Rate each from 0 to 10 using reproducible evidence. Record the commit, environment and results. A local pass supports implementation confidence. Reserve 9.5 for demonstrated staging and operational results with no unresolved release blockers, a successful restore drill and repeatable releases. Reassess after each phase.
