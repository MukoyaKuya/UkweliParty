from pathlib import Path
from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase, override_settings
from redis.exceptions import ConnectionError as RedisConnectionError

from config.cache import cache_settings
from config.database import database_settings


class OperationsTests(TestCase):
    def test_redis_failure_and_recovery(self) -> None:
        with patch(
            "django.middleware.cache.get_cache_key",
            side_effect=RedisConnectionError("private"),
        ):
            response = self.client.get("/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.content, b"unavailable")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response["Retry-After"], "5")
        self.assertEqual(self.client.get("/").status_code, 200)

    @override_settings(DEBUG=False)
    def test_public_encoding_variants(self) -> None:
        import gzip

        from django.core.cache import cache

        cache.clear()
        self.addCleanup(cache.clear)
        compressed = self.client.get("/", HTTP_ACCEPT_ENCODING="gzip")
        self.assertEqual(compressed["Content-Encoding"], "gzip")
        self.assertIn("Accept-Encoding", compressed["Vary"])
        with self.assertNumQueries(0):
            repeat = self.client.get("/", HTTP_ACCEPT_ENCODING="gzip")
        self.assertEqual(repeat.content, compressed.content)
        plain = self.client.get("/")
        self.assertNotIn("Content-Encoding", plain)
        self.assertEqual(gzip.decompress(compressed.content), plain.content)

    def test_database_url_takes_precedence_and_requires_tls(self) -> None:
        db = database_settings(
            {
                "DATABASE_URL": "postgresql://localhost/primary",
                "DB_ENGINE": "django.db.backends.postgresql",
                "DB_NAME": "secondary",
            },
            Path("."),
        )
        self.assertEqual(db["NAME"], "primary")
        self.assertEqual(db["OPTIONS"]["sslmode"], "require")
        self.assertEqual(db["CONN_MAX_AGE"], 600)
        self.assertTrue(db["CONN_HEALTH_CHECKS"])

    def test_discrete_postgres_and_sqlite(self) -> None:
        root = Path("project")
        db = database_settings(
            {
                "DB_ENGINE": "django.db.backends.postgresql",
                "DB_HOST": "db",
                "DB_NAME": "trial",
            },
            root,
        )
        self.assertEqual((db["HOST"], db["NAME"]), ("db", "trial"))
        self.assertTrue(db["CONN_HEALTH_CHECKS"])
        self.assertEqual(database_settings({}, root)["NAME"], root / "db.sqlite3")

    def test_readiness(self) -> None:
        self.assertEqual(self.client.get("/ready/").status_code, 200)
        for target, error in (
            ("core.views.health.cache.set", RedisConnectionError("private")),
            ("core.views.health.connection.cursor", OperationalError("private")),
        ):
            with self.subTest(target=target), patch(target, side_effect=error):
                with self.assertLogs("core.views.health", level="WARNING") as logs:
                    response = self.client.get("/ready/")
                dependency = "cache" if "cache" in target else "database"
                self.assertIn(f"dependency={dependency}", logs.output[0])
                self.assertNotIn("private", logs.output[0])
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.content, b"unavailable")
                self.assertEqual(self.client.get("/ping/").status_code, 200)

    def test_production_requires_shared_cache(self) -> None:
        with self.assertRaises(ValueError):
            cache_settings("", debug=False, testing=False)
