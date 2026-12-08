import os
import pandas as pd
import streamlit as st
import plotly.express as px
from dotenv import load_dotenv

from tools import (
    load_data, save_data, add_expense, delete_expense, set_budget,
    get_summary, CATEGORY_OPTIONS, DEFAULT_BUDGETS
)
from agent import run_agent

load_dotenv()

st.set_page_config(
    page_title="SpendSmart AI",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root { --bg:#07111f; --panel:#0d1b2a; --panel2:#102337; --line:#20354a; --text:#e8f0f7; --muted:#91a4b8; --green:#10b981; --green2:#34d399; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background: radial-gradient(ellipse at 15% 0%, #10243a 0%, #07111f 42%, #07111f 100%); color:var(--text); }
.block-container { padding-top:1.6rem; padding-bottom:2rem; max-width:1450px; }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.03em; }
h1 { font-size:2.25rem !important; font-weight:800 !important; }
section[data-testid="stSidebar"] { background:#091624; border-right:1px solid #20354a; }
section[data-testid="stSidebar"] * { color:#e8f0f7; }
div[data-testid="stMetric"] { background:linear-gradient(145deg,#102337,#0c1a29); border:1px solid #20354a; padding:18px 20px; border-radius:18px; }
div[data-testid="stMetricLabel"] { color:#91a4b8; }
div[data-testid="stMetricValue"] { color:#f0f7ff; font-weight:800; }
div[data-testid="stMetricDelta"] { color:#34d399; }
div.stButton > button, div.stFormSubmitButton > button { border-radius:10px; border:1px solid #10b981; background:#10b981; color:#04140f; font-weight:700; }
div.stButton > button:hover, div.stFormSubmitButton > button:hover { background:#34d399; border-color:#34d399; color:#04140f; }
div[data-baseweb="tab-list"] { gap:8px; }
button[data-baseweb="tab"] { background:#0d1b2a; border-radius:10px 10px 0 0; }
div[data-testid="stDataFrame"] { border:1px solid #20354a; border-radius:12px; overflow:hidden; }
div[data-testid="stChatMessage"] { background:#0d1b2a; border:1px solid #20354a; border-radius:14px; }
div[data-testid="stAlert"] { border-radius:12px; }
.small-muted { color:#91a4b8; font-size:.9rem; }
.hero { padding:22px 24px; border-radius:20px; border:1px solid #20354a; background:linear-gradient(120deg,rgba(16,185,129,.12),rgba(13,27,42,.96) 55%); margin-bottom:18px; }
.pill { display:inline-block; color:#34d399; background:rgba(16,185,129,.12); border:1px solid rgba(16,185,129,.3); border-radius:99px; padding:4px 10px; font-size:.78rem; font-weight:700; }
</style>
""", unsafe_allow_html=True)

data = load_data()
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 💸 SpendSmart **AI**")
    st.caption("PERSONAL FINANCE COMPANION")
    st.divider()
    monthly_income = st.number_input("Monthly income / allowance (₹)", min_value=0, value=int(data.get("monthly_income", 15000)), step=500)
    data["monthly_income"] = monthly_income
    save_data(data)
    st.markdown("### Monthly budgets")
    for cat in CATEGORY_OPTIONS:
        current = int(data["budgets"].get(cat, DEFAULT_BUDGETS.get(cat, 1000)))
        new_limit = st.number_input(f"{cat} (₹)", min_value=0, value=current, step=100, key=f"budget_{cat}")
        if new_limit != current:
            set_budget(cat, new_limit)
    st.divider()
    if os.getenv("GROQ_API_KEY"):
        st.markdown('<span class="pill">● GROQ AI CONNECTED</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="pill">● RULE-BASED DEMO</span>', unsafe_allow_html=True)
        st.caption("Add GROQ_API_KEY to .env to enable the tool-using AI agent.")

data = load_data()
summary = get_summary(data)
expenses = data["expenses"]
total = summary["total_spent"]
income = float(data.get("monthly_income", 15000))
budget_total = sum(float(v) for v in data["budgets"].values())
remaining_budget = budget_total - total
cash_left = income - total

# ---------- Header ----------
st.markdown("""
<div class="hero">
  <span class="pill">PERSONAL FINANCE • SMART INSIGHTS</span>
  <h1 style="margin:.6rem 0 .25rem 0">Your money, <span style="color:#34d399">in control.</span></h1>
  <div class="small-muted">Track transactions, monitor your budgets, and get practical AI-powered guidance.</div>
</div>
""", unsafe_allow_html=True)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Monthly income", f"₹{income:,.0f}")
m2.metric("Total spent", f"₹{total:,.0f}")
m3.metric("Budget remaining", f"₹{remaining_budget:,.0f}", delta="Across category budgets")
m4.metric("Cash left", f"₹{cash_left:,.0f}", delta=f"{(cash_left/income*100):.0f}% of income left" if income else None)

if total > budget_total:
    st.warning("Your recorded expenses are higher than your combined category budgets. Review the budget and transaction tabs.")

tab_overview, tab_transactions, tab_analytics, tab_advisor = st.tabs(
    ["⌂  Overview", "↔  Transactions", "◫  Analytics", "✦  AI Advisor"]
)

with tab_overview:
    left, right = st.columns([1.5, 1])
    with left:
        st.subheader("Spending overview")
        if expenses:
            by_cat = pd.DataFrame([{"Category": k, "Amount": v} for k, v in summary["by_category"].items()])
            fig = px.bar(by_cat.sort_values("Amount", ascending=True), x="Amount", y="Category", orientation="h",
                         text_auto=".2s", color_discrete_sequence=["#10b981"])
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              font_color="#c9d7e5", margin=dict(l=5,r=10,t=10,b=5),
                              xaxis_title="", yaxis_title="", height=310)
            fig.update_xaxes(gridcolor="#20354a", zeroline=False)
            fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No expenses yet. Add your first transaction in the Transactions tab.")
    with right:
        st.subheader("Budget health")
        budget_rows = []
        for cat, limit in data["budgets"].items():
            spent = summary["by_category"].get(cat, 0)
            pct = min(100, int(spent / limit * 100)) if limit else (100 if spent else 0)
            budget_rows.append((cat, spent, limit, pct))
        for cat, spent, limit, pct in sorted(budget_rows, key=lambda r: -r[3])[:7]:
            st.markdown(f"**{cat}** <span style='float:right;color:#91a4b8'>₹{spent:,.0f} / ₹{limit:,.0f}</span>", unsafe_allow_html=True)
            st.progress(pct, text=f"{pct}% used")
        if not budget_rows:
            st.caption("Set category budgets in the sidebar.")
    st.subheader("Recent transactions")
    if expenses:
        recent = pd.DataFrame(expenses[-5:][::-1])
        recent = recent.rename(columns={"date":"Date", "description":"Description", "category":"Category", "amount":"Amount"})
        st.dataframe(recent, hide_index=True, use_container_width=True)
    else:
        st.caption("Your latest transactions will appear here.")

with tab_transactions:
    st.subheader("Add a transaction")
    with st.form("add_transaction", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            description = st.text_input("What did you spend on?", placeholder="e.g. Lunch at college canteen")
            amount = st.number_input("Amount (₹)", min_value=1, value=150, step=50)
        with c2:
            category = st.selectbox("Category", CATEGORY_OPTIONS)
            tx_date = st.date_input("Date")
        submitted = st.form_submit_button("＋ Add transaction", use_container_width=True)
        if submitted:
            add_expense(amount, description.strip() or category, category, str(tx_date))
            st.success("Transaction added.")
            st.rerun()
    st.divider()
    st.subheader("All transactions")
    if expenses:
        txdf = pd.DataFrame(expenses)
        display = txdf.rename(columns={"date":"Date", "description":"Description", "category":"Category", "amount":"Amount"})
        st.dataframe(display.iloc[::-1], hide_index=True, use_container_width=True)
        with st.form("delete_transaction"):
            ids = {f"{e['date']} · {e['description']} · ₹{e['amount']:,.0f} · #{i}": i for i,e in enumerate(expenses)}
            selected = st.selectbox("Select a transaction to remove", list(ids.keys()))
            delete_clicked = st.form_submit_button("Remove selected transaction")
            if delete_clicked:
                delete_expense(ids[selected])
                st.success("Transaction removed.")
                st.rerun()
    else:
        st.info("Your transaction list is empty.")

with tab_analytics:
    st.subheader("Spending analytics")
    if expenses:
        df = pd.DataFrame(expenses)
        c1, c2 = st.columns(2)
        with c1:
            pie = px.pie(df, values="amount", names="category", hole=.66,
                         color_discrete_sequence=["#10b981","#34d399","#60a5fa","#fbbf24","#a78bfa","#fb7185","#22d3ee","#94a3b8"])
            pie.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#c9d7e5", margin=dict(l=5,r=5,t=10,b=10), legend_title_text="")
            pie.update_traces(textposition="inside", textinfo="percent")
            st.plotly_chart(pie, use_container_width=True)
        with c2:
            by_day = df.groupby("date", as_index=False)["amount"].sum().sort_values("date")
            line = px.line(by_day, x="date", y="amount", markers=True, color_discrete_sequence=["#34d399"])
            line.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#c9d7e5",
                               margin=dict(l=5,r=5,t=10,b=10), xaxis_title="Date", yaxis_title="Amount (₹)")
            line.update_xaxes(gridcolor="#20354a")
            line.update_yaxes(gridcolor="#20354a")
            st.plotly_chart(line, use_container_width=True)
        st.subheader("Category breakdown")
        cat_table = df.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
        cat_table["Share"] = (cat_table["amount"] / total * 100).round(1).astype(str) + "%"
        cat_table = cat_table.rename(columns={"category":"Category","amount":"Total (₹)"})
        st.dataframe(cat_table, hide_index=True, use_container_width=True)
    else:
        st.info("Add a few transactions to unlock analytics.")

with tab_advisor:
    st.subheader("Your AI money coach")
    st.markdown("Ask about your spending, budget limits, or how to save. The agent can call analysis tools before answering.")
    starter = st.columns(3)
    quick_prompts = [
        ("Review my spending", "Analyze my spending and tell me the biggest category and three ways to save."),
        ("Check my budgets", "Check my budgets and warn me about categories near or over their limits."),
        ("Create a savings plan", "Make a practical savings plan based on my income and recorded expenses.")
    ]
    for col, (label, prompt_text) in zip(starter, quick_prompts):
        with col:
            if st.button(label, use_container_width=True, key=f"quick_{label}"):
                st.session_state.pending_prompt = prompt_text
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    user_prompt = st.chat_input("Ask your expense advisor...")
    if "pending_prompt" in st.session_state:
        user_prompt = st.session_state.pop("pending_prompt")
    if user_prompt:
        st.session_state.chat_history.append({"role":"user", "content":user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)
        with st.chat_message("assistant"):
            with st.spinner("Reviewing your finances..."):
                answer = run_agent(user_prompt, st.session_state.chat_history[:-1], data)
            st.markdown(answer)
        st.session_state.chat_history.append({"role":"assistant", "content":answer})

st.caption("SpendSmart AI • Demo project • Uses local JSON storage. Not financial advice.")
