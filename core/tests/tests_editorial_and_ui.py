from io import StringIO

from django.core.cache import cache
from django.core.management import call_command
from django.test import Client, TestCase

from core.models import BlogPost, FloatingImage, ManifestoItem
from core.templatetags.sanitize_extras import article_body


class ArticleBodyFilterTests(TestCase):
    def test_plain_text_splits_paragraphs_and_subheadings(self):
        raw = (
            "Opening paragraph with enough words to be treated as body text.\n\n"
            "Key Reform Pillar\n"
            "Second paragraph explaining the reform in full detail."
        )
        rendered = str(article_body(raw))
        self.assertIn("<p>Opening paragraph with enough words to be treated as body text.</p>", rendered)
        self.assertIn('<h3 class="article-subheading">Key Reform Pillar</h3>', rendered)
        self.assertIn("<p>Second paragraph explaining the reform in full detail.</p>", rendered)

    def test_plain_text_escapes_script_tags(self):
        rendered = str(article_body("Safe line.\n<script>alert('xss')</script>"))
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)

    def test_rich_html_is_sanitized_and_preserved(self):
        raw = '<p>Hello <strong>Kenya</strong></p><script>evil()</script>'
        rendered = str(article_body(raw))
        self.assertIn("<p>Hello <strong>Kenya</strong></p>", rendered)
        self.assertNotIn("<script>", rendered)


class ManifestoBriefsAndUITests(TestCase):
    def setUp(self):
        self.client = Client()
        self.marijuana = ManifestoItem.objects.create(
            title="Cannabis Industry",
            slug="marijuana",
            summary="Original marijuana summary",
            description="Original marijuana description",
            local_impact="Original impact",
            target_revenue="KES 300B",
            order=1,
        )
        self.infrastructure = ManifestoItem.objects.create(
            title="Infrastructure",
            slug="infrastructure",
            summary="Short summary",
            description="Short description",
            local_impact="Short impact",
            target_revenue="",
            order=6,
        )
        self.post = BlogPost.objects.create(
            title="Hemp Production Industry",
            slug="hemp-production-industry",
            excerpt="Why industrial hemp matters.",
            content="First paragraph of the article.\n\nSection Heading\nSecond paragraph of the article.",
            author="Ukweli Desk",
        )

    def test_seed_manifesto_briefs_updates_standard_items_and_leaves_marijuana_untouched(self):
        out = StringIO()
        call_command("seed_manifesto_briefs", stdout=out)

        self.marijuana.refresh_from_db()
        self.assertEqual(self.marijuana.description, "Original marijuana description")

        self.infrastructure.refresh_from_db()
        self.assertEqual(self.infrastructure.target_revenue, "KES 250B+ Productivity Gain")
        self.assertEqual(self.infrastructure.evidence.count(), 4)

        resp = self.client.get("/manifesto/infrastructure/")
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        self.assertIn("article-subheading", html)
        self.assertContains(resp, '<details class="manifesto-detail-panel manifesto-evidence" open>')
        self.assertContains(resp, "Global examples")
        self.assertContains(resp, "4 countries")
        for evidence in self.infrastructure.evidence.all():
            self.assertContains(resp, evidence.country)
        self.assertContains(resp, 'href="/join/"')

    def test_manifesto_list_includes_join_movement_cta(self):
        resp = self.client.get("/manifesto/")
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        self.assertIn("Join the Movement", html)
        self.assertIn('href="/join/"', html)

    def test_blog_detail_renders_article_body_paragraphs_and_subheadings(self):
        resp = self.client.get(f"/news/{self.post.slug}/")
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        self.assertIn('<h3 class="article-subheading">Section Heading</h3>', html)
        self.assertIn("<p>First paragraph of the article.</p>", html)

    def test_self_hosted_oswald_and_mobile_pill_nav_and_service_worker(self):
        FloatingImage.objects.create(name="Hero Portrait", is_active=True)
        cache.clear()
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        self.assertIn("oswald-latin.woff2", html)
        self.assertIn("mobile-pill-nav", html)
        self.assertIn("mobile-more-sheet", html)
        self.assertIn("rp-tribes-badge", html)
        self.assertIn("ukweli-quote-card", html)

        sw = self.client.get("/sw.js")
        self.assertEqual(sw.status_code, 200)
        sw_text = sw.content.decode()
        self.assertIn("OFFLINE_URL", sw_text)
        self.assertIn("url.origin !== self.location.origin", sw_text)
