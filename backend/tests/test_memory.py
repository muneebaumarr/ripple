from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.adapters.memory import InMemoryStore
from app.inventory.models import ComponentUnit
from app.requests.models import BloodComponent, BloodRequest


def make_records():
    now = datetime.now(UTC)
    hospital_id = uuid4()
    request = BloodRequest(
        uuid4(), uuid4(), hospital_id, BloodComponent.RED_CELLS, "O+", now, now
    )
    unit = ComponentUnit(uuid4(), hospital_id, "DEMO001", BloodComponent.RED_CELLS, "O+")
    return request, unit


def test_commit_is_visible_only_in_scope_and_in_the_same_store():
    store = InMemoryStore()
    request, unit = make_records()
    with store.transaction() as repos:
        repos.requests.save(request)
        repos.inventory.save(unit)

    with store.transaction() as repos:
        assert repos.requests.get_for_patient(request.id, request.patient_id) == request
        assert repos.requests.get_for_hospital(request.id, request.hospital_id) == request
        assert repos.requests.get_for_patient(request.id, uuid4()) is None
        assert repos.requests.get_for_hospital(request.id, uuid4()) is None
        assert repos.inventory.get_for_hospital(unit.id, unit.hospital_id) == unit
        assert repos.inventory.get_for_hospital(unit.id, uuid4()) is None

    with InMemoryStore().transaction() as repos:
        assert repos.requests.get_for_patient(request.id, request.patient_id) is None


def test_failed_transaction_rolls_back_both_repositories():
    store = InMemoryStore()
    request, unit = make_records()
    with pytest.raises(RuntimeError), store.transaction() as repos:
        repos.requests.save(request)
        repos.inventory.save(unit)
        raise RuntimeError("rollback")

    with store.transaction() as repos:
        assert repos.requests.get_for_patient(request.id, request.patient_id) is None
        assert repos.inventory.get_for_hospital(unit.id, unit.hospital_id) is None
