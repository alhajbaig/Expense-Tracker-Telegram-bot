import sqlite3


# ----------------------------------------------------
# DATABASE CONNECTION
# ----------------------------------------------------

connection = sqlite3.connect(
    "expense.db",
    check_same_thread=False
)

cursor = connection.cursor()


# ----------------------------------------------------
# CREATE TABLE
# ----------------------------------------------------

def create_table():

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses(

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            amount REAL NOT NULL,

            category TEXT NOT NULL,

            description TEXT NOT NULL,

            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
    """)

    connection.commit()


# ----------------------------------------------------
# ADD EXPENSE
# ----------------------------------------------------

def add_expense(user_id, amount, category, description):

    cursor.execute(
        """
        INSERT INTO expenses
        (user_id, amount, category, description)

        VALUES (?, ?, ?, ?)
        """,
        (user_id, amount, category, description)
    )

    connection.commit()


# ----------------------------------------------------
# TODAY'S EXPENSES
# ----------------------------------------------------

def get_today_expenses(user_id):

    cursor.execute(
        """
        SELECT amount, category, description

        FROM expenses

        WHERE user_id = ?

        AND DATE(date) = DATE('now')
        """,
        (user_id,)
    )

    return cursor.fetchall()


# ----------------------------------------------------
# MONTH EXPENSES
# ----------------------------------------------------

def get_month_expenses(user_id):

    cursor.execute(
        """
        SELECT amount, category, description

        FROM expenses

        WHERE user_id = ?

        AND strftime('%Y-%m', date)=strftime('%Y-%m','now')
        """,
        (user_id,)
    )

    return cursor.fetchall()


# ----------------------------------------------------
# MONTH SUMMARY
# ----------------------------------------------------

def get_month_summary(user_id):

    cursor.execute(
        """
        SELECT

            SUM(amount),

            COUNT(*),

            AVG(amount),

            MAX(amount)

        FROM expenses

        WHERE user_id = ?

        AND strftime('%Y-%m', date)=strftime('%Y-%m','now')
        """,
        (user_id,)
    )

    return cursor.fetchone()


# ----------------------------------------------------
# CATEGORY SUMMARY
# ----------------------------------------------------

def get_category_summary(user_id):

    cursor.execute(
        """
        SELECT

            category,

            SUM(amount)

        FROM expenses

        WHERE user_id = ?

        AND strftime('%Y-%m', date)=strftime('%Y-%m','now')

        GROUP BY category

        ORDER BY SUM(amount) DESC
        """,
        (user_id,)
    )

    return cursor.fetchall()


# ----------------------------------------------------
# CLOSE DATABASE
# ----------------------------------------------------

def close_connection():

    connection.close()