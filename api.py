from fastapi import FastAPI , HTTPException
from fastapi.middleware.cors import CORSMiddleware
from logger import supabase
from pathlib import Path
from fastapi.responses import FileResponse
from server import mcp

mcp_app = mcp.http_app(path="/") #Turns your FastMCP server into an ASGI sub-app (mcp_app), passes its lifecycle hook (lifespan=mcp_app.lifespan) into FastAPI, and mounts it at /mcp

app = FastAPI(
    title="MCP Security Firewall API",
    lifespan=mcp_app.lifespan,
)
#Why we're using it: Passing mcp_app.lifespan is required for FastMCP's Streamable HTTP session manager to initialise properly; without it, tool calls fail at runtime. Removing the old wildcard allow_origins=["*"] middleware also tightens production security since /dashboard is served from the same origin. (Tip: keep CORS only if a separate frontend domain needs to call your API.)

app.mount("/mcp", mcp_app)
# Allow a frontend dashboard on another port/domain to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods = ["GET"],
    allow_headers = ["*"],
)

@app.get("/") # this is used to check whether our api is running and responding to requests
def health_check():
    """Simple check to confirm the API is running."""
    return {"status": "ok" , "service":"MCP Security Firewall API"}

@app.get("/logs")
def get_logs(limit: int =50):
    """return the latest firewall audit logs from supabase."""
    if supabase is None :
        raise HTTPException(
            status_code = 503,
            detail ="Supabase is not configured . Check your .env file .",
        )    

    safe_limit = max(1,min(limit,200))
    try:
        response = (
            supabase.table("audit_logs") # used to access the table from supabase
            .select("id, created_at, tool_name, query_text, status, reason") #select the columns
            .order("created_at", desc=True) # ordering the data
            .limit(safe_limit)
            .execute()     # final execution 
        )
        return {"count": len(response.data),"logs":response.data}
    except Exception as e:
        raise HTTPException(status_code = 500 , detail = f"Could not fetch logs : {e}")

@app.get("/stats")
def get_stats():
      """Return total, allowed, and blocked counts for the dashboard."""
      if supabase is None:
        raise  HTTPException(
            status_code = 503,
            detail = "Supabase is not configured . Check your .env file.",
        )           

      try:
        total_resp = supabase.table("audit_logs").select("id",count = "exact").execute()
        allowed_resp = (
            supabase.table("audit_logs")
            .select("id", count="exact")
            .eq("status", "ALLOWED")
            .execute()
        )
        blocked_resp = (
            supabase.table("audit_logs")
            .select("id", count="exact")
            .eq("status", "BLOCKED")
            .execute()
        )
        return {
            "total": total_resp.count or 0 , 
            "allowed" : allowed_resp.count or 0 , 
            "blocked" : blocked_resp.count or 0 ,
        }    
      except Exception as e :   
        raise HTTPException(status_code = 500,detail=f"Could not fetch stats: {e}")   

DASHBOARD_PATH = Path(__file__).resolve().parent / "index.html"

@app.get("/dashboard", include_in_schema=False)
def dashboard():
    """Serve the live firewall monitoring dashboard."""
    if not DASHBOARD_PATH.exists():
        raise HTTPException(status_code=404, detail="index.html not found.")
    return FileResponse(DASHBOARD_PATH)
