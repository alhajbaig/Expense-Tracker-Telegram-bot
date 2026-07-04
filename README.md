# 💰 Expensify — AI Personal Finance Assistant

> **A smart Telegram bot that understands natural language, tracks your money, scans receipts, and gives you personalized AI financial insights — all inside Telegram.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://python.org)
[![Telegram Bot](https://img.shields.io/badge/Telegram-Bot-26A5E4?logo=telegram)](https://core.telegram.org/bots)
[![Groq AI](https://img.shields.io/badge/Groq-LLaMA%203-orange)](https://groq.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## 📖 Table of Contents

- [What is Expensify?](#-what-is-expensify)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Getting Started](#-getting-started)
- [Configuration](#-configuration)
- [Usage & Examples](#-usage--examples)
- [Project Structure](#-project-structure)
- [Vibe Coded](#-vibe-coded)
- [How It Works](#-how-it-works)
- [Screenshots](#-screenshots)
- [Contributing](#-contributing)

---

## 🤖 What is Expensify?

**Expensify** is a fully AI-powered personal finance management Telegram bot. Instead of opening a separate budgeting app and manually filling forms, you simply **chat with the bot** — in plain, natural language — and it handles everything automatically.

Tell it you spent money, it logs it. Ask what you spent today, it tells you. Send a photo of a receipt, it reads it. Ask for tips, it gives you personalized AI advice. Set up a recurring bill, it auto-logs it every month.

It's your pocket accountant, available 24/7, right inside Telegram.

---

## ✨ Features

### 🗣️ Natural Language Understanding
No commands to memorize. Just talk to the bot like a friend:
- `"spent 200 on coffee"` → Logs expense automatically
- `"got paid 50000 salary"` → Records income
- `"what did I spend today?"` → Shows today's report
- `"delete the coffee expense"` → Finds and removes it
- `"set budget to 15000"` → Sets your monthly budget
- `"give me financial tips"` → AI-generated insights

### ✅ Expense & Income Tracking
- Logs every transaction with amount, category, description, and timestamp
- **14 auto-detected categories:** Food, Travel, Shopping, Entertainment, Bills, Health, Education, Fuel, Grocery, Rent, Salary, Freelance, Investment, Other
- AI picks the best category — no dropdowns, no manual tagging

### 🗑️ Delete Expenses
- Say *"delete the pizza entry"* and the bot finds matching expenses
- Tap-to-delete inline buttons for a clean, one-touch experience
- **Undo button** appears immediately after every expense is saved

### 📅 Daily & Monthly Reports
- **Today's view:** All transactions from today with net spend
- **Monthly view:** Full transaction list with totals (spent, income, savings)
- Auto-truncates long lists to keep messages clean

### 📊 Rich Financial Summary
- Total spent, income, and net savings
- Average and highest single expense
- Category breakdown with visual progress bars (`████████░░ 83%`)
- Budget utilization display

### 📈 Visual Charts
- **Pie chart** — Category-wise spending breakdown
- **Bar chart** — Daily spending trend across the month
- Sent as Telegram photos, generated with Matplotlib

### 💰 Budget Management & Smart Alerts
- Set a monthly spending budget
- Live progress bar: `🟢 ████████░░ 83%`
- **80% warning** — Heads-up before you overspend
- **100% alert** — BUDGET EXCEEDED notification after every expense

### 📸 AI Receipt Scanner (Vision AI)
- Send any photo of a receipt — the bot reads it using **LLaMA 3.2 Vision**
- Extracts merchant, total amount, and auto-categorizes
- Instantly logs the expense — no typing required
- Works with restaurant bills, grocery receipts, fuel slips, medical bills

### 🔁 Recurring Transactions
- Set up auto-recurring bills or income:
  - *"add recurring Netflix 599 on 5th"*
  - *"recurring salary 50000 on 1st"*
- Bot auto-logs them on the correct day every month
- Sends a **🔔 Recurring Payment Alert** when processed
- Background job checks every 6 hours for all users

### 💡 AI Financial Insights
- One tap on **💡 AI Insights** triggers a full analysis
- Groq LLaMA 3.3 70B generates 3–4 **personalized, actionable** tips based on your actual data
- Covers: savings rate, high-spend categories, budget status, practical advice

### 📤 CSV Export
- Downloads your full transaction history as a `.csv` file
- Opens in Excel, Google Sheets, or any spreadsheet tool

### 🧠 Conversation Memory
- Bot remembers your last 10 messages for contextual conversations
- Reference previous messages naturally: *"actually delete that"*, *"make it 450 instead"*

### 🎛️ Interactive Menu
- Rich inline keyboard always available with one-tap access to every feature
- Menus edit in-place — no chat spam

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.10+ |
| **Bot Framework** | python-telegram-bot v21+ |
| **AI (Text)** | Groq API — LLaMA 3.3 70B Versatile |
| **AI (Vision)** | Groq API — LLaMA 3.2 11B Vision Preview |
| **Database** | SQLite (via Python `sqlite3`) |
| **Charts** | Matplotlib |
| **Scheduling** | APScheduler (via JobQueue) |
| **Export** | Python built-in `csv` module |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10 or higher
- A Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- A Groq API key (free at [console.groq.com](https://console.groq.com))

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/expensify-bot.git
cd expensify-bot
```

### 2. Create a Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

Create a `.env` file in the root directory:

```env
BOT_TOKEN=your_telegram_bot_token_here
GROQ_API_KEY=your_groq_api_key_here
CURRENCY_SYMBOL=₹
```

> 💡 **Tip:** Get your bot token by messaging [@BotFather](https://t.me/BotFather) on Telegram. Get a free Groq API key at [console.groq.com](https://console.groq.com).

### 5. Run the Bot

```bash
python bot.py
```

You should see:
```
[BOT] AI Personal Finance Assistant is Running...
```

Now open Telegram, find your bot, and send `/start`!

---

## ⚙️ Configuration

All settings are managed through `config.py` and your `.env` file:

| Variable | Default | Description |
|---|---|---|
| `BOT_TOKEN` | *(required)* | Your Telegram bot token |
| `GROQ_API_KEY` | *(required)* | Your Groq cloud API key |
| `CURRENCY_SYMBOL` | `₹` | Currency symbol for all displays |
| `MEMORY_LIMIT` | `10` | Number of messages kept in conversation memory |

To change the currency to USD, simply set `CURRENCY_SYMBOL=$` in your `.env`.

---

## 💬 Usage & Examples

### Adding Expenses
```
You: spent 450 on lunch at office
Bot: ✅ Expense Saved!
     💰 Amount   :  ₹450.00
     📂 Category :  Food
     📝 Note     :  Lunch at office
```

### Checking Today
```
You: what did I spend today?
Bot: 📅 Here's what happened today:
       🍔 Lunch at office (Food) — ₹450.00
       ☕ Coffee (Food) — ₹120.00
     ━━━━━━━━━━━━━━━━━━━━
     💰 Net spent: ₹570.00
```

### Setting a Budget
```
You: set my budget to 20000
Bot: ✅ Monthly budget set!
     💰 Budget: ₹20,000/month
     I'll alert you when you reach 80% and 100% of your budget. 🔔
```

### Receipt Scanning
```
You: [sends photo of a restaurant bill]
Bot: 📸 Receipt Scanned Successfully! 🎉
     💰 Amount   :  ₹1,250.00
     📂 Category :  Food
     📝 Note     :  Dinner at restaurant
```

### Recurring Bill Setup
```
You: add recurring expense 599 for Netflix on 5th
Bot: 🔁 Recurring Expense Configured! ⚙️
     💰 Amount   :  ₹599.00
     📂 Category :  Entertainment
     📝 Note     :  Netflix
     📅 Due Day  :  Day 5 of every month
```

---

## 📁 Project Structure

```
expensify/
│
├── bot.py              # Entry point — registers all handlers, starts polling
├── handlers.py         # All Telegram message/callback handlers
├── ai.py               # Groq AI integration — routing, vision, insights
├── database.py         # SQLite schema + all database queries
├── config.py           # Configuration — API keys, constants
├── visualization.py    # Matplotlib chart generators (pie + bar)
├── export.py           # CSV export logic
│
├── .env                # Your secrets (not committed to git)
├── requirements.txt    # Python dependencies
├── expense.db          # SQLite database (auto-created on first run)
└── README.md           # You are here
```

---

## 🎵 Vibe Coded

> Yes — this entire project was **vibe coded** from start to finish. 🎧✨

No rigid specs. No Jira tickets. No lengthy planning documents. Just vibes, an AI pair-programmer, and a clear vision of what a great finance bot should feel like.

The architecture grew organically — starting from a simple expense logger, then layering on natural language understanding, then budget alerts, then receipt scanning, then recurring bills, then AI insights — one feature at a time, driven entirely by "what would make this actually useful in real life?"

Every design decision — the inline keyboard layout, the visual progress bars with `████████░░`, the warm emoji-rich message style, the way the bot talks back in a friendly tone — came from pure intuition about good UX, not from a design document.

The result is a bot that feels genuinely pleasant to use. And honestly? That's the whole point of vibe coding. Build what feels right. Ship it. Improve it. Repeat. 🚀

---

## ⚙️ How It Works

```
User sends a message
        │
        ▼
  chat() handler
        │
        ▼
  ask_ai() → Groq LLaMA 3.3 70B classifies intent
        │
        ▼
  Returns JSON: { "action": "add_expense", "amount": 450, ... }
        │
        ▼
  Dispatcher routes to the correct handler function
        │
        ▼
  Database operation (SQLite read/write)
        │
        ▼
  Formatted response + inline keyboard sent back to user
        │
        ▼
  (Background) Recurring job checks every 6 hours
```

The AI router acts as the brain — every single user message passes through it, and it decides what action to take. This means the bot handles an almost unlimited variety of phrasings for the same intent.

---

## 🤝 Contributing

Contributions are welcome! If you have ideas for new features, bug fixes, or improvements:

1. Fork the repository
2. Create a new branch: `git checkout -b feature/your-feature-name`
3. Make your changes
4. Commit: `git commit -m "Add: your feature description"`
5. Push: `git push origin feature/your-feature-name`
6. Open a Pull Request

### Ideas for Future Features
- [ ] Multi-currency support with live exchange rates
- [ ] Weekly spending digest (scheduled Telegram message every Sunday)
- [ ] Category-based spending goals (e.g., keep Food under ₹5,000)
- [ ] Split expense tracking (shared bills between users)
- [ ] Voice message support (speech-to-text → expense logging)
- [ ] Web dashboard companion (Flask/Next.js)
- [ ] Google Sheets sync

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgements

- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) — The best Telegram bot library for Python
- [Groq](https://groq.com) — Blazing-fast LLM inference that makes real-time AI feel snappy
- [Meta AI](https://ai.meta.com) — For building and open-sourcing the LLaMA 3 model family
- [Matplotlib](https://matplotlib.org) — For beautiful, zero-dependency charts

---

<div align="center">

Made with ❤️ and good vibes

**[⭐ Star this repo if it helped you!](https://github.com/yourusername/expensify-bot)**

</div>
