"""Groq tool-calling agent with a reliable offline fallback."""
import json
import os
from tools import load_data, get_summary, add_expense, set_budget, analyze_spending

SYSTEM_PROMPT = """You are SpendSmart AI, a practical personal expense advisor for a student in India.
All currency is Indian rupees (₹). Be clear, friendly, concise, and non-judgmental.
You have tools for exact spending analysis, adding an expense, and setting a category budget.
Use tools whenever the user asks to analyze/check spending, record an expense, or change a budget.
Never claim an expense was saved unless the tool confirms it. Never invent transaction records.
For savings advice, use the supplied financial context and give realistic, specific suggestions.
This is educational budgeting guidance, not professional financial advice."""

def _offline_answer(message, data):
    text = message.lower().strip()
    nums = []
    import re
    nums = re.findall(r"\d+(?:\.\d+)?", text)
    summary = get_summary(data)
    if any(w in text for w in ["spent", "paid", "bought", "expense", "add transaction", "record"]):
        if nums:
            amount = float(nums[0])
            description = re.sub(r"\b(spent|paid|bought|rs|rupees|on|for|a|an|the|expense|add|transaction|record)\b|₹|\d+(\.\d+)?", " ", text)
            description = " ".join(description.split()).strip() or "Expense"
            category = "Other"
            from tools import CATEGORY_OPTIONS
            for cat in CATEGORY_OPTIONS:
                if cat.lower() in text:
                    category = cat
                    break
            entry = add_expense(amount, description, category)
            return f"✅ Recorded **₹{amount:,.0f}** for **{entry['description']}** under **{entry['category']}**."
    if "budget" in text and ("set" in text or "change" in text or "limit" in text) and nums:
        from tools import CATEGORY_OPTIONS
        for cat in CATEGORY_OPTIONS:
            if cat.lower() in text:
                set_budget(cat, float(nums[-1]))
                return f"✅ Updated the **{cat}** budget to **₹{float(nums[-1]):,.0f}**."
        return "Tell me the category and amount, for example: **set budget Food 2500**."
    if any(w in text for w in ["budget", "limit", "over"]):
        rows = summary["budget_report"]
        alerts = [r for r in rows if r["status"] != "OK"]
        if not alerts:
            return "✅ Your recorded spending is currently within all configured category budgets."
        return "### Budget check\n" + "\n".join(
            f"- **{r['category']}**: ₹{r['spent']:,.0f} / ₹{r['limit']:,.0f} ({r['percent_used']}%) — **{r['status']}**"
            for r in alerts
        )
    if any(w in text for w in ["summary", "analyze", "analyse", "review", "total", "spending", "save", "saving", "advice", "tip", "plan"]):
        if summary["num_expenses"] == 0:
            return "You don't have any recorded expenses yet. Add a transaction first, then I can analyze it."
        top = summary["top_category"] or "None"
        tips = [
            f"Your recorded spending is **₹{summary['total_spent']:,.0f}** across **{summary['num_expenses']} transactions**.",
            f"Your highest spending category is **{top}**.",
            f"After recorded expenses, about **₹{summary['cash_left']:,.0f}** of your monthly income remains."
        ]
        for row in summary["budget_report"]:
            if row["status"] != "OK":
                tips.append(f"Review **{row['category']}**: ₹{row['spent']:,.0f} spent against a ₹{row['limit']:,.0f} budget ({row['percent_used']}% used).")
        tips.extend([
            "Set a weekly spending limit for your highest category.",
            "Pause for 24 hours before non-essential purchases.",
            "Review subscriptions and small recurring purchases once a month."
        ])
        return "### Your spending insights\n" + "\n".join(f"- {tip}" for tip in tips)
    return ("I can help you record expenses, check budgets, and review your spending.\n\n"
            "Try: **I spent 200 on lunch**, **set budget Food 2500**, **check my budgets**, "
            "or **analyze my spending**.")

def _groq_agent(message, history, data):
    from groq import Groq
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    tools = [
        {
            "type": "function",
            "function": {
                "name": "analyze_spending",
                "description": "Get exact totals, category breakdown, income remaining, and budget alerts from saved JSON data.",
                "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}
            }
        },
        {
            "type": "function",
            "function": {
                "name": "add_expense",
                "description": "Save a new transaction to the local JSON file. Use when the user explicitly says they spent or wants to record an expense.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "amount": {"type": "number"},
                        "description": {"type": "string"},
                        "category": {"type": "string", "enum": ["Food","Transport","Shopping","Rent","Bills","Education","Entertainment","Health","Other"]}
                    },
                    "required": ["amount", "description", "category"],
                    "additionalProperties": False
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "set_budget",
                "description": "Set a monthly budget for a category.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "enum": ["Food","Transport","Shopping","Rent","Bills","Education","Entertainment","Health","Other"]},
                        "limit": {"type": "number"}
                    },
                    "required": ["category", "limit"],
                    "additionalProperties": False
                }
            }
        }
    ]
    messages = [{"role":"system","content":SYSTEM_PROMPT + "\nCurrent saved finance context:\n" + json.dumps(get_summary(data), ensure_ascii=False)}]
    for item in history[-8:]:
        if item.get("role") in ("user", "assistant"):
            messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role":"user","content":message})

    for _ in range(5):
        response = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=0.2,
        )
        choice = response.choices[0]
        msg = choice.message
        if not msg.tool_calls:
            return msg.content or "I couldn't generate a response. Please try again."
        messages.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            args = json.loads(call.function.arguments or "{}")
            if call.function.name == "analyze_spending":
                result = analyze_spending()
            elif call.function.name == "add_expense":
                result = add_expense(args["amount"], args["description"], args["category"])
            elif call.function.name == "set_budget":
                result = {"success": set_budget(args["category"], args["limit"]), "category": args["category"], "limit": args["limit"]}
            else:
                result = {"error": "Unknown tool"}
            messages.append({"role":"tool","tool_call_id":call.id,"content":json.dumps(result, ensure_ascii=False)})
    return "I reached the tool-call limit. Please ask your question again."

def run_agent(message, history=None, data=None):
    history = history or []
    data = data or load_data()
    if os.getenv("GROQ_API_KEY"):
        try:
            return _groq_agent(message, history, data)
        except Exception as exc:
            return f"⚠️ Groq request failed ({exc}). I used the local demo advisor instead.\n\n" + _offline_answer(message, load_data())
    return _offline_answer(message, load_data())
