"""Chronological SPY validation. Hard stop at 2021-12-31."""
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from arch import arch_model
from scipy.stats import chi2, norm
from sklearn.ensemble import HistGradientBoostingRegressor

ROOT = Path(__file__).resolve().parents[1]


def load_data(config):
    manifest = next((ROOT / "data/raw").glob("*.manifest.json"))
    raw = ROOT / json.loads(manifest.read_text())["raw_file"]
    body = raw.read_bytes()
    if hashlib.sha256(body).hexdigest() != config["source_sha256"]:
        raise ValueError("Source hash differs from locked configuration")
    chart = json.loads(body)["chart"]["result"][0]
    dates = pd.to_datetime([datetime.fromtimestamp(x, ZoneInfo("America/New_York")).date() for x in chart["timestamp"]])
    close = np.asarray(chart["indicators"]["adjclose"][0]["adjclose"], dtype=float)
    df = pd.DataFrame({"date": dates, "adjusted_close": close})
    if df.date.duplicated().any() or not df.date.is_monotonic_increasing or not np.isfinite(close).all() or (close <= 0).any():
        raise ValueError("Invalid daily data")
    df["return"] = np.log(df.adjusted_close / df.adjusted_close.shift(1))
    return df


def make_features(returns):
    r = pd.Series(returns, dtype=float)
    f = {}
    for lag in (0, 1, 2):
        f[f"return_lag_{lag}"] = r.shift(lag)
        f[f"abs_return_lag_{lag}"] = r.abs().shift(lag)
        f[f"squared_return_lag_{lag}"] = r.pow(2).shift(lag)
    for window in (5, 20, 60):
        f[f"mean_squared_return_{window}"] = r.pow(2).rolling(window).mean()
        f[f"mean_abs_return_{window}"] = r.abs().rolling(window).mean()
    return pd.DataFrame(f)


def kupiec(breaches, confidence):
    x = int(np.sum(breaches)); n = len(breaches)
    if n == 0:
        raise ValueError("Empty VaR sample")
    p0 = 1 - confidence; phat = x / n
    log_null = x * math.log(p0) + (n-x) * math.log1p(-p0)
    log_alt = (x * math.log(phat) if x else 0) + ((n-x) * math.log1p(-phat) if x < n else 0)
    lr = max(0.0, 2 * (log_alt - log_null))
    return {"breaches": x, "n": n, "rate": phat, "expected_rate": p0, "lr_uc": lr, "p_value_asymptotic": float(chi2.sf(lr, 1))}


def score(y, forecasts, epsilon):
    if not np.isfinite(forecasts).all() or (forecasts <= 0).any():
        raise ValueError("Missing, nonfinite or nonpositive forecast")
    if len(y) != len(forecasts):
        raise ValueError("Forecast length mismatch")
    h = np.maximum(forecasts, epsilon)
    return {"qlike": float(np.mean(np.log(h) + y / h)), "mae": float(np.mean(np.abs(forecasts-y))), "rmse": float(np.sqrt(np.mean((forecasts-y)**2))), "floor_count": int(np.sum(forecasts < epsilon))}


def select(metrics, config):
    priority = config["scoring"]["tie_priority"]
    best_loss = min(metrics[k]["qlike"] for k in priority)
    tied = [k for k in priority if metrics[k]["qlike"] - best_loss <= config["scoring"]["tie_absolute_qlike"]]
    return tied[0]


