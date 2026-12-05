from pathlib import Path

from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RIPPLE_",
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
    )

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
