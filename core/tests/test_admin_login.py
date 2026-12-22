from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.urls import reverse


class AdminLoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        get_user_model().objects.create_superuser(
            "login-staff", password="test-only-password"
        )
        get_user_model().objects.create_user(
            "login-member", password="test-only-password"
        )
        editor = get_user_model().objects.create_user(
            "login-editor",
            email="editor@example.com",
            password="test-only-password",
            is_staff=True,
        )
        editor.groups.add(Group.objects.get(name="Editorial"))

    def test_staff_login_preserves_csrf_and_redirect(self):
        client = Client(enforce_csrf_checks=True)
        response = client.get(reverse("admin:login"))
        self.assertContains(response, '<h1 id="login-title">Log In</h1>')
        self.assertContains(response, 'autocomplete="current-password"')
        payload = {
            "username": "login-staff",
            "password": "test-only-password",
            "next": reverse("admin:index"),
        }
        self.assertEqual(client.post(reverse("admin:login"), payload).status_code, 403)
        payload["csrfmiddlewaretoken"] = client.cookies["csrftoken"].value
        response = client.post(reverse("admin:login"), payload)
        self.assertRedirects(
            response, reverse("admin:index"), fetch_redirect_response=False
        )
        self.assertIn("_auth_user_id", client.session)

    def test_member_cannot_log_in_to_admin(self):
        response = self.client.post(
            reverse("admin:login"),
            {
                "username": "login-member",
                "password": "test-only-password",
            },
        )
        self.assertContains(response, 'class="login-errors"')
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_invalid_password_is_not_echoed_and_username_is_retained(self):
        response = self.client.post(
            reverse("admin:login"),
            {
                "username": "login-staff",
                "password": "invalid-password-sentinel",
            },
        )
        self.assertContains(response, 'value="login-staff"')
        self.assertNotContains(response, "invalid-password-sentinel")
        self.assertContains(response, 'role="alert"')

    def test_editorial_login_requires_the_editorial_role_and_lands_in_workspace(self):
        url = reverse("editorial_login")
        response = self.client.get(url)
        self.assertContains(response, "Editor Sign In")
        for username in ("login-staff", "login-member"):
            response = self.client.post(
                url, {"username": username, "password": "test-only-password"}
            )
            self.assertContains(response, 'class="login-errors"')
            self.assertNotIn("_auth_user_id", self.client.session)
        response = self.client.post(
            url,
            {
                "username": "login-editor",
                "password": "test-only-password",
                "next": "/admin/auth/user/",
            },
            follow=True,
        )
        self.assertRedirects(response, reverse("admin:index"))
        self.assertContains(response, "Editorial dashboard")
        self.assertEqual(
            self.client.get(reverse("admin:auth_user_changelist")).status_code, 403
        )

    def test_editorial_account_uses_its_own_login(self):
        response = self.client.post(
            reverse("admin:login"),
            {
                "username": "login-editor",
                "password": "test-only-password",
            },
        )
        self.assertContains(response, reverse("editorial_login"))
        self.assertContains(response, 'class="login-errors"')
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_editor_can_sign_in_by_email_with_session_expiry_choice(self):
        url = reverse("editorial_login")
        credentials = {
            "username": "EDITOR@example.com",
            "password": "test-only-password",
        }
        self.assertRedirects(self.client.post(url, credentials), reverse("admin:index"))
        self.assertTrue(self.client.session.get_expire_at_browser_close())
        self.client.logout()
        self.assertRedirects(
            self.client.post(url, {**credentials, "remember_me": "on"}),
            reverse("admin:index"),
        )
        self.assertFalse(self.client.session.get_expire_at_browser_close())
