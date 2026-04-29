# Spendly — Project Blueprint

**Spendly** is a personal AI financial analyst that helps individuals track, save, invest, grow, and learn — powered by AI. It starts as an expense tracker and evolves into a full financial intelligence platform.

**Tagline:** *"Give away the magic (auto-logging), sell the intelligence (what your money is telling you)."*

**Target Market:** Pakistan-first (PKR, Android-dominant, WhatsApp culture), designed for global expansion.

**Founder:** Faraz Ahmed — technical founder building Spendly as a startup with sustainable income goals.

---

## Milestones Achieved

### Milestone 1: Working Prototype (Chainlit Web App)
A fully functional expense tracker with AI agent pipeline, voice input, image/receipt scanning, and natural language insights — built with Python + Chainlit + OpenAI Agents SDK + SQLite.

### Milestone 2: WhatsApp Integration (Live)
Production WhatsApp Business API integration. Users message +92 307 2165616 to log expenses via text, voice notes, and invoice photos. Multi-user support via phone-scoped database queries. Deployed with FastAPI + ngrok + Meta Cloud API.

---

## Current Architecture

### Prototype (`prototype/`)
| Layer | Technology |
|---|---|
| UI | Chainlit (web chat) |
| AI Framework | OpenAI Agents SDK |
| AI Model | Gemini 3 Flash Preview (via OpenAI-compatible endpoint) |
| Voice | Groq Whisper v3 Large |
| Vision | Gemini vision API (receipt/invoice extraction) |
| Database | SQLite3 (single-user, synchronous) |
| Validation | Pydantic v2 |

### WhatsApp (`whatsapp/`)
| Layer | Technology |
|---|---|
| Server | FastAPI + Uvicorn |
| WhatsApp API | Meta Cloud API v25.0 |
| HTTP Client | HTTPX (async) |
| Database | SQLite3 + aiosqlite (async, multi-user) |
| AI Stack | Same as prototype (Gemini + Groq) |
| Tunnel | ngrok (dev), needs production deployment |

### File Structure
```
Spendly/
├── CLAUDE.md                    ← this file
├── prototype/
│   ├── app.py                   ← Chainlit app + agent orchestration
│   ├── core.py                  ← shared business logic (agents, charts)
│   ├── models.py                ← Pydantic: ExpenseData, UserIntent, InsightsQuery
│   ├── database.py              ← SQLite CRUD (synchronous)
│   ├── seed.py                  ← sample data generator (30 Pakistan-based expenses)
│   └── .env                     ← GEMINI_API_KEY, GROQ_API_KEY
├── whatsapp/
│   ├── app.py                   ← FastAPI webhook server
│   ├── core.py                  ← agent pipeline (phone-scoped for multi-user)
│   ├── models.py                ← same Pydantic models
│   ├── database.py              ← async SQLite (aiosqlite, multi-user)
│   ├── whatsapp_client.py       ← Meta Graph API wrapper (send/receive/media)
│   └── .env                     ← API keys + WhatsApp credentials
├── scripts/
│   └── create_tracker.py        ← Excel learning dashboard generator
└── spendly_claudy.md            ← original project vision document
```

---

## Agent Pipeline

Three-agent architecture using OpenAI Agents SDK with Pydantic structured outputs:

```
User Input (text / voice note / invoice photo)
         │
         ▼
   ┌─────────────────────┐
   │  INTENT CLASSIFIER  │  → UserIntent (5 intents)
   └─────────┬───────────┘
             │
   ┌─────────┼──────────────────────────────────┐
   │         │                                   │
   ▼         ▼                ▼                  ▼
log_expense  query          history            undo
   │         │                │                  │
   ▼         ▼                ▼                  ▼
EXPENSE    INSIGHTS        DB fetch           DB delete
EXTRACTOR  AGENT           last 10            most recent
   │         │
   ▼         ▼
ExpenseData  SQL + chart
   │         (pie/bar/line)
   ▼
DB INSERT → confirmation
```

### Voice Pipeline
Audio → Groq Whisper transcription → text pipeline → response

### Image Pipeline
Photo → Gemini vision extraction → ExpenseData validation → DB insert → confirmation

---

## Database Schema

