"""Final test entry point. Do not run until the next approved research stage."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".deps"))
sys.path.insert(0, str(ROOT))
from src.validation import run  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--execute-locked-final-test", action="store_true")
args = parser.parse_args()
if not args.execute_locked_final_test:
    parser.error("Final test is sealed; explicit --execute-locked-final-test is required")
config_path = ROOT / "configs/final_test_lock_v1.json"
config_bytes = config_path.read_bytes()
config = json.loads(config_bytes)
if not config.get("final_test_unlocked") or config.get("locked_selected_model") != "garch":
    raise ValueError("Final test lock is incomplete")
table, result = run(config, period="final_test")
out = ROOT / "results"
table.to_csv(out / "final_test_predictions.csv", index=False)
result["config_sha256"] = hashlib.sha256(config_bytes).hexdigest()
result["source_sha256"] = config["source_sha256"]
(out / "final_test_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
