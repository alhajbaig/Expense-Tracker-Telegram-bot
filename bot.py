from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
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
    budget_command,
    chart_command,
    export_command,
    delete_command,
    button_callback,
    handle_photo,
    error_handler,
)


async def daily_recurring_job(context):
    """Run check for due recurring items for all active users daily."""
    try:
        from database import get_all_users_with_recurring
        from handlers import process_due_recurring_tasks

        users = get_all_users_with_recurring()
        for user_id in users:
            await process_due_recurring_tasks(context.bot, user_id)
    except Exception as e:
        print(f"Error running daily recurring job: {e}")


def main():

    # Create database table if it doesn't exist
    create_table()

    # Create Telegram application
    app = Application.builder().token(BOT_TOKEN).build()

    # Setup repeating recurring job (checks every 6 hours)
    if app.job_queue:
        app.job_queue.run_repeating(daily_recurring_job, interval=21600, first=10)

    # -----------------------------
    # Command Handlers
    # -----------------------------

    app.add_handler(CommandHandler("start", start))

    app.add_handler(CommandHandler("today", today))

    app.add_handler(CommandHandler("month", month))

    app.add_handler(CommandHandler("summary", summary))

    app.add_handler(CommandHandler("budget", budget_command))

    app.add_handler(CommandHandler("chart", chart_command))

    app.add_handler(CommandHandler("export", export_command))

    app.add_handler(CommandHandler("delete", delete_command))

    # -----------------------------
    # Inline Button Handler
    # -----------------------------

    app.add_handler(CallbackQueryHandler(button_callback))

    # -----------------------------
    # Photo Receipt Handler
    # -----------------------------

    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))

    # -----------------------------
    # AI Chat Handler (catch-all)
    # -----------------------------

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            chat,
        )
    )

    # -----------------------------
    # Global Error Handler
    # -----------------------------

    app.add_error_handler(error_handler)

    print("[BOT] AI Personal Finance Assistant is Running...")

    app.run_polling()


if __name__ == "__main__":
    main()