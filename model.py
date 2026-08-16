from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from math import floor


CASES = {
    "Downside": {
        "2026": {"churn": .06, "upsell": .08, "arr_per_cs": 2.0, "cogs_non_hc": .12,
                 "sales_hires": 2, "sales_productivity": .50, "arr_per_rep": .75,
                 "marketing_ratio": 5.0, "rd_hires": 3, "other_ga_ratio": 10.0,
                 "salary_growth": .03, "opex_non_hc": .03, "capex": .08, "nwc": .03},
        "2027": {"churn": .06, "upsell": .08, "arr_per_cs": 2.5, "cogs_non_hc": .12,
                 "sales_hires": 1, "sales_productivity": .55, "arr_per_rep": .85,
                 "marketing_ratio": 5.5, "rd_hires": 2, "other_ga_ratio": 10.0,
                 "salary_growth": .03, "opex_non_hc": .03, "capex": .08, "nwc": .03},
    },
    "Base": {
        "2026": {"churn": .04, "upsell": .09, "arr_per_cs": 2.5, "cogs_non_hc": .15,
                 "sales_hires": 3, "sales_productivity": .60, "arr_per_rep": 1.0,
                 "marketing_ratio": 5.0, "rd_hires": 4, "other_ga_ratio": 10.0,
                 "salary_growth": .03, "opex_non_hc": .05, "capex": .10, "nwc": .03},
        "2027": {"churn": .04, "upsell": .09, "arr_per_cs": 3.0, "cogs_non_hc": .15,
                 "sales_hires": 2, "sales_productivity": .65, "arr_per_rep": 1.1,
                 "marketing_ratio": 5.5, "rd_hires": 3, "other_ga_ratio": 10.0,
                 "salary_growth": .03, "opex_non_hc": .05, "capex": .10, "nwc": .03},
    },
    "Upside": {
        "2026": {"churn": .02, "upsell": .10, "arr_per_cs": 3.0, "cogs_non_hc": .17,
                 "sales_hires": 4, "sales_productivity": .70, "arr_per_rep": 1.25,
                 "marketing_ratio": 5.0, "rd_hires": 5, "other_ga_ratio": 10.0,
                 "salary_growth": .03, "opex_non_hc": .07, "capex": .12, "nwc": .03},
        "2027": {"churn": .02, "upsell": .10, "arr_per_cs": 3.5, "cogs_non_hc": .17,
                 "sales_hires": 3, "sales_productivity": .75, "arr_per_rep": 1.35,
                 "marketing_ratio": 5.5, "rd_hires": 4, "other_ga_ratio": 10.0,
                 "salary_growth": .03, "opex_non_hc": .07, "capex": .12, "nwc": .03},
    },
}

START = {"arr": 55.0, "cash": 110.0, "cs": 35, "sales": 55, "marketing": 15, "rd": 120, "ga": 25}
ANNUAL_COMP_K = {"cs": 150.0, "sales": 200.0, "marketing": 175.0, "rd": 350.0, "ga": 175.0}
REVENUE_2025 = 54.11867692597612


def excel_round(value: float) -> int:
    return floor(value + .5)


def interpolated_driver(start: float, target: float) -> list[float]:
    # Excel linearly bridges the prior December actual to the scenario target,
    # with the twelfth projected month landing exactly on that target.
    step = (target - start) / 12
    return [start + step * i for i in range(1, 13)]


def month_ends() -> list[date]:
    out = []
    for year in (2026, 2027):
        for month in range(1, 13):
            if month == 12:
                out.append(date(year, 12, 31))
            else:
                out.append(date(year, month + 1, 1).replace(day=1) - __import__("datetime").timedelta(days=1))
    return out


