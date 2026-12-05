from typing import Protocol
from uuid import UUID

from app.coordination.models import Actor


class IdentityResolver(Protocol):
    def resolve(self, token: str) -> Actor | None: ...


class ActorLookup(Protocol):
    """Trusted application profiles and staff memberships keyed by verified Auth ID."""

    def get_actor(self, user_id: UUID) -> Actor | None: ...
