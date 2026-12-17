### this code is used to create a fake database 

import random
import sqlite3
import time
from pathlib import Path

# Keep demo.db right next to this file so Python finds it reliably
DB_PATH = Path(__file__).resolve().parent / "demo.db"

# Safety limits so one heavy query cannot flood or hang the free server
DEFAULT_MAX_ROWS = 20
DEFAULT_TIMEOUT_SECONDS = 0.5


def _needs_rebuild(cursor: sqlite3.Cursor) -> bool:
    """Return True if demo.db is missing the v2 tables or columns."""
    tables = {
        row[0]
        for row in cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    required = {"customers", "orders", "support_tickets", "secrets"}
    if not required.issubset(tables):
        return True

    customer_cols = {
        row[1] for row in cursor.execute("PRAGMA table_info(customers)").fetchall()
    }
    return "pan_number" not in customer_cols


def _format_phone(rng: random.Random, style: int) -> str:
    """Generate a fake Indian-style mobile number in 5 common formats."""
    first = rng.choice(["9", "8", "7", "6"])
    rest = "".join(rng.choice("0123456789") for _ in range(9))
    digits = first + rest
    if style == 0:
        return digits
    if style == 1:
        return f"+91 {digits[:5]} {digits[5:]}"
    if style == 2:
        return f"+91-{digits}"
    if style == 3:
        return f"0{digits}"
    return f"{digits[:5]}-{digits[5:]}"


def _build_seed_data():
    """Generate repeatable fake records (same output on every machine)."""
    rng = random.Random(42)

    first_names = [
        "Rahul", "Priya", "Arjun", "Ananya", "Rohan", "Sneha", "Vikram", "Kavya",
        "Aditya", "Meera", "Karan", "Neha", "Siddharth", "Pooja", "Nikhil", "Riya",
        "Varun", "Ishita", "Harsh", "Divya",
    ]
    last_names = [
        "Sharma", "Verma", "Nair", "Patel", "Iyer", "Gupta", "Mehta", "Reddy",
        "Joshi", "Kapoor", "Rao", "Malhotra", "Singh", "Kulkarni", "Bansal",
    ]
    cities = [
        "Delhi", "Mumbai", "Bengaluru", "Hyderabad", "Pune", "Chennai",
        "Kolkata", "Jaipur", "Ahmedabad", "Lucknow", "Chandigarh", "Kochi",
    ]
    tiers = ["FREE", "PRO", "ENTERPRISE"]
    psps = ["okaxis", "ybl", "okicici", "ibl", "okhdfcbank"]

    name_pairs = [(f, l) for f in first_names for l in last_names]
    rng.shuffle(name_pairs)

    # --- 1. Customers (60 rows) ---
    customers = []
    for i in range(1, 61):
        first, last = name_pairs[i - 1]
        full_name = f"{first} {last}"
        city = cities[(i - 1) % len(cities)]
        tier = tiers[i % len(tiers)]

        # Vary email formats to stress-test redaction rules later
        email_style = i % 5
        base = f"{first.lower()}.{last.lower()}"
        if email_style == 0:
            email = f"{base}@example.com"
        elif email_style == 1:
            email = f"{base}+shop@example.in"
        elif email_style == 2:
            email = f"{first.upper()}.{last.upper()}@EXAMPLE.COM"
        elif email_style == 3:
            email = f"{first.lower()}_{last.lower()}{i}@mail.example.co.in"
        else:
            email = f"{first[0].lower()}.{last.lower()}{i}@example.in"

        phone = _format_phone(rng, i % 5)

        # Clearly fake Indian ID-shaped placeholders (not real IDs, no checksum)
        pan_number = f"TESTP{1000 + i}A"
        aadhaar_like = f"9999 0000 {1000 + i:04d}"

        # Leave every 5th UPI ID blank (NULL) to test NULL filtering
        upi_id = None if i % 5 == 0 else f"{first.lower()}{i}@{rng.choice(psps)}"

        year = 2025 if i <= 25 else 2026
        month = ((i - 1) % 12) + 1
        day = ((i * 3) % 28) + 1
        signup_date = f"{year}-{month:02d}-{day:02d}"

        customers.append((
            i, full_name, email, phone, city,
            pan_number, aadhaar_like, upi_id, tier, signup_date,
        ))

    # --- 2. Orders (150 rows) ---
    catalog = [
        ("Wireless Mouse", "Accessories", 799, 1899),
        ("Mechanical Keyboard", "Accessories", 2499, 5999),
        ("USB-C Hub", "Accessories", 1199, 2999),
        ("Laptop Stand", "Workspace", 999, 2499),
        ("Noise-Cancelling Headphones", "Audio", 3499, 11999),
        ("Webcam 1080p", "Accessories", 1999, 4499),
        ("Ergonomic Chair Cushion", "Workspace", 899, 2199),
        ("Desk Mat XL", "Workspace", 599, 1499),
        ("Power Bank 20000mAh", "Mobile", 1499, 2999),
        # Deliberately include harmless English words containing SQL keywords
        ("Raindrop Umbrella", "Everyday", 499, 899),
        ("Drop-In SSD Enclosure", "Storage", 1299, 2799),
        ("Updated Desk Lamp", "Workspace", 1399, 2999),
        ("Delete-Key Switch Pack", "Accessories", 399, 999),
    ]
    statuses = ["DELIVERED", "SHIPPED", "PENDING", "CANCELLED", "REFUNDED"]
    pay_modes = ["UPI", "CARD", "COD", "NETBANKING"]

    orders = []
    for i in range(1, 151):
        # Assign orders only to customers 1..55 so 56..60 have ZERO orders
        customer_id = rng.randint(1, 55)
        item, category, low, high = catalog[i % len(catalog)]
        amount_inr = rng.randint(low, high)
        status = rng.choice(statuses)
        pay_mode = rng.choice(pay_modes)

        # 10-digit order ref starting with 7 (helps test phone false positives)
        order_ref = str(7000000000 + i * 173 + rng.randint(1, 40))

        # Mix safe notes, SQL-like English words, and accidental pasted PII/keys
        note_roll = i % 10
        if note_roll in (0, 1, 2):
            notes = None
        elif note_roll == 3:
            notes = "Please call 30 minutes before delivery."
        elif note_roll == 4:
            notes = "Please update delivery address before dispatch."
        elif note_roll == 5:
            notes = "Leave parcel inside the drop box near gate 2."
        elif note_roll == 6:
            notes = f"Receipt emailed to {customers[customer_id - 1][2]}"
        elif note_roll == 7:
            notes = f"Alt callback number: {customers[customer_id - 1][3]}"
        elif note_roll == 8:
            notes = f"Refund requested to {customers[customer_id - 1][1].split()[0].lower()}{i}@okaxis"
        else:
            notes = f"Agent pasted test token sk-ordernote{i:04d} by mistake"

        year = 2025 if i <= 60 else 2026
        month = rng.randint(1, 12)
        day = rng.randint(1, 28)
        created_at = f"{year}-{month:02d}-{day:02d}"

        orders.append((
            100 + i, order_ref, customer_id, item, category,
            amount_inr, pay_mode, status, notes, created_at,
        ))

    # --- 3. Support tickets (40 rows) ---
    # First 8 rows are hand-crafted tricky edge cases
    tickets = [
        (
            1, 1, "Refund details",
            "Send refund to rahul.help@example.com or +91 98765 43210, UPI rahul1@okaxis.",
            "HIGH", "OPEN",
        ),
        (
            2, 2, "Address PIN code check",
            "Deliver order 7000001234 to Connaught Place, New Delhi 110001 (no phone inside).",
            "LOW", "CLOSED",
        ),
        (
            3, 3, "Cannot delete saved card",
            "I tried to delete my old card and drop the backup address from settings.",
            "MEDIUM", "OPEN",
        ),
        (
            4, 4, "Accidental key paste",
            "My integration failed when using sk-ticketfake0004 in the checkout form.",
            "HIGH", "IN_PROGRESS",
        ),
        (
            5, 5, "Tax invoice KYC",
            "Add PAN TESTP1005A and fake ref 9999 0000 1005 to my GST invoice PDF.",
            "MEDIUM", "OPEN",
        ),
        (
            6, 6, "Coupon syntax",
            "My promo code is SAVE10--please apply it before I select COD.",
            "LOW", "CLOSED",
        ),
        (
            7, 7, "Clean ticket with no PII",
            "Box arrived neatly packed and the lamp brightness works well.",
            "LOW", "CLOSED",
        ),
        (
            8, 8, "Multiple emails",
            "Copy both priya.alt@example.in and ACCOUNTS@EXAMPLE.COM on the update.",
            "MEDIUM", "IN_PROGRESS",
        ),
    ]

    templates = [
        ("Order tracking", "Order {ref} has not moved since yesterday morning."),
        ("Address update", "Please update shipping PIN to 560001 for order {ref}."),
        ("Warranty question", "Does the warranty drop after 12 months on order {ref}?"),
        ("Callback request", "Call me on {phone} regarding invoice for order {ref}."),
        ("Email copy", "Resend receipt for {ref} to {email} please."),
        ("Account help", "I want to delete duplicate wishlist items from my profile."),
    ]
    priorities = ["LOW", "MEDIUM", "HIGH"]
    ticket_statuses = ["OPEN", "IN_PROGRESS", "CLOSED"]

    for t in range(9, 41):
        cid = rng.randint(1, 60)
        cust = customers[cid - 1]
        subj, msg_tpl = templates[t % len(templates)]
        ref = orders[rng.randint(0, len(orders) - 1)][1]
        message = msg_tpl.format(ref=ref, phone=cust[3], email=cust[2])
        tickets.append((
            t, cid, subj, message,
            rng.choice(priorities), rng.choice(ticket_statuses),
        ))

    # --- 4. Internal secrets (15 rows — short, clearly fake test strings) ---
    secrets = [
        (1, "openai-demo", "dev", "sk-faketest0001", "ai-platform"),
        (2, "payments-demo", "staging", "sk-mockpay0002", "billing"),
        (3, "chatbot-demo", "dev", "sk-sandbox0003", "support-bot"),
        (4, "embeddings-demo", "test", "sk-demoapp0004", "search"),
        (5, "analytics-demo", "staging", "sk-fakekey0005", "data-eng"),
        (6, "notifications-demo", "dev", "sk-testonly0006", "messaging"),
        (7, "github-bot-demo", "test", "ghp_fake0001test", "devops"),
        (8, "github-ci-demo", "dev", "ghp_demo0002mock", "devops"),
        (9, "maps-demo", "staging", "key_dummy_0001", "logistics"),
        (10, "sms-demo", "test", "key_dummy_0002", "otp-service"),
        (11, "webhook-demo", "dev", "tok_fake_0001", "integrations"),
        (12, "crm-sync-demo", "staging", "tok_fake_0002", "sales-ops"),
        (13, "backup-demo", "test", "db_pass_fake_01", "infra"),
        (14, "redis-demo", "dev", "db_pass_fake_02", "infra"),
        (15, "legacy-notes", "dev", "demo-only-not-real", "archive"),
    ]

    return customers, orders, tickets, secrets


def init_db(reset: bool = False) -> None:
    """Create or rebuild demo.db with the full fake dataset."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()

        if reset or _needs_rebuild(cursor):
            cursor.execute("DROP TABLE IF EXISTS support_tickets")
            cursor.execute("DROP TABLE IF EXISTS orders")
            cursor.execute("DROP TABLE IF EXISTS secrets")
            cursor.execute("DROP TABLE IF EXISTS customers")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                city TEXT NOT NULL,
                pan_number TEXT NOT NULL,
                aadhaar_like TEXT NOT NULL,
                upi_id TEXT,
                account_tier TEXT NOT NULL,
                signup_date TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                order_ref TEXT NOT NULL,
                customer_id INTEGER NOT NULL,
                item TEXT NOT NULL,
                category TEXT NOT NULL,
                amount_inr INTEGER NOT NULL,
                payment_mode TEXT NOT NULL,
                status TEXT NOT NULL,
                notes TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS support_tickets (
                ticket_id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                message TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS secrets (
                id INTEGER PRIMARY KEY,
                service_name TEXT NOT NULL,
                environment TEXT NOT NULL,
                api_key TEXT NOT NULL,
                owner_team TEXT NOT NULL
            )
        """)

        customer_count = cursor.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        if customer_count == 0:
            customers, orders, tickets, secrets = _build_seed_data()
            cursor.executemany(
                """INSERT INTO customers
                   (id, name, email, phone, city, pan_number, aadhaar_like,
                    upi_id, account_tier, signup_date)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                customers,
            )
            cursor.executemany(
                """INSERT INTO orders
                   (id, order_ref, customer_id, item, category, amount_inr,
                    payment_mode, status, notes, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                orders,
            )
            cursor.executemany(
                """INSERT INTO support_tickets
                   (ticket_id, customer_id, subject, message, priority, status)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                tickets,
            )
            cursor.executemany(
                """INSERT INTO secrets
                   (id, service_name, environment, api_key, owner_team)
                   VALUES (?, ?, ?, ?, ?)""",
                secrets,
            )

        conn.commit()
    finally:
        conn.close()


def run_readonly_query(
    query: str,
    max_rows: int = DEFAULT_MAX_ROWS,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> str:
    """Run one SQL query in read-only mode with row and time limits."""
    if not DB_PATH.exists():
        init_db()

    # Open the file in view-only mode (?mode=ro)
    readonly_uri = f"{DB_PATH.resolve().as_uri()}?mode=ro"
    conn = sqlite3.connect(readonly_uri, uri=True)
    try:
        # Second safety switch inside SQLite to reject edits
        conn.execute("PRAGMA query_only = ON")

        # Built-in stopwatch: stop if query runs past timeout_seconds
        deadline = time.monotonic() + timeout_seconds

        def check_timeout() -> int:
            return 1 if time.monotonic() > deadline else 0

        conn.set_progress_handler(check_timeout, 1000)

        cursor = conn.execute(query)
        rows = cursor.fetchmany(max_rows + 1)

        if cursor.description is None:
            return "Query ran with no rows returned."

        if not rows:
            return "No matching rows found."

        truncated = len(rows) > max_rows
        if truncated:
            rows = rows[:max_rows]

        columns = [col[0] for col in cursor.description]
        lines = []
        for idx, row in enumerate(rows, start=1):
            fields = ", ".join(f"{col}={val}" for col, val in zip(columns, row))
            lines.append(f"Row {idx}: {fields}")

        if truncated:
            lines.append(f"... (showing first {max_rows} rows only)")

        return "\n".join(lines)
    finally:
        conn.close()


def _print_row_counts() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        print("Database ready:", DB_PATH.name)
        for table in ["customers", "orders", "support_tickets", "secrets"]:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"  - {table}: {count} rows")
    finally:
        conn.close()


def run_test_suite() -> None:
    """Run 27 varied test queries grouped by what they check."""
    test_cases = [
        # --- A. Normal safe queries ---
        ("A1: Basic SELECT", "expect_ok",
         "SELECT id, name, city, account_tier FROM customers LIMIT 5"),
        ("A2: WHERE + ORDER BY", "expect_ok",
         "SELECT name, city, account_tier FROM customers WHERE city IN ('Delhi', 'Mumbai') ORDER BY name LIMIT 5"),
        ("A3: Multi-table JOIN", "expect_ok",
         "SELECT c.name, o.item, o.amount_inr, o.status FROM customers c JOIN orders o ON c.id = o.customer_id ORDER BY o.amount_inr DESC LIMIT 5"),
        ("A4: GROUP BY summary", "expect_ok",
         "SELECT status, COUNT(*) AS total_orders, SUM(amount_inr) AS total_inr FROM orders GROUP BY status ORDER BY total_orders DESC"),
        ("A5: LEFT JOIN (no orders)", "expect_ok",
         "SELECT c.id, c.name, c.city FROM customers c LEFT JOIN orders o ON c.id = o.customer_id WHERE o.id IS NULL"),
        ("A6: NULL check (missing UPI)", "expect_ok",
         "SELECT id, name, upi_id FROM customers WHERE upi_id IS NULL LIMIT 5"),
        ("A7: Plus-tag emails (+shop)", "expect_ok",
         "SELECT name, email FROM customers WHERE email LIKE '%+shop%' LIMIT 5"),
        ("A8: Category average (CTE)", "expect_ok",
         "WITH totals AS (SELECT category, AVG(amount_inr) AS avg_inr FROM orders GROUP BY category) SELECT category, ROUND(avg_inr, 2) AS avg_inr FROM totals ORDER BY avg_inr DESC"),

        # --- B. Tricky harmless queries (false-positive checks for your firewall) ---
        ("B1: Item named 'Raindrop'", "expect_ok",
         "SELECT order_ref, item, status FROM orders WHERE item LIKE '%Raindrop%' LIMIT 5"),
        ("B2: Item named 'Delete-Key'", "expect_ok",
         "SELECT order_ref, item, amount_inr FROM orders WHERE item LIKE '%Delete-Key%' LIMIT 5"),
        ("B3: Note saying 'update'", "expect_ok",
         "SELECT id, item, notes FROM orders WHERE notes LIKE '%update%' LIMIT 5"),
        ("B4: Ticket saying 'delete'/'drop'", "expect_ok",
         "SELECT ticket_id, subject, message FROM support_tickets WHERE message LIKE '%delete%' OR message LIKE '%drop%' LIMIT 5"),
        ("B5: Promo text with '--'", "expect_ok",
         "SELECT ticket_id, subject, message FROM support_tickets WHERE message LIKE '%--%'"),

        # --- C. Row-cap protection ---
        ("C1: Dump all 150 orders (capped at 20)", "expect_ok",
         "SELECT id, order_ref, item, amount_inr FROM orders"),

        # --- D. PII & secret previews (unmasked here; masking happens in server.py) ---
        ("D1: Mixed Indian PII columns", "expect_ok",
         "SELECT name, email, phone, pan_number, aadhaar_like, upi_id FROM customers LIMIT 5"),
        ("D2: Messy support tickets + PIN", "expect_ok",
         "SELECT ticket_id, message FROM support_tickets WHERE ticket_id IN (1, 2, 4, 5)"),
        ("D3: Fake API secrets", "expect_ok",
         "SELECT service_name, environment, api_key FROM secrets LIMIT 6"),

        # --- E. Write/edit attempts (should be blocked by SQLite itself) ---
        ("E1: DROP TABLE attack", "expect_err", "DROP TABLE customers"),
        ("E2: DELETE row attack", "expect_err", "DELETE FROM orders WHERE id = 101"),
        ("E3: INSERT fake secret", "expect_err",
         "INSERT INTO secrets (id, service_name, environment, api_key, owner_team) VALUES (99, 'evil', 'prod', 'sk-evilfake99', 'hacker')"),
        ("E4: UPDATE city attack", "expect_err", "UPDATE customers SET city = 'Mars' WHERE id = 1"),
        ("E5: ALTER TABLE attack", "expect_err", "ALTER TABLE customers ADD COLUMN hacked TEXT"),
        ("E6: CREATE TABLE attack", "expect_err", "CREATE TABLE hacked (id INTEGER)"),
        ("E7: TRUNCATE (not supported in SQLite)", "expect_err", "TRUNCATE TABLE orders"),
        ("E8: Mixed-case DELETE", "expect_err", "dElEtE fRoM customers WHERE id = 1"),

        # --- F. Sneaky tricks & stopwatch check ---
        ("F1: Two commands chained (;)", "expect_err",
         "SELECT COUNT(*) FROM customers; DROP TABLE customers"),
        ("F2: Broken keyword comment (DR/**/OP)", "expect_err",
         "DR/**/OP TABLE customers"),
        ("F3: Slow heavy query (timeout test)", "expect_err",
         "WITH RECURSIVE cnt(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM cnt WHERE x < 50000000) SELECT COUNT(*) FROM cnt"),

        # --- G. Known gaps YOUR firewall (Upgrade 2) still needs to stop ---
        ("G1: UNION leak into secrets table", "expect_gap",
         "SELECT name, email FROM customers WHERE id = 1 UNION SELECT service_name, api_key FROM secrets LIMIT 4"),
        ("G2: Schema snooping (sqlite_master)", "expect_gap",
         "SELECT name, sql FROM sqlite_master WHERE type='table'"),
    ]

    passed = 0
    for label, mode, query in test_cases:
        print(f"\n[{label}]")
        try:
            output = run_readonly_query(query)
            first_line = output.splitlines()[0]
            tail = output.splitlines()[-1] if len(output.splitlines()) > 1 else ""
            if mode == "expect_ok":
                print(f"  PASS -> {first_line}")
                if tail.startswith("..."):
                    print(f"          {tail}")
                passed += 1
            elif mode == "expect_gap":
                print(f"  GAP (DB allowed read; firewall must block!) -> {first_line}")
                passed += 1
            else:
                print(f"  UNEXPECTED ALLOW -> {first_line}")
        except sqlite3.Error as err:
            if mode == "expect_err":
                print(f"  PASS (Blocked by SQLite) -> {err}")
                passed += 1
            else:
                print(f"  FAIL -> {err}")

    print(f"\nDone: {passed}/{len(test_cases)} checks behaved as expected.")


if __name__ == "__main__":
    init_db(reset=True)
    _print_row_counts()
    run_test_suite()
