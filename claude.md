# Spendly — Project Blueprint

## Vision
     
**Spendly** is a personal AI financial analyst that helps every individual track, save, invest, grow, and learn — powered by AI. It starts as an expense tracker and evolves into a full financial intelligence platform providing analytics, predictions, investment plans, and financial education.

**Tagline:** *"Give away the magic (auto-logging), sell the intelligence (what your money is telling you)."*

**Target Market:** Pakistan-first (PKR, Android-dominant, WhatsApp culture), designed for global expansion.

---

## Origin

The project started as an n8n + WhatsApp automation workshop concept. That approach was deliberately abandoned because WhatsApp fundamentally limits the product:
- Cannot read bank SMS notifications from the device
- Cannot access Gmail receipts
- No rich UI (no charts, dashboards)
- Dependent on Meta's platform policies
- No biometric auth for financial data

**Decision:** Build a standalone Android-first mobile app. This is the only path to the core differentiator — zero-friction, automatic expense capture from bank SMS messages.

---

## Current State: Working Prototype

A functional prototype exists at `prototype/` built with Python + OpenAI Agents SDK + Chainlit + SQLite3.

### Stack
| Layer | Technology |
|---|---|
| UI | Chainlit (web chat interface) |
| AI Framework | OpenAI Agents SDK |
| AI Model | gemini-3-flash-preview via OpenAI-compatible endpoint |
| API Endpoint | `https://generativelanguage.googleapis.com/v1beta/openai/` |
| Database | SQLite3 (single-user, file-based) |
| Data Validation | Pydantic v2 |

### Prototype Files
```
prototype/
├── app.py        — Chainlit app + agent orchestration logic
├── models.py     — Pydantic models: ExpenseData, UserIntent
└── database.py   — SQLite CRUD: insert, read, delete, ID generation
```

### Agent Pipeline (Three-Agent Architecture)
```
User Message
     │
     ▼
Agent 1: Intent Classifier
     │   Classifies: log_expense | undo | history | query | not_expense
     │   Output type: UserIntent (Pydantic)
     │
     ├──▶ Agent 2: Expense Extractor  (intent = log_expense)
     │             Extracts structured data from natural language
     │             Output type: ExpenseData (Pydantic)
     │                  │
     │                  ▼
     │             DB Insert → Confirmation Message
     │
     └──▶ Agent 3: Insights Agent  (intent = query)
                   Natural language → SQL → Execute → Answer
                   Examples:
                     "How much on groceries this month?" → SUM + date filter
                     "Max shopping spend this year?"     → MAX + year filter
                     "How many times did I buy fuel?"    → COUNT (frequency intent)
                   Returns: natural language answer + optional structured data for charts

Scheduled Jobs (Money Talks — independent of user messages):
     APScheduler (FastAPI)
          ├──▶ Daily 7am   → Insights Agent → FCM push → user's phone
          └──▶ Weekly Sun  → Insights Agent → FCM push → user's phone
     User sets frequency preference after first logged expense.
```

### Data Models

**ExpenseData**
```
vendor, amount, currency (default: PKR), category, date (YYYY-MM-DD),
payment_method, items (optional), notes (optional)
```

**UserIntent**
```
intent: log_expense | undo | history | query | not_expense
message: original user message (if log_expense or query)
```

### Expense Categories
```
Food & Dining | Transportation | Shopping | Bills & Utilities
Entertainment | Health & Medical | Education | Groceries
Office Supplies | Miscellaneous
```

### Database Schema
```sql
expenses (
    id TEXT PRIMARY KEY,        -- EXP-YYYYMMDD-XXXX
    date TEXT,
    vendor TEXT,
    amount REAL,
    currency TEXT,
    category TEXT,
    payment_method TEXT,
    items TEXT,
    input_type TEXT,
    notes TEXT,
    week_number INTEGER,
    timestamp TEXT
)
```

### Known Issue to Fix
`app.py` lines 23-24 define `MODEL` twice — second assignment silently overrides the first.
Fix: remove line 24, keep `MODEL = "gemini-2.0-flash"`.

### Missing Features (to build in Phase 1)
- Agent 3: Insights Agent — natural language queries over expense DB
- Money Talks scheduler — APScheduler + FCM push notifications
- Analytics endpoints — 5 new endpoints for chart data

---

## Production Architecture

### The Moat
The mobile UI is commoditized. Spendly's moat is:
1. **Zero-friction data capture** — SMS auto-reading means Spendly knows before you open the app
2. **AI financial intelligence layer** — personalized insights from the user's own spending history
3. **Agent pipeline that grows** — 2 agents today, N agents tomorrow (anomaly detection, predictions, investment readiness)

### Full Stack (Production Target)

