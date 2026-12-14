# Report and code audit (post-test, 2026-12-14)

This document records checks performed **after** the single locked final test. No archived first-run prediction, summary, log, data, locked configuration, model code or execution record was modified. No new model selection or final-test optimization was performed.

## Evidence and numerical checks

`scripts/verify_locked_results.py` independently checked the execution record against SHA-256 values of the raw data, validation and final-test configs, model and runner code, and each archived first-run output. All matched. It then recomputed mean QLIKE, MAE, RMSE, 95% and 99% Gaussian VaR breach counts and rates, and Kupiec LR statistics and asymptotic p-values from the **daily** validation (757 rows) and locked final-test (1,241 rows) prediction tables. Every metric matched its saved summary within `1e-9`; the detailed recomputation is `results/independent_recalculation.json`. The original values have not been replaced.

`scripts/audit_garch_timing.py` independently refitted 60 monthly expanding-window GARCH(1,1) models using only returns observable by each month's first target origin, then reconstructed all 1,241 first-run GARCH variances from the fitted state and daily recursion. Maximum absolute variance difference from the archived column: `1.0842021724855044e-19`. All refit convergence flags were zero; the independent rerun with warnings enabled captured zero textual warnings. The original locked run had `show_warning=False`, so its textual warnings were not independently recorded. This is a logging limitation of the first run, although the checked convergence flags did not fail.

`scripts/audit_var_annual.py` tabulated 95% and 99% breaches for every model and each year 2022-2026. Every annual total agrees with the first-run summary; see `results/var_annual_counts.json`. The PDF uses those counts, the saved validation and test summaries, the post-test floor audit, and the execution hashes. A text-extraction check found all formatted QLIKE, MAE and RMSE values from both summaries in the final PDF. The report remains descriptive; no loss-difference significance test was selected after observing the test sample. In particular, the small GARCH-versus-EWMA and GARCH-versus-historical MAE/RMSE gaps are not presented as statistically significant.

## PDF review

`report/build_report.py` generated the seven-page A4 English report. The current PDF was rendered page by page with Poppler; all seven pages were visually checked for legibility, page order, complete tables, references, and clipping. No page overflow or missing content was found. The PDF separates validation-based selection, the locked test and post-test diagnostics; it does not pool validation and test statistics. Its numbers are traceable to the recorded aggregates and audit files. The report is an application artifact, not a revised test run.

## Public repository review

`.gitignore` excludes raw Yahoo responses, detailed dividend/quality JSON files containing vendor rows, daily prediction tables with realized returns, the first-run local archive, the original transcript containing a local username, temporary rendered pages, and local environments. A scan of the files eligible for Git found no personal email address, computer username or machine-specific absolute path. Aggregate summaries, audit summaries, configuration, code, README, CV descriptions and PDF remain eligible for publication. The full local first-run archive remains read-only and hash-verified, but an exact public replication cannot use the original vendor snapshot unless the data can be obtained separately under applicable terms. The parent workspace repository currently has no `HEAD` commit, so no commit or GitHub remote can yet be cited.
