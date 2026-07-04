import sqlite3
from datetime import datetime


# ----------------------------------------------------
# DATABASE CONNECTION
# ----------------------------------------------------

connection = sqlite3.connect(
    "expense.db",
    check_same_thread=False
)

cursor = connection.cursor()


# ----------------------------------------------------
# CREATE / MIGRATE TABLES
# ----------------------------------------------------

def create_table():
    """Create tables and run auto-migrations."""

    # --- Main expenses table ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            amount REAL NOT NULL,

            category TEXT NOT NULL,

            description TEXT NOT NULL,

            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            type TEXT DEFAULT 'expense'

        )
    """)

    # --- Auto-migrate: add 'type' column if missing ---
    cursor.execute("PRAGMA table_info(expenses)")
    columns = [col[1] for col in cursor.fetchall()]

    if "type" not in columns:
        cursor.execute(
            "ALTER TABLE expenses ADD COLUMN type TEXT DEFAULT 'expense'"
        )

    # --- Budgets table ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets(

            user_id INTEGER PRIMARY KEY,

            amount REAL NOT NULL

        )
    """)

    # --- Recurring transactions table ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recurring(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            amount REAL NOT NULL,

            category TEXT NOT NULL,

            description TEXT NOT NULL,

            type TEXT DEFAULT 'expense',

            day_of_month INTEGER NOT NULL,

            last_processed_month TEXT DEFAULT ''

        )
    """)

    connection.commit()


# ----------------------------------------------------
# ADD TRANSACTION (expense or income)
# ----------------------------------------------------

def add_transaction(user_id, amount, category, description, txn_type="expense"):

    cursor.execute(
        """
        INSERT INTO expenses
        (user_id, amount, category, description, type)

        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, amount, category, description, txn_type)
    )

    connection.commit()

    # Return the ID of the inserted row
    return cursor.lastrowid


# Legacy wrapper
def add_expense(user_id, amount, category, description):
    return add_transaction(user_id, amount, category, description, "expense")


# ----------------------------------------------------
# DELETE EXPENSE
# ----------------------------------------------------

def delete_expense(expense_id, user_id):
    """Delete an expense by ID, scoped to user for safety."""

    cursor.execute(
        """
        DELETE FROM expenses
        WHERE id = ? AND user_id = ?
        """,
        (expense_id, user_id)
    )

    connection.commit()

    return cursor.rowcount > 0


# ----------------------------------------------------
# GET RECENT EXPENSES (for delete flow)
# ----------------------------------------------------

def get_recent_expenses(user_id, limit=10):
    """Get the most recent expenses with their IDs."""

    cursor.execute(
        """
        SELECT id, amount, category, description, date, type
        FROM expenses
        WHERE user_id = ?
        ORDER BY date DESC
        LIMIT ?
        """,
        (user_id, limit)
    )

    return cursor.fetchall()


# ----------------------------------------------------
# SEARCH EXPENSES (for delete by keyword)
# ----------------------------------------------------

def search_expenses(user_id, keyword):
    """Search expenses by keyword in description or category."""

    cursor.execute(
        """
        SELECT id, amount, category, description, date, type
        FROM expenses
        WHERE user_id = ?
        AND (
            LOWER(description) LIKE LOWER(?)
            OR LOWER(category) LIKE LOWER(?)
        )
        ORDER BY date DESC
        LIMIT 10
        """,
        (user_id, f"%{keyword}%", f"%{keyword}%")
    )

    return cursor.fetchall()


# ----------------------------------------------------
# TODAY'S TRANSACTIONS
# ----------------------------------------------------

def get_today_expenses(user_id):

    cursor.execute(
        """
        SELECT id, amount, category, description, type
        FROM expenses
        WHERE user_id = ?
        AND DATE(date) = DATE('now')
        ORDER BY date DESC
        """,
        (user_id,)
    )

    return cursor.fetchall()


# ----------------------------------------------------
# MONTH TRANSACTIONS
# ----------------------------------------------------

def get_month_expenses(user_id):

    cursor.execute(
        """
        SELECT id, amount, category, description, date, type
        FROM expenses
        WHERE user_id = ?
        AND strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
        ORDER BY date DESC
        """,
        (user_id,)
    )

    return cursor.fetchall()


# ----------------------------------------------------
# MONTH SUMMARY (income, expense, savings)
# ----------------------------------------------------

def get_month_summary(user_id):
    """Returns (total_expense, total_income, count, avg_expense, max_expense)."""

    # Total expense
    cursor.execute(
        """
        SELECT
            COALESCE(SUM(amount), 0),
            COUNT(*),
            COALESCE(AVG(amount), 0),
            COALESCE(MAX(amount), 0)
        FROM expenses
        WHERE user_id = ?
        AND strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
        AND type = 'expense'
        """,
        (user_id,)
    )

    expense_row = cursor.fetchone()

    # Total income
    cursor.execute(
        """
        SELECT COALESCE(SUM(amount), 0)
        FROM expenses
        WHERE user_id = ?
        AND strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
        AND type = 'income'
        """,
        (user_id,)
    )

    income_row = cursor.fetchone()

    total_expense = expense_row[0]
    expense_count = expense_row[1]
    avg_expense = expense_row[2]
    max_expense = expense_row[3]
    total_income = income_row[0]

    return {
        "total_expense": total_expense,
        "total_income": total_income,
        "expense_count": expense_count,
        "avg_expense": avg_expense,
        "max_expense": max_expense,
        "savings": total_income - total_expense,
    }


