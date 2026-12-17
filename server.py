import sqlite3
from fastmcp import FastMCP
from database import init_db, run_readonly_query
from firewall import check_sql_safety, mask_sensitive_data
from logger import log_request

mcp = FastMCP("MCP Security Firewall")

# Build demo.db automatically if it is missing (for example, after a Render restart)
init_db()


@mcp.tool
def ping(message: str) -> str:
    """Check if the firewall server is alive."""
    return f"Firewall is alive! Received: {message}"


@mcp.tool
def run_sql_query(query: str) -> str:
    """Run a read-only SQL query safely through the firewall."""
    # Hide private data inside the incoming query before saving it to logs
    safe_query_for_log = mask_sensitive_data(query)

    # Step 1: Run the basic SQL word check in firewall.py
    is_safe, reason = check_sql_safety(query)
    if not is_safe:
        log_request("run_sql_query", safe_query_for_log, "BLOCKED", reason)
        return reason

    # Step 2: Run the query against the real read-only SQLite database
    try:
        raw_db_result = run_readonly_query(query)
    except sqlite3.Error as err:
        # Hide any private text in case the database error repeats part of the query
        safe_error = mask_sensitive_data(str(err))
        db_reason = f"BLOCKED by Database Guard: {safe_error}"
        log_request("run_sql_query", safe_query_for_log, "BLOCKED", db_reason)
        return db_reason

    # Step 3: Hide private details in the database reply before sending it back
    safe_output = mask_sensitive_data(raw_db_result)
    log_request(
        "run_sql_query",
        safe_query_for_log,
        "ALLOWED",
        "Passed firewall and read-only SQLite check",
    )
    return f"ALLOWED:\n{safe_output}"


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8000)
