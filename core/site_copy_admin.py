"""Admin catalog for public template copy."""

from django import forms
from django.contrib import messages
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, QueryDict
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse

from .cache_utils import invalidate_home_cache
from .models_site_settings import SiteSettings
from .site_copy import copy_catalog


SECTIONS = {
    "home": "Home",
    "about": "About",
    "town-halls": "Town Halls",
    "support": "Support",
    "campaigns": "Campaigns and manifesto",
    "resources": "Resources",
    "shop": "Shop",
    "membership": "Join Party",
    "applications": "Aspirant registration",
    "news": "News and gallery",
    "counties": "Counties and communities",
    "header": "Shared header and footer",
    "other": "Other pages",
}

TICKER_PREFIXES = (
    "MWANZO MPYA!",
    "SUPPORT OUR MOVEMENT:",
    "KAZI NA HAKI — ORGANIZING",
    "MEMBERSHIP REGISTRATION ONGOING",
)

HOME_PARTS = {
    "partials/core/home_hero.html": "Hero",
    "partials/core/home/mission.html": "Mission",
    "partials/core/home/video.html": "Video",
    "partials/core/home/news.html": "Latest news",
    "partials/core/home/welcome.html": "Welcome",
}


def copy_location(item):
    template = item.template
    if template == "base.html" and item.default.startswith(TICKER_PREFIXES):
        return "header", "Scrolling announcements"
    if template == "base.html" or any(name in template for name in ("mobile_nav", "footer", "sidebar")):
        return "header", "Shared layout"
    if template == "core/home.html" or template in HOME_PARTS or template.startswith("partials/core/home/"):
        return "home", HOME_PARTS.get(template, "Homepage")
    if template == "core/about.html" or "leader_detail" in template:
        return "about", "About the party"
    if any(name in template for name in ("event", "gate_pass")):
        return "town-halls", "Events and passes"
    if template.startswith("finance/"):
        return "support", "Donations"
    if any(name in template for name in ("manifesto", "cannabis", "dignity", "labour", "land.html")):
        name = template.rsplit("/", 1)[-1].removesuffix(".html")
        labels = {
            "manifesto": "Manifesto overview",
            "manifesto_detail": "Manifesto detail",
            "cannabis_country_detail": "Country profiles",
        }
        return "campaigns", labels.get(name, name.replace("manifesto_", "").replace("_", " ").capitalize())
    if any(name in template for name in ("resources", "policy", "terms")):
        return "resources", "Resources and policies"
    if any(name in template for name in ("shop", "vendor", "product")):
        return "shop", "Shop and vendors"
    if template.startswith("users/"):
        return "membership", "Membership"
    if template.startswith("aspirants/"):
        return "applications", "Aspirant applications"
    if any(name in template for name in ("blog", "gallery")):
        return "news", "News and gallery"
    if any(name in template for name in ("county", "counties", "tribe")):
        return "counties", "Counties and communities"
    return "other", "Other pages"


MISSION_TEMPLATE = "partials/core/home/mission.html"
MISSION_FIELDS = {
    "kicker": "Welcome to",
    "heading": "Ukweli Party",
    "subtitle": "Haki na Kazi",
}
MISSION_STATEMENT = (
    "A social democratic national political organization and movement of diverse citizens, "
    "working together towards a Kenya that is governed democratically and competently."
)
MISSION_STATEMENT_KEY = "home_mission_statement"
MISSION_WHO_LABEL_KEY = "home_mission_who_label"
MISSION_WHO_LABEL_DEFAULT = "Who We Are"
MISSION_GUIDED_TEXT = frozenset((*MISSION_FIELDS.values(), MISSION_STATEMENT))


class HomeMissionForm(forms.Form):
    kicker = forms.CharField(label="Opening line", max_length=80)
    heading = forms.CharField(label="Banner heading", max_length=160)
    subtitle = forms.CharField(label="Banner subtitle", max_length=300)
    who_label = forms.CharField(label="Mission Intro", max_length=80)
    banner_image = forms.ImageField(label="Background image", required=False)
    clear_banner = forms.BooleanField(label="Remove image and use green background", required=False)
    statement = forms.CharField(
        label="Mission statement", max_length=3000, widget=forms.Textarea(attrs={"rows": 5}),
    )

    def clean(self):
        data = super().clean()
        if data.get("banner_image") and data.get("clear_banner"):
            self.add_error("clear_banner", "Choose either a replacement image or removal.")
        return data


