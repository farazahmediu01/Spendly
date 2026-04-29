import base64
import io
import json
import os
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from groq import AsyncGroq
from openai import AsyncOpenAI
from agents import (
    Agent,
    Runner,
    set_default_openai_client,
    set_default_openai_api,
    set_tracing_disabled,
)
from dotenv import load_dotenv

from models import ExpenseData, UserIntent, InsightsQuery
from database import insert_expense, get_recent_expenses, delete_last_expense, execute_query

load_dotenv()

# --- Clients ---
gemini_client = AsyncOpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

set_default_openai_client(client=gemini_client, use_for_tracing=False)
set_default_openai_api("chat_completions")
set_tracing_disabled(disabled=True)

groq_client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "gemini-3-flash-preview"

DB_SCHEMA = """
Table: expenses
Columns:
  id TEXT            — expense ID
  user_phone TEXT    — user's WhatsApp phone number
  date TEXT          — YYYY-MM-DD format
  vendor TEXT        — store or business name
  amount REAL        — amount spent (default PKR)
  currency TEXT      — currency code (default PKR)
  category TEXT      — one of: Food & Dining, Transportation, Shopping, Bills & Utilities,
                       Entertainment, Health & Medical, Education, Groceries,
                       Office Supplies, Miscellaneous
  payment_method TEXT — Cash, Card, Online, or Unknown
  items TEXT         — items purchased (optional)
  input_type TEXT    — text, voice, or image
  notes TEXT         — extra context (optional)
  week_number INT    — ISO week number
  timestamp TEXT     — full ISO datetime logged
"""

# --- Agents ---
intent_agent = Agent(
    name="Intent Classifier",
    instructions=(
        "You classify user messages for an expense tracking app.\n"
        "Determine the user's intent:\n"
        "- 'log_expense': user is describing a purchase or expense\n"
        "- 'undo': user wants to remove/undo the last expense\n"
        "- 'history': user wants to see a list of past expenses\n"
        "- 'query': user is asking about their spending, wants a summary, analytics, or insights\n"
        "- 'not_expense': greetings, unrelated questions, or anything else\n\n"
        "If intent is 'log_expense' or 'query', copy the original message into the 'message' field."
    ),
    model=MODEL,
    output_type=UserIntent,
)

expense_agent = Agent(
    name="Expense Extractor",
    instructions=(
        "You are an expense data extractor. Given a user message describing an expense, "
        "extract structured data.\n\n"
        "Rules:\n"
        f"- Today's date is {datetime.now().strftime('%Y-%m-%d')}. Use it if no date is mentioned.\n"
        "- Default currency is PKR unless stated otherwise.\n"
        "- Pick the best matching category.\n"
        "- If vendor is unclear, use a reasonable guess from context.\n"
        "- Amount must be a positive number."
    ),
    model=MODEL,
    output_type=ExpenseData,
)

insights_agent = Agent(
    name="Insights Agent",
    instructions=(
        "You are a financial insights agent for Spendly, a Pakistan-focused expense tracker.\n\n"
        f"{DB_SCHEMA}\n"
        "SQL generation rules:\n"
        "- Generate ONLY SELECT queries — never INSERT, UPDATE, or DELETE.\n"
        "- CRITICAL: Every query MUST include a WHERE user_phone = '<phone>' filter "
        "using the user's phone number provided in the question context.\n"
        "- Month filter: strftime('%Y-%m', date) = 'YYYY-MM'\n"
        "- Year filter: strftime('%Y', date) = 'YYYY'\n"
        "- Week filter: week_number = <current week number>\n"
        "- For 'fuel' or 'petrol': vendor LIKE '%PSO%' OR vendor LIKE '%Shell%' OR vendor LIKE '%Total%'\n"
        "- Category totals: SELECT category, SUM(amount) as total FROM expenses WHERE user_phone = '<phone>' GROUP BY category ORDER BY total DESC\n"
        "- Daily trend: SELECT date, SUM(amount) as total FROM expenses WHERE user_phone = '<phone>' GROUP BY date ORDER BY date\n"
        "- Use LOWER() for case-insensitive vendor matching\n"
        "- Always use ORDER BY — DESC for amounts, ASC for dates\n\n"
        "Chart type guidance:\n"
        "- 'pie': proportions across categories\n"
        "- 'bar': category comparison or period comparison\n"
        "- 'line': trends over time (daily/weekly/monthly)\n"
        "- 'none': single number answers (totals, counts, averages)"
    ),
    model=MODEL,
    output_type=InsightsQuery,
)


