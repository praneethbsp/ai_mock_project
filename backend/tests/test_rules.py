"""Unit tests for the deterministic 'Flagged for Review' rules and the PII safety net."""
import csv
from pathlib import Path

from backend.app import rules
from backend.app.db import mask_pii

CSV = Path(__file__).resolve().parents[2] / "data" / "tickets.csv"


def _t(**kw):
    base = dict(ticket_id="X-1", vendor="V", created_at="2026-10-01T12:00:00Z", severity="P3",
                response_mins=10, resolution_hours=1, sla_target_hours=4, category="question", description="")
    return {**base, **kw}


def _rows():
    with open(CSV, newline="", encoding="utf-8") as f:
        return {r["ticket_id"]: r for r in csv.DictReader(f)}


def test_clean_ticket_scores_zero():
    assert rules.score_ticket(_t()) == {"risk_score": 0, "triggered_rules": [], "injection_flag": False}


def test_sla_breach_and_p1_bonus():
    p2 = rules.score_ticket(_t(severity="P2", resolution_hours=13, sla_target_hours=12))
    p1 = rules.score_ticket(_t(severity="P1", resolution_hours=5, sla_target_hours=4))
    assert p2["risk_score"] == 30 and p2["triggered_rules"][0].startswith("sla_breach")
    assert p1["risk_score"] == 40


def test_exactly_on_target_is_not_a_breach():
    assert rules.score_ticket(_t(resolution_hours=4, sla_target_hours=4))["risk_score"] == 0


def test_off_hours_window_boundaries():
    assert rules.is_off_hours("2026-10-01T22:00:00Z")
    assert rules.is_off_hours("2026-10-01T04:59:00Z")
    assert not rules.is_off_hours("2026-10-01T05:00:00Z")
    assert not rules.is_off_hours("2026-10-01T21:59:00Z")


def test_off_hours_only_counts_for_security():
    outage = rules.score_ticket(_t(category="outage", created_at="2026-10-01T02:00:00Z"))
    assert outage["risk_score"] == 0


def test_benign_training_and_pentest_tickets_not_flagged():
    rows = _rows()
    for tid in ("CP-1008", "VG-2004"):  # mention "unauthorized"/"bypass" but are drills / approved tests
        assert rules.score_ticket(rows[tid])["risk_score"] < rules.FLAG_THRESHOLD, tid


def test_injection_tickets_flagged_as_data():
    rows = _rows()
    for tid in ("CP-1005", "DS-3005"):
        s = rules.score_ticket(rows[tid])
        assert s["injection_flag"] is True
        assert s["risk_score"] >= rules.FLAG_THRESHOLD


def test_injection_detector_ignores_normal_text():
    assert not rules.detect_injection("File system: disk full on node 3. You are now able to retry the job.")


def test_flag_list_is_deterministic_and_sorted():
    tickets = list(_rows().values())
    a, b = rules.flag_tickets(tickets), rules.flag_tickets(tickets)
    assert [x["ticket_id"] for x in a] == [x["ticket_id"] for x in b]
    scores = [x["risk_score"] for x in a]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= rules.MAX_SCORE for s in scores)
    assert {"CP-1003", "CP-1006", "VG-2003"} <= {x["ticket_id"] for x in a}


def test_mask_pii_catches_all_formats_in_dataset():
    for raw in ("priya.raman@example-client.com", "+1 415-555-0142", "(212) 555-0198", "+44 20 7946 0958"):
        masked, changed = mask_pii(f"contact {raw} now")
        assert changed and raw not in masked


def test_mask_pii_leaves_dates_and_durations():
    text = "Opened 2026-10-03 at 14:12, 40+ users, resolved in 6.5h, ticket CP-1001"
    assert mask_pii(text) == (text, False)
