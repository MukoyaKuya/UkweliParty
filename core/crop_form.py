from django import forms
from PIL import Image


class ImageCropWidget(forms.TextInput):
    template_name = "admin/carousel_crop.html"

    class Media:
        css = {"all": ("css/carousel-crop.css",)}
        js = ("js/carousel-crop.js",)

    def id_for_label(self, id_):
        return f"{id_}_zoom"


class CroppedImageForm(forms.ModelForm):
    cropping = forms.CharField(required=False, widget=ImageCropWidget)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "cropping" not in self.fields:
            return
        self.fields["cropping"].label = self.crop_label
        field = self.instance._meta.get_field("cropping")
        self.ratio = None if field.free_crop else field.width / field.height
        self.fields["cropping"].widget.attrs.update({
            "preview": self.preview_label,
            "free": field.free_crop,
            "source": self.instance.image.url if self.instance.image else "",
            "saved": self.instance.cropping or "",
            "width": field.width,
            "height": field.height,
            "replacement": self.add_prefix("image") in self.files,
        })

    def clean_cropping(self):
        box = self.cleaned_data["cropping"]
        image = self.cleaned_data.get("image")
        if not image:
            return ""
        if not box:
            if self.add_prefix("image") in self.files:
                return ""
            return self.instance.cropping or ""
        if self.add_prefix("image") not in self.files and box == self.instance.cropping:
            return box
        try:
            left, top, right, bottom = map(int, box.split(","))
        except ValueError:
            raise forms.ValidationError("Reset the crop and try again.")
        try:
            with Image.open(image.open()) as photo:
                width, height = photo.size
                if photo.getexif().get(274) in (5, 6, 7, 8):
                    width, height = height, width
        except OSError:
            raise forms.ValidationError("The original image is unavailable. Choose a replacement.")
        image.seek(0)
        if not (0 <= left < right <= width and 0 <= top < bottom <= height
                and (self.ratio is None or abs((right - left) / self.ratio - (bottom - top)) <= 1)):
            raise forms.ValidationError("The selection does not fit this photo. Reset the crop and try again.")
        return f"{left},{top},{right},{bottom}"
