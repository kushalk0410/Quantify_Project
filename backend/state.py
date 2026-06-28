"""
state.py
--------
Loads transactions from transactions.json on startup.
Saves back to the file every time a transaction is added or updated.
This means your data persists even after restarting the app.
"""

import json
import os
from datetime import datetime

# Path to the JSON file (same folder as this script)
DATA_FILE = os.path.join(os.path.dirname(__file__), "transactions.json")


# ── Load from file ────────────────────────────────────────────────────────────
def load_transactions() -> list:
    """Read transactions from the JSON file. Return empty list if file is missing or empty."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, IOError):
        return []


def save_transactions() -> None:
    """Write the current transactions list to the JSON file."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(transactions, f, ensure_ascii=False, indent=2)


# Load once at startup
transactions = load_transactions()


# ── Summary Reducer ───────────────────────────────────────────────────────────
def get_summary() -> dict:
    """
    Walk through every transaction and compute:
      - total_income      (sum of all positive amounts)
      - total_expense     (sum of all negative amounts, shown as positive)
      - total_transactions (count of all transactions)
      - balance           (income minus expense)
      - by_category       (absolute spend per category with % of total spend)
    """
    total_income  = 0.0
    total_expense = 0.0
    by_category   = {}

    for txn in transactions:
        amount   = txn["amount"]
        category = txn.get("category", "Miscellaneous")

        if amount >= 0:
            total_income += amount
        else:
            total_expense += abs(amount)

        # Accumulate per category using absolute value
        by_category[category] = by_category.get(category, 0.0) + abs(amount)

    total_spend = sum(by_category.values()) or 1  # avoid division by zero

    # Add percentage to each category
    by_category_with_pct = {
        cat: {
            "amount":  round(val, 2),
            "percent": round((val / total_spend) * 100, 1),
        }
        for cat, val in by_category.items()
    }

    return {
        "total_income":       round(total_income, 2),
        "total_expense":      round(total_expense, 2),
        "balance":            round(total_income - total_expense, 2),
        "total_transactions": len(transactions),
        "by_category":        by_category_with_pct,
    }
