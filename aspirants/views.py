from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.cache import never_cache
from django.core.paginator import Paginator
from django.db.models import Count, Q, Prefetch
from django.http import FileResponse, HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.views.decorators.http import require_safe
from django.views.decorators.http import require_http_methods
from django_ratelimit.decorators import ratelimit
from core.utils.request import ratelimit_client_ip

from .models import Aspirant, AspirantRegistration, LeadershipRole
from .nomination_fees import ELECTED_POSITIONS, NOMINATION_FEES, PARTY_LIST_POSITIONS
from .forms import AspirantDraftForm, AspirantRegistrationForm
from .selectors import public_aspirant_role_counts, public_aspirants
from .services import build_aspirants_report_pdf
from core.models import County, Constituency

@ratelimit(key=ratelimit_client_ip, rate='5/h', method='POST', block=True)
@never_cache
@require_http_methods(['GET', 'HEAD', 'POST'])
def aspirant_registration(request, draft_token=None):
    if request.method == 'POST':
        with transaction.atomic():
            response = _application_form(request, draft_token)
    else:
        response = _application_form(request, draft_token)
    response['Referrer-Policy'] = 'no-referrer'
    return response


def _application_form(request, draft_token):
    instance = None
    if draft_token:
        drafts = AspirantRegistration.objects.filter(
            draft_token=draft_token, status='draft',
            created_at__gte=timezone.now() - timedelta(days=7),
        )
        if request.method == 'POST':
            drafts = drafts.select_for_update()
        instance = drafts.first()
        if instance is None:
            messages.error(request, 'Draft application expired or is unavailable.')
            return redirect('aspirants:aspirant_registration')

    form = AspirantRegistrationForm(instance=instance)
    if request.method == 'POST':
        is_draft = 'save_draft' in request.POST
        if is_draft and request.POST.get('website'):
            return HttpResponse(status=400)
        form_class = AspirantDraftForm if is_draft else AspirantRegistrationForm
        bound = form_class(request.POST, request.FILES, instance=instance)
        if bound.is_valid():
            application = bound.save(commit=False)
            application.status = 'draft' if is_draft else 'submitted'
            if not is_draft:
                application.draft_token = None
                application.submitted_at = timezone.now()
            try:
                with transaction.atomic():
                    application.save()
            except IntegrityError:
                if not AspirantRegistration.objects.filter(
                    id_number=application.id_number,
                ).exclude(status='draft').exclude(pk=application.pk).exists():
                    raise
                bound.add_error('id_number', 'This ID number has already been registered.')
            else:
                template = 'aspirant_draft_saved' if is_draft else 'aspirant_registration_success'
                return render(request, f'aspirants/{template}.html', {'aspirant': application})
        form = bound

    return render(request, 'aspirants/aspirant_registration.html', {
        'form': form,
        'is_draft_resume': instance is not None,
        'counties': County.objects.order_by('name'),
        'nomination_fees': NOMINATION_FEES,
        'elected_fee_options': [(label, NOMINATION_FEES[key]) for key, label, _ in ELECTED_POSITIONS],
        'party_list_options': [(key, label, NOMINATION_FEES[key]) for key, label, _ in PARTY_LIST_POSITIONS],
    })


@ratelimit(key=ratelimit_client_ip, rate='10/m', method='POST', block=True)
@never_cache
def aspirant_status(request):
    """View for checking application status.

    The ID number alone is not a secret (it is printed on the card), so a
    second factor from the application — the registered phone number — must
    match before any applicant data is shown.
    """
    aspirant = None
    searched = False

    if request.method == 'POST':
        id_number = request.POST.get('id_number', '').strip()
        phone_number = request.POST.get('phone_number', '').strip()
        searched = True
        if id_number and phone_number:
            aspirant = AspirantRegistration.objects.filter(
                id_number=id_number,
                phone_number=phone_number,
            ).exclude(status='draft').first()

    return render(request, 'aspirants/aspirant_status.html', {
        'aspirant': aspirant,
        'searched': searched
    })


@require_http_methods(["GET"])
@ratelimit(key=ratelimit_client_ip, rate='30/m', block=True)
def check_aspirant_id(request):
    """Avoid ID enumeration; duplicate validation happens on final submit."""
    return HttpResponse('')


ASPIRANT_ROLE_LABELS = {
    'all': 'All Positions',
    'president': 'President',
    'governor': 'Governor',
    'senator': 'Senator',
    'woman_rep': 'Woman Representative',
    'mp': 'Member of Parliament',
    'mca': 'MCA',
}


def aspirant_list(request):
    role = (request.GET.get('role') or 'all').strip()
    query = (request.GET.get('q') or '').strip()
    county_slug = (request.GET.get('county') or '').strip()

    queryset = public_aspirants(role=role, query=query, county_slug=county_slug)
    page = Paginator(queryset, 24).get_page(request.GET.get('page'))
    role_counts = public_aspirant_role_counts(query=query, county_slug=county_slug)
    counties = list(County.objects.only('id', 'name', 'slug').order_by('name'))
    selected_county_name = next((c.name for c in counties if c.slug == county_slug), '')

    return render(request, 'aspirants/aspirant_list.html', {
        'aspirants': page,
        'current_role': role,
        'current_role_label': ASPIRANT_ROLE_LABELS.get(role, role.replace('_', ' ').title()),
        'role_counts': role_counts,
        'counties': counties,
        'selected_county': county_slug,
        'selected_county_name': selected_county_name,
        'search_query': query,
        'total_results': page.paginator.count,
        'has_filters': bool(query or county_slug or role != 'all'),
    })


