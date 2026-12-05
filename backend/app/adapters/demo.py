from uuid import NAMESPACE_URL, uuid5

from app.coordination.models import Actor, DonorProfile, Hospital, Role
from app.inventory.models import ComponentUnit
from app.ports.repositories import RepositoryStore
from app.requests.models import BloodComponent


def demo_id(name: str):
    return uuid5(NAMESPACE_URL, f"ripple.local/{name}")


CEDAR = Hospital(demo_id("cedar"), "Cedar Community Hospital", "Islamabad")
MEADOW = Hospital(demo_id("meadow"), "Meadow Blood Centre", "Rawalpindi")
AMINA = demo_id("amina")
BILAL = demo_id("bilal")
DEMO_ACTORS = {
    "patient": Actor(demo_id("patient"), Role.PATIENT),
    "other-patient": Actor(demo_id("other-patient"), Role.PATIENT),
    "hospital": Actor(demo_id("staff"), Role.STAFF, CEDAR.id, qualified=True),
    "other-hospital": Actor(demo_id("other-staff"), Role.STAFF, MEADOW.id, qualified=True),
    "unqualified": Actor(demo_id("unqualified"), Role.STAFF, CEDAR.id),
    "amina": Actor(AMINA, Role.DONOR),
    "bilal": Actor(BILAL, Role.DONOR),
    "audit": Actor(demo_id("audit"), Role.ADMIN),
}


class DemoIdentity:
    def resolve(self, token: str) -> Actor | None:
        prefix = "ripple-demo:"
        return DEMO_ACTORS.get(token.removeprefix(prefix)) if token.startswith(prefix) else None


def seed_demo(store: RepositoryStore) -> None:
    with store.transaction() as repos:
        for hospital in (CEDAR, MEADOW):
            repos.hospitals.save(hospital)
        for donor in (
            DonorProfile(AMINA, "Amina", "amina@example.test", "O+", "Islamabad", True, True, True),
            DonorProfile(BILAL, "Bilal", "bilal@example.test", "O-", "Islamabad", True, True, True),
        ):
            repos.donors.save(donor)
        for label, component, group in (
            ("STOCK001", BloodComponent.RED_CELLS, "O+"),
            ("STOCK002", BloodComponent.RED_CELLS, "O+"),
            ("STOCK003", BloodComponent.PLASMA, "AB+"),
        ):
            repos.inventory.save(ComponentUnit(demo_id(label), CEDAR.id, label, component, group))
