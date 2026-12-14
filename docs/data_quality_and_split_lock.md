# Data quality and provisional split lock

Checked 2026-12-14 against the locally retained Yahoo Finance SPY daily chart response. These are **data coverage checks**, not model forecasts or test performance.

| Role | Calendar rule | First observed session | Last observed session | Rows | Missing NYSE sessions |
| --- | --- | --- | --- | ---: | ---: |
| Training | 2010-01-01–2018-12-31 | 2010-01-04 | 2018-12-31 | 2,264 | 0 |
| Validation | 2019-01-01–2021-12-31 | 2019-01-02 | 2021-12-31 | 757 | 0 |
| Final test | 2022-01-01–latest verified complete session | 2022-01-03 | 2026-12-11 | 1,241 | 0 |

Total: **4,262** sessions from **2010-01-04 through 2026-12-11**. The last date was the most recent complete NYSE session at retrieval on Monday 2026-12-14 before the US market opened. Against the NYSE calendar there are no missing or unexpected sessions. Dates are sorted, with no duplicates, nonfinite/nonpositive `Close` or `Adj Close`, or dividend/split events whose session date is absent from prices. The response contains 67 dividend events and zero split events in this interval. Dividend values and adjustment multipliers still require explicit numerical reconciliation before feature engineering.

Two adjusted-close absolute daily log returns exceed the predeclared 10% review threshold: **2020-03-12: −0.10056875** and **2020-03-16: −0.11588677**. They remain in the data; the threshold is a flag, not an outlier deletion rule. The full machine-readable QA output is `data/quality_report.json` and can be regenerated with the checked-in script.

The proposed calendar boundaries are **provisionally locked** because coverage passes. Target dates, rather than forecast-origin dates, determine membership. No final-test forecast or loss has been computed or inspected. Model specifications, feature list, tuning ranges, scoring implementation and VaR rules must be frozen in a versioned configuration before a final-test run. If later QA requires changing a boundary, record the reason and new boundary here before accessing test performance. Any later use of test results to revise the plan must be disclosed; that revised result cannot be described as an untouched out-of-sample test.
