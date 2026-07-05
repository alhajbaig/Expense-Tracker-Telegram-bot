from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import base64
from datetime import datetime

from ai import ask_ai, format_response, analyze_receipt_image, generate_financial_insights
from config import CURRENCY_SYMBOL

from database import (
    add_transaction,
    get_today_expenses,
    get_month_expenses,
    get_month_summary,
    get_category_summary,
    delete_expense,
    search_expenses,
    get_recent_expenses,
    set_budget,
    get_budget,
    add_recurring_transaction,
    get_recurring_transactions,
    delete_recurring_transaction,
    get_due_recurring_transactions,
    mark_recurring_processed,
)

from visualization import generate_pie_chart, generate_bar_chart
from export import generate_csv
from telegram import CallbackQuery
import telegram


# ============================================================
# SAFE EDIT OR REPLY HELPER
# ============================================================

async def safe_edit_or_reply(update_or_query, text, reply_markup=None, parse_mode=None):
    """
    Safely edit a message if it's a CallbackQuery or Message and has text.
    Otherwise, send a new reply message.
    Returns the Message object.
    """
    from telegram import CallbackQuery, Message, Update

    # 1. Handle CallbackQuery
    if isinstance(update_or_query, CallbackQuery):
        try:
            if update_or_query.message and update_or_query.message.text:
                return await update_or_query.edit_message_text(
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=parse_mode
                )
        except telegram.error.BadRequest as e:
            if "not modified" in str(e).lower():
                return update_or_query.message
        except Exception:
            pass

        return await update_or_query.message.reply_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode
        )

    # 2. Handle Message
    elif isinstance(update_or_query, Message):
        try:
            if update_or_query.text:
                return await update_or_query.edit_text(
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=parse_mode
                )
        except telegram.error.BadRequest as e:
            if "not modified" in str(e).lower():
                return update_or_query
        except Exception:
            pass

        return await update_or_query.reply_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode
        )

    # 3. Handle Update
    elif isinstance(update_or_query, Update):
        # Update could be callback_query or message
        if update_or_query.callback_query:
            return await safe_edit_or_reply(update_or_query.callback_query, text, reply_markup, parse_mode)
        elif update_or_query.message:
            return await update_or_query.message.reply_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )

    # 4. Fallback (any other object with reply_text)
    try:
        return await update_or_query.reply_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode
        )
    except Exception:
        pass


# ============================================================
# INLINE KEYBOARD HELPERS
# ============================================================

def main_menu_keyboard():
    """Create the main interactive menu."""

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📅 Today", callback_data="menu_today"),
            InlineKeyboardButton("📆 This Month", callback_data="menu_month"),
        ],
        [
            InlineKeyboardButton("📊 Summary", callback_data="menu_summary"),
            InlineKeyboardButton("📈 Chart", callback_data="menu_chart"),
        ],
        [
            InlineKeyboardButton("💡 AI Insights", callback_data="menu_insights"),
            InlineKeyboardButton("🔁 Recurring", callback_data="menu_recurring"),
        ],
        [
            InlineKeyboardButton("💰 Budget", callback_data="menu_budget"),
            InlineKeyboardButton("📤 Export CSV", callback_data="menu_export"),
        ],
        [
            InlineKeyboardButton("🗑️ Delete Expense", callback_data="menu_delete"),
        ],
    ])


def after_expense_keyboard(expense_id):
    """Quick actions after saving an expense."""

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📅 Today's Total", callback_data="menu_today"),
            InlineKeyboardButton("🗑️ Undo", callback_data=f"delete_{expense_id}"),
        ],
        [
            InlineKeyboardButton("📊 Summary", callback_data="menu_summary"),
        ]
    ])


# ============================================================
# /start COMMAND
# ============================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    first_name = update.effective_user.first_name

    welcome = (
        f"Hey {first_name}! 👋✨\n\n"
        f"I'm your AI Personal Finance Assistant — "
        f"think of me as your pocket accountant! 💰\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🧠 I understand natural language, so just talk to me:\n\n"
        f"• \"spent 200 on coffee\" → I'll save it\n"
        f"• \"got paid 50000\" → I'll track income\n"
        f"• \"what did I spend today?\" → I'll show you\n"
        f"• \"delete the coffee expense\" → I'll remove it\n"
        f"• \"set budget to 15000\" → I'll track it\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n\n"
        f"Or use the menu below to get started! 👇"
    )

    await update.message.reply_text(
        welcome,
        reply_markup=main_menu_keyboard()
    )


