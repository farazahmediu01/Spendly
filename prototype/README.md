# Spendly - Smart Expense Tracker (Prototype)

A chat-based expense tracker powered by Google Gemini AI. Send your expenses in plain English and the AI extracts vendor, amount, category, and more — then stores everything in a local SQLite database.

Built with **Chainlit**, **OpenAI Agents SDK**, **Pydantic**, and **Gemini 2.0 Flash**.

## How It Works

```
User Message → Intent Classifier Agent → Expense Extractor Agent → SQLite → Confirmation
```

Two AI agents handle the pipeline:

1. **Intent Classifier** — determines if the message is an expense, undo request, history request, or something else
2. **Expense Extractor** — parses the expense into structured fields (vendor, amount, category, date, payment method)

Both agents return validated Pydantic models, so the output is always structured and type-safe.

## Prerequisites

- Python 3.10 or newer
- A Google Gemini API key (free tier available)

## Setup

### 1. Navigate to the prototype folder

```bash
cd prototype
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get a Gemini API key

1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Click **Create API Key**
3. Copy the key

### 5. Configure environment variables

Create a `.env` file in the `prototype/` folder (or edit the existing one):

```
GEMINI_API_KEY=your-gemini-api-key-here
```

### 6. Run the app

```bash
chainlit run app.py
```

Open your browser at **http://localhost:8000**.

## Usage

### Logging expenses

Type expenses in natural language:

```
Spent 1500 at KFC for lunch
Uber ride 450 rupees
Paid electricity bill 3200
Bought groceries from Imtiaz 5600
Coffee at Starbucks 800 card payment
```

The AI will extract the details and confirm:

```
Expense Logged!

- Vendor: KFC
- Amount: PKR 1,500
- Category: Food & Dining
- Date: 2026-02-16
- Payment: Unknown
- ID: EXP-20260216-1234
```

### Commands

| Command | What it does |
|---------|--------------|
| `undo` | Removes the last logged expense |
| `history` | Shows the 10 most recent expenses |

## Expense Categories

The AI automatically assigns one of these categories:

- Food & Dining
- Transportation
- Shopping
- Bills & Utilities
- Entertainment
- Health & Medical
- Education
- Groceries
- Office Supplies
- Miscellaneous

## Project Structure

```
prototype/
├── app.py             # Chainlit app with AI agents
├── models.py          # Pydantic models (ExpenseData, UserIntent)
├── database.py        # SQLite storage layer
├── requirements.txt   # Python dependencies
├── .env               # Gemini API key (not committed)
└── expenses.db        # SQLite database (created on first run)
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `GEMINI_API_KEY` error | Make sure `.env` exists with your key |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| Port 8000 in use | Run `chainlit run app.py --port 8080` |
| Gemini rate limit | Free tier allows 60 requests/min — wait and retry |
| Expense not parsed correctly | Try being more explicit, e.g. "Spent 500 rupees at KFC for lunch" |
