# MCP Security Firewall & Logger

[![Security Tests](https://github.com/ParthChoudhary77/MCP-Security-Firewall/actions/workflows/tests.yml/badge.svg)](https://github.com/ParthChoudhary77/MCP-Security-Firewall/actions/workflows/tests.yml)

A defence-in-depth security gateway for **Model Context Protocol (MCP)** SQL tools. It intercepts AI tool calls, validates query structure with an AST allowlist, enforces read-only database guardrails, redacts sensitive Indian and developer PII, logs every event to **Supabase PostgreSQL**, and serves a live dark-mode monitoring dashboard.

**Live Links**
* **Monitoring Dashboard:** https://mcp-security-firewall.onrender.com/dashboard
* **Interactive API Docs:** https://mcp-security-firewall.onrender.com/docs
* **Health / Stats / Logs:** `/` · `/stats` · `/logs`
* **MCP Endpoint (Streamable HTTP):** https://mcp-security-firewall.onrender.com/mcp

> *Note: Hosted on Render's free tier, so the first request after ~15 minutes of inactivity typically takes about 50–60 seconds to wake up.*

## How Every Tool Call Is Protected

1. **AST Structure Firewall (`firewall.py` + `sqlglot`)**
   * Parses each query using SQLite grammar (`read="sqlite"`) instead of fragile keyword matching.
   * Strict allowlist: **1 single `SELECT` statement** (including `WITH` CTEs) touching only approved tables (`customers`, `orders`, `support_tickets`).
   * Blocks writes and admin commands (`DROP`, `INSERT`, `UPDATE`, `DELETE`, `CREATE`, `ALTER`, `PRAGMA`), `UNION` leaks, stacked queries (`;`), table alias tricks (`secrets AS customers`), attached external databases, `secrets`, and `sqlite_master` schema snooping.
   * Avoids false positives on harmless text values such as `'Delete-Key'` or `'--'`.

2. **Read-Only Database Guardrails (`database.py` + SQLite)**
   * Auto-builds a repeatable 265-row fake store (`demo.db`) on startup across 4 tables: `customers` (60), `orders` (150), `support_tickets` (40), and `secrets` (15).
   * Defence-in-depth locks even underneath the firewall: URI read-only mode (`?mode=ro`), `PRAGMA query_only = ON`, a **20-row output cap**, and a **0.5-second query timeout**.

3. **PII & Secret Redaction (`firewall.py`)**
   * Masks API keys/tokens (`sk-`, `ghp_`, `key_`, `tok_`, `db_pass_`), emails, UPI IDs, PAN-shaped strings, 12-digit Aadhaar-like numbers, and Indian phone numbers before responses return.
   * Preserves legitimate identifiers like `order_ref=` values and pin codes using regex ordering and negative lookbehinds.

4. **Audit Logging & Live Dashboard (`api.py` + `index.html`)**
   * Records allowed and blocked tool calls to Supabase PostgreSQL (`audit_logs`).
   * Combines the FastMCP ASGI app and FastAPI REST routes inside a single deployable service on Render.

## Tech Stack

Python 3.13 · `uv` · FastMCP · FastAPI · Uvicorn · `sqlglot` · SQLite · Supabase (PostgreSQL) · Vanilla HTML/CSS/JS · `pytest` · GitHub Actions · Render

## Run Locally & Test

```powershell
# Install dependencies (including dev test tools)
uv sync --frozen

# Run the 36 automated security, masking, and DB guardrail tests
uv run pytest -v

# Start the combined API, MCP server, and dashboard locally
uv run uvicorn api:app --reload --port 8001
```

## Security Verification

All **36 checks** in `tests/test_security.py` run automatically on every push and pull request to `main` via `.github/workflows/tests.yml`:
* 6 allowed SQL queries (joins, CTEs, trailing semicolons, and harmless `'Delete-Key'` / `'--'` searches)
* 13 blocked SQL attack and bypass patterns (`DROP`, `INSERT`, `UPDATE`, `DELETE`, stacked queries, `DR/**/OP`, `UNION`, subqueries, alias tricks, hidden CTEs, `sqlite_master`, `PRAGMA`, empty input)
* 12 PII, secret-token, and false-positive masking checks (including dynamically reading the generated `aadhaar_like` column from `demo.db`)
* 5 database guardrail checks (exact table row counts, direct write blocking, 20-row cap, and timeout enforcement)
