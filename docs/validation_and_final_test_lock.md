# Validation results and final-test run lock

Recorded after validation on 2026-12-14. All statistics below use only the 757 target sessions from 2019-01-02 through 2021-12-31. No 2022-onward model forecast, loss, VaR breach or ranking was computed.

## Data audit

The local adjustment audit (`data/adjustment_audit.json`, excluded from Git) checked all 67 dividend dates and amounts against the raw `Close` and `Adj Close` fields. For each ex-date `d`, the expected ratio of adjacent adjustment factors is `1 - dividend[d]/Close[d-1]`, where `factor=AdjClose/Close`. The absolute ratio tolerance was `1e-5`; the maximum error was `5.532881e-7`, with zero failures. The adjusted ex-date log return was separately compared with `log(Close[d]/(Close[d-1]-dividend[d]))`; the maximum difference was `5.562418e-7`, with zero failures. No non-dividend date changed the adjustment factor by more than `1e-5`. The two flagged 2020 moves match the raw `Close` and `Adj Close` movements and are not dividend dates; both remain in the sample. This checks internal consistency of the vendor snapshot, not the historical point-in-time availability of its adjusted series.

## Frozen validation choices and results

The exact pre-validation rules are in [`validation_v1.json`](../configs/validation_v1.json), SHA-256 `0b2d3b711e2d237c48baeedd7c6f45dacd152fcbe361c48cb15ad0adf393f0cd`. Next-session variance is in decimal return squared, using the noisy next-session squared adjusted-close log return as proxy. All five candidates share the same 757 dates. QLIKE is the sole selection criterion; MAE and RMSE are secondary. The fixed `1e-10` variance floor was reached by 15 raw ML-15 predictions and 21 raw ML-31 predictions. This explains their exceptionally poor QLIKE despite less extreme MAE. No candidate was removed after seeing this.

| Model | Mean QLIKE ↓ | MAE ↓ | RMSE ↓ | Raw ML predictions floored |
| --- | ---: | ---: | ---: | ---: |
| Historical 20-session variance | -8.145260 | 0.000211988 | 0.000764368 | 0 |
| EWMA, lambda 0.94 | -8.191675 | 0.000214472 | 0.000740777 | 0 |
| GARCH(1,1), zero mean, normal | **-8.310525** | **0.000183285** | **0.000671473** | 0 |
| HistGradientBoosting, 15 leaves | 34265.992847 | 0.000187001 | 0.000773223 | 15 |
| HistGradientBoosting, 31 leaves | 41005.428480 | 0.000188142 | 0.000773660 | 21 |

By the prespecified minimum mean QLIKE rule, the selected volatility model is **GARCH(1,1)**; ML-15 is the better of the two predefined ML candidates. These are validation-based selections. There was no post-validation model, feature or time-boundary change. The Gaussian VaR diagnostics below do not alter the selection. Expected breaches over 757 dates are approximately 37.85 at 95% and 7.57 at 99%.

| Model | 95% breaches | 95% rate | Kupiec p | 99% breaches | 99% rate | Kupiec p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Historical | 42 | 5.55% | 0.4961 | 28 | 3.70% | 9.45e-9 |
| EWMA | 39 | 5.15% | 0.8486 | 25 | 3.30% | 4.95e-7 |
| GARCH | 40 | 5.28% | 0.7223 | 22 | 2.91% | 1.83e-5 |
| ML-15 | 43 | 5.68% | 0.4001 | 27 | 3.57% | 3.67e-8 |
| ML-31 | 59 | 7.79% | 0.00107 | 39 | 5.15% | 3.78e-16 |

The 99% rates exceed 1% for every candidate under the common zero-mean Gaussian rule. Kupiec p-values use the asymptotic chi-square reference; they do not establish safety or independence of breaches. The machine-readable complete metrics are in [`validation_summary.json`](../results/validation_summary.json); the daily prediction table (`results/validation_predictions.csv`) is kept local and excluded from Git.

## Final-test lock

The final-test target boundary remains **2022-01-03 to 2026-12-11**. The locked selected model is GARCH; all predeclared comparators will still be reported. [`final_test_lock_v1.json`](../configs/final_test_lock_v1.json) has SHA-256 `83c6879820c2d92a658f2624747686043994439cf65aa231d2696bc1ba92c62d`. At this lock, `src/validation.py` has SHA-256 `2165007b756a15b721554466798bb8073159b10ae1d73e32a4baca1ea31ea1c0`. There is no Git commit ID yet because the workspace repository has no `HEAD` commit; these hashes identify the executable code and config. Data SHA-256 is `a686328db504368aefae97e4392a6107258e84523fabfb7daa98485c433c4806`. Dependencies and Python version are documented in `requirements.txt` and the data-feasibility record. Six unit tests pass.

**Next stage only**, from the project root, after confirming the lock is unchanged:

```powershell
python scripts/run_final_test.py --execute-locked-final-test
```

Expected outputs are `results/final_test_predictions.csv` (1,241 target-date rows, with all predeclared model forecasts and realized returns) and `results/final_test_summary.json` (QLIKE, MAE, RMSE, 95%/99% Gaussian VaR counts/rates and Kupiec diagnostics for every model). The command has **not been run**. The runner labels GARCH as the preselected model instead of selecting a model from test losses. Any future deviation from this lock must be dated and disclosed before test execution.