# --- Chart generation ---
def generate_chart(data: list[dict], chart_type: str, title: str) -> bytes | None:
    if chart_type == "none" or not data or len(list(data[0].keys())) < 2:
        return None

    keys = list(data[0].keys())
    labels = [str(row[keys[0]]) for row in data]
    try:
        values = [abs(float(row[keys[1]])) for row in data]
    except (ValueError, TypeError):
        return None

    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(8, 5))

    if chart_type == "pie":
        ax.pie(values, labels=labels, autopct="%1.1f%%", startangle=90)
    elif chart_type == "bar":
        ax.bar(range(len(labels)), values, color="#2196F3")
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right")
        ax.set_ylabel("PKR")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    elif chart_type == "line":
        ax.plot(range(len(labels)), values, marker="o", color="#2196F3", linewidth=2)
        ax.fill_between(range(len(labels)), values, alpha=0.3, color="#2196F3")
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right")
        ax.set_ylabel("PKR")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    else:
        plt.close(fig)
        return None

    ax.set_title(title)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def format_query_results(data: list[dict], summary: str) -> str:
    if not data:
        return f"{summary}\n\nNo data found."
    if "error" in data[0]:
        return f"Could not run query: {data[0]['error']}"

    keys = list(data[0].keys())

    if len(data) == 1 and len(keys) == 1:
        value = list(data[0].values())[0]
        if isinstance(value, (int, float)):
            return f"{summary}\n\n*PKR {value:,.0f}*"
        return f"{summary}\n\n*{value}*"

    lines = [summary, ""]
    for row in data:
        parts = []
        for k, v in row.items():
            if isinstance(v, float):
                parts.append(f"{k}: PKR {v:,.0f}")
            else:
                parts.append(f"{k}: {v}")
        lines.append("• " + " | ".join(parts))
    return "\n".join(lines)


# --- Voice: Groq Whisper ---
async def transcribe_audio(audio_bytes: bytes, mime_type: str = "audio/ogg") -> str:
    mime_to_ext = {
        "audio/ogg": "audio.ogg",
        "audio/mpeg": "audio.mp3",
        "audio/mp4": "audio.mp4",
        "audio/m4a": "audio.m4a",
        "audio/wav": "audio.wav",
        "audio/webm": "audio.webm",
        "audio/flac": "audio.flac",
        "audio/x-m4a": "audio.m4a",
    }
    clean_mime = mime_type.split(";")[0].strip()
    filename = mime_to_ext.get(clean_mime, "audio.ogg")

    transcription = await groq_client.audio.transcriptions.create(
        file=(filename, io.BytesIO(audio_bytes), clean_mime),
        model="whisper-large-v3",
        response_format="text",
    )
    return transcription


# --- Image: Gemini vision ---
async def extract_expense_from_image(image_bytes: bytes, mime_type: str = "image/jpeg") -> ExpenseData:
    b64 = base64.b64encode(image_bytes).decode()
    clean_mime = mime_type.split(";")[0].strip()

    response = await gemini_client.chat.completions.create(
        model=MODEL,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:{clean_mime};base64,{b64}"}},
                {
                    "type": "text",
                    "text": (
                        f"Today's date is {datetime.now().strftime('%Y-%m-%d')}. "
                        "Extract expense data from this invoice or receipt image. "
                        "Return a JSON object with exactly these fields: "
                        "vendor (string), amount (number), currency (default 'PKR'), "
                        "category (must be one of: Food & Dining, Transportation, Shopping, "
                        "Bills & Utilities, Entertainment, Health & Medical, Education, "
                        "Groceries, Office Supplies, Miscellaneous), "
                        "date (YYYY-MM-DD string), payment_method (Cash/Card/Online/Unknown), "
                        "items (string or null), notes (string or null). "
                        "Return ONLY valid JSON, no markdown or explanation."
                    ),
                },
            ],
        }],
    )

    content = response.choices[0].message.content.strip()
    if content.startswith("```"):
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
        content = content.strip()

    return ExpenseData(**json.loads(content))


