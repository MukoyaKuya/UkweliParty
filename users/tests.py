from django.test import TestCase, Client
from django.urls import reverse
from users.models import Member
from core.models import County
import os

class MemberRegistrationTest(TestCase):
    def test_session_write_failure_rolls_back_registration(self):
        from unittest.mock import patch
        from django.contrib.sessions.backends.base import UpdateError

        data = {
            "surname": "Kamau", "other_names": "Mary", "id_number": "12345670",
            "phone": "+254712345678", "county": self.county.pk,
            "constituency": "Westlands", "ward": "Parklands",
        }
        with patch("django.contrib.sessions.backends.db.SessionStore.save", side_effect=UpdateError), self.assertLogs("users.views"):
            response = self.client.post(reverse("join_coordinator"), data)
        self.assertEqual(response.status_code, 503)
        self.assertFalse(Member.objects.exists())
        self.assertNotIn("new_member_id", self.client.session)

    def setUp(self):
        self.client = Client()
        self.county = County.objects.create(name="Nairobi", slug="nairobi", code=47)
        self.join_url = reverse('join')  # Assuming URL pattern name is 'join'

    def test_join_page_loads(self):
        """Test that the join page loads correctly."""
        response = self.client.get(self.join_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nairobi")

    def test_successful_registration(self):
        """Test registering a new member with valid data."""
        # Enable Recaptcha Testing mode for this test
        os.environ['RECAPTCHA_TESTING'] = 'True'
        
        data = {
            'surname': 'Kamau',
            'other_names': 'John',
            'id_number': '12345678',
            'phone_number': '0712345678', # Renamed from phone
            'email': 'john@example.com',
            'county': self.county.id,
            'constituency': 'Westlands',
            'ward': 'Parklands',
            'polling_center': 'Primary School',
            'sex': 'Male',
            'g-recaptcha-response': 'PASSED', # Dummy captcha
            'confirm_email_hidden': '' # Empty honeypot
        }
        response = self.client.post(self.join_url, data)
        
        # Should redirect to success page
        self.assertRedirects(response, reverse('join_success'))
        
        # Verify database
        member = Member.objects.get(id_number='12345678')
        self.assertEqual(member.surname, 'Kamau')
        self.assertEqual(member.full_name, 'Kamau John')
        self.assertEqual(member.county, self.county)

    def test_coordinator_registration_and_duplicate(self):
        from django.core.cache import cache

        url = reverse("join_coordinator")
        data = {
            "surname": "Kamau", "other_names": "Mary", "id_number": "12345670",
            "phone": "+254712345678", "county": self.county.pk,
            "constituency": "Westlands", "ward": "Parklands",
        }
        cache.set("dashboard:stats:v1", {"total_members": 0})
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(url, data)
        self.assertRedirects(response, reverse("join_success"))
        member = Member.objects.get()
        self.assertTrue(member.is_coordinator_applicant)
        self.assertEqual(member.phone_number, "0712345678")
        self.assertEqual(self.client.session["new_member_id"], member.pk)
        self.assertIsNone(cache.get("dashboard:stats:v1"))

        other = Client()
        duplicate = other.post(url, data)
        self.assertIn("id_number", duplicate.context["form"].errors)
        self.assertNotIn("new_member_id", other.session)
        self.assertEqual(Member.objects.count(), 1)

    def test_missing_required_fields(self):
        """Test validaton ensures required fields are present."""
        data = {
            'surname': '', # Missing surname
            'id_number': '87654321',
            'phone_number': '0787654321',
            'g-recaptcha-response': 'PASSED',
            'confirm_email_hidden': ''
        }
        response = self.client.post(self.join_url, data)
        
        # Should NOT redirect, should render same page with error
        self.assertEqual(response.status_code, 200)
        # Check for message (depending on how messages are rendered, this might need adjustment)
        # But we know member count shouldn't increase
        self.assertEqual(Member.objects.count(), 0)

    def test_duplicate_id_registration(self):
        """Test that registering with an existing ID number fails gracefully."""
        # Create existing member
        Member.objects.create(
            surname='Existing', other_names='User', full_name='Existing User',
            id_number='11223344', phone_number='0700000000'
        )
        
        data = {
            'surname': 'New',
            'other_names': 'User',
            'id_number': '11223344', # Duplicate ID
            'phone_number': '0711111111',
            'g-recaptcha-response': 'PASSED',
            'confirm_email_hidden': ''
        }
        response = self.client.post(self.join_url, data)
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Member.objects.filter(id_number='11223344').count(), 1)
        # Check for error message in response content
        messages = list(response.context['messages'])
        self.assertTrue(any("already registered" in str(m) for m in messages))

