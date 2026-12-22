"""Persist a rendered document once, with database changes committed together."""

from django.core.files.base import ContentFile
from django.db import transaction


def save_document_once(record, field_name, filename, pdf, *, after_save=None):
    """Return whether this call attached the document."""
    with transaction.atomic():
        current = type(record).objects.select_for_update().filter(pk=record.pk).first()
        if current is None or getattr(current, field_name):
            return False
        field = getattr(current, field_name)
        field.save(filename, ContentFile(pdf.getvalue()), save=False)
        current.save(update_fields=[field_name])
        if after_save is not None:
            after_save(current)
    return True
