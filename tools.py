"""Local JSON storage and deterministic finance tools for SpendSmart AI."""
import json
from pathlib import Path
from datetime import date

DATA_FILE = Path(__file__).resolve().parent / "expenses.json"

CATEGORY_OPTIONS = [
    "Food", "Transport", "Shopping", "Rent", "Bills",
    "Education", "Entertainment", "Health", "Other"
]
DEFAULT_BUDGETS = {
    "Food": 2500, "Transport": 1000, "Shopping": 1500,
    "Rent": 0, "Bills": 700, "Education": 500,
    "Entertainment": 800, "Health": 500, "Other": 500
}

def load_data():
    if not DATA_FILE.exists():
        data = {"monthly_income": 15000, "budgets": DEFAULT_BUDGETS.copy(), "expenses": []}
        save_data(data)
        return data
    try:
        with DATA_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        data = {"monthly_income": 15000, "budgets": DEFAULT_BUDGETS.copy(), "expenses": []}
    data.setdefault("monthly_income", 15000)
    data.setdefault("budgets", DEFAULT_BUDGETS.copy())
    data.setdefault("expenses", [])
    for cat, value in DEFAULT_BUDGETS.items():
        data["budgets"].setdefault(cat, value)
    return data

def save_data(data):
    with DATA_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def add_expense(amount, description, category="Other", tx_date=None):
    data = load_data()
    entry = {
        "date": tx_date or str(date.today()),
        "amount": float(amount),
        "description": str(description).strip(),
        "category": category if category in CATEGORY_OPTIONS else "Other"
    }
    data["expenses"].append(entry)
    save_data(data)
    return entry

def delete_expense(index):
    data = load_data()
    if 0 <= int(index) < len(data["expenses"]):
        data["expenses"].pop(int(index))
        save_data(data)
        return True
    return False

def set_budget(category, limit):
    data = load_data()
    if category not in CATEGORY_OPTIONS:
        return False
    data["budgets"][category] = float(limit)
    save_data(data)
    return True

def get_summary(data=None):
    data = data or load_data()
    by_cat = {}
    for e in data["expenses"]:
        cat = e.get("category", "Other")
        by_cat[cat] = by_cat.get(cat, 0) + float(e.get("amount", 0))
    total = sum(by_cat.values())
    top = max(by_cat, key=by_cat.get) if by_cat else None
    budget_report = []
    for cat, limit in data["budgets"].items():
        spent = by_cat.get(cat, 0)
        percent = round(spent / float(limit) * 100) if float(limit) > 0 else (100 if spent else 0)
        status = "OVER BUDGET" if spent > float(limit) else ("NEAR LIMIT" if percent >= 80 else "OK")
        budget_report.append({
            "category": cat, "spent": round(spent, 2), "limit": float(limit),
            "percent_used": percent, "status": status
        })
    return {
        "total_spent": round(total, 2),
        "by_category": by_cat,
        "top_category": top,
        "num_expenses": len(data["expenses"]),
        "budget_report": budget_report,
        "income": float(data.get("monthly_income", 15000)),
        "cash_left": float(data.get("monthly_income", 15000)) - total
    }

def analyze_spending():
    """Tool callable by the LLM: return exact totals and budget status."""
    return get_summary(load_data())

def recent_transactions(limit=10):
    return load_data()["expenses"][-int(limit):][::-1]
