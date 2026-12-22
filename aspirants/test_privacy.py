from datetime import timedelta

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import AspirantRegistration


class ApplicationPrivacyTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_expired_draft_cannot_be_read_or_updated(self):
        draft = AspirantRegistration.objects.create(status="draft")
        AspirantRegistration.objects.filter(pk=draft.pk).update(
            created_at=timezone.now() - timedelta(days=8)
        )
        url = reverse("aspirants:aspirant_registration_draft", args=[draft.draft_token])
        for response in (self.client.get(url), self.client.post(url, {"save_draft": "1"})):
            self.assertRedirects(response, reverse("aspirants:aspirant_registration"))
            self.assertEqual(response["Referrer-Policy"], "no-referrer")
        draft.refresh_from_db()
        self.assertEqual(draft.status, "draft")

    def test_draft_rejects_invalid_image(self):
        response = self.client.post(reverse("aspirants:aspirant_registration"), {
            "save_draft": "1",
            "photo": SimpleUploadedFile("photo.png", b"invalid image", "image/png"),
        })
        self.assertIn("photo", response.context["form"].errors)
        self.assertFalse(AspirantRegistration.objects.exists())

    def test_draft_rejects_invalid_birth_date(self):
        response = self.client.post(reverse("aspirants:aspirant_registration"), {
            "save_draft": "1", "date_of_birth": "not-a-date",
        })
        self.assertIn("date_of_birth", response.context["form"].errors)
        self.assertFalse(AspirantRegistration.objects.exists())

    def test_draft_submits_with_its_saved_contact_details(self):
        draft = AspirantRegistration.objects.create(
            status="draft", id_number="62345678", surname="Mwangi", other_names="Jane",
            phone_number="0712345678", email="jane@example.com",
        )
        url = reverse("aspirants:aspirant_registration_draft", args=[draft.draft_token])
        response = self.client.post(url, {
            "id_number": draft.id_number, "surname": draft.surname,
            "other_names": draft.other_names, "phone_number": draft.phone_number,
            "email": draft.email, "position": "mca", "membership_status": "new",
            "agreed_to_terms": "on",
        })
        self.assertTemplateUsed(response, "aspirants/aspirant_registration_success.html")
        draft.refresh_from_db()
        self.assertEqual(draft.status, "submitted")
        self.assertIsNone(draft.draft_token)

    @override_settings(TESTING=False)
    def test_online_donation_has_no_mock_success(self):
        response = self.client.post(reverse("donate"), {"phone": "0712345678", "amount": "100"})
        self.assertEqual(response.status_code, 503)
