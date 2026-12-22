"""Membership card visibility shared by downloads and polling."""

from uuid import UUID

from django.http import HttpRequest
from django.shortcuts import get_object_or_404

from core.editorial_access import is_editorial

from .models import Member


def card_owner(request: HttpRequest, uuid: UUID) -> Member:
    members = Member.objects.only("uuid", "membership_card", "full_name", "surname")
    if not request.user.has_perm("users.view_member") or is_editorial(request.user):
        members = members.filter(pk=request.session.get("new_member_id"))
    return get_object_or_404(members, uuid=uuid)
