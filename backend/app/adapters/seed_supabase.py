"""Provision fictional demonstration accounts in a dedicated Supabase project."""

import os
from uuid import UUID

import httpx
import psycopg

from app.adapters.demo import CEDAR, MEADOW, demo_id
from app.adapters.postgres import PostgresRepository
from app.config import Settings
from app.coordination.models import DonorProfile, Hospital
from app.inventory.models import ComponentUnit
from app.requests.models import BloodComponent

ACCOUNTS = (
    ("AMINA", "amina@ripple-demo.example.com", "donor"),
    ("BILAL", "bilal@ripple-demo.example.com", "donor"),
    ("PATIENT", "patient@ripple-demo.example.com", "patient"),
    ("HOSPITAL", "hospital@ripple-demo.example.com", "hospital"),
)


def provision(client: httpx.Client, connection: psycopg.Connection, email: str, password: str, role: str) -> UUID:
    existing = connection.execute(
        "select id, raw_app_meta_data->>'ripple_demo' from auth.users where lower(email) = %s", (email,),
    ).fetchone()
    if existing and existing[1] != "true":
        raise RuntimeError("A demo account email is already in use.")
    body = {"password": password, "email_confirm": True}
    if existing:
        response = client.put(f"/auth/v1/admin/users/{existing[0]}", json=body)
    else:
        response = client.post("/auth/v1/admin/users", json={
            **body, "email": email, "user_metadata": {"role": role},
            "app_metadata": {"ripple_demo": True},
        })
    if response.is_error:
        raise RuntimeError(f"Supabase rejected demonstration account provisioning (HTTP {response.status_code}).")
    return UUID(response.json()["id"])


def main() -> None:
    settings = Settings()
    admin_dsn = os.environ.get("RIPPLE_SEED_DATABASE_URL")
    auth_secret = os.environ.get("RIPPLE_SUPABASE_SECRET_KEY", "")
    passwords = {label: os.environ.get(f"RIPPLE_DEMO_{label}_PASSWORD", "") for label, _, _ in ACCOUNTS}
    if not (settings.fictional_records and settings.supabase_url and admin_dsn and auth_secret.startswith("sb_secret_")):
        raise SystemExit("Configure the dedicated fictional Supabase project and seed credentials.")
    if len(set(passwords.values())) != len(ACCOUNTS) or any(len(value) < 16 for value in passwords.values()):
        raise SystemExit("Configure a unique password of at least 16 characters for each demo account.")
    try:
        with psycopg.connect(admin_dsn, connect_timeout=5) as connection, httpx.Client(
            base_url=str(settings.supabase_url), headers={"apikey": auth_secret}, timeout=15,
        ) as client:
            # Check project pairing before touching account records.
            expected_project = settings.supabase_url.host.split(".", 1)[0]
            dsn = psycopg.conninfo.conninfo_to_dict(admin_dsn)
            if dsn.get("user") != f"postgres.{expected_project}" or dsn.get("port") != "5432":
                raise RuntimeError("Use the owner Session pooler URI for this Supabase project.")
            identities = {}
            for label, email, role in ACCOUNTS:
                identities[label] = provision(client, connection, email, passwords[label], role)
            connection.execute("select pg_advisory_xact_lock(1380536400, 1)")
            hospitals = PostgresRepository(connection, "hospitals", Hospital)
            donors = PostgresRepository(connection, "donors", DonorProfile)
            inventory = PostgresRepository(connection, "inventory", ComponentUnit)
            for hospital in (CEDAR, MEADOW):
                if hospitals.get(hospital.id) is None:
                    hospitals.save(hospital)
            for label, email, role in ACCOUNTS:
                actor_id = identities[label]
                connection.execute("update ripple.actor_profiles set role = %s where id = %s", (role, actor_id))
                if role == "donor" and donors.get(actor_id) is None:
                    donors.save(DonorProfile(actor_id, label.title(), email, "O+" if label == "AMINA" else "O-",
                                             "Islamabad", True, True, True))
                if role == "hospital":
                    connection.execute(
                        "insert into ripple.hospital_staff (actor_id, hospital_id, qualified) values (%s, %s, true) "
                        "on conflict (actor_id) do nothing", (actor_id, CEDAR.id),
                    )
            for label, component, group in (
                ("STOCK001", BloodComponent.RED_CELLS, "O+"),
                ("STOCK002", BloodComponent.RED_CELLS, "O+"),
                ("STOCK003", BloodComponent.PLASMA, "AB+"),
            ):
                unit_id = demo_id(label)
                if inventory.get(unit_id) is None:
                    inventory.save(ComponentUnit(unit_id, CEDAR.id, label, component, group))
    except (httpx.HTTPError, psycopg.Error, ValueError, KeyError):
        raise SystemExit("Demonstration provisioning failed. Check the project credentials and migration status.") from None
    except RuntimeError as error:
        raise SystemExit(str(error)) from None
    print("Fictional accounts and starter inventory are ready.")


if __name__ == "__main__":
    main()
