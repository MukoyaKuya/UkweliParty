from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.core.exceptions import PermissionDenied
from django.views.decorators.cache import never_cache
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models_monitoring import ErrorEvent, ErrorIssue
from core.monitoring import capture_exception, get_system_health


@never_cache
@staff_member_required
@permission_required('core.view_errorissue', raise_exception=True)
def mastercheck_dashboard(request):
    status_filter = request.GET.get("status", "unresolved")
    level_filter = request.GET.get("level", "all")
    query = (request.GET.get("q") or "").strip()

    issues = ErrorIssue.objects.all()
    if status_filter in ("unresolved", "resolved", "ignored"):
        issues = issues.filter(status=status_filter)
    if level_filter in ("critical", "error", "warning", "info"):
        issues = issues.filter(level=level_filter)
    if query:
        issues = issues.filter(
            Q(exception_type__icontains=query)
            | Q(message__icontains=query)
            | Q(culprit__icontains=query)
        )

    since_24h = timezone.now() - timedelta(hours=24)
    kpi_unresolved = ErrorIssue.objects.filter(status="unresolved").count()
    kpi_resolved = ErrorIssue.objects.filter(status="resolved").count()
    kpi_events_24h = ErrorEvent.objects.filter(timestamp__gte=since_24h).count()
    kpi_total_occurrences = ErrorIssue.objects.aggregate(total=Sum("occurrence_count"))["total"] or 0

    health_checks = get_system_health()
    all_healthy = all(c["ok"] for c in health_checks)

    return render(
        request,
        "admin/mastercheck_dashboard.html",
        {
            "issues": issues[:100],
            "status_filter": status_filter,
            "level_filter": level_filter,
            "query": query,
            "kpi_unresolved": kpi_unresolved,
            "kpi_resolved": kpi_resolved,
            "kpi_events_24h": kpi_events_24h,
            "kpi_total_occurrences": kpi_total_occurrences,
            "health_checks": health_checks,
            "all_healthy": all_healthy,
        },
    )


@never_cache
@staff_member_required
@permission_required('core.view_errorissue', raise_exception=True)
@permission_required('core.view_errorevent', raise_exception=True)
def mastercheck_issue_detail(request, pk):
    issue = get_object_or_404(ErrorIssue, pk=pk)
    events = list(issue.events.select_related("user").order_by("-timestamp")[:25])

    selected_event_id = request.GET.get("event")
    selected_event = None
    if selected_event_id:
        selected_event = next((e for e in events if str(e.event_id) == selected_event_id), None)
    if selected_event is None and events:
        selected_event = events[0]

    return render(
        request,
        "admin/mastercheck_detail.html",
        {
            "issue": issue,
            "events": events,
            "selected_event": selected_event,
        },
    )


@never_cache
@staff_member_required
@permission_required('core.view_errorissue', raise_exception=True)
@require_POST
@permission_required('core.change_errorissue', raise_exception=True)
def mastercheck_issue_action(request, pk):
    issue = get_object_or_404(ErrorIssue, pk=pk)
    action = request.POST.get("action", "")

    if action == "resolve":
        issue.mark_resolved(user=request.user)
        messages.success(request, f"Marked '{issue.exception_type}' as Resolved.")
    elif action == "ignore":
        issue.mark_ignored()
        messages.info(request, f"Marked '{issue.exception_type}' as Ignored.")
    elif action == "reopen":
        issue.mark_unresolved()
        messages.warning(request, f"Reopened '{issue.exception_type}' as Unresolved.")
    elif action == "save_notes":
        issue.notes = (request.POST.get("notes") or "")[:4000]
        issue.save(update_fields=["notes"])
        messages.success(request, "Saved investigation notes.")
    elif action == "delete":
        if not request.user.has_perm('core.delete_errorissue'):
            raise PermissionDenied
        title = issue.exception_type
        issue.delete()
        messages.success(request, f"Deleted issue '{title}'.")
        return redirect("mastercheck_dashboard")

    next_url = request.POST.get("next")
    if next_url == "dashboard":
        return redirect("mastercheck_dashboard")
    return redirect("mastercheck_issue_detail", pk=issue.pk)


@never_cache
@staff_member_required
@permission_required('core.view_errorissue', raise_exception=True)
@require_POST
@permission_required('core.add_errorevent', raise_exception=True)
def mastercheck_test_error(request):
    try:
        raise RuntimeError("MasterCheck diagnostic test exception — error capture verified.")
    except RuntimeError as exc:
        event = capture_exception(
            exc,
            request=request,
            level="warning",
            status_code=500,
            extra={"source": "mastercheck_diagnostic_button", "triggered_by": request.user.username},
        )
    if event:
        messages.success(request, "Test event captured! Opening the grouped issue now.")
        return redirect("mastercheck_issue_detail", pk=event.issue_id)
    messages.error(request, "Could not capture test event.")
    return redirect("mastercheck_dashboard")


@never_cache
@staff_member_required
@permission_required('core.view_errorissue', raise_exception=True)
@require_POST
@permission_required('core.delete_errorevent', raise_exception=True)
def mastercheck_prune(request):
    cutoff = timezone.now() - timedelta(days=30)
    deleted_count, _ = ErrorEvent.objects.filter(timestamp__lt=cutoff).delete()
    messages.success(request, f"Pruned {deleted_count} event(s) older than 30 days.")
    return redirect("mastercheck_dashboard")
