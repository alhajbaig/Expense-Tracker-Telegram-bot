from groq import AsyncGroq
import groq
import asyncio
from config import GROQ_API_KEY, CATEGORIES, MEMORY_LIMIT
import json


# ---------------------------------------------
# CREATE GROQ CLIENT
# ---------------------------------------------

client = AsyncGroq(api_key=GROQ_API_KEY)


# ---------------------------------------------
# RETRY LOGIC FOR API CALLS
# ---------------------------------------------

async def call_groq_with_retry(api_call_func, *args, **kwargs):
    """Call a Groq API function with retries on rate limit or connection errors."""
    max_retries = 3
    delay = 1
    for attempt in range(max_retries):
        try:
            return await api_call_func(*args, **kwargs)
        except groq.RateLimitError as e:
            if attempt == max_retries - 1:
                raise e
            print(f"[Groq AI] Rate Limit hit. Retrying in {delay}s... Error: {e}")
            await asyncio.sleep(delay)
            delay *= 2
        except (groq.APIConnectionError, groq.APIStatusError) as e:
            if attempt == max_retries - 1:
                raise e
            print(f"[Groq AI] API Error (Attempt {attempt + 1}/{max_retries}). Retrying in {delay}s... Error: {e}")
            await asyncio.sleep(delay)
            delay *= 2


# ---------------------------------------------
# CONVERSATION MEMORY (per user)
# ---------------------------------------------

conversation_memory = {}


def get_memory(user_id):
    """Get conversation history for a user."""

    if user_id not in conversation_memory:
        conversation_memory[user_id] = []

    return conversation_memory[user_id]


def add_to_memory(user_id, role, content):
    """Add a message to user's conversation history."""

    memory = get_memory(user_id)

    memory.append({
        "role": role,
        "content": content
    })

    # Keep only the last N messages
    if len(memory) > MEMORY_LIMIT:
        conversation_memory[user_id] = memory[-MEMORY_LIMIT:]


def clear_memory(user_id):
    """Clear conversation history for a user."""

    conversation_memory[user_id] = []


# ---------------------------------------------
# SYSTEM PROMPT — UNIVERSAL ROUTER
# ---------------------------------------------

ROUTER_PROMPT = """
You are an AI Personal Finance Assistant inside a Telegram bot.

Your job is to understand the user's message and classify their INTENT.

You must respond ONLY with valid JSON. Never use markdown. Never use ```json.

---

POSSIBLE ACTIONS:

1. "add_expense" — User wants to record an expense.
   Return:
   {"action": "add_expense", "amount": <number>, "category": "<category>", "description": "<short desc>"}

2. "add_income" — User wants to record income.
   Return:
   {"action": "add_income", "amount": <number>, "category": "<category>", "description": "<short desc>"}

3. "query_today" — User asks about today's spending.
   Return:
   {"action": "query_today"}

4. "query_month" — User asks about this month's spending/expenses.
   Return:
   {"action": "query_month"}

5. "query_summary" — User wants a summary, analytics, or overview.
   Return:
   {"action": "query_summary"}

6. "delete_expense" — User wants to delete or remove an expense.
   Return:
   {"action": "delete_expense", "keyword": "<search keyword or empty string>"}

7. "set_budget" — User wants to set or change their monthly budget.
   Return:
   {"action": "set_budget", "amount": <number>}

8. "query_budget" — User asks about their budget status.
   Return:
   {"action": "query_budget"}

9. "export" — User wants to export or download their data.
   Return:
   {"action": "export"}

10. "chart" — User wants to see a chart or graph of spending.
    Return:
    {"action": "chart"}

11. "add_recurring" — User wants to set up a recurring bill, expense, or income.
    Return:
    {"action": "add_recurring", "amount": <number>, "category": "<category>", "description": "<desc>", "type": "expense" or "income", "day_of_month": <day 1-31>}

12. "query_recurring" — User wants to see list of recurring bills/transactions.
    Return:
    {"action": "query_recurring"}

13. "delete_recurring" — User wants to delete a recurring transaction.
    Return:
    {"action": "delete_recurring", "keyword": "<search keyword or ID or empty string>"}

14. "insights" — User wants AI financial tips, recommendations, or spending analysis.
    Return:
    {"action": "insights"}

15. "chat" — General conversation, greetings, questions, etc.
    Return:
    {"action": "chat", "response": "<your friendly natural response>"}

---

CATEGORIES (pick the best match):
""" + ", ".join(CATEGORIES) + """

---

RULES:
- Understand the user's intent from natural language. Examples:
  "spent 200 on pizza" → add_expense
  "got paid 50000" → add_income
  "what did I spend today?" → query_today
  "monthly report" → query_summary
  "remove the pizza entry" → delete_expense with keyword "pizza"
  "delete last expense" → delete_expense with keyword ""
  "budget 10000" → set_budget
  "show me a chart" → chart
  "export csv" → export
  "add recurring expense 1500 for netflix on 5th" → add_recurring with day_of_month=5
  "show my recurring items" → query_recurring
  "delete recurring netflix" → delete_recurring with keyword "netflix"
  "give me finance insights" → insights
  "hello" → chat
- For "chat" action, respond in a warm, friendly, helpful tone.
- Be smart about context. If user says "300 chai", it's add_expense.
- Amount must be a number, not a string.
- Description should be concise (1-4 words).
- Return ONLY valid JSON. No extra text.
"""


