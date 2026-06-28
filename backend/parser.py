"""
parser.py
---------
Reads a raw UPI / bank SMS string and extracts:
  - amount       (positive = credited, negative = debited)
  - description  (human-friendly summary)
  - type         ("credit" or "debit")
  - category     (auto-assigned from keywords)
  - merchant     (extracted merchant name)
  - timestamp    (current date-time string)
"""

import re
from datetime import datetime

# ── Keyword → Category mapping ────────────────────────────────────────────────
# Longer / more specific phrases must come BEFORE shorter ones so they match first.
KEYWORD_CATEGORIES = [
    # ── Food & Dining ─────────────────────────────────────────────
    ("zomato",          "Food & Dining"),
    ("swiggy",          "Food & Dining"),
    ("blinkit",         "Food & Dining"),
    ("zepto",           "Food & Dining"),
    ("bigbasket",       "Food & Dining"),
    ("big basket",      "Food & Dining"),
    ("dunzo",           "Food & Dining"),
    ("dominos",         "Food & Dining"),
    ("pizza hut",       "Food & Dining"),
    ("mcdonalds",       "Food & Dining"),
    ("mcdonald",        "Food & Dining"),
    ("burger king",     "Food & Dining"),
    ("kfc",             "Food & Dining"),
    ("starbucks",       "Food & Dining"),
    ("cafe coffee day", "Food & Dining"),
    ("restaurant",      "Food & Dining"),
    ("food",            "Food & Dining"),

    # ── Travel & Transport ────────────────────────────────────────
    ("uber",            "Travel"),
    ("ola cabs",        "Travel"),
    ("ola",             "Travel"),
    ("rapido",          "Travel"),
    ("irctc",           "Travel"),
    ("makemytrip",      "Travel"),
    ("make my trip",    "Travel"),
    ("goibibo",         "Travel"),
    ("redbus",          "Travel"),
    ("yatra",           "Travel"),
    ("cleartrip",       "Travel"),
    ("metro",           "Travel"),
    ("bus ticket",      "Travel"),
    ("flight",          "Travel"),
    ("train ticket",    "Travel"),

    # ── Shopping ─────────────────────────────────────────────────
    ("amazon",          "Shopping"),
    ("flipkart",        "Shopping"),
    ("myntra",          "Shopping"),
    ("ajio",            "Shopping"),
    ("meesho",          "Shopping"),
    ("nykaa",           "Shopping"),
    ("snapdeal",        "Shopping"),
    ("shopsy",          "Shopping"),
    ("tata cliq",       "Shopping"),
    ("reliance digital","Shopping"),

    # ── Bills & Utilities ─────────────────────────────────────────
    ("airtel",          "Bills & Utilities"),
    ("jio",             "Bills & Utilities"),
    ("bsnl",            "Bills & Utilities"),
    ("vi ",             "Bills & Utilities"),   # Vodafone Idea (space prevents false matches)
    ("vodafone",        "Bills & Utilities"),
    ("electricity",     "Bills & Utilities"),
    ("bescom",          "Bills & Utilities"),
    ("tata power",      "Bills & Utilities"),
    ("gas bill",        "Bills & Utilities"),
    ("water bill",      "Bills & Utilities"),
    ("broadband",       "Bills & Utilities"),
    ("dth",             "Bills & Utilities"),
    ("recharge",        "Bills & Utilities"),
    ("utility",         "Bills & Utilities"),

    # ── Entertainment ─────────────────────────────────────────────
    ("netflix",         "Entertainment"),
    ("spotify",         "Entertainment"),
    ("hotstar",         "Entertainment"),
    ("disney+",         "Entertainment"),
    ("prime video",     "Entertainment"),
    ("amazon prime",    "Entertainment"),
    ("bookmyshow",      "Entertainment"),
    ("book my show",    "Entertainment"),
    ("pvr",             "Entertainment"),
    ("inox",            "Entertainment"),
    ("youtube premium", "Entertainment"),
    ("zee5",            "Entertainment"),
    ("sonyliv",         "Entertainment"),

    # ── Income keywords (must come last so merchant keywords win first) ───────
    ("salary",          "Income"),
    ("payroll",         "Income"),
    ("stipend",         "Income"),
    ("bonus",           "Income"),
    ("dividend",        "Income"),
    ("interest credit", "Income"),
    ("cashback",        "Income"),
    ("refund",          "Income"),
]

# Keywords that signal a credit (money coming IN)
CREDIT_KEYWORDS = [
    "credited", "received", "added", "refund", "cashback",
    "bonus", "dividend", "interest credited", "deposited",
]

# Keywords that signal a debit (money going OUT)
DEBIT_KEYWORDS = [
    "debited", "paid", "sent", "deducted", "withdrawn",
    "payment", "purchase", "spent",
]


