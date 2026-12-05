from collections.abc import Callable, Iterator
from contextlib import contextmanager
from threading import Lock
from typing import Protocol
from uuid import UUID

from app.agent.models import AgentRun
from app.coordination.gratitude import Gratitude

from app.coordination.models import AuditEvent, CommandReceipt, Donation, DonorProfile, Hospital, Invitation, Plan, Utilization
from app.inventory.models import ComponentUnit
from app.ports.repositories import Repositories
from app.requests.models import BloodRequest


class Record(Protocol):
    @property
    def id(self) -> UUID: ...


class InMemoryRepository[T: Record]:
    def __init__(self, records: dict[UUID, T] | None = None) -> None:
        self._records = {} if records is None else records.copy()

    def get(self, record_id: UUID) -> T | None:
        return self._records.get(record_id)

    def find(self, predicate: Callable[[T], bool]) -> tuple[T, ...]:
        return tuple(record for record in self._records.values() if predicate(record))

    def save(self, record: T) -> None:
        self._records[record.id] = record

    def fork(self):
        return type(self)(self._records)


class InMemoryRequestRepository(InMemoryRepository[BloodRequest]):
    def get_for_patient(self, request_id: UUID, patient_id: UUID) -> BloodRequest | None:
        request = self.get(request_id)
        return request if request and request.patient_id == patient_id else None

    def get_for_hospital(self, request_id: UUID, hospital_id: UUID) -> BloodRequest | None:
        request = self.get(request_id)
        return request if request and request.hospital_id == hospital_id else None


class InMemoryInventoryRepository(InMemoryRepository[ComponentUnit]):
    def get_for_hospital(self, unit_id: UUID, hospital_id: UUID) -> ComponentUnit | None:
        unit = self.get(unit_id)
        return unit if unit and unit.hospital_id == hospital_id else None


class InMemoryStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._repositories = {
            "requests": InMemoryRequestRepository(),
            "inventory": InMemoryInventoryRepository(),
            "hospitals": InMemoryRepository[Hospital](),
            "donors": InMemoryRepository[DonorProfile](),
            "plans": InMemoryRepository[Plan](),
            "invitations": InMemoryRepository[Invitation](),
            "donations": InMemoryRepository[Donation](),
            "utilizations": InMemoryRepository[Utilization](),
            "audit": InMemoryRepository[AuditEvent](),
            "receipts": InMemoryRepository[CommandReceipt](),
            "agent_runs": InMemoryRepository[AgentRun](),
            "gratitude": InMemoryRepository[Gratitude](),
        }

    @contextmanager
    def transaction(self) -> Iterator[Repositories]:
        """Serialize writers and commit a detached snapshot only on success."""
        with self._lock:
            working = {name: repository.fork() for name, repository in self._repositories.items()}
            yield Repositories(**working)
            self._repositories = {name: repository.fork() for name, repository in working.items()}
