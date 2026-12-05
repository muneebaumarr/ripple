from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.agent.models import AgentRun
from app.coordination.gratitude import Gratitude

from app.coordination.models import AuditEvent, CommandReceipt, Donation, DonorProfile, Hospital, Invitation, Plan, Utilization
from app.inventory.models import ComponentUnit
from app.requests.models import BloodRequest


class RecordRepository[T](Protocol):
    def get(self, record_id: UUID) -> T | None: ...
    def find(self, predicate: Callable[[T], bool]) -> tuple[T, ...]: ...
    def save(self, record: T) -> None: ...


class RequestRepository(RecordRepository[BloodRequest], Protocol):
    def get_for_patient(self, request_id: UUID, patient_id: UUID) -> BloodRequest | None: ...
    def get_for_hospital(self, request_id: UUID, hospital_id: UUID) -> BloodRequest | None: ...


class InventoryRepository(RecordRepository[ComponentUnit], Protocol):
    def get_for_hospital(self, unit_id: UUID, hospital_id: UUID) -> ComponentUnit | None: ...


@dataclass(frozen=True)
class Repositories:
    requests: RequestRepository
    inventory: InventoryRepository
    hospitals: RecordRepository[Hospital]
    donors: RecordRepository[DonorProfile]
    plans: RecordRepository[Plan]
    invitations: RecordRepository[Invitation]
    donations: RecordRepository[Donation]
    utilizations: RecordRepository[Utilization]
    audit: RecordRepository[AuditEvent]
    receipts: RecordRepository[CommandReceipt]
    agent_runs: RecordRepository[AgentRun]
    gratitude: RecordRepository[Gratitude]


class RepositoryStore(Protocol):
    def transaction(self) -> AbstractContextManager[Repositories]: ...
