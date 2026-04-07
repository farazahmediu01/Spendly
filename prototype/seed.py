"""
Run this once to populate the database with realistic sample data.
Usage: uv run python seed.py
"""
from database import init_db, get_connection, get_week_number, generate_id
from datetime import datetime, timedelta

init_db()

today = datetime.now()

expenses = [
    # --- This week ---
    {"vendor": "KFC",            "amount": 1850, "category": "Food & Dining",     "days_ago": 0,  "payment_method": "Card",    "items": "Zinger burger, fries, drink"},
    {"vendor": "Careem",         "amount": 420,  "category": "Transportation",    "days_ago": 0,  "payment_method": "Online",  "items": None},
    {"vendor": "Imtiaz Store",   "amount": 3200, "category": "Groceries",         "days_ago": 1,  "payment_method": "Cash",    "items": "Milk, eggs, vegetables, bread"},
    {"vendor": "Netflix",        "amount": 1100, "category": "Entertainment",     "days_ago": 1,  "payment_method": "Card",    "items": None},
    {"vendor": "PSO",            "amount": 5000, "category": "Transportation",    "days_ago": 2,  "payment_method": "Cash",    "items": "Petrol full tank"},
    {"vendor": "Hardees",        "amount": 2100, "category": "Food & Dining",     "days_ago": 2,  "payment_method": "Card",    "items": "Burger, milkshake"},
    {"vendor": "LUMS Canteen",   "amount": 650,  "category": "Food & Dining",     "days_ago": 3,  "payment_method": "Cash",    "items": "Lunch"},
    {"vendor": "Daraz",          "amount": 4500, "category": "Shopping",          "days_ago": 3,  "payment_method": "Online",  "items": "Phone case, charger"},
    {"vendor": "Uber",           "amount": 380,  "category": "Transportation",    "days_ago": 4,  "payment_method": "Online",  "items": None},
    {"vendor": "LESCO",          "amount": 6800, "category": "Bills & Utilities", "days_ago": 4,  "payment_method": "Online",  "items": "Electricity bill"},

    # --- Last week ---
    {"vendor": "McDonald's",     "amount": 1650, "category": "Food & Dining",     "days_ago": 7,  "payment_method": "Card",    "items": "Big Mac meal"},
    {"vendor": "Shell",          "amount": 4800, "category": "Transportation",    "days_ago": 7,  "payment_method": "Cash",    "items": "Petrol"},
    {"vendor": "Metro Cash",     "amount": 7200, "category": "Groceries",         "days_ago": 8,  "payment_method": "Card",    "items": "Monthly groceries"},
    {"vendor": "Cinepax",        "amount": 2400, "category": "Entertainment",     "days_ago": 9,  "payment_method": "Card",    "items": "2 movie tickets"},
    {"vendor": "Careem",         "amount": 550,  "category": "Transportation",    "days_ago": 9,  "payment_method": "Online",  "items": None},
    {"vendor": "Pharmacy Plus",  "amount": 1800, "category": "Health & Medical",  "days_ago": 10, "payment_method": "Cash",    "items": "Medicine"},
    {"vendor": "Starbucks",      "amount": 980,  "category": "Food & Dining",     "days_ago": 10, "payment_method": "Card",    "items": "Latte, muffin"},
    {"vendor": "Jazz",           "amount": 500,  "category": "Bills & Utilities", "days_ago": 11, "payment_method": "Online",  "items": "Mobile recharge"},
    {"vendor": "Khaadi",         "amount": 8500, "category": "Shopping",          "days_ago": 11, "payment_method": "Card",    "items": "Kurta, dupatta"},
    {"vendor": "Burger Lab",     "amount": 2800, "category": "Food & Dining",     "days_ago": 13, "payment_method": "Card",    "items": "2x smash burgers"},

    # --- 2 weeks ago ---
    {"vendor": "Total PARCO",    "amount": 5200, "category": "Transportation",    "days_ago": 15, "payment_method": "Cash",    "items": "Petrol"},
    {"vendor": "Agha's",         "amount": 2100, "category": "Groceries",         "days_ago": 15, "payment_method": "Cash",    "items": "Fruits, vegetables"},
    {"vendor": "Spotify",        "amount": 350,  "category": "Entertainment",     "days_ago": 16, "payment_method": "Card",    "items": None},
    {"vendor": "Cafe Aylanto",   "amount": 4200, "category": "Food & Dining",     "days_ago": 17, "payment_method": "Card",    "items": "Dinner for 2"},
    {"vendor": "Shaukat Khanum", "amount": 3500, "category": "Health & Medical",  "days_ago": 18, "payment_method": "Cash",    "items": "Lab tests"},
    {"vendor": "Uber",           "amount": 460,  "category": "Transportation",    "days_ago": 19, "payment_method": "Online",  "items": None},
    {"vendor": "Amazon.pk",      "amount": 12000,"category": "Shopping",          "days_ago": 20, "payment_method": "Card",    "items": "Headphones"},
    {"vendor": "PTCL",           "amount": 1800, "category": "Bills & Utilities", "days_ago": 21, "payment_method": "Online",  "items": "Internet bill"},
    {"vendor": "Bookish Jinnah", "amount": 2200, "category": "Education",         "days_ago": 22, "payment_method": "Cash",    "items": "3 books"},
    {"vendor": "Pizza Hut",      "amount": 3100, "category": "Food & Dining",     "days_ago": 22, "payment_method": "Card",    "items": "Large pizza, sides"},
]

conn = get_connection()
inserted = 0

for exp in expenses:
    expense_date = today - timedelta(days=exp["days_ago"])
    expense_id = generate_id()

    conn.execute("""
        INSERT OR IGNORE INTO expenses
        (id, date, vendor, amount, currency, category, payment_method, items, input_type, notes, week_number, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        expense_id,
        expense_date.strftime("%Y-%m-%d"),
        exp["vendor"],
        exp["amount"],
        "PKR",
        exp["category"],
        exp["payment_method"],
        exp.get("items", ""),
        "text",
        "",
        get_week_number(expense_date),
        expense_date.isoformat(),
    ))
    inserted += 1

conn.commit()
conn.close()

print(f"Seeded {inserted} expenses successfully.")
print(f"Date range: {(today - timedelta(days=22)).strftime('%Y-%m-%d')} → {today.strftime('%Y-%m-%d')}")
