from datetime import datetime

import chainlit as cl
from openai import AsyncOpenAI
from agents import (
    Agent,
    Runner,
    set_default_openai_client,
    set_default_openai_api,
    set_tracing_disabled,
)
from dotenv import load_dotenv
import os

from models import ExpenseData, UserIntent
from database import init_db, insert_expense, get_recent_expenses, delete_last_expense

load_dotenv()

# Configure Agents SDK to use Gemini via OpenAI-compatible endpoint
client = AsyncOpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)
set_default_openai_client(client=client, use_for_tracing=False)
set_default_openai_api("chat_completions")
set_tracing_disabled(disabled=True)

MODEL = "gemini-3-flash-preview"

# Agent 1: Classify user intent
intent_agent = Agent(
    name="Intent Classifier",
    instructions=(
        "You classify user messages for an expense tracking app.\n"
        "Determine the user's intent:\n"
        "- 'log_expense': if the user is describing a purchase or expense\n"
        "- 'undo': if the user wants to remove/undo the last expense\n"
        "- 'history': if the user wants to see past expenses\n"
        "- 'not_expense': for greetings, questions, or anything else\n\n"
        "If intent is 'log_expense', copy the original message into the 'message' field."
    ),
    model=MODEL,
    output_type=UserIntent,
)

# Agent 2: Extract expense details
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


@cl.on_chat_start
async def start():
    init_db()
    await cl.Message(
        content=(
            "**Spendly - Smart Expense Tracker**\n\n"
            "Send me your expenses in natural language and I'll log them!\n\n"
            "**Examples:**\n"
            "- `Spent 1500 at KFC for lunch`\n"
            "- `Uber ride 450 rupees`\n"
            "- `Paid electricity bill 3200`\n\n"
            "**Commands:**\n"
            "- Type `undo` to remove the last entry\n"
            "- Type `history` to see recent expenses"
        )
    ).send()


@cl.on_message
async def handle_message(message: cl.Message):
    user_text = message.content.strip()

    # Step 1: Classify intent
    try:
        intent_result = await Runner.run(intent_agent, input=user_text)
        intent = intent_result.final_output
    except Exception as e:
        await cl.Message(content=f"Error: {e}").send()
        return

    # Handle non-expense intents
    if intent.intent == "not_expense":
        await cl.Message(
            content=(
                "I'm your expense tracker! Send me expenses like:\n"
                "- `Spent 500 at KFC`\n"
                "- `Uber ride 450 rupees`\n"
                "- `Paid 3200 electricity bill`"
            )
        ).send()
        return

    if intent.intent == "undo":
        deleted = delete_last_expense()
        if deleted:
            await cl.Message(
                content=(
                    f"Removed last expense:\n"
                    f"- **{deleted['vendor']}** — {deleted['currency']} {deleted['amount']:,.0f}\n"
                    f"- ID: `{deleted['id']}`"
                )
            ).send()
        else:
            await cl.Message(content="No expenses to undo.").send()
        return

    if intent.intent == "history":
        expenses = get_recent_expenses(10)
        if not expenses:
            await cl.Message(content="No expenses logged yet.").send()
            return

        lines = ["**Recent Expenses:**\n"]
        for exp in expenses:
            lines.append(
                f"- `{exp['id']}` | {exp['date']} | "
                f"**{exp['vendor']}** | {exp['currency']} {exp['amount']:,.0f} | "
                f"{exp['category']}"
            )
        await cl.Message(content="\n".join(lines)).send()
        return

    # Step 2: Extract expense details
    try:
        expense_text = intent.message or user_text
        expense_result = await Runner.run(expense_agent, input=expense_text)
        data: ExpenseData = expense_result.final_output
    except Exception as e:
        await cl.Message(
            content=f"Couldn't parse that expense. Try again? Error: {e}"
        ).send()
        return

    # Step 3: Store in database
    expense_dict = data.model_dump()
    expense_id = insert_expense(expense_dict)

    # Step 4: Send confirmation
    await cl.Message(
        content=(
            f"**Expense Logged!**\n\n"
            f"- **Vendor:** {data.vendor}\n"
            f"- **Amount:** {data.currency} {data.amount:,.0f}\n"
            f"- **Category:** {data.category}\n"
            f"- **Date:** {data.date}\n"
            f"- **Payment:** {data.payment_method}\n"
            f"- **ID:** `{expense_id}`\n\n"
            f"Type `undo` to remove this entry."
        )
    ).send()
