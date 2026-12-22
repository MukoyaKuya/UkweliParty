"""Staff review transitions and approval notifications."""

import logging

from django.conf import settings
from django.core.mail import get_connection, send_mail
from django.db import transaction
from django.utils import timezone

from core.cache_utils import invalidate_aspirant_cache

from .models import AspirantRegistration

logger = logging.getLogger(__name__)

REVIEWABLE_STATES = {
    "under_review": {"submitted"},
    "approved": {"submitted", "under_review"},
    "rejected": {"submitted", "under_review"},
}


def review_application(pk, status):
    """Return the changed application, or None if the transition is unavailable."""
    with transaction.atomic():
        application = (
            AspirantRegistration.objects.select_for_update().filter(pk=pk).first()
        )
        if application is None or application.status not in REVIEWABLE_STATES[status]:
            return None
        application.status = status
        application.save(update_fields=["status", "updated_at"])
        transaction.on_commit(invalidate_aspirant_cache, robust=True)
    return application


def send_approval_email(pk):
    """Send once per approved application and return the delivery outcome."""
    with transaction.atomic():
        application = (
            AspirantRegistration.objects.select_for_update().filter(pk=pk).first()
        )
        if (
            application is None
            or application.status != "approved"
            or application.approval_email_sent_at
        ):
            return "skipped"
        if not application.email:
            return "missing_email"
        if settings.EMAIL_BACKEND in {
            "django.core.mail.backends.console.EmailBackend",
            "django.core.mail.backends.dummy.EmailBackend",
            "django.core.mail.backends.filebased.EmailBackend",
        }:
            return "not_configured"
        try:
            sent = send_mail(
                subject="Your Ukweli Party aspirant application has been approved",
                message=(
                    f"Hello {application.other_names.strip() or application.surname},\n\n"
                    "Your Ukweli Party aspirant registration has been approved. "
                    "Please contact the party office if you have questions about the next steps.\n\n"
                    "Ukweli Party"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[application.email],
                connection=get_connection(timeout=10),
            )
        except Exception as error:
            logger.warning(
                "Approval email failed for application %s (%s)",
                pk,
                type(error).__name__,
            )
            return "failed"
        if not sent:
            return "failed"
        application.approval_email_sent_at = timezone.now()
        application.save(update_fields=["approval_email_sent_at"])
        return "sent"
