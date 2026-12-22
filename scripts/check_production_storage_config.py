"""Verify production startup rejects unsafe media bucket configuration."""

import os
import subprocess
import sys

BASE_ENV = {
    **os.environ,
    "DEBUG": "False",
    "SECRET_KEY": "ci-production-configuration-check-key-839542-unique",
    "ALLOWED_HOSTS": "localhost",
    "CSRF_TRUSTED_ORIGINS": "https://localhost",
    "REDIS_URL": "redis://127.0.0.1:6379/0",
}


def expect_startup_failure(
    *, public_bucket: str | None, private_bucket: str | None, expected: str
) -> None:
    env = BASE_ENV.copy()
    for key, value in (
        ("GS_BUCKET_NAME", public_bucket),
        ("PRIVATE_MEDIA_BUCKET_NAME", private_bucket),
    ):
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value

    result = subprocess.run(
        [sys.executable, "manage.py", "check"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0 or expected not in result.stderr:
        raise SystemExit(
            f"Unsafe media configuration was not rejected.\n"
            f"Exit code: {result.returncode}\n{result.stdout}\n{result.stderr}"
        )


expect_startup_failure(
    public_bucket=None,
    private_bucket=None,
    expected="Production requires separate public and private media buckets",
)
expect_startup_failure(
    public_bucket="shared-media",
    private_bucket="shared-media",
    expected="PRIVATE_MEDIA_BUCKET_NAME must differ from GS_BUCKET_NAME",
)
print("Production rejects missing and shared media buckets")
