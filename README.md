# Ukweli Party

## Cloudflare preview

Run `python scripts/tunnel.py` from the project environment. It starts Cloudflare
and a local server on an available port, configures the generated hostname and
CSRF origin, and serves public uploaded images alongside static assets.
Debug pages stay disabled and private applicant files and member cards remain
blocked. Keep the command running. Press Ctrl+C to stop the preview.
Use this launcher for future tunnels so image serving is configured consistently.

Django modular monolith with membership, aspirant applications, editorial content,
commerce and donations. M-PESA is currently a mock.

## Local development

Use Python 3.12 and install `requirements.txt` and `requirements-quality.txt`
with `-c requirements-constraints.txt`. Copy `.env.example` to `.env`, set
`DEBUG=True`, clear `DATABASE_URL` to use SQLite, and set
`ALLOWED_HOSTS=localhost,127.0.0.1`. Run `python manage.py migrate`, then
`python manage.py runserver`. Never commit runtime credentials or uploads.

Run `python manage.py test`, `python manage.py check`, and
`python manage.py makemigrations --check --dry-run` before release.
The quality workflow additionally exercises PostgreSQL, Redis, a Celery worker,
browser registration and access denial, and the production container.

## Newswire editorial access

Run the migrations to create the **Editorial** group. In **Users & Groups**,
super admins can select **Editorial** when adding an account. This enables
staff status and adds the group. For an existing account, enable **Staff
status**, leave **Superuser status** disabled, and assign the **Editorial**
group. Editors sign in at `/editorial/login/` with their own account.

Editors save articles as drafts, then select **Submit drafts for review** on
the Newswire list. Submitted drafts are locked for editors. Super admins can
publish from the review queue or return an article to draft for changes. Use a
YouTube or Vimeo link for videos larger than 50 MB. Draft articles stay out of
public listings, but their uploads use public media storage. Only upload media
cleared for public release.

## Release source

Run `python scripts/release_source.py` in a committed checkout to verify
that the working tree is clean and record the release commit. To export the
committed source, run `python scripts/release_source.py --archive release.tar`
with a new output path. The archive contains tracked files from that commit.
Build and test from the same commit.

## Release and worker

Build `docker build -t ukweli-release:local .` from the reviewed release checkout.
Run `pwsh -File scripts/recovery_drill.ps1 -Image ukweli-release:local` to test
duplicate jobs, Redis failure and database/document restoration in disposable
containers. The drill does not validate cloud IAM or cloud backup restoration.
Alternatively, run `python scripts/local_recovery_drill.py` using the installed
project environment. It creates disposable PostgreSQL and Redis containers,
uses temporary document storage, verifies a restore, and removes those resources.

Deploy web and worker using the same immutable image digest and runtime database,
Redis and bucket configuration. Set `UKWELI_IMAGE` to that digest and
`UKWELI_RUNTIME_ENV` to a protected runtime environment file, then run
`docker compose -f compose.worker.yml up -d`. Production defaults to queued tasks. Start and verify the worker before
switching web traffic to the new release. For a staged rollout without a
worker, explicitly set `CELERY_TASK_ALWAYS_EAGER=True` on web instances
temporarily. Local development defaults to inline execution. The worker requires a host with
continuous CPU allocation. Check its health and complete a synthetic registration
and document download before setting `CELERY_TASK_ALWAYS_EAGER=False` on web.
The worker manifest uses the existing shared Redis endpoint.

Run migrations once as a release job. `service.yaml` is a deployment template
whose project, image and domain placeholders must be supplied for the target.
See [RELEASE_CHECKS.md](RELEASE_CHECKS.md) for the storage cutover and rollback.

## Private storage verification

With staging settings and credentials, run
`python manage.py verify_private_storage`. This writes a synthetic object,
compares an authenticated read, requires anonymous HTTP denial, and deletes
the probe. It does not certify legacy object ACLs.
Run `python manage.py migrate_member_cards --include-reports --include-application-photos --audit-only`
to inventory referenced legacy public files and missing private copies.
Keep audit output restricted. Complete the documented legacy cutover before rollout.

Record the release commit, image digest, CI result, staging storage verification,
worker smoke result and recovery timings with each release. Local tests alone
do not establish staging readiness.

## Code ownership

`users` owns membership, `aspirants` owns applications, `commerce` owns vendors
and products, and `finance` owns donations. `core/views/editorial.py` owns news
HTTP handlers. Shared selectors contain read queries and services own writes.
Public view exports remain in `core/views/__init__.py` to preserve route imports.