# ---------------------------------------------
# ASK AI — ROUTE USER INTENT
# ---------------------------------------------

async def ask_ai(user_message, user_id=None):
    """Classify user intent and extract structured data."""

    messages = [
        {
            "role": "system",
            "content": ROUTER_PROMPT
        }
    ]

    # Add conversation memory for context
    if user_id:
        memory = get_memory(user_id)
        messages.extend(memory)

    messages.append({
        "role": "user",
        "content": user_message
    })

    try:
        response = await call_groq_with_retry(
            client.chat.completions.create,
            model="llama-3.3-70b-versatile",
            temperature=0,
            response_format={"type": "json_object"},
            messages=messages
        )

        result = json.loads(
            response.choices[0].message.content
        )

        # Normalize: if model returned a list, pick the first item
        if isinstance(result, list):
            result = result[0] if result else {}

        # Ensure we always have a dict
        if not isinstance(result, dict):
            raise ValueError(f"Unexpected AI response type: {type(result)}")

        # Save to memory
        if user_id:
            add_to_memory(user_id, "user", user_message)
            add_to_memory(
                user_id, "assistant",
                response.choices[0].message.content
            )

        return result

    except Exception as e:
        print(f"ask_ai error: {e}")
        return {
            "action": "chat",
            "response": "I'm sorry, I didn't quite understand that. Could you rephrase? 🤔"
        }


# ---------------------------------------------
# FORMAT RESPONSE — NATURAL LANGUAGE OUTPUT
# ---------------------------------------------

FORMATTER_PROMPT = """
You are a friendly AI finance assistant. Given some financial data, 
create a beautiful, well-structured Telegram message.

RULES:
- Use emojis liberally but tastefully.
- Use clean formatting with line breaks.
- Be conversational and warm, not robotic.
- Use bullet points (•) for lists.
- Use ━━━ separators for sections.
- Keep it concise but informative.
- Add a helpful tip or insight at the end when appropriate.
- Never use markdown code blocks.
- Never use ```
- Currency symbol: Use the one provided in the data.
"""


async def format_response(data_description, raw_data, currency_symbol="₹"):
    """Ask AI to format data into a beautiful natural language message."""

    prompt = f"""
Format this financial data into a beautiful Telegram message.

Currency symbol: {currency_symbol}

Data type: {data_description}

Raw data:
{json.dumps(raw_data, indent=2, default=str)}
"""

    try:
        response = await call_groq_with_retry(
            client.chat.completions.create,
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            messages=[
                {"role": "system", "content": FORMATTER_PROMPT},
                {"role": "user", "content": prompt}
            ]
        )

        return response.choices[0].message.content

    except Exception:
        return None


