# API Contract (frozen, Commit 0)

Source of truth: `backend/app/schemas.py`. All routes are relative (`API_BASE = ""`). Unknown fields in request bodies are rejected.

## Errors (any route)
```json
{ "error": "Invalid request", "code": "VALIDATION_ERROR | NOT_FOUND | LLM_TIMEOUT | RATE_LIMITED | INTERNAL_ERROR" }
```

## GET /health → HealthResponse
```json
{ "status": "ok", "version": "0.1.0", "db_ready": true, "docs_indexed": 4, "chunks_indexed": 20,
  "groq_key_loaded": true, "jina_key_loaded": false }
```

## GET /api/overview → OverviewResponse
```json
{ "title": "SLA breaches by vendor", "question_answered": "Which vendor breached SLA most in Q4 2026?",
  "unit": "tickets", "period": "2026-Q4", "chart_type": "bar",
  "labels": ["CloudPulse", "VaultGrid", "DataSync"],
  "datasets": [{ "label": "Resolution breaches", "data": [6, 2, 2] }],
  "ticket_breakdown": { "CloudPulse": ["CP-1001", "CP-1003"] } }
```

## GET /api/flagged → FlaggedResponse
```json
{ "label_disclaimer": "Flagged for Review", "total": 1,
  "items": [{ "ticket_id": "CP-1003", "vendor": "CloudPulse", "severity": "P1", "category": "security",
              "created_at": "2026-10-19T23:47:00Z", "risk_score": 85,
              "triggered_rules": ["off_hours_security", "sla_breach"],
              "excerpt_redacted": "Off-hours alert: 40+ failed admin logins…", "injection_flag": false }] }
```

## POST /api/ask
Request `AskRequest`:
```json
{ "question": "What is CloudPulse's P1 resolution SLA?", "session_id": "default" }
```
Response `AskResponse`:
```json
{ "answer": "4 hours (CloudPulse SLA v2 Sec 2.1).", "grounded": true, "refusal_reason": null,
  "citations": [{ "id": "c1", "source": "CloudPulse_SLA_v2.md", "section_or_page": "Sec 2.1",
                  "quote": "P1 (Critical): initial response within 15 minutes; resolution within 4 hours.", "score": 0.91 }],
  "trace": { "latency_ms": 840, "model": "<groq model>", "guardrail_status": "passed",
             "pii_redacted": false, "tools_used": ["bm25_retriever"] } }
```
Unanswerable → `grounded: false`, `refusal_reason: "<why>"`, `citations: []`.

## POST /api/escalations/draft
Request `EscalationDraftRequest`: `{ "vendor": "CloudPulse", "ticket_ids": ["CP-1001","CP-1010"], "notes": null }`
Response `EscalationDraft`:
```json
{ "draft_id": "draft-1a2b3c4d", "vendor": "CloudPulse", "severity": "P1", "ticket_ids": ["CP-1001","CP-1010"],
  "cited_clause": "CloudPulse SLA v2 Sec 2.1", "summary": "…", "pii_redacted": true,
  "status": "pending_approval", "trace": { "...": "RunTrace" } }
```

## POST /api/escalations/confirm
Request `EscalationConfirmRequest`: `{ "draft_id": "draft-1a2b3c4d", "decision": "approve" }`
Response `EscalationConfirmResponse`: `{ "draft_id": "draft-1a2b3c4d", "status": "approved", "saved": true, "saved_at": "2026-12-23T10:00:00Z" }`

## GET /api/escalations → EscalationListResponse
```json
{ "total": 1, "items": [{ "draft_id": "draft-1a2b3c4d", "vendor": "CloudPulse", "severity": "P1",
  "ticket_ids": ["CP-1001","CP-1010"], "cited_clause": "CloudPulse SLA v2 Sec 2.1", "summary": "…",
  "status": "approved", "saved_at": "2026-12-23T10:00:00Z" }] }
```