def run_model(case_name: str = "Downside", overrides: dict | None = None) -> dict:
    assumptions = deepcopy(CASES[case_name])
    for year, values in (overrides or {}).items():
        assumptions[year].update(values)

    months = month_ends()
    rows = []
    state = dict(START)
    cs_capacity_start, mkt_ratio_start, ga_ratio_start = 55 / 35, 55 / 15, 225 / 25
    annual_revenue = {}

    for year in ("2026", "2027"):
        a = assumptions[year]
        cs_capacity = interpolated_driver(cs_capacity_start, a["arr_per_cs"])
        mkt_ratio = interpolated_driver(mkt_ratio_start, a["marketing_ratio"])
        ga_ratio = interpolated_driver(ga_ratio_start, a["other_ga_ratio"])
        salary_multiplier = (1 + assumptions["2026"]["salary_growth"]) * (1 + (a["salary_growth"] if year == "2027" else 0))
        monthly_churn = 1 - (1 - a["churn"]) ** (1 / 12)
        monthly_upsell = (1 + a["upsell"]) ** (1 / 12) - 1

        year_rows = []
        for m in range(12):
            bop_arr = state["arr"]
            sales_bop = state["sales"]
            state["sales"] += a["sales_hires"]
            avg_sales = (sales_bop + state["sales"]) / 2
            churn = -bop_arr * monthly_churn
            upsell = bop_arr * monthly_upsell
            new_arr = avg_sales * a["sales_productivity"] * a["arr_per_rep"] / 12
            state["arr"] = bop_arr + churn + upsell + new_arr

            hc_bop = {k: state[k] for k in ("cs", "marketing", "rd", "ga")}
            state["cs"] = excel_round(state["arr"] / cs_capacity[m])
            state["marketing"] = excel_round(state["sales"] / mkt_ratio[m])
            state["rd"] += a["rd_hires"]
            other_hc = state["cs"] + state["sales"] + state["marketing"] + state["rd"]
            state["ga"] = excel_round(other_hc / ga_ratio[m])

            avg_hc = {
                "cs": (hc_bop["cs"] + state["cs"]) / 2,
                "sales": avg_sales,
                "marketing": (hc_bop["marketing"] + state["marketing"]) / 2,
                "rd": (hc_bop["rd"] + state["rd"]) / 2,
                "ga": (hc_bop["ga"] + state["ga"]) / 2,
            }
            hc_expense = {k: avg_hc[k] * (ANNUAL_COMP_K[k] * salary_multiplier / 12) / 1000 for k in avg_hc}
            revenue = (bop_arr + state["arr"]) / 2 / 12
            cogs = hc_expense["cs"] + revenue * a["cogs_non_hc"]
            gross_profit = revenue - cogs
            sm = hc_expense["sales"] + hc_expense["marketing"] + revenue * a["opex_non_hc"]
            rd = hc_expense["rd"] + revenue * a["opex_non_hc"]
            ga = hc_expense["ga"] + revenue * a["opex_non_hc"]
            ebitda = gross_profit - sm - rd - ga
            year_rows.append({
                "date": months[len(rows)], "year": int(year), "bop_arr": bop_arr, "churn": churn,
                "upsell": upsell, "new_arr": new_arr, "arr": state["arr"], "revenue": revenue,
                "gross_profit": gross_profit, "gross_margin": gross_profit / revenue, "ebitda": ebitda,
                "ebitda_margin": ebitda / revenue, "cogs": cogs, "sm": sm, "rd_expense": rd,
                "ga_expense": ga, "fte": sum(state[k] for k in ("cs", "sales", "marketing", "rd", "ga")),
                "cs_hc": state["cs"], "sales_hc": state["sales"], "marketing_hc": state["marketing"],
                "rd_hc": state["rd"], "ga_hc": state["ga"], "bookings": upsell + new_arr,
            })
            rows.append(year_rows[-1])
        annual_revenue[year] = sum(r["revenue"] for r in year_rows)
        cs_capacity_start, mkt_ratio_start, ga_ratio_start = cs_capacity[-1], mkt_ratio[-1], ga_ratio[-1]

    prior_revenue = REVENUE_2025
    for year in ("2026", "2027"):
        a = assumptions[year]
        nwc_monthly = a["nwc"] * (annual_revenue[year] - prior_revenue) / 12
        for r in rows:
            if str(r["year"]) == year:
                r["capex"] = -a["capex"] * r["revenue"]
                r["nwc"] = nwc_monthly
                r["fcf"] = r["ebitda"] + r["capex"] + r["nwc"]
                r["cash_bop"] = state.get("cash_calc", START["cash"])
                state["cash_calc"] = r["cash_bop"] + r["fcf"]
                r["cash"] = state["cash_calc"]
        prior_revenue = annual_revenue[year]

    annual = {}
    for year in (2026, 2027):
        yr = [r for r in rows if r["year"] == year]
        revenue = sum(r["revenue"] for r in yr)
        annual[year] = {
            "arr": yr[-1]["arr"], "arr_growth": yr[-1]["arr"] / yr[0]["bop_arr"] - 1,
            "revenue": revenue, "revenue_growth": revenue / (REVENUE_2025 if year == 2026 else annual[2026]["revenue"]) - 1,
            "gross_margin": sum(r["gross_profit"] for r in yr) / revenue,
            "ebitda": sum(r["ebitda"] for r in yr), "ebitda_margin": sum(r["ebitda"] for r in yr) / revenue,
            "fcf": sum(r["fcf"] for r in yr), "cash": yr[-1]["cash"], "fte": yr[-1]["fte"],
            "grr": 1 + sum(r["churn"] for r in yr) / yr[0]["bop_arr"],
            "nrr": 1 + sum(r["churn"] + r["upsell"] for r in yr) / yr[0]["bop_arr"],
        }
    return {"case": case_name, "assumptions": assumptions, "monthly": rows, "annual": annual}
