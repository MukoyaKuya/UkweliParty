import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.sessions.backends.base import UpdateError
from django.db import DatabaseError, IntegrityError
from django.http import FileResponse, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django_ratelimit.decorators import ratelimit

from core.models import County
from core.utils.request import ratelimit_client_ip

# Local imports
from .forms import CoordinatorApplicationForm, JoinForm
from .models import Member
from .registration import save_registration
from .selectors import card_owner

logger = logging.getLogger(__name__)


@ratelimit(key=ratelimit_client_ip, rate="5/m", method="POST", block=True)
def join(request):
    return _register(request, JoinForm, "users/join.html")


@ratelimit(key=ratelimit_client_ip, rate="5/m", method="POST", block=True)
def join_coordinator(request):
    return _register(request, CoordinatorApplicationForm, "users/join_coordinator.html")


def _register(request, form_class, template):
    form = form_class(request.POST if request.method == "POST" else None)
    if form.is_bound:
        try:
            if form.is_valid():
                try:
                    save_registration(form, request.session)
                except IntegrityError:
                    if not Member.objects.filter(
                        id_number=form.cleaned_data["id_number"]
                    ).exists():
                        raise
                    form.add_error(
                        "id_number", "Comrade with this ID Number already registered!"
                    )
                else:
                    return redirect("join_success")
        except (DatabaseError, UpdateError) as exc:
            logger.warning("Registration unavailable (%s)", type(exc).__name__)
            return HttpResponse(
                "Registration unavailable. Please try again.",
                status=503,
                headers={"Cache-Control": "private, no-store", "Retry-After": "10"},
            )

    for field, errors in form.errors.items():
        for error in errors:
            messages.error(request, f"{field}: {error}")

    return render(
        request,
        template,
        {
            "counties": County.objects.order_by("name"),
            "form": form,
            "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY,
        },
    )


@ratelimit(key=ratelimit_client_ip, rate="30/m", block=True)
def check_id_number(request):
    """
    Check if ID is already registered. Returns same empty response for all cases
    to avoid ID enumeration; duplicate check is performed on form submit.
    """
    return HttpResponse("")


@user_passes_test(lambda u: u.is_superuser)
@require_http_methods(["POST"])
def seed_members_view(request):
    try:
        from .tasks import seed_members_task

        task = seed_members_task.delay(target_count=75000)
        return HttpResponse(f"""
            <h1>Seeding Triggered!</h1>
            <p>Task ID: {task.id}</p>
            <p>The seeding is now running in the background via Celery.</p>
            <p>Check the admin panel or your Celery worker logs for progress.</p>
            <a href="/">Back to HQ</a>
        """)
    except Exception:
        logger.exception("Member seeding failed to start")
        return HttpResponse("Error triggering seeding.", status=500)


@never_cache
def join_success(request):
    member_id = request.session.get("new_member_id")
    member = None
    if member_id:
        try:
            member = Member.objects.get(id=member_id)
        except Member.DoesNotExist:
            pass
    return render(request, "users/success.html", {"member": member})


@never_cache
def download_card(request, uuid):
    """Trigger async generation of membership card, or serve if ready."""
    member = card_owner(request, uuid)

    if member.membership_card:
        try:
            return FileResponse(member.membership_card, as_attachment=True)
        except FileNotFoundError:
            logger.warning("Membership card object missing")
            return HttpResponse(
                "Card temporarily unavailable. Contact support.", status=503
            )

    # Trigger the task
    from users.tasks import generate_member_card_task

    try:
        generate_member_card_task.delay(str(member.uuid))
    except Exception as exc:
        logger.warning("Could not start card generation (%s)", type(exc).__name__)
        return HttpResponse(
            "Could not start the card download. Please retry.",
            status=503,
            headers={"Retry-After": "10"},
        )

    return render(request, "users/card_processing.html", {"member": member})


@never_cache
def check_card_status(request, uuid):
    member = card_owner(request, uuid)
    if member.membership_card:
        response = render(request, "users/partials/card_ready.html", {"member": member})
        response["HX-Reswap"] = "outerHTML"
        return response
    return render(request, "users/partials/card_status.html", {"member": member})