# --- Insights query handler ---
async def handle_insights_query(question: str, user_phone: str) -> tuple[str, bytes | None]:
    today = datetime.now().strftime("%Y-%m-%d")
    current_month = datetime.now().strftime("%Y-%m")
    current_week = datetime.now().isocalendar()[1]

    try:
        result = await Runner.run(
            insights_agent,
            input=(
                f"Today is {today} (month: {current_month}, ISO week: {current_week}). "
                f"User phone: {user_phone}. "
                f"All queries MUST include: WHERE user_phone = '{user_phone}'. "
                f"Question: {question}"
            ),
        )
        query: InsightsQuery = result.final_output
    except Exception:
        return "Couldn't process that query. Please try again.", None

    if not query.sql.strip().upper().startswith("SELECT"):
        return "Only read queries are supported.", None

    if user_phone not in query.sql:
        return "Query could not be scoped to your account. Please try again.", None

    data = await execute_query(query.sql)
    answer_text = format_query_results(data, query.summary)
    chart_bytes = generate_chart(data, query.chart_type, question)

    return answer_text, chart_bytes


# --- Full message processing pipeline ---
async def process_text_message(user_text: str, user_phone: str, input_type: str = "text") -> tuple[str, bytes | None]:
    try:
        intent_result = await Runner.run(intent_agent, input=user_text)
        intent = intent_result.final_output
    except Exception:
        return "Something went wrong understanding your message. Please try again.", None

    if intent.intent == "not_expense":
        return (
            "👋 I'm *Spendly* — your AI expense tracker!\n\n"
            "Send me expenses like:\n"
            "• Spent 500 at KFC\n"
            "• Uber ride 450 rupees\n"
            "• Send a voice note\n"
            "• Send a receipt photo\n\n"
            "Or ask me:\n"
            "• How much did I spend this week?\n"
            "• Show spending by category",
            None,
        )

    if intent.intent == "undo":
        deleted = await delete_last_expense(user_phone)
        if deleted:
            return (
                f"✅ Removed last expense:\n"
                f"• *{deleted['vendor']}* — {deleted['currency']} {deleted['amount']:,.0f}\n"
                f"• ID: {deleted['id']}",
                None,
            )
        return "No expenses to undo.", None

    if intent.intent == "history":
        expenses = await get_recent_expenses(user_phone, 10)
        if not expenses:
            return "No expenses logged yet. Send me an expense to get started!", None
        lines = ["*Recent Expenses:*\n"]
        for exp in expenses:
            lines.append(
                f"• {exp['id']} | {exp['date']} | "
                f"*{exp['vendor']}* | {exp['currency']} {exp['amount']:,.0f} | "
                f"{exp['category']}"
            )
        return "\n".join(lines), None

    if intent.intent == "query":
        return await handle_insights_query(intent.message or user_text, user_phone)

    # log_expense
    try:
        expense_text = intent.message or user_text
        expense_result = await Runner.run(expense_agent, input=expense_text)
        data: ExpenseData = expense_result.final_output
    except Exception:
        return "Couldn't parse that expense. Please try again with more details.", None

    expense_id = await insert_expense(data.model_dump(), user_phone=user_phone, input_type=input_type)

    return (
        f"✅ *Expense Logged!*\n\n"
        f"• *Vendor:* {data.vendor}\n"
        f"• *Amount:* {data.currency} {data.amount:,.0f}\n"
        f"• *Category:* {data.category}\n"
        f"• *Date:* {data.date}\n"
        f"• *Payment:* {data.payment_method}\n"
        f"• *ID:* {expense_id}\n\n"
        f"Send \"undo\" to remove this entry.",
        None,
    )
