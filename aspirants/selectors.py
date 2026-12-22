from django.db.models import Case, Count, Q, When

from .models import Aspirant


ROLE_PRIORITY = ('president', 'governor', 'senator', 'woman_rep', 'mp', 'mca')


def _filtered_active_aspirants(query='', county_slug=''):
    profiles = Aspirant.objects.filter(is_active=True).select_related(
        'county', 'constituency', 'constituency__county'
    )
    if county_slug:
        profiles = profiles.filter(
            Q(county__slug=county_slug) | Q(constituency__county__slug=county_slug)
        )
    if query:
        profiles = profiles.filter(
            Q(name__icontains=query)
            | Q(county__name__icontains=query)
            | Q(constituency__name__icontains=query)
            | Q(ward__icontains=query)
        )
    return profiles


def public_aspirants(role='all', query='', county_slug=''):
    profiles = _filtered_active_aspirants(query=query, county_slug=county_slug)
    if role != 'all':
        return profiles.filter(role=role).order_by('name', 'pk')
    priority = Case(
        *(When(role=value, then=index) for index, value in enumerate(ROLE_PRIORITY)),
        default=len(ROLE_PRIORITY),
    )
    return profiles.order_by(priority, 'name', 'pk')


def public_aspirant_role_counts(query='', county_slug=''):
    """Return active aspirant counts keyed by role slug plus 'all'."""
    counts = {role: 0 for role in ROLE_PRIORITY}
    rows = (
        _filtered_active_aspirants(query=query, county_slug=county_slug)
        .values('role')
        .annotate(total=Count('id'))
    )
    total = 0
    for row in rows:
        role_key = row['role']
        row_total = row['total']
        if role_key in counts:
            counts[role_key] = row_total
        total += row_total
    counts['all'] = total
    return counts