# ----------------------------------------------------
# CATEGORY SUMMARY
# ----------------------------------------------------

def get_category_summary(user_id, txn_type="expense"):

    cursor.execute(
        """
        SELECT
            category,
            SUM(amount)
        FROM expenses
        WHERE user_id = ?
        AND strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
        AND type = ?
        GROUP BY category
        ORDER BY SUM(amount) DESC
        """,
        (user_id, txn_type)
    )

    return cursor.fetchall()


# ----------------------------------------------------
# BUDGET
# ----------------------------------------------------

def set_budget(user_id, amount):
    """Set or update the monthly budget for a user."""

    cursor.execute(
        """
        INSERT INTO budgets (user_id, amount)
        VALUES (?, ?)
        ON CONFLICT(user_id) DO UPDATE SET amount = ?
        """,
        (user_id, amount, amount)
    )

    connection.commit()


def get_budget(user_id):
    """Get the monthly budget for a user. Returns None if not set."""

    cursor.execute(
        "SELECT amount FROM budgets WHERE user_id = ?",
        (user_id,)
    )

    row = cursor.fetchone()

    return row[0] if row else None


# ----------------------------------------------------
# ALL TRANSACTIONS (for CSV export)
# ----------------------------------------------------

def get_all_transactions(user_id):
    """Get all transactions for a user, ordered by date."""

    cursor.execute(
        """
        SELECT id, amount, category, description, date, type
        FROM expenses
        WHERE user_id = ?
        ORDER BY date DESC
        """,
        (user_id,)
    )

    return cursor.fetchall()


# ----------------------------------------------------
# DAILY SPENDING (for bar chart)
# ----------------------------------------------------

def get_daily_spending(user_id):
    """Get daily expense totals for the current month."""

    cursor.execute(
        """
        SELECT
            strftime('%d', date) AS day,
            SUM(amount)
        FROM expenses
        WHERE user_id = ?
        AND strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
        AND type = 'expense'
        GROUP BY strftime('%d', date)
        ORDER BY day
        """,
        (user_id,)
    )

    return cursor.fetchall()


# ----------------------------------------------------
# RECURRING TRANSACTIONS CRUD
# ----------------------------------------------------

def add_recurring_transaction(user_id, amount, category, description, txn_type="expense", day_of_month=1):
    """Add a new recurring transaction configuration."""
    cursor.execute(
        """
        INSERT INTO recurring
        (user_id, amount, category, description, type, day_of_month)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, amount, category, description, txn_type, day_of_month)
    )
    connection.commit()
    return cursor.lastrowid


def get_recurring_transactions(user_id):
    """Get all configured recurring transactions for a user."""
    cursor.execute(
        """
        SELECT id, amount, category, description, type, day_of_month, last_processed_month
        FROM recurring
        WHERE user_id = ?
        ORDER BY day_of_month
        """,
        (user_id,)
    )
    return cursor.fetchall()


def delete_recurring_transaction(recurring_id, user_id):
    """Delete a recurring transaction configuration."""
    cursor.execute(
        """
        DELETE FROM recurring
        WHERE id = ? AND user_id = ?
        """,
        (recurring_id, user_id)
    )
    connection.commit()
    return cursor.rowcount > 0


def get_due_recurring_transactions(user_id, current_day, current_month_str):
    """
    Get recurring transactions that are due.
    Due if day_of_month <= current_day AND (last_processed_month is empty or != current_month_str).
    """
    cursor.execute(
        """
        SELECT id, amount, category, description, type, day_of_month
        FROM recurring
        WHERE user_id = ?
        AND day_of_month <= ?
        AND (last_processed_month IS NULL OR last_processed_month != ?)
        """,
        (user_id, current_day, current_month_str)
    )
    return cursor.fetchall()


def mark_recurring_processed(recurring_id, current_month_str):
    """Update last_processed_month to prevent double logging in the same month."""
    cursor.execute(
        """
        UPDATE recurring
        SET last_processed_month = ?
        WHERE id = ?
        """,
        (current_month_str, recurring_id)
    )
    connection.commit()


def get_all_users_with_recurring():
    """Get all unique user_ids that have configured recurring transactions."""
    cursor.execute("SELECT DISTINCT user_id FROM recurring")
    return [row[0] for row in cursor.fetchall()]


# ----------------------------------------------------
# CLOSE DATABASE
# ----------------------------------------------------

def close_connection():

    connection.close()