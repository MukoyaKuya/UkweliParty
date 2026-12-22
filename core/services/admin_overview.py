"""Permission-scoped aggregates for the admin landing page."""

from datetime import datetime, time, timedelta

from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone

from aspirants.models import AspirantRegistration
from core.models import BlogPost, Event
from finance.models import Donation
from users.models import Member


def _bars(pairs):
    pairs = list(pairs)
    maximum = max((value for _, value in pairs), default=0) or 1
    return [
        {"label": label, "value": value, "percent": int(100 * value / maximum)}
        for label, value in pairs
    ]


def _trend(queryset, aggregate, dates, *, timestamp="created_at", minimum_peak=1):
    rows = (
        queryset.annotate(day=TruncDate(timestamp))
        .values("day")
        .annotate(value=aggregate)
        .order_by("day")
    )
    totals = {row["day"]: row["value"] or 0 for row in rows}
    values = [totals.get(day, 0) for day in dates]
    peak = max(max(values), minimum_peak)
    points = " ".join(
        f"{10 + index * 480 // (len(dates) - 1)},{112 - int(value * 96 / peak)}"
        for index, value in enumerate(values)
    )
    return {
        "total": sum(values),
        "points": points,
        "start": dates[0],
        "end": dates[-1],
        "rows": list(zip(dates, values, strict=True)),
    }


def _application_panel(dates, start):
    applications = AspirantRegistration.objects.exclude(status="draft")
    counts = dict(
        applications.order_by()
        .values("status")
        .annotate(total=Count("pk"))
        .values_list("status", "total")
    )
    total = sum(counts.values())
    rows = []
    offset = 0
    for status, label, color in (
        ("submitted", "Submitted", "#329af5"),
        ("under_review", "Under review", "#f8ba26"),
        ("approved", "Approved", "#24c787"),
        ("rejected", "Rejected", "#f25865"),
    ):
        count = counts.get(status, 0)
        percent = 100 * count / total if total else 0
        rows.append(
            {
                "label": label,
                "color": color,
                "count": count,
                "percent": percent,
                "offset": -offset,
            }
        )
        offset += percent
    # Older records predate the submitted_at field. Use their creation date.
    recent = applications.filter(
        Q(submitted_at__gte=start) | Q(submitted_at__isnull=True, created_at__gte=start)
    ).annotate(received_at=Coalesce("submitted_at", "created_at"))
    trend = _trend(recent, Count("pk"), dates, timestamp="received_at", minimum_peak=4)
    labels = [dates[index] for index in (0, 7, 14, 21, 29)]
    return {"total": total, "statuses": rows, "trend": trend, "labels": labels}


def get_admin_overview(user):
    today = timezone.localdate()
    dates = [today - timedelta(days=offset) for offset in range(29, -1, -1)]
    start = timezone.make_aware(datetime.combine(dates[0], time.min))
    trends = []
    breakdowns = []
    application_panel = None
    if user.has_perm("users.view_member"):
        members = Member.objects.filter(
            is_coordinator_applicant=False, created_at__gte=start
        )
        trends.append(
            {
                "title": "New members",
                "detail": "Daily registrations · last 30 days",
                "tone": "green",
                **_trend(members, Count("pk"), dates),
            }
        )
    if user.has_perm("finance.view_donation"):
        donations = Donation.objects.filter(status="COMPLETED", created_at__gte=start)
        trends.append(
            {
                "title": "Completed donations",
                "detail": "Daily recorded amount · last 30 days",
                "tone": "gold",
                "currency": "KES",
                **_trend(donations, Sum("amount"), dates),
            }
        )
    if user.has_perm("aspirants.view_aspirantregistration"):
        application_panel = _application_panel(dates, start)
    if user.has_perm("core.view_blogpost"):
        breakdowns.append(
            {
                "title": "Most read articles",
                "detail": "Lifetime views · published articles",
                "tone": "violet",
                "rows": _bars(
                    BlogPost.objects.filter(is_published=True)
                    .order_by("-views", "pk")
                    .values_list("title", "views")[:5]
                ),
            }
        )
    if user.has_perm("core.view_event"):
        breakdowns.append(
            {
                "title": "Event interest",
                "detail": "Gate pass downloads · top five events",
                "tone": "green",
                "rows": _bars(
                    Event.objects.order_by("-gate_pass_downloads", "pk").values_list(
                        "title", "gate_pass_downloads"
                    )[:5]
                ),
            }
        )
    return {
        "trends": trends,
        "breakdowns": breakdowns,
        "applications": application_panel,
    }
