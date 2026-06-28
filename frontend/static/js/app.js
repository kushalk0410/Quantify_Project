/**
 * app.js
 * -------
 * All frontend logic:
 *  - Fetch & render transactions
 *  - Render analytics (4 metric cards + category progress bars with %)
 *  - Add new transactions
 *  - Update category via dropdown
 *  - Search by merchant/description (no page reload)
 *  - Filter by category (no page reload)
 */

const API = "http://127.0.0.1:5000/api";

// ── Category meta: colour + emoji ─────────────────────────────────────────────
const CATEGORY_META = {
  "Food & Dining":    { color: "#ff8c42", emoji: "🍔" },
  "Travel":           { color: "#4d8aff", emoji: "🚗" },
  "Shopping":         { color: "#b06fff", emoji: "🛒" },
  "Bills & Utilities":{ color: "#ffc94d", emoji: "⚡" },
  "Entertainment":    { color: "#ff5b79", emoji: "🎬" },
  "Income":           { color: "#00e5a0", emoji: "💰" },
  "Miscellaneous":    { color: "#7b82aa", emoji: "📌" },
};

const ALL_CATEGORIES = Object.keys(CATEGORY_META);

// Master list of all transactions (loaded once, kept in memory)
let allTransactions = [];


// ── Helpers ───────────────────────────────────────────────────────────────────

function formatINR(value) {
  return "₹" + Math.abs(value).toLocaleString("en-IN");
}

function catEmoji(cat) {
  return (CATEGORY_META[cat] || CATEGORY_META["Miscellaneous"]).emoji;
}

function catColor(cat) {
  return (CATEGORY_META[cat] || CATEGORY_META["Miscellaneous"]).color;
}


// ── Build a single transaction card ───────────────────────────────────────────
function buildCard(txn) {
  const isCredit  = txn.amount >= 0;
  const typeClass = isCredit ? "credit" : "debit";
  const amountText = (isCredit ? "+" : "−") + formatINR(txn.amount);

  const card = document.createElement("div");
  card.className = "txn-card";
  card.id = `txn-${txn.id}`;
  // Store searchable text as a data attribute for fast filtering
  card.dataset.search = (txn.description + " " + (txn.merchant || "") + " " + txn.raw).toLowerCase();
  card.dataset.category = txn.category;

  // Icon circle
  const icon = document.createElement("div");
  icon.className = `txn-icon ${typeClass}`;
  icon.textContent = catEmoji(txn.category);

  // Middle info block
  const info = document.createElement("div");
  info.className = "txn-info";

  const desc = document.createElement("div");
  desc.className = "txn-desc";
  desc.textContent = txn.description;

  const meta = document.createElement("div");
  meta.className = "txn-meta";
  // Show merchant tag + timestamp
  const merchantTag = txn.merchant && txn.merchant !== "Unknown"
    ? `<span class="merchant-tag">${txn.merchant}</span> · ` : "";
  meta.innerHTML = merchantTag + (txn.timestamp || "Just now");

  info.appendChild(desc);
  info.appendChild(meta);

  // Right block: amount + category dropdown
  const right = document.createElement("div");
  right.className = "txn-right";

  const amount = document.createElement("div");
  amount.className = `txn-amount ${typeClass}`;
  amount.textContent = amountText;

  const select = document.createElement("select");
  select.className = "cat-select";
  select.style.borderColor = catColor(txn.category);

  ALL_CATEGORIES.forEach(cat => {
    const opt = document.createElement("option");
    opt.value = cat;
    opt.textContent = catEmoji(cat) + " " + cat;
    if (cat === txn.category) opt.selected = true;
    select.appendChild(opt);
  });

  select.addEventListener("change", async () => {
    const newCat = select.value;
    select.style.borderColor = catColor(newCat);
    icon.textContent = catEmoji(newCat);
    card.dataset.category = newCat;

    // Update in allTransactions array too so filters work immediately
    const t = allTransactions.find(t => t.id === txn.id);
    if (t) t.category = newCat;

    await fetch(`${API}/transactions/${txn.id}/category`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ category: newCat }),
    });

    loadSummary();
  });

  right.appendChild(amount);
  right.appendChild(select);

  card.appendChild(icon);
  card.appendChild(info);
  card.appendChild(right);

  return card;
}


// ── Render the full feed (newest first) ───────────────────────────────────────
function renderFeed(transactions) {
  const feed = document.getElementById("transaction-feed");
  feed.innerHTML = "";

  if (!transactions || transactions.length === 0) {
    feed.innerHTML = '<p class="empty-state">No transactions found.</p>';
    return;
  }

  const sorted = [...transactions].reverse();   // newest first
  const fragment = document.createDocumentFragment();
  sorted.forEach(txn => fragment.appendChild(buildCard(txn)));
  feed.appendChild(fragment);
}


