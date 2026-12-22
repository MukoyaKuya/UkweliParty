from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from finance.models import Donation


class AdminOverviewTests(TestCase):
    def test_finance_chart_uses_completed_donations_and_requires_superuser(self):
        user = get_user_model().objects.create_user("overview-staff", is_staff=True)
        Donation.objects.create(
            phone_number="0700000000", amount=125, status="COMPLETED"
        )
        Donation.objects.create(phone_number="0700000000", amount=999, status="PENDING")
        self.client.force_login(user)
        url = reverse("admin:index")
        self.assertEqual(self.client.get(url).status_code, 403)

        user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="finance", codename="view_donation"
            )
        )
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(
            get_user_model().objects.create_superuser("overview-superuser")
        )
        response = self.client.get(url)
        self.assertContains(response, "Completed donations")
        self.assertContains(response, "KES 125")
        self.assertContains(response, "css/admin-overview.css")
        self.assertContains(response, "Admin tools and recent actions")
        self.assertNotContains(response, "KES 999")
