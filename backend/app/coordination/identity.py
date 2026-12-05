from typing import Protocol

from app.coordination.models import Actor


class IdentityResolver(Protocol):
    def resolve(self, token: str) -> Actor | None: ...
