from hashlib import sha256

from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

from aspirants.models import AspirantRegistration
from core.models import PartyReport
from users.models import Member


def digest(storage, name):
    checksum = sha256()
    with storage.open(name, 'rb') as source:
        for chunk in source.chunks():
            checksum.update(chunk)
    return checksum.digest()


class Command(BaseCommand):
    help = 'Copy legacy cards to private storage and verify copies without deleting originals.'

    def add_arguments(self, parser):
        parser.add_argument('--include-reports', action='store_true', help='Include profiles and party reports.')

        parser.add_argument('--include-application-photos', action='store_true')
        parser.add_argument('--audit-only', action='store_true')

    def handle(self, *args, **options):
        fields = [(Member, 'membership_card')]
        if options['include_reports']:
            fields.extend([(AspirantRegistration, 'profile_pdf'), (PartyReport, 'pdf_file')])
        if options['include_application_photos']:
            fields.append((AspirantRegistration, 'photo'))
        copied = pending = public = 0
        for model, field in fields:
            rows = model.objects.only(field).iterator()
            for row in rows:
                document = getattr(row, field)
                if not document:
                    continue
                target, name = document.storage, document.name
                exists = target.exists(name)
                if not default_storage.exists(name):
                    if exists:
                        continue
                    raise CommandError(f'Missing document for {model.__name__} {row.pk}')
                public += 1
                if not exists and options["audit_only"]:
                    pending += 1
                    continue
                if not exists:
                    with default_storage.open(name, 'rb') as source:
                        if target.save(name, source) != name:
                            raise CommandError(f'Unexpected destination for {model.__name__} {row.pk}')
                    copied += 1
                if digest(default_storage, name) != digest(target, name):
                    raise CommandError(f'Content mismatch for {model.__name__} {row.pk}')
        self.stdout.write(f'Copied {copied} documents. Public originals retained.')
        if options['audit_only']:
            self.stdout.write(f'Public source objects: {public}. Private copies needed: {pending}.')
