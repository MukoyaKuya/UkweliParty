"""Persist validated registrations and invalidate affected statistics after commit."""

from django.contrib.sessions.backends.base import SessionBase
from django.core.cache import cache
from django.db import transaction

from .forms import CoordinatorApplicationForm, JoinForm
from .models import Member


def _invalidate_membership_totals() -> None:
    cache.delete_many(["counties:page_stats:v2", "dashboard:stats:v1"])


def save_registration(
    form: JoinForm | CoordinatorApplicationForm, session: SessionBase
) -> Member:
    previous_owner = session.get("new_member_id")
    try:
        with transaction.atomic():
            member = form.save()
            session["new_member_id"] = member.pk
            session.save()
            transaction.on_commit(_invalidate_membership_totals, robust=True)
    except Exception:
        if previous_owner is None:
            session.pop("new_member_id", None)
        else:
            session["new_member_id"] = previous_owner
        raise
    return member
