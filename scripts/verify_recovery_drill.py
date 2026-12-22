from django.conf import settings
from django.test import Client
from django.urls import reverse

from users.models import Member

assert settings.DATABASES["default"]["NAME"] == "restored"
member = Member.objects.get(id_number="87654321")
with member.membership_card.open("rb") as card:
    assert card.read(4) == b"%PDF"
url = reverse("download_card", args=[member.uuid])
assert Client().get(url).status_code == 404
owner = Client()
session = owner.session
session["new_member_id"] = member.pk
session.save()
response = owner.get(url)
assert response.status_code == 200
assert b"".join(response.streaming_content).startswith(b"%PDF")
print("Restored database and private card. Owner download and anonymous denial passed.")
from aspirants.models import AspirantRegistration

application = AspirantRegistration.objects.get(id_number="65378241")
with application.photo.open("rb") as photo:
    assert photo.read(8) == b"\x89PNG\r\n\x1a\n"
with application.profile_pdf.open("rb") as profile:
    assert profile.read(4) == b"%PDF"
assert "ukweli_party_card_v2_" in member.membership_card.name
print("Restored applicant photo, profile PDF and reissued card.")
