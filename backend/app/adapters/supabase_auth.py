from uuid import UUID

import httpx

from app.coordination.identity import ActorLookup
from app.coordination.models import Actor
from app.coordination.service import WorkflowError


class SupabaseIdentity:
    """Verify the session through Auth, then resolve roles through a trusted lookup."""

    def __init__(self, url: str, publishable_key: str, actors: ActorLookup,
                 transport: httpx.BaseTransport | None = None) -> None:
        self._endpoint = url.rstrip("/") + "/auth/v1/user"
        self._key = publishable_key
        self._actors = actors
        self._transport = transport

    def resolve(self, token: str) -> Actor | None:
        if not token or len(token) > 8192 or not token.isascii() or any(char.isspace() for char in token):
            return None

        try:
            with httpx.Client(timeout=5, follow_redirects=False, transport=self._transport) as client:
                response = client.get(self._endpoint, headers={
                    "apikey": self._key,
                    "Authorization": f"Bearer {token}",
                })
            if response.status_code in {401, 403}:
                return None
            response.raise_for_status()
            user_id = UUID(response.json()["id"])
        except (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError):
            raise WorkflowError(503, "auth_unavailable", "Identity verification is unavailable.") from None

        actor = self._actors.get_actor(user_id)
        return actor if actor is not None and actor.id == user_id else None