def _edit_home_mission(model_admin, request, catalog, overrides, url):
    keys = {item.default: item.key for item in catalog.values() if item.template == MISSION_TEMPLATE}
    fields = {name: keys[text] for name, text in MISSION_FIELDS.items() if text in keys}
    defaults = {name: MISSION_FIELDS[name] for name in fields}
    defaults.update(who_label=MISSION_WHO_LABEL_DEFAULT, statement=MISSION_STATEMENT)
    fields.update(who_label=MISSION_WHO_LABEL_KEY, statement=MISSION_STATEMENT_KEY)
    initial = {name: overrides.get(key, defaults[name]) for name, key in fields.items()}
    # Respect wording previously saved through the general template editor.
    statement_key = keys.get(MISSION_STATEMENT)
    if statement_key in overrides and MISSION_STATEMENT_KEY not in overrides:
        initial["statement"] = overrides[statement_key]
    reset = request.method == "POST" and request.POST.get("action") == "reset"
    data = defaults if reset else request.POST if request.method == "POST" else None
    files = request.FILES if request.method == "POST" and not reset else None
    form = HomeMissionForm(
        data=data,
        files=files,
        initial=initial,
    )
    for name in MISSION_FIELDS:
        if name not in fields:
            form.fields.pop(name)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            row, _ = SiteSettings.objects.select_for_update().get_or_create(pk=1)
            previous_banner = row.home_mission_banner.name if row.home_mission_banner else None
            banner_image = form.cleaned_data["banner_image"]
            clear_banner = form.cleaned_data["clear_banner"]
            if banner_image:
                row.home_mission_banner = banner_image
            elif clear_banner:
                row.home_mission_banner = None
            if statement_key:
                row.copy_overrides.pop(statement_key, None)
            for name, key in fields.items():
                value = form.cleaned_data[name]
                if value == defaults[name]:
                    row.copy_overrides.pop(key, None)
                else:
                    row.copy_overrides[key] = value
            row.save(update_fields=["copy_overrides", "home_mission_banner", "updated_at"])
            if previous_banner and previous_banner != row.home_mission_banner.name:
                storage = row.home_mission_banner.storage
                transaction.on_commit(lambda: storage.delete(previous_banner), robust=True)
            model_admin.log_change(request, row, "Updated the second scroll banner and mission.")
            transaction.on_commit(_invalidate_copy, robust=True)
        messages.success(request, "Default wording restored." if reset else "Banner and mission saved.")
        return redirect(f"{url}?panel=home-mission")

    current = SiteSettings.objects.filter(pk=1).only("home_mission_banner").first()
    return TemplateResponse(request, "admin/core/sitesettings/home_mission.html", {
        **model_admin.admin_site.each_context(request),
        "opts": model_admin.model._meta,
        "title": "Second scroll banner and mission",
        "form": form,
        "copy_url": url,
        "homepage_url": f"{reverse('home')}#home-mission",
        "is_customized": initial != defaults,
        "current_banner_url": current.home_mission_banner.url if current and current.home_mission_banner else None,
    })


ANNOUNCEMENT_LABELS = (
    "Love and Courage",
    "Support and M-Pesa",
    "County organizing",
    "Membership registration",
)


def _edit_announcements(model_admin, request, catalog, overrides, url):
    entries = [
        next(item for item in catalog.values()
             if item.template == "base.html" and item.default.startswith(prefix))
        for prefix in TICKER_PREFIXES
    ]
    fields = {
        f"announcement_{index}": (entry, label)
        for index, (entry, label) in enumerate(zip(entries, ANNOUNCEMENT_LABELS), start=1)
    }
    defaults = {name: entry.default for name, (entry, _) in fields.items()}
    initial = {
        name: overrides.get(entry.key, entry.default)
        for name, (entry, _) in fields.items()
    }
    reset = request.method == "POST" and request.POST.get("action") == "reset"
    form = forms.Form(
        defaults if reset else request.POST if request.method == "POST" else None,
        initial=initial,
    )
    for name, (_, label) in fields.items():
        form.fields[name] = forms.CharField(label=label, max_length=300)

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            row, _ = SiteSettings.objects.select_for_update().get_or_create(pk=1)
            for name, (entry, _) in fields.items():
                value = form.cleaned_data[name]
                if value == entry.default:
                    row.copy_overrides.pop(entry.key, None)
                else:
                    row.copy_overrides[entry.key] = value
            SiteSettings.objects.filter(pk=row.pk).update(copy_overrides=row.copy_overrides)
            model_admin.log_change(request, row, "Updated the scrolling announcements.")
            transaction.on_commit(_invalidate_copy, robust=True)
        messages.success(request, "Default wording restored." if reset else "Announcements published.")
        return redirect(f"{url}?panel=announcements")

    return TemplateResponse(request, "admin/core/sitesettings/announcements.html", {
        **model_admin.admin_site.each_context(request),
        "opts": model_admin.model._meta,
        "title": "Scrolling announcements",
        "form": form,
        "copy_url": url,
        "homepage_url": reverse("home"),
        "is_customized": initial != defaults,
    })