```
┌─────────────────────────────────────────────────────┐
│              MOBILE APP (React Native + Expo)        │
│                                                      │
│  SMS Listener   → auto-log bank transactions         │
│  Gmail OAuth    → parse receipt emails               │
│  Chat UI        → talk to your AI agent              │
│  Dashboard      → spending charts, weekly trends     │
│  Manual Entry   → fallback input                     │
└──────────────────────┬──────────────────────────────┘
                       │ HTTPS / REST
                       ▼
┌─────────────────────────────────────────────────────┐
│              FastAPI Backend (Python)                │
│                                                      │
│  Auth (JWT)                                          │
│  Expense CRUD API                                    │
│  Agent orchestration (expands from prototype)        │
│  Scheduled jobs (weekly summaries)                   │
│  Feature gating (Free / Pro / Elite tier logic)      │
└──────────────┬────────────────────┬─────────────────┘
               │                    │
        ┌──────┴──────┐    ┌────────┴────────┐
        │ PostgreSQL  │    │  OpenAI Agents  │
        │ (multi-user)│    │  SDK + Gemini   │
        └─────────────┘    └─────────────────┘
```

### Migration Path from Prototype
```
Prototype                          Production
─────────────────                  ──────────────────
Chainlit (web chat)    →           React Native + Expo mobile app
SQLite3                →           PostgreSQL (multi-user)
No auth                →           JWT auth (Firebase Auth or custom)
Standalone script      →           FastAPI REST API
2-agent pipeline       →           Expanding multi-agent pipeline
Manual input only      →           SMS + Gmail auto-capture
```

---

## Mobile App Decision: React Native + Expo

**Chosen over Flutter for these reasons:**

| Reason | Detail |
|---|---|
| Expo OTA updates | Ship fixes without Play Store review — critical for early iteration |
| Chat UI ecosystem | `react-native-gifted-chat` — dominant, mature, handles streaming |
| Faster prototyping | Expo Go (scan QR, no emulator needed) |
| Google AppFunctions alignment | React Native closer to native Android ecosystem for new Google AI APIs |
| iOS future-proofing | Native iOS components feel right automatically when iOS comes |

**iOS strategy:** Android-first. Pakistan is Android-dominant. iOS comes later — relying on Gmail receipts instead of SMS (Apple blocks third-party SMS reading).

**Android SMS reading:** ~50 lines of native Android code via React Native bridge. `READ_SMS` permission. This is the single most important feature in the product — the "wow moment" that drives installs.

---

## Business Model: Freemium Subscription

### Tier Structure

| Feature | FREE | PRO (PKR 799/mo) | ELITE (PKR 1,999/mo) |
|---|---|---|---|
| SMS auto-logging | Yes | Yes | Yes |
| Basic categorization | Yes | Yes | Yes |
| 90-day history | Yes | Unlimited | Unlimited |
| Weekly text summary | Yes | Yes | Yes |
| Manual entry | Yes | Yes | Yes |
| Rich dashboards | No | Yes | Yes |
| Spending predictions | No | Yes | Yes |
| Category budgets | No | Yes | Yes |
| Monthly PDF export | No | Yes | Yes |
| Anomaly alerts | No | Yes | Yes |
| Gmail receipt parsing | No | Yes | Yes |
| Investment readiness score | No | No | Yes |
| Tax-ready annual report | No | No | Yes |
| Multi-account tracking | No | No | Yes |
| Custom categories | No | No | Yes |

Annual plan: PKR 6,999 (saves ~3 months vs monthly).

### The Monetization Trigger

Never paywall immediately. Show upgrade prompt only after ALL three:
1. User has logged 20+ expenses (habit formed)
2. User has received at least 1 weekly summary (value demonstrated)
3. App installed for 7+ days (not just exploring)

**The conversion moment:** First weekly summary delivery. User sees "You spent PKR 12,000 on food this week" and didn't know. That surprise is when they're ready to pay for predictions and budget alerts.

### Growth Flywheel
```
Free users log expenses (zero friction via SMS)
     → High retention → More data → Better AI insights
     → Clear upgrade value → 10-15% convert to Pro
     → Word of mouth from delighted free users
     → More free users → repeat
```

### Revenue Milestones
| Stage | Users | Focus | Revenue |
|---|---|---|---|
| 0-500 | All free | Fix bugs, improve SMS parsing accuracy | PKR 0 — product investment |
| 500-2,000 | All free | Measure weekly retention (target 40%+) = PMF signal | PKR 0 — proof building |
| 2,000+ | Introduce Pro | Beta invite power users (10+ expenses/week) | First revenue |
| 5,000+ | Full tiers | Pro + Elite live, annual plans, referral program | Sustainable income |
| 20,000+ | B2B | Spendly for Teams — freelancers, small businesses | Second revenue stream |

### B2B Opportunity (Phase 2)
Pakistan has millions of freelancers (Upwork, Fiverr, local gig economy) earning in USD, spending in PKR, needing tax reports. Spendly Business at PKR 2,500-5,000/month replaces manual accountants at PKR 5,000-15,000/month. Same product, multi-user schema, invoice generation, client expense categorization, quarterly tax-ready reports.

