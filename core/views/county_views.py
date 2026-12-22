"""
County-related views: counties list, map, and county detail.
"""
import re
from collections import Counter

from django.core.cache import cache
from django.db.models import Case, When, Value, IntegerField
from django.shortcuts import render, get_object_or_404
from django.utils.text import slugify

from users.models import Member

from ..cache_utils import cache_page_unless_debug
from ..models import County, PageContent


def _parse_county_plan(notes):
    """Parse plain-text county notes into structured sections and policy pillar blocks."""
    if not notes or not notes.strip():
        return []

    sections = []
    current = {
        'id': 'plan-overview',
        'title': 'Strategic Overview',
        'blocks': [],
    }

    for raw_line in notes.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Standalone section headings (e.g. "Economic Plan", "Social Plan")
        is_heading = (
            len(line) <= 60
            and ':' not in line
            and not line.endswith(('.', '!', '?'))
            and len(line.split()) <= 6
        )
        if is_heading:
            if current['blocks']:
                sections.append(current)
            sec_id = slugify(line) or f'section-{len(sections) + 1}'
            current = {'id': sec_id, 'title': line, 'blocks': []}
            continue

        # "Pillar Title: Description" lines
        if ':' in line:
            head, body = line.split(':', 1)
            head_clean = head.strip()
            body_clean = body.strip()
            if 3 <= len(head_clean) <= 65 and len(body_clean) > 10 and '.' not in head_clean:
                current['blocks'].append({
                    'type': 'pillar',
                    'title': head_clean,
                    'body': body_clean,
                })
                continue

        current['blocks'].append({
            'type': 'paragraph',
            'text': line,
        })

    if current['blocks']:
        sections.append(current)

    return sections


@cache_page_unless_debug(60 * 30)
def counties(request):
    all_counties = County.objects.annotate(
        status_order=Case(
            When(presence_status='active', then=Value(1)),
            When(presence_status='growing', then=Value(2)),
            When(presence_status='starting', then=Value(3)),
            When(presence_status='planned', then=Value(4)),
            default=Value(5),
            output_field=IntegerField(),
        )
    ).order_by('status_order', '-members_count', 'name')

    try:
        page_content = PageContent.objects.get(page_name='counties')
    except PageContent.DoesNotExist:
        page_content = None

    all_counties = list(all_counties.only(
        'name', 'code', 'slug', 'presence_status', 'members_count',
        'coordinator_name', 'offices_count',
    ))
    counts = Counter(county.presence_status for county in all_counties)
    stats = {
        'total': len(all_counties),
        'active': counts['active'],
        'growing': counts['growing'],
        'starting': counts['starting'],
        'planned': counts['planned'],
        'total_members': cache.get_or_set('counties:page_stats:v2', Member.objects.count, 300),
    }

    return render(request, 'core/counties.html', {
        'counties': all_counties,
        'stats': stats,
        'page_content': page_content,
    })


def county_map(request):
    counties_data = list(County.objects.all().values('name', 'presence_status', 'members_count', 'slug'))
    return render(request, 'core/county_map.html', {'counties_json': counties_data})


def county_detail(request, slug):
    county = get_object_or_404(County, slug=slug)
    county_short_name = re.sub(r'\s+county$', '', county.name.strip(), flags=re.IGNORECASE)
    constituencies = county.constituencies.all().order_by('name')
    constituencies_data = list(constituencies.values('name', 'slug'))
    aspirants = county.aspirant_profiles.filter(is_active=True).select_related('constituency').order_by('role', 'name')
    all_counties = County.objects.only('name', 'slug', 'code').order_by('name')
    plan_sections = _parse_county_plan(county.notes)

    return render(request, 'core/county_detail.html', {
        'county': county,
        'county_short_name': county_short_name,
        'members_count_formatted': f"{county.members_count:,}",
        'constituencies': constituencies,
        'constituencies_json': constituencies_data,
        'aspirants': aspirants,
        'all_counties': all_counties,
        'plan_sections': plan_sections,
    })