PAGE_TITLES = {
    "base.html": "Site header and navigation",
    "core/home.html": "Other homepage wording",
    "core/about.html": "About the party",
    "core/events.html": "Town halls and events",
    "core/shop.html": "Shop landing page",
    "core/shop_list.html": "Shop listings",
    "finance/donate.html": "Support and donations",
    "users/join.html": "Join the party form",
    "users/join_coordinator.html": "Coordinator application",
    "users/success.html": "Membership confirmation",
}


def _guided_entries(catalog, section):
    groups = {}
    for item in catalog.values():
        group, area = copy_location(item)
        if group != section or area == "Scrolling announcements":
            continue
        if item.template == MISSION_TEMPLATE and item.default in MISSION_GUIDED_TEXT:
            continue
        groups.setdefault(item.template, []).append(item)
    return groups


def _page_title(source):
    if source in PAGE_TITLES:
        return PAGE_TITLES[source]
    if source in HOME_PARTS:
        label = HOME_PARTS[source]
        return {
            "Hero": "Homepage introduction",
            "Mission": "Carousel controls",
        }.get(label, label)
    return source.rsplit("/", 1)[-1].removesuffix(".html").replace("_", " ").capitalize()


def _edit_copy_group(model_admin, request, catalog, overrides, url, section):
    source = request.GET.get("source", "")
    entries = _guided_entries(catalog, section).get(source)
    if not entries:
        raise Http404

    page = Paginator(entries, 12).get_page(request.GET.get("batch"))
    fields = {f"text_{item.key}": item for item in page}
    initial = {
        name: overrides.get(item.key, item.default) for name, item in fields.items()
    }
    form = forms.Form(
        request.POST if request.method == "POST" else None, initial=initial,
    )
    for name, item in fields.items():
        widget = forms.Textarea(attrs={"rows": 3}) if len(item.default) > 90 else forms.TextInput()
        form.fields[name] = forms.CharField(required=False, max_length=8000, widget=widget)
    filters = QueryDict(mutable=True)
    filters.update({"section": section, "source": source, "batch": page.number})
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            row, _ = SiteSettings.objects.select_for_update().get_or_create(pk=1)
            for name in form.changed_data:
                if name not in request.POST:
                    continue
                replacement = form.cleaned_data[name]
                item = fields[name]
                if replacement and replacement != item.default:
                    row.copy_overrides[item.key] = replacement
                else:
                    row.copy_overrides.pop(item.key, None)
            SiteSettings.objects.filter(pk=row.pk).update(copy_overrides=row.copy_overrides)
            model_admin.log_change(request, row, f"Updated wording for {_page_title(source)}.")
            transaction.on_commit(_invalidate_copy, robust=True)
        messages.success(request, "Website text published.")
        return redirect(f"{url}?{filters.urlencode()}")

    return TemplateResponse(request, "admin/core/sitesettings/edit_group.html", {
        **model_admin.admin_site.each_context(request),
        "opts": model_admin.model._meta,
        "title": _page_title(source),
        "section_title": SECTIONS[section],
        "section": section,
        "copy_url": url,
        "form": form,
        "fields": [(form[name], item.default) for name, item in fields.items()],
        "page": page,
    })


class CopyOverrideForm(forms.Form):
    replacement = forms.CharField(
        required=False,
        max_length=8000,
        widget=forms.Textarea(attrs={"rows": 5}),
        help_text="Use plain text. Leave this field blank to restore the default.",
    )


def _invalidate_copy():
    cache.delete("ukweli_site_settings_v2")
    invalidate_home_cache()


