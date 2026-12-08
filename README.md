# SpendSmart AI — Personal Expense Advisor

A premium dark fintech-style Streamlit app for recording expenses, reviewing budgets, viewing analytics, and asking a tool-using AI advisor for guidance.

## Features
- Dark navy and emerald dashboard
- Overview metrics: income, total spent, budget remaining, and cash left
- Add and delete transactions
- Category budgets and budget health indicators
- Spending charts and category breakdowns
- AI advisor with Groq function/tool calling
- Offline rule-based fallback when no API key is configured
- Local JSON persistence (`expenses.json`)

## Run in VS Code (Windows PowerShell)

Open a terminal in the folder containing `app.py`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell blocks activation, skip activation and use:
```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Enable Groq
1. Copy `.env.example` and rename the copy to `.env`.
2. Open `.env` and replace `your_groq_api_key_here` with your own key.
3. Stop Streamlit with `Ctrl+C` in the terminal and start it again:
   `python -m streamlit run app.py`

Never share your `.env` file or commit it to GitHub. Without a key, the app works in rule-based demo mode.

## Demo prompts
- `I spent 200 on lunch`
- `Set budget Food 2500`
- `Check my budgets`
- `Analyze my spending and suggest three ways to save`
- `Create a practical savings plan`

## Data storage
Transactions, income, and budgets are saved locally in `expenses.json` in the same folder as `tools.py`. Back up this file if you need to preserve your data. This is a demo application; it does not connect to a bank or financial account.
