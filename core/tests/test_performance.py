from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from core.cache_utils import get_dashboard_stats
from core.models import County
from core.models_site_settings import SiteSettings


class QueryBudgetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        SiteSettings.get_settings()
        County.objects.bulk_create([
            County(name=f"County {i}", code=i, slug=f"county-{i}",
                   presence_status="active" if i <= 20 else "growing")
            for i in range(1, 48)
        ])

    def tearDown(self):
        cache.clear()

    @override_settings(DEBUG=False)
    def test_queries(self):
        for path in ("/", "/counties/", "dashboard"):
            cache.clear()
            for state in ("cold", "warm"):
                with CaptureQueriesContext(connection) as queries:
                    if path == "dashboard":
                        get_dashboard_stats()
                    else:
                        response = self.client.get(path)
                        self.assertEqual(response.status_code, 200)
                        if path == "/counties/" and state == "cold":
                            self.assertEqual(response.context["stats"]["active"], 20)
                budgets = {"/": 6, "/counties/": 4, "dashboard": 5}
                limit = budgets[path] if state == "cold" else int(path == "/")  # Read the published homepage order.
                self.assertLessEqual(len(queries), limit, (path, state))

    def test_shared_homepage_keeps_tokens_out_of_html(self):
        from django.test import Client

        cache.clear()
        tokens = set()
        for visitor in (Client(), Client()):
            self.assertNotContains(visitor.get("/"), "csrfmiddlewaretoken")
            self.assertContains(visitor.get("/newsletter-form/"), "csrfmiddlewaretoken")
            tokens.add(visitor.cookies["csrftoken"].value)
        self.assertEqual(len(tokens), 2)
        self.client.cookies["messages"] = "invalid"
        self.assertIn("no-store", self.client.get("/")["Cache-Control"])

    def test_listing_pages_preserve_filters_and_bound_results(self):
        from core.models import BlogPost, GalleryPost

        cache.clear()
        BlogPost.objects.bulk_create([
            BlogPost(title=f"Post {i}", slug=f"post-{i}", category="news")
            for i in range(13)
        ] + [BlogPost(title="Excluded", slug="excluded", category="press")])
        GalleryPost.objects.bulk_create([GalleryPost(title=f"Set {i}") for i in range(13)])
        for path in ("/news/?category=news", "/gallery/?category=news"):
            first = self.client.get(path)
            self.assertContains(first, "category=news&amp;page=2")
            self.assertNotContains(first, "Excluded")
            second = self.client.get(path + "&page=2")
            self.assertEqual(len(first.context["posts"]), 12)
            self.assertEqual(len(second.context["posts"]), 1)
            self.assertNotIn(second.context["posts"][0], first.context["posts"])