# ============================================================
# NATURAL LANGUAGE CHAT — THE BRAIN
# ============================================================

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all text messages through AI routing."""

    user_message = update.message.text
    user_id = update.effective_user.id

    # Run recurring transaction check on interaction
    await process_due_recurring_tasks(update.get_bot(), user_id)

    # Ask AI to classify intent
    result = await ask_ai(user_message, user_id=user_id)

    # Safety: ensure result is a proper dict
    if not isinstance(result, dict):
        await update.message.reply_text(
            "🤔 I had trouble understanding that. Could you rephrase?",
            reply_markup=main_menu_keyboard()
        )
        return

    action = result.get("action", "chat")


    # ---- DISPATCH ----

    if action == "add_expense":
        await handle_add_transaction(update, result, user_id, "expense")

    elif action == "add_income":
        await handle_add_transaction(update, result, user_id, "income")

    elif action == "query_today":
        await handle_today(update, user_id)

    elif action == "query_month":
        await handle_month(update, user_id)

    elif action == "query_summary":
        await handle_summary(update, user_id)

    elif action == "delete_expense":
        keyword = result.get("keyword", "")
        await handle_delete_search(update, user_id, keyword)

    elif action == "set_budget":
        amount = result.get("amount", 0)
        await handle_set_budget(update, user_id, amount)

    elif action == "query_budget":
        await handle_query_budget(update, user_id)

    elif action == "export":
        await handle_export(update, user_id)

    elif action == "chart":
        await handle_chart(update, user_id)

    elif action == "add_recurring":
        await handle_add_recurring(update, result, user_id)

    elif action == "query_recurring":
        await handle_recurring_menu(update, user_id)

    elif action == "delete_recurring":
        keyword = result.get("keyword", "")
        await handle_delete_recurring_search(update, user_id, keyword)

    elif action == "insights":
        await handle_insights(update, user_id)

    else:
        # General chat response
        response = result.get(
            "response",
            "I'm here to help with your finances! 💰 Try saying something like \"spent 300 on dinner\"."
        )
        await update.message.reply_text(
            response,
            reply_markup=main_menu_keyboard()
        )


# ============================================================
# ADD TRANSACTION (expense / income)
# ============================================================

async def handle_add_transaction(update, result, user_id, txn_type):

    amount = result.get("amount", 0)
    category = result.get("category", "Other")
    description = result.get("description", "")

    expense_id = add_transaction(
        user_id=user_id,
        amount=amount,
        category=category,
        description=description,
        txn_type=txn_type,
    )

    if txn_type == "income":
        emoji = "💵"
        label = "Income Recorded"
    else:
        emoji = "✅"
        label = "Expense Saved"

    message = (
        f"{emoji} {label}!\n\n"
        f"💰 Amount   :  {CURRENCY_SYMBOL}{amount:,.2f}\n"
        f"📂 Category :  {category}\n"
        f"📝 Note     :  {description}\n"
    )

    # Budget check for expenses
    if txn_type == "expense":
        budget_warning = await check_budget(user_id)
        if budget_warning:
            message += f"\n{budget_warning}"

    keyboard = after_expense_keyboard(expense_id) if txn_type == "expense" else main_menu_keyboard()

    await update.message.reply_text(
        message,
        reply_markup=keyboard
    )


# ============================================================
# BUDGET CHECK (called after adding expense)
# ============================================================

async def check_budget(user_id):
    """Check if user is approaching or over budget. Returns warning string or None."""

    budget = get_budget(user_id)

    if not budget:
        return None

    summary = get_month_summary(user_id)
    total_expense = summary["total_expense"]
    percentage = (total_expense / budget) * 100

    if percentage >= 100:
        return (
            f"🚨 BUDGET EXCEEDED!\n"
            f"You've spent {CURRENCY_SYMBOL}{total_expense:,.0f} "
            f"of your {CURRENCY_SYMBOL}{budget:,.0f} budget ({percentage:.0f}%)"
        )
    elif percentage >= 80:
        return (
            f"⚠️ Budget Warning!\n"
            f"You've used {percentage:.0f}% of your "
            f"{CURRENCY_SYMBOL}{budget:,.0f} monthly budget"
        )

    return None


# ============================================================
# TODAY's EXPENSES
# ============================================================

async def handle_today(update_or_query, user_id, edit=False):

    expenses = get_today_expenses(user_id)

    if not expenses:
        text = "📭 You haven't spent anything today — great job! 🎉"
        await safe_edit_or_reply(update_or_query, text, reply_markup=main_menu_keyboard())
        return

    total = 0
    lines = []

    for exp_id, amount, category, description, txn_type in expenses:
        emoji = _category_emoji(category)
        type_label = "📈" if txn_type == "income" else ""
        lines.append(f"  {emoji} {description} ({category}) — {CURRENCY_SYMBOL}{amount:,.2f} {type_label}")
        if txn_type == "expense":
            total += amount
        else:
            total -= amount

    items_text = "\n".join(lines)

    message = (
        f"📅 Here's what happened today:\n\n"
        f"{items_text}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"💰 Net spent: {CURRENCY_SYMBOL}{total:,.2f}\n"
    )

    await safe_edit_or_reply(update_or_query, message, reply_markup=main_menu_keyboard())


async def today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await handle_today(update, update.effective_user.id)


# ============================================================
# THIS MONTH'S EXPENSES
# ============================================================

async def handle_month(update_or_query, user_id, edit=False):

    expenses = get_month_expenses(user_id)

    if not expenses:
        text = "📭 No transactions this month yet. Start tracking! 💪"
        await safe_edit_or_reply(update_or_query, text, reply_markup=main_menu_keyboard())
        return

    total_expense = 0
    total_income = 0
    lines = []

    for exp_id, amount, category, description, date, txn_type in expenses:
        emoji = _category_emoji(category)
        day = date[8:10] if date and len(date) >= 10 else "?"

        if txn_type == "income":
            lines.append(f"  📈 {description} ({category}) — +{CURRENCY_SYMBOL}{amount:,.2f}  [Day {day}]")
            total_income += amount
        else:
            lines.append(f"  {emoji} {description} ({category}) — {CURRENCY_SYMBOL}{amount:,.2f}  [Day {day}]")
            total_expense += amount

    # Show last 15 to avoid Telegram message length limit
    if len(lines) > 15:
        display_lines = lines[:15]
        display_lines.append(f"\n  ... and {len(lines) - 15} more transactions")
    else:
        display_lines = lines

    items_text = "\n".join(display_lines)

    message = (
        f"📆 This Month's Transactions\n\n"
        f"{items_text}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"💸 Total Spent   : {CURRENCY_SYMBOL}{total_expense:,.2f}\n"
        f"💵 Total Income  : {CURRENCY_SYMBOL}{total_income:,.2f}\n"
        f"💰 Net Savings   : {CURRENCY_SYMBOL}{total_income - total_expense:,.2f}\n"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📊 Summary", callback_data="menu_summary"),
            InlineKeyboardButton("📈 Chart", callback_data="menu_chart"),
        ],
        [
            InlineKeyboardButton("🏠 Menu", callback_data="menu_home"),
        ]
    ])

    await safe_edit_or_reply(update_or_query, message, reply_markup=keyboard)


async def month(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await handle_month(update, update.effective_user.id)


# ============================================================
# SUMMARY
# ============================================================

async def handle_summary(update_or_query, user_id, edit=False):

    data = get_month_summary(user_id)

    if data["expense_count"] == 0 and data["total_income"] == 0:
        text = "📭 No data this month yet. Start by telling me what you spent! 💬"
        await safe_edit_or_reply(update_or_query, text, reply_markup=main_menu_keyboard())
        return

    # Category breakdown
    categories = get_category_summary(user_id, "expense")
    cat_lines = []
    for cat, amt in categories:
        emoji = _category_emoji(cat)
        pct = (amt / data["total_expense"] * 100) if data["total_expense"] > 0 else 0
        bar = "█" * int(pct / 10) + "░" * (10 - int(pct / 10))
        cat_lines.append(f"  {emoji} {cat:<14} {CURRENCY_SYMBOL}{amt:>10,.2f}  {bar} {pct:.0f}%")

    cat_text = "\n".join(cat_lines) if cat_lines else "  No expenses yet"

    savings_emoji = "📈" if data["savings"] >= 0 else "📉"

    message = (
        f"📊 Monthly Finance Summary\n\n"
        f"💸 Total Spent     : {CURRENCY_SYMBOL}{data['total_expense']:,.2f}\n"
        f"💵 Total Income    : {CURRENCY_SYMBOL}{data['total_income']:,.2f}\n"
        f"{savings_emoji} Net Savings    : {CURRENCY_SYMBOL}{data['savings']:,.2f}\n"
        f"📝 Transactions    : {data['expense_count']}\n"
        f"💰 Avg Expense     : {CURRENCY_SYMBOL}{data['avg_expense']:,.2f}\n"
        f"🔥 Highest Expense : {CURRENCY_SYMBOL}{data['max_expense']:,.2f}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📂 Category Breakdown\n\n"
        f"{cat_text}\n"
    )

    # Budget info
    budget = get_budget(user_id)
    if budget:
        pct = (data["total_expense"] / budget) * 100
        budget_bar = "█" * int(pct / 10) + "░" * (10 - int(pct / 10))
        status = "🟢" if pct < 80 else ("🟡" if pct < 100 else "🔴")
        message += (
            f"\n━━━━━━━━━━━━━━━━━━━━\n"
            f"💰 Budget: {CURRENCY_SYMBOL}{budget:,.0f}\n"
            f"{status} Used: {pct:.0f}%  {budget_bar}\n"
        )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📈 View Chart", callback_data="menu_chart"),
            InlineKeyboardButton("📤 Export", callback_data="menu_export"),
        ],
        [
            InlineKeyboardButton("🏠 Menu", callback_data="menu_home"),
        ]
    ])

    await safe_edit_or_reply(update_or_query, message, reply_markup=keyboard)


async def summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await handle_summary(update, update.effective_user.id)


# ============================================================
# DELETE EXPENSE — SEARCH & CONFIRM
# ============================================================

async def handle_delete_search(update_or_query, user_id, keyword="", edit=False):
    """Show matching expenses as inline buttons for deletion."""

    if keyword:
        expenses = search_expenses(user_id, keyword)
    else:
        expenses = get_recent_expenses(user_id, limit=5)

    if not expenses:
        text = "🔍 No matching expenses found. Try a different keyword."
        await safe_edit_or_reply(update_or_query, text, reply_markup=main_menu_keyboard())
        return

    message = "🗑️ Which expense do you want to delete?\n\nTap one to remove it:\n"

    buttons = []
    for exp_id, amount, category, description, date, txn_type in expenses:
        day = date[8:10] if date and len(date) >= 10 else "?"
        label = f"❌ {CURRENCY_SYMBOL}{amount:,.0f} — {description} ({category}) [Day {day}]"
        buttons.append([
            InlineKeyboardButton(label, callback_data=f"delete_{exp_id}")
        ])

    buttons.append([
        InlineKeyboardButton("🔙 Cancel", callback_data="menu_home")
    ])

    keyboard = InlineKeyboardMarkup(buttons)

    await safe_edit_or_reply(update_or_query, message, reply_markup=keyboard)


async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await handle_delete_search(update, update.effective_user.id)


# ============================================================
# SET BUDGET
# ============================================================

async def handle_set_budget(update_or_query, user_id, amount, edit=False):

    if amount <= 0:
        text = "Please tell me your monthly budget amount. For example: \"set budget to 15000\""
        await safe_edit_or_reply(update_or_query, text, reply_markup=main_menu_keyboard())
        return

    set_budget(user_id, amount)

    message = (
        f"✅ Monthly budget set!\n\n"
        f"💰 Budget: {CURRENCY_SYMBOL}{amount:,.0f}/month\n\n"
        f"I'll alert you when you reach 80% and 100% of your budget. 🔔"
    )

    await safe_edit_or_reply(update_or_query, message, reply_markup=main_menu_keyboard())


async def handle_query_budget(update_or_query, user_id, edit=False):

    budget = get_budget(user_id)

    if not budget:
        text = (
            "📭 You haven't set a budget yet.\n\n"
            "Try saying: \"set budget to 15000\""
        )
        await safe_edit_or_reply(update_or_query, text, reply_markup=main_menu_keyboard())
        return

    data = get_month_summary(user_id)
    spent = data["total_expense"]
    remaining = budget - spent
    pct = (spent / budget) * 100

    budget_bar = "█" * int(pct / 10) + "░" * (10 - int(pct / 10))
    status = "🟢" if pct < 80 else ("🟡" if pct < 100 else "🔴")

    message = (
        f"💰 Budget Status\n\n"
        f"📊 Budget     : {CURRENCY_SYMBOL}{budget:,.0f}\n"
        f"💸 Spent      : {CURRENCY_SYMBOL}{spent:,.0f}\n"
        f"💵 Remaining  : {CURRENCY_SYMBOL}{remaining:,.0f}\n\n"
        f"{status} {budget_bar} {pct:.0f}%\n"
    )

    await safe_edit_or_reply(update_or_query, message, reply_markup=main_menu_keyboard())


async def budget_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await handle_query_budget(update, update.effective_user.id)


# ============================================================
# CHART
# ============================================================

async def handle_chart(update_or_query, user_id, edit=False):
    """Generate and send spending charts."""

    pie_buf = generate_pie_chart(user_id)
    bar_buf = generate_bar_chart(user_id)

    if not pie_buf and not bar_buf:
        text = "📭 Not enough data to generate charts yet. Add some expenses first! 💬"
        if edit:
            await update_or_query.edit_message_text(text, reply_markup=main_menu_keyboard())
        else:
            await update_or_query.message.reply_text(text, reply_markup=main_menu_keyboard())
        return

    # Get chat_id and bot — works for both Update and CallbackQuery
    if hasattr(update_or_query, 'effective_chat'):
        # It's an Update object
        chat_id = update_or_query.effective_chat.id
        bot = update_or_query.get_bot()
    else:
        # It's a CallbackQuery object
        chat_id = update_or_query.message.chat_id
        bot = update_or_query.message.get_bot()

    if pie_buf:
        await bot.send_photo(
            chat_id=chat_id,
            photo=pie_buf,
            caption="📊 Category-wise Spending Breakdown"
        )

    if bar_buf:
        await bot.send_photo(
            chat_id=chat_id,
            photo=bar_buf,
            caption="📈 Daily Spending Trend",
            reply_markup=main_menu_keyboard()
        )


async def chart_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await handle_chart(update, update.effective_user.id)


# ============================================================
# EXPORT CSV
# ============================================================

async def handle_export(update_or_query, user_id, edit=False):

    csv_buf = generate_csv(user_id)

    if not csv_buf:
        text = "📭 No transactions to export yet."
        if edit:
            await update_or_query.edit_message_text(text, reply_markup=main_menu_keyboard())
        else:
            await update_or_query.message.reply_text(text, reply_markup=main_menu_keyboard())
        return

    # Get chat_id and bot — works for both Update and CallbackQuery
    if hasattr(update_or_query, 'effective_chat'):
        chat_id = update_or_query.effective_chat.id
        bot = update_or_query.get_bot()
    else:
        chat_id = update_or_query.message.chat_id
        bot = update_or_query.message.get_bot()

    await bot.send_document(
        chat_id=chat_id,
        document=csv_buf,
        filename="transactions.csv",
        caption="📤 Here's your complete transaction history!",
        reply_markup=main_menu_keyboard()
    )


async def export_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await handle_export(update, update.effective_user.id)


# ============================================================
# CALLBACK QUERY — INLINE BUTTON HANDLER
# ============================================================

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all inline button presses."""

    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    data = query.data

    if data == "menu_today":
        await handle_today(query, user_id, edit=True)

    elif data == "menu_month":
        await handle_month(query, user_id, edit=True)

    elif data == "menu_summary":
        await handle_summary(query, user_id, edit=True)

    elif data == "menu_chart":
        await handle_chart(query, user_id, edit=False)

    elif data == "menu_export":
        await handle_export(query, user_id, edit=False)

    elif data == "menu_budget":
        await handle_query_budget(query, user_id, edit=True)

    elif data == "menu_insights":
        await handle_insights(query, user_id, edit=True)

    elif data == "menu_recurring":
        await handle_recurring_menu(query, user_id, edit=True)

    elif data == "menu_delrec_search":
        await handle_delete_recurring_search(query, user_id, keyword="", edit=True)

    elif data == "menu_delete":
        await handle_delete_search(query, user_id, keyword="", edit=True)

    elif data == "menu_home":
        await query.edit_message_text(
            "🏠 Main Menu\n\nWhat would you like to do?",
            reply_markup=main_menu_keyboard()
        )

    elif data.startswith("delete_"):
        expense_id = int(data.split("_")[1])
        success = delete_expense(expense_id, user_id)

        if success:
            await query.edit_message_text(
                "✅ Expense deleted successfully! 🗑️",
                reply_markup=main_menu_keyboard()
            )
        else:
            await query.edit_message_text(
                "❌ Could not delete that expense. It may have already been removed.",
                reply_markup=main_menu_keyboard()
            )

    elif data.startswith("delrec_"):
        rec_id = int(data.split("_")[1])
        success = delete_recurring_transaction(rec_id, user_id)

        if success:
            await query.edit_message_text(
                "✅ Recurring transaction deleted successfully! 🗑️",
                reply_markup=main_menu_keyboard()
            )
        else:
            await query.edit_message_text(
                "❌ Could not delete that recurring transaction.",
                reply_markup=main_menu_keyboard()
            )


