"""
app.py
------
Flask web server exposing 4 API endpoints.
All changes are persisted to transactions.json automatically.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from parser import parse_transaction, categorize_transaction
import state   # import the module so we share the same list + save function

app = Flask(__name__)
CORS(app)


@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    """Return every stored transaction."""
    return jsonify(state.transactions)


@app.route("/api/transactions", methods=["POST"])
def add_transaction():
    """
    Parse a raw UPI alert and save it.
    Request body: { "raw_text": "Rs. 250 debited for Zomato order via UPI" }
    """
    body = request.get_json()
    if not body:
        return jsonify({"error": "JSON body required"}), 400

    raw_text = body.get("raw_text", "").strip()
    if not raw_text:
        return jsonify({"error": "raw_text is required"}), 400

    # Parse the text
    transaction = parse_transaction(raw_text)

    # Auto-assign category
    transaction["category"] = categorize_transaction(raw_text)

    # Assign a unique id (max existing id + 1, or 1 if empty)
    if state.transactions:
        transaction["id"] = max(t["id"] for t in state.transactions) + 1
    else:
        transaction["id"] = 1

    # Save to list and persist to JSON file
    state.transactions.append(transaction)
    state.save_transactions()

    return jsonify(transaction), 201


@app.route("/api/transactions/<int:txn_id>/category", methods=["PATCH"])
def update_category(txn_id):
    """
    Let the user manually change a transaction's category.
    Request body: { "category": "Shopping" }
    """
    body = request.get_json()
    new_category = (body or {}).get("category", "").strip()

    if not new_category:
        return jsonify({"error": "category is required"}), 400

    for txn in state.transactions:
        if txn["id"] == txn_id:
            txn["category"] = new_category
            state.save_transactions()   # persist the change
            return jsonify(txn)

    return jsonify({"error": "Transaction not found"}), 404


@app.route("/api/summary", methods=["GET"])
def summary():
    """Return totals: income, expense, balance, transaction count, and per-category breakdown."""
    return jsonify(state.get_summary())


if __name__ == "__main__":
    app.run(debug=True, port=5000)
