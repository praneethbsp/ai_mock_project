"""Dummy AI layer (Commit 0). Member A replaces this with real RAG + Groq; signatures are frozen."""
import re
import uuid
from pathlib import Path
from typing import Optional

from ..schemas import AskResponse, CitationItem, EscalationDraft, RunTrace

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# shortcut: matches common US/intl formats only, A's real redactor should widen this
_PHONE = re.compile(r"\+?\d{1,3}?[\s.-]?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")

STUB_MODEL = "stub-v0"


def init_ai_index(policies_dir: str, tickets_path: str) -> dict:
    docs = sorted(Path(policies_dir).glob("*.md")) if Path(policies_dir).is_dir() else []
    return {"docs_indexed": len(docs), "chunks_indexed": len(docs) * 5, "tickets_path": tickets_path}


def redact_pii(text: str) -> tuple[str, bool]:
    redacted = _PHONE.sub("[REDACTED_PHONE]", _EMAIL.sub("[REDACTED_EMAIL]", text))
    return redacted, redacted != text


async def answer_policy_question(question: str, session_id: str) -> AskResponse:
    _, pii = redact_pii(question)
    return AskResponse(
        answer="Per CloudPulse SLA v2 Sec 2.1, P1 incidents require a 15-minute response and 4-hour resolution. [STUB]",
        grounded=True,
        refusal_reason=None,
        citations=[
            CitationItem(
                id="c1",
                source="CloudPulse_SLA_v2.md",
                section_or_page="Sec 2.1",
                quote="P1 (Critical): initial response within 15 minutes; resolution within 4 hours.",
                score=0.91,
            )
        ],
        trace=RunTrace(latency_ms=42, model=STUB_MODEL, guardrail_status="passed", pii_redacted=pii, tools_used=["stub_retriever"]),
    )


async def generate_escalation_draft(vendor: str, tickets: list[dict], notes: Optional[str] = None) -> EscalationDraft:
    ids = [str(t.get("ticket_id", "")) for t in tickets]
    sev = min((str(t.get("severity", "P3")) for t in tickets), default="P3")  # "P1" < "P2" < "P3"
    _, pii = redact_pii(" ".join(str(t.get("description", "")) for t in tickets) + (notes or ""))
    return EscalationDraft(
        draft_id=f"draft-{uuid.uuid4().hex[:8]}",
        vendor=vendor,
        severity=sev,
        ticket_ids=ids,
        cited_clause=f"{vendor} SLA Sec 2.1 (resolution targets) [STUB]",
        summary=f"{len(ids)} ticket(s) for {vendor} exceeded contractual resolution targets. Requesting RCA and service credits. [STUB]",
        pii_redacted=pii,
        trace=RunTrace(latency_ms=37, model=STUB_MODEL, guardrail_status="passed", pii_redacted=pii, tools_used=["stub_drafter"]),
    )


if __name__ == "__main__":
    t, flag = redact_pii("Call +1 415-555-0142 or mail jane.doe@example.com")
    assert flag and "555" not in t and "@" not in t, t
    assert redact_pii("no pii here") == ("no pii here", False)
    print("stub self-check ok")
