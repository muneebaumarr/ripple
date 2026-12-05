from collections.abc import Callable, Iterator
from contextlib import contextmanager
from uuid import UUID

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
from pydantic import TypeAdapter

from app.agent.models import AgentRun
from app.coordination.gratitude import Gratitude
from app.coordination.models import Actor, AuditEvent, CommandReceipt, Donation, DonorProfile, Hospital, Invitation, Plan, Role, Utilization
from app.coordination.service import WorkflowError
from app.inventory.models import ComponentUnit
from app.ports.repositories import Repositories
from app.requests.models import BloodRequest


class PostgresRepository[T]:
    def __init__(self, connection: psycopg.Connection, table: str, model: type[T]):
        self.connection = connection
        self.table = sql.Identifier("ripple", table)
        self.codec = TypeAdapter(model)

    def get(self, record_id: UUID) -> T | None:
        return self._get(record_id)

    def _get(self, record_id: UUID, column: str | None = None, owner: UUID | None = None) -> T | None:
        statement = sql.SQL("select payload from {} where id = %s").format(self.table)
        parameters = (record_id,)
        if column is not None:
            statement += sql.SQL(" and {} = %s").format(sql.Identifier(column))
            parameters = (record_id, owner)
        row = self.connection.execute(statement, parameters).fetchone()
        return self.codec.validate_python(row[0]) if row else None

    def find(self, predicate: Callable[[T], bool]) -> tuple[T, ...]:
        rows = self.connection.execute(sql.SQL("select payload from {}").format(self.table))
        return tuple(record for row in rows if predicate(record := self.codec.validate_python(row[0])))

    def save(self, record: T) -> None:
        payload = self.codec.dump_python(record, mode="json")
        self.connection.execute(
            sql.SQL("insert into {} (id, payload) values (%s, %s) "
                    "on conflict (id) do update set payload = excluded.payload").format(self.table),
            (payload["id"], Jsonb(payload)),
        )

    def get_for_hospital(self, record_id: UUID, hospital_id: UUID) -> T | None:
        return self._get(record_id, "hospital_id", hospital_id)

    def get_for_patient(self, record_id: UUID, patient_id: UUID) -> T | None:
        return self._get(record_id, "patient_id", patient_id)


MODELS = {
    "requests": BloodRequest, "inventory": ComponentUnit, "hospitals": Hospital,
    "donors": DonorProfile, "plans": Plan, "invitations": Invitation,
    "donations": Donation, "utilizations": Utilization, "audit": AuditEvent,
    "receipts": CommandReceipt, "agent_runs": AgentRun, "gratitude": Gratitude,
}


class PostgresStore:
    def __init__(self, database_url: str, *, production: bool = False):
        if production:
            try:
                parameters = psycopg.conninfo.conninfo_to_dict(database_url)
            except psycopg.Error:
                raise ValueError("Production requires a valid PostgreSQL URI.") from None
            if parameters.get("sslmode") not in {"require", "verify-ca", "verify-full"}:
                raise ValueError("Production PostgreSQL connections require TLS.")
        self._database_url = database_url
        self._production = production

    @contextmanager
    def _connection(self):
        try:
            with psycopg.connect(self._database_url, connect_timeout=5, prepare_threshold=None) as connection:
                connection.execute("set local statement_timeout = '10s'")
                if self._production:
                    trusted = connection.execute(
                        "select not rolsuper and not rolbypassrls "
                        "and pg_has_role(current_user, 'ripple_runtime', 'USAGE') "
                        "and not pg_has_role(current_user, nspowner, 'MEMBER') "
                        "from pg_roles cross join pg_namespace where rolname = current_user and nspname = 'ripple'"
                    ).fetchone()
                    if not trusted or not trusted[0]:
                        raise WorkflowError(503, "persistence_unavailable", "A restricted runtime database role is required.")
                yield connection
        except psycopg.Error:
            raise WorkflowError(503, "persistence_unavailable", "Persistent storage is unavailable.") from None

    @contextmanager
    def transaction(self) -> Iterator[Repositories]:
        # The existing workflow expects serialized read, validate and write operations.
        with self._connection() as connection:
            connection.execute("select pg_advisory_xact_lock(1380536400, 1)")
            yield Repositories(**{
                name: PostgresRepository(connection, name, model) for name, model in MODELS.items()
            })

    def check_ready(self) -> None:
        with self._connection() as connection:
            connection.execute("select id from ripple.actor_profiles limit 0")
            connection.execute("select actor_id from ripple.hospital_staff limit 0")
            for table in MODELS:
                connection.execute(sql.SQL("select id from {} limit 0").format(sql.Identifier("ripple", table)))

    def get_actor(self, user_id: UUID) -> Actor | None:
        with self._connection() as connection:
            row = connection.execute(
                "select p.role, s.hospital_id, s.qualified from ripple.actor_profiles p "
                "left join ripple.hospital_staff s on s.actor_id = p.id where p.id = %s", (user_id,),
            ).fetchone()
        if row is None:
            return None
        role, hospital_id, qualified = row
        if role == Role.STAFF and hospital_id is None:
            return None
        return Actor(user_id, Role(role), hospital_id if role == Role.STAFF else None, bool(qualified) and role == Role.STAFF)
