import uuid

import pytest
from django.contrib.auth import get_user_model

from apps.results.models import PracticeGame

pytestmark = pytest.mark.django_db


def test_admins_can_list_and_delete_practice_rounds(client):
    admin = get_user_model().objects.create_superuser("boss", password="x")
    client.force_login(admin)
    practice = PracticeGame.objects.create(game="word", player_id=uuid.uuid4())

    listing = client.get("/admin/results/practicegame/")
    deleted = client.post(f"/admin/results/practicegame/{practice.pk}/delete/", {"post": "yes"})

    assert listing.status_code == 200
    assert deleted.status_code == 302
    assert not PracticeGame.objects.exists()
