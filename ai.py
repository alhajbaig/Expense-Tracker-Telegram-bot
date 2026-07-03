from groq import Groq
from config import GROQ_API_KEY
import json


# ---------------------------------------------
# CREATE GROQ CLIENT
# ---------------------------------------------

client = Groq(api_key=GROQ_API_KEY)


# ---------------------------------------------
# ASK AI
# ---------------------------------------------

def ask_ai(user_message):

    system_prompt = """
You are an AI Personal Finance Assistant.

Your job is to determine whether the user's message is an expense.

If it is an expense, respond ONLY with valid JSON in exactly this format:

{
    "is_expense": true,
    "amount": 250,
    "category": "Food",
    "description": "Pizza"
}

Rules:
- Category should be one of:
  Food
  Travel
  Shopping
  Entertainment
  Bills
  Health
  Education
  Fuel
  Grocery
  Other

- Description should be short.

---------------------------------------------------

If the message is NOT an expense, reply ONLY in this format:

{
    "is_expense": false,
    "response": "Your response here."
}

Never use markdown.

Never write ```json.

Never explain.

Return ONLY valid JSON.
"""

    response = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        temperature=0,

        messages=[

            {
                "role": "system",
                "content": system_prompt
            },

            {
                "role": "user",
                "content": user_message
            }

        ]

    )

    return json.loads(
        response.choices[0].message.content
    )


# ---------------------------------------------
# TEST
# ---------------------------------------------

if __name__ == "__main__":

    while True:

        message = input("You : ")

        result = ask_ai(message)

        print(result)