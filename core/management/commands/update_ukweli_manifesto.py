from django.core.management.base import BaseCommand

from core.content.manifesto_briefs import BRIEFS
from core.services.manifesto_briefs import update_briefs


class Command(BaseCommand):
    help = "Load the researched Ukweli policy briefs without deleting manifesto items."

    def add_arguments(self, parser):
        parser.add_argument("--slug", action="append", choices=sorted(BRIEFS))

    def handle(self, *args, **options):
        slugs = options["slug"] or list(BRIEFS)
        updated = update_briefs(slugs)
        self.stdout.write(self.style.SUCCESS(f"Updated {len(updated)} policy briefs."))
        missing = sorted(set(slugs) - set(updated))
        if missing:
            self.stdout.write(self.style.WARNING(f"Skipped missing items: {', '.join(missing)}"))