class PDFGenerationTest(TestCase):
    def test_concurrent_writer_keeps_its_card(self):
        from unittest.mock import patch
        from users.tasks import generate_member_card_task

        def competing_writer(member):
            Member.objects.filter(pk=member.pk).update(membership_card="member_cards/first.pdf")

        with patch("users.services.build_member_card_pdf", side_effect=competing_writer):
            generate_member_card_task(str(self.member.uuid))
        self.member.refresh_from_db()
        self.assertEqual(self.member.membership_card.name, "member_cards/first.pdf")

    def test_other_member_cannot_access_card(self):
        other = Member.objects.create(full_name="Other", id_number="12345671", phone_number="0712345678")
        session = self.client.session
        session["new_member_id"] = other.pk
        session.save()
        for name in ("download_card", "check_card_status"):
            self.assertEqual(self.client.get(reverse(name, args=[self.member.uuid])).status_code, 404)

    def setUp(self):
        self.member = Member.objects.create(
            surname='Test', other_names='Member', full_name='Test Member',
            id_number='99887766', phone_number='0799887766'
        )

    def test_download_card_triggers_task(self):
        """Test that the membership card download triggers async processing."""
        url = reverse('download_card', args=[self.member.uuid])
        session = self.client.session
        session['new_member_id'] = self.member.pk
        session.save()
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/card_processing.html')
        self.assertContains(response, "Preparing your membership card")

    def test_card_endpoints_reject_other_sessions(self):
        for name in ('download_card', 'check_card_status'):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name, args=[self.member.uuid])).status_code, 404)

    def test_ready_card_stays_private(self):
        from django.core.files.base import ContentFile
        from django.core.files.storage import InMemoryStorage
        from unittest.mock import patch

        field = Member._meta.get_field('membership_card')
        with patch.object(field, 'storage', InMemoryStorage()):
            self.member.refresh_from_db()
            self.member.membership_card.save('example.pdf', ContentFile(b'private'))
            session = self.client.session
            session['new_member_id'] = self.member.pk
            session.save()
            url = reverse('download_card', args=[self.member.uuid])
            status = self.client.get(reverse('check_card_status', args=[self.member.uuid]))
            self.assertEqual(status['HX-Reswap'], 'outerHTML')
            self.assertContains(status, url)
            self.assertNotContains(status, 'example.pdf')
            response = self.client.get(url)
            self.assertIn('no-store', response['Cache-Control'])
            self.assertEqual(b''.join(response.streaming_content), b'private')
            self.assertEqual(Client().get(url).status_code, 404)

    def test_private_copy_is_repeatable_and_detects_conflicts(self):
        from unittest.mock import patch
        from django.core.files.base import ContentFile
        from django.core.files.storage import InMemoryStorage
        from django.core.management import call_command, CommandError

        public, private = InMemoryStorage(), InMemoryStorage()
        name = public.save('member_cards/old.pdf', ContentFile(b'original'))
        Member.objects.filter(pk=self.member.pk).update(membership_card=name)
        field = Member._meta.get_field('membership_card')
        with patch.object(field, 'storage', private), patch(
            'users.management.commands.migrate_member_cards.default_storage', public
        ):
            for _ in range(2):
                call_command('migrate_member_cards', '--include-reports')
            self.assertTrue(public.exists(name))
            self.assertEqual(private.open(name).read(), b'original')
            private.delete(name)
            private.save(name, ContentFile(b'conflict'))
            with self.assertRaises(CommandError):
                call_command('migrate_member_cards')
