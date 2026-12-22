from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError

from core.models import County
from core.utils.validators import (
    validate_email,
    validate_kenyan_id_number,
    validate_kenyan_phone_number,
)

from .models import Member


def get_recaptcha_field():
    """Return ReCaptchaField when keys are configured; bypass when testing or keys missing."""
    # Use bypass in tests (RECAPTCHA_TESTING) or when keys not configured
    if getattr(settings, "RECAPTCHA_TESTING", False):
        return forms.CharField(
            required=False, widget=forms.HiddenInput(), initial="bypass"
        )
    if getattr(settings, "RECAPTCHA_PUBLIC_KEY", None):
        try:
            from django_recaptcha.fields import ReCaptchaField

            return ReCaptchaField()
        except ImportError:
            pass
    return forms.CharField(required=False, widget=forms.HiddenInput(), initial="bypass")


class RegistrationValidation:
    """Shared cleaning for fields with the same names in both public forms."""

    def clean_confirm_email_hidden(self):
        if self.cleaned_data["confirm_email_hidden"]:
            raise ValidationError("Bot detected.")
        return ""

    def clean_id_number(self):
        number = validate_kenyan_id_number(self.cleaned_data["id_number"])
        if Member.objects.filter(id_number=number).exists():
            raise ValidationError("Comrade with this ID Number already registered!")
        return number

    def clean_email(self):
        email = self.cleaned_data["email"]
        return validate_email(email) if email else email


class JoinForm(RegistrationValidation, forms.ModelForm):
    # Security Fields
    confirm_email_hidden = forms.CharField(
        required=False, widget=forms.HiddenInput, label="Confirm Email"
    )  # Honeypot
    recaptcha = get_recaptcha_field()

    # Validation Fields
    surname = forms.CharField(
        required=True, error_messages={"required": "Surname is required"}
    )
    id_number = forms.CharField(
        required=True, error_messages={"required": "ID Number is required"}
    )
    phone_number = forms.CharField(
        required=True, error_messages={"required": "Phone Number is required"}
    )

    class Meta:
        model = Member
        fields = [
            "surname",
            "other_names",
            "id_number",
            "phone_number",
            "email",
            "date_of_birth",
            "occupation",
            "ethnicity",
            "sex",
            "special_interest",
            "county",
            "constituency",
            "ward",
            "polling_center",
        ]

    def clean_phone_number(self):
        return validate_kenyan_phone_number(self.cleaned_data["phone_number"])


class CoordinatorApplicationForm(RegistrationValidation, forms.Form):
    confirm_email_hidden = forms.CharField(
        required=False, widget=forms.HiddenInput, label="Confirm Email"
    )
    recaptcha = get_recaptcha_field()

    surname = forms.CharField(required=True, max_length=100)
    other_names = forms.CharField(required=True, max_length=255)
    id_number = forms.CharField(required=True, max_length=20)
    phone = forms.CharField(required=True, max_length=20)
    email = forms.EmailField(required=False)
    date_of_birth = forms.DateField(required=False)
    occupation = forms.CharField(required=False, max_length=100)
    ethnicity = forms.CharField(required=False, max_length=100)
    sex = forms.ChoiceField(
        required=False,
        choices=[("", "Select Gender")] + list(Member._meta.get_field("sex").choices),
    )
    special_interest = forms.ChoiceField(
        required=False, choices=list(Member._meta.get_field("special_interest").choices)
    )
    county = forms.ModelChoiceField(queryset=County.objects.all(), required=True)
    constituency = forms.CharField(required=True, max_length=100)
    ward = forms.CharField(required=True, max_length=100)
    polling_center = forms.CharField(required=False, max_length=100)

    def clean_phone(self):
        return validate_kenyan_phone_number(self.cleaned_data["phone"])

    def save(self):
        data = self.cleaned_data
        full_name = f"{data['surname']} {data['other_names']}".strip()
        return Member.objects.create(
            full_name=full_name,
            surname=data["surname"],
            other_names=data["other_names"],
            id_number=data["id_number"],
            phone_number=data["phone"],
            email=data.get("email") or "",
            date_of_birth=data.get("date_of_birth"),
            occupation=data.get("occupation") or "",
            ethnicity=data.get("ethnicity") or "",
            sex=data.get("sex") or None,
            special_interest=data.get("special_interest") or "None",
            county=data["county"],
            constituency=data["constituency"],
            ward=data["ward"],
            polling_center=data.get("polling_center") or "",
            is_coordinator_applicant=True,
        )
