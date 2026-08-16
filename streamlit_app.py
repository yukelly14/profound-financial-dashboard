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
[data-testid="stSidebar"] div[role="radiogroup"] label p {color: #ffffff !important}
[data-testid="stMetric"] {background:white;border:1px solid #e4e8e5;border-radius:14px;padding:18px;box-shadow:0 2px 10px rgba(20,40,32,.04)}
h1,h2,h3 {font-family: Georgia, serif; letter-spacing:-.02em}
.eyebrow {color:#708078;font-size:.78rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase}
.note {background:#e9f1ed;border-left:4px solid #39a875;padding:12px 16px;border-radius:6px}
.sidebar-section {color:#ffffff !important;font-size:.82rem;font-weight:700;margin-top:1rem;margin-bottom:.35rem}
</style>""", unsafe_allow_html=True)

ASSUMPTION_WIDGETS = (
    "churn", "upsell", "sales_hires", "productivity", "arr_per_rep",
    "rd_hires", "arr_per_cs", "cogs_non_hc", "opex_non_hc", "capex", "nwc",
)

def handle_case_change():
    selected = st.session_state.get("case_selector")
    last_selected = st.session_state.get("last_selected_case", "Base")
    if selected is None:
        for scenario_year in ("2026", "2027"):
            suffix = f"{last_selected.lower()}_{scenario_year}"
            for assumption in ASSUMPTION_WIDGETS:
                st.session_state.pop(f"{assumption}_{suffix}", None)
                st.session_state.pop(f"saved_{assumption}_{suffix}", None)
        st.session_state["assumption_widget_generation"] = st.session_state.get("assumption_widget_generation", 0) + 1
        st.session_state["case_selector"] = last_selected
    else:
        st.session_state["last_selected_case"] = selected

def reset_all_assumptions():
    for case_name in CASES:
        for scenario_year in ("2026", "2027"):
            suffix = f"{case_name.lower()}_{scenario_year}"
            for assumption in ASSUMPTION_WIDGETS:
                st.session_state.pop(f"{assumption}_{suffix}", None)
                st.session_state.pop(f"saved_{assumption}_{suffix}", None)
    st.session_state["assumption_widget_generation"] = st.session_state.get("assumption_widget_generation", 0) + 1

with st.sidebar:
    st.markdown("## Scenario Studio")
    st.button("Reset all assumptions", use_container_width=True, on_click=reset_all_assumptions)
    selected_case = st.segmented_control(
        "Case", list(CASES), default="Base", key="case_selector", on_change=handle_case_change,
    )
    case = selected_case or st.session_state.get("last_selected_case", "Base")
    year = st.radio("Edit assumptions", ["2026", "2027"], horizontal=True)
    defaults = CASES[case][year]
    state_prefix = f"{case.lower()}_{year}"
    widget_prefix = f"{state_prefix}_{st.session_state.get('assumption_widget_generation', 0)}"
    st.markdown('<div class="sidebar-section">Growth and Retention</div>', unsafe_allow_html=True)
    churn_pct = st.slider("Annual churn & downsell (%)", 0.0, 20.0, float(st.session_state.get(f"saved_churn_{state_prefix}", defaults["churn"] * 100)), .5, format="%.1f%%", key=f"churn_{widget_prefix}")
    upsell_pct = st.slider("Annual upsell (%)", 0.0, 25.0, float(st.session_state.get(f"saved_upsell_{state_prefix}", defaults["upsell"] * 100)), .5, format="%.1f%%", key=f"upsell_{widget_prefix}")
    st.markdown('<div class="sidebar-section">Capacity and Spend</div>', unsafe_allow_html=True)
    sales_hires = st.number_input("Monthly sales hires", 0, 15, int(st.session_state.get(f"saved_sales_hires_{state_prefix}", defaults["sales_hires"])), key=f"sales_hires_{widget_prefix}")
    productivity_pct = st.slider("Sales productivity (%)", 20, 100, int(st.session_state.get(f"saved_productivity_{state_prefix}", defaults["sales_productivity"] * 100)), 5, format="%d%%", key=f"productivity_{widget_prefix}")
    arr_per_rep_display = st.slider("New ARR / productive rep ($M)", .25, 2.0, float(st.session_state.get(f"saved_arr_per_rep_{state_prefix}", defaults["arr_per_rep"])), .05, format="$%.1fM", key=f"arr_per_rep_{widget_prefix}")
    rd_hires = st.number_input("Monthly R&D hires", 0, 15, int(st.session_state.get(f"saved_rd_hires_{state_prefix}", defaults["rd_hires"])), key=f"rd_hires_{widget_prefix}")
    arr_per_cs = st.slider("ARR / CS rep ($M)", 1.0, 5.0, float(st.session_state.get(f"saved_arr_per_cs_{state_prefix}", defaults["arr_per_cs"])), .1, format="$%.1fM", key=f"arr_per_cs_{widget_prefix}")
    cogs_non_hc_pct = st.slider("Non-HC COGS / revenue (%)", 5, 30, int(st.session_state.get(f"saved_cogs_non_hc_{state_prefix}", defaults["cogs_non_hc"] * 100)), 1, format="%d%%", key=f"cogs_non_hc_{widget_prefix}")
    opex_non_hc_pct = st.slider("Non-HC opex / revenue (%)", 1, 12, int(st.session_state.get(f"saved_opex_non_hc_{state_prefix}", defaults["opex_non_hc"] * 100)), 1, format="%d%%", key=f"opex_non_hc_{widget_prefix}")
    st.markdown('<div class="sidebar-section">FCF Assumptions</div>', unsafe_allow_html=True)
    capex_pct = st.slider("CapEx/CapSW as a % of Revenue", 0, 25, int(st.session_state.get(f"saved_capex_{state_prefix}", defaults["capex"] * 100)), 1, format="%d%%", key=f"capex_{widget_prefix}")
    nwc_pct = st.slider("Change in NWC as % of Change in Revenue", 0, 15, int(st.session_state.get(f"saved_nwc_{state_prefix}", defaults["nwc"] * 100)), 1, format="%d%%", key=f"nwc_{widget_prefix}")
    current_values = {
        "churn": churn_pct, "upsell": upsell_pct, "sales_hires": sales_hires,
        "productivity": productivity_pct, "arr_per_rep": arr_per_rep_display,
        "rd_hires": rd_hires, "arr_per_cs": arr_per_cs, "cogs_non_hc": cogs_non_hc_pct,
        "opex_non_hc": opex_non_hc_pct, "capex": capex_pct, "nwc": nwc_pct,
    }
    for assumption, value in current_values.items():
        st.session_state[f"saved_{assumption}_{state_prefix}"] = value

overrides = {}
for scenario_year in ("2026", "2027"):
    year_defaults = CASES[case][scenario_year]
    prefix = f"{case.lower()}_{scenario_year}"
    overrides[scenario_year] = {
        "churn": st.session_state.get(f"saved_churn_{prefix}", year_defaults["churn"] * 100) / 100,
        "upsell": st.session_state.get(f"saved_upsell_{prefix}", year_defaults["upsell"] * 100) / 100,
        "sales_hires": st.session_state.get(f"saved_sales_hires_{prefix}", year_defaults["sales_hires"]),
        "sales_productivity": st.session_state.get(f"saved_productivity_{prefix}", year_defaults["sales_productivity"] * 100) / 100,
        "arr_per_rep": st.session_state.get(f"saved_arr_per_rep_{prefix}", year_defaults["arr_per_rep"]),
        "rd_hires": st.session_state.get(f"saved_rd_hires_{prefix}", year_defaults["rd_hires"]),
        "arr_per_cs": st.session_state.get(f"saved_arr_per_cs_{prefix}", year_defaults["arr_per_cs"]),
        "cogs_non_hc": st.session_state.get(f"saved_cogs_non_hc_{prefix}", year_defaults["cogs_non_hc"] * 100) / 100,
        "opex_non_hc": st.session_state.get(f"saved_opex_non_hc_{prefix}", year_defaults["opex_non_hc"] * 100) / 100,
        "capex": st.session_state.get(f"saved_capex_{prefix}", year_defaults["capex"] * 100) / 100,
        "nwc": st.session_state.get(f"saved_nwc_{prefix}", year_defaults["nwc"] * 100) / 100,
    }
result = run_model(case, overrides)
df = pd.DataFrame(result["monthly"])
df["date"] = pd.to_datetime(df["date"])

st.markdown('<div class="eyebrow">Profound Case Study</div>', unsafe_allow_html=True)
st.title("Operating Model Dashboard")

st.markdown("### Annual scorecard")
def money_m(value):
    return f"(${abs(value):.0f}M)" if value < 0 else f"${value:.0f}M"

scorecard_rows = [
    ("ARR", lambda v, y: money_m(v["arr"])),
    ("% YoY Growth", lambda v, y: f"{v['arr_growth']:.0%}"),
    ("GRR", lambda v, y: f"{v['grr']:.0%}"),
    ("NRR", lambda v, y: f"{v['nrr']:.0%}"),
    ("Gross Margin", lambda v, y: f"{v['gross_margin']:.0%}"),
    ("EBITDA", lambda v, y: money_m(v["ebitda"])),
    ("FCF", lambda v, y: money_m(v["fcf"])),
    ("Cash Balance", lambda v, y: money_m(v["cash"])),
    ("# Employees", lambda v, y: f"{v['fte']:,.0f}"),
    ("YoY Change in Employee Count", lambda v, y: f"{v['fte'] - (250 if y == 2026 else result['annual'][2026]['fte']):+,.0f}"),
    ("ARR per FTE", lambda v, y: f"${v['arr'] / v['fte'] * 1000:,.0f}K"),
    ("Cash Balance", lambda v, y: money_m(v["cash"])),
]
actual_2025 = ["$55M", "—", "—", "—", "75%", "($22M)", "—", "$110M", "250", "—", "$220K", "$110M"]
scorecard = pd.DataFrame({
    "Metric": [label for label, _ in scorecard_rows],
    "2025": actual_2025,
    **{str(y): [formatter(result["annual"][y], y) for _, formatter in scorecard_rows] for y in (2026, 2027)},
})
scorecard_styles = pd.DataFrame("", index=scorecard.index, columns=scorecard.columns)
growth_row = scorecard.index[scorecard["Metric"] == "% YoY Growth"][0]
ebitda_row = scorecard.index[scorecard["Metric"] == "EBITDA"][0]
fcf_row = scorecard.index[scorecard["Metric"] == "FCF"][0]
scorecard_styles.loc[growth_row, :] = "font-style: italic;"
for column, value in {"2026": result["annual"][2026]["arr_growth"], "2027": result["annual"][2027]["arr_growth"]}.items():
    color = "#16835b" if value >= 0 else "#c74343"
    scorecard_styles.loc[growth_row, column] += f" color: {color}; font-weight: 600;"
for row, metric in ((ebitda_row, "ebitda"), (fcf_row, "fcf")):
    scorecard_styles.loc[row, "2025"] += " color: #c74343; font-weight: 600;" if row == ebitda_row else ""
    for column, year_value in (("2026", 2026), ("2027", 2027)):
        color = "#16835b" if result["annual"][year_value][metric] >= 0 else "#c74343"
        scorecard_styles.loc[row, column] += f" color: {color}; font-weight: 600;"
styled_scorecard = scorecard.style.apply(lambda _: scorecard_styles, axis=None)
st.dataframe(
    styled_scorecard,
    hide_index=True,
    use_container_width=True,
    height=457,
    column_config={
        "Metric": st.column_config.TextColumn("", width="large"),
        "2025": st.column_config.TextColumn("2025", width="small"),
        "2026": st.column_config.TextColumn("2026", width="small"),
        "2027": st.column_config.TextColumn("2027", width="small"),
    },
)

st.markdown("### Monthly ARR")
fig = go.Figure()
fig.add_trace(go.Scatter(x=df.date, y=df.arr, name="Monthly ARR", line=dict(color="#176b4d", width=3)))
quarter_ends = df[df.date.dt.month.isin([3, 6, 9, 12])]["date"]
quarter_labels = [d.strftime("%b<br>%Y") for d in quarter_ends]
chart_end = df.date.max() + pd.Timedelta(days=15)
quarter_arr = df[df.date.dt.month.isin([3, 6, 9, 12])]
fig.add_trace(go.Scatter(
    x=quarter_arr.date,
    y=quarter_arr.arr,
    mode="markers+text",
    text=[f"${value:.1f}M" for value in quarter_arr.arr],
    textposition="top center",
    marker=dict(color="#176b4d", size=7),
    hoverinfo="skip",
    showlegend=False,
))
fig.update_layout(
    yaxis_title="$M",
    xaxis=dict(
        tickmode="array",
        tickvals=quarter_ends,
        ticktext=quarter_labels,
        range=[df.date.min(), chart_end],
    ),
    margin=dict(l=10,r=10,t=10,b=10),
    height=350,
    plot_bgcolor="white",
    paper_bgcolor="white",
    showlegend=False,
)
st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.markdown("### EBITDA and margin")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df.date, y=df.ebitda, name="EBITDA", marker_color=["#d66b56" if x < 0 else "#39a875" for x in df.ebitda]))
    fig.add_trace(go.Scatter(x=df.date, y=df.ebitda_margin, name="EBITDA margin", yaxis="y2", line=dict(color="#163f31", width=3)))
    fig.update_layout(
        yaxis_title="EBITDA ($M)",
        yaxis2=dict(title="EBITDA margin", overlaying="y", side="right", tickformat=".0%"),
        xaxis=dict(tickmode="array", tickvals=quarter_ends, ticktext=quarter_labels, range=[df.date.min(), chart_end]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=10,r=10,t=70,b=65), height=480, plot_bgcolor="white", paper_bgcolor="white",
    )
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.markdown("### Headcount by function")
    hc = df.melt(id_vars="date", value_vars=["sales_hc","marketing_hc","cs_hc","rd_hc","ga_hc"], var_name="Function", value_name="FTE")
    labels = {"sales_hc":"Sales", "marketing_hc":"Marketing", "cs_hc":"Customer Support", "rd_hc":"R&D", "ga_hc":"G&A"}
    hc["Function"] = hc["Function"].map(labels)
    fig = px.bar(hc, x="date", y="FTE", color="Function", color_discrete_sequence=["#176b4d","#39a875","#8fc8ad","#d4a85f","#8b7c68"])
    fig.update_layout(
        barmode="stack",
        xaxis=dict(tickmode="array", tickvals=quarter_ends, ticktext=quarter_labels, range=[df.date.min(), chart_end]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=10,r=10,t=70,b=65), height=480, plot_bgcolor="white", paper_bgcolor="white",
    )
    st.plotly_chart(fig, use_container_width=True)

st.markdown("### Monthly cash balance")
fig = go.Figure()
fig.add_trace(go.Scatter(x=df.date, y=df.cash, name="Cash balance", line=dict(color="#176b4d", width=3)))
fig.add_hline(y=25, line_dash="dash", line_color="#d66b56", annotation_text="$25M minimum")
fig.add_hline(y=50, line_dash="dot", line_color="#d4a85f", annotation_text="extra $25M of cushion")
fig.update_layout(
    yaxis_title="$M",
    xaxis=dict(tickmode="array", tickvals=quarter_ends, ticktext=quarter_labels, range=[df.date.min(), chart_end]),
    margin=dict(l=10,r=10,t=10,b=10), height=350, plot_bgcolor="white", paper_bgcolor="white", showlegend=False,
)
st.plotly_chart(fig, use_container_width=True)
