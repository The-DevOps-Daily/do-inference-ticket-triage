from __future__ import annotations

import asyncio

import httpx
from fastapi import FastAPI

from app.config import Settings
from app.inference import InferenceRateLimitError
from app.main import create_app
from app.models import TicketRequest, TokenUsage, TriageResponse, TriageResult

VALID_TICKET = {
    "subject": "Production API is timing out",
    "description": (
        "Every production request takes more than 30 seconds and checkout is currently blocked."
    ),
    "customer_plan": "business",
}

VALID_RESULT = TriageResponse(
    analysis=TriageResult(
        summary="Production API requests are timing out and blocking customer checkout.",
        category="performance",
        urgency="critical",
        sentiment="frustrated",
        tags=["api", "timeout", "checkout"],
        recommended_action="Escalate to the on-call engineer and review the latest deployment.",
        draft_response=(
            "Thanks for reporting this. We understand checkout is blocked and are escalating "
            "the timeout for immediate investigation."
        ),
    ),
    model="mimo-v2.5-pro",
    latency_ms=321,
    usage=TokenUsage(prompt_tokens=200, completion_tokens=100, total_tokens=300),
)


class FakeInferenceClient:
    async def triage(self, ticket: TicketRequest) -> TriageResponse:
        assert ticket.subject == VALID_TICKET["subject"]
        return VALID_RESULT


class RateLimitedInferenceClient:
    async def triage(self, ticket: TicketRequest) -> TriageResponse:
        raise InferenceRateLimitError("Please retry shortly.")


def test_home_page_and_security_headers() -> None:
    client = build_client()

    response = client.get("/")

    assert response.status_code == 200
    assert "Triage Deck" in response.text
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_health_check_does_not_depend_on_inference_key() -> None:
    client = build_client()

    assert client.get("/health").json() == {"status": "ok"}


def test_public_configuration_does_not_expose_secrets() -> None:
    client = build_client(app_access_token="demo-secret")

    response = client.get("/api/config")

    assert response.status_code == 200
    assert response.json() == {
        "model": "mimo-v2.5-pro",
        "access_token_required": True,
    }
    assert "demo-secret" not in response.text
    assert "inference-key" not in response.text


def test_triage_returns_structured_result() -> None:
    client = build_client()

    response = client.post("/api/triage", json=VALID_TICKET)

    assert response.status_code == 200
    assert response.json()["analysis"]["category"] == "performance"
    assert response.json()["analysis"]["urgency"] == "critical"
    assert response.json()["usage"]["total_tokens"] == 300


def test_triage_requires_configured_demo_access_code() -> None:
    client = build_client(app_access_token="correct-horse")

    denied = client.post("/api/triage", json=VALID_TICKET)
    allowed = client.post(
        "/api/triage",
        json=VALID_TICKET,
        headers={"X-App-Access-Token": "correct-horse"},
    )

    assert denied.status_code == 401
    assert allowed.status_code == 200


def test_invalid_ticket_is_rejected_before_inference() -> None:
    client = build_client()

    response = client.post(
        "/api/triage",
        json={
            "subject": "Hi",
            "description": "Too short",
            "customer_plan": "vip",
        },
    )

    assert response.status_code == 422


def test_rate_limit_is_mapped_to_safe_api_error() -> None:
    client = build_client(inference_client=RateLimitedInferenceClient())

    response = client.post("/api/triage", json=VALID_TICKET)

    assert response.status_code == 429
    assert response.headers["retry-after"] == "30"
    assert response.json()["detail"] == "Please retry shortly."


def build_client(
    *,
    app_access_token: str | None = None,
    inference_client=None,
) -> LocalClient:
    settings = Settings(
        inference_key="inference-key",
        app_access_token=app_access_token,
    )
    app = create_app(
        settings=settings,
        inference_client=inference_client or FakeInferenceClient(),
    )
    return LocalClient(app)


class LocalClient:
    """Small synchronous wrapper around httpx's ASGI transport for unit tests."""

    def __init__(self, app: FastAPI) -> None:
        self._app = app

    def get(self, path: str) -> httpx.Response:
        return asyncio.run(self._request("GET", path))

    def post(
        self,
        path: str,
        *,
        json: dict,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        return asyncio.run(self._request("POST", path, json=json, headers=headers))

    async def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        transport = httpx.ASGITransport(app=self._app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            return await client.request(method, path, **kwargs)
