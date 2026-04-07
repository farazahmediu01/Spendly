import sqlite3
from datetime import datetime

DB_PATH = "expenses.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id TEXT PRIMARY KEY,
            date TEXT NOT NULL,
            vendor TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT DEFAULT 'PKR',
            category TEXT DEFAULT 'Miscellaneous',
            payment_method TEXT DEFAULT 'Unknown',
            items TEXT,
            input_type TEXT DEFAULT 'text',
            notes TEXT,
            week_number INTEGER,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def get_week_number(d: datetime) -> int:
    return d.isocalendar()[1]


def generate_id() -> str:
    now = datetime.now()
    return f"EXP-{now.strftime('%Y%m%d')}-{str(int(now.timestamp()))[-4:]}"


def execute_query(sql: str) -> list[dict]:
    """Execute a SELECT query and return results as list of dicts."""
    conn = get_connection()
    try:
        rows = conn.execute(sql).fetchall()
        return [dict(r) for r in rows]
    except Exception as e:
        return [{"error": str(e)}]
    finally:
        conn.close()


def insert_expense(data: dict, input_type: str = "text") -> str:
    now = datetime.now()
    expense_id = generate_id()

    valid_categories = [
        "Food & Dining", "Transportation", "Shopping",
        "Bills & Utilities", "Entertainment", "Health & Medical",
        "Education", "Groceries", "Office Supplies", "Miscellaneous"
    ]

    category = data.get("category", "Miscellaneous")
    if category not in valid_categories:
        category = "Miscellaneous"

    amount = 0
    try:
        amount = float(data.get("amount", 0))
    except (ValueError, TypeError):
        amount = 0

    date = data.get("date", now.strftime("%Y-%m-%d"))

    conn = get_connection()
    conn.execute("""
        INSERT INTO expenses (id, date, vendor, amount, currency, category,
                              payment_method, items, input_type, notes,
                              week_number, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        expense_id,
        date,
        data.get("vendor", "Unknown"),
        amount,
        data.get("currency", "PKR"),
        category,
        data.get("payment_method", "Unknown"),
        data.get("items", ""),
        input_type,
        data.get("notes", ""),
        get_week_number(now),
        now.isoformat()
    ))
    conn.commit()
    conn.close()

    return expense_id


def get_recent_expenses(limit: int = 10) -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM expenses ORDER BY timestamp DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_last_expense() -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM expenses ORDER BY timestamp DESC LIMIT 1"
    ).fetchone()

    if row:
        conn.execute("DELETE FROM expenses WHERE id = ?", (row["id"],))
        conn.commit()
        result = dict(row)
    else:
        result = None

    conn.close()
    return result
