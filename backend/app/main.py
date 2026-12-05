from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.memory import InMemoryStore
from app.adapters.demo import DemoIdentity, seed_demo
from app.agent.provider import ChatCompletionsProvider, ToolProvider
from app.agent.runner import Coordinator
from app.agent.scripted import ScriptedProvider
from app.api.errors import configure_errors
from app.api.v1.router import router
from app.config import Settings
from app.coordination.identity import IdentityResolver
from app.ports.repositories import RepositoryStore


def create_app(
    settings: Settings | None = None, store: RepositoryStore | None = None,
    identity: IdentityResolver | None = None,
    agent_provider: ToolProvider | None = None,
) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(title="Ripple API", version="0.1.0")
    app.state.store = store if store is not None else InMemoryStore()
    app.state.demo_mode = settings.demo_mode
    app.state.identity = DemoIdentity() if settings.demo_mode else identity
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
