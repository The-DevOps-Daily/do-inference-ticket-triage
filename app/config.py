from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime configuration loaded from environment variables."""

    inference_key: str | None
    inference_model: str = "mimo-v2.5-pro"
    inference_base_url: str = "https://inference.do-ai.run/v1"
    inference_timeout_seconds: float = 45.0
    app_access_token: str | None = None

    @classmethod
    def from_environment(cls) -> Settings:
        timeout_value = os.getenv("INFERENCE_TIMEOUT_SECONDS", "45")
        try:
            timeout = float(timeout_value)
        except ValueError as exc:
            raise ValueError("INFERENCE_TIMEOUT_SECONDS must be a number") from exc

        if timeout <= 0:
            raise ValueError("INFERENCE_TIMEOUT_SECONDS must be greater than zero")

        return cls(
            inference_key=_optional_env("DIGITALOCEAN_INFERENCE_KEY"),
            inference_model=os.getenv(
                "DIGITALOCEAN_INFERENCE_MODEL",
                "mimo-v2.5-pro",
            ),
            inference_base_url=os.getenv(
                "DIGITALOCEAN_INFERENCE_BASE_URL",
                "https://inference.do-ai.run/v1",
            ).rstrip("/"),
            inference_timeout_seconds=timeout,
            app_access_token=_optional_env("APP_ACCESS_TOKEN"),
        )


def _optional_env(name: str) -> str | None:
    value = os.getenv(name, "").strip()
    return value or None


@lru_cache
def get_settings() -> Settings:
    return Settings.from_environment()
