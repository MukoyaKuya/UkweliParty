"""Public information, gallery and event listing pages."""

from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from core.cache_utils import cache_page_unless_debug
from core.models import County, Event, GalleryPost, Leader, ManifestoItem, PageContent
from users.models import Member


@cache_page_unless_debug(60 * 15)
def about(request):
    leaders = Leader.objects.all()
    try:
        page_content = PageContent.objects.get(page_name="about")
        member_count = (
            page_content.kpi_value
            if page_content.kpi_value is not None
            else Member.objects.count()
        )
    except PageContent.DoesNotExist:
        page_content = None
        member_count = Member.objects.count()

    total_counties = County.objects.count()
    active_counties = County.objects.filter(presence_status="active").count()

    return render(
        request,
        "core/about.html",
        {
            "leaders": leaders,
            "member_count": member_count,
            "total_counties": total_counties,
            "active_counties": active_counties,
            "page_content": page_content,
        },
    )


@cache_page_unless_debug(60 * 60)
def manifesto(request):
    items = ManifestoItem.objects.all()
    return render(request, "core/manifesto.html", {"items": items})


def manifesto_detail(request, slug):
    item = get_object_or_404(ManifestoItem, slug=slug)
    return render(request, "core/manifesto_detail.html", {"item": item})


def _post_page(request, posts):
    return Paginator(posts.order_by("-created_at", "-pk"), 12).get_page(
        request.GET.get("page")
    )


@cache_page_unless_debug(60 * 20)
def gallery(request):
    posts = GalleryPost.objects.prefetch_related("images").all()
    return render(request, "core/gallery.html", {"posts": _post_page(request, posts)})


def leader_detail(request, slug):
    leader = get_object_or_404(Leader, slug=slug)
    return render(request, "core/leader_detail.html", {"leader": leader})


def manifesto_list(request):
    commandments = list(
        ManifestoItem.objects.order_by("order").values_list("title", flat=True)
    )
    # Fallback to hardcoded list if database is empty
    if not commandments:
        commandments = [
            "Dismantling Corruption & Impunity",
            "Full Implementation of the 2010 Constitution",
            "Universal Public Healthcare",
            "Quality Public Education for All",
            "Economic Justice & Living Wages",
            "Clean Water, Housing & Electricity",
            "Food Sovereignty & Farmer Support",
            "Active Citizenship & Grassroots Power",
        ]
    return render(
        request, "partials/manifesto_list.html", {"commandments": commandments}
    )


def events(request):
    upcoming_events = Event.objects.filter(date__gte=timezone.now()).order_by("date")
    past_events = Event.objects.filter(date__lt=timezone.now()).order_by("-date")
    return render(
        request,
        "core/events.html",
        {"upcoming_events": upcoming_events, "past_events": past_events},
    )
