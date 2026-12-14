# Forecasting SPY Volatility and Value-at-Risk

A locked walk-forward comparison of historical variance, EWMA, GARCH(1,1), and histogram gradient boosting for next-session SPY conditional variance and one-day Gaussian VaR. This is an NUS Master of Financial Engineering application portfolio project.

**Read the [seven-page English report](report/spy_volatility_var_locked_study.pdf) and [first-test audit](docs/final_test_audit.md).** Validation QLIKE selected GARCH before the final test. Its final-test mean QLIKE was lowest among the prespecified candidates, but absolute-error differences from simple baselines were small and the Gaussian 95%/99% VaR rules had excess breaches. The ML baseline occasionally returned extremely small variance estimates and incurred severe QLIKE losses. No general superiority or reliable risk-control claim follows.

## Timing and target

At the close of SPY session `t`, predict the conditional variance of the adjusted-close log return on session `t+1`. The squared next-session return is a **noisy evaluation proxy**, not observed true volatility. Returns are decimal units; forecasts are daily decimal-return squared. All models and VaR diagnostics use the same adjusted-close return convention. Historical adjusted prices include vendor split and dividend adjustments and can be revised later; they are not unadjusted executable close prices or a fully point-in-time archive.

| Role | Target-date sessions | Count |
| --- | --- | ---: |
| Training | 2010-01-04 to 2018-12-31 | 2,264 |
| Validation and model selection | 2019-01-02 to 2021-12-31 | 757 |
| One locked final test | 2022-01-03 to 2026-12-11 | 1,241 |

The [research design](docs/research_design.md), [data quality record](docs/data_quality_and_split_lock.md), [pretest lock](docs/validation_and_final_test_lock.md), and [post-test audit](docs/final_test_audit.md) document the chronology. The hashed first-run outputs were never overwritten. The local read-only archive is `results/first_final_test_2026-12-14/`; its file hashes are published in `results/final_test_execution_record.json`.

## Environment and commands

The recorded run used Python 3.14.7. From this project root, create a fresh environment and install the pinned dependencies:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-report.txt
```

Run the meaningful unit tests and rebuild the report from the tracked summaries:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe report/build_report.py
```

To acquire a **new** Yahoo snapshot locally, run:

```powershell
.venv\Scripts\python.exe scripts/acquire_spy.py
.venv\Scripts\python.exe scripts/check_spy_quality.py
.venv\Scripts\python.exe scripts/audit_adjustments.py
```

The validation and test configs intentionally require the recorded data SHA-256. A newly retrieved snapshot may differ because of vendor revisions; compare its hash and QA before claiming reproduction of the frozen run. The quality script currently expects one raw manifest in `data/raw/`, so use a fresh checkout or move older **local** snapshots aside without touching the preserved first-run archive. With the original raw snapshot present, the read-only audit commands are:

```powershell
.venv\Scripts\python.exe scripts/verify_locked_results.py
.venv\Scripts\python.exe scripts/audit_garch_timing.py
```

These two scripts stop if their audit outputs already exist. The locked final-test command is recorded for provenance in [the pretest lock](docs/validation_and_final_test_lock.md); **do not run it in this checkout**, because the first-run evidence already exists. Independent replication requires a separate checkout, a matching raw snapshot, and a clearly labeled new run. Neither validation nor final-test outputs should be presented as results from a newly retrieved vendor snapshot without checking the hash.

## Data rights and public repository

The source is Yahoo Finance's daily SPY chart response; [Yahoo's adjusted-close explanation](https://help.yahoo.com/kb/SLN28256.html) describes dividend and split adjustments. Free access does not imply redistribution permission. Raw response files, detailed corporate-action rows, daily realized returns, and daily forecast tables are kept local and excluded from Git. The local first-run transcript contains a computer username and is also excluded. Public files include scripts, configuration hashes, aggregate summaries, the execution record, audit summaries, and the report. Check the current provider terms before any separate data publication.

## Key files

- `configs/validation_v1.json`, `configs/final_test_lock_v1.json`: locked rules and source hash.
- `src/validation.py`: causal feature construction, walk-forward models, scoring and VaR calculations.
- `scripts/`: acquisition, data QA, dividend audit, validation, final-test entry point, and read-only audits.
- `tests/test_validation.py`: six causality, alignment, unit, VaR and adjustment tests.
- `results/validation_summary.json`, `results/final_test_summary.json`: period-specific aggregate results.
- `results/final_test_execution_record.json`: exact first-run hashes and timing.
- `report/spy_volatility_var_locked_study.pdf`: application report; generated by `report/build_report.py`.
- `docs/cv_project_description.md`: restrained CV wording.

