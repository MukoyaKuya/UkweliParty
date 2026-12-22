from django.contrib import admin, messages
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from core.home_sections import HOME_SECTIONS, ordered_keys
from core.models_site_settings import SiteSettings


@require_http_methods(["GET", "POST"])
def home_structure(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    settings = SiteSettings.get_settings()
    order = list(ordered_keys(settings.home_section_order))
    published = ",".join(order)
    if request.method == "POST":
        if request.POST.get("original_order") != published:
            messages.warning(request, "Another session changed the order. Review the published layout and try again.")
            return redirect("home_structure")
        if request.POST.get("action") == "revert":
            order = list(HOME_SECTIONS)
        elif request.POST.get("action") == "save":
            positions = {key: request.POST.get(f"position_{key}") for key in order}
            if set(positions.values()) != {str(i) for i in range(1, len(order) + 1)}:
                return HttpResponseBadRequest("Assign each section a different position.")
            order.sort(key=lambda key: int(positions[key]))
            updated = SiteSettings.objects.filter(
                pk=settings.pk, home_section_order=settings.home_section_order
            ).update(home_section_order=order)
            if updated:
                cache.delete("ukweli_site_settings_v2")
                messages.success(request, "Homepage order saved.")
            else:
                messages.warning(request, "Another session changed the order. Review the published layout and try again.")
            return redirect("home_structure")
        else:
            return HttpResponseBadRequest("Reload Home Structure to save your changes.")

    return render(request, "admin/home_structure.html", {
        **admin.site.each_context(request),
        "title": "Home Structure",
        "sections": [(key, HOME_SECTIONS[key]) for key in order],
        "positions": range(1, len(order) + 1),
        "original_order": published,
        "default_order": ",".join(HOME_SECTIONS),
    })
