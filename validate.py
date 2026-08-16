from model import run_model

EXPECTED = {
    2026: {"arr": 81.15070694118624, "revenue": 67.29754034898748, "gross_margin": .7939084434593728,
           "ebitda": -23.84782854096656, "fcf": -28.836265866195223, "cash": 81.16373413380478, "fte": 321},
    2027: {"arr": 122.4305147134794, "revenue": 101.27377013377293, "gross_margin": .8095518228404458,
           "ebitda": -16.36322534431938, "fcf": -23.44584006147765, "cash": 57.71789407232713, "fte": 371},
}

actual = run_model("Downside")["annual"]
failed = []
for year, expected in EXPECTED.items():
    for key, target in expected.items():
        value = actual[year][key]
        tolerance = 1e-9 if key != "fte" else 0
        if abs(value - target) > tolerance:
            failed.append(f"{year} {key}: dashboard={value:.12f}, workbook={target:.12f}, delta={value-target:+.12f}")

if failed:
    raise SystemExit("VALIDATION FAILED\n" + "\n".join(failed))
print("VALIDATION PASSED: Downside dashboard outputs match the workbook for ARR, revenue, gross margin, EBITDA, FCF, cash, and FTEs in 2026 and 2027.")
