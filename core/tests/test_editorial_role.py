from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from core.models import BlogPost


class EditorialRoleTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.editor = users.objects.create_user("editor", is_staff=True)
        group = Group.objects.get(name="Editorial")
        self.assertEqual(
            set(group.permissions.values_list("codename", flat=True)),
            {"view_blogpost", "add_blogpost", "change_blogpost"},
        )
        self.editor.groups.add(group)
        self.reviewer = users.objects.create_superuser("editorial-reviewer")
        self.client.force_login(self.editor)
        self.list_url = reverse("admin:core_blogpost_changelist")

    def article_data(self):
        return {
            "title": "Newsletter article",
            "excerpt": "Summary",
            "content": "Article body",
            "category": "news",
            "author": "Editorial",
            "slug": "newsletter-article",
            "video_url": "https://youtu.be/abcdefghijk",
            "_save": "Save",
        }

    def action(self, name, post):
        return self.client.post(
            self.list_url,
            {
                "action": name,
                "index": "0",
                "_selected_action": [post.pk],
            },
        )

    def test_draft_review_return_and_publish(self):
        data = {**self.article_data(), "is_published": "on", "is_featured": "on"}
        response = self.client.post(reverse("admin:core_blogpost_add"), data)
        self.assertEqual(response.status_code, 302)
        post = BlogPost.objects.get(slug=data["slug"])
        self.assertFalse(post.is_published)
        self.assertFalse(post.is_featured)
        self.assertEqual(
            post.video_url, "https://www.youtube-nocookie.com/embed/abcdefghijk"
        )
        change_url = reverse("admin:core_blogpost_change", args=[post.pk])
        self.assertContains(self.client.get(change_url), "Save the draft")
        self.assertEqual(self.action("submit_for_review", post).status_code, 302)
        post.refresh_from_db()
        self.assertIsNotNone(post.review_submitted_at)
        self.assertEqual(self.client.post(change_url, data).status_code, 403)
        self.action("publish_reviewed", post)
        post.refresh_from_db()
        self.assertFalse(post.is_published)
        self.assertEqual(
            self.client.get(reverse("blog_detail", args=[post.slug])).status_code, 404
        )

        self.client.force_login(self.reviewer)
        self.action("return_to_draft", post)
        self.client.force_login(self.editor)
        self.assertEqual(self.client.post(change_url, data).status_code, 302)
        self.action("submit_for_review", post)
        self.client.force_login(self.reviewer)
        self.action("publish_reviewed", post)
        post.refresh_from_db()
        self.assertTrue(post.is_published)
        self.assertIsNone(post.review_submitted_at)
        self.assertEqual(
            self.client.get(reverse("blog_detail", args=[post.slug])).status_code, 200
        )
        self.client.force_login(self.editor)
        self.client.post(change_url, {**data, "title": "Unauthorized change"})
        post.refresh_from_db()
        self.assertEqual(post.title, data["title"])

    def test_sensitive_routes_stay_closed_even_with_extra_permissions(self):
        self.editor.user_permissions.add(
            *Permission.objects.filter(
                codename__in=[
                    "view_member",
                    "view_donation",
                    "view_aspirantregistration",
                    "change_aspirantregistration",
                    "view_user",
                    "change_sitesettings",
                    "view_errorissue",
                    "view_vendor",
                    "view_contactmessage",
                ]
            )
        )
        for name in (
            "admin:users_member_changelist",
            "admin:finance_donation_changelist",
            "admin:aspirants_aspirantregistration_changelist",
            "admin:auth_user_changelist",
            "admin:core_sitesettings_copy",
            "admin:core_contactmessage_changelist",
            "commerce_shop_dashboard",
            "dashboard",
            "mastercheck_dashboard",
            "ck_editor_5_upload_file",
        ):
            with self.subTest(route=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, "Editorial dashboard")
        self.assertNotContains(response, "Completed donations")
        self.assertNotContains(response, "Contact Messages")

    def test_editor_can_attach_cover_and_invalid_video_is_rejected(self):
        url = reverse("admin:core_blogpost_add")
        data = self.article_data()
        invalid = SimpleUploadedFile(
            "invalid.mp4", b"This is not a video", content_type="video/mp4"
        )
        response = self.client.post(url, {**data, "video_file": invalid})
        self.assertContains(response, "Upload an MP4 video.")
        self.assertFalse(BlogPost.objects.exists())

        cover = BytesIO()
        Image.new("RGB", (32, 32), color="green").save(cover, "PNG")
        with (
            TemporaryDirectory() as media_root,
            override_settings(MEDIA_ROOT=media_root),
        ):
            response = self.client.post(
                url,
                {
                    **data,
                    "image": SimpleUploadedFile(
                        "cover.png", cover.getvalue(), content_type="image/png"
                    ),
                },
            )
            self.assertEqual(response.status_code, 302)
            post = BlogPost.objects.get(slug=data["slug"])
            with post.image.open() as saved_cover:
                self.assertEqual(saved_cover.read(), cover.getvalue())

    def test_admin_bell_tracks_review_and_direct_approval(self):
        data = self.article_data()
        self.client.post(reverse("admin:core_blogpost_add"), data)
        post = BlogPost.objects.get(slug=data["slug"])
        inbox = reverse("admin:core_blogpost_review_notifications")
        self.assertEqual(self.client.get(inbox).status_code, 403)
        self.action("submit_for_review", post)
        post.refresh_from_db()

        self.client.force_login(self.reviewer)
        dashboard = self.client.get(reverse("admin:index"))
        self.assertContains(dashboard, "Newswire review notifications")
        self.assertContains(dashboard, "1 awaiting review")
        self.assertContains(self.client.get(inbox), post.title)
        change = reverse("admin:core_blogpost_change", args=[post.pk])
        self.assertContains(self.client.get(change), "Approve and publish")
        self.assertEqual(
            self.client.post(change, {**data, "_approve_publish": "stale"}).status_code,
            403,
        )
        response = self.client.post(
            change, {**data, "_approve_publish": post.review_submitted_at.isoformat()}
        )
        self.assertEqual(response.status_code, 302)
        post.refresh_from_db()
        self.assertTrue(post.is_published)
        self.assertIsNone(post.review_submitted_at)
        self.assertContains(self.client.get(inbox), "No articles awaiting review.")
