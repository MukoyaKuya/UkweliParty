from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from core.models import County
from .models import AspirantRegistration

User = get_user_model()


class AspirantRegistrationFlowTest(TestCase):
    """Integration tests for aspirant registration (multi-step) flow."""

    def setUp(self):
        self.client = Client()
        self.county = County.objects.create(name="Nairobi", slug="nairobi", code=47)
        self.register_url = reverse('aspirants:aspirant_registration')
        self.status_url = reverse('aspirants:aspirant_status')

    def test_registration_page_loads(self):
        """Registration page returns 200 and shows form."""
        response = self.client.get(self.register_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'enctype="multipart/form-data"')
        self.assertContains(response, 'name="save_draft"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

    def test_registration_submit_success(self):
        """Valid POST creates application and shows success page."""
        data = {
            'id_number': '22345678',
            'surname': 'Ochieng',
            'other_names': 'Jane',
            'phone_number': '0722345678',
            'position': 'mca',
            'county': self.county.id,
            'constituency': 'Westlands',
            'ward': 'Parklands',
            'membership_status': 'new',
            'is_incumbent': 'False',
            'agreed_to_terms': 'on',
        }
        response = self.client.post(self.register_url, data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'aspirants/aspirant_registration_success.html')
        reg = AspirantRegistration.objects.get(id_number='22345678')
        self.assertEqual(reg.status, 'submitted')
        self.assertEqual(reg.surname, 'Ochieng')

    def test_registration_save_draft(self):
        """POST with save_draft creates draft and shows draft_saved page."""
        data = {
            'id_number': '32345678',
            'surname': 'Kamau',
            'other_names': 'Peter',
            'phone_number': '0732345678',
            'save_draft': 'Save draft',
        }
        response = self.client.post(self.register_url, data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'aspirants/aspirant_draft_saved.html')
        reg = AspirantRegistration.objects.get(id_number='32345678')
        self.assertEqual(reg.status, 'draft')

    def test_status_lookup_shows_application(self):
        """Status page POST with id_number returns existing application."""
        AspirantRegistration.objects.create(
            id_number='42345678',
            surname='Mugo',
            other_names='Alice',
            phone_number='0742345678',
            status='submitted',
        )
        response = self.client.post(self.status_url, {
            'id_number': '42345678',
            'phone_number': '0742345678',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('aspirant', response.context)
        self.assertEqual(response.context['aspirant'].id_number, '42345678')

    def test_status_lookup_requires_matching_phone(self):
        """An ID number alone must not disclose another applicant's data."""
        AspirantRegistration.objects.create(
            id_number='42345679',
            surname='Mugo',
            other_names='Alice',
            phone_number='0742345678',
            status='submitted',
        )
        response = self.client.post(self.status_url, {
            'id_number': '42345679',
            'phone_number': '0700000000',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['aspirant'])


class AspirantPDFTest(TestCase):
    """Tests for aspirant PDF views (content-type, filename, staff-only)."""

    def setUp(self):
        self.client = Client()
        self.county = County.objects.create(name="Nairobi", slug="nairobi", code=47)
        self.registration = AspirantRegistration.objects.create(
            id_number='52345678',
            surname='Test',
            other_names='Aspirant',
            phone_number='0752345678',
            position='mp',
            county=self.county,
            status='submitted',
        )
        self.staff = User.objects.create_user(
            username='staffuser', password='testpass123', is_staff=True
        )

        from django.contrib.auth.models import Permission
        self.staff.user_permissions.add(Permission.objects.get(
            content_type__app_label='aspirants', codename='view_aspirantregistration'
        ))

    def test_unrelated_staff_cannot_read_application_documents(self):
        self.staff.user_permissions.clear()
        self.client.force_login(self.staff)
        for route, args in [
            ('download_saved_report', [1]), ('check_aspirant_report_status', [1]),
            ('download_aspirant_pdf', [self.registration.uuid]),
            ('check_aspirant_profile_status', [self.registration.uuid]),
            ('download_aspirants_list_pdf', []),
        ]:
            with self.subTest(route=route):
                self.assertEqual(self.client.get(reverse('aspirants:' + route, args=args)).status_code, 403)

    def test_download_aspirant_pdf_anonymous_redirects(self):
        """Anonymous user cannot access aspirant PDF (redirect to login)."""
        url = reverse('aspirants:download_aspirant_pdf', args=[self.registration.uuid])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith('/admin/login/'))

    def test_download_aspirant_pdf_staff_returns_processing(self):
        """Staff user gets processing page initially."""
        self.client.login(username='staffuser', password='testpass123')
        url = reverse('aspirants:download_aspirant_pdf', args=[self.registration.uuid])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'aspirants/profile_processing.html')

    def test_download_aspirants_list_pdf_staff_returns_pdf(self):
        """Staff user gets PDF report directly (sync generation)."""
        self.client.login(username='staffuser', password='testpass123')
        url = reverse('aspirants:download_aspirants_list_pdf')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get('Content-Type', ''), 'application/pdf')
        self.assertIn('attachment', response.get('Content-Disposition', ''))

    def test_download_aspirants_list_pdf_anonymous_redirects(self):
        """Anonymous user cannot access list PDF."""
        url = reverse('aspirants:download_aspirants_list_pdf')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

    def test_view_status_redirects(self):
        """Anonymous users cannot access staff-only PDF status endpoints."""
        from core.models import PartyReport

        profile_status_url = reverse('aspirants:check_aspirant_profile_status', args=[self.registration.uuid])
        resp = self.client.get(profile_status_url)
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.url.startswith('/admin/login/'))

        report = PartyReport.objects.create(report_type='aspirants_list')
        report_status_url = reverse('aspirants:check_aspirant_report_status', args=[report.id])
        resp = self.client.get(report_status_url)
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.url.startswith('/admin/login/'))

    def test_saved_report_access(self):
        from core.models import PartyReport
        report = PartyReport.objects.create(report_type='aspirants_list', pdf_file='reports/sample.pdf')
        url = reverse('aspirants:download_saved_report', args=[report.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.login(username='staffuser', password='testpass123')
        status = reverse('aspirants:check_aspirant_report_status', args=[report.pk])
        self.assertContains(self.client.get(status), url)
        report.report_type = 'financial_summary'
        report.save()
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_admin_pdf_links_use_uuid(self):
        """Admin PDF helpers reverse cleanly using registration UUID."""
        from django.contrib.admin.sites import AdminSite
        from .admin import AspirantRegistrationAdmin

        admin_obj = AspirantRegistrationAdmin(AspirantRegistration, AdminSite())
        expected = reverse('aspirants:download_aspirant_pdf', args=[self.registration.uuid])
        self.assertIn(expected, admin_obj.download_pdf_link(self.registration))
        self.assertIn(expected, admin_obj.download_pdf_button(self.registration))

    def test_invalid_draft_token_redirects(self):
        """Resuming a nonexistent draft token redirects to registration page."""
        url = reverse('aspirants:aspirant_registration_draft', args=['nonexistent-token'])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, reverse('aspirants:aspirant_registration'))

    def test_save_draft_blocks_mass_assignment(self):
        """Draft save ignores non-allowlisted fields and arbitrary file uploads."""
        from django.core.files.uploadedfile import SimpleUploadedFile

        resp = self.client.post(
            reverse('aspirants:aspirant_registration'),
            {
                'id_number': '62345678',
                'surname': 'Njoroge',
                'is_verified': 'True',
                'payment_status': 'paid',
                'profile_pdf': SimpleUploadedFile('evil.pdf', b'%PDF-1.4', content_type='application/pdf'),
                'save_draft': 'Save draft',
            },
        )
        self.assertEqual(resp.status_code, 200)
        reg = AspirantRegistration.objects.get(id_number='62345678')
        self.assertFalse(reg.is_verified)
        self.assertEqual(reg.payment_status, 'pending')
        self.assertFalse(bool(reg.profile_pdf))