# ============================================================
# CATEGORY EMOJI HELPER
# ============================================================

def _category_emoji(category):
    """Return an emoji for a category."""

    emoji_map = {
        "Food": "🍔",
        "Travel": "🚗",
        "Shopping": "🛍️",
        "Entertainment": "🎬",
        "Bills": "📄",
        "Health": "🏥",
        "Education": "📚",
        "Fuel": "⛽",
        "Grocery": "🛒",
        "Rent": "🏠",
        "Salary": "💼",
        "Freelance": "💻",
        "Investment": "📈",
        "Other": "📦",
    }

    return emoji_map.get(category, "📌")


# ============================================================
# RECEIPT SCANNER (VISION)
# ============================================================

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle receipt photo uploads using Groq Vision."""
    user_id = update.effective_user.id

    # Process due recurring items first
    await process_due_recurring_tasks(update.get_bot(), user_id)

    # Send typing/analyzing indicator
    status_msg = await update.message.reply_text("📸 Analyzing receipt photo... please wait! ⏳")

    try:
        # Get the largest photo size
        photo_file = await update.message.photo[-1].get_file()

        # Download file to bytes
        photo_bytes = await photo_file.download_as_bytearray()

        # Convert to base64
        image_base64 = base64.b64encode(photo_bytes).decode("utf-8")

        # Call Groq Vision
        result = await analyze_receipt_image(image_base64)

        # Delete status message
        await status_msg.delete()

        if result.get("is_receipt"):
            amount = result.get("amount", 0)
            category = result.get("category", "Other")
            description = result.get("description", "Receipt Scan")

            # Save expense
            expense_id = add_transaction(
                user_id=user_id,
                amount=amount,
                category=category,
                description=description,
                txn_type="expense"
            )

            message = (
                f"📸 Receipt Scanned Successfully! 🎉\n\n"
                f"💰 Amount   :  {CURRENCY_SYMBOL}{amount:,.2f}\n"
                f"📂 Category :  {category}\n"
                f"📝 Note     :  {description}\n"
            )

            # Budget check
            budget_warning = await check_budget(user_id)
            if budget_warning:
                message += f"\n{budget_warning}"

            await update.message.reply_text(
                message,
                reply_markup=after_expense_keyboard(expense_id)
            )
        else:
            await update.message.reply_text(
                "❌ I couldn't identify this photo as a receipt or extract transaction details. "
                "Please make sure the text is clear, well-lit, and readable! 📝",
                reply_markup=main_menu_keyboard()
            )

    except Exception as e:
        print(f"Receipt parsing error: {e}")
        try:
            await status_msg.delete()
        except Exception:
            pass
        await update.message.reply_text(
            "⚠️ An error occurred while processing the photo. Please try again later!",
            reply_markup=main_menu_keyboard()
        )


# ============================================================
# AI FINANCIAL INSIGHTS
# ============================================================

async def handle_insights(update_or_query, user_id, edit=False):
    """Generate and present personalized financial insights."""

    # Get monthly summary
    summary_data = get_month_summary(user_id)

    # Check if there is data
    if summary_data["expense_count"] == 0 and summary_data["total_income"] == 0:
        text = "📭 I need some transaction history to calculate insights. Add some expenses or income first! 💬"
        await safe_edit_or_reply(update_or_query, text, reply_markup=main_menu_keyboard())
        return

    # Get category breakdown
    categories_data = get_category_summary(user_id, "expense")

    # Get recent transactions
    recent_txns = get_recent_expenses(user_id, limit=5)

    # Get budget
    budget = get_budget(user_id)

    # Show loading status
    status_msg = await safe_edit_or_reply(update_or_query, "💡 Running AI analysis on your monthly transactions... ⏳")

    # Call AI insights
    insights = await generate_financial_insights(
        summary_data=summary_data,
        categories_data=categories_data,
        recent_txns=recent_txns,
        budget=budget,
        currency_symbol=CURRENCY_SYMBOL
    )

    message = (
        f"💡 AI Financial Insights\n"
        f"━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{insights}\n"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📊 Summary", callback_data="menu_summary"),
            InlineKeyboardButton("🏠 Menu", callback_data="menu_home"),
        ]
    ])

    await safe_edit_or_reply(status_msg, message, reply_markup=keyboard)


# ============================================================
# RECURRING TRANSACTIONS MENU
# ============================================================

async def handle_recurring_menu(update_or_query, user_id, edit=False):
    """Show the user's configured recurring expenses and income."""

    recurrings = get_recurring_transactions(user_id)

    if not recurrings:
        message = (
            f"🔁 Recurring Transactions\n"
            f"━━━━━━━━━━━━━━━━━━━━\n\n"
            f"You don't have any recurring transactions configured yet.\n\n"
            f"💡 *To set one up, simply say:*\n"
            f"• _\"add recurring expense 1500 for Netflix on 5th\"_\n"
            f"• _\"recurring income 50000 on 1st for salary\"_\n"
        )
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Menu", callback_data="menu_home")]])
    else:
        lines = []
        for rec_id, amount, category, description, txn_type, day, _ in recurrings:
            emoji = _category_emoji(category)
            type_lbl = "📈" if txn_type == "income" else "📉"
            lines.append(
                f"• {type_lbl} {description} ({category}) — "
                f"*{CURRENCY_SYMBOL}{amount:,.2f}* on day *{day}* [ID: {rec_id}]"
            )

        items_text = "\n".join(lines)

        message = (
            f"🔁 Configured Recurring Transactions\n"
            f"━━━━━━━━━━━━━━━━━━━━\n\n"
            f"{items_text}\n\n"
            f"💡 *To add more, say:*\n"
            f"• _\"recurring expense 1000 for GYM on 10th\"_\n"
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🗑️ Delete Recurring", callback_data="menu_delrec_search")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu_home")]
        ])

    await safe_edit_or_reply(update_or_query, message, parse_mode="Markdown", reply_markup=keyboard)


