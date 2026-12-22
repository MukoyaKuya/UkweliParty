from django.conf import settings
from django.core.files.storage import FileSystemStorage


def private_document_storage():
    """Keep generated documents outside publicly served media."""
    if settings.PRIVATE_MEDIA_BUCKET_NAME:
        from storages.backends.gcloud import GoogleCloudStorage

        return GoogleCloudStorage(
            bucket_name=settings.PRIVATE_MEDIA_BUCKET_NAME,
            querystring_auth=True,
            default_acl=None,
        )
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT, base_url=None)
