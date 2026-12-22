# Release checks

## Phase 12 session transition

Apply the sessions migrations before rollout. Web instances now use the
database session backend. Drain old instances together to avoid mixing
session stores. Existing Redis-only sessions lose login and registration
access. Arrange support for unfinished card downloads before cutover.
Avoid reverting to a store containing stale authenticated sessions.
Schedule `python manage.py clearsessions` daily and monitor session table
growth and database latency.

The worker smoke check uses an isolated database and local private files.
It injects one transient renderer failure and verifies Celery retries successfully without rendering again on duplicate delivery. After duplicate PDF delivery it directs Django's cache to a closed loopback
port. Availability must recover when the override ends. The existing card
must remain downloadable only by its owner, and both registration routes
must return 503 before accepting writes during the outage.

Exercise concurrent submissions and worker termination against staging
storage before rollout. A database rollback cannot remove a PDF already
uploaded to an external bucket. Check for orphaned files after interruption.

## Performance

Run `python manage.py test core.tests.test_performance` against the disposable test database. The 47-county fixture budgets six cold homepage queries, four county queries, five dashboard aggregate queries and zero on warm anonymous reads. This fixture excludes uploaded images. Benchmark thumbnail generation and realistic data volumes separately. The news and gallery lists show 12 posts and the aspirant list shows 24 profiles per page.

Before claiming a speed target, measure cold and warm p95 server latency, errors and query time under representative traffic. Record mobile LCP, CLS and INP on the deployed build. Include an authenticated session and a slow network. Compare against the preceding release with matching data and cache state.

## Access changes

Grant the following Django model permissions only to designated roles before rollout.

| Workflow | Required access |
| --- | --- |
| Member card | Registering session or users.view_member |
| Aspirant profile and report downloads | Staff and aspirants.view_aspirantregistration |
| Analytics | Staff with users.view_member, finance.view_donation and aspirants.view_aspirantregistration |
| MasterCheck | Staff and core.view_errorissue. Detail also requires view_errorevent. Changes require change_errorissue and deletion also requires delete_errorissue. Diagnostics require add_errorevent and pruning requires delete_errorevent. |

Follow the private storage cutover in ENGINEERING_PLAN.md. Verify preview, download and denial paths on staging and verify the public bucket contains no legacy private documents.

## Worker and health

Use the same revision, PostgreSQL, private and public stores and broker for web and worker. Use persistent shared storage across instances. Start a dedicated worker with `celery -A config.celery:app worker --loglevel=INFO --concurrency=2`. Start with DEBUG=False and CELERY_TASK_ALWAYS_EAGER=False on the worker. Check worker connectivity and process a synthetic document before setting the web flag to False. Keep inline execution until the worker is available. To roll back, restore inline mode on the web service and drain queued work before stopping workers.

Use /ping/ for liveness and /ready/ for database and cache readiness over HTTPS. Readiness does not check queue consumption. Alert separately on oldest queued job, worker failures, database saturation, storage errors and error rates. Exercise worker interruption and simultaneous duplicate jobs before scaling concurrency. Confirm database and object backups can be restored together.

## Release evidence

The quality workflow uses disposable PostgreSQL and Redis services. Django unit tests isolate cache state and run tasks eagerly. A separate smoke check runs a Celery worker with Redis, creates a PDF and repeats the job. Run this only on the disposable CI database. Require a successful image build and staging verification before rollout. No production data changes are part of the local checks.

## Applicant privacy cutover

1. Pause applicant writes and drain any PDF workers. Back up PostgreSQL and
   inventory the public applicant photo prefix before deploying.
2. Check for duplicate non-draft applicant IDs. Resolve duplicate records
   with the application owner before running migration 0008. The migration
   preserves existing records and fails if the constraint cannot be applied.
3. With the new revision and both bucket credentials configured, run
   `python manage.py migrate_member_cards --include-reports --include-application-photos`.
   The command copies files and compares checksums. It leaves originals in place.
4. Verify applicant photos and PDFs with authorized staff and an unauthenticated
   browser. Withdraw public access to legacy objects and invalidate any CDN
   copies after verification. Keep any required rollback copy private.
5. Reissue membership cards where needed. Existing issued PDFs retain their
   original QR contents. Review retention for expired drafts and attached files
   before enabling scheduled deletion. The seven-day limit controls draft access.
6. Keep a maintenance window until storage checks and a resume-and-submit smoke
   test pass. Avoid rolling back to public storage configuration after cutover.

## Recovery drill

Run from a clean release commit and record the image digest and migration state.
Restore the database backup and matching object versions into isolated storage.
Check a synthetic membership card, applicant photo, profile PDF, PDF worker
retry, and Redis interruption. Measure restore time and the age of the newest
recovered record against the agreed recovery objectives. Record owners for
database restoration, bucket recovery, and release rollback. Roll back by image
digest only after confirming storage and schema compatibility.

Log route templates for sensitive registration paths. Drop or restrict access to
raw paths containing draft tokens in application, proxy and cloud access logs.
Check that backups and log exports inherit the same access and retention policy
as the source data.

## Legacy remediation and executable recovery drill

- Run `python manage.py migrate_member_cards --include-reports --include-application-photos --audit-only` to count referenced public originals and missing private copies. Run without `--audit-only` to copy and verify. Keep an inventory of source object names in restricted storage before reissuing cards because reissue changes the database pointer.
- Run `python manage.py reissue_member_cards` to report eligible cards. Pilot a replacement with `--apply --member-uuid UUID`, then use `--apply --limit 100` in batches. New cards omit the printed national ID and use an opaque QR value. The command preserves old objects so the release operator can retain private backups and retire public originals after verification.
- Run `./scripts/recovery_drill.ps1` from PowerShell 7 with Docker and the local `ukweli-release:local` image. It creates isolated PostgreSQL and Redis services, exercises a real Celery worker and duplicate delivery, simulates cache failure, reissues a synthetic legacy card, and restores a database dump and private object archive. It checks the restored downloads and removes its disposable infrastructure.
- For a live drill, use a separate staging service and private bucket with public access prevention. Use a synthetic applicant and member, verify authenticated writes and reads through the runtime identity, verify anonymously that the synthetic private object cannot be fetched, and exercise worker consumption and restore from an actual bucket backup. Record elapsed recovery time, credential scope, and the freshness of the recovered data.

## Manifesto copy update

Run `python manage.py update_ukweli_manifesto` to publish the eight researched briefs to the deployment database. Use `--slug essential-services` to apply an individual brief. The command updates policy descriptions and the matching country examples in place. It retains titles, summaries, impact fields, URLs, and unrelated records. Back up any staff edits to the targeted descriptions and examples before applying the command. The definitive source links are included within each brief.
