"""Aggregate archived first-run VaR breaches by calendar year; no refitting."""
import hashlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/".deps"))
import numpy as np
import pandas as pd
from scipy.stats import norm

archive=ROOT/"results/first_final_test_2026-12-14/final_test_predictions.csv"
execution=json.loads((ROOT/"results/final_test_execution_record.json").read_text())
assert hashlib.sha256(archive.read_bytes()).hexdigest()==execution["first_run_output_sha256"][archive.name]
df=pd.read_csv(archive)
result={"source_prediction_sha256":execution["first_run_output_sha256"][archive.name],"annual_breaches":{}}
for confidence in (.95,.99):
    level=str(confidence);result["annual_breaches"][level]={}
    for model in ("historical","ewma","garch","ml_15","ml_31"):
        breach=df.realized_return.to_numpy()<norm.ppf(1-confidence)*np.sqrt(df[model].to_numpy())
        result["annual_breaches"][level][model]={str(year):int(breach[df.date.str[:4]==str(year)].sum()) for year in range(2022,2027)}
        summary=json.loads((ROOT/"results/final_test_summary.json").read_text())
        assert sum(result["annual_breaches"][level][model].values())==summary["var_diagnostics"][model][level]["breaches"]
out=ROOT/"results/var_annual_counts.json"
if out.exists():raise FileExistsError(out)
out.write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result["annual_breaches"],indent=2))
