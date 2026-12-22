"""Serve public uploaded images for local previews without exposing private files."""

from pathlib import Path

from django.conf import settings
from django.http import Http404
from django.urls import re_path
from django.views.static import serve

from .urls import urlpatterns as application_patterns


def public_image(request, path):
    root = Path(settings.MEDIA_ROOT).resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root):
        raise Http404
    relative = target.relative_to(root).as_posix().lower()
    private_prefixes = (
        "member_cards/",
        "reports/",
        "aspirants/photos/",
        "aspirants/profiles/",
    )
    if relative.startswith(private_prefixes) or target.suffix.lower() not in {
        ".png",
        ".jpg",
        ".jpeg",
        ".jfif",
        ".webp",
        ".gif",
        ".svg",
        ".avif",
        ".ico",
    }:
        raise Http404
    return serve(request, path, document_root=root, show_indexes=False)


urlpatterns = [*application_patterns, re_path(r"^media/(?P<path>.*)$", public_image)]
