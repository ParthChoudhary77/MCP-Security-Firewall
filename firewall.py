import re
import sqlglot
from sqlglot import exp 
from sqlglot.errors import ParseError


# Guest list: ONLY these tables are allowed.
# 'secrets' and SQLite internal tables like 'sqlite_master' are left off
ALLOWED_TABLES = {"customers","orders","support_tickets"}


# Extra check: block write/admin pieces even if tucked inside a query
FORBIDDEN_NODES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Create,
    exp.Alter,
    exp.Pragma,
)


def check_sql_safety(query:str) -> tuple[bool,str]:
    if not query or not query.strip():
        return( False , "BLOCKED by Firewall : Query is empty.")

     # 1. Read the text using SQLite grammar rules (ignore empty trailing ';')
    try:
        statements = [
            stmt
            for stmt in sqlglot.parse(query , read ="sqlite")
            if stmt is not None 
        ]

    except ParseError:
        # Generic message so a broken query doesn't repeat pasted secrets
        return False , "BLOCKED by Firewall : Invalid or unreadable SQL syntax"    

     # 2. Allow strictly 1 command (blocks "SELECT ...; DROP TABLE ...")
    if len(statements) != 1:
       return (
            False,
            f"BLOCKED by Firewall: Only 1 SQL statement is allowed (got {len(statements)}).",
        )

    tree = statements[0]   
     
      # 3. Main command must be SELECT (blocks DROP, INSERT, UPDATE, UNION, PRAGMA)
    if not isinstance(tree , exp.Select):
        stmt_type = type(tree).__name__.upper()
        return (
            False, 
            f"BLOCKED by Firewall: Only SELECT queries are allowed (got {stmt_type})."
        )

     # 4. Walk every nested part to confirm no write/admin command is hiding inside

    for node in tree.find_all(FORBIDDEN_NODES):
        cmd_name = type(node).__name__.upper()
        return (
            False,
            f"BLOCKED by Firewall : Disallowed SQL command '{cmd_name}' found inside query .",
            
        )

    #Record temporary nickname tables created with WITH ... AS (...)
    #so harmless helper names like "totals" aren't flagged as unknown tables

    cte_names = {
        cte.alias_or_name.lower()
        for cte in tree.find_all(exp.CTE)
        if cte.alias_or_name
    }

    # 6. Check every real table touched anywhere (including subqueries and WITH blocks)
    for table in tree.find_all(exp.Table):
        if not isinstance(table.this , exp.Identifier):
            return False,"BLOCKED by Firewall : Unsupported table reference."

        catalog_prefix = (table.catalog or "").lower()
        db_prefix = (table.db or "").lower()
        table_name = table.name.lower()

        #block tricks pointing at another attatched database file
        if catalog_prefix or (db_prefix and db_prefix != "main"):
            return(
                False,
                "BLOCKED by Firewall : Accessing external databases is not allowed.",
            )  

         
        # Skip temporary WITH nicknames (only when no database prefix is used)
        if not db_prefix and table_name in cte_names:
            continue

        if table_name not in ALLOWED_TABLES:
            return (
                False,
                f"BLOCKED by Firewall: Access to table '{table_name}' is not allowed.",

            )   

    return True,"Safe"        

 # --- PII & secret masking (same as Upgrade 1) ---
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
# Skip numbers right after "order_ref=" or "order " so order IDs stay readable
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