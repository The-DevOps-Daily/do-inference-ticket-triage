from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TicketRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    subject: str = Field(
        min_length=3,
        max_length=140,
        description="Short subject line supplied by the customer.",
    )
    description: str = Field(
        min_length=20,
        max_length=5_000,
        description="Full support request supplied by the customer.",
    )
    customer_plan: Literal["starter", "business", "enterprise"] = Field(
        default="starter",
        description="Customer plan used only to inform the recommended handling path.",
    )


class TriageResult(BaseModel):
    """Structured arguments the model must return through its tool call."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    summary: str = Field(
        min_length=10,
        max_length=400,
        description="A factual one- or two-sentence summary of the reported problem.",
    )
    category: Literal[
        "account_access",
        "billing",
        "bug",
        "feature_request",
        "performance",
        "security",
        "other",
    ] = Field(description="The single best category for routing the ticket.")
    urgency: Literal["low", "medium", "high", "critical"] = Field(
        description="Urgency based on impact and time sensitivity, not customer tone alone."
    )
    sentiment: Literal["calm", "confused", "frustrated", "angry", "positive"] = Field(
        description="The customer's apparent sentiment."
    )
    tags: list[str] = Field(
        min_length=1,
        max_length=5,
        description="One to five short lowercase routing tags.",
    )
    recommended_action: str = Field(
        min_length=10,
        max_length=500,
        description="The next concrete action a support engineer should take.",
    )
    draft_response: str = Field(
        min_length=20,
        max_length=1_500,
        description=(
            "A concise, empathetic customer reply that does not invent account-specific facts."
        ),
    )


class TokenUsage(BaseModel):
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class TriageResponse(BaseModel):
    analysis: TriageResult
    model: str
    latency_ms: int
    usage: TokenUsage | None = None


class PublicConfiguration(BaseModel):
    model: str
    access_token_required: bool
