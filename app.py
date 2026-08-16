import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from model import CASES, run_model

st.set_page_config(page_title="Operating Model", page_icon="◆", layout="wide")
st.markdown("""
<style>
.stApp {background: #f6f7f9; color: #16211d}
[data-testid="stSidebar"] {background: #152820}
[data-testid="stSidebar"] label, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] .stCaption {color: #f4f1e8 !important}
[data-testid="stSidebar"] button[aria-pressed="false"] * {color: #111111 !important}
[data-testid="stSidebar"] button[aria-pressed="true"] * {color: #ffffff !important}
[data-testid="stMetric"] {background:white;border:1px solid #e4e8e5;border-radius:14px;padding:18px;box-shadow:0 2px 10px rgba(20,40,32,.04)}
h1,h2,h3 {font-family: Georgia, serif; letter-spacing:-.02em}
.eyebrow {color:#708078;font-size:.78rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase}
.note {background:#e9f1ed;border-left:4px solid #39a875;padding:12px 16px;border-radius:6px}
</style>""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## Scenario Studio")
    case = st.segmented_control("Case", list(CASES), default="Downside")
    year = st.radio("Edit assumptions", ["2026", "2027"], horizontal=True)
    defaults = CASES[case][year]
    st.caption("Growth & retention")
    churn_pct = st.slider("Annual churn & downsell (%)", 0.0, 20.0, float(defaults["churn"] * 100), .5, format="%.1f%%")
    upsell_pct = st.slider("Annual upsell (%)", 0.0, 25.0, float(defaults["upsell"] * 100), .5, format="%.1f%%")
    sales_hires = st.number_input("Monthly sales hires", 0, 15, int(defaults["sales_hires"]))
    productivity_pct = st.slider("Sales productivity (%)", 20, 100, int(defaults["sales_productivity"] * 100), 5, format="%d%%")
    arr_per_rep_display = st.slider("New ARR / productive rep (index)", 25, 200, int(defaults["arr_per_rep"] * 100), 5)
    st.caption("Capacity & spend")
    rd_hires = st.number_input("Monthly R&D hires", 0, 15, int(defaults["rd_hires"]))
    arr_per_cs = st.slider("ARR / CS rep ($M)", 1.0, 5.0, float(defaults["arr_per_cs"]), .1)
    cogs_non_hc_pct = st.slider("Non-HC COGS / revenue (%)", 5, 30, int(defaults["cogs_non_hc"] * 100), 1, format="%d%%")
    opex_non_hc_pct = st.slider("Non-HC opex / revenue (%)", 1, 12, int(defaults["opex_non_hc"] * 100), 1, format="%d%%")

overrides = {year: {"churn": churn_pct / 100, "upsell": upsell_pct / 100, "sales_hires": sales_hires,
                    "sales_productivity": productivity_pct / 100, "arr_per_rep": arr_per_rep_display / 100,
                    "rd_hires": rd_hires, "arr_per_cs": arr_per_cs,
                    "cogs_non_hc": cogs_non_hc_pct / 100, "opex_non_hc": opex_non_hc_pct / 100}}
result = run_model(case, overrides)
base_result = run_model(case)
df = pd.DataFrame(result["monthly"])

st.markdown('<div class="eyebrow">Profound · Planning view</div>', unsafe_allow_html=True)
st.title("Operating Model Dashboard")
st.caption("Scenario-adjusted outlook · $ millions unless noted")

st.markdown("### Annual scorecard")
scorecard_rows = [
    ("ARR", lambda v, y: f"${v['arr']:.1f}M"),
    ("% YoY Growth", lambda v, y: f"{v['arr_growth']:.1%}"),
    ("GRR", lambda v, y: f"{v['grr']:.1%}"),
    ("NRR", lambda v, y: f"{v['nrr']:.1%}"),
    ("Gross Margin", lambda v, y: f"{v['gross_margin']:.1%}"),
    ("EBITDA", lambda v, y: f"${v['ebitda']:.1f}M"),
    ("FCF", lambda v, y: f"${v['fcf']:.1f}M"),
    ("Cash Balance", lambda v, y: f"${v['cash']:.1f}M"),
    ("# Employees", lambda v, y: f"{v['fte']:,.0f}"),
    ("YoY Change in Employee Count", lambda v, y: f"{v['fte'] - (250 if y == 2026 else result['annual'][2026]['fte']):+,.0f}"),
    ("Cash Balance", lambda v, y: f"${v['cash']:.1f}M"),
]
scorecard = pd.DataFrame(
    {str(y): [formatter(result["annual"][y], y) for _, formatter in scorecard_rows] for y in (2026, 2027)},
    index=[label for label, _ in scorecard_rows],
)
st.dataframe(scorecard, use_container_width=True, height=422)

display_year = st.segmented_control("Outlook", [2026, 2027], default=2027)
a, baseline = result["annual"][display_year], base_result["annual"][display_year]
cols = st.columns(6)
metrics = [
    ("Ending ARR", f"${a['arr']:.1f}M", f"${a['arr']-baseline['arr']:+.1f}M vs case"),
    ("Revenue", f"${a['revenue']:.1f}M", f"{a['revenue_growth']:.0%} YoY"),
    ("Gross margin", f"{a['gross_margin']:.0%}", f"{(a['gross_margin']-baseline['gross_margin'])*100:+.1f} pts vs case"),
    ("EBITDA", f"${a['ebitda']:.1f}M", f"{a['ebitda_margin']:.0%} margin"),
    ("Ending cash", f"${a['cash']:.1f}M", f"${a['fcf']:.1f}M annual FCF"),
    ("Total FTEs", f"{a['fte']:,.0f}", f"${a['arr']/a['fte']*1000:,.0f}K ARR/FTE"),
]
for col, (label, value, delta) in zip(cols, metrics):
    col.metric(label, value, delta)

st.markdown("### Monthly ARR")
fig = go.Figure()
fig.add_trace(go.Scatter(x=df.date, y=df.arr, name="Monthly ARR", line=dict(color="#176b4d", width=3)))
fig.update_layout(yaxis_title="$M", margin=dict(l=10,r=10,t=10,b=10), height=350, plot_bgcolor="white", paper_bgcolor="white", showlegend=False)
st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.markdown("### EBITDA and margin")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df.date, y=df.ebitda, name="EBITDA", marker_color=["#d66b56" if x < 0 else "#39a875" for x in df.ebitda]))
    fig.add_trace(go.Scatter(x=df.date, y=df.ebitda_margin, name="EBITDA margin", yaxis="y2", line=dict(color="#163f31", width=3)))
    fig.update_layout(yaxis_title="EBITDA ($M)", yaxis2=dict(title="EBITDA margin", overlaying="y", side="right", tickformat=".0%"), margin=dict(l=10,r=10,t=10,b=10), height=360, plot_bgcolor="white", paper_bgcolor="white", legend_orientation="h")
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.markdown("### Headcount by function")
    hc = df.melt(id_vars="date", value_vars=["sales_hc","marketing_hc","cs_hc","rd_hc","ga_hc"], var_name="Function", value_name="FTE")
    labels = {"sales_hc":"Sales", "marketing_hc":"Marketing", "cs_hc":"Customer Support", "rd_hc":"R&D", "ga_hc":"G&A"}
    hc["Function"] = hc["Function"].map(labels)
    fig = px.bar(hc, x="date", y="FTE", color="Function", color_discrete_sequence=["#176b4d","#39a875","#8fc8ad","#d4a85f","#8b7c68"])
    fig.update_layout(barmode="stack", margin=dict(l=10,r=10,t=10,b=10), height=360, plot_bgcolor="white", paper_bgcolor="white", legend_orientation="h")
    st.plotly_chart(fig, use_container_width=True)

st.markdown("### Monthly cash balance")
fig = go.Figure()
fig.add_trace(go.Scatter(x=df.date, y=df.cash, name="Cash balance", line=dict(color="#176b4d", width=3)))
fig.add_hline(y=25, line_dash="dash", line_color="#d66b56", annotation_text="$25M minimum")
fig.add_hline(y=50, line_dash="dot", line_color="#d4a85f", annotation_text="extra $25M of cushion")
fig.update_layout(yaxis_title="$M", margin=dict(l=10,r=10,t=10,b=10), height=350, plot_bgcolor="white", paper_bgcolor="white", showlegend=False)
st.plotly_chart(fig, use_container_width=True)

st.markdown('<div class="note">Model logic mirrors the workbook’s monthly ARR roll-forward, capacity-based support/marketing/G&A staffing, departmental compensation, P&L, FCF, and cash roll-forward. The delta on KPI cards compares your edits with the selected case.</div>', unsafe_allow_html=True)
