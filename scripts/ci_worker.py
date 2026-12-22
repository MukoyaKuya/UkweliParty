# Run through manage.py shell on the disposable CI database only.
from unittest.mock import patch

from celery.contrib.testing.worker import start_worker
from django.conf import settings
from django.test import Client, override_settings
from django.urls import reverse
from config.cache import cache_settings

from config.celery import app
from users.models import Member
from users.services import build_member_card_pdf
from users.tasks import generate_member_card_task

if settings.DATABASES['default']['NAME'] != 'ukweli_ci' or app.conf.task_always_eager:
    raise RuntimeError('Expected disposable CI database and asynchronous worker')

assert Client().get('/ready/', secure=True).status_code == 200
member = Member.objects.create(full_name='CI Member', id_number='87654321', phone_number='0700000000')
render_attempts = 0


def transient_renderer(member):
    global render_attempts
    render_attempts += 1
    if render_attempts == 1:
        raise OSError("Synthetic transient renderer failure")
    return build_member_card_pdf(member)


with patch("users.services.build_member_card_pdf", side_effect=transient_renderer), start_worker(app, pool='solo', perform_ping_check=False, shutdown_timeout=30):
    for attempt in range(2):
        generate_member_card_task.delay(str(member.uuid)).get(timeout=30)
        member.refresh_from_db()
        with member.membership_card.open('rb') as card:
            assert card.read(4) == b'%PDF'
        if attempt == 0:
            first_name = member.membership_card.name
        assert member.membership_card.name == first_name

assert render_attempts == 2, "Expected one retry and no rendering on duplicate delivery"

# Use a closed loopback port to exercise the real Redis client without
# interrupting the worker's broker or any shared Redis process.
owner = Client()
session = owner.session
session["new_member_id"] = member.pk
session.save()
url = reverse("download_card", args=[member.uuid])
with override_settings(CACHES=cache_settings("redis://127.0.0.1:1/0", debug=False, testing=False)):
    assert owner.get("/ready/", secure=True).status_code == 503
    assert owner.get("/ping/", secure=True).status_code == 200
    response = owner.get(url, secure=True)
    assert response.status_code == 200 and "no-store" in response["Cache-Control"]
    assert b"".join(response.streaming_content).startswith(b"%PDF")
    assert Client().get(url, secure=True).status_code == 404
    count = Member.objects.count()
    for route in ("join", "join_coordinator"):
        assert Client().post(reverse(route), secure=True).status_code == 503
    assert Member.objects.count() == count
assert owner.get("/ready/", secure=True).status_code == 200
