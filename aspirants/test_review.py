from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import AspirantRegistration


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ApplicationReviewTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_superuser("reviewer")
        self.client.force_login(self.staff)
        self.url = reverse("admin:aspirants_aspirantregistration_changelist")
        self.application = AspirantRegistration.objects.create(
            id_number="100001",
            surname="Example",
            other_names="Applicant",
            email="applicant@example.com",
        )

    def act(self, action, *applications):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                self.url,
                {
                    "action": action,
                    "index": "0",
                    "_selected_action": [
                        application.pk for application in applications
                    ],
                },
            )
        self.assertEqual(response.status_code, 302)

    def test_review_approval_and_repeat_action(self):
        self.act("start_review", self.application)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, "under_review")
        self.assertEqual(len(mail.outbox), 0)

        self.act("approve_aspirants", self.application)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, "approved")
        self.assertIsNotNone(self.application.approval_email_sent_at)
        self.assertEqual(mail.outbox[0].to, ["applicant@example.com"])
        self.act("approve_aspirants", self.application)
        self.act("retry_approval_emails", self.application)
        self.assertEqual(len(mail.outbox), 1)

    def test_failed_delivery_can_be_retried(self):
        with patch("aspirants.review.send_mail", side_effect=OSError):
            self.act("approve_aspirants", self.application)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, "approved")
        self.assertIsNone(self.application.approval_email_sent_at)
        self.act("retry_approval_emails", self.application)
        self.application.refresh_from_db()
        self.assertIsNotNone(self.application.approval_email_sent_at)
        self.assertEqual(len(mail.outbox), 1)

    def test_draft_and_non_superuser_cannot_approve(self):
        draft = AspirantRegistration.objects.create(surname="Sample", status="draft")
        self.act("approve_aspirants", draft)
        draft.refresh_from_db()
        self.assertEqual(draft.status, "draft")
        staff = get_user_model().objects.create_user("other-staff", is_staff=True)
        staff.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="aspirants",
                codename="change_aspirantregistration",
            )
        )
        self.client.force_login(staff)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        response = self.client.post(
            self.url,
            {"action": "approve_aspirants", "_selected_action": [self.application.pk]},
        )
        self.assertEqual(response.status_code, 403)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, "submitted")
        self.assertEqual(len(mail.outbox), 0)

    def test_dashboard_counts_non_drafts_and_links_to_review_queue(self):
        AspirantRegistration.objects.create(surname="Sample", status="draft")
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, "Application trend")
        self.assertContains(response, "Total <strong>1</strong>")
        self.assertContains(response, self.url)
