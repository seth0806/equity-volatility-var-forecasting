"""Audit dividend adjustment factors and flagged price moves; no test scoring."""
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
manifest_path = next((ROOT / "data/raw").glob("*.manifest.json"))
manifest = json.loads(manifest_path.read_text())
raw = (ROOT / manifest["raw_file"]).read_bytes()
assert hashlib.sha256(raw).hexdigest() == manifest["sha256"]
chart = json.loads(raw)["chart"]["result"][0]
quote = chart["indicators"]["quote"][0]
adj = chart["indicators"]["adjclose"][0]["adjclose"]
dates = [datetime.fromtimestamp(t, ZoneInfo("America/New_York")).date().isoformat() for t in chart["timestamp"]]
index = {day: i for i, day in enumerate(dates)}
factor = [a / c for a, c in zip(adj, quote["close"])]
TOL = 1e-5  # absolute factor-ratio tolerance; prices are vendor rounded floats
dividends = chart.get("events", {}).get("dividends", {})
rows = []
for event in dividends.values():
    day = datetime.fromtimestamp(event["date"], ZoneInfo("America/New_York")).date().isoformat()
    i = index[day]
    amount = event["amount"]
    prior_close = quote["close"][i-1]
    observed = factor[i-1] / factor[i]
    expected = 1 - amount / prior_close
    adjusted_log_return = math.log(adj[i] / adj[i-1])
    ex_dividend_neutral_log_return = math.log(quote["close"][i] / (prior_close - amount))
    rows.append({
        "date": day, "amount": amount, "prior_close": prior_close,
        "ex_close": quote["close"][i], "prior_adj_close": adj[i-1],
        "ex_adj_close": adj[i], "prior_factor": factor[i-1],
        "ex_factor": factor[i], "observed_ratio": observed,
        "expected_ratio": expected, "abs_factor_error": abs(observed - expected),
        "price_log_return": math.log(quote["close"][i] / prior_close),
        "adjusted_log_return": adjusted_log_return,
        "ex_dividend_neutral_log_return": ex_dividend_neutral_log_return,
        "abs_return_reconciliation_error": abs(adjusted_log_return - ex_dividend_neutral_log_return),
        "factor_pass": abs(observed - expected) <= TOL,
    })
event_dates = {row["date"] for row in rows}
non_event_changes = [
    {"date": dates[i], "abs_factor_change": abs(factor[i-1] / factor[i] - 1)}
    for i in range(1, len(dates))
    if dates[i] not in event_dates and abs(factor[i-1] / factor[i] - 1) > TOL
]
large_moves = []
for day in ("2020-03-12", "2020-03-16"):
    i = index[day]
    large_moves.append({
        "date": day, "prior_date": dates[i-1], "prior_close": quote["close"][i-1],
        "close": quote["close"][i], "prior_adj_close": adj[i-1],
        "adj_close": adj[i], "adjusted_log_return": math.log(adj[i] / adj[i-1]),
        "is_dividend_date": day in event_dates,
    })
report = {
    "source_sha256": manifest["sha256"], "factor_tolerance": TOL,
    "dividend_count": len(rows),
    "dividend_factor_failures": [row["date"] for row in rows if not row["factor_pass"]],
    "dividend_return_failures": [row["date"] for row in rows if row["abs_return_reconciliation_error"] > TOL],
    "max_abs_factor_error": max(row["abs_factor_error"] for row in rows),
    "max_abs_return_reconciliation_error": max(row["abs_return_reconciliation_error"] for row in rows),
    "non_event_factor_changes_over_tolerance": non_event_changes,
    "large_moves": large_moves, "dividend_rows": sorted(rows, key=lambda r: r["date"]),
}
out = ROOT / "data/adjustment_audit.json"
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in report.items() if k != "dividend_rows"}, indent=2))
if report["dividend_factor_failures"] or report["dividend_return_failures"] or non_event_changes:
    raise SystemExit("Adjustment audit failed")
