"""Analytics aggregation helpers for the staff War Room dashboard."""

from datetime import timedelta
from decimal import Decimal

from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from aspirants.models import AspirantRegistration
from core.models import County, Event, NewsletterSubscriber
from finance.models import Donation
from users.models import Member

ALLOWED_RANGES = (7, 30, 90)

PRESENCE_META = (
    ('active', 'Active', '#085C2E'),
    ('growing', 'Growing', '#16A34A'),
    ('starting', 'Starting', '#D97706'),
    ('planned', 'Planned', '#94A3B8'),
)

ASPIRANT_STATUS_ORDER = (
    ('submitted', 'Submitted', '#0284C7'),
    ('under_review', 'Under Review', '#D97706'),
    ('approved', 'Approved', '#085C2E'),
    ('rejected', 'Rejected', '#C81E25'),
    ('draft', 'Draft', '#94A3B8'),
)

DEFAULT_SEAT_KEYS = ('president', 'governor', 'senator', 'woman_rep', 'mp', 'mca')


def parse_analytics_range(raw_range):
    """Return a validated day window from query input (7, 30, or 90)."""
    try:
        days = int(raw_range)
    except (TypeError, ValueError):
        return 30
    return days if days in ALLOWED_RANGES else 30


def _to_date(val):
    if val is None:
        return None
    return val.date() if hasattr(val, 'date') else val


def _pct(part, whole):
    if not whole:
        return 0
    return round((part / whole) * 100, 1)


