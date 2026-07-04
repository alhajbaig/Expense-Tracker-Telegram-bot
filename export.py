import csv
from io import BytesIO, StringIO

from database import get_all_transactions
from config import CURRENCY_SYMBOL


def generate_csv(user_id):
    """Generate a CSV file of all transactions for download."""

    transactions = get_all_transactions(user_id)

    if not transactions:
        return None

    string_buf = StringIO()

    writer = csv.writer(string_buf)

    # Header
    writer.writerow([
        "ID",
        "Amount",
        "Category",
        "Description",
        "Date",
        "Type"
    ])

    # Data rows
    for txn in transactions:
        writer.writerow(txn)

    # Convert to bytes for Telegram file sending
    byte_buf = BytesIO(string_buf.getvalue().encode("utf-8"))
    byte_buf.name = "transactions.csv"
    byte_buf.seek(0)

    return byte_buf