def run(config, period="validation"):
    df = load_data(config)
    if period not in ("validation", "final_test"):
        raise ValueError("Unknown period")
    if period == "final_test" and not config.get("final_test_unlocked", False):
        raise ValueError("Final test requires the separately locked final configuration")
    period_key = "validation_target_dates" if period == "validation" else "final_test_target_dates"
    cutoff = pd.Timestamp(config[period_key][1])
    if period == "validation" and cutoff > pd.Timestamp("2021-12-31"):
        raise ValueError("Validation command cannot touch final-test target dates")
    df = df.loc[df.date <= cutoff].reset_index(drop=True)
    dates = df.date
    start = pd.Timestamp(config[period_key][0])
    targets = np.flatnonzero((dates >= start) & (dates <= cutoff))
    expected_count = 757 if period == "validation" else 1241
    if len(targets) != expected_count:
        raise ValueError(f"Unexpected {period} target count: {len(targets)}")
    r = df["return"].to_numpy()
    features = make_features(r)
    feature_names = config["ml"]["features"]
    if list(features[feature_names].columns) != feature_names:
        raise ValueError("Feature config mismatch")
    results = []
    model = {}
    garch_params = None; garch_next = None; previous_target = None
    ewma = float(np.mean(r[1:21]**2))
    for i in range(21, targets[0]-1):
        ewma = config["ewma_lambda"] * ewma + (1-config["ewma_lambda"]) * r[i]**2
    current_month = None
    for j in targets:
        origin = j - 1
        month = dates.iloc[j].strftime("%Y-%m")
        if month != current_month:
            # All training labels are observed by origin. Feature row u has label u+1.
            train_origins = np.arange(60, origin)
            x = features.iloc[train_origins][feature_names].to_numpy()
            y_train = r[train_origins+1]**2 * config["ml"]["target_scale"]
            if not np.isfinite(x).all() or not np.isfinite(y_train).all():
                raise ValueError("Missing training feature or label")
            model = {}
            for leaves in config["ml"]["max_leaf_nodes_candidates"]:
                model[leaves] = HistGradientBoostingRegressor(
                    max_leaf_nodes=leaves, max_iter=config["ml"]["max_iter"],
                    learning_rate=config["ml"]["learning_rate"],
                    l2_regularization=config["ml"]["l2_regularization"],
                    min_samples_leaf=config["ml"]["min_samples_leaf"],
                    random_state=config["ml"]["random_state"],
                ).fit(x, y_train)
            fitted = arch_model(r[1:origin+1]*100, mean="Zero", vol="GARCH", p=1, q=1, dist="normal", rescale=False).fit(disp="off", show_warning=False)
            if fitted.convergence_flag != 0:
                raise RuntimeError(f"GARCH fit failed at {dates.iloc[origin]}")
            garch_params = fitted.params
            garch_next = float(fitted.forecast(horizon=1).variance.iloc[-1, 0]) / 10000
            current_month = month
        else:
            # Previous target's return is now known at the current forecast origin.
            assert previous_target == origin
            omega = float(garch_params["omega"]) / 10000
            alpha = float(garch_params["alpha[1]"])
            beta = float(garch_params["beta[1]"])
            garch_next = omega + alpha*r[origin]**2 + beta*garch_next
        historical = float(np.mean(r[origin-19:origin+1]**2))
        ewma = config["ewma_lambda"] * ewma + (1-config["ewma_lambda"]) * r[origin]**2
        row = {"date": dates.iloc[j].date().isoformat(), "forecast_origin": dates.iloc[origin].date().isoformat(),
               "realized_return": float(r[j]), "volatility_proxy": float(r[j]**2),
               "historical": historical, "ewma": ewma, "garch": float(garch_next)}
        x_pred = features.iloc[[origin]][feature_names].to_numpy()
        if not np.isfinite(x_pred).all():
            raise ValueError("Missing prediction feature")
        for leaves, fitted_ml in model.items():
            raw_pred = float(fitted_ml.predict(x_pred)[0]) / config["ml"]["target_scale"]
            row[f"ml_{leaves}_clipped"] = raw_pred < config["scoring"]["variance_floor"]
            row[f"ml_{leaves}"] = max(raw_pred, config["scoring"]["variance_floor"])
        results.append(row)
        previous_target = j
    table = pd.DataFrame(results)
    if table.date.duplicated().any() or not table.date.is_monotonic_increasing or not (table.forecast_origin < table.date).all():
        raise ValueError("Prediction date alignment failure")
    names = ["historical", "ewma", "garch", "ml_15", "ml_31"]
    y = table.volatility_proxy.to_numpy()
    metrics = {name: score(y, table[name].to_numpy(), config["scoring"]["variance_floor"]) for name in names}
    for name in ("ml_15", "ml_31"):
        metrics[name]["nonpositive_or_below_floor_raw_predictions"] = int(table[f"{name}_clipped"].sum())
    diagnostics = {}
    for name in names:
        diagnostics[name] = {}
        for c in config["var"]["confidence"]:
            threshold = np.sqrt(table[name].to_numpy()) * norm.ppf(1-c)
            diagnostics[name][str(c)] = kupiec(table.realized_return.to_numpy() < threshold, c)
    selected = select(metrics, config) if period == "validation" else config["locked_selected_model"]
    return table, {"model_metrics": metrics, "var_diagnostics": diagnostics, "selected_model": selected, "rows": len(table)}