def get_war_room_analytics(days=30):
    """Compute time-series, geographic, pipeline, financial, and demographic analytics."""
    days = parse_analytics_range(days)
    now = timezone.localtime()
    today_date = now.date()
    start_date = today_date - timedelta(days=days - 1)
    start_dt = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days - 1)

    date_axis = [start_date + timedelta(days=i) for i in range(days)]
    date_index = {d: idx for idx, d in enumerate(date_axis)}

    # 1. Time-series aggregations
    member_series = [0] * days
    coord_series = [0] * days
    for row in (
        Member.objects.filter(created_at__gte=start_dt)
        .annotate(day=TruncDate('created_at'))
        .values('day', 'is_coordinator_applicant')
        .annotate(total=Count('pk'))
    ):
        idx = date_index.get(_to_date(row['day']))
        if idx is not None:
            if row['is_coordinator_applicant']:
                coord_series[idx] += row['total']
            else:
                member_series[idx] += row['total']

    aspirant_series = [0] * days
    for row in (
        AspirantRegistration.objects.filter(created_at__gte=start_dt)
        .exclude(status='draft')
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(total=Count('pk'))
    ):
        idx = date_index.get(_to_date(row['day']))
        if idx is not None:
            aspirant_series[idx] += row['total']

    donation_series = [0.0] * days
    for row in (
        Donation.objects.filter(created_at__gte=start_dt, status='COMPLETED')
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(total=Sum('amount'))
    ):
        idx = date_index.get(_to_date(row['day']))
        if idx is not None and row['total'] is not None:
            donation_series[idx] += float(row['total'])

    # 2. County presence & county-level breakdown
    county_qs = County.objects.annotate(
        reg_members=Count('members', filter=Q(members__is_coordinator_applicant=False), distinct=True),
        coord_count=Count('members', filter=Q(members__is_coordinator_applicant=True), distinct=True),
        asp_count=Count(
            'aspirantregistration',
            filter=~Q(aspirantregistration__status='draft'),
            distinct=True,
        ),
        verified_asp_count=Count(
            'aspirantregistration',
            filter=Q(aspirantregistration__is_verified=True),
            distinct=True,
        ),
    ).order_by('-reg_members', '-asp_count', 'name')

    presence_map = {key: 0 for key, _, _ in PRESENCE_META}
    county_rows = []
    covered_counties = 0
    for c in county_qs:
        presence_map[c.presence_status] = presence_map.get(c.presence_status, 0) + 1
        total_activity = c.reg_members + c.coord_count + c.asp_count
        if total_activity > 0:
            covered_counties += 1
        county_rows.append({
            'id': c.id,
            'name': c.name,
            'code': c.code or '—',
            'presence_status': c.presence_status,
            'presence_label': c.get_presence_status_display().split(' - ')[0],
            'members_count': c.reg_members,
            'coordinators_count': c.coord_count,
            'aspirants_count': c.asp_count,
            'verified_aspirants_count': c.verified_asp_count,
            'total_activity': total_activity,
        })

    total_counties = len(county_rows)
    county_status_breakdown = [
        {
            'key': key,
            'label': label,
            'color': color,
            'count': presence_map.get(key, 0),
            'pct': _pct(presence_map.get(key, 0), total_counties),
        }
        for key, label, color in PRESENCE_META
    ]

    top_counties = [
        row for row in sorted(
            county_rows,
            key=lambda r: (-r['total_activity'], -r['members_count'], r['name']),
        )[:8]
        if row['total_activity'] > 0
    ]

    # 3. Aspirant pipeline & position breakdown
    status_counts = {key: 0 for key, _, _ in ASPIRANT_STATUS_ORDER}
    for row in AspirantRegistration.objects.values('status').annotate(total=Count('pk')):
        if row['status'] in status_counts:
            status_counts[row['status']] = row['total']

    aspirant_flags = AspirantRegistration.objects.aggregate(
        verified=Count('pk', filter=Q(is_verified=True)),
        paid=Count('pk', filter=Q(payment_status='completed')),
        non_draft=Count('pk', filter=~Q(status='draft')),
    )
    non_draft_total = aspirant_flags['non_draft'] or 0
    aspirant_funnel = [
        {
            'key': key,
            'label': label,
            'color': color,
            'count': status_counts[key],
            'pct': _pct(status_counts[key], non_draft_total if key != 'draft' else sum(status_counts.values())),
        }
        for key, label, color in ASPIRANT_STATUS_ORDER
    ]

    position_label_map = dict(AspirantRegistration.POSITION_CHOICES)
    raw_positions = {
        row['position']: row['total']
        for row in (
            AspirantRegistration.objects.exclude(status='draft')
            .exclude(position='')
            .values('position')
            .annotate(total=Count('pk'))
        )
    }
    ordered_position_keys = list(DEFAULT_SEAT_KEYS) + [
        k for k in raw_positions.keys() if k not in DEFAULT_SEAT_KEYS
    ]
    position_breakdown = []
    for pos_key in ordered_position_keys:
        cnt = raw_positions.get(pos_key, 0)
        if pos_key in DEFAULT_SEAT_KEYS or cnt > 0:
            position_breakdown.append({
                'key': pos_key,
                'label': position_label_map.get(pos_key, pos_key.replace('_', ' ').title()),
                'count': cnt,
                'pct': _pct(cnt, non_draft_total),
            })

    # 4. Donation health & averages
    donation_agg = Donation.objects.aggregate(
        completed_amount=Sum('amount', filter=Q(status='COMPLETED')),
        completed_count=Count('pk', filter=Q(status='COMPLETED')),
        pending_amount=Sum('amount', filter=Q(status='PENDING')),
        pending_count=Count('pk', filter=Q(status='PENDING')),
        failed_amount=Sum('amount', filter=Q(status='FAILED')),
        failed_count=Count('pk', filter=Q(status='FAILED')),
        avg_completed=Avg('amount', filter=Q(status='COMPLETED')),
        total_count=Count('pk'),
    )
    completed_count = donation_agg['completed_count'] or 0
    total_attempts = donation_agg['total_count'] or 0
    donation_health = {
        'completed_amount': donation_agg['completed_amount'] or Decimal('0'),
        'completed_count': completed_count,
        'pending_amount': donation_agg['pending_amount'] or Decimal('0'),
        'pending_count': donation_agg['pending_count'] or 0,
        'failed_amount': donation_agg['failed_amount'] or Decimal('0'),
        'failed_count': donation_agg['failed_count'] or 0,
        'avg_amount': donation_agg['avg_completed'] or Decimal('0'),
        'total_attempts': total_attempts,
        'completion_rate': _pct(completed_count, total_attempts),
    }

    # 5. Member demographics (regular comrades)
    regular_members = Member.objects.filter(is_coordinator_applicant=False)
    total_regular = regular_members.count()

    gender_counts = {'Male': 0, 'Female': 0, 'Intersex': 0, 'Unspecified': 0}
    for row in regular_members.values('sex').annotate(total=Count('pk')):
        key = row['sex'] if row['sex'] in gender_counts else 'Unspecified'
        gender_counts[key] += row['total']

    gender_colors = {
        'Male': '#085C2E',
        'Female': '#C81E25',
        'Intersex': '#0284C7',
        'Unspecified': '#94A3B8',
    }
    gender_breakdown = [
        {
            'label': label,
            'count': gender_counts[label],
            'pct': _pct(gender_counts[label], total_regular),
            'color': gender_colors[label],
        }
        for label in ('Male', 'Female', 'Intersex', 'Unspecified')
    ]

    interest_counts = {'Youth': 0, 'Women': 0, 'PWD': 0, 'Elderly': 0, 'General': 0}
    for row in regular_members.values('special_interest').annotate(total=Count('pk')):
        sig = row['special_interest']
        key = sig if sig in ('Youth', 'Women', 'PWD', 'Elderly') else 'General'
        interest_counts[key] += row['total']
    special_interest_breakdown = [
        {
            'label': label,
            'count': interest_counts[label],
            'pct': _pct(interest_counts[label], total_regular),
        }
        for label in ('Youth', 'Women', 'PWD', 'Elderly', 'General')
    ]

    age_counts = {'18–25': 0, '26–35': 0, '36–50': 0, '51+': 0}
    for dob in regular_members.filter(date_of_birth__isnull=False).values_list('date_of_birth', flat=True):
        age = today_date.year - dob.year - ((today_date.month, today_date.day) < (dob.month, dob.day))
        if age <= 25:
            age_counts['18–25'] += 1
        elif age <= 35:
            age_counts['26–35'] += 1
        elif age <= 50:
            age_counts['36–50'] += 1
        else:
            age_counts['51+'] += 1
    known_dob_total = sum(age_counts.values())
    age_breakdown = [
        {
            'label': label,
            'count': count,
            'pct': _pct(count, known_dob_total),
        }
        for label, count in age_counts.items()
    ]

    # 6. Engagement & reach
    event_agg = Event.objects.aggregate(
        total_events=Count('pk'),
        upcoming_events=Count('pk', filter=Q(date__gte=now)),
        gate_pass_downloads=Sum('gate_pass_downloads'),
    )
    engagement = {
        'newsletter_subscribers': NewsletterSubscriber.objects.count(),
        'total_events': event_agg['total_events'] or 0,
        'upcoming_events': event_agg['upcoming_events'] or 0,
        'gate_pass_downloads': event_agg['gate_pass_downloads'] or 0,
        'verified_aspirants': aspirant_flags['verified'] or 0,
        'paid_aspirants': aspirant_flags['paid'] or 0,
        'covered_counties': covered_counties,
        'active_counties': presence_map.get('active', 0),
        'total_counties': total_counties,
        'coverage_pct': _pct(covered_counties, total_counties),
    }

    chart_payload = {
        'range_days': days,
        'timeseries': {
            'labels': [d.strftime('%d %b') for d in date_axis],
            'iso_dates': [d.isoformat() for d in date_axis],
            'members': member_series,
            'coordinators': coord_series,
            'aspirants': aspirant_series,
            'donations': [round(v, 2) for v in donation_series],
            'totals': {
                'members': sum(member_series),
                'coordinators': sum(coord_series),
                'aspirants': sum(aspirant_series),
                'donations': round(sum(donation_series), 2),
            },
        },
        'county_presence': county_status_breakdown,
        'top_counties': top_counties,
        'aspirant_positions': position_breakdown,
        'aspirant_funnel': aspirant_funnel,
        'gender': gender_breakdown,
        'age_brackets': age_breakdown,
    }

    return {
        'range_days': days,
        'allowed_ranges': ALLOWED_RANGES,
        'county_rows': county_rows,
        'county_status_breakdown': county_status_breakdown,
        'top_counties': top_counties,
        'aspirant_funnel': aspirant_funnel,
        'position_breakdown': position_breakdown,
        'donation_health': donation_health,
        'gender_breakdown': gender_breakdown,
        'special_interest_breakdown': special_interest_breakdown,
        'age_breakdown': age_breakdown,
        'engagement': engagement,
        'chart_payload': chart_payload,
    }