# ── Main parser ───────────────────────────────────────────────────────────────
def parse_transaction(raw_text: str) -> dict:
    """
    Extract structured fields from a raw UPI / bank SMS alert.

    Supported formats (examples):
      "Rs. 250 debited from your account for Zomato"
      "INR 1,200 credited to your account from ABC Pvt Ltd"
      "You paid Rs. 499 to Netflix via PhonePe"
      "Received Rs. 5000 from Rahul via Google Pay"
      "₹350 sent to Swiggy"
    """
    raw_lower = raw_text.lower()

    # 1. Extract amount
    amount = _extract_amount(raw_lower)

    # 2. Determine credit or debit
    txn_type = _determine_type(raw_lower)

    # 3. Extract merchant name
    merchant = _extract_merchant(raw_text)

    # 4. Build description
    description = _build_description(merchant, txn_type, amount)

    # 5. Timestamp (current time)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    return {
        "raw":         raw_text,
        "amount":      amount if txn_type == "credit" else -amount,
        "type":        txn_type,
        "merchant":    merchant,
        "description": description,
        "category":    "Miscellaneous",   # overwritten by categorize_transaction()
        "timestamp":   timestamp,
    }


def _extract_amount(raw_lower: str) -> float:
    """Find the rupee amount in the raw text."""
    # Patterns: Rs. 1,250.50 / INR 1250 / ₹999
    pattern = r'(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d{1,2})?)'
    match = re.search(pattern, raw_lower)
    if match:
        return float(match.group(1).replace(",", ""))
    return 0.0


def _determine_type(raw_lower: str) -> str:
    """Return 'credit' or 'debit' based on keyword scan."""
    # Check debit first (more common in alerts)
    for word in DEBIT_KEYWORDS:
        if word in raw_lower:
            return "debit"
    for word in CREDIT_KEYWORDS:
        if word in raw_lower:
            return "credit"
    return "debit"   # safest default


def _extract_merchant(raw_text: str) -> str:
    """
    Extract the merchant / sender / recipient name from a raw alert.

    Strategy:
      1. Look for prepositions (to / for / from / by) followed by a name.
      2. Stop the name at noise words like "via", "order", "through", "using",
         "on", "ref", "upi", etc. so we don't grab trailing junk.
      3. Skip matches whose first word is a known filler (your, account, …).
      4. Return the first non-empty, non-filler match; fall back to "Unknown".
    """

    # Words that mean the real name has ended — stop grabbing here.
    STOP_WORDS = {
        "via", "order", "through", "using", "on", "ref", "upi",
        "app", "wallet", "bank", "account", "payment", "transaction",
        "for", "to", "from", "by", "at", "with",
        # Common trailing noise nouns after merchant names
        "ride", "subscription", "recharge", "bill", "booking",
        "delivery", "purchase", "services", "instamart",
    }

    # First words that tell us this match is not a real merchant name.
    FILLER_STARTS = {
        "your", "the", "a", "an", "my", "our",
        "account", "upi", "bank", "wallet",
    }

    # Preposition patterns — greedy word-by-word capture stopped by STOP_WORDS.
    # We capture one or more capitalised-ish tokens separated by spaces.
    patterns = [
        r'\bto\s+([A-Za-z][A-Za-z0-9&\.\'-]*(?:\s+[A-Za-z][A-Za-z0-9&\.\'-]*){0,4})',
        r'\bfor\s+([A-Za-z][A-Za-z0-9&\.\'-]*(?:\s+[A-Za-z][A-Za-z0-9&\.\'-]*){0,4})',
        r'\bfrom\s+([A-Za-z][A-Za-z0-9&\.\'-]*(?:\s+[A-Za-z][A-Za-z0-9&\.\'-]*){0,4})',
        r'\bby\s+([A-Za-z][A-Za-z0-9&\.\'-]*(?:\s+[A-Za-z][A-Za-z0-9&\.\'-]*){0,4})',
    ]

    for pat in patterns:
        match = re.search(pat, raw_text, re.IGNORECASE)
        if not match:
            continue

        # Split the captured string into individual words and stop at noise.
        words = match.group(1).split()
        clean_words = []
        for w in words:
            if w.lower() in STOP_WORDS:
                break          # stop here, don't include this word
            clean_words.append(w)

        if not clean_words:
            continue

        entity = " ".join(clean_words).strip().rstrip(".,")

        # Skip if the very first word is a filler
        if clean_words[0].lower() in FILLER_STARTS:
            continue

        if len(entity) > 1:
            return entity

    return "Unknown"


def _build_description(merchant: str, txn_type: str, amount: float) -> str:
    """Create a short human-readable summary line."""
    formatted = f"₹{amount:,.0f}"
    if txn_type == "credit":
        return f"Received {formatted} from {merchant}"
    else:
        return f"Paid {formatted} to {merchant}"


# ── Categoriser ───────────────────────────────────────────────────────────────
def categorize_transaction(raw_text: str) -> str:
    """
    Scan the raw alert for merchant / income keywords.
    The list is ordered — first match wins.
    Falls back to 'Income' for any credit transaction not matched by merchant.
    Returns 'Miscellaneous' if nothing matches.
    """
    raw_lower = raw_text.lower()

    for keyword, category in KEYWORD_CATEGORIES:
        if keyword in raw_lower:
            return category

    # No keyword matched — we don't know what this is.
    # Even if it's a credit, we can't tell whether it's a gift, loan
    # repayment, or friend transfer, so Miscellaneous is the honest default.
    return "Miscellaneous"
