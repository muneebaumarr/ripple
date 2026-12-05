from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock
from uuid import UUID

from app.inventory.models import ComponentUnit
from app.ports.repositories import Repositories
from app.requests.models import BloodRequest


class InMemoryRequestRepository:
    def __init__(self, records: dict[UUID, BloodRequest]) -> None:
        self._records = records

    def get_for_patient(self, request_id: UUID, patient_id: UUID) -> BloodRequest | None:
        request = self._records.get(request_id)
        return request if request and request.patient_id == patient_id else None

    def get_for_hospital(self, request_id: UUID, hospital_id: UUID) -> BloodRequest | None:
        request = self._records.get(request_id)
        return request if request and request.hospital_id == hospital_id else None

    def save(self, request: BloodRequest) -> None:
        self._records[request.id] = request


class InMemoryInventoryRepository:
    def __init__(self, records: dict[UUID, ComponentUnit]) -> None:
        self._records = records

    def get_for_hospital(self, unit_id: UUID, hospital_id: UUID) -> ComponentUnit | None:
        unit = self._records.get(unit_id)
        return unit if unit and unit.hospital_id == hospital_id else None

    def save(self, unit: ComponentUnit) -> None:
        self._records[unit.id] = unit


class InMemoryStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._requests: dict[UUID, BloodRequest] = {}
        self._units: dict[UUID, ComponentUnit] = {}

    @contextmanager
    def transaction(self) -> Iterator[Repositories]:
        """Use one synchronous transaction at a time and publish only successful writes."""
        with self._lock:
            requests = self._requests.copy()
            units = self._units.copy()
            yield Repositories(
                requests=InMemoryRequestRepository(requests),
                inventory=InMemoryInventoryRepository(units),
            )
            self._requests = requests.copy()
            self._units = units.copy()
