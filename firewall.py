import re

# List of dangerous SQL keywords we want to block
BLOCKED_SQL_PATTERNS = [
    r"\bDROP\b",
    r"\bDELETE\b",
    r"\bTRUNCATE\b",
    r"\bALTER\b",
    r"\bUPDATE\b",
]

def check_sql_safety(query: str) -> tuple[bool, str]:
    """
    Checks if a SQL query is safe to run.
    Returns (True, "Safe") or (False, "Reason why it was blocked").
    """
    for pattern in BLOCKED_SQL_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            word = pattern.replace(r"\b", "")
            return False, f"BLOCKED by Firewall: Dangerous SQL command '{word}' is not allowed."

    return True, "Safe"


def mask_sensitive_data(text: str) -> str:
    """
    Replaces emails, phone numbers, and API keys with [REDACTED] tags.
    """
    # 1. Mask email addresses
    text = re.sub(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", "[REDACTED_EMAIL]", text)
    
    # 2. Mask 10-digit phone numbers
    text = re.sub(r"\b\d{10}\b", "[REDACTED_PHONE]", text)
    
    # 3. Mask API keys starting with 'sk-'
    text = re.sub(r"sk-[a-zA-Z0-9]+", "[REDACTED_API_KEY]", text)
    
    return text
