from collections.abc import Callable
from hashlib import sha256
from ipaddress import ip_address
from json import loads
from typing import Annotated
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import Depends, Header, Query, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.coordination.models import Actor, CommandReceipt
from app.coordination.service import Workflow, WorkflowError

bearer = HTTPBearer(auto_error=False)
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}


def actor(request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> Actor:
    resolver = request.app.state.identity
    if request.app.state.demo_mode:
        try:
            loopback_peer = request.client is not None and ip_address(request.client.host).is_loopback
        except ValueError:
            loopback_peer = False
        if not loopback_peer or request.url.hostname not in LOOPBACK_HOSTS:
            raise WorkflowError(403, "demo_loopback_only", "The fictional demo is only available on localhost.")
    resolved = resolver.resolve(credentials.credentials) if credentials and resolver else None
    if resolved is None:
        raise WorkflowError(401, "unauthorized", "Sign in to access this view.")
    return resolved


CurrentActor = Annotated[Actor, Depends(actor)]
Key = Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=120, pattern=r"^[!-~]+$")]
Limit = Annotated[int, Query(ge=1, le=50)]


def query(request: Request, who: Actor, operation: Callable[[Workflow], object]):
    with request.app.state.store.transaction() as repositories:
        return operation(Workflow(repositories, who))


def command(request: Request, who: Actor, key: str, payload: BaseModel | None,
            operation: Callable[[Workflow], BaseModel], status: int = 200) -> JSONResponse:
    scope = f"{who.id}:{who.role}:{who.hospital_id}:{who.qualified}"
    receipt_id = uuid5(NAMESPACE_URL, f"ripple-command:{scope}:{request.method}:{request.url.path}:{key}")
    digest = sha256((payload.model_dump_json() if payload is not None else "").encode()).hexdigest()
    with request.app.state.store.transaction() as repositories:
        receipt = repositories.receipts.get(receipt_id)
        if receipt is not None:
            if receipt.digest != digest:
                raise WorkflowError(409, "idempotency_conflict", "This action key was already used with different information.")
            return JSONResponse(content=loads(receipt.response_json), status_code=receipt.status)
        model = operation(Workflow(repositories, who))
        repositories.receipts.save(CommandReceipt(receipt_id, digest, status, model.model_dump_json()))
        return JSONResponse(content=model.model_dump(mode="json"), status_code=status)


def page[T: BaseModel](items: list[T], cursor: UUID | None, limit: int) -> dict:
    ordered = sorted(items, key=lambda item: item.id)
    remaining = [item for item in ordered if cursor is None or item.id > cursor]
    return {"items": remaining[:limit], "next_cursor": remaining[limit - 1].id if len(remaining) > limit else None}
