import threading
import uuid

import pytest
from django.db import connection

from apps.results import services
from apps.results.models import PracticeGame


@pytest.mark.django_db(transaction=True)
def test_two_requests_at_once_open_a_single_practice():
    player = uuid.uuid4()
    both_inside = threading.Barrier(2, timeout=0.5)
    answers = iter(["munte", "carte"])
    opened = []

    def make_content(previous):
        try:
            both_inside.wait()
        except threading.BrokenBarrierError:
            pass
        return {"answer": next(answers)}

    def open_it():
        try:
            opened.append(services.open_practice(player, "word", make_content))
        finally:
            connection.close()

    threads = [threading.Thread(target=open_it) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert PracticeGame.objects.filter(player_id=player).count() == 1
    assert opened[0] == opened[1]
