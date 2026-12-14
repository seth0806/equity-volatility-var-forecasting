"""Run only the frozen 2019-2021 validation protocol."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".deps"))
sys.path.insert(0, str(ROOT))
from src.validation import run  # noqa: E402

config_path = ROOT / "configs/validation_v1.json"
config_bytes = config_path.read_bytes()
config = json.loads(config_bytes)
table, result = run(config)
out = ROOT / "results"
out.mkdir(exist_ok=True)
table.to_csv(out / "validation_predictions.csv", index=False)
result["config_sha256"] = hashlib.sha256(config_bytes).hexdigest()
result["source_sha256"] = config["source_sha256"]
(out / "validation_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
