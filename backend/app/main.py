"""FastAPI entrypoint. Member B owns the /api/* routes; Member A owns backend/app/ai/."""
import asyncio
import logging
import os
import threading
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import db
from .ai import answer_policy_question, generate_escalation_draft, init_ai_index
from .schemas import (
    AskRequest,
    AskResponse,
    DatasetSeries,
    ErrorResponse,
    EscalationConfirmRequest,
    EscalationConfirmResponse,
    EscalationDraft,
    EscalationDraftRequest,
    EscalationListResponse,
    FlaggedResponse,
    FlaggedTicketItem,
    HealthResponse,
    OverviewResponse,
    SavedEscalationItem,
)

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = ROOT / "static"
DATA_DIR = ROOT / "data"


def _resolve_db_path() -> str:
    raw = (os.getenv("DATABASE_PATH") or "").strip()  # empty value in .env -> default
    p = Path(raw) if raw else DATA_DIR / "app.db"
    return str(p if p.is_absolute() else ROOT / p)  # relative paths are relative to the project root


DATABASE_PATH = _resolve_db_path()
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S") or 30)
MAX_QUESTION_CHARS = 1000
MAX_PENDING_DRAFTS = 200
EXCERPT_CHARS = 160
VERSION = "0.2.0"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("app")
state: dict = {"docs_indexed": 0, "chunks_indexed": 0, "tickets_loaded": 0}

# Drafts waiting for a human decision. In memory ONLY: nothing touches SQLite until "approve".
# Trade-off: a container restart drops pending drafts (documented in REPORT.md).
_pending: "OrderedDict[str, dict]" = OrderedDict()
_pending_lock = threading.Lock()


@asynccontextmanager
async def lifespan(app: FastAPI):
    state.update(init_ai_index(str(DATA_DIR / "policies"), str(DATA_DIR / "tickets.csv")))
    db.init_db(DATABASE_PATH)
    state["tickets_loaded"] = db.load_tickets(DATA_DIR / "tickets.csv")
    log.info("startup db=%s tickets_loaded=%d docs_indexed=%s", DATABASE_PATH, state["tickets_loaded"], state["docs_indexed"])
    yield


app = FastAPI(title="Vendor SLA & Security Incident Copilot", version=VERSION, lifespan=lifespan)


# ---------- Unified errors: every failure is an ErrorResponse ----------
_STATUS_CODES = {404: "NOT_FOUND", 405: "VALIDATION_ERROR", 422: "VALIDATION_ERROR", 429: "RATE_LIMITED", 504: "LLM_TIMEOUT"}


def _err(status: int, message: str, code: str) -> JSONResponse:
    return JSONResponse(status_code=status, content=ErrorResponse(error=message, code=code).model_dump())


@app.exception_handler(RequestValidationError)
async def _validation_error(_: Request, exc: RequestValidationError):
    return _err(422, "Invalid request", "VALIDATION_ERROR")


@app.exception_handler(StarletteHTTPException)
async def _http_error(_: Request, exc: StarletteHTTPException):
    code = _STATUS_CODES.get(exc.status_code, "INTERNAL_ERROR")
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return _err(exc.status_code, message, code)


@app.exception_handler(Exception)
async def _unhandled(_: Request, exc: Exception):
    log.error("unhandled_error type=%s", type(exc).__name__)  # no message: may contain PII
    return _err(500, "Internal server error", "INTERNAL_ERROR")


async def _call_ai(coro):
    """Run an AI-layer call with a timeout and map provider failures to contract error codes."""
    try:
        return await asyncio.wait_for(coro, timeout=LLM_TIMEOUT_S)
    except (asyncio.TimeoutError, TimeoutError):
        raise HTTPException(504, "The language model timed out. Please retry.")
    except HTTPException:
        raise
    except Exception as exc:
        name = type(exc).__name__.lower()
        if "ratelimit" in name or getattr(exc, "status_code", None) == 429:
            raise HTTPException(429, "The language model is rate limited. Please retry shortly.")
        if "timeout" in name:
            raise HTTPException(504, "The language model timed out. Please retry.")
        raise


# ---------- Routes ----------
@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        version=VERSION,
        db_ready=db.ping(),
        docs_indexed=state["docs_indexed"],
        chunks_indexed=state["chunks_indexed"],
        groq_key_loaded=bool(os.getenv("GROQ_API_KEY")),
        jina_key_loaded=bool(os.getenv("JINA_API_KEY")),
    )


