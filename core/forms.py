import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from django import forms

from .crop_form import CroppedImageForm
from .models import BlogPost


class BlogPostForm(CroppedImageForm):
    crop_label = "Cover crop"
    preview_label = "Cover preview"

    class Meta:
        model = BlogPost
        fields = ("title", "excerpt", "content", "image", "cropping", "video_url",
                  "video_file", "category", "author", "slug", "is_published", "is_featured")
        widgets = {
            "image": forms.ClearableFileInput(attrs={"accept": "image/*", "class": "carousel-upload"}),
              "video_file": forms.ClearableFileInput(attrs={"accept": "video/mp4,.mp4", "class": "carousel-upload"}),
        }
        labels = {
            "excerpt": "Summary", "content": "Article body", "image": "Cover image",
            "slug": "URL slug", "is_published": "Publish on the website",
            "is_featured": "Mark as featured", "video_url": "Video link",
        }
        help_texts = {
            "excerpt": "A short introduction for the news listing.",
            "content": "Start a new line for each paragraph.",
            "image": "Keep the full image or choose a crop to fit your photo or poster.",
            "video_url": "Paste a YouTube or Vimeo link, or upload an MP4 below.",
            "video_file": "Video takes priority over the cover on the article page. A link takes priority over an upload.",
            "slug": "Generated from the title. Edit before publishing if needed.",
            "is_featured": "",
        }

    def clean_video_url(self):
        value = self.cleaned_data["video_url"]
        if not value or "video_url" not in self.changed_data:
            return value
        url = urlsplit(value)
        parts = url.path.strip("/").split("/")
        video_id = ""
        if url.hostname == "youtu.be" and len(parts) == 1:
            video_id = parts[0]
        elif url.hostname in {"youtube.com", "www.youtube.com", "m.youtube.com", "www.youtube-nocookie.com"}:
            if parts == ["watch"]:
                video_id = parse_qs(url.query).get("v", [""])[0]
            elif len(parts) == 2 and parts[0] in {"embed", "shorts"}:
                video_id = parts[1]
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return f"https://www.youtube-nocookie.com/embed/{video_id}"
        if url.hostname in {"vimeo.com", "www.vimeo.com", "player.vimeo.com"} and re.fullmatch(r"[0-9]+", parts[-1]):
            return f"https://player.vimeo.com/video/{parts[-1]}"
        raise forms.ValidationError("Enter a YouTube or Vimeo video URL.")

    def clean_video_file(self):
        video = self.cleaned_data["video_file"]
        if not video or "video_file" not in self.files:
            return video
        header = video.read(12)
        video.seek(0)
        if Path(video.name).suffix.lower() != ".mp4" or header[4:8] != b"ftyp":
            raise forms.ValidationError("Upload an MP4 video.")
        if video.size > 50 * 1024 * 1024:
            raise forms.ValidationError("Videos must be 50 MB or smaller. Use a video link for larger files.")
        return video


class ContactForm(forms.Form):
    name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'contact-control w-full p-3 border border-gray-300 rounded-lg font-normal text-base focus:outline-none focus:border-green-700 focus:ring-2 focus:ring-green-100 transition-colors',
            'placeholder': 'Your Full Name'
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'contact-control w-full p-3 border border-gray-300 rounded-lg font-normal text-base focus:outline-none focus:border-green-700 focus:ring-2 focus:ring-green-100 transition-colors',
            'placeholder': 'your.email@example.com'
        })
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'contact-control w-full p-3 border border-gray-300 rounded-lg font-normal text-base focus:outline-none focus:border-green-700 focus:ring-2 focus:ring-green-100 transition-colors',
            'placeholder': '+254 7XX XXX XXX (Optional)'
        })
    )
    subject = forms.ChoiceField(
        choices=[
            ('', 'Select a Subject'),
            ('membership', 'Membership Inquiry'),
            ('donation', 'Donation Question'),
            ('media', 'Media / Press'),
            ('volunteering', 'Volunteering'),
            ('policy', 'Policy Feedback'),
            ('complaint', 'Complaint'),
            ('other', 'Other'),
        ],
        widget=forms.Select(attrs={
            'class': 'contact-control w-full p-3 border border-gray-300 rounded-lg font-normal text-base focus:outline-none focus:border-green-700 focus:ring-2 focus:ring-green-100 transition-colors bg-white cursor-pointer'
        })
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'contact-control w-full p-3 border border-gray-300 rounded-lg font-normal text-base focus:outline-none focus:border-green-700 focus:ring-2 focus:ring-green-100 transition-colors resize-y',
            'placeholder': 'Write your message here...',
            'rows': 3
        })
    )


class NewsletterForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'placeholder': 'Enter your email address',
            'class': 'bg-white/10 border-2 border-white/20 text-white placeholder-gray-400 px-6 py-4 font-bold text-lg focus:outline-none focus:border-brand-red focus:bg-black transition-all w-full',
            'aria-label': 'Email Address'
        })
    )