# ---------------------------------------------
# ANALYZE RECEIPT IMAGE (VISION)
# ---------------------------------------------

async def analyze_receipt_image(image_base64):
    """Analyze a receipt photo using llama-3.2-11b-vision-preview and extract transaction info in JSON."""
    system_prompt = """
You are an AI receipt scanner. Your job is to extract purchase information from receipt images.
Extract the total amount, category, and a short description.
If you cannot identify the image as a receipt, or cannot extract transaction details, set "is_receipt" to false.

Return ONLY a valid JSON object in exactly this format:
{
    "is_receipt": true,
    "amount": 250.50,
    "category": "Food",
    "description": "McDonalds Dinner"
}

Category Rules:
- Pick the closest matching category from the list: Food, Travel, Shopping, Entertainment, Bills, Health, Education, Fuel, Grocery, Rent, Salary, Freelance, Investment, Other
- If it's a grocery receipt, use "Grocery".
- If it's a restaurant bill, coffee shop, or delivery, use "Food".
- Description should be the store name and/or key items. Keep it under 5 words.
- The amount must be the absolute total amount paid.

Never return markdown, never use ```json, never explain. Return ONLY raw JSON.
"""
    try:
        response = await call_groq_with_retry(
            client.chat.completions.create,
            model="llama-3.2-11b-vision-preview",
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text", 
                            "text": "Parse this receipt."
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_base64}"
                            }
                        }
                    ]
                }
            ]
        )
        result = json.loads(response.choices[0].message.content)
        return result
    except Exception as e:
        print(f"Vision API error: {e}")
        return {"is_receipt": False}


# ---------------------------------------------
# AI FINANCIAL INSIGHTS
# ---------------------------------------------

async def generate_financial_insights(summary_data, categories_data, recent_txns, budget=None, currency_symbol="₹"):
    """Generate personalized financial insights using Groq."""
    
    budget_str = f"{currency_symbol}{budget:,.2f}" if budget else "Not Set"

    prompt = f"""
Analyze this user's monthly financial data and provide 3-4 actionable, personalized financial insights or suggestions.
Be conversational, warm, and encourage good habits.

Currency Symbol: {currency_symbol}
Monthly Budget: {budget_str}

Summary Data:
- Total Expenses: {currency_symbol}{summary_data.get('total_expense', 0):,.2f}
- Total Income: {currency_symbol}{summary_data.get('total_income', 0):,.2f}
- Net Savings: {currency_symbol}{summary_data.get('savings', 0):,.2f}
- Average Expense Size: {currency_symbol}{summary_data.get('avg_expense', 0):,.2f}
- Largest Single Expense: {currency_symbol}{summary_data.get('max_expense', 0):,.2f}

Category-wise Spending:
{chr(10).join([f"- {cat}: {currency_symbol}{amt:,.2f}" for cat, amt in categories_data]) if categories_data else "None"}

Recent Transactions (last 5):
{chr(10).join([f"- {desc} ({cat}): {currency_symbol}{amt:,.2f} [{txn_type}]" for _, amt, cat, desc, _, txn_type in recent_txns]) if recent_txns else "None"}
"""

    system_prompt = """
You are a friendly, expert AI financial planner. Given the user's spending data, 
generate 3-4 bullet-pointed financial insights.
Guidelines:
- Analyze their savings rate (savings as a percentage of income).
- Call out high spending categories (e.g., if Food or Shopping is exceptionally high).
- Mention budget status if set (e.g. if they are over budget or spending too fast).
- Offer practical, actionable tips to save money.
- Use emojis and a supportive tone.
- Never use markdown blocks or ```.
- Keep the response short enough to read in 30 seconds.
"""

    try:
        response = await call_groq_with_retry(
            client.chat.completions.create,
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Sorry, I couldn't calculate insights right now: {str(e)}"


# ---------------------------------------------
# TEST
# ---------------------------------------------

if __name__ == "__main__":

    async def main():
        while True:
            message = input("You : ")
            result = await ask_ai(message, user_id=12345)
            print(result)

    asyncio.run(main())