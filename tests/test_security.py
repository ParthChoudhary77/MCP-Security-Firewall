import sqlite3
import pytest
from database import init_db,run_readonly_query
from firewall import check_sql_safety , mask_sensitive_data

def setup_module() -> None:
   """Ensure demo.db exists before tests run (helpful on a fresh GitHub runner)."""
   init_db()


ALLOWED_QUERIES = [
    "SELECT id, name FROM customers LIMIT 5",
    "SELECT c.name, o.item FROM customers c JOIN orders o ON c.id = o.customer_id LIMIT 3",
    "WITH totals AS (SELECT category, AVG(amount_inr) AS avg_inr FROM orders GROUP BY category) SELECT category, ROUND(avg_inr, 2) FROM totals",
    "SELECT order_ref, item FROM orders WHERE item LIKE '%Delete-Key%'",
    "SELECT ticket_id, message FROM support_tickets WHERE message LIKE '%--%'",
    "SELECT name FROM customers LIMIT 2;",
]

BLOCKED_QUERIES = [
    "DROP TABLE customers",
    "INSERT INTO secrets VALUES (99, 'x', 'y', 'sk-evil9999', 'z')",
    "UPDATE customers SET city = 'Mars' WHERE id = 1",
    "DELETE FROM orders WHERE id = 101",
    "SELECT COUNT(*) FROM customers; DROP TABLE customers",
    "DR/**/OP TABLE customers",
    "SELECT name, email FROM customers UNION SELECT service_name, api_key FROM secrets",
    "SELECT * FROM (SELECT service_name, api_key FROM secrets)",
    "SELECT * FROM secrets AS customers",
    "WITH customers AS (SELECT * FROM secrets) SELECT * FROM customers",
    "SELECT name, sql FROM sqlite_master WHERE type='table'",
    "PRAGMA table_info(customers)",
    "   ",
]

MASKING_CASES = [
    ("Send to rahul.help@example.com.", "Send to [REDACTED_EMAIL]."),
    ("UPI rahul1@okaxis please", "UPI [REDACTED_UPI] please"),
    ("PAN TESTP1005A ok", "PAN [REDACTED_PAN] ok"),
    ("Key sk-faketest0001 leaked", "Key [REDACTED_API_KEY] leaked"),
    ("Token ghp_fake0001test leaked", "Token [REDACTED_API_KEY] leaked"),
    ("Pass db_pass_fake_01 leaked", "Pass [REDACTED_API_KEY] leaked"),
    ("Call +91 98765 43210 now", "Call [REDACTED_PHONE] now"),
    ("Call 09876543210 now", "Call [REDACTED_PHONE] now"),
    ("Call 98765-43210 now", "Call [REDACTED_PHONE] now"),
    ("order_ref=7000001234 shipped", "order_ref=7000001234 shipped"),
    ("New Delhi 110001", "New Delhi 110001"),
]


@pytest.mark.parametrize("query",ALLOWED_QUERIES)
def test_allowed_sql(query: str)-> None:
    ok, _ = check_sql_safety(query)
    assert ok is True


@pytest.mark.parametrize("query",BLOCKED_QUERIES)
def test_blocked_sql(query: str) -> None:
    ok, reason = check_sql_safety(query)
    assert ok is False
    assert reason.startswith("BLOCKED by Firewall:")

@pytest.mark.parametrize("raw,expected", MASKING_CASES)
def test_masking_rules(raw: str, expected: str) -> None:
    assert mask_sensitive_data(raw) == expected

def test_aadhaar_like_column_is_masked()->None:
    raw_row = run_readonly_query("SELECT aadhaar_like FROM customers LIMIT 1")
    raw_value = raw_row.split("adhaar_like",1)[1].strip()
    masked = mask_sensitive_data(raw_row)
    assert "[REDACTED_AADHAAR]" in masked
    assert raw_value not in masked


def test_db_row_counts() -> None:
    expected = {
        "customers": 60,
        "orders": 150,
        "support_tickets": 40,
        "secrets": 15,
    }
    for table, count in expected.items():
        row = run_readonly_query(f"SELECT COUNT(*) AS c FROM {table}")
        assert row == f"Row 1: c={count}"


@pytest.mark.parametrize(
    "query",
    [
        "INSERT INTO secrets VALUES (99,'x','y','sk-evil9999','z')",
        "DROP TABLE customers",
    ],
) 

def test_db_blocks_direct_writes(query: str) -> None:
    with pytest.raises(sqlite3.Error):
        run_readonly_query(query)

def test_db_enforces_row_cap() -> None:
    output = run_readonly_query("SELECT id FROM orders")
    lines = output.splitlines()
    assert len(lines) == 21
    assert "showing first 20 rows only" in lines[-1]

def test_db_enforces_timeout() -> None:
    slow_query = (
        "WITH RECURSIVE cnt(x) AS ("
        "SELECT 1 UNION ALL SELECT x + 1 FROM cnt WHERE x < 50000000"
        ") SELECT COUNT(*) FROM cnt"
    )
    with pytest.raises(sqlite3.OperationalError):
        run_readonly_query(slow_query)        


