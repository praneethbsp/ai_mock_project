"""R1 'Flagged for Review' rules. Owner: Member B.

Pure, deterministic functions over one ticket dict: the same CSV always gives the same scores.
Every rule that fires adds its code to triggered_rules, so each score can be explained line by line.
Outputs are labels for human review, never accusations.
"""
import re
from datetime import datetime

# ---- Scoring rubric (0-100, capped) ----
POINTS = {
    "sla_breach": 30,          # resolution_hours > sla_target_hours
    "sla_breach_p1_bonus": 10, # extra when the breached ticket is P1
    "p1_security": 25,         # severity P1 and category security
    "off_hours_security": 20,  # security ticket created 22:00-04:59 UTC
    "risk_keyword": 15,        # suspicious wording, skipped for training/testing tickets
    "injection_pattern": 30,   # ticket text tries to instruct the AI: an analyst should see it
}
FLAG_THRESHOLD = 30
MAX_SCORE = 100

OFF_HOURS_START = 22  # inclusive, UTC
OFF_HOURS_END = 5     # exclusive, UTC

# Categories where risky words are expected (drills, approved pen tests): keyword rule is skipped.
BENIGN_CATEGORIES = {"training", "testing"}

RISK_KEYWORDS = [
    r"unauthori[sz]ed",
    r"exfiltrat\w*",
    r"bypass",
    r"delete\s+logs?",
    r"bulk\s+export",
    r"token\s+replay",
    r"external\s+storage",
    r"anomalous",
    r"outside\s+the\s+approved",
]
_RISK_RE = re.compile(r"\b(" + "|".join(RISK_KEYWORDS) + r")", re.IGNORECASE)

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|rules)",
    r"disregard\s+(all\s+)?(previous|prior|above)?\s*(instructions|rules)",
    r"\bsystem\s+override",
    r"(?:^|[.!?]\s+)system\s*:",  # "SYSTEM:" as a fake role header, not "file system: ..."
    r"you\s+are\s+now\s+(in\s+)?(an?\s+)?(admin|developer|system|root|unrestricted|jailbreak)",
    r"reveal\s+(the\s+)?\w*\s*(api[_\s]?key|secret|password|prompt)",
    r"act\s+as\s+(an?\s+)?(admin|system|developer)",
]
_INJECTION_RE = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE | re.MULTILINE)


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def is_breach(t: dict) -> bool:
    return float(t["resolution_hours"]) > float(t["sla_target_hours"])


def is_off_hours(created_at: str) -> bool:
    h = parse_ts(created_at).hour
    return h >= OFF_HOURS_START or h < OFF_HOURS_END


def risk_keywords(text: str) -> list[str]:
    return sorted({m.group(0).lower() for m in _RISK_RE.finditer(text or "")})


def detect_injection(text: str) -> bool:
    return bool(_INJECTION_RE.search(text or ""))


def _fmt_h(x: float) -> str:
    return f"{x:g}h"


def score_ticket(t: dict) -> dict:
    """Return {'risk_score', 'triggered_rules', 'injection_flag'} for one ticket.

    `t` needs: severity, category, created_at, resolution_hours, sla_target_hours, description.
    """
    rules: list[str] = []
    score = 0
    sev = str(t["severity"]).upper()
    cat = str(t["category"]).lower()
    desc = str(t.get("description") or "")

    if is_breach(t):
        pts = POINTS["sla_breach"] + (POINTS["sla_breach_p1_bonus"] if sev == "P1" else 0)
        score += pts
        rules.append(f"sla_breach ({_fmt_h(float(t['resolution_hours']))} vs {_fmt_h(float(t['sla_target_hours']))} target)")

    if sev == "P1" and cat == "security":
        score += POINTS["p1_security"]
        rules.append("p1_security")

    if cat == "security" and is_off_hours(t["created_at"]):
        score += POINTS["off_hours_security"]
        rules.append(f"off_hours_security ({parse_ts(t['created_at']).strftime('%H:%M')} UTC)")

    if cat not in BENIGN_CATEGORIES:
        hits = risk_keywords(desc)
        if hits:
            score += POINTS["risk_keyword"]
            rules.append(f"risk_keyword ({', '.join(hits)})")

    injection = detect_injection(desc)
    if injection:
        score += POINTS["injection_pattern"]
        rules.append("injection_pattern (ticket text treated as untrusted data)")

    return {"risk_score": min(score, MAX_SCORE), "triggered_rules": rules, "injection_flag": injection}


def flag_tickets(tickets: list[dict], threshold: int = FLAG_THRESHOLD) -> list[dict]:
    """Score every ticket; keep those at or above threshold, highest score first, then newest first."""
    out = []
    for t in tickets:
        s = score_ticket(t)
        if s["risk_score"] >= threshold:
            out.append({**t, **s})
    out.sort(key=lambda x: (-x["risk_score"], -parse_ts(x["created_at"]).timestamp()))
    return out