def edit_site_copy(model_admin, request):
    if not model_admin.has_change_permission(request):
        raise PermissionDenied

    catalog = copy_catalog()
    key = request.GET.get("key")
    entry = catalog.get(key) if key else None
    url = reverse("admin:core_sitesettings_copy")
    current = SiteSettings.objects.filter(pk=1).first()
    overrides = current.copy_overrides if current else {}
    form = None

    if request.GET.get("panel") == "announcements":
        return _edit_announcements(model_admin, request, catalog, overrides, url)
    if request.GET.get("panel") == "home-mission":
        return _edit_home_mission(model_admin, request, catalog, overrides, url)
    if entry and entry.template == MISSION_TEMPLATE and entry.default in MISSION_GUIDED_TEXT:
        return redirect(f"{url}?panel=home-mission")

    if "source" in request.GET:
        section = request.GET.get("section")
        if section not in SECTIONS or key:
            raise Http404
        return _edit_copy_group(model_admin, request, catalog, overrides, url, section)

    if key and entry is None:
        raise Http404
    if request.method == "POST" and entry is None:
        raise Http404

    query = request.GET.get("q", "").strip()[:160]
    requested_section = request.GET.get("section", "")
    section = (
        requested_section if requested_section in SECTIONS or requested_section == "all"
        else "all" if query else "home"
    )
    customized_only = request.GET.get("status") == "customized"
    area = request.GET.get("area", "")[:100]
    filters = QueryDict(mutable=True)
    for name, value in (
        ("q", query), ("section", requested_section if requested_section in {*SECTIONS, "all"} else ""),
        ("status", "customized" if customized_only else ""),
        ("area", area),
        ("page", request.GET.get("page", "")),
    ):
        if value:
            filters[name] = value
    return_url = f"{url}?{filters.urlencode()}" if filters else url

    if entry:
        reset = request.method == "POST" and request.POST.get("action") == "reset"
        form = CopyOverrideForm(
            {} if reset else request.POST if request.method == "POST" else None,
            initial={"replacement": overrides.get(key, entry.default)},
        )
        if request.method == "POST" and form.is_valid():
            replacement = form.cleaned_data["replacement"]
            with transaction.atomic():
                row, _ = SiteSettings.objects.select_for_update().get_or_create(pk=1)
                if replacement and replacement != entry.default:
                    row.copy_overrides[key] = replacement
                else:
                    row.copy_overrides.pop(key, None)
                SiteSettings.objects.filter(pk=row.pk).update(copy_overrides=row.copy_overrides)
                model_admin.log_change(request, row, f"Updated platform text in {entry.template}.")
                transaction.on_commit(_invalidate_copy, robust=True)
            messages.success(request, "Default wording restored." if reset else "Public site text saved.")
            filters["key"] = key
            return redirect(f"{url}?{filters.urlencode()}")

    terms = query.casefold().split()
    matches = []
    areas = set()
    if not entry:
        for item in catalog.values():
            if item.template == MISSION_TEMPLATE and item.default in MISSION_GUIDED_TEXT:
                continue
            group, label = copy_location(item)
            replacement = overrides.get(item.key)
            in_section = section in {"all", group} or (
                section == "home" and label == "Scrolling announcements"
            )
            if not in_section:
                continue
            areas.add(label)
            if (area and area != label) or (customized_only and replacement is None):
                continue
            searchable = f"{SECTIONS[group]} {label} {item.template} {item.default} {replacement or ''}".casefold()
            if all(term in searchable for term in terms):
                matches.append((item, replacement, label, group))
        order = {name: index for index, name in enumerate(SECTIONS)}
        if section == "home":
            home_order = {
                label: index for index, label in enumerate(
                    ("Scrolling announcements", "Homepage", *HOME_PARTS.values())
                )
            }
            home_order["Hero"] = -1
            matches.sort(key=lambda match: home_order.get(match[2], len(home_order)))
        else:
            matches.sort(key=lambda match: order[match[3]])
    page = Paginator(matches, 25).get_page(request.GET.get("page"))

    guided_pages = []
    if section in SECTIONS and not (entry or query or area or customized_only):
        for source, items in _guided_entries(catalog, section).items():
            if source == "partials/core/home_hero.html":
                continue
            label = _page_title(source)
            guided_pages.append((source, label, len(items)))

    return TemplateResponse(request, "admin/core/sitesettings/site_copy.html", {
        **model_admin.admin_site.each_context(request),
        "opts": model_admin.model._meta,
        "title": "Public site text",
        "entry": entry,
        "entry_section": copy_location(entry)[1] if entry else "",
        "entry_customized": key in overrides,
        "form": form,
        "query": query,
        "sections": SECTIONS,
        "section": section,
        "section_title": SECTIONS.get(section, "All site text"),
        "guided_pages": guided_pages,
        "area": area,
        "areas": sorted(areas) if section != "all" else [],
        "customized_only": customized_only,
        "page": page,
        "copy_url": url,
        "return_url": return_url,
    })