# ============================================================
# ADD RECURRING
# ============================================================

async def handle_add_recurring(update, result, user_id):
    """Save a recurring transaction configuration."""
    amount = result.get("amount", 0)
    category = result.get("category", "Other")
    description = result.get("description", "Recurring")
    txn_type = result.get("type", "expense")
    day_of_month = result.get("day_of_month", 1)

    # Bound check day of month
    if not (1 <= day_of_month <= 31):
        day_of_month = 1

    add_recurring_transaction(
        user_id=user_id,
        amount=amount,
        category=category,
        description=description,
        txn_type=txn_type,
        day_of_month=day_of_month
    )

    type_lbl = "Income" if txn_type == "income" else "Expense"

    message = (
        f"🔁 Recurring {type_lbl} Configured! ⚙️\n\n"
        f"💰 Amount   :  {CURRENCY_SYMBOL}{amount:,.2f}\n"
        f"📂 Category :  {category}\n"
        f"📝 Note     :  {description}\n"
        f"📅 Due Day  :  Day {day_of_month} of every month\n\n"
        f"I will auto-log this on the {day_of_month}th of every month. 🗓️"
    )

    await update.message.reply_text(
        message,
        reply_markup=main_menu_keyboard()
    )


# ============================================================
# DELETE RECURRING
# ============================================================

