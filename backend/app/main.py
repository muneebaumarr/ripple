from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.memory import InMemoryStore
from app.adapters.postgres import PostgresStore
from app.adapters.demo import DemoIdentity, seed_demo
from app.adapters.supabase_auth import SupabaseIdentity
from app.agent.provider import ChatCompletionsProvider, ToolProvider
from app.agent.runner import Coordinator
from app.agent.scripted import ScriptedProvider
from app.api.errors import configure_errors
from app.api.v1.router import router
from app.config import Settings
from app.coordination.identity import ActorLookup, IdentityResolver
from app.coordination.service import WorkflowError
from app.ports.repositories import RepositoryStore


class UnconfiguredStore:
    def transaction(self):
        raise WorkflowError(503, "persistence_unavailable", "Persistent storage is unavailable.")


def create_app(
    settings: Settings | None = None, store: RepositoryStore | None = None,
    identity: IdentityResolver | None = None,
    agent_provider: ToolProvider | None = None,
    actor_lookup: ActorLookup | None = None,
) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(title="Ripple API", version="0.1.0")
    if settings.environment == "production" and isinstance(store, InMemoryStore):
        raise ValueError("Production requires a persistent repository.")
    if settings.environment == "production" and isinstance(identity, DemoIdentity):
        raise ValueError("Production requires a non-demo identity resolver.")
    if store is None and settings.database_url:
        settings_store = PostgresStore(settings.database_url.get_secret_value(), production=settings.environment == "production")
        store = settings_store
        actor_lookup = actor_lookup or settings_store
    app.state.store = store if store is not None else (
        InMemoryStore() if settings.environment == "development" and not settings.supabase_url else UnconfiguredStore()
    )
    app.state.demo_mode = settings.demo_mode
    app.state.fictional_records = settings.demo_mode or settings.fictional_records
    if identity is None and settings.supabase_url and settings.supabase_publishable_key and actor_lookup:
        identity = SupabaseIdentity(str(settings.supabase_url), settings.supabase_publishable_key.get_secret_value(), actor_lookup)
    app.state.identity = DemoIdentity() if settings.demo_mode else identity
    app.state.deployment_configured = (settings.environment == "development" and not settings.supabase_url) or (
        store is not None and app.state.identity is not None
        and bool(settings.cors_origins) and (settings.environment == "development" or all(
            origin.scheme == "https" and origin.host not in
            {"localhost", "127.0.0.1", "[::1]"} for origin in settings.cors_origins))
    )
    if settings.demo_mode:
        seed_demo(app.state.store)
    if agent_provider is None:
        if settings.agent_provider == "scripted":
            agent_provider = ScriptedProvider()
        elif settings.agent_provider == "openai_compatible" and settings.agent_api_key and settings.agent_model.strip():
            key = settings.agent_api_key.get_secret_value()
            if key.strip():
                agent_provider = ChatCompletionsProvider(str(settings.agent_base_url), key, settings.agent_model.strip())
    app.state.coordinator = Coordinator(app.state.store, agent_provider, turn_limit=settings.agent_turn_limit,
        run_limit=settings.agent_run_limit, timeout=settings.agent_timeout_seconds)

    configure_errors(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin).rstrip("/") for origin in settings.cors_origins],
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
        expose_headers=["X-Correlation-ID"],
    )
    app.include_router(router)
    return app


app = create_app()