@app.get("/api/overview", response_model=OverviewResponse)
def overview() -> OverviewResponse:
    o = db.overview_by_vendor()
    return OverviewResponse(
        title="Resolution SLA breaches by vendor",
        question_answered=f"Which vendor breached its contractual resolution SLA most often in {o['period']}?",
        unit="Count of tickets resolved later than the SLA target (resolution_hours > sla_target_hours)",
        period=o["period"],
        chart_type="bar",
        labels=o["labels"],
        datasets=[DatasetSeries(label="Resolution SLA breaches (tickets)", data=o["data"])],
        ticket_breakdown=o["breakdown"],
    )


def _excerpt(text: str) -> str:
    return text if len(text) <= EXCERPT_CHARS else text[: EXCERPT_CHARS - 1].rstrip() + "…"


@app.get("/api/flagged", response_model=FlaggedResponse)
def flagged() -> FlaggedResponse:
    items = [
        FlaggedTicketItem(
            ticket_id=t["ticket_id"],
            vendor=t["vendor"],
            severity=t["severity"],
            category=t["category"],
            created_at=t["created_at"],
            risk_score=t["risk_score"],
            triggered_rules=t["triggered_rules"],
            excerpt_redacted=_excerpt(t["description"]),  # stored redacted at load time
            injection_flag=t["injection_flag"],
        )
        for t in db.flagged()
    ]
    return FlaggedResponse(total=len(items), items=items)


@app.post("/api/ask", response_model=AskResponse)
async def ask(req: AskRequest) -> AskResponse:
    q = req.question.strip()
    if not q or len(q) > MAX_QUESTION_CHARS:
        raise HTTPException(422, f"Question must be 1-{MAX_QUESTION_CHARS} characters.")
    resp = await _call_ai(answer_policy_question(q, req.session_id))
    log.info("ask grounded=%s guardrail=%s latency_ms=%s", resp.grounded, resp.trace.guardrail_status, resp.trace.latency_ms)
    return resp


@app.post("/api/escalations/draft", response_model=EscalationDraft)
async def escalation_draft(req: EscalationDraftRequest) -> EscalationDraft:
    ids = list(dict.fromkeys(i.strip() for i in req.ticket_ids if i.strip()))  # dedupe, keep order
    if not ids:
        raise HTTPException(422, "Select at least one ticket.")
    vendor = next((v for v in db.vendors() if v.lower() == req.vendor.strip().lower()), None)
    if vendor is None:
        raise HTTPException(404, "Unknown vendor.")
    tickets = db.get_tickets(ids)
    missing = [i for i in ids if i not in {t["ticket_id"] for t in tickets}]
    if missing:
        raise HTTPException(404, f"Unknown ticket id(s): {', '.join(missing)}")
    wrong = [t["ticket_id"] for t in tickets if t["vendor"] != vendor]
    if wrong:
        raise HTTPException(422, f"Ticket(s) {', '.join(wrong)} do not belong to {vendor}.")

    notes = db.mask_pii(req.notes)[0] if req.notes else None
    draft = await _call_ai(generate_escalation_draft(vendor, tickets, notes))  # tickets carry redacted text only

    with _pending_lock:
        _pending[draft.draft_id] = draft.model_dump()
        while len(_pending) > MAX_PENDING_DRAFTS:
            _pending.popitem(last=False)
    log.info("escalation_draft draft_id=%s vendor=%s tickets=%d saved=false", draft.draft_id, vendor, len(ids))
    return draft


@app.post("/api/escalations/confirm", response_model=EscalationConfirmResponse)
def escalation_confirm(req: EscalationConfirmRequest) -> EscalationConfirmResponse:
    with _pending_lock:
        draft = _pending.pop(req.draft_id, None)
    if draft is None:
        raise HTTPException(404, "Draft not found or already decided.")
    if req.decision == "reject":
        log.info("escalation_confirm draft_id=%s decision=reject saved=false", req.draft_id)
        return EscalationConfirmResponse(draft_id=req.draft_id, status="rejected", saved=False)
    saved_at = db.save_escalation(draft, status="approved")
    log.info("escalation_confirm draft_id=%s decision=approve saved=true", req.draft_id)
    return EscalationConfirmResponse(draft_id=req.draft_id, status="approved", saved=True, saved_at=saved_at)


@app.get("/api/escalations", response_model=EscalationListResponse)
def escalations() -> EscalationListResponse:
    items = [SavedEscalationItem(**{k: e[k] for k in SavedEscalationItem.model_fields}) for e in db.list_escalations()]
    return EscalationListResponse(total=len(items), items=items)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