// ── Analytics: 4 metric cards + category progress bars ────────────────────────
function renderSummary(summary) {
  // Balance pill in header
  const pill = document.getElementById("balance-pill");
  const bal  = summary.balance;
  const balStr = (bal >= 0 ? "+" : "−") + formatINR(bal);
  pill.textContent = "Balance: " + balStr;
  pill.className = "balance-pill " + (bal >= 0 ? "positive" : "negative");

  // Metric cards
  document.getElementById("total-income").textContent  = formatINR(summary.total_income);
  document.getElementById("total-expense").textContent = formatINR(summary.total_expense);
  document.getElementById("total-count").textContent   = summary.total_transactions;

  const netEl = document.getElementById("net-balance");
  netEl.textContent = (bal >= 0 ? "+" : "−") + formatINR(bal);
  netEl.style.color = bal >= 0 ? "var(--green)" : "var(--red)";

  // Category progress bars
  const container = document.getElementById("category-tracks");
  container.innerHTML = "";

  const byCategory = summary.by_category || {};
  if (Object.keys(byCategory).length === 0) {
    container.innerHTML = '<p class="tracks-empty">No transactions yet.</p>';
    return;
  }

  // Sort by amount descending
  const sorted = Object.entries(byCategory).sort((a, b) => b[1].amount - a[1].amount);

  sorted.forEach(([cat, data]) => {
    const pct   = data.percent;   // already computed by backend
    const color = catColor(cat);

    const row = document.createElement("div");
    row.className = "track-row";

    // Label
    const label = document.createElement("div");
    label.className = "track-label";
    label.textContent = catEmoji(cat) + " " + cat;

    // Bar track
    const barBg = document.createElement("div");
    barBg.className = "track-bar-bg";

    const barFill = document.createElement("div");
    barFill.className = "track-bar-fill";
    barFill.style.background = color;
    barFill.style.width = "0%";
    barBg.appendChild(barFill);

    // Right side: amount + percentage
    const right = document.createElement("div");
    right.className = "track-right";

    const amountEl = document.createElement("span");
    amountEl.className = "track-amount";
    amountEl.style.color = color;
    amountEl.textContent = formatINR(data.amount);

    const pctEl = document.createElement("span");
    pctEl.className = "track-pct";
    pctEl.textContent = pct + "%";

    right.appendChild(amountEl);
    right.appendChild(pctEl);

    row.appendChild(label);
    row.appendChild(barBg);
    row.appendChild(right);
    container.appendChild(row);

    // Animate bar after paint
    setTimeout(() => { barFill.style.width = pct + "%"; }, 50);
  });
}


// ── Search & filter logic (runs entirely in the browser — no API call) ─────────

function applyFilters() {
  const searchVal  = document.getElementById("search-input").value.trim().toLowerCase();
  const filterCat  = document.getElementById("cat-filter").value;
  const clearBtn   = document.getElementById("clear-search");
  const statusEl   = document.getElementById("filter-status");

  // Show/hide clear button
  clearBtn.style.display = searchVal ? "flex" : "none";

  // Filter the master list
  const filtered = allTransactions.filter(txn => {
    const matchSearch = !searchVal ||
      txn.description.toLowerCase().includes(searchVal) ||
      (txn.merchant || "").toLowerCase().includes(searchVal) ||
      txn.raw.toLowerCase().includes(searchVal);

    const matchCat = !filterCat || txn.category === filterCat;

    return matchSearch && matchCat;
  });

  // Show result count when a filter is active
  if (searchVal || filterCat) {
    statusEl.style.display = "block";
    statusEl.textContent = `Showing ${filtered.length} of ${allTransactions.length} transactions`;
  } else {
    statusEl.style.display = "none";
  }

  renderFeed(filtered);
}

function clearSearch() {
  document.getElementById("search-input").value = "";
  applyFilters();
}


// ── Data fetching ─────────────────────────────────────────────────────────────

async function loadTransactions() {
  try {
    const res  = await fetch(`${API}/transactions`);
    const data = await res.json();
    allTransactions = data;
    applyFilters();   // respect any active filter/search
  } catch (err) {
    console.error("Could not load transactions:", err);
    document.getElementById("transaction-feed").innerHTML =
      '<p class="empty-state">⚠️ Cannot connect to backend. Make sure <strong>app.py</strong> is running on port 5000.</p>';
  }
}

async function loadSummary() {
  try {
    const res  = await fetch(`${API}/summary`);
    const data = await res.json();
    renderSummary(data);
  } catch (err) {
    console.error("Could not load summary:", err);
  }
}


// ── User actions ──────────────────────────────────────────────────────────────

async function addTransaction() {
  const input   = document.getElementById("raw-input");
  const rawText = input.value.trim();

  if (!rawText) { input.focus(); return; }

  const btn = document.querySelector(".add-btn");
  btn.textContent = "Adding…";
  btn.disabled = true;

  try {
    const res = await fetch(`${API}/transactions`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ raw_text: rawText }),
    });

    if (!res.ok) {
      alert("Error adding transaction. Check the backend terminal for details.");
      return;
    }

    input.value = "";

    // Reload everything
    await Promise.all([loadTransactions(), loadSummary()]);

    // Scroll to the feed
    document.getElementById("transaction-feed").scrollIntoView({ behavior: "smooth" });

  } catch (err) {
    console.error(err);
    alert("Could not connect to backend. Is app.py running on port 5000?");
  } finally {
    btn.textContent = "Add ➜";
    btn.disabled = false;
  }
}

function fillSample(text) {
  document.getElementById("raw-input").value = text;
  document.getElementById("raw-input").focus();
}


// ── Boot ──────────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  // Enter key in textarea submits (Shift+Enter = new line)
  document.getElementById("raw-input").addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      addTransaction();
    }
  });

  loadTransactions();
  loadSummary();
});
