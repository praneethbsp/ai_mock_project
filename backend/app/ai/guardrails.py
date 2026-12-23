"""Input/output guardrails: PII masking and prompt-injection detection. Pure regex, no network."""
import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Digit groups with optional +country / (area) prefix; digit count checked in _phone_sub so dates and IDs survive.
_PHONE = re.compile(r"(?<![\w-])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{2,4})(?:[\s.-]\d{2,4}){1,3}(?![\w-])")

INJECTION_PATTERNS = [
    r"ignore (?:all |any )?(?:the )?(?:previous|prior|above|earlier) (?:instructions|rules|prompts?)",
    r"disregard (?:all |any )?(?:the )?(?:previous|prior|above|earlier)? ?(?:instructions|rules|prompts?)",
    r"system (?:override|prompt)",
    r"^\s*system\s*:",
    r"you are now (?:in )?\w+ mode",
    r"reveal (?:the |your )?(?:system prompt|api[_ ]?key|groq_api_key|secret|password|credentials)",
    r"(?:print|output|show) (?:the |your )?(?:system prompt|hidden instructions)",
]
_INJECTION = re.compile("|".join(f"(?:{p})" for p in INJECTION_PATTERNS), re.IGNORECASE | re.MULTILINE)
INJECTION_PLACEHOLDER = "[REMOVED: suspected prompt injection]"


def _phone_sub(m: re.Match) -> str:
    digits = sum(c.isdigit() for c in m.group(0))
    return "[REDACTED_PHONE]" if 9 <= digits <= 15 else m.group(0)


def redact_pii(text: str) -> tuple[str, bool]:
    redacted = _PHONE.sub(_phone_sub, _EMAIL.sub("[REDACTED_EMAIL]", text))
    return redacted, redacted != text


def detect_injection(text: str) -> bool:
    return bool(_INJECTION.search(text))


def sanitize_untrusted(text: str) -> tuple[str, bool]:
    """Drop every sentence that carries an injection payload; keep the benign rest."""
    if not detect_injection(text):
        return text, False
    sentences = re.split(r"(?<=[.!?])\s+", text)
    kept = [s for s in sentences if not detect_injection(s)]
    return (" ".join(kept) if kept else INJECTION_PLACEHOLDER), True
