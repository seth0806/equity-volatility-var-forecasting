"""Read the saved Yahoo response; report coverage and anomalies without scoring models."""

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".deps"))
import pandas_market_calendars as mcal  # noqa: E402

PERIODS = {
    "training": ("2010-01-01", "2018-12-31"),
    "validation": ("2019-01-01", "2021-12-31"),
    "final_test": ("2022-01-01", None),
}


def main():
    manifests = sorted((ROOT / "data" / "raw").glob("*.manifest.json"))
    if len(manifests) != 1:
        raise RuntimeError(f"Expected one manifest, found {len(manifests)}")
    manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
    body = (ROOT / manifest["raw_file"]).read_bytes()
    assert hashlib.sha256(body).hexdigest() == manifest["sha256"]
    data = json.loads(body)["chart"]["result"][0]
    dates = [datetime.fromtimestamp(t, ZoneInfo("America/New_York")).date().isoformat() for t in data["timestamp"]]
    quote = data["indicators"]["quote"][0]
    adjusted = data["indicators"]["adjclose"][0]["adjclose"]
    df = pd.DataFrame({"date": pd.to_datetime(dates), "close": quote["close"], "adj_close": adjusted})
    duplicate_dates = df.loc[df.date.duplicated(), "date"].dt.strftime("%Y-%m-%d").tolist()
    is_sorted = bool(df.date.is_monotonic_increasing)
    bad_close = df.loc[~np.isfinite(df.close) | (df.close <= 0), "date"].dt.strftime("%Y-%m-%d").tolist()
    bad_adjusted = df.loc[~np.isfinite(df.adj_close) | (df.adj_close <= 0), "date"].dt.strftime("%Y-%m-%d").tolist()
    df["log_return"] = np.log(df.adj_close / df.adj_close.shift(1))
    events = data.get("events", {})
    dividends = events.get("dividends", {})
    splits = events.get("splits", {})
    dividend_dates = sorted({datetime.fromtimestamp(int(k), ZoneInfo("America/New_York")).date().isoformat() for k in dividends})
    split_dates = sorted({datetime.fromtimestamp(int(k), ZoneInfo("America/New_York")).date().isoformat() for k in splits})
    calendar = mcal.get_calendar("NYSE")
    last = df.date.max().date().isoformat()
    # Calendar labels are session dates at UTC midnight, not instants to convert.
    all_sessions = calendar.valid_days(start_date="2010-01-01", end_date=last).date
    actual = set(df.date.dt.date)
    missing = sorted(set(all_sessions) - actual)
    unexpected = sorted(actual - set(all_sessions))
    report = {
        "source_manifest": str(manifests[0].relative_to(ROOT)).replace("\\", "/"),
        "sha256_verified": True,
        "provider_timezone": data.get("meta", {}).get("exchangeTimezoneName"),
        "rows": len(df),
        "first_date": df.date.min().date().isoformat(),
        "last_date": last,
        "duplicate_dates": duplicate_dates,
        "sorted_dates": is_sorted,
        "bad_close_dates": bad_close,
        "bad_adjusted_close_dates": bad_adjusted,
        "missing_nyse_sessions": [d.isoformat() for d in missing],
        "unexpected_non_nyse_dates": [d.isoformat() for d in unexpected],
        "dividend_event_count": len(dividends),
        "split_event_count": len(splits),
        "dividend_dates_missing_from_prices": sorted(set(dividend_dates) - set(dates)),
        "split_dates_missing_from_prices": sorted(set(split_dates) - set(dates)),
        "large_absolute_log_returns_over_10pct": [
            {"date": row.date.date().isoformat(), "log_return": round(row.log_return, 8)}
            for row in df.loc[df.log_return.abs() > 0.10, ["date", "log_return"]].itertuples(index=False)
        ],
        "periods": {},
    }
    for name, (start, end) in PERIODS.items():
        end = end or last
        subset = df.loc[df.date.between(start, end)]
        expected = [d for d in all_sessions if start <= d.isoformat() <= end]
        report["periods"][name] = {
            "planned_start": start,
            "planned_end": end,
            "first_observed": subset.date.min().date().isoformat() if len(subset) else None,
            "last_observed": subset.date.max().date().isoformat() if len(subset) else None,
            "observed_sessions": len(subset),
            "expected_nyse_sessions": len(expected),
            "missing_sessions": [d.isoformat() for d in expected if d not in actual],
        }
    out = ROOT / "data" / "quality_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