async def handle_delete_recurring_search(update_or_query, user_id, keyword="", edit=False):
    """Show recurring items as buttons to delete them."""
    recurrings = get_recurring_transactions(user_id)

    # Filter by keyword if provided
    if keyword:
        recurrings = [
            r for r in recurrings
            if keyword.lower() in r[3].lower() or keyword.lower() in r[2].lower() or str(r[0]) == keyword
        ]

    if not recurrings:
        text = "🔍 No matching recurring configurations found."
        await safe_edit_or_reply(update_or_query, text, reply_markup=main_menu_keyboard())
        return

    message = "🗑️ Choose a recurring item to remove:\n"

    buttons = []
    for rec_id, amount, category, description, txn_type, day, _ in recurrings:
        type_lbl = "📈" if txn_type == "income" else "📉"
        label = f"❌ {type_lbl} {CURRENCY_SYMBOL}{amount:,.0f} — {description} (Day {day})"
        buttons.append([
            InlineKeyboardButton(label, callback_data=f"delrec_{rec_id}")
        ])

    buttons.append([
        InlineKeyboardButton("🔙 Cancel", callback_data="menu_recurring")
    ])

    keyboard = InlineKeyboardMarkup(buttons)

    await safe_edit_or_reply(update_or_query, message, reply_markup=keyboard)


