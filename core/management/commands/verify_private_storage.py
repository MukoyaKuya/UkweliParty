"""Exercise private storage using a disposable synthetic object."""

from urllib.parse import quote
from uuid import uuid4

import requests
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError

from core.storage import private_document_storage


class Command(BaseCommand):
    help = (
        "Verify private bucket write/read and anonymous denial, then delete the probe."
    )

    def handle(self, *args, **options):
        bucket = settings.PRIVATE_MEDIA_BUCKET_NAME
        if not bucket or bucket == settings.GS_BUCKET_NAME:
            raise CommandError(
                "Configure a separate private bucket before verification."
            )
        storage = private_document_storage()
        payload = b"Ukweli synthetic private storage verification"
        name = storage.save(f"verification/{uuid4()}.txt", ContentFile(payload))
        try:
            with storage.open(name, "rb") as probe:
                if probe.read() != payload:
                    raise CommandError(
                        "Authenticated storage read differs from the write."
                    )
            url = f"https://storage.googleapis.com/{quote(bucket, safe='')}/{quote(name, safe='/')}"
            response = requests.get(url, timeout=20, allow_redirects=False)
            if response.status_code not in (403, 404):
                raise CommandError(
                    f"Anonymous access was not denied (HTTP {response.status_code})."
                )
        finally:
            storage.delete(name)
        self.stdout.write(
            self.style.SUCCESS("Private write/read and anonymous denial verified.")
        )
