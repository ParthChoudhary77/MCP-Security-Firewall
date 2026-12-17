from fastmcp import FastMCP
from firewall import check_sql_safety, mask_sensitive_data
from logger import log_request

mcp = FastMCP("MCP Security Firewall")

@mcp.tool
def ping(message: str) -> str:
    """Check if the firewall server is alive."""
    return f"Firewall is alive! Received: {message}"

@mcp.tool
def run_sql_query(query: str) -> str:
    """Run a read-only SQL query safely through the firewall."""
    # Define this line first before calling log_request
    safe_query_for_log = mask_sensitive_data(query)
    # Step 1: Check if the input query is safe
    is_safe, reason = check_sql_safety(query)
    if not is_safe:
        log_request("run_sql_query", safe_query_for_log, "BLOCKED", reason)
        return reason

    # Step 2: Simulate a database result that contains sensitive data
    raw_db_result = (
        "Row 1: Name=Rahul, Email=rahul.sharma@example.com, "
        "Phone=9876543210, ApiKey=sk-123456789abcdef"
    )

    # Step 3: Mask sensitive data before returning to the AI
    safe_output = mask_sensitive_data(raw_db_result)
    log_request("run_sql_query", safe_query_for_log, "ALLOWED", "Passed SQL safety check")
    return f"ALLOWED: {safe_output}"

if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8000)