```sql
CREATE TABLE expenses (
    id TEXT PRIMARY KEY,           -- EXP-YYYYMMDD-XXXX
    user_phone TEXT NOT NULL,      -- WhatsApp number (multi-user key)
    date TEXT NOT NULL,            -- YYYY-MM-DD
    vendor TEXT NOT NULL,
    amount REAL NOT NULL,
    currency TEXT DEFAULT 'PKR',
    category TEXT DEFAULT 'Miscellaneous',
    payment_method TEXT DEFAULT 'Unknown',
    items TEXT,                    -- comma-separated or JSON
    input_type TEXT DEFAULT 'text', -- text | voice | image
    notes TEXT,
    week_number INTEGER,           -- ISO week number
    timestamp TEXT NOT NULL        -- ISO datetime
);
CREATE INDEX idx_user_phone ON expenses(user_phone);
```

### Expense Categories (10)
Food & Dining | Transportation | Shopping | Bills & Utilities | Entertainment | Health & Medical | Education | Groceries | Office Supplies | Miscellaneous

---

## Features Implemented

- **Text logging:** "Spent 1500 at KFC for lunch" → structured expense
- **Voice notes:** WhatsApp audio → Groq Whisper → text pipeline
- **Invoice scanning:** Receipt photo → Gemini vision → auto-extract fields
- **Natural language queries:** "How much on groceries this month?" → SQL → chart
- **Chart generation:** Pie, bar, line charts via matplotlib
- **Undo:** Remove last expense
- **History:** View recent 10 expenses
- **Multi-user isolation:** All queries scoped by user_phone
- **Webhook security:** HMAC-SHA256 signature verification
- **Message deduplication:** Prevents duplicate processing

---

## WhatsApp Business Setup

- **Business Number:** +92 307 2165616
- **Phone Number ID:** 1048034971730606
- **WABA ID:** 2034077677188854
- **App:** My_app_01 (App ID: 980445825937340)
- **Webhook URL:** ngrok tunnel → FastAPI `/webhook`
- **Verify Token:** spendly-verify-2026
- **System User:** Faraz Ahmed (Admin) — has full access to app + WABA
- **Critical setup step:** System user must have the WABA assigned as an asset AND the app must be subscribed to the WABA via `POST /{WABA_ID}/subscribed_apps`

---

## Roadmap: Milestone 3 and Beyond

### Milestone 3: Production-Ready Backend

#### 3A. PostgreSQL Migration
- Replace SQLite with PostgreSQL for concurrent multi-user access
- Use asyncpg or SQLAlchemy async with PostgreSQL
- Add proper user table with phone as primary key
- Add indexes for common queries (user_phone + date, user_phone + category)
- Connection pooling for production load

#### 3B. Smart Suggestions System
Like major LLMs, Spendly should proactively suggest how users can get more value:

**Context-aware suggestions after each interaction:**
- First-time user: "Try sending a voice note or photo of a receipt!"
- After 5 expenses: "Ask me 'How much did I spend this week?' to see insights"
- After food-heavy logging: "Want to set a food budget? Just say 'Set food budget to 15000'"
- No activity for 3 days: "Haven't heard from you! Send me today's expenses"
- After query: "You can also say 'Show me a chart' for visual breakdowns"

**Suggestion categories:**
1. **Feature discovery** — teach users what Spendly can do
2. **Financial nudges** — spending alerts, budget tips, savings suggestions
3. **Engagement prompts** — encourage regular tracking habits
4. **Personalized insights** — based on user's actual spending patterns