# ============================================================
# PROCESS DUE RECURRING TASKS
# ============================================================

async def process_due_recurring_tasks(bot, user_id):
    """Check for due recurring transactions and log them."""
    now = datetime.now()
    current_day = now.day
    current_month_str = now.strftime("%Y-%m")

    due = get_due_recurring_transactions(user_id, current_day, current_month_str)

    for rec_id, amount, category, description, txn_type, day in due:
        # Create transaction
        add_transaction(
            user_id=user_id,
            amount=amount,
            category=category,
            description=f"🔁 Recurring: {description}",
            txn_type=txn_type
        )

        # Mark processed
        mark_recurring_processed(rec_id, current_month_str)

        # Notify user
        type_lbl = "Income logged" if txn_type == "income" else "Expense logged"
        emoji = "📈" if txn_type == "income" else "📉"

        try:
            await bot.send_message(
                chat_id=user_id,
                text=(
                    f"🔔 *Recurring Payment Alert!*\n\n"
                    f"{emoji} {type_lbl}:\n"
                    f"💰 Amount   :  {CURRENCY_SYMBOL}{amount:,.2f}\n"
                    f"📂 Category :  {category}\n"
                    f"📝 Note     :  {description}"
                ),
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"Error sending recurring notification to {user_id}: {e}")


# ============================================================
# GLOBAL ERROR HANDLER
# ============================================================

import traceback

async def error_handler(update, context):
    """Log the error and send a friendly message to the user."""

    # Log full traceback to console
    tb = "".join(traceback.format_exception(None, context.error, context.error.__traceback__))
    print(f"\n[ERROR] UNHANDLED EXCEPTION:\n{tb}")

    # Try to notify the user
    try:
        if update and hasattr(update, "effective_message") and update.effective_message:
            await update.effective_message.reply_text(
                "⚠️ Oops! Something went wrong on my end. Please try again in a moment. 🙏",
                reply_markup=main_menu_keyboard()
            )
        elif update and hasattr(update, "callback_query") and update.callback_query:
            await update.callback_query.answer(
                "⚠️ Something went wrong. Please try again.",
                show_alert=True
            )
    except Exception:
        pass