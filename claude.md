# Smart Expense Tracker Agent — Project Blueprint

## 🎯 Project Overview

**Name:** Smart Expense Tracker Agent
**Platform:** n8n (workflow automation)
**AI Model:** Google Gemini
**Purpose:** Automate expense tracking by receiving receipts, voice notes, or text via WhatsApp, extracting data with AI, storing it in Excel, and delivering smart weekly summaries.

**Tagline:** *"Snap it. Send it. Forget it. Your AI accountant handles the rest."*

---

## 🧩 Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    INPUT CHANNELS (WhatsApp)                │
│                                                             │
│   📸 Photo of Receipt   🎤 Voice Note   💬 Text Message     │
└──────────────┬──────────────────────────────────────────────┘
               │
               ▼
┌──────────────────────────────┐
│   n8n WhatsApp Trigger       │
│   (Webhook / WhatsApp API)   │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│   Message Type Router        │
│   (Switch Node)              │
│                              │
│   Image → Gemini Vision      │
│   Audio → Transcribe → Gemini│
│   Text  → Gemini Parse       │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│   🤖 Gemini AI Processing    │
│                              │
│   Extract:                   │
│   - Vendor / Store Name      │
│   - Total Amount             │
│   - Currency                 │
│   - Category                 │
│   - Date of Purchase         │
│   - Payment Method (if any)  │
│   - Items (if readable)      │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│   ✅ Validation & Formatting │
│   (n8n Code/Function Node)   │
│                              │
│   - Validate extracted data  │
│   - Format date consistently │
│   - Assign default category  │
│     if unsure                │
│   - Flag missing fields      │
└──────────────┬───────────────┘
               │
               ▼
        ┌──────┴──────┐
        ▼             ▼
┌──────────────┐ ┌────────────────┐
│ 📊 Google    │ │ 📱 WhatsApp    │
│ Sheets       │ │ Confirmation   │
│              │ │                │
│ Append Row:  │ │ "✅ Logged!    │
│ Date, Vendor,│ │  PKR 2,500     │
│ Amount, Cat  │ │  Food - KFC    │
│ Method, Notes│ │  Feb 13, 2026" │
└──────────────┘ └────────────────┘

        ┌─────────────────────────────────┐
        │   ⏰ SCHEDULED: Every Friday     │
        │   (Cron Trigger - 6 PM)          │
        └──────────────┬──────────────────┘
                       │
                       ▼
        ┌──────────────────────────────────┐
        │   📊 Read Week's Data from Sheet │
        └──────────────┬───────────────────┘
                       │
                       ▼
        ┌──────────────────────────────────┐
        │   🤖 Gemini Analysis             │
        │                                  │
        │   - Total spent this week        │
        │   - Breakdown by category        │
        │   - Compare with last week       │
        │   - Flag unusual spending        │
        │   - Savings tips                 │
        └──────────────┬───────────────────┘
                       │
                       ▼
                ┌──────┴──────┐
                ▼             ▼
        ┌──────────────┐ ┌──────────────┐
        │ 📧 Email     │ │ 📱 WhatsApp  │
        │ Weekly       │ │ Summary      │
        │ Report       │ │ Message      │
        └──────────────┘ └──────────────┘
