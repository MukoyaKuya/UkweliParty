from io import BytesIO, StringIO
from unittest.mock import MagicMock, patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings


@override_settings(
    PRIVATE_MEDIA_BUCKET_NAME="synthetic-private", GS_BUCKET_NAME="synthetic-public"
)
class PrivateStorageProbeTests(SimpleTestCase):
    def run_probe(self, status):
        storage = MagicMock()
        storage.save.return_value = "verification/probe.txt"
        storage.open.return_value = BytesIO(
            b"Ukweli synthetic private storage verification"
        )
        target = "core.management.commands.verify_private_storage"
        with (
            patch(target + ".private_document_storage", return_value=storage),
            patch(
                target + ".requests.get", return_value=MagicMock(status_code=status)
            ) as get,
        ):
            try:
                call_command("verify_private_storage", stdout=StringIO())
            finally:
                storage.delete.assert_called_once_with("verification/probe.txt")
                self.assertFalse(get.call_args.kwargs["allow_redirects"])

    def test_anonymous_denial_passes_and_cleans_up(self):
        self.run_probe(403)

    def test_public_object_fails_and_cleans_up(self):
        with self.assertRaises(CommandError):
            self.run_probe(200)

    def test_server_failure_is_not_treated_as_denial(self):
        with self.assertRaises(CommandError):
            self.run_probe(500)
