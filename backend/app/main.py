"""FastAPI entrypoint (Commit 0 skeleton). Member B owns the /api/* routes."""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .ai import init_ai_index
from .schemas import ErrorResponse, HealthResponse

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = ROOT / "static"
DATA_DIR = ROOT / "data"
DATABASE_PATH = os.getenv("DATABASE_PATH", str(ROOT / "data" / "app.db"))
VERSION = "0.1.0"

log = logging.getLogger("app")
state: dict = {"docs_indexed": 0, "chunks_indexed": 0}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state.update(init_ai_index(str(DATA_DIR / "policies"), str(DATA_DIR / "tickets.csv")))
    # TODO(B): db.init_db(DATABASE_PATH); db.load_tickets(DATA_DIR / "tickets.csv")
    yield


app = FastAPI(title="Vendor SLA & Security Incident Copilot", version=VERSION, lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def _validation_error(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content=ErrorResponse(error="Invalid request", code="VALIDATION_ERROR").model_dump())


@app.exception_handler(Exception)
async def _unhandled(_: Request, exc: Exception):
    log.error("unhandled_error type=%s", type(exc).__name__)  # no message: may contain PII
    return JSONResponse(status_code=500, content=ErrorResponse(error="Internal server error", code="INTERNAL_ERROR").model_dump())


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        version=VERSION,
        db_ready=Path(DATABASE_PATH).exists(),  # TODO(B): replace with real SELECT 1 via db.py
        docs_indexed=state["docs_indexed"],
        chunks_indexed=state["chunks_indexed"],
        groq_key_loaded=bool(os.getenv("GROQ_API_KEY")),
        jina_key_loaded=bool(os.getenv("JINA_API_KEY")),
    )


# TODO(B): GET  /api/overview              -> OverviewResponse
# TODO(B): GET  /api/flagged               -> FlaggedResponse
# TODO(B): POST /api/ask                   (AskRequest) -> AskResponse via ai.answer_policy_question
# TODO(B): POST /api/escalations/draft     (EscalationDraftRequest) -> EscalationDraft via ai.generate_escalation_draft
# TODO(B): POST /api/escalations/confirm   (EscalationConfirmRequest) -> EscalationConfirmResponse
# TODO(B): GET  /api/escalations           -> EscalationListResponse


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
