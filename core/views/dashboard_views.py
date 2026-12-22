"""
Dashboard and admin dashboard callback views.
"""
import csv

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from aspirants.models import AspirantRegistration
from finance.models import Donation
from users.models import Member

from ..cache_utils import get_dashboard_stats
from ..services.analytics import get_war_room_analytics, parse_analytics_range


def _csv_safe(value):
    text = str(value)
    if text and text[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + text
    return text


@never_cache
@staff_member_required
@permission_required(('users.view_member', 'finance.view_donation', 'aspirants.view_aspirantregistration'), raise_exception=True)
def dashboard(request):
    """Analytics dashboard; stats from cache, analytics & recent lists fresh."""
    days = parse_analytics_range(request.GET.get('range'))
    analytics = get_war_room_analytics(days=days)

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="ukweli-county-analytics-{days}d.csv"'
        writer = csv.writer(response)
        writer.writerow([
            'County Code',
            'County',
            'Presence Status',
            'Comrades',
            'Coordinators',
            'Aspirants',
            'Verified Aspirants',
        ])
        for row in analytics['county_rows']:
            writer.writerow([
                _csv_safe(row['code']),
                _csv_safe(row['name']),
                _csv_safe(row['presence_label']),
                row['members_count'],
                row['coordinators_count'],
                row['aspirants_count'],
                row['verified_aspirants_count'],
            ])
        return response

    dashboard_stats = get_dashboard_stats()
    recent_members = (
        Member.objects.filter(is_coordinator_applicant=False)
        .select_related('county')
        .order_by('-created_at')[:6]
    )
    recent_donations = Donation.objects.order_by('-created_at')[:6]
    recent_aspirants = (
        AspirantRegistration.objects.exclude(status='draft')
        .select_related('county')
        .order_by('-created_at')[:6]
    )

    context = {
        **dashboard_stats,
        **analytics,
        'recent_members': recent_members,
        'recent_donations': recent_donations,
        'recent_aspirants': recent_aspirants,
    }
    return render(request, 'core/dashboard.html', context)


def dashboard_callback(request, context):
    """Callback to provide custom context to the Unfold admin dashboard."""
    if not request.user.is_superuser:
        context['title'] = 'Editorial dashboard'
        context['app_list'] = []
        context['available_apps'] = []
        return context
    from ..services.admin_overview import get_admin_overview
    from ..services.newswire_review import review_notifications

    context["overview"] = get_admin_overview(request.user)
    context["news_reviews"] = review_notifications()
    return context
