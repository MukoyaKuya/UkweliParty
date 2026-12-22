from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse

from core.models import County
from .models import Vendor, Product, VendorReport, VendorApplication


class CommerceViewsTest(TestCase):
    """Tests for shop, vendor, product availability, reporting, and applications."""

    def setUp(self):
        self.client = Client()
        self.county = County.objects.create(name="Nairobi County", slug="nairobi-county", code="047")
        self.vendor = Vendor.objects.create(
            name="Ukweli Merch HQ",
            slug="ukweli-merch-hq",
            contact_email="merch@ukweliparty.org",
            is_active=True,
            is_verified=True,
        )
        self.inactive_vendor = Vendor.objects.create(
            name="Inactive Shop",
            slug="inactive-shop",
            is_active=False,
        )
        self.p1 = Product.objects.create(
            vendor=self.vendor,
            name="Ukweli Tee",
            slug="ukweli-tee",
            price=Decimal("1500.00"),
            is_available=True,
        )
        self.p2 = Product.objects.create(
            vendor=self.vendor,
            name="Ukweli Cap",
            slug="ukweli-cap",
            price=Decimal("800.00"),
            is_available=True,
        )
        self.hidden_product = Product.objects.create(
            vendor=self.vendor,
            name="Sold Out Jacket",
            slug="sold-out-jacket",
            price=Decimal("4000.00"),
            is_available=False,
        )

    def test_shop_lists_active_vendors_only(self):
        resp = self.client.get(reverse('shop'))
        self.assertContains(resp, '2 COLLECTION ITEMS')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Ukweli Merch HQ")
        self.assertNotContains(resp, "Inactive Shop")

    def test_vendor_detail_hides_unavailable_products(self):
        resp = self.client.get(reverse('vendor_detail', args=[self.vendor.slug]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Ukweli Tee")
        self.assertContains(resp, "Ukweli Cap")
        self.assertNotContains(resp, "Sold Out Jacket")

    def test_product_detail_prev_next_and_unavailable_404(self):
        resp1 = self.client.get(reverse('product_detail', args=[self.vendor.slug, self.p1.slug]))
        self.assertEqual(resp1.status_code, 200)
        self.assertIsNone(resp1.context['prev_product'])
        self.assertEqual(resp1.context['next_product'], self.p2)

        resp2 = self.client.get(reverse('product_detail', args=[self.vendor.slug, self.p2.slug]))
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(resp2.context['prev_product'], self.p1)
        self.assertIsNone(resp2.context['next_product'])

        hidden = self.client.get(reverse('product_detail', args=[self.vendor.slug, self.hidden_product.slug]))
        self.assertEqual(hidden.status_code, 404)

    def test_report_vendor_creates_report(self):
        url = reverse('report_vendor', args=[self.vendor.slug])
        self.assertEqual(self.client.get(url).status_code, 200)
        resp = self.client.post(url, {
            'issue_type': 'other',
            'description': 'Delayed delivery for my shirt order.',
            'email': 'buyer@example.com',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(VendorReport.objects.filter(vendor=self.vendor).count(), 1)

    def test_vendor_application_submission(self):
        url = reverse('vendor_application')
        self.assertEqual(self.client.get(url).status_code, 200)
        resp = self.client.post(url, {
            'full_name': 'Jane Wanjiku',
            'business_name': 'Green Gold Apparel',
            'email': 'jane@greengold.co.ke',
            'phone_number': '0712345678',
            'county': self.county.id,
            'constituency': 'Westlands',
            'ward': 'Kangemi',
            'location': 'Kangemi Market',
            'product_categories': 'T-Shirts, Caps',
            'business_description': 'Quality locally stitched merchandise.',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(VendorApplication.objects.filter(business_name='Green Gold Apparel').exists())
