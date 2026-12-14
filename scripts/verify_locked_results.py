"""Independently recalculate archived results without fitting or changing models."""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".deps"))
import numpy as np
import pandas as pd
from scipy.stats import chi2, norm

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

execution = json.loads((ROOT / "results/final_test_execution_record.json").read_text())
locations = {
    "source_data_sha256": ROOT / "data/raw/spy_yahoo_chart_2026-12-14_a686328db504.json",
    "validation_config_sha256": ROOT / "configs/validation_v1.json",
    "final_config_sha256": ROOT / "configs/final_test_lock_v1.json",
    "model_code_sha256": ROOT / "src/validation.py",
    "runner_code_sha256": ROOT / "scripts/run_final_test.py",
}
for key, path in locations.items():
    assert digest(path) == execution[key], key
archive = ROOT / "results/first_final_test_2026-12-14"
for filename, expected in execution["first_run_output_sha256"].items():
    assert digest(archive / filename) == expected, filename

floor = 1e-10
report = {"hashes_verified": True, "periods": {}}
for period, base, n in (
    ("validation", ROOT / "results", 757),
    ("final_test", archive, 1241),
):
    df = pd.read_csv(base / f"{period}_predictions.csv")
    saved = json.loads((base / f"{period}_summary.json").read_text())
    assert len(df) == n and not df.date.duplicated().any() and df.date.is_monotonic_increasing
    assert (df.forecast_origin < df.date).all() and not df.isna().any().any()
    assert np.allclose(df.volatility_proxy, df.realized_return**2, atol=1e-15, rtol=1e-12)
    recomputed = {}
    for name in ("historical", "ewma", "garch", "ml_15", "ml_31"):
        h = df[name].to_numpy(); y = df.volatility_proxy.to_numpy(); r = df.realized_return.to_numpy()
        assert np.isfinite(h).all() and (h > 0).all()
        metric = {
            "qlike": float(np.mean(np.log(np.maximum(h, floor)) + y/np.maximum(h, floor))),
            "mae": float(np.mean(np.abs(h-y))),
            "rmse": float(np.sqrt(np.mean((h-y)**2))),
            "var": {},
        }
        for label in ("qlike", "mae", "rmse"):
            assert abs(metric[label] - saved["model_metrics"][name][label]) < 1e-9
        for confidence in (.95, .99):
            p = 1-confidence
            breaches = r < norm.ppf(p)*np.sqrt(h)
            x = int(breaches.sum()); phat = x/n
            l0 = x*math.log(p)+(n-x)*math.log1p(-p)
            l1 = (x*math.log(phat) if x else 0) + ((n-x)*math.log1p(-phat) if x<n else 0)
            lr = max(0.0, 2*(l1-l0))
            item = {"breaches":x,"rate":phat,"kupiec_lr_uc":lr,"kupiec_p_value":float(chi2.sf(lr,1))}
            orig = saved["var_diagnostics"][name][str(confidence)]
            assert x == orig["breaches"]
            for a,b in (("rate","rate"),("kupiec_lr_uc","lr_uc"),("kupiec_p_value","p_value_asymptotic")):
                assert abs(item[a]-orig[b]) < 1e-9
            metric["var"][str(confidence)] = item
        recomputed[name] = metric
    report["periods"][period] = {"rows":n,"start":df.date.iloc[0],"end":df.date.iloc[-1],"metrics":recomputed}
out = ROOT / "results/independent_recalculation.json"
if out.exists():
    raise FileExistsError(out)
out.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("Independent verification passed for validation and final test:", 757, 1241)
