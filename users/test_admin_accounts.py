from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse


class AccountRoleCreationTests(TestCase):
    def setUp(self):
        self.users = get_user_model()
        self.editorial = Group.objects.get(name="Editorial")
        self.client.force_login(self.users.objects.create_superuser("provisioner"))
        self.url = reverse("admin:auth_user_add")

    def create_account(self, role, **overrides):
        return self.client.post(
            self.url,
            {
                "username": f"new-{role}",
                "email": f"{role}@example.com",
                "role": role,
                "usable_password": "true",
                "password1": "TestPassword#319486",
                "password2": "TestPassword#319486",
                "_save": "Save",
                **overrides,
            },
        )

    def test_role_selector_assigns_only_the_expected_permissions(self):
        page = self.client.get(self.url)
        self.assertContains(page, "Account role")
        for role, staff, superuser, groups in (
            ("standard", False, False, []),
            ("editorial", True, False, ["Editorial"]),
            ("superadmin", True, True, []),
        ):
            with self.subTest(role=role):
                self.assertEqual(self.create_account(role).status_code, 302)
                account = self.users.objects.get(username=f"new-{role}")
                self.assertEqual(
                    (account.is_staff, account.is_superuser), (staff, superuser)
                )
                self.assertEqual(
                    list(account.groups.values_list("name", flat=True)), groups
                )
                self.assertEqual(account.email, f"{role}@example.com")

    def test_standard_role_ignores_posted_admin_flags_and_groups(self):
        response = self.create_account(
            "standard", is_staff="on", is_superuser="on", groups=[self.editorial.pk]
        )
        self.assertEqual(response.status_code, 302)
        account = self.users.objects.get(username="new-standard")
        self.assertFalse(
            account.is_staff or account.is_superuser or account.groups.exists()
        )

    def test_editor_cannot_create_admins_and_admin_roles_require_password(self):
        response = self.create_account("editorial", usable_password="false")
        self.assertContains(response, "Enable password sign-in for this role.")
        self.assertFalse(self.users.objects.filter(username="new-editorial").exists())
        self.assertEqual(self.create_account("editorial").status_code, 302)
        self.client.force_login(self.users.objects.get(username="new-editorial"))
        self.assertEqual(self.create_account("superadmin").status_code, 403)
        self.assertFalse(self.users.objects.filter(username="new-superadmin").exists())
