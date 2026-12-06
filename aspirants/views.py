from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.cache import cache
from django.db.models import Sum, Count, Q, Prefetch, Case, When, Value, IntegerField
from django.http import FileResponse, HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_http_methods
from django_ratelimit.decorators import ratelimit
from core.utils.request import ratelimit_client_ip

from .models import Aspirant, AspirantRegistration, LeadershipRole
from .forms import AspirantRegistrationForm
from .services import build_aspirant_profile_pdf, build_aspirants_report_pdf
from core.models import County, Constituency

DRAFT_TEXT_FIELDS = {
    'id_number', 'surname', 'other_names', 'phone_number',
    'email', 'position', 'constituency', 'ward', 'membership_status',
}
DRAFT_BOOL_FIELDS = {'is_incumbent', 'agreed_to_terms'}
ALLOWED_PHOTO_TYPES = {'image/jpeg', 'image/png', 'image/jpg'}
MAX_PHOTO_SIZE = 2 * 1024 * 1024


@ratelimit(key=ratelimit_client_ip, rate='5/h', method='POST', block=True)
def aspirant_registration(request, draft_token=None):
    """View for aspirant registration with rate limiting and draft support"""

    # Check if resuming a draft
    instance = None
    if draft_token:
        instance = AspirantRegistration.objects.filter(draft_token=draft_token, status='draft').first()
        if not instance:
            messages.error(request, "Draft application not found or already submitted.")
            return redirect('aspirants:aspirant_registration')

    if request.method == 'POST':
        form = AspirantRegistrationForm(request.POST, request.FILES, instance=instance)

        # Check which button was clicked
        is_draft = 'save_draft' in request.POST

        if is_draft:
            # Honeypot check even on draft saves
            if request.POST.get('website'):
                return HttpResponse(status=400)

            # Save as draft using a strict allowlist of editable fields
            aspirant_reg = instance or AspirantRegistration()

            for field_name in DRAFT_TEXT_FIELDS:
                if field_name in request.POST:
                    setattr(aspirant_reg, field_name, request.POST.get(field_name, '').strip())

            for field_name in DRAFT_BOOL_FIELDS:
                if field_name in request.POST:
                    raw = request.POST.get(field_name, '').strip().lower()
                    setattr(aspirant_reg, field_name, raw in {'true', '1', 'on', 'yes'})

            if 'date_of_birth' in request.POST:
                raw_dob = request.POST.get('date_of_birth', '').strip()
                parsed_dob = parse_date(raw_dob) if raw_dob else None
                if parsed_dob or not raw_dob:
                    aspirant_reg.date_of_birth = parsed_dob

            if 'county' in request.POST:
                county_val = request.POST.get('county', '').strip()
                if county_val:
                    try:
                        aspirant_reg.county = County.objects.get(id=county_val)
                    except (County.DoesNotExist, ValueError):
                        aspirant_reg.county = None
                else:
                    aspirant_reg.county = None

            # Only allow validated 'photo' uploads on draft save
            photo = request.FILES.get('photo')
            if photo:
                content_type = getattr(photo, 'content_type', '')
                if photo.size > MAX_PHOTO_SIZE:
                    messages.error(request, "Photo must be less than 2MB.")
                    counties = County.objects.all().order_by('name')
                    return render(request, 'aspirants/aspirant_registration.html', {
                        'form': form,
                        'is_draft_resume': instance is not None,
                        'counties': counties,
                    })
                if content_type and content_type not in ALLOWED_PHOTO_TYPES:
                    messages.error(request, "Only JPG and PNG images are allowed.")
                    counties = County.objects.all().order_by('name')
                    return render(request, 'aspirants/aspirant_registration.html', {
                        'form': form,
                        'is_draft_resume': instance is not None,
                        'counties': counties,
                    })
                aspirant_reg.photo = photo

            aspirant_reg.status = 'draft'
            aspirant_reg.save()
            messages.success(request, "Draft saved! Use the link below to continue later.")
            return render(request, 'aspirants/aspirant_draft_saved.html', {'aspirant': aspirant_reg})
        else:
            if form.is_valid():
                aspirant_reg = form.save(commit=False)
                aspirant_reg.status = 'submitted'
                aspirant_reg.save()
                messages.success(request, "Registration successful!")
                return render(request, 'aspirants/aspirant_registration_success.html', {'aspirant': aspirant_reg})
    else:
        form = AspirantRegistrationForm(instance=instance)

    counties = County.objects.all().order_by('name')
    return render(request, 'aspirants/aspirant_registration.html', {
        'form': form,
        'is_draft_resume': instance is not None,
        'counties': counties
    })


