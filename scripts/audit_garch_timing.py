"""Read-only independent GARCH timing audit; does not evaluate test losses."""
import hashlib
import json
import sys
import warnings
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".deps"))
import numpy as np
import pandas as pd
from arch import arch_model

execution = json.loads((ROOT / "results/final_test_execution_record.json").read_text())
raw_path = ROOT / "data/raw/spy_yahoo_chart_2026-12-14_a686328db504.json"
assert hashlib.sha256(raw_path.read_bytes()).hexdigest() == execution["source_data_sha256"]
raw = json.loads(raw_path.read_text())["chart"]["result"][0]
dates = [datetime.fromtimestamp(t, ZoneInfo("America/New_York")).date().isoformat() for t in raw["timestamp"]]
adjusted = np.asarray(raw["indicators"]["adjclose"][0]["adjclose"], dtype=float)
returns = np.r_[np.nan, np.log(adjusted[1:]/adjusted[:-1])]
positions = {d:i for i,d in enumerate(dates)}
archive = ROOT / "results/first_final_test_2026-12-14/final_test_predictions.csv"
assert hashlib.sha256(archive.read_bytes()).hexdigest() == execution["first_run_output_sha256"]["final_test_predictions.csv"]
table = pd.read_csv(archive)
months = table.date.str.slice(0,7).unique()
max_error = 0.0; warning_rows=[]; fit_rows=[]; compared=0
for month in months:
    group = table[table.date.str.startswith(month)]
    first = group.iloc[0]
    origin = positions[first.forecast_origin]
    # One independent expanding-window fit on data known at the first origin.
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        fit = arch_model(returns[1:origin+1]*100, mean="Zero", vol="GARCH", p=1, q=1, dist="normal", rescale=False).fit(disp="off", show_warning=True)
    if fit.convergence_flag != 0:
        raise RuntimeError(f"Audit fit did not converge in {month}")
    for warning in captured:
        warning_rows.append({"month":month,"category":warning.category.__name__,"message":str(warning.message)})
    params = fit.params
    omega = float(params["omega"])/10000
    alpha = float(params["alpha[1]"]); beta = float(params["beta[1]"])
    # Independent first forecast from fitted last state, not arch.forecast().
    h = omega + alpha*returns[origin]**2 + beta*float(fit.conditional_volatility[-1])**2/10000
    fit_rows.append({"month":month,"training_last_date":dates[origin],"training_rows":origin,
                     "omega_daily":omega,"alpha":alpha,"beta":beta,"convergence_flag":int(fit.convergence_flag)})
    for offset, row in enumerate(group.itertuples(index=False)):
        if offset:
            previous_target = positions[group.iloc[offset-1].date]
            h = omega + alpha*returns[previous_target]**2 + beta*h
        error = abs(h-row.garch)
        max_error=max(max_error,error)
        if error > 1e-9:
            raise AssertionError(f"GARCH timing mismatch {row.date}: {error}")
        compared += 1
report={"months":len(months),"daily_forecasts_compared":compared,"max_abs_variance_difference":max_error,
        "nonzero_convergence_flags":0,"captured_warning_count":len(warning_rows),"warnings":warning_rows,"fits":fit_rows,
        "interpretation":"Read-only reconstruction of archived GARCH forecasts; original locked run suppressed textual warnings."}
out=ROOT / "results/garch_timing_audit.json"
if out.exists():raise FileExistsError(out)
out.write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps({k:v for k,v in report.items() if k not in ("fits","warnings")},indent=2))
