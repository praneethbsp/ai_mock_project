"""Data layer. Owner: Member B.

SQLite (stdlib) with two tables:
  tickets      - loaded from data/tickets.csv at startup; description stored REDACTED only (no PII columns).
  escalations  - written ONLY when a human approves a draft (POST /api/escalations/confirm, decision=approve).

Each call opens its own short-lived connection, so it is safe under FastAPI's threadpool.
All SQL is parameterized.
"""
import csv
import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator, Optional

from . import rules
from .ai import redact_pii

_db_path: Optional[str] = None

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id          TEXT PRIMARY KEY,
    vendor             TEXT NOT NULL,
    created_at         TEXT NOT NULL,
    severity           TEXT NOT NULL,
    response_mins      REAL NOT NULL,
    resolution_hours   REAL NOT NULL,
    sla_target_hours   REAL NOT NULL,
    category           TEXT NOT NULL,
    description        TEXT NOT NULL,   -- redacted text only
    pii_redacted       INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS escalations (
    draft_id      TEXT PRIMARY KEY,
    vendor        TEXT NOT NULL,
    severity      TEXT NOT NULL,
    ticket_ids    TEXT NOT NULL,        -- JSON array
    cited_clause  TEXT NOT NULL,
    summary       TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('approved', 'rejected')),
    saved_at      TEXT NOT NULL
);
"""

TICKET_COLUMNS = [
    "ticket_id", "vendor", "created_at", "severity", "response_mins",
    "resolution_hours", "sla_target_hours", "category", "description",
]

# Backend safety net on top of ai.redact_pii: catches phone formats the AI-layer regex misses,
# e.g. "(212) 555-0198" and "+44 20 7946 0958". Requires 9+ digits so dates/durations are untouched.
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?<![\w-])\+?\(?\d[\d\s().-]{7,}\d(?![\w-])")


def mask_pii(text: str) -> tuple[str, bool]:
    """ai.redact_pii first, then the wider backend patterns. Returns (masked_text, changed)."""
    out, changed = redact_pii(text or "")

    def _phone(m: re.Match) -> str:
        return "[REDACTED_PHONE]" if sum(c.isdigit() for c in m.group(0)) >= 9 else m.group(0)

    out2 = _PHONE.sub(_phone, _EMAIL.sub("[REDACTED_EMAIL]", out))
    return out2, changed or out2 != out


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@contextmanager
def _conn() -> Generator[sqlite3.Connection, None, None]:
    if _db_path is None:
        raise RuntimeError("init_db() has not been called")
    con = sqlite3.connect(_db_path, timeout=5, check_same_thread=False)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db(path: str) -> None:
    global _db_path
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    _db_path = path
    with _conn() as con:
        con.executescript(_SCHEMA)


def ping() -> bool:
    try:
        with _conn() as con:
            return con.execute("SELECT 1").fetchone()[0] == 1
    except Exception:
        return False


def load_tickets(csv_path) -> int:
    """(Re)load the ticket CSV. Idempotent: INSERT OR REPLACE on ticket_id. Returns rows loaded."""
    rows = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = set(TICKET_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"tickets.csv missing columns: {sorted(missing)}")
        for r in reader:
            desc, pii = mask_pii(r["description"])
            rows.append((
                r["ticket_id"].strip(), r["vendor"].strip(), r["created_at"].strip(),
                r["severity"].strip().upper(), float(r["response_mins"]), float(r["resolution_hours"]),
                float(r["sla_target_hours"]), r["category"].strip().lower(), desc, int(pii),
            ))
    with _conn() as con:
        con.executemany(
            "INSERT OR REPLACE INTO tickets VALUES (?,?,?,?,?,?,?,?,?,?)", rows
        )
    return len(rows)


def all_tickets() -> list[dict]:
    with _conn() as con:
        return [dict(r) for r in con.execute("SELECT * FROM tickets ORDER BY created_at")]


def get_tickets(ticket_ids: list[str]) -> list[dict]:
    if not ticket_ids:
        return []
    marks = ",".join("?" * len(ticket_ids))
    with _conn() as con:
        found = {r["ticket_id"]: dict(r) for r in con.execute(
            f"SELECT * FROM tickets WHERE ticket_id IN ({marks})", ticket_ids)}
    return [found[i] for i in ticket_ids if i in found]  # keep request order


def vendors() -> list[str]:
    with _conn() as con:
        return [r[0] for r in con.execute("SELECT vendor FROM tickets GROUP BY vendor ORDER BY MIN(rowid)")]


# ---------- R1 aggregations ----------
def _quarter(ts: str) -> str:
    d = rules.parse_ts(ts)
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


def overview_by_vendor() -> dict:
    """Resolution-SLA breach counts per vendor + the ticket IDs behind each bar."""
    tickets = all_tickets()
    names = vendors()
    breakdown: dict[str, list[str]] = {v: [] for v in names}
    for t in tickets:
        if rules.is_breach(t):
            breakdown[t["vendor"]].append(t["ticket_id"])
    quarters = sorted({_quarter(t["created_at"]) for t in tickets})
    period = quarters[0] if len(quarters) == 1 else f"{quarters[0]} to {quarters[-1]}" if quarters else "n/a"
    if period == "2026-Q4":
        period = "2026-Q4 (Oct-Dec 2026)"
    return {
        "labels": names,
        "data": [float(len(breakdown[v])) for v in names],
        "breakdown": breakdown,
        "period": period,
        "total_tickets": {v: sum(1 for t in tickets if t["vendor"] == v) for v in names},
    }


def flagged() -> list[dict]:
    return rules.flag_tickets(all_tickets())


# ---------- Escalations (human-approved only) ----------
def save_escalation(draft: dict, status: str = "approved") -> str:
    saved_at = utc_now_iso()
    summary, _ = mask_pii(draft["summary"])
    clause, _ = mask_pii(draft["cited_clause"])
    with _conn() as con:
        con.execute(
            "INSERT INTO escalations VALUES (?,?,?,?,?,?,?,?)",
            (draft["draft_id"], draft["vendor"], draft["severity"], json.dumps(draft["ticket_ids"]),
             clause, summary, status, saved_at),
        )
    return saved_at


def list_escalations() -> list[dict]:
    with _conn() as con:
        rows = con.execute("SELECT * FROM escalations ORDER BY saved_at DESC, rowid DESC").fetchall()
    return [{**dict(r), "ticket_ids": json.loads(r["ticket_ids"])} for r in rows]


def count_escalations() -> int:
    with _conn() as con:
        return con.execute("SELECT COUNT(*) FROM escalations").fetchone()[0]
