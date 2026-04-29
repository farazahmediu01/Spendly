import os
import aiosqlite
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")


def get_week_number(d: datetime) -> int:
    return d.isocalendar()[1]


def generate_id() -> str:
    now = datetime.now()
    return f"EXP-{now.strftime('%Y%m%d')}-{str(int(now.timestamp()))[-4:]}"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id TEXT PRIMARY KEY,
                user_phone TEXT NOT NULL,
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
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_user_phone ON expenses(user_phone)"
        )
        await db.commit()


async def insert_expense(data: dict, user_phone: str, input_type: str = "text") -> str:
    now = datetime.now()
    expense_id = generate_id()

    valid_categories = [
        "Food & Dining", "Transportation", "Shopping",
        "Bills & Utilities", "Entertainment", "Health & Medical",
        "Education", "Groceries", "Office Supplies", "Miscellaneous",
    ]

    category = data.get("category", "Miscellaneous")
    if category not in valid_categories:
        category = "Miscellaneous"

    try:
        amount = float(data.get("amount", 0))
    except (ValueError, TypeError):
        amount = 0

    date = data.get("date", now.strftime("%Y-%m-%d"))

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO expenses (id, user_phone, date, vendor, amount, currency,
                                  category, payment_method, items, input_type,
                                  notes, week_number, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                expense_id,
                user_phone,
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
                now.isoformat(),
            ),
        )
        await db.commit()

    return expense_id


async def get_recent_expenses(user_phone: str, limit: int = 10) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM expenses WHERE user_phone = ? ORDER BY timestamp DESC LIMIT ?",
            (user_phone, limit),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def delete_last_expense(user_phone: str) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM expenses WHERE user_phone = ? ORDER BY timestamp DESC LIMIT 1",
            (user_phone,),
        )
        row = await cursor.fetchone()

        if row:
            await db.execute("DELETE FROM expenses WHERE id = ?", (row["id"],))
            await db.commit()
            return dict(row)

        return None


async def execute_query(sql: str) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        try:
            cursor = await db.execute(sql)
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]
        except Exception as e:
            return [{"error": str(e)}]