```

---

## 🔧 Required Tools & Services

### Core Platform
| Tool | Purpose | Cost |
|------|---------|------|
| n8n | Workflow automation engine | Free (self-hosted) or n8n Cloud free tier |
| Google Gemini API | AI processing (vision, text, analysis) | Free tier (60 requests/min) |

### Communication
| Tool | Purpose | Setup |
|------|---------|-------|
| WhatsApp Business API | Receive and send messages | Via Meta Business / Twilio / 360dialog |
| Gmail / SMTP | Send weekly email reports | Free with Google account |

### Storage
| Tool | Purpose | Setup |
|------|---------|-------|
| Google Sheets | Store expense data (acts as Excel) | Free with Google account |

### Alternative Options
| Instead of... | You can use... |
|---------------|---------------|
| Google Sheets | Microsoft Excel Online (OneDrive API) |
| WhatsApp Business API | Twilio WhatsApp Sandbox (for testing) |
| Gmail | Outlook / SendGrid |

---

## 📋 Google Sheet Structure

**Sheet Name:** `Expenses_2026`

| Column | Field | Example | Type |
|--------|-------|---------|------|
| A | ID | EXP-001 | Auto-generated |
| B | Date | 2026-02-13 | Date |
| C | Vendor | KFC | Text |
| D | Amount | 2500 | Number |
| E | Currency | PKR | Text |
| F | Category | Food & Dining | Dropdown |
| G | Payment Method | Cash | Text |
| H | Items | 2x Zinger Burger, 1x Pepsi | Text |
| I | Input Type | Photo / Voice / Text | Text |
| J | Notes | Lunch with client | Text |
| K | Week Number | 7 | Number |
| L | Timestamp | 2026-02-13 13:45:00 | DateTime |

### Expense Categories
```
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
```

---

## 🔄 n8n Workflows (Step-by-Step)

### WORKFLOW 1: Real-Time Expense Logging

#### Node 1 — WhatsApp Trigger
```
Type: Webhook / WhatsApp Business Trigger
Purpose: Listen for incoming WhatsApp messages
Output: Message object with type (text/image/audio), content, sender
```

#### Node 2 — Switch (Message Type Router)
```
Type: Switch Node
Conditions:
  - If message has image attachment → Route to "Image Processing"
  - If message has audio attachment → Route to "Audio Processing"
  - If message is text → Route to "Text Processing"
```

#### Node 3a — Image Processing (Receipt Photo)
```
Type: HTTP Request → Gemini API (Vision)
Model: gemini-2.0-flash
Endpoint: https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent

Prompt:
"""
You are an expense tracking assistant. Analyze this receipt image and extract
the following information in JSON format ONLY. No explanation, no markdown,
just pure JSON:

{
  "vendor": "store or business name",
  "amount": numeric_total_amount,
  "currency": "currency code e.g. PKR, USD",
  "category": "one of: Food & Dining, Transportation, Shopping, Bills & Utilities, Entertainment, Health & Medical, Education, Groceries, Office Supplies, Miscellaneous",
  "date": "YYYY-MM-DD format, use today if not visible",
  "payment_method": "Cash/Card/Online or Unknown",
  "items": "brief list of items if readable",
  "confidence": "high/medium/low"
}

If any field is not readable, make your best guess and set confidence to low.
"""
```

#### Node 3b — Audio Processing (Voice Note)
```
Step 1: Convert audio to text
  Type: HTTP Request → Google Speech-to-Text API or Gemini
  Purpose: Transcribe voice note

Step 2: Send transcription to Gemini
  Prompt:
  """
  You are an expense tracking assistant. The user sent a voice note
  describing an expense. Extract the details from this transcription
  and return JSON format ONLY:

  Transcription: "{{ $json.transcription }}"

  {
    "vendor": "store or business name",
    "amount": numeric_total_amount,
    "currency": "PKR",
    "category": "...",
    "date": "YYYY-MM-DD",
    "payment_method": "...",
    "items": "...",
    "confidence": "high/medium/low"
  }
  """
```

#### Node 3c — Text Processing
```
Type: HTTP Request → Gemini API
Prompt:
"""
You are an expense tracking assistant. The user described an expense
in a text message. Extract details and return JSON format ONLY:

User message: "{{ $json.message.text }}"

{
  "vendor": "store or business name",
  "amount": numeric_total_amount,
  "currency": "PKR",
  "category": "...",
  "date": "YYYY-MM-DD",
  "payment_method": "...",
  "items": "...",
  "confidence": "high/medium/low"
}
"""
```

#### Node 4 — Data Validation (Function Node)
```javascript
// Validate and clean the extracted data
const data = JSON.parse($input.first().json.response);

const validCategories = [
  "Food & Dining", "Transportation", "Shopping",
  "Bills & Utilities", "Entertainment", "Health & Medical",
  "Education", "Groceries", "Office Supplies", "Miscellaneous"
];

// Ensure category is valid
if (!validCategories.includes(data.category)) {
  data.category = "Miscellaneous";
}

// Ensure amount is a number
data.amount = parseFloat(data.amount) || 0;

// Ensure date is valid
const dateRegex = /^\d{4}-\d{2}-\d{2}$/;
if (!dateRegex.test(data.date)) {
  data.date = new Date().toISOString().split('T')[0];
}

// Generate ID
const now = new Date();
data.id = `EXP-${now.getFullYear()}${String(now.getMonth()+1).padStart(2,'0')}${String(now.getDate()).padStart(2,'0')}-${Date.now().toString().slice(-4)}`;

