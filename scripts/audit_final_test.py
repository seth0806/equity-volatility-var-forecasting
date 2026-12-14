"""Read-only audit of the archived first final-test output; never refit models."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".deps"))
import numpy as np
import pandas as pd
from scipy.stats import norm

ARCHIVE = ROOT / "results/first_final_test_2026-12-14"
FILES = ["final_test_predictions.csv", "final_test_summary.json", "final_test_run.log"]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for name in FILES:
    if not (ARCHIVE / name).exists():
        raise FileNotFoundError(ARCHIVE / name)
    if sha(ARCHIVE / name) != sha(ROOT / "results" / name):
        raise ValueError(f"Current output differs from archived first-run {name}")
df = pd.read_csv(ARCHIVE / FILES[0])
summary = json.loads((ARCHIVE / FILES[1]).read_text())
config = json.loads((ROOT / "configs/final_test_lock_v1.json").read_text())
assert summary["config_sha256"] == sha(ROOT / "configs/final_test_lock_v1.json")
assert summary["source_sha256"] == config["source_sha256"]
assert len(df) == 1241 and df.date.iloc[0] == "2022-01-03" and df.date.iloc[-1] == "2026-12-11"
assert df.date.is_monotonic_increasing and not df.date.duplicated().any()
assert (df.forecast_origin < df.date).all()
assert not df.isna().any().any()
assert np.isfinite(df.select_dtypes(include="number").to_numpy()).all()
assert np.allclose(df.volatility_proxy, df.realized_return**2, rtol=1e-12, atol=1e-15)
names = ["historical", "ewma", "garch", "ml_15", "ml_31"]
floor = config["scoring"]["variance_floor"]
report = {"archived_output_sha256": {name: sha(ARCHIVE / name) for name in FILES},
          "date_start": df.date.iloc[0], "date_end": df.date.iloc[-1], "rows": len(df),
          "missing_values": 0, "duplicate_dates": 0, "model_diagnostics": {}}
for name in names:
    h = df[name].to_numpy()
    assert np.isfinite(h).all() and (h > 0).all()
    losses = np.log(np.maximum(h, floor)) + df.volatility_proxy.to_numpy()/np.maximum(h, floor)
    assert abs(np.mean(losses) - summary["model_metrics"][name]["qlike"]) < 1e-9
    clipped = df[f"{name}_clipped"].astype(bool).to_numpy() if name.startswith("ml_") else np.zeros(len(df), bool)
    assert int(clipped.sum()) == summary["model_metrics"][name].get("nonpositive_or_below_floor_raw_predictions", 0)
    breaches = df.realized_return.to_numpy() < np.sqrt(h)*norm.ppf(.01)
    dates = df.date.loc[breaches].tolist()
    positions = np.flatnonzero(breaches)
    adjacent = int(np.sum(np.diff(positions) == 1))
    streak = 0; longest = 0
    for flag in breaches:
        streak = streak + 1 if flag else 0
        longest = max(longest, streak)
    assert len(dates) == summary["var_diagnostics"][name]["0.99"]["breaches"]
    report["model_diagnostics"][name] = {
        "min_variance": float(h.min()), "max_variance": float(h.max()),
        "dates_at_or_below_floor": df.date.loc[clipped].tolist(),
        "floor_date_qlike_losses": [{"date": d, "loss": float(x)} for d, x in zip(df.date.loc[clipped], losses[clipped])],
        "floor_loss_sum": float(losses[clipped].sum()),
        "floor_contribution_to_mean_qlike": float(losses[clipped].sum()/len(df)),
        "mean_qlike_unclipped_dates_only": float(np.mean(losses[~clipped])),
        "breach_99_dates": dates,
        "breach_99_by_year": dict(sorted(Counter(d[:4] for d in dates).items())),
        "breach_99_adjacent_session_pairs": adjacent,
        "breach_99_longest_consecutive_session_run": longest,
    }
out = ROOT / "results/final_test_audit.json"
if out.exists():
    raise FileExistsError(out)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps({"rows": report["rows"], "date_start": report["date_start"],
                  "date_end": report["date_end"], "model_diagnostics": {
                      k: {x: v for x, v in info.items() if x not in ("floor_date_qlike_losses", "breach_99_dates")}
                      for k, info in report["model_diagnostics"].items()}}, indent=2))
