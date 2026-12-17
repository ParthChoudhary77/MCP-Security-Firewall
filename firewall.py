import re

# Step A: List of risky SQL command words to block
BLOCKED_SQL_PATTERNS = [
    r"\bDROP\b",
    r"\bDELETE\b",
    r"\bTRUNCATE\b",
    r"\bALTER\b",
    r"\bUPDATE\b",
]


def check_sql_safety(query: str) -> tuple[bool, str]:
    """
    Check if a SQL query looks safe to run.
    Returns (True, "Safe") or (False, "Reason why it was blocked").
    """
    for pattern in BLOCKED_SQL_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            word = pattern.replace(r"\b", "")
            return False, f"BLOCKED by Firewall: Dangerous SQL command '{word}' is not allowed."

    return True, "Safe"


# Step B: Search patterns built once when the file loads (keeps checks fast)
API_KEY_PATTERN = re.compile(
    r"\b(?:sk-|ghp_|key_|tok_|db_pass_)[a-zA-Z0-9_-]{4,}\b"
)
EMAIL_PATTERN = re.compile(
    r"\b[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+\b"
)
UPI_PATTERN = re.compile(
    r"\b[a-zA-Z0-9._-]{2,}@(?:okaxis|okicici|okhdfcbank|oksbi|ybl|ibl|axl|paytm|upi|apl)\b",
    re.IGNORECASE,
)
PAN_PATTERN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
AADHAAR_PATTERN = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
# Skip numbers right after "order_ref=" or "order " so order IDs stay visible
PHONE_PATTERN = re.compile(
    r"(?<!order_ref=)(?<!order )(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}\b",
    re.IGNORECASE,
)


def mask_sensitive_data(text: str) -> str:
    """Replace secrets, emails, UPI IDs, Indian ID shapes, and phone numbers."""
    # Order matters: keys first, emails before UPI, 12-digit IDs before phones
    text = API_KEY_PATTERN.sub("[REDACTED_API_KEY]", text)
    text = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", text)
    text = UPI_PATTERN.sub("[REDACTED_UPI]", text)
    text = PAN_PATTERN.sub("[REDACTED_PAN]", text)
    text = AADHAAR_PATTERN.sub("[REDACTED_AADHAAR]", text)
    text = PHONE_PATTERN.sub("[REDACTED_PHONE]", text)
    return text