// Add metadata
data.timestamp = now.toISOString();
data.week_number = getWeekNumber(now);
data.input_type = $input.first().json.input_type || "text";

return [{ json: data }];

function getWeekNumber(d) {
  const onejan = new Date(d.getFullYear(), 0, 1);
  return Math.ceil(((d - onejan) / 86400000 + onejan.getDay() + 1) / 7);
}
```

#### Node 5 — Google Sheets (Append Row)
```
Type: Google Sheets Node
Operation: Append Row
Sheet: Expenses_2026
Mapping:
  A → {{ $json.id }}
  B → {{ $json.date }}
  C → {{ $json.vendor }}
  D → {{ $json.amount }}
  E → {{ $json.currency }}
  F → {{ $json.category }}
  G → {{ $json.payment_method }}
  H → {{ $json.items }}
  I → {{ $json.input_type }}
  J → {{ $json.notes }}
  K → {{ $json.week_number }}
  L → {{ $json.timestamp }}
```

#### Node 6 — WhatsApp Confirmation
```
Type: WhatsApp Send Message
To: {{ $json.sender }}
Message:
"""
✅ Expense Logged!

📍 {{ $json.vendor }}
💰 {{ $json.currency }} {{ $json.amount }}
📂 {{ $json.category }}
📅 {{ $json.date }}
🆔 {{ $json.id }}

Reply "undo" to remove this entry.
"""
```

---

### WORKFLOW 2: Weekly Summary Report (Scheduled)

#### Node 1 — Cron Trigger
```
Type: Schedule Trigger
When: Every Friday at 6:00 PM
Timezone: Asia/Karachi (or your local timezone)
```

#### Node 2 — Google Sheets (Read This Week's Data)
```
Type: Google Sheets Node
Operation: Read rows
Filter: Week_Number = current week number
```

#### Node 3 — Gemini Analysis
```
Type: HTTP Request → Gemini API
Prompt:
"""
You are a personal finance analyst. Analyze this week's expenses and create
a clear, friendly summary report.

Expense Data (JSON):
{{ JSON.stringify($json.expenses) }}

Last Week's Total: {{ $json.last_week_total }} PKR

Generate a report with:

1. TOTAL SPENT this week
2. BREAKDOWN BY CATEGORY (with amounts and percentages)
3. TOP 3 BIGGEST EXPENSES
4. COMPARISON with last week (% increase/decrease)
5. UNUSUAL SPENDING ALERTS (flag any category where spending is 2x or
   more than the weekly average)
6. ONE PRACTICAL SAVINGS TIP based on the spending pattern

Keep the tone friendly and conversational. Use emojis sparingly.
Format for both email (detailed) and WhatsApp (concise).

Return JSON:
{
  "total_spent": number,
  "currency": "PKR",
  "category_breakdown": [{"category": "", "amount": 0, "percentage": 0}],
  "top_expenses": [{"vendor": "", "amount": 0, "category": ""}],
  "vs_last_week": "+15% or -10%",
  "alerts": ["You spent 3x more on Food this week!"],
  "savings_tip": "...",
  "email_report": "full HTML formatted report",
  "whatsapp_summary": "concise text summary"
}
"""
```

#### Node 4 — Send WhatsApp Summary
```
Type: WhatsApp Send Message
Message:
"""
📊 *Weekly Expense Report*
📅 Week of {{ $json.week_start }} - {{ $json.week_end }}

💰 Total Spent: {{ $json.currency }} {{ $json.total_spent }}
📈 vs Last Week: {{ $json.vs_last_week }}

📂 *Breakdown:*
{{ $json.whatsapp_summary }}

⚠️ *Alerts:*
{{ $json.alerts.join('\n') }}

💡 *Tip:* {{ $json.savings_tip }}

📧 Detailed report sent to your email!
"""
```

#### Node 5 — Send Email Report
```
Type: Gmail / Send Email Node
To: user@email.com
Subject: "📊 Your Weekly Expense Report — {{ $json.currency }} {{ $json.total_spent }} spent"
Body: {{ $json.email_report }}  (HTML formatted)
```

---

## 🧪 Testing Checklist

### Quick Test Messages (WhatsApp)

**Text Input Tests:**
```
"Spent 1500 at KFC for lunch today"
"Uber ride to office 450 rupees"
"Paid 3200 for electricity bill"
"Bought groceries from Imtiaz 5600"
```

**Voice Note Tests:**
```
"I just paid two thousand rupees at the pharmacy for medicines"
"Had dinner at Howdy, total was thirty-five hundred including tip"
```

**Image Tests:**
- Clear receipt photo
- Blurry receipt photo (test confidence handling)
- Handwritten receipt

### Expected Behaviors
- [ ] Text messages are parsed correctly
- [ ] Receipt photos are read accurately
- [ ] Voice notes are transcribed and parsed
- [ ] Data appears in Google Sheet within 30 seconds
- [ ] WhatsApp confirmation is sent back
- [ ] Weekly report generates on schedule
- [ ] Email report is properly formatted
- [ ] Anomaly detection flags unusual spending
- [ ] Unknown categories default to "Miscellaneous"

---

## 🚨 Error Handling

| Scenario | Action |
|----------|--------|
| Gemini can't read receipt | Reply: "🔍 I couldn't read that clearly. Can you resend or type the details?" |
| Amount missing | Reply: "💰 I got the vendor but not the amount. How much was it?" |
| API rate limit hit | Queue the message, retry in 60 seconds |
| Google Sheets API down | Store in n8n internal storage, sync when available |
| Unrecognized message | Reply: "👋 Send me a receipt photo, voice note, or text like 'Spent 500 at KFC'" |

---

## 🎓 Workshop Demo Script (30 minutes)

### Minute 0-5: The Problem
```
"How many of you track your expenses? How many HATE doing it?
What if you could just snap a photo and never think about it again?"
```

### Minute 5-15: Build the Core Flow
```
Live build in n8n:
1. Create WhatsApp trigger
2. Add Gemini node with the prompt
3. Connect Google Sheets
4. Add WhatsApp reply
```

### Minute 15-20: Live Demo
```
1. Send a receipt photo to WhatsApp
2. Watch n8n process it in real time
3. Show the data appearing in Google Sheets
4. Show the confirmation message
```

### Minute 20-27: Add the Weekly Report
```
1. Create scheduled trigger
2. Add Gemini analysis node
3. Connect email node
4. Trigger it manually to show the report
```

### Minute 27-30: Wow Moment
```
"This agent will now work for you 24/7, 365 days.
No app to open. No form to fill. Just send and forget.
Your AI accountant never sleeps, never forgets, never judges
your KFC spending."
```

---

## 📦 Files & Resources Needed

```
project/
├── claude.md                  (this file — project blueprint)
├── n8n-workflows/
│   ├── expense-logger.json    (n8n workflow export — real-time logging)
│   └── weekly-report.json     (n8n workflow export — scheduled report)
├── templates/
│   ├── email-report.html      (HTML email template for weekly report)
│   └── sheet-template.xlsx    (Pre-formatted Google Sheet template)
├── prompts/
│   ├── receipt-parser.txt     (Gemini prompt for image parsing)
│   ├── voice-parser.txt       (Gemini prompt for voice transcription)
│   ├── text-parser.txt        (Gemini prompt for text parsing)
│   └── weekly-analysis.txt    (Gemini prompt for weekly analysis)
└── docs/
    ├── setup-guide.md         (Step-by-step setup instructions)
    └── troubleshooting.md     (Common issues and fixes)
```

---

## ⚡ Quick Start (5 Steps)

1. **Set up n8n** → Install locally or use n8n.cloud free tier
2. **Get Gemini API key** → https://aistudio.google.com/apikey (free)
3. **Set up WhatsApp** → Use Twilio Sandbox for testing (free trial)
4. **Create Google Sheet** → Copy the template structure above
5. **Import workflows** → Load the two n8n workflow JSON files and activate

---

## 🔮 Future Enhancements (Post-Workshop Ideas)

- **Budget Alerts:** "You've used 80% of your monthly food budget"
- **Smart Categories:** Agent learns your patterns over time
- **Multi-Currency:** Auto-convert foreign expenses
- **Recurring Detection:** "Looks like Netflix charged you again — PKR 3,000"
- **Tax Report:** Generate yearly tax-ready expense report
- **Team Mode:** Track shared/business expenses across a team
- **Voice Commands:** "How much did I spend on food this month?" → instant answer via WhatsApp
