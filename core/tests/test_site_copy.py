from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from core.models_site_settings import SiteSettings
from core.site_copy import copy_catalog, copy_spans


class PlatformCopyTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.url = reverse("admin:core_sitesettings_copy")

    def test_scanner_keeps_logic_and_code_out_of_catalog(self):
        source = (
            '<input placeholder="Search &amp; filter" value="internal">'
            '<p>Hello {{ name }}!</p><script>const label = "Skip this";</script>'
        )
        defaults = [entry.default for _, _, entry in copy_spans(source, "sample.html")]
        self.assertEqual(defaults, ["Search & filter", "Hello"])

    def test_admin_can_edit_and_reset_public_copy(self):
        self.client.force_login(get_user_model().objects.create_superuser("copy-admin"))
        entry = next(item for item in copy_catalog().values() if item.default == "Register As Aspirant")
        self.assertContains(self.client.get(self.url, {"q": entry.default}), entry.default)
        edit_url = f"{self.url}?key={entry.key}"
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(edit_url, {"replacement": "<b>Apply now</b>"})
        self.assertRedirects(response, edit_url)
        self.assertContains(self.client.get(reverse("home")), "&lt;b&gt;Apply now&lt;/b&gt;")
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(edit_url, {"replacement": ""})
        self.assertNotIn(entry.key, SiteSettings.objects.get().copy_overrides)
        self.assertContains(self.client.get(reverse("home")), entry.default)

    def test_staff_without_site_settings_permission_cannot_edit(self):
        self.client.force_login(get_user_model().objects.create_user("unrelated", is_staff=True))
        self.assertEqual(self.client.get(self.url).status_code, 403)
