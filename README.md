# MCP Security Firewall & Audit Logger

A deployable security proxy and monitoring dashboard for **Model Context Protocol (MCP)** tool calls. It intercepts database queries before execution, blocks destructive SQL commands, redacts sensitive PII and API keys from responses, persists audit events to **Supabase PostgreSQL**, and serves a live monitoring dashboard via **FastAPI**.

## Live Demo
- **Dashboard:** https://mcp-security-firewall.onrender.com/dashboard
- **API Docs (Swagger):** https://mcp-security-firewall.onrender.com/docs
- **Stats Endpoint:** https://mcp-security-firewall.onrender.com/stats
- **Remote MCP Endpoint:** https://mcp-security-firewall.onrender.com/mcp (also reachable at `/mcp/`)

*(Hosted on Render's free tier — the first request after idle spin-down typically takes 50 seconds or more to wake.)*

## Architecture

```text
MCP Client  ──POST /mcp──▶  FastAPI + FastMCP (api.py / server.py)
                                │
                                ├── Tools: ping, run_sql_query
                                ├── SQL Threat Blocker (firewall.py)
                                ├── PII & API-Key Masking
                                └── Audit Logger (logger.py) ──▶ Supabase PostgreSQL (audit_logs)
                                                                       ▲
Browser  ──GET /dashboard──▶  index.html ──GET /stats, /logs──▶ FastAPI ┘
```

## Features
- **SQL Threat Guard:** Inspects incoming `run_sql_query` calls and blocks destructive SQL commands (such as `DROP` and `DELETE`) before returning results.
- **PII & Secret Redaction:** Masks emails, phone numbers, and API keys (`sk-` tokens) using placeholders (`[REDACTED_EMAIL]`, `[REDACTED_PHONE]`, `[REDACTED_API_KEY]`).
- **Persistent Audit Trail:** Records tool names, masked queries, decision status (`ALLOWED` / `BLOCKED`), reasons, and timestamps in Supabase PostgreSQL.
- **Live Monitoring Dashboard:** Self-contained dark/light-mode UI (`index.html`) with KPI cards, block-rate ring, status filters, search, and 5-second auto-refresh.
- **Single-Service ASGI Setup:** Mounts the FastMCP ASGI sub-app inside FastAPI with shared `lifespan` management so the MCP server, REST API, and dashboard deploy together on one URL.

## Tech Stack
- **Python 3.13** · **`uv`** (lockfile & environment management)
- **FastMCP** (remote Streamable HTTP MCP server & client)
- **FastAPI** + **Uvicorn** (REST API & ASGI hosting)
- **Supabase PostgreSQL** (`supabase`, `python-dotenv`)
- **Vanilla HTML/CSS/JS** (zero-build monitoring UI)
- **Render** (free-tier hosting) · **GitHub Actions** (scheduled keep-alive ping)

## API Endpoints

| Route | Method | Description |
| :--- | :--- | :--- |
| `/` | `GET` | Service health check |
| `/stats` | `GET` | Total, allowed, and blocked request counts |
| `/logs` | `GET` | Recent audit log entries |
| `/dashboard` | `GET` | Live security monitoring dashboard |
| `/docs` | `GET` | Interactive FastAPI Swagger documentation |
| `/mcp` | `POST` | Mounted Streamable HTTP MCP endpoint (`/mcp/` also works) |

## Local Setup

1. **Clone and install dependencies**
   ```bash
   git clone [https://github.com/ParthChoudhary77/MCP-Security-Firewall.git](https://github.com/ParthChoudhary77/MCP-Security-Firewall.git)
   cd MCP-Security-Firewall
   uv sync
   ```
2. **Create `.env`**
   ```env
   SUPABASE_URL=[https://your-project-ref.supabase.co](https://your-project-ref.supabase.co)
   SUPABASE_KEY=your-service-role-or-secret-key
   ```
3. **Configure Supabase:** Create the `audit_logs` table and grant least-privilege permissions to `service_role` (`USAGE` on `public`, `SELECT, INSERT` on `public.audit_logs`).
4. **Start the combined server**
   ```bash
   uv run uvicorn api:app --reload --port 8001
   ```
   Open `http://127.0.0.1:8001/dashboard`.
5. **Run the test client** (in a second terminal)
   ```bash
   uv run python test_client.py
   ```
