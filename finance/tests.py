from django.test import TestCase, Client, override_settings
from django.urls import reverse
from decimal import Decimal
from .models import Donation


class DonationModelTest(TestCase):
    """Test cases for the Donation model."""
    
    def test_donation_creation(self):
        """Test basic donation creation with default status."""
        donation = Donation.objects.create(
            phone_number="0712345678",
            amount=500.00
        )
        self.assertEqual(donation.status, "PENDING")
        self.assertEqual(str(donation), "0712345678 - 500.0")
    
    def test_donation_status_choices(self):
        """Test that all status choices work correctly."""
        for status, _ in [('PENDING', 'Pending'), ('COMPLETED', 'Completed'), ('FAILED', 'Failed')]:
            donation = Donation.objects.create(
                phone_number="0712345678",
                amount=100.00,
                status=status
            )
            self.assertEqual(donation.status, status)
    
    def test_donation_with_transaction_reference(self):
        """Test donation with unique transaction reference."""
        donation = Donation.objects.create(
            phone_number="0712345678",
            amount=1000.00,
            transaction_reference="MPESA123ABC"
        )
        self.assertEqual(donation.transaction_reference, "MPESA123ABC")


class DonationViewTest(TestCase):
    """Test cases for finance views."""
    
    def setUp(self):
        self.client = Client()
        self.donate_url = reverse('donate')
    
    def test_donate_page_loads(self):
        """Test that the donate page loads correctly."""
        response = self.client.get(self.donate_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ukweli-donate-page')
        self.assertContains(response, 'ukweli-donate-card')

    @override_settings(TESTING=False)
    def test_donate_page_offline_payments_renders_styled_card(self):
        """When online payments are unavailable, /donate/ still renders inside the styled card shell."""
        response = self.client.get(self.donate_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ukweli-donate-page')
        self.assertContains(response, 'ukweli-donate-card')
        self.assertContains(response, 'Online payments are currently unavailable.')
        self.assertContains(response, '5010215')
        self.assertContains(response, 'info@ukweliparty.org')
    
    def test_donate_post_creates_donation(self):
        """Test that POST to donate endpoint creates a donation record."""
        initial_count = Donation.objects.count()
        response = self.client.post(self.donate_url, {
            'phone': '0712345678',
            'amount': '500'
        })
        # Should return JSON response
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'success')
        # Should create a donation record
        self.assertEqual(Donation.objects.count(), initial_count + 1)
    
    def test_donate_post_with_custom_amount(self):
        """Test donation with custom amount field."""
        response = self.client.post(self.donate_url, {
            'phone': '0712345678',
            'custom_amount': '2500'
        })
        self.assertEqual(response.status_code, 200)
        donation = Donation.objects.last()
        self.assertEqual(donation.amount, Decimal('2500'))


class MpesaCallbackTest(TestCase):
    """Security and idempotency tests for M-PESA callback endpoint."""

    def setUp(self):
        self.client = Client()
        self.callback_url = reverse('mpesa_callback')
        self.donation = Donation.objects.create(
            phone_number='0712345678',
            amount=Decimal('1000'),
            transaction_reference='UKWELI-CALLBACK-001',
            status='PENDING',
        )

    def test_callback_unconfigured_token_returns_503(self):
        with self.settings(MPESA_CALLBACK_TOKEN=''):
            resp = self.client.post(
                self.callback_url,
                data='{"reference": "UKWELI-CALLBACK-001", "status": "COMPLETED"}',
                content_type='application/json',
            )
            self.assertEqual(resp.status_code, 503)

    def test_callback_invalid_token_returns_403(self):
        with self.settings(MPESA_CALLBACK_TOKEN='secret-token-123'):
            resp = self.client.post(
                self.callback_url,
                data='{"reference": "UKWELI-CALLBACK-001", "status": "COMPLETED"}',
                content_type='application/json',
                HTTP_X_UKWELI_CALLBACK_TOKEN='wrong-token',
            )
            self.assertEqual(resp.status_code, 403)

    def test_callback_completes_pending_and_is_idempotent(self):
        from django.core.cache import cache

        cache.set('dashboard:stats:v1', {'total_donations': 0}, 300)
        with self.settings(MPESA_CALLBACK_TOKEN='secret-token-123'):
            resp = self.client.post(
                self.callback_url,
                data='{"reference": "UKWELI-CALLBACK-001", "status": "COMPLETED"}',
                content_type='application/json',
                HTTP_X_UKWELI_CALLBACK_TOKEN='secret-token-123',
            )
            self.assertEqual(resp.status_code, 200)
            self.donation.refresh_from_db()
            self.assertEqual(self.donation.status, 'COMPLETED')
            self.assertIsNone(cache.get('dashboard:stats:v1'))

            # Replaying FAILED against an already COMPLETED donation must not flip it
            replay = self.client.post(
                self.callback_url,
                data='{"reference": "UKWELI-CALLBACK-001", "status": "FAILED"}',
                content_type='application/json',
                HTTP_X_UKWELI_CALLBACK_TOKEN='secret-token-123',
            )
            self.assertEqual(replay.status_code, 200)
            self.donation.refresh_from_db()
            self.assertEqual(self.donation.status, 'COMPLETED')

