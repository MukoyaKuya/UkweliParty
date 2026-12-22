"""Resolve one database configuration without reading global process state."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import dj_database_url


def database_settings(env: Mapping[str, str], base_dir: Path) -> dict[str, Any]:
    url = env.get("DATABASE_URL")
    if url:
        db = dict(dj_database_url.parse(url, conn_max_age=600, ssl_require=True))
        db["CONN_HEALTH_CHECKS"] = True
        return db

    local_file = base_dir / "db.sqlite3"
    if env.get("DB_ENGINE") == "django.db.backends.postgresql":
        return {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env.get("DB_NAME", local_file),
            "USER": env.get("DB_USER", ""),
            "PASSWORD": env.get("DB_PASSWORD", ""),
            "HOST": env.get("DB_HOST", ""),
            "PORT": env.get("DB_PORT", ""),
            "CONN_MAX_AGE": 60,
            "CONN_HEALTH_CHECKS": True,
        }
    return {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": local_file,
        "CONN_MAX_AGE": 60,
    }
