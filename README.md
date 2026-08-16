# Operating Model Dashboard

This Streamlit app reproduces the logic in `Operating Model_v3.xlsx` and provides Downside, Base, and Upside scenarios plus editable operating assumptions.

## Run locally

```powershell
cd "C:\path\to\operating_model_dashboard"
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

The app opens at `http://localhost:8501`.

## Model coverage

- Monthly ARR roll-forward: churn/downsell, upsell, and new-logo ARR
- Capacity-driven Customer Support, Marketing, and G&A headcount
- Direct Sales and R&D hiring plans
- Revenue, COGS, gross profit, departmental opex, and EBITDA
- CapEx, working capital, FCF, ending cash, and minimum-cash reference
- Annual KPI scorecard and scenario-to-case deltas

All monetary outputs are in millions unless labeled otherwise.
