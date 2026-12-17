import os
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client, Client

# Load .env from the exact same folder as logger.py
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client | None = None
if SUPABASE_URL and SUPABASE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def log_request(tool_name: str, query_text: str, status: str, reason: str) -> None:
    """Saves each firewall decision to the audit_logs table in Supabase."""
    if supabase is None:
        print(
            f"[LOGGER WARNING] Missing in .env -> "
            f"URL={bool(SUPABASE_URL)}, KEY={bool(SUPABASE_KEY)}; skipping log."
        )
        return

    try:
        supabase.table("audit_logs").insert({
            "tool_name": tool_name,
            "query_text": query_text,
            "status": status,
            "reason": reason,
        }).execute()
    except Exception as e:
        print(f"[LOGGER ERROR] Could not save log: {e}")
