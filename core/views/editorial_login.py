"""Separate sign-in entry points backed by Django authentication."""

from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy

from core.editorial_access import is_editorial


class SuperAdminLoginForm(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_superuser:
            raise self.get_invalid_login_error()


class EditorialLoginForm(AdminAuthenticationForm):
    remember_me = forms.BooleanField(label="Remember me", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].max_length = 254

    def clean(self):
        identifier = self.cleaned_data.get("username", "")
        if "@" in identifier:
            users = get_user_model()._default_manager
            username_field = get_user_model().USERNAME_FIELD
            if not users.filter(**{f"{username_field}__iexact": identifier}).exists():
                matches = list(
                    users.filter(email__iexact=identifier).values_list(
                        username_field, flat=True
                    )[:2]
                )
                if len(matches) == 1:
                    self.cleaned_data["username"] = matches[0]
        return super().clean()

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not is_editorial(user):
            raise self.get_invalid_login_error()


class EditorialLoginView(LoginView):
    authentication_form = EditorialLoginForm
    template_name = "admin/login.html"
    next_page = reverse_lazy("admin:index")
    extra_context = {"editorial_login": True}

    def get_redirect_url(self):
        # Always land in the editorial workspace after sign-in.
        return ""

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session.set_expiry(None if form.cleaned_data["remember_me"] else 0)
        return response
