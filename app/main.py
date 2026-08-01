from __future__ import annotations

import logging
import secrets
from pathlib import Path
from typing import Protocol

from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, get_settings
from app.inference import (
    DigitalOceanInferenceClient,
    InferenceAuthenticationError,
    InferenceConfigurationError,
    InferenceRateLimitError,
    InferenceResponseError,
)
from app.models import PublicConfiguration, TicketRequest, TriageResponse

logger = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).parent / "static"


class TriageService(Protocol):
    async def triage(self, ticket: TicketRequest) -> TriageResponse: ...


def create_app(
    *,
    settings: Settings | None = None,
    inference_client: TriageService | None = None,
) -> FastAPI:
    runtime_settings = settings or get_settings()
    client = inference_client or DigitalOceanInferenceClient(runtime_settings)

    application = FastAPI(
        title="DigitalOcean Inference Ticket Triage",
        version="0.1.0",
        docs_url="/api/docs",
        redoc_url=None,
    )
    application.state.settings = runtime_settings
    application.state.inference_client = client
    application.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @application.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data:; "
            "style-src 'self'; "
            "script-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none';"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @application.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @application.get("/health", tags=["operations"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/api/config", response_model=PublicConfiguration, tags=["configuration"])
    async def public_configuration() -> PublicConfiguration:
        return PublicConfiguration(
            model=runtime_settings.inference_model,
            access_token_required=bool(runtime_settings.app_access_token),
        )

    @application.post("/api/triage", response_model=TriageResponse, tags=["inference"])
    async def triage_ticket(
        ticket: TicketRequest,
        x_app_access_token: str | None = Header(default=None),
    ) -> TriageResponse:
        _require_app_access(runtime_settings, x_app_access_token)

        try:
            return await application.state.inference_client.triage(ticket)
        except InferenceConfigurationError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc
        except InferenceAuthenticationError as exc:
            logger.warning("DigitalOcean Inference authentication failed")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=str(exc),
            ) from exc
        except InferenceRateLimitError as exc:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=str(exc),
                headers={"Retry-After": "30"},
            ) from exc
        except InferenceResponseError as exc:
            logger.warning("DigitalOcean Inference request failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=str(exc),
            ) from exc

    return application


def _require_app_access(settings: Settings, supplied_token: str | None) -> None:
    if not settings.app_access_token:
        return
    if not supplied_token or not secrets.compare_digest(
        supplied_token,
        settings.app_access_token,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid demo access code is required.",
        )


app = create_app()
