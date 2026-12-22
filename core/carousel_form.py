from django import forms

from .crop_form import CroppedImageForm
from .models import CarouselImage


class CarouselTimingForm(forms.Form):
    seconds = forms.DecimalField(
        min_value=2, max_value=2147483, decimal_places=3,
        widget=forms.NumberInput(attrs={
            "form": "changelist-form", "step": "0.001", "aria-describedby": "speed-help",
        }),
    )
    original_ms = forms.IntegerField(widget=forms.HiddenInput(attrs={"form": "changelist-form"}))


class CarouselListFormSet(forms.BaseModelFormSet):
    def clean(self):
        super().clean()
        if self.timing and not self.timing.is_valid():
            raise forms.ValidationError("Check the carousel timer before saving.")


class CarouselImageForm(CroppedImageForm):
    crop_label = "Slide crop"
    preview_label = "Homepage preview"

    class Meta:
        model = CarouselImage
        fields = ("title", "image", "cropping", "order", "is_active")
        widgets = {"image": forms.FileInput(attrs={"class": "carousel-upload", "accept": "image/*"})}
        labels = {"title": "Image description", "image": "Slide image", "is_active": "Show on homepage"}
        help_texts = {
            "title": "Describe the photo for visitors using screen readers.",
            "image": "For a sharp slide, use a photo at least 1200 × 500 pixels.",
            "order": "Lower numbers appear first.",
            "is_active": "",
        }
