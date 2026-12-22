from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from core.models_site_settings import SiteSettings


class HomeStructureTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.url = reverse("home_structure")
        user = get_user_model().objects.create(username="layout-admin", is_staff=True, is_superuser=True)
        self.client.force_login(user)

    def test_move_updates_public_home_and_rejects_stale_form(self):
        from django.test import Client

        visitor = Client()
        before = visitor.get("/").content
        self.assertLess(before.index(b'class="rp-hero-header'), before.index(b'id="home-mission"'))
        form = self.client.get(self.url)
        self.assertContains(form, "Position 6")
        published = form.context["original_order"]
        change = {f"position_{key}": str(i) for i, key in enumerate(published.split(","), 1)}
        change.update(action="save", position_hero="2", position_welcome="1", original_order=published)
        self.assertRedirects(self.client.post(self.url, change), self.url)
        after = visitor.get("/").content
        self.assertLess(after.index(b'id="home-mission"'), after.index(b'class="rp-hero-header'))
        self.client.post(self.url, {**change, "position_video": "4"})
        self.assertEqual(SiteSettings.get_settings().home_section_order[0], "welcome")
        current = self.client.get(self.url).context["original_order"]
        preview = self.client.post(self.url, {"action": "revert", "original_order": current})
        self.assertEqual(preview.context["sections"][0][0], "hero")
        self.assertEqual(SiteSettings.get_settings().home_section_order[0], "welcome")
        change.update(original_order=current, position_hero="1", position_welcome="2")
        self.assertEqual(self.client.post(self.url, {**change, "position_video": "999"}).status_code, 400)
        self.assertRedirects(self.client.post(self.url, change), self.url)
        restored = visitor.get("/").content
        self.assertLess(restored.index(b'class="rp-hero-header'), restored.index(b'id="home-mission"'))

    def test_staff_cannot_manage_home_structure(self):
        editor = get_user_model().objects.create(username="editor", is_staff=True)
        self.client.force_login(editor)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {}).status_code, 403)
