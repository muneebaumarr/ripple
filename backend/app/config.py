from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RIPPLE_",
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
    )

    environment: Literal["production", "development"] = "production"
    demo_mode: bool = False
    agent_provider: Literal["disabled", "openai_compatible", "scripted"] = "disabled"
    agent_base_url: AnyHttpUrl = AnyHttpUrl("https://api.openai.com/v1")
    agent_model: str = ""
    agent_api_key: SecretStr | None = None
    agent_timeout_seconds: float = Field(default=30, ge=1, le=120)
    agent_turn_limit: int = Field(default=10, ge=1, le=20)
    agent_run_limit: int = Field(default=60, ge=1, le=100)
    cors_origins: tuple[AnyHttpUrl, ...] = (
        AnyHttpUrl("http://127.0.0.1:5173"),
        AnyHttpUrl("http://localhost:5173"),
    )

    @field_validator("cors_origins")
    @classmethod
    def validate_origins(cls, origins: tuple[AnyHttpUrl, ...]) -> tuple[AnyHttpUrl, ...]:
        for origin in origins:
            if origin.path not in (None, "/") or any(
                (origin.username, origin.password, origin.query, origin.fragment)
            ):
                raise ValueError("CORS entries must be origins without paths or credentials")
        return origins

    @model_validator(mode="after")
    def isolate_demo(self):
        if self.demo_mode and (self.environment != "development" or any(
            origin.host not in {"localhost", "127.0.0.1", "[::1]"} for origin in self.cors_origins
        )):
            raise ValueError("Demo identity requires development mode and local CORS origins.")
        if self.agent_provider == "scripted" and not self.demo_mode:
            raise ValueError("The scripted coordinator is only available in local demo mode.")
        url = self.agent_base_url
        if any((url.username, url.password, url.query, url.fragment)) or (
            url.scheme != "https" and url.host not in {"localhost", "127.0.0.1", "[::1]"}
        ):
            raise ValueError("The model base URL must use HTTPS or loopback HTTP and contain no credentials.")
        return self
