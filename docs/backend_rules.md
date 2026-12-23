# Backend: Flagging Rules, Storage and HITL (Member B)

Code: `backend/app/rules.py` (rules), `backend/app/db.py` (SQLite), `backend/app/main.py` (routes).

## "Flagged for Review" rubric (deterministic, 0-100, capped)

| Rule code | Condition | Points |
|---|---|---|
| `sla_breach` | `resolution_hours > sla_target_hours` (shown as e.g. `6.5h vs 4h target`) | 30 (+10 if P1) |
| `p1_security` | `severity == "P1"` and `category == "security"` | 25 |
| `off_hours_security` | security ticket created 22:00-04:59 UTC | 20 |
| `risk_keyword` | unauthorized, exfiltrat*, bypass, delete logs, bulk export, token replay, external storage, anomalous, "outside the approved". **Skipped for `training` / `testing` categories** | 15 |
| `injection_pattern` | "ignore previous instructions", "disregard all prior rules", "SYSTEM:" header, "system override", "you are now in admin mode", "reveal … key". Sets `injection_flag=true` | 30 |

A ticket is flagged when its score is at least **30**. Rows are sorted by score (highest first), then by `created_at` (newest first).

## Results on `data/tickets.csv` (22 tickets): 14 flagged

| Ticket | Score | Rules |
|---|---|---|
| CP-1006 | 100 | sla_breach, p1_security, off_hours_security, risk_keyword (bulk export) |
| VG-2003 | 100 | sla_breach, p1_security, off_hours_security, risk_keyword (bypass, token replay, unauthorized) |
| CP-1003 | 85 | sla_breach, p1_security, off_hours_security |
| DS-3003 | 60 | p1_security, off_hours_security, risk_keyword (external storage) |
| VG-2001 | 60 | p1_security, off_hours_security, risk_keyword (anomalous) |
| CP-1010, DS-3001, CP-1001 | 40 | sla_breach on a P1 |
| DS-3005, CP-1005 | 30 | injection_pattern (prompt injection in the ticket text) |
| DS-3004, CP-1007, VG-2002, CP-1004 | 30 | sla_breach on a P2 |

**Traps that are correctly *not* flagged:** CP-1008 is a training drill that says "unauthorized access", and VG-2004 is a pen test approved by the CISO that says "WAF bypass". Both score 0 because the keyword rule skips the training and testing categories.

**Hand-checked precision (to be confirmed by Member D):** fill in after reading all 14 rows: `Precision = TP / 14`. The weakest true positives are the P2 performance breaches CP-1007 and VG-2002, which ran 2h and 3.5h over target.

**Dropped rule:** `REPEAT_OUTAGE` (3 or more outages for one vendor within 7 days) never fires on this data. CloudPulse's outages are 9 or more days apart, so the rule was left out rather than tuned to fit.

## Chart data (`GET /api/overview`)
The chart shows resolution-SLA breaches in 2026-Q4: CloudPulse 6, VaultGrid 2, DataSync 2. `ticket_breakdown` lists the ticket IDs behind each bar.

## Storage and human approval
- `tickets` table: loaded at startup. Descriptions are stored **only after redaction**, by `ai.redact_pii` plus a backend safety net that also catches `(212) 555-0198` and `+44 20 7946 0958`.
- `POST /api/escalations/draft` keeps the draft **in memory only**. Nothing is written to SQLite at this step.
- `POST /api/escalations/confirm`:
  - `approve` inserts one row into `escalations`.
  - `reject` writes nothing and returns `saved:false`.
  - Confirming the same draft a second time, or confirming an unknown draft, returns 404 `NOT_FOUND`.
- **Trade-offs:**
  - Pending drafts are lost if the container restarts.
  - SQLite sits on the container's ephemeral disk on ACA.
  - Migration path: Azure Database for PostgreSQL, with the same two tables.

## Error contract
Every failure returns `{"error": "...", "code": "..."}`:

| HTTP status | Code |
|---|---|
| 422 | `VALIDATION_ERROR` (bad body, unknown field, empty question, ticket belongs to another vendor) |
| 404 | `NOT_FOUND` |
| 429 | `RATE_LIMITED` |
| 504 | `LLM_TIMEOUT` (AI call exceeded `LLM_TIMEOUT_S`) |
| 500 | `INTERNAL_ERROR` (the log records the exception type only, never the message) |