**Architecture for this:** Multi-user DB schema and user auth from day one. B2B is a feature addition, not a rewrite.

---

## Build Order

### Phase 1 — FastAPI Backend (wrap existing prototype logic)
```
POST /auth/register              ← Firebase Auth token verification
POST /auth/login
POST /expenses/log               ← Agent 1 + Agent 2 pipeline
GET  /expenses/history           ← ?limit=50&offset=0
DELETE /expenses/{id}
POST /insights/query             ← Agent 3 (Insights Agent) — NEW
GET  /analytics/daily            ← last 7/30 days (bar/line chart data)
GET  /analytics/weekly           ← this week vs last week
GET  /analytics/monthly          ← last 12 months trend
GET  /analytics/by-category      ← pie/donut chart data
GET  /analytics/summary
POST /preferences/notification   ← Money Talks frequency preference
```
Keep SQLite until 50 real users. Swap to PostgreSQL at that threshold.
Auth: Firebase Auth + firebase-admin Python SDK for server-side token verification.

### Phase 2 — Android App (React Native + Expo bare workflow)
Screens:
1. Chat screen — log expenses + Ask Spendly (Insights Agent queries)
2. Dashboard screen — bar chart (7 days), donut chart (by category), line chart (week vs week)
   Use Victory Native or react-native-gifted-charts (do not build charts from scratch)
3. Money Talks onboarding — shown after first logged expense, not during signup
   "How often should your money talk to you?" → daily | weekly | both

Background SMS service — reads bank messages, silently logs, sends confirmation notification.
Note: Bare workflow required for READ_SMS native module. Confirm before scaffolding.

### Phase 3 — SMS Intelligence (the moat)
Bank SMS format parsing for Pakistani banks (HBL, MCB, UBL, Meezan, etc.).
Auto-log with zero user action. Notification confirms the logged entry.

### Phase 4 — Gmail Receipt Parsing
OAuth into Gmail. Scan for receipt emails (Daraz, Amazon, Netflix, utility bills).
Covers what SMS misses. Also makes future iOS version viable.

### Phase 5 — Analytics & Predictions
- Spending predictions (time-series on user's own data)
- Budget recommendations
- Savings goal tracking
- Investment readiness score ("saving X/month compounds to Y in 5 years")
- Anomaly detection ("You spent 3x more on food this week")

---

## Agent Pipeline Evolution

Current: 2 agents
```
Intent Classifier → Expense Extractor
```

Target: Multi-agent pipeline
```
Intent Classifier
     → Expense Extractor
     → Category Validator
     → Anomaly Detector      (flags unusual spending patterns)
     → Financial Advisor     (weekly tips, budget alerts)
     → Prediction Engine     (future spend forecasting)
     → Investment Analyst    (readiness scoring — Elite tier)
```

Each agent is independently improvable. New agents = new Pro/Elite features.

---

## MCP Architecture (Future-Proofing)

Design expense tools as MCP-compatible from the start. This means Spendly's agent capabilities can be invoked by any AI assistant ecosystem (Google Assistant via AppFunctions, Claude, others) without a rewrite. The tool definitions in the OpenAI Agents SDK are one refactor away from MCP-ready.

---

## Key Technical Decisions Log

| Decision | Choice | Reason |
|---|---|---|
| WhatsApp vs Mobile App | Mobile App | WhatsApp can't read device SMS |
| Mobile framework | React Native + Expo | OTA updates, chat UI ecosystem, Expo Go speed |
| Android vs iOS first | Android | SMS reading, Pakistan market dominance |
| AI framework | OpenAI Agents SDK | Already working in prototype, clean structured output |
| AI model | Gemini via OpenAI-compatible endpoint | Cost efficiency, not locked into OpenAI pricing |
| Backend language | Python / FastAPI | Reuses existing prototype logic |
| Business model | Freemium subscription | Free tier = distribution, paid tier = intelligence |
| Monetization timing | After 20 expenses + 1 weekly summary | Maximum perceived value moment |

---

## Current File Structure

```
Spendly/
├── CLAUDE.md                  (this file — living project blueprint)
├── prototype/
│   ├── app.py                 (Chainlit + agent orchestration)
│   ├── models.py              (Pydantic data models)
│   ├── database.py            (SQLite CRUD)
│   └── expenses.db            (SQLite database file)
├── scripts/                   (utility scripts)
├── index.html                 (placeholder)
└── .env                       (API keys — never commit)
```

Future structure:
```
Spendly/
├── backend/                   (FastAPI app)
│   ├── main.py
│   ├── agents/                (expanded agent pipeline)
│   ├── routers/               (API endpoints)
│   ├── models/                (SQLAlchemy + Pydantic)
│   └── database/              (PostgreSQL connection)
├── mobile/                    (React Native + Expo app)
│   ├── app/                   (screens)
│   ├── components/
│   ├── services/              (API client, SMS bridge)
│   └── android/               (native SMS module)
└── prototype/                 (kept for reference)
```