def aspirant_detail(request, uuid):
    """Generic detail view for any aspirant"""
    aspirant = get_object_or_404(public_aspirants(), uuid=uuid)
    return render(request, 'aspirants/aspirant_detail.html', {'aspirant': aspirant})


def mp_list(request):
    """List of counties for MP selection"""
    # Only show counties that have constituencies populated

    # Annotate with count of active MP aspirants
    counties = County.objects.only('name', 'slug', 'code', 'presence_status').annotate(
        c_count=Count('constituencies', distinct=True),
        aspirant_count=Count('aspirant_profiles', filter=Q(aspirant_profiles__is_active=True, aspirant_profiles__role='mp'), distinct=True)
    ).filter(c_count__gt=0).order_by('name')

    return render(request, 'aspirants/mp_list.html', {'counties': counties})


def mp_county_detail(request, slug):
    """List constituencies in a county"""
    county = get_object_or_404(County, slug=slug)

    # Prefetch active MP candidates
    active_mps = Aspirant.objects.filter(is_active=True, role='mp')
    constituencies = county.constituencies.prefetch_related(
        Prefetch('aspirant_profiles', queryset=active_mps, to_attr='active_mps')
    ).order_by('name')

    return render(request, 'aspirants/mp_county_detail.html', {
        'county': county,
        'constituencies': constituencies
    })


def mp_candidate_detail(request, constituency_slug):
    """Detail view for a Constituency and its MP Candidate."""
    constituency = get_object_or_404(Constituency.objects.select_related('county'), slug=constituency_slug)
    candidate = Aspirant.objects.filter(constituency=constituency, role='mp', is_active=True).first()
    sibling_constituencies = constituency.county.constituencies.exclude(id=constituency.id).order_by('name')

    priorities = []
    for raw_line in (constituency.key_priorities or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ':' in line:
            title, body = line.split(':', 1)
            title, body = title.strip(), body.strip()
        else:
            title, body = '', line

        issue, solution = '', ''
        if 'Issue —' in body and 'Solution —' in body:
            parts = body.split('Solution —', 1)
            issue = parts[0].replace('Issue —', '', 1).strip()
            solution = parts[1].strip()

        priorities.append({
            'title': title,
            'body': body,
            'issue': issue,
            'solution': solution,
        })

    return render(request, 'aspirants/mp_candidate_detail.html', {
        'constituency': constituency,
        'candidate': candidate,
        'priorities': priorities,
        'sibling_constituencies': sibling_constituencies,
    })


@never_cache
@staff_member_required
@permission_required('aspirants.view_aspirantregistration', raise_exception=True)
@require_safe
def download_application_photo(request, uuid):
    from django.http import Http404

    application = get_object_or_404(AspirantRegistration, uuid=uuid)
    if not application.photo:
        raise Http404
    return FileResponse(application.photo, as_attachment=True)


@never_cache
@staff_member_required
@permission_required('aspirants.view_aspirantregistration', raise_exception=True)
def download_saved_report(request, report_id):
    from core.models import PartyReport
    report = get_object_or_404(PartyReport, pk=report_id, report_type='aspirants_list')
    if not report.pdf_file:
        from django.http import Http404
        raise Http404
    return FileResponse(report.pdf_file, as_attachment=True)


@never_cache
@staff_member_required
@permission_required('aspirants.view_aspirantregistration', raise_exception=True)
def download_aspirant_pdf(request, uuid):
    """Trigger async generation of aspirant profile PDF, or serve if ready."""
    aspirant = get_object_or_404(AspirantRegistration, uuid=uuid)

    if aspirant.profile_pdf:
        return FileResponse(aspirant.profile_pdf, as_attachment=True)

    from aspirants.tasks import generate_aspirant_profile_pdf_task
    generate_aspirant_profile_pdf_task.delay(str(aspirant.uuid))

    return render(request, 'aspirants/profile_processing.html', {'aspirant': aspirant})


@never_cache
@staff_member_required
@permission_required('aspirants.view_aspirantregistration', raise_exception=True)
def check_aspirant_profile_status(request, uuid):
    aspirant = get_object_or_404(AspirantRegistration, uuid=uuid)
    if aspirant.profile_pdf:
        response = render(request, 'aspirants/partials/profile_ready.html', {'aspirant': aspirant})
        response['HX-Reswap'] = 'outerHTML'
        return response
    return render(request, 'aspirants/partials/profile_status.html', {'aspirant': aspirant})


@never_cache
@staff_member_required
@permission_required('aspirants.view_aspirantregistration', raise_exception=True)
def download_aspirants_list_pdf(request):
    """Download PDF report of aspirant applications (AspirantRegistration) filtered by position."""
    role = request.GET.get('role', 'all')
    buffer = build_aspirants_report_pdf(role=role)

    filename = f'aspirants_list_{role}_{timezone.now().strftime("%Y%m%d")}.pdf'
    return FileResponse(buffer, as_attachment=True, filename=filename)


@never_cache
@staff_member_required
@permission_required('aspirants.view_aspirantregistration', raise_exception=True)
def check_aspirant_report_status(request, report_id):
    from core.models import PartyReport
    report = get_object_or_404(PartyReport, id=report_id, report_type='aspirants_list')
    if report.pdf_file:
        response = render(request, 'aspirants/partials/report_ready.html', {'report': report})
        response['HX-Reswap'] = 'outerHTML'
        return response
    return render(request, 'aspirants/partials/report_status.html', {'report': report})


def role_detail(request, slug):
    """Detail view for leadership roles"""
    role = get_object_or_404(LeadershipRole, slug=slug)
    other_roles = LeadershipRole.objects.exclude(pk=role.pk).only('slug', 'title').order_by('title', 'pk')
    return render(request, 'aspirants/role_detail.html', {'role': role, 'other_roles': other_roles})
