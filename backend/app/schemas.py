"""FROZEN API contract (Commit 0). Changing a field here requires agreement from A, B and D."""
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ErrorResponse(_Strict):
    error: str
    code: Literal["VALIDATION_ERROR", "NOT_FOUND", "LLM_TIMEOUT", "RATE_LIMITED", "INTERNAL_ERROR"]


class HealthResponse(_Strict):
    status: str
    version: str
    db_ready: bool
    docs_indexed: int
    chunks_indexed: int
    groq_key_loaded: bool
    jina_key_loaded: bool


# ---------- GET /api/overview ----------
class DatasetSeries(_Strict):
    label: str
    data: list[float]


class OverviewResponse(_Strict):
    title: str
    question_answered: str
    unit: str
    period: str
    chart_type: str
    labels: list[str]
    datasets: list[DatasetSeries]
    ticket_breakdown: dict[str, list[str]]


# ---------- GET /api/flagged ----------
class FlaggedTicketItem(_Strict):
    ticket_id: str
    vendor: str
    severity: str
    category: str
    created_at: str
    risk_score: int
    triggered_rules: list[str]
    excerpt_redacted: str
    injection_flag: bool


class FlaggedResponse(_Strict):
    label_disclaimer: str = "Flagged for Review"
    total: int
    items: list[FlaggedTicketItem]


# ---------- POST /api/ask ----------
class CitationItem(_Strict):
    id: str
    source: str
    section_or_page: str
    quote: str
    score: float


class RunTrace(_Strict):
    latency_ms: int
    model: str
    guardrail_status: str
    pii_redacted: bool
    tools_used: list[str]


class AskRequest(_Strict):
    question: str
    session_id: str = "default"


class AskResponse(_Strict):
    answer: str
    grounded: bool
    refusal_reason: Optional[str]
    citations: list[CitationItem]
    trace: RunTrace


# ---------- /api/escalations/* ----------
class EscalationDraftRequest(_Strict):
    vendor: str
    ticket_ids: list[str]
    notes: Optional[str] = None


class EscalationDraft(_Strict):
    draft_id: str
    vendor: str
    severity: str
    ticket_ids: list[str]
    cited_clause: str
    summary: str
    pii_redacted: bool
    status: str = "pending_approval"
    trace: RunTrace


class EscalationConfirmRequest(_Strict):
    draft_id: str
    decision: Literal["approve", "reject"]


class EscalationConfirmResponse(_Strict):
    draft_id: str
    status: Literal["approved", "rejected"]
    saved: bool
    saved_at: Optional[str] = None


class SavedEscalationItem(_Strict):
    draft_id: str
    vendor: str
    severity: str
    ticket_ids: list[str]
    cited_clause: str
    summary: str
    status: Literal["approved", "rejected"]
    saved_at: str


class EscalationListResponse(_Strict):
    total: int
    items: list[SavedEscalationItem]