@ratelimit(key=ratelimit_client_ip, rate='10/m', method='POST', block=True)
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


def aspirant_list(request):
    """List all aspirants with filtering"""
    import logging
    logger = logging.getLogger(__name__)

    try:
        role = request.GET.get('role', 'all')
        aspirants = Aspirant.objects.filter(is_active=True).select_related('county', 'constituency')

        if role != 'all':
            aspirants = aspirants.filter(role=role)
        else:
            # Define priority for roles
            role_priority = Case(
                When(role='president', then=Value(1)),
                When(role='governor', then=Value(2)),
                When(role='senator', then=Value(3)),
                When(role='woman_rep', then=Value(4)),
                When(role='mp', then=Value(5)),
                When(role='mca', then=Value(6)),
                default=Value(7),
                output_field=IntegerField(),
            )
            aspirants = aspirants.order_by(role_priority, 'name')

        return render(request, 'aspirants/aspirant_list.html', {
            'aspirants': aspirants,
            'current_role': role
        })
    except Exception as e:
        logger.error(f"Error in aspirant_list view: {str(e)}", exc_info=True)
        # Return empty queryset to prevent 500 error
        aspirants = Aspirant.objects.none()

        return render(request, 'aspirants/aspirant_list.html', {
            'aspirants': aspirants,
            'current_role': role
        })


def aspirant_detail(request, uuid):
    """Generic detail view for any aspirant"""
    aspirant = get_object_or_404(Aspirant, uuid=uuid)
    return render(request, 'aspirants/aspirant_detail.html', {'aspirant': aspirant})


def mp_list(request):
    """List of counties for MP selection"""
    # Only show counties that have constituencies populated

    # Annotate with count of active MP aspirants
    counties = County.objects.annotate(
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


@staff_member_required
def download_aspirant_pdf(request, uuid):
    """Trigger async generation of aspirant profile PDF, or serve if ready."""
    aspirant = get_object_or_404(AspirantRegistration, uuid=uuid)

    if aspirant.profile_pdf:
        return FileResponse(aspirant.profile_pdf, as_attachment=True)

    from aspirants.tasks import generate_aspirant_profile_pdf_task
    generate_aspirant_profile_pdf_task.delay(str(aspirant.uuid))

    return render(request, 'aspirants/profile_processing.html', {'aspirant': aspirant})


@staff_member_required
def check_aspirant_profile_status(request, uuid):
    aspirant = get_object_or_404(AspirantRegistration, uuid=uuid)
    if aspirant.profile_pdf:
        return render(request, 'aspirants/partials/profile_ready.html', {'aspirant': aspirant})
    return render(request, 'aspirants/partials/profile_status.html', {'aspirant': aspirant})


@staff_member_required
def download_aspirants_list_pdf(request):
    """Download PDF report of aspirant applications (AspirantRegistration) filtered by position."""
    role = request.GET.get('role', 'all')
    buffer = build_aspirants_report_pdf(role=role)

    filename = f'aspirants_list_{role}_{timezone.now().strftime("%Y%m%d")}.pdf'
    return FileResponse(buffer, as_attachment=True, filename=filename)


@staff_member_required
def check_aspirant_report_status(request, report_id):
    from core.models import PartyReport
    report = get_object_or_404(PartyReport, id=report_id)
    if report.pdf_file:
        return render(request, 'aspirants/partials/report_ready.html', {'report': report})
    return render(request, 'aspirants/partials/report_status.html', {'report': report})


def role_detail(request, slug):
    """Detail view for leadership roles"""
    role = get_object_or_404(LeadershipRole, slug=slug)
    return render(request, 'aspirants/role_detail.html', {'role': role})
