from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction

from users.models import Member
from users.services import build_member_card_pdf
from users.tasks import membership_card_filename


def is_current_card(member):
    return PurePosixPath(member.membership_card.name).name.startswith(
        f"ukweli_party_card_v2_{member.uuid}"
    )


class Command(BaseCommand):
    help = "Inventory legacy cards, or replace them while retaining the original objects."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--member-uuid")
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        queryset = Member.objects.exclude(membership_card__isnull=True).exclude(membership_card="")
        if options["member_uuid"]:
            queryset = queryset.filter(uuid=options["member_uuid"])
        changed = eligible = 0
        for member in queryset.order_by("pk").iterator():
            if is_current_card(member):
                continue
            eligible += 1
            if not options["apply"] or changed >= options["limit"]:
                continue
            pdf = build_member_card_pdf(member)
            with transaction.atomic():
                current = Member.objects.select_for_update().filter(pk=member.pk).first()
                if not current or current.membership_card.name != member.membership_card.name:
                    continue
                current.membership_card.save(
                    membership_card_filename(current), ContentFile(pdf.getvalue()), save=False
                )
                current.save(update_fields=["membership_card"])
            changed += 1
        self.stdout.write(f"Legacy cards found: {eligible}. Reissued: {changed}.")