#### 3C. Bilingual Support (English + Urdu)
Spendly must understand and respond in both English and Urdu (Pakistan's national language):

**Input handling:**
- Detect language of incoming message (English, Urdu, or mixed Urdu-English — "Romanized Urdu")
- Common patterns: "aaj KFC pe 1500 lage" (spent 1500 at KFC today)
- Mixed: "grocery ka bill 3000 tha" (grocery bill was 3000)
- Pure Urdu script: "آج کا خرچہ دو ہزار"

**Response strategy:**
- Reply in the same language the user wrote in
- Support Romanized Urdu (Latin script Urdu) — this is how most Pakistanis type
- Currency always in PKR with Pakistani formatting
- Urdu-aware agent instructions in the Intent Classifier and Expense Extractor prompts

**Implementation:**
- Add language detection to the agent pipeline (or let Gemini handle it natively)
- Update all agent system prompts to be bilingual
- Urdu-friendly response templates for confirmations, errors, suggestions
- Date/time in local format when responding in Urdu

#### 3D. Performance & Reliability
- Response time target: < 3 seconds for text, < 5 seconds for voice/image
- Retry logic for Gemini API rate limits (currently failing with 429)
- Fallback to Groq LLaMA if Gemini is down
- Proper error messages in user's language
- Rate limiting per user (prevent abuse)
- Persistent message queue (don't lose messages if server restarts)

### Milestone 4: Mobile App (Android-First)
- React Native + Expo
- SMS auto-capture (READ_SMS) — the moat
- Gmail receipt parsing (OAuth)
- Rich dashboard UI (charts, trends, budgets)
- Push notifications (Money Talks — daily/weekly summaries)
- Biometric auth for financial data

### Milestone 5: Financial Intelligence
- Spending predictions (time-series on user's data)
- Budget recommendations and alerts
- Savings goal tracking
- Investment readiness scoring
- Anomaly detection ("You spent 3x more on food this week")
- Tax-ready reports

### Milestone 6: B2B (Spendly for Teams)
- Multi-user organizations
- Shared expense categorization
- Invoice generation
- Freelancer expense tracking (USD earnings, PKR spending)
- Quarterly tax reports

---

## Business Model

| Feature | FREE | PRO (PKR 799/mo) | ELITE (PKR 1,999/mo) |
|---|---|---|---|
| WhatsApp logging | Yes | Yes | Yes |
| SMS auto-logging | Yes | Yes | Yes |
| Basic categorization | Yes | Yes | Yes |
| 90-day history | Yes | Unlimited | Unlimited |
| Weekly summary | Yes | Yes | Yes |
| Rich dashboards | No | Yes | Yes |
| Spending predictions | No | Yes | Yes |
| Budget alerts | No | Yes | Yes |
| Gmail parsing | No | Yes | Yes |
| Investment score | No | No | Yes |
| Tax reports | No | No | Yes |
| Multi-account | No | No | Yes |

**Monetization trigger:** Show upgrade only after 20+ expenses AND 1 weekly summary AND 7+ days installed.

---

## The Moat

1. **Zero-friction capture** — SMS auto-reading means Spendly knows before you open the app
2. **AI financial intelligence** — personalized insights from the user's own spending history
3. **Agent pipeline that grows** — 3 agents today, N agents tomorrow (anomaly, predictions, investment)
4. **WhatsApp as acquisition channel** — users start on WhatsApp, graduate to the app

---

## Technical Decisions

| Decision | Choice | Reason |
|---|---|---|
| AI Framework | OpenAI Agents SDK | Clean structured outputs via Pydantic |
| AI Model | Gemini 3 Flash Preview | Cost efficient, OpenAI-compatible endpoint |
| Voice | Groq Whisper v3 | Fast, accurate, free tier generous |
| Backend | FastAPI (Python) | Async, reuses prototype logic |
| Mobile | React Native + Expo | OTA updates, chat UI ecosystem, future iOS |
| DB (current) | SQLite + aiosqlite | Simple, good enough for early stage |
| DB (production) | PostgreSQL | Multi-user, concurrent, scalable |
| WhatsApp API | Meta Cloud API | Official, webhooks, media handling |
| Deployment | ngrok (dev) → cloud (prod) | Railway/Render/VPS for production |

---

## Development Guidelines

- **Language:** Python 3.12+, async/await throughout
- **Type safety:** Pydantic v2 for all data models and agent outputs
- **Database:** Parameterized queries only (no string interpolation in SQL)
- **Security:** HMAC webhook verification, user-scoped queries, no SQL injection
- **Error handling:** Graceful fallbacks, user-friendly error messages
- **API keys:** Always in .env files, never committed to git
- **Agent prompts:** Must support English and Urdu (Romanized + script)
- **Responses:** Match user's language, include smart suggestions
- **Charts:** matplotlib for server-side generation, sent as images
- **Testing:** test scripts in whatsapp/ directory for API verification

---

## Environment Variables

```env
# AI Services
GEMINI_API_KEY=               # Google Gemini (text + vision)
GROQ_API_KEY=                 # Groq Whisper (audio transcription)

# WhatsApp Cloud API
WHATSAPP_ACCESS_TOKEN=        # System user permanent token
WHATSAPP_PHONE_NUMBER_ID=     # From WABA phone number
WHATSAPP_APP_SECRET=          # For webhook signature verification
WHATSAPP_VERIFY_TOKEN=        # Custom string for webhook setup

# Database (future)
DATABASE_URL=                 # PostgreSQL connection string
```

---

## Quick Start

### Prototype (Chainlit)
```bash
cd prototype
pip install -r requirements.txt
chainlit run app.py
```

### WhatsApp Bot
```bash
cd whatsapp
uv sync
uv run uvicorn app:app --host 0.0.0.0 --port 8000
# In another terminal:
ngrok http 8000
# Configure webhook URL in Meta Developer Console
```
