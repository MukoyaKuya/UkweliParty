"""
Public page views: home, about, manifesto, gallery, blog, resources, events, etc.
County, legal, and tribe views are in separate modules.
"""
from io import BytesIO
from threading import Lock

import pypdfium2 as pdfium
import secrets
import string

from django.core.cache import caches
from django.core.files.storage import FileSystemStorage
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import render, get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST, require_safe
from django_ratelimit.decorators import ratelimit
from csp.constants import SELF
from csp.decorators import csp_replace
from core.utils.request import ratelimit_client_ip

from ..models import Event, GatePass, ManifestoEvidence, Resource

# Preserve imports used by callers of core.views.pages.
from .content_views import (
    about as about,
    events as events,
    gallery as gallery,
    leader_detail as leader_detail,
    manifesto as manifesto,
    manifesto_detail as manifesto_detail,
    manifesto_list as manifesto_list,
)
from .home_views import home as home


@require_POST
@ratelimit(key=ratelimit_client_ip, rate='5/m', method='POST', block=True)
def download_gate_pass(request, uuid):
    """Issue a gate pass for an event and start PDF generation.

    POST-only: this view writes a GatePass row and bumps event stats, so a
    plain GET (link prefetch, crawler, browser prerender) must not trigger it.
    """
    event = get_object_or_404(Event, uuid=uuid)

    code = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(10))
    gate_pass = GatePass.objects.create(event=event, code=code)
    
    # Trigger the task
    from core.tasks import generate_gate_pass_task
    generate_gate_pass_task.delay(gate_pass.id)
    
    return render(request, 'core/gate_pass_processing.html', {
        'event': event,
        'gate_pass': gate_pass
    })

@never_cache
@require_safe
def check_gate_pass_status(request, gate_pass_uuid):
    gate_pass = get_object_or_404(GatePass, uuid=gate_pass_uuid)
    if gate_pass.pdf_file:
        response = render(request, 'core/partials/gate_pass_ready.html', {'gate_pass': gate_pass})
        response['HX-Reswap'] = 'outerHTML'
        return response
    return render(request, 'core/partials/gate_pass_status.html', {
        'gate_pass': gate_pass,
        'status': 'processing'
    })




def resources(request):
    public = Resource.objects.filter(is_public=True)
    key = request.GET.get('folder')
    if key:
        title = dict(Resource.CATEGORY_CHOICES).get(key)
        if title is None:
            raise Http404('Folder not found.')
        context = {
            'folder_title': title,
            'folder_key': key,
            'docs': public.filter(category=key),
        }
    else:
        counts = dict(public.order_by().values('category').annotate(total=Count('pk')).values_list('category', 'total'))
        context = {'folders': [
            {'key': key, 'title': title, 'count': counts.get(key, 0)}
            for key, title in Resource.CATEGORY_CHOICES
            if key == 'other' or counts.get(key)
        ]}
    return render(request, 'core/resources.html', context)


# PDFium requires serialized access within each worker process.
_pdf_lock = Lock()


def _resource_page(document, number):
    with document, _pdf_lock:
        try:
            with pdfium.PdfDocument(document) as pdf:
                count = len(pdf)
                if not 1 <= number <= count:
                    raise Http404('Page not found.')
                page = pdf[number - 1]
                scale = 1500 / max(page.get_size())
                bitmap = page.render(scale=scale)
                image = bitmap.to_pil().convert('RGB')
        except (pdfium.PdfiumError, OSError, ValueError, ZeroDivisionError) as error:
            raise Http404('Preview unavailable.') from error

    buffer = BytesIO()
    image.save(buffer, 'JPEG', quality=83)
    return buffer.getvalue(), count


def _page_response(data):
    content, count = data
    response = HttpResponse(content, content_type='image/jpeg')
    response['X-Page-Count'] = str(count)
    response['Cache-Control'] = 'private, max-age=300'
    return response


@require_safe
@xframe_options_sameorigin
@csp_replace({'frame-ancestors': [SELF]})
def resource_preview(request, pk):
    """Serve public PDFs inline for the same-origin resources viewer only."""
    resource = get_object_or_404(Resource, pk=pk, is_public=True)
    if resource.get_file_type() != 'PDF':
        raise Http404('Document preview is only available for PDF files.')

    page = request.GET.get('page')
    if page is not None:
        try:
            number = int(page)
            if not 1 <= number <= 999999:
                raise ValueError
        except ValueError as error:
            raise Http404('Invalid page.') from error

        # Check public access above, even on a cache hit.
        version = resource.uploaded_at.timestamp()
        if isinstance(resource.file.storage, FileSystemStorage):
            try:
                version = resource.file.storage.get_modified_time(resource.file.name).timestamp()
            except OSError as error:
                raise Http404('Document file is unavailable.') from error
        key = f'pdf:{pk}:{version}:{hash(resource.file.name)}:{number}'
        cache = caches['pdf_pages']
        cached = cache.get(key)
        if cached is not None:
            return _page_response(cached)

    try:
        document = resource.file.open('rb')
    except (OSError, ValueError):
        raise Http404('Document file is unavailable.')

    if page is not None:
        rendered = _resource_page(document, number)
        cache.set(key, rendered)
        return _page_response(rendered)

    response = FileResponse(
        document,
        as_attachment=request.GET.get("download") == "1",
        filename=resource.file.name.rsplit('/', 1)[-1],
        content_type='application/pdf',
    )
    response['X-Content-Type-Options'] = 'nosniff'
    return response


def cannabis_country_detail(request, country_slug):
    evidence = get_object_or_404(ManifestoEvidence, item__slug='marijuana', slug=country_slug)
    other_countries = ManifestoEvidence.objects.filter(item__slug='marijuana').exclude(slug=country_slug)[:6]
    return render(request, 'core/cannabis_country_detail.html', {
        'evidence': evidence,
        'other_countries': other_countries
    })
