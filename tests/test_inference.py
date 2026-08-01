from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from app.config import Settings
from app.inference import (
    DigitalOceanInferenceClient,
    InferenceAuthenticationError,
    InferenceResponseError,
)
from app.models import TicketRequest

TICKET = TicketRequest(
    subject="Checkout is unavailable",
    description="All checkout requests have failed with HTTP 503 for the last twenty minutes.",
    customer_plan="enterprise",
)

TOOL_ARGUMENTS = {
    "summary": "Checkout requests are failing with HTTP 503 for all customers.",
    "category": "bug",
    "urgency": "critical",
    "sentiment": "frustrated",
    "tags": ["checkout", "http-503", "outage"],
    "recommended_action": "Page the on-call engineer and inspect the checkout service.",
    "draft_response": (
        "Thank you for reporting this. We understand checkout is unavailable and are "
        "escalating the issue for immediate investigation."
    ),
}


def test_client_calls_digitalocean_with_structured_tool() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://inference.do-ai.run/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer model-access-key"

        payload = json.loads(request.content)
        assert payload["model"] == "mimo-v2.5-pro"
        assert payload["tool_choice"] == "auto"
        assert payload["tools"][0]["function"]["parameters"]["additionalProperties"] is False
        assert "Checkout is unavailable" in payload["messages"][1]["content"]

        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-example",
                "model": "mimo-v2.5-pro",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_example",
                                    "type": "function",
                                    "function": {
                                        "name": "submit_ticket_triage",
                                        "arguments": json.dumps(TOOL_ARGUMENTS),
                                    },
                                }
                            ],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "usage": {
                    "prompt_tokens": 210,
                    "completion_tokens": 98,
                    "total_tokens": 308,
                },
            },
        )

    client = build_client(handler)

    result = asyncio.run(client.triage(TICKET))

    assert result.analysis.category == "bug"
    assert result.analysis.urgency == "critical"
    assert result.usage is not None
    assert result.usage.total_tokens == 308


def test_client_rejects_invalid_model_arguments() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        invalid_arguments = {**TOOL_ARGUMENTS, "urgency": "whenever"}
        return tool_response(invalid_arguments)

    client = build_client(handler)

    with pytest.raises(InferenceResponseError, match="invalid triage response"):
        asyncio.run(client.triage(TICKET))


def test_client_maps_authentication_error_without_leaking_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"message": "internal provider detail"})

    client = build_client(handler)

    with pytest.raises(InferenceAuthenticationError, match="rejected"):
        asyncio.run(client.triage(TICKET))


def test_client_maps_forbidden_model_access_without_leaking_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"message": "internal provider detail"})

    client = build_client(handler)

    with pytest.raises(InferenceResponseError, match="account tier"):
        asyncio.run(client.triage(TICKET))


def build_client(handler) -> DigitalOceanInferenceClient:
    settings = Settings(inference_key="model-access-key")
    return DigitalOceanInferenceClient(
        settings,
        transport=httpx.MockTransport(handler),
    )


def tool_response(arguments: dict) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "model": "mimo-v2.5-pro",
            "choices": [
                {
                    "message": {
                        "tool_calls": [
                            {
                                "function": {
                                    "name": "submit_ticket_triage",
                                    "arguments": json.dumps(arguments),
                                }
                            }
                        ]
                    }
                }
            ],
        },
    )
