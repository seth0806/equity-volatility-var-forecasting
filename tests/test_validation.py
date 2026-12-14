import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".deps"))
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from src.validation import kupiec, load_data, make_features, score


class ValidationTests(unittest.TestCase):
    def test_feature_window_is_causal(self):
        original = np.linspace(-0.02, 0.02, 100)
        changed = original.copy(); changed[81:] = 5
        a = make_features(original); b = make_features(changed)
        pd.testing.assert_series_equal(a.iloc[80], b.iloc[80])
        self.assertFalse(a.iloc[81].equals(b.iloc[81]))

    def test_one_day_label_shift(self):
        r = np.arange(70, dtype=float) / 1000
        origin = 60
        feature = make_features(r).iloc[origin]
        self.assertAlmostEqual(feature["squared_return_lag_0"], r[origin]**2)
        self.assertNotAlmostEqual(feature["squared_return_lag_0"], r[origin+1]**2)
        self.assertEqual(r[origin+1]**2, r[61]**2)

    def test_future_returns_cannot_change_past_model_forecast(self):
        r = np.sin(np.arange(120) / 7) / 100
        altered = r.copy(); altered[81:] = 0.5
        a = make_features(r); b = make_features(altered)
        origins = np.arange(60, 80)
        model = HistGradientBoostingRegressor(max_iter=20, min_samples_leaf=2, random_state=42)
        model.fit(a.iloc[origins].to_numpy(), r[origins+1]**2)
        pred_a = model.predict(a.iloc[[80]].to_numpy())[0]
        pred_b = model.predict(b.iloc[[80]].to_numpy())[0]
        self.assertEqual(pred_a, pred_b)
        self.assertEqual(np.mean(r[61:81]**2), np.mean(altered[61:81]**2))

    def test_positive_variance_and_units(self):
        y = np.array([0.01**2, 0.02**2])
        self.assertTrue(math.isfinite(score(y, y, 1e-10)["qlike"]))
        with self.assertRaises(ValueError):
            score(y, np.array([0.0, 0.02]), 1e-10)
        self.assertAlmostEqual((2.0 / 100)**2, 4 / 10000)

    def test_var_breach_direction_and_kupiec(self):
        threshold = -1.64485362695 * 0.01
        returns = np.array([-0.02, -0.01, 0.01])
        breaches = returns < threshold
        self.assertEqual(breaches.tolist(), [True, False, False])
        result = kupiec(breaches, 0.95)
        self.assertEqual(result["breaches"], 1)
        self.assertAlmostEqual(result["rate"], 1/3)
        self.assertAlmostEqual(result["lr_uc"], 2*(math.log((1/3)*(2/3)**2)-math.log(.05*.95**2)))
        self.assertTrue(math.isfinite(kupiec(np.zeros(10, dtype=bool), .99)["lr_uc"]))

    def test_adjustment_audit_and_prediction_dates(self):
        audit_path = ROOT / "data/adjustment_audit.json"
        if not audit_path.exists():
            self.skipTest("Local vendor-data audit is unavailable; run acquisition and audit scripts first")
        audit = json.loads(audit_path.read_text())
        self.assertEqual(audit["dividend_count"], 67)
        self.assertEqual(audit["dividend_factor_failures"], [])
        self.assertEqual(audit["dividend_return_failures"], [])
        self.assertEqual(audit["non_event_factor_changes_over_tolerance"], [])
        self.assertTrue(all(row["abs_factor_error"] <= audit["factor_tolerance"] for row in audit["dividend_rows"]))
        self.assertEqual(len(audit["large_moves"]), 2)
        path = ROOT / "results/validation_predictions.csv"
        if path.exists():
            table = pd.read_csv(path)
            self.assertEqual(len(table), 757)
            self.assertTrue((table.forecast_origin < table.date).all())
            self.assertTrue((table.date <= "2021-12-31").all())
            self.assertFalse(table.date.duplicated().any())
            config = json.loads((ROOT / "configs/validation_v1.json").read_text())
            source = load_data(config)
            returns_by_date = dict(zip(source.date.dt.strftime("%Y-%m-%d"), source["return"]))
            for row in table.itertuples(index=False):
                self.assertAlmostEqual(row.realized_return, returns_by_date[row.date])
                self.assertAlmostEqual(row.volatility_proxy, returns_by_date[row.date]**2)
            for name in ("historical", "ewma", "garch", "ml_15", "ml_31"):
                self.assertTrue(np.isfinite(table[name]).all())
                self.assertTrue((table[name] > 0).all())


if __name__ == "__main__":
    unittest.main()
