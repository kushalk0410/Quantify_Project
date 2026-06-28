# UPI Money Manager 💸

A beginner-friendly automated money manager that parses UPI/bank SMS alerts,
categorises them automatically, and shows a live spending dashboard.
All transactions are saved to a JSON file so your data persists after restart.

---

## Project Structure

```
upi-money-manager/
├── backend/
│   ├── app.py              ← Flask web server (API endpoints)
│   ├── parser.py           ← Parses raw SMS text & auto-categorises
│   ├── state.py            ← JSON file storage + summary reducer
│   ├── transactions.json   ← Your transaction data (auto-created)
│   └── requirements.txt    ← Python libraries needed
│
└── frontend/
    ├── index.html                 ← Main page
    └── static/
        ├── css/style.css          ← All styles
        └── js/app.js              ← All frontend logic
```

---

## How to Run (Step by Step)

### Step 1 — Install Python
Make sure Python 3.8+ is installed: https://www.python.org/downloads/

### Step 2 — Install backend libraries
Open a terminal and navigate to the backend folder:
```
cd upi-money-manager/backend
pip install -r requirements.txt
```

### Step 3 — Start the backend server
Still inside `backend/`, run:
```
python app.py
```
You should see: `Running on http://127.0.0.1:5000`
**Leave this terminal open.**

### Step 4 — Serve the frontend
Open a **second** terminal, go to the `frontend/` folder:
```
cd upi-money-manager/frontend
python -m http.server 8080
```
Then open your browser at: **http://localhost:8080**

---

## Features

| Feature | Description |
|---------|-------------|
| JSON Storage | Transactions saved to `transactions.json` — data survives restarts |
| Auto-categorisation | 40+ merchant keywords auto-assign categories on import |
| Income detection | Detects income via credited/received/bonus/cashback/refund keywords |
| Search | Filter by merchant name or description in real time |
| Category filter | Show only Food, Travel, Shopping, etc. without page reload |
| 4 metric cards | Income, Expense, Net Balance, and Transaction Count |
| Category bars | Animated progress bars with percentage of total spend |
| Manual override | Dropdown on every card to change category; saved immediately |

---

## Categories

| Category | Detected via |
|----------|-------------|
| 🍔 Food & Dining | Zomato, Swiggy, Blinkit, Zepto, BigBasket, Dominos, KFC… |
| 🚗 Travel | Uber, Ola, Rapido, IRCTC, MakeMyTrip, RedBus… |
| 🛒 Shopping | Amazon, Flipkart, Myntra, Meesho, Nykaa… |
| ⚡ Bills & Utilities | Airtel, Jio, BSNL, electricity, recharge, broadband… |
| 🎬 Entertainment | Netflix, Spotify, Hotstar, BookMyShow, PVR, Inox… |
| 💰 Income | credited, received, salary, bonus, cashback, refund, dividend… |
| 📌 Miscellaneous | Everything else |

---

## Sample UPI Alerts to Try

- `Rs. 350 debited for Zomato order via UPI`
- `Rs. 199 paid to Uber ride via PhonePe`
- `INR 55000 credited to your account. Salary from Infosys Ltd`
- `Rs. 1299 paid to Amazon for order #123`
- `Rs. 499 debited for Netflix subscription renewal`
- `Rs. 250 cashback credited via Google Pay`
- `Rs. 499 debited for Airtel recharge`
- `Rs. 400 paid to Blinkit via UPI`
- `Rs. 800 received from Rahul Sharma`
- `Rs. 150 paid to BigBasket order`

---

## API Reference

| Method | URL | Body | Description |
|--------|-----|------|-------------|
| GET | `/api/transactions` | — | List all transactions |
| POST | `/api/transactions` | `{"raw_text": "..."}` | Parse & save a new transaction |
| PATCH | `/api/transactions/<id>/category` | `{"category": "..."}` | Update category |
| GET | `/api/summary` | — | Income, expense, balance, counts, category breakdown |
