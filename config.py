
from dotenv import load_dotenv
import os

load_dotenv()

# -------------------------------------------------
# API KEYS
# -------------------------------------------------

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# -------------------------------------------------
# CURRENCY CONFIG
# -------------------------------------------------

CURRENCY_SYMBOL = os.getenv("CURRENCY_SYMBOL", "₹")
CURRENCY_CODE = os.getenv("CURRENCY_CODE", "INR")

# -------------------------------------------------
# CONVERSATION MEMORY
# -------------------------------------------------

# Max number of past messages to keep per user
MEMORY_LIMIT = int(os.getenv("MEMORY_LIMIT", "10"))

# -------------------------------------------------
# EXPENSE CATEGORIES
# -------------------------------------------------

CATEGORIES = [
    "Food",
    "Travel",
    "Shopping",
    "Entertainment",
    "Bills",
    "Health",
    "Education",
    "Fuel",
    "Grocery",
    "Rent",
    "Salary",
    "Freelance",
    "Investment",
    "Other",
]
