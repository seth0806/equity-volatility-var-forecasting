# First locked final-test run and audit

Run once on **2026-12-14 14:15:31–14:16:26 Asia/Shanghai**, with exit code 0. Before execution, the raw data, validation config, final-test config and `src/validation.py` hashes exactly matched the [pretest lock](validation_and_final_test_lock.md). The executed command was `python scripts/run_final_test.py --execute-locked-final-test`. The first output files and transcript were copied to `results/first_final_test_2026-12-14/` and marked read-only before the audit. Their SHA-256 values and the runner code hash are in [`final_test_execution_record.json`](../results/final_test_execution_record.json). No rerun or parameter change was made.

The 1,241 target rows run from **2022-01-03 through 2026-12-11**. There is one sorted row per date, no duplicate dates, and every forecast origin is exactly the prior SPY session in the raw response (zero mismatches). All five predeclared model columns share these rows and contain finite positive variances; no dates or missing predictions were dropped. The archived first-run prediction CSV has SHA-256 `3865f1706cec0b5d5ce86d0710828b76743107d00e65ff16662e97ec7a42a558`; summary JSON has SHA-256 `90864ca85ed4e2a4e19881f4b46547903d337e7f18a378725cd00d57f1b4a601`; transcript has SHA-256 `f2391bcbc51e75189f940159590d38f1327a99e07170aca93ae402e8bf29b398`.

## Validation, reported separately

The prespecified **validation mean QLIKE** criterion selected GARCH(1,1) and the 15-leaf machine-learning candidate before test execution. These are 2019–2021 results on 757 rows, repeated here only for comparison of periods; they are not pooled with the test.

| Model | QLIKE ↓ | MAE ↓ | RMSE ↓ | 95% breaches/rate; Kupiec p | 99% breaches/rate; Kupiec p |
| --- | ---: | ---: | ---: | --- | --- |
| Historical | -8.145260 | 0.000211988 | 0.000764368 | 42 / 5.55%; 0.4961 | 28 / 3.70%; 9.45e-9 |
| EWMA | -8.191675 | 0.000214472 | 0.000740777 | 39 / 5.15%; 0.8486 | 25 / 3.30%; 4.95e-7 |
| GARCH | -8.310525 | 0.000183285 | 0.000671473 | 40 / 5.28%; 0.7223 | 22 / 2.91%; 1.83e-5 |
| ML, 15 leaves | 34265.992847 | 0.000187001 | 0.000773223 | 43 / 5.68%; 0.4001 | 27 / 3.57%; 3.67e-8 |
| ML, 31 leaves | 41005.428480 | 0.000188142 | 0.000773660 | 59 / 7.79%; 0.00107 | 39 / 5.15%; 3.78e-16 |

## Locked final test, reported separately

All numbers below are from the single first run on 2022–2026 rows. GARCH remains the **preselected** model; the test results were not used to rename a winner. The 31-leaf ML candidate appears because it was in the hashed, predeclared comparator configuration; 15 leaves was the validation-selected ML candidate.

| Model | QLIKE ↓ | MAE ↓ | RMSE ↓ | 95% breaches/rate; Kupiec p | 99% breaches/rate; Kupiec p |
| --- | ---: | ---: | ---: | --- | --- |
| Historical | -8.151454 | 0.000137478 | 0.000379668 | 79 / 6.37%; 0.0338 | 27 / 2.18%; 0.000317 |
| EWMA | -8.205844 | 0.000134530 | 0.000371994 | 80 / 6.45%; 0.0249 | 23 / 1.85%; 0.00692 |
| GARCH | -8.232271 | 0.000134329 | 0.000369965 | 81 / 6.53%; 0.0182 | 24 / 1.93%; 0.00338 |
| ML, 15 leaves | 12884.426717 | 0.000142064 | 0.000392676 | 92 / 7.41%; 0.000260 | 35 / 2.82%; 1.33e-7 |
| ML, 31 leaves | 16902.982127 | 0.000143113 | 0.000394672 | 92 / 7.41%; 0.000260 | 38 / 3.06%; 4.47e-9 |

The locked QLIKE is `log(max(h,1e-10)) + r^2/max(h,1e-10)`, where `h` and `r^2` are both **daily decimal log-return squared**. The audit recomputed every mean from the archived prediction table and matched the summary to within `1e-9`. Negative average QLIKE is possible because `log(h)` is negative for small daily variances; its sign alone is not an error.

## Variance-floor and VaR diagnostics

The 15-leaf ML forecast reached `1e-10` on **7 dates**: 2022-05-05, 2022-08-29, 2022-11-11, 2022-11-16, 2022-12-01, 2025-05-06 and 2025-05-15. The sum of QLIKE losses on these rows is 15,998,479.22, contributing **12,891.60** to the 1,241-row mean; its mean over the other dates is -7.2169. The single 2022-05-05 loss is 13,097,019.71. The 31-leaf comparator reached the floor on 13 dates, contributing **16,910.98** to its mean QLIKE. Exact dates and losses for both are in [`final_test_audit.json`](../results/final_test_audit.json). The floor, feature list, model and score were not changed after seeing this.

For 99% VaR, nominal expectation is **12.41 breaches** in 1,241 sessions; observed counts are 23–38 across models. For preselected GARCH, 24 breaches occur by year as 2022: 7, 2023: 1, 2024: 5, 2025: 5, 2026: 6. One pair falls on adjacent sessions (2025-04-03 and 2025-04-04); its longest consecutive run is two. The other models have 1, 1, 3 and 4 adjacent-session pairs respectively (historical, EWMA, ML-15, ML-31), each with a longest run of two. This is descriptive clustering only, not a formal independence result. Kupiec tests unconditional coverage and its asymptotic p-values alone cannot establish adequate tail risk coverage.

## Fit and data audit limits

The run finished without a nonzero GARCH convergence flag or fit exception; the implementation aborts on either. All 1,241 GARCH forecasts are finite and positive, ranging from `2.722758e-5` to `0.002095733` in daily variance units. No missing test return, squared-return proxy or model forecast appears, and no observation was removed. **Textual GARCH convergence warnings were suppressed by the locked `show_warning=False` setting and were not independently captured.** Thus the successful run establishes that the checked convergence flags were zero, but cannot prove that no textual warning would have been emitted. The full vendor-snapshot and adjustment-factor point-in-time limitations remain as stated in the research design. No optimization or second test run follows this audit.

