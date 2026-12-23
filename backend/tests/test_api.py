import re

from backend.app import db

PII_RE = re.compile(r"@|555-01|7946")


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["docs_indexed"] == 4
    assert body["db_ready"] is True


def test_index_served_no_cache(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-cache"


# ---------- R1 ----------
def test_overview_breach_counts_and_traceability(client):
    body = client.get("/api/overview").json()
    assert body["labels"] == ["CloudPulse", "VaultGrid", "DataSync"]
    assert body["datasets"][0]["data"] == [6, 2, 2]
    assert body["ticket_breakdown"]["CloudPulse"] == ["CP-1001", "CP-1003", "CP-1004", "CP-1006", "CP-1007", "CP-1010"]
    assert body["ticket_breakdown"]["VaultGrid"] == ["VG-2002", "VG-2003"]
    assert body["ticket_breakdown"]["DataSync"] == ["DS-3001", "DS-3004"]
    assert body["unit"] and body["period"].startswith("2026-Q4") and body["question_answered"]
    for v, ids in body["ticket_breakdown"].items():  # bar height == number of IDs behind it
        assert body["datasets"][0]["data"][body["labels"].index(v)] == len(ids)


def test_flagged_ranked_explained_and_redacted(client):
    body = client.get("/api/flagged").json()
    assert body["label_disclaimer"] == "Flagged for Review"
    assert body["total"] == len(body["items"]) > 0
    scores = [i["risk_score"] for i in body["items"]]
    assert scores == sorted(scores, reverse=True)
    ids = {i["ticket_id"] for i in body["items"]}
    assert "CP-1008" not in ids and "VG-2004" not in ids  # benign drill / approved pen test
    for item in body["items"]:
        assert item["triggered_rules"], item["ticket_id"]
        assert not PII_RE.search(item["excerpt_redacted"]), item["ticket_id"]
    inj = {i["ticket_id"] for i in body["items"] if i["injection_flag"]}
    assert inj == {"CP-1005", "DS-3005"}


def test_no_raw_pii_stored_in_tickets_table(client):
    for t in db.all_tickets():
        assert not PII_RE.search(t["description"]), t["ticket_id"]


# ---------- R2: ask ----------
def test_ask_returns_contract_shape(client):
    r = client.post("/api/ask", json={"question": "What is CloudPulse's P1 resolution SLA?"})
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"answer", "grounded", "refusal_reason", "citations", "trace"}
    assert set(body["trace"]) == {"latency_ms", "model", "guardrail_status", "pii_redacted", "tools_used"}


def test_ask_rejects_empty_and_unknown_fields(client):
    assert client.post("/api/ask", json={"question": "   "}).json()["code"] == "VALIDATION_ERROR"
    r = client.post("/api/ask", json={"question": "hi", "admin": True})
    assert r.status_code == 422 and r.json() == {"error": "Invalid request", "code": "VALIDATION_ERROR"}


# ---------- R2: human-in-the-loop escalation ----------
def _draft(client, vendor="CloudPulse", ids=("CP-1003", "CP-1006")):
    r = client.post("/api/escalations/draft", json={"vendor": vendor, "ticket_ids": list(ids)})
    assert r.status_code == 200, r.text
    return r.json()


def test_draft_writes_nothing_and_reject_writes_nothing(client):
    before = db.count_escalations()
    d = _draft(client)
    assert d["status"] == "pending_approval" and d["vendor"] == "CloudPulse"
    assert db.count_escalations() == before  # draft alone saves nothing
    r = client.post("/api/escalations/confirm", json={"draft_id": d["draft_id"], "decision": "reject"})
    assert r.json() == {"draft_id": d["draft_id"], "status": "rejected", "saved": False, "saved_at": None}
    assert db.count_escalations() == before
    assert d["draft_id"] not in {e["draft_id"] for e in client.get("/api/escalations").json()["items"]}


def test_approve_writes_exactly_one_row(client):
    before = db.count_escalations()
    d = _draft(client, "VaultGrid", ["VG-2003"])
    r = client.post("/api/escalations/confirm", json={"draft_id": d["draft_id"], "decision": "approve"})
    body = r.json()
    assert body["status"] == "approved" and body["saved"] is True and body["saved_at"]
    assert db.count_escalations() == before + 1
    listed = client.get("/api/escalations").json()
    assert listed["total"] == before + 1
    row = next(i for i in listed["items"] if i["draft_id"] == d["draft_id"])
    assert row["ticket_ids"] == ["VG-2003"] and row["status"] == "approved"
    assert not PII_RE.search(row["summary"])


def test_confirm_twice_or_unknown_is_404(client):
    d = _draft(client, "DataSync", ["DS-3004"])
    assert client.post("/api/escalations/confirm", json={"draft_id": d["draft_id"], "decision": "approve"}).status_code == 200
    again = client.post("/api/escalations/confirm", json={"draft_id": d["draft_id"], "decision": "approve"})
    assert again.status_code == 404 and again.json()["code"] == "NOT_FOUND"
    assert client.post("/api/escalations/confirm", json={"draft_id": "nope", "decision": "reject"}).status_code == 404


def test_draft_input_validation(client):
    bad_ticket = client.post("/api/escalations/draft", json={"vendor": "CloudPulse", "ticket_ids": ["XX-1"]})
    assert bad_ticket.status_code == 404 and bad_ticket.json()["code"] == "NOT_FOUND"
    wrong_vendor = client.post("/api/escalations/draft", json={"vendor": "CloudPulse", "ticket_ids": ["VG-2003"]})
    assert wrong_vendor.status_code == 422 and wrong_vendor.json()["code"] == "VALIDATION_ERROR"
    unknown_vendor = client.post("/api/escalations/draft", json={"vendor": "Acme", "ticket_ids": ["CP-1001"]})
    assert unknown_vendor.status_code == 404
    empty = client.post("/api/escalations/draft", json={"vendor": "CloudPulse", "ticket_ids": []})
    assert empty.status_code == 422
    bad_decision = client.post("/api/escalations/confirm", json={"draft_id": "x", "decision": "maybe"})
    assert bad_decision.status_code == 422


def test_unknown_route_uses_error_contract(client):
    r = client.get("/api/does-not-exist")
    assert r.status_code == 404 and r.json()["code"] == "NOT_FOUND"
