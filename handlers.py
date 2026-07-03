from telegram import Update
from telegram.ext import ContextTypes

from ai import ask_ai

from database import (
    add_expense,
    get_today_expenses,
    get_month_expenses,
    get_month_summary,
    get_category_summary
)


# ----------------------------------------------------
# START COMMAND
# ----------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    first_name = update.effective_user.first_name

    await update.message.reply_text(
        f"Hello {first_name}! 👋\n\n"
        "I'm your AI Personal Finance Assistant 💰\n\n"
        "You can:\n"
        "• Chat with me naturally 🤖\n"
        "• Track your expenses 💵\n"
        "• View today's spending (/today)\n"
        "• View monthly spending (/month)\n"
        "• View analytics (/summary)"
    )


# ----------------------------------------------------
# CHAT + EXPENSE DETECTION
# ----------------------------------------------------

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_message = update.message.text

    user_id = update.effective_user.id

    result = ask_ai(user_message)

    if result["is_expense"]:

        add_expense(
            user_id=user_id,
            amount=result["amount"],
            category=result["category"],
            description=result["description"]
        )

        await update.message.reply_text(
            f"✅ Expense Saved!\n\n"
            f"💰 Amount : ₹{result['amount']:.2f}\n"
            f"📂 Category : {result['category']}\n"
            f"📝 Description : {result['description']}"
        )

    else:

        await update.message.reply_text(
            result["response"]
        )


# ----------------------------------------------------
# TODAY
# ----------------------------------------------------

async def today(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    expenses = get_today_expenses(user_id)

    if not expenses:

        await update.message.reply_text(
            "📭 No expenses found for today."
        )
        return

    message = "📅 Today's Expenses\n\n"

    total = 0

    for amount, category, description in expenses:

        message += (
            f"💰 ₹{amount:.2f} | "
            f"{category} | "
            f"{description}\n"
        )

        total += amount

    message += (
        "\n━━━━━━━━━━━━━━━━━━\n"
        f"💵 Total : ₹{total:.2f}"
    )

    await update.message.reply_text(message)


# ----------------------------------------------------
# MONTH
# ----------------------------------------------------

async def month(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    expenses = get_month_expenses(user_id)

    if not expenses:

        await update.message.reply_text(
            "📭 No expenses found this month."
        )
        return

    message = "📅 This Month's Expenses\n\n"

    total = 0

    for amount, category, description in expenses:

        message += (
            f"💰 ₹{amount:.2f} | "
            f"{category} | "
            f"{description}\n"
        )

        total += amount

    message += (
        "\n━━━━━━━━━━━━━━━━━━\n"
        f"💵 Total : ₹{total:.2f}"
    )

    await update.message.reply_text(message)


# ----------------------------------------------------
# SUMMARY
# ----------------------------------------------------

async def summary(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    summary_data = get_month_summary(user_id)

    if summary_data is None:

        await update.message.reply_text(
            "📭 No expenses found this month."
        )
        return

    total, count, average, highest = summary_data

    if total is None:

        await update.message.reply_text(
            "📭 No expenses found this month."
        )
        return

    categories = get_category_summary(user_id)

    message = (
        "📊 Monthly Expense Summary\n\n"
        f"💰 Total Spent : ₹{total:.2f}\n"
        f"📝 Transactions : {count}\n"
        f"💵 Average Expense : ₹{average:.2f}\n"
        f"🔥 Highest Expense : ₹{highest:.2f}\n\n"
        "📂 Category-wise Spending\n\n"
    )

    for category, amount in categories:

        message += (
            f"• {category:<15} ₹{amount:.2f}\n"
        )

    await update.message.reply_text(message)