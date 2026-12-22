"""Homepage rendering and section ordering."""

from functools import lru_cache

from django.shortcuts import render
from django.views.decorators.cache import never_cache

from core.cache_utils import cache_page_unless_debug
from core.selectors import homepage_content


@lru_cache(maxsize=24)
def _homepage_for_order(order):
    from core.home_sections import HOME_SECTIONS

    @cache_page_unless_debug(60 * 15, key_prefix="home-v1-" + "-".join(order))
    def page(request):
        context = homepage_content()
        context["home_order"] = ",".join(order)
        context["home_sections"] = [HOME_SECTIONS[key] for key in order]
        return render(request, "core/home.html", context)

    return page


@never_cache
def home(request):
    from core.context_processors import cached_site_settings
    from core.home_sections import ordered_keys

    request.home_settings = cached_site_settings()
    order = ordered_keys(request.home_settings.home_section_order)
    return _homepage_for_order(order)(request)
