from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
)

from config import BOT_TOKEN

from database import create_table

from handlers import (
    start,
    chat,
    today,
    month,
    summary,
)


def main():

    # Create database table if it doesn't exist
    create_table()

    # Create Telegram application
    app = Application.builder().token(BOT_TOKEN).build()

    # -----------------------------
    # Command Handlers
    # -----------------------------

    app.add_handler(CommandHandler("start", start))

    app.add_handler(CommandHandler("today", today))

    app.add_handler(CommandHandler("month", month))

    app.add_handler(CommandHandler("summary", summary))

    # -----------------------------
    # AI Chat Handler
    # -----------------------------

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            chat,
        )
    )

    print("🤖 AI Personal Finance Assistant is Running...")

    app.run_polling()


if __name__ == "__main__":
    main()