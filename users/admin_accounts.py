"""Create accounts with one of the platform's supported access roles."""

from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied

from core.editorial_access import EDITORIAL_GROUP


class AccountCreationForm(AdminUserCreationForm):
    role = forms.ChoiceField(
        label="Account role",
        choices=(
            ("standard", "Standard user"),
            ("editorial", "Editorial"),
            ("superadmin", "Super admin"),
        ),
        initial="standard",
        widget=forms.RadioSelect,
    )

    class Meta(AdminUserCreationForm.Meta):
        fields = ("username", "email")

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get("role")
        if role in {"editorial", "superadmin"} and not cleaned.get(
            "set_usable_password"
        ):
            self.add_error("usable_password", "Enable password sign-in for this role.")
        if (
            role == "editorial"
            and not Group.objects.filter(name=EDITORIAL_GROUP).exists()
        ):
            self.add_error(
                "role",
                "The Editorial group is missing. Apply the database migrations before creating an editor.",
            )
        return cleaned


admin.site.unregister(User)


@admin.register(User)
class AccountAdmin(UserAdmin):
    add_form = AccountCreationForm
    change_form_template = "admin/auth/user/account_change_form.html"
    add_fieldsets = (
        (
            None,
            {
                "fields": (
                    "username",
                    "email",
                    "role",
                    "usable_password",
                    "password1",
                    "password2",
                )
            },
        ),
    )

    def has_add_permission(self, request):
        return request.user.is_superuser and super().has_add_permission(request)

    def render_change_form(
        self, request, context, add=False, change=False, form_url="", obj=None
    ):
        if change and obj is not None:
            if obj.is_superuser and obj.is_staff:
                context["account_role"] = "Super admin"
                context["account_login"] = "admin:login"
            elif obj.is_staff and obj.groups.filter(name=EDITORIAL_GROUP).exists():
                context["account_role"] = "Editorial"
                context["account_login"] = "editorial_login"
            elif obj.is_staff:
                context["account_role"] = "Staff without a supported admin role"
            else:
                context["account_role"] = "Standard user"
        return super().render_change_form(request, context, add, change, form_url, obj)

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            raise PermissionDenied
        if change:
            return super().save_model(request, obj, form, change)
        role = form.cleaned_data["role"]
        obj.is_staff = role in {"editorial", "superadmin"}
        obj.is_superuser = role == "superadmin"
        # Django wraps the add form's save and related writes in a transaction.
        super().save_model(request, obj, form, change)
        if role == "editorial":
            obj.groups.add(Group.objects.get(name=EDITORIAL_GROUP))
