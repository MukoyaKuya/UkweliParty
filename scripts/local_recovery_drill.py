"""Exercise worker and restore using local Python and disposable Docker services."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, cwd=ROOT, **kwargs)


def main():
    prefix = "ukweli-local-drill-" + uuid4().hex[:8]
    created = []
    with tempfile.TemporaryDirectory(prefix=prefix) as directory:
        private = Path(directory) / "private"
        env = {
            **os.environ,
            "DEBUG": "True",
            "ALLOWED_HOSTS": "testserver",
            "DATABASE_URL": "",
            "GS_BUCKET_NAME": "",
            "PRIVATE_MEDIA_BUCKET_NAME": "",
            "PRIVATE_MEDIA_ROOT": str(private),
            "GOOGLE_CLOUD_PROJECT": "",
            "SENTRY_DSN": "",
            "CELERY_TASK_ALWAYS_EAGER": "False",
            "DB_ENGINE": "django.db.backends.postgresql",
            "DB_NAME": "ukweli_ci",
            "DB_USER": "postgres",
            "DB_PASSWORD": "drill",
            "DB_HOST": "127.0.0.1",
        }
        try:
            for kind, image, port, extra in (
                (
                    "db",
                    "postgres:16-alpine",
                    "5432",
                    ["-e", "POSTGRES_PASSWORD=drill", "-e", "POSTGRES_DB=ukweli_ci"],
                ),
                ("redis", "redis:7-alpine", "6379", []),
            ):
                name = prefix + "-" + kind
                run(
                    "docker",
                    "run",
                    "-d",
                    "--name",
                    name,
                    "-p",
                    f"127.0.0.1::{port}",
                    *extra,
                    image,
                )
                created.append(name)
                address = run(
                    "docker", "port", name, port, capture_output=True
                ).stdout.strip()
                host_port = address.rsplit(":", 1)[1]
                if kind == "db":
                    env["DB_PORT"] = host_port
                else:
                    for key in (
                        "REDIS_URL",
                        "CELERY_BROKER_URL",
                        "CELERY_RESULT_BACKEND",
                    ):
                        env[key] = f"redis://127.0.0.1:{host_port}/0"
            db = prefix + "-db"
            run(
                "docker",
                "exec",
                db,
                "sh",
                "-ec",
                "for i in $(seq 1 30); do pg_isready -h localhost -U postgres && exit 0; sleep 1; done; exit 1",
            )
            run(
                sys.executable,
                "manage.py",
                "migrate",
                "--noinput",
                env=env,
                stdout=subprocess.DEVNULL,
            )
            for script in ("ci_worker.py", "seed_recovery_drill.py"):
                run(
                    sys.executable,
                    "manage.py",
                    "shell",
                    "-c",
                    (ROOT / "scripts" / script).read_text(),
                    env=env,
                )
            for _ in range(2):
                run(
                    sys.executable,
                    "manage.py",
                    "reissue_member_cards",
                    "--apply",
                    "--limit",
                    "1",
                    env=env,
                )
            run(
                "docker",
                "exec",
                db,
                "sh",
                "-ec",
                "pg_dump -U postgres -Fc ukweli_ci -f /tmp/drill.dump && createdb -U postgres restored && pg_restore -U postgres -d restored /tmp/drill.dump",
            )
            restored = Path(directory) / "restored"
            shutil.copytree(private, restored)
            env.update(DB_NAME="restored", PRIVATE_MEDIA_ROOT=str(restored))
            run(
                sys.executable,
                "manage.py",
                "shell",
                "-c",
                (ROOT / "scripts/verify_recovery_drill.py").read_text(),
                env=env,
            )
        finally:
            for name in reversed(created):
                run("docker", "rm", "-f", name)


if __name__ == "__main__":
    main()
