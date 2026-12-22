from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase, override_settings


@override_settings(DEBUG=False, ROOT_URLCONF="config.preview_urls")
class PreviewMediaTests(SimpleTestCase):
    def test_public_image_is_served_without_debug(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = Path(directory) / "carousel" / "example.jpg"
            image.parent.mkdir()
            image.write_bytes(b"synthetic image")
            response = self.client.get("/media/carousel/example.jpg")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b"".join(response.streaming_content), b"synthetic image")

    def test_private_images_documents_and_traversal_are_denied(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            for name in (
                "aspirants/photos/photo.png",
                "aspirants/profiles/photo.png",
                "member_cards/card.png",
                "reports/report.png",
                "document.pdf",
            ):
                target = Path(directory) / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"private")
                self.assertEqual(self.client.get("/media/" + name).status_code, 404)
            self.assertEqual(self.client.get("/media/../outside.png").status_code, 404)
