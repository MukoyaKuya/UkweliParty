from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image

from aspirants.models import AspirantRegistration
from aspirants.tasks import generate_aspirant_profile_pdf_task
from users.models import Member

assert settings.DATABASES["default"]["NAME"] == "ukweli_ci"
member = Member.objects.get(id_number="87654321")
with member.membership_card.open("rb") as source:
    member.membership_card.save("synthetic_legacy_card.pdf", ContentFile(source.read()))
application = AspirantRegistration.objects.create(
    id_number="65378241", surname="Synthetic", other_names="Applicant"
)
image = BytesIO()
Image.new("RGB", (20, 20), "green").save(image, format="PNG")
application.photo.save("synthetic.png", ContentFile(image.getvalue()))
generate_aspirant_profile_pdf_task(str(application.uuid))
