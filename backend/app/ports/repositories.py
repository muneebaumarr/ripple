from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.inventory.models import ComponentUnit
from app.requests.models import BloodRequest


class RequestRepository(Protocol):
    def get_for_patient(self, request_id: UUID, patient_id: UUID) -> BloodRequest | None: ...
    def get_for_hospital(self, request_id: UUID, hospital_id: UUID) -> BloodRequest | None: ...
    def save(self, request: BloodRequest) -> None: ...


class InventoryRepository(Protocol):
    def get_for_hospital(self, unit_id: UUID, hospital_id: UUID) -> ComponentUnit | None: ...
    def save(self, unit: ComponentUnit) -> None: ...


@dataclass(frozen=True)
class Repositories:
    requests: RequestRepository
    inventory: InventoryRepository


class RepositoryStore(Protocol):
    def transaction(self) -> AbstractContextManager[Repositories]: ...
