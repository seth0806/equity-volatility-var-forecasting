"""Build the application report from verified, immutable first-run summaries."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".deps"))
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether

OUT = ROOT / "report/spy_volatility_var_locked_study.pdf"
validation = json.loads((ROOT / "results/validation_summary.json").read_text())
test_path = ROOT / "results/final_test_summary.json"
test = json.loads(test_path.read_text())
audit = json.loads((ROOT / "results/final_test_audit.json").read_text())
independent = json.loads((ROOT / "results/independent_recalculation.json").read_text())
garch_audit = json.loads((ROOT / "results/garch_timing_audit.json").read_text())
annual = json.loads((ROOT / "results/var_annual_counts.json").read_text())
execution = json.loads((ROOT / "results/final_test_execution_record.json").read_text())
assert hashlib.sha256(test_path.read_bytes()).hexdigest() == execution["first_run_output_sha256"]["final_test_summary.json"]
assert independent["hashes_verified"] and garch_audit["daily_forecasts_compared"] == 1241

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleX", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=22, leading=27, textColor=colors.HexColor("#12314A"), spaceAfter=16))
styles.add(ParagraphStyle(name="H1X", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=15, leading=19, textColor=colors.HexColor("#12314A"), spaceAfter=9))
styles.add(ParagraphStyle(name="H2X", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10.6, leading=14, textColor=colors.HexColor("#176B85"), spaceBefore=10, spaceAfter=5))
styles.add(ParagraphStyle(name="BodyX", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.1, leading=13.4, spaceAfter=8))
styles.add(ParagraphStyle(name="SmallX", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.6, leading=10.4, spaceAfter=6))
styles.add(ParagraphStyle(name="CaptionX", parent=styles["BodyText"], fontName="Helvetica-Oblique", fontSize=8, leading=11, textColor=colors.HexColor("#4E6170"), spaceAfter=6))
styles.add(ParagraphStyle(name="SubX", parent=styles["BodyText"], fontName="Helvetica", fontSize=11, leading=15, textColor=colors.HexColor("#176B85"), spaceAfter=12))

story=[]
def p(text, style="BodyX"):
    story.append(Paragraph(text, styles[style]))
def heading(text):p(text,"H1X")
def sub(text):p(text,"H2X")
def page():story.append(PageBreak())
def bullets(items):
    for item in items:p("&#8226; " + item)
def table(rows, widths=None, font=7.5):
    converted=[[Paragraph(str(cell), styles["SmallX"]) for cell in row] for row in rows]
    t=Table(converted,colWidths=widths,repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#DCEAF0")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F5F8FA")]),
        ("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#C7D6DE")),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),
        ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),4),
    ]))
    story.append(t); story.append(Spacer(1,7))
def metric_table(summary):
    labels=[("historical","Historical 20d"),("ewma","EWMA"),("garch","GARCH(1,1)"),("ml_15","ML, 15 leaves"),("ml_31","ML, 31 leaves")]
    rows=[["Model","Mean QLIKE","MAE","RMSE"]]
    for key,label in labels:
        m=summary["model_metrics"][key]
        rows.append([label,f'{m["qlike"]:.6f}',f'{m["mae"]:.9f}',f'{m["rmse"]:.9f}'])
    table(rows,[48*mm,31*mm,36*mm,36*mm])
def var_table(summary,confidence):
    rows=[["Model","Breaches","Rate","Kupiec LR","p-value"]]
    for key,label in (("historical","Historical"),("ewma","EWMA"),("garch","GARCH"),("ml_15","ML-15"),("ml_31","ML-31")):
        x=summary["var_diagnostics"][key][str(confidence)]
        rows.append([label,str(x["breaches"]),f'{100*x["rate"]:.2f}%',f'{x["lr_uc"]:.3f}',f'{x["p_value_asymptotic"]:.3g}'])
    table(rows,[37*mm,25*mm,25*mm,30*mm,31*mm])

# 1 - title and abstract
p("Forecasting SPY Volatility and Value-at-Risk:<br/>A Locked Walk-Forward Comparison of GARCH and Machine Learning","TitleX")
p("NUS Master of Financial Engineering application portfolio | Research report | 14 December 2026","SubX")
sub("Abstract")
p("Using information available after each SPY trading-session close, this study forecasts next-session conditional variance and evaluates one-day downside risk. A chronological 2010-2018 training period and 2019-2021 validation period preceded one locked 2022-2026 final test. The squared adjusted-close log return is a noisy variance proxy, not observed conditional volatility. Validation mean QLIKE selected a Gaussian, zero-mean GARCH(1,1) model. It retained the lowest mean QLIKE in the locked test, although its absolute-error differences from EWMA and the historical baseline were small. Gaussian 95% and 99% Value-at-Risk (VaR) forecasts breached more often than their nominal rates. A histogram gradient boosting baseline occasionally predicted nearly zero variance, producing very large QLIKE penalties. The evidence does not establish universal GARCH superiority or reliable tail-risk control.")
sub("Research question")
p("Using information available at the close of trading day t, how accurately can statistical and machine-learning models forecast next-day SPY volatility and one-day downside risk?")
sub("Design in one line")
p("Forecast at close t  -  verify against return at t+1  -  select on 2019-2021 only  -  evaluate the unchanged rule once on 2022-2026.")
sub("Interpretation guardrails")
bullets(["The target is latent next-day conditional variance; a single squared return is only its noisy evaluation proxy.","All variance forecasts use decimal daily log-return squared units; VaR converts the same variance forecasts into return quantiles.","The first final-test outputs and hashes remain preserved locally. No test-based retuning was performed."])
page()

# 2 - data and timing
heading("1. Data, timing and target")
p("The source is a Yahoo Finance SPY daily chart response retrieved on 14 December 2026 at 06:00:27 UTC, containing 4,262 NYSE sessions from 4 January 2010 through 11 December 2026. Its raw SHA-256 is <font face='Courier'>a686328db504368aefae97e4392a6107258e84523fabfb7daa98485c433c4806</font>. The historical adjusted close includes the provider's split and dividend adjustments [1]. The study uses r[t] = log(A[t]/A[t-1]), where A is adjusted close and r is a decimal return. This is an adjusted total-return convention, not an unadjusted executable closing-price return.")
table([["Role","Calendar boundary","Actual target sessions","Count"],["Training","2010-2018","2010-01-04 to 2018-12-31","2,264"],["Validation","2019-2021","2019-01-02 to 2021-12-31","757"],["Locked test","2022-2026","2022-01-03 to 2026-12-11","1,241"]],[29*mm,39*mm,68*mm,19*mm])
p("For a forecast made after session t closes, h[t+1|t] is the next-session conditional variance in decimal-return-squared units. The realized evaluation proxy is y[t+1] = r[t+1]^2. A daily forecast standard deviation is sqrt(h), while sqrt(252h) would be an annualized volatility under a 252-session convention. These are distinct quantities. The square of one daily return is particularly noisy [2]; no intraday realized variance is claimed.")
sub("Data quality and point-in-time limits")
p("The raw snapshot has no missing NYSE sessions, duplicate dates, nonpositive or nonfinite closing prices. All 67 dividend events passed an adjustment-factor reconciliation at an absolute tolerance of 1e-5; the maximum factor-ratio difference was 5.53e-7. Two returns beyond the prespecified 10% review threshold (12 and 16 March 2020) matched raw price movements and were retained. Historical adjusted prices may be revised by the vendor after corporate actions. Ratios of a single snapshot are used for research, but the dataset is not a fully point-in-time record of what could have been downloaded at each past close.")

# 3 - models
heading("2. Models and validation-based selection")
p("Every model produces a positive next-session variance forecast on the same target dates. The simple baseline is the mean of the last 20 squared daily returns. EWMA uses h[t+1] = 0.94h[t] + 0.06r[t]^2, initialized from the first 20 squared returns. GARCH(1,1) uses a zero conditional mean and Gaussian standardized shocks, with h[t+1] = omega + alpha r[t]^2 + beta h[t]. It is fitted on an expanding window after the previous session and refitted on the first target date of each month; its state updates daily between fits. Returns are multiplied by 100 for numerical fitting and converted back to decimal-return-squared forecasts.")
p("The machine-learning family is HistGradientBoostingRegressor, trained on the next-session squared return scaled by 10,000. Its 15 features are return, absolute return and squared return at lags 0, 1 and 2, plus trailing mean squared return and mean absolute return over 5, 20 and 60 sessions. The rolling windows end at t. Two leaf counts (15 and 31) were prespecified; max_iter=150, learning_rate=0.05, l2_regularization=0.1, min_samples_leaf=20 and random_state=42 were fixed. There is no feature standardization or imputation; a missing feature aborts the run. Monthly fits use only labels already observed at the forecast origin.")
sub("Predeclared scoring and selection")
p("The primary loss is QLIKE = log(max(h, 1e-10)) + y/max(h, 1e-10). MAE and RMSE of h-y are secondary. The 1e-10 floor is fixed before validation. Select the lowest mean validation QLIKE; differences no larger than 1e-6 use a fixed simplicity order. VaR diagnostics do not override this selection. Under this rule, GARCH was selected before test access and ML-15 was the better predefined ML candidate. Both ML candidates remain visible as comparators because the locked configuration includes both.")
page()

# 4 - locked protocol and audit
heading("3. Locked walk-forward protocol and evidence audit")
p("Each table row is indexed by its realized target session. The forecast origin is exactly the preceding SPY session, and features use information through that origin only. Model fitting is monthly for GARCH and ML; the historical and EWMA states update daily. The validation script physically truncates its source frame at 31 December 2021. All 757 validation rows were complete before the final-test configuration was locked. The final-test script then evaluated 1,241 rows once, from 3 January 2022 through 11 December 2026. Test losses never enter the preselected-model field.")
p("The independently written audit recalculated QLIKE, MAE, RMSE, 95%/99% VaR breach counts and Kupiec statistics from each period's daily predictions. Every statistic matched its stored summary within 1e-9. Raw data, configuration, code and first-run output hashes matched the pretest and execution records. The archived first-run CSV and summary hashes are <font face='Courier'>3865f1706cec0b5d5ce86d0710828b76743107d00e65ff16662e97ec7a42a558</font> and <font face='Courier'>90864ca85ed4e2a4e19881f4b46547903d337e7f18a378725cd00d57f1b4a601</font>, respectively. The local originals were not overwritten.")
sub("Independent GARCH timing check")
p(f"A read-only audit independently refitted GARCH at {garch_audit['months']} monthly origins using returns available through the prior session, then recursively reconstructed all {garch_audit['daily_forecasts_compared']} archived daily GARCH variances. The maximum absolute difference was {garch_audit['max_abs_variance_difference']:.2e}; all convergence flags were zero and the independent refits captured {garch_audit['captured_warning_count']} textual warnings. The locked first run used show_warning=False, so textual warnings from that original run were not independently logged. The later reconstruction supports timing consistency but does not retroactively create an original warning log.")
sub("No post-test optimization")
p("The final-test output is a single locked evaluation. Diagnostics below were computed afterward and did not alter model parameters, the variance floor, the feature list, boundaries or scoring rule. No formal significance test of model loss differences was selected after seeing the test results.")
page()

# 5 - validation
heading("4. Validation results: 2019-2021")
p("Table 1 reports the 757-session validation period used for selection. Lower loss is better. MAE and RMSE are in decimal-return-squared units; QLIKE is a loss value whose negative sign can arise from log(h) for small daily variances.")
metric_table(validation)
p("Table 1. Validation variance-forecast losses. GARCH had the lowest prespecified mean QLIKE (-8.310525). Its 15-leaf ML competitor was selected over 31 leaves within the ML family, but neither ML variant was competitive under QLIKE.","CaptionX")
sub("Validation VaR diagnostics")
p("Under the common zero-mean Gaussian conversion, nominal breach counts over 757 sessions are 37.85 at 95% and 7.57 at 99%. Table 2 retains all models, including poor-performing alternatives.")
var_table(validation,.95)
p("Table 2. Validation 95% one-day VaR unconditional-coverage diagnostics.","CaptionX")
var_table(validation,.99)
p("Table 3. Validation 99% one-day VaR diagnostics. Every model had more breaches than the 1% nominal expectation.","CaptionX")
p("Validation results only determined the locked specification. They are not combined with the subsequent test to form a larger 'untouched' sample.")
page()

# 6 - test
heading("5. Locked final-test results: 2022-2026")
p("Table 4 reports the single 1,241-session final test. GARCH was selected by the preceding validation period, and its test mean QLIKE remained the lowest among these candidates. This observed ordering is not a claim of statistical significance or universal superiority.")
metric_table(test)
p("Table 4. Locked test variance-forecast losses on the identical target dates.","CaptionX")
g=test["model_metrics"]["garch"]; e=test["model_metrics"]["ewma"]; hist=test["model_metrics"]["historical"]
p(f"GARCH's mean QLIKE was lower than EWMA's by {e['qlike']-g['qlike']:.6f} and lower than the historical baseline's by {hist['qlike']-g['qlike']:.6f}. Its MAE was lower than EWMA's by {e['mae']-g['mae']:.9f} and lower than historical variance's by {hist['mae']-g['mae']:.9f}; the RMSE differences were {e['rmse']-g['rmse']:.9f} and {hist['rmse']-g['rmse']:.9f}, respectively. These absolute-error differences are small in daily-variance units. No loss-difference significance test is reported: daily losses may be serially dependent, and the proxy is noisy. The observed gaps should not be called statistically significant.")
sub("Machine-learning loss instability")
p("ML-15 and ML-31 have large positive mean QLIKE, while their MAE values are much closer to those of the baselines. This contrast arises because QLIKE sharply penalizes a very small variance prediction when the next squared return is nonzero. The floor diagnosis in Section 7 traces the penalty to exact dates. The floor was specified before validation and was not revised after the test.")
page()

# 7 - VaR and floor
heading("6. VaR coverage and calendar diagnostics")
p("For every model, the lower return quantile is q[c,t+1] = sqrt(h[t+1|t]) Phi^-1(1-c), with conditional mean set to zero and a standard-normal shock. A violation is r[t+1] &lt; q[c,t+1]. Kupiec's unconditional-coverage LR statistic compares the observed breach rate to 1-c using an asymptotic chi-square(1) reference [3]. These are diagnostics conditional on the Gaussian tail assumption.")
var_table(test,.95)
p("Table 5. Locked test 95% VaR. The nominal expectation is 62.05 breaches; all models exceeded it.","CaptionX")
var_table(test,.99)
p("Table 6. Locked test 99% VaR. The nominal expectation is 12.41 breaches; all models exceeded it.","CaptionX")
sub("Calendar-year breach counts")
for level in ("0.95","0.99"):
    rows=[["Year","Historical","EWMA","GARCH","ML-15","ML-31"]]
    for year in range(2022,2027):
        rows.append([str(year)]+[str(annual["annual_breaches"][level][name][str(year)]) for name in ("historical","ewma","garch","ml_15","ml_31")])
    table(rows,[20*mm,29*mm,22*mm,25*mm,25*mm,25*mm])
    p(f"Table {'7' if level=='0.95' else '8'}. Locked test {int(float(level)*100)}% VaR breaches by calendar year. Descriptive counts only.","CaptionX")
page()

# 7 - discussion and references
heading("7. Machine-learning floor, interpretation and conclusion")
sub("Floor diagnosis")
ml=audit["model_diagnostics"]["ml_15"]
p(f"ML-15 reached the fixed 1e-10 variance floor on {len(ml['dates_at_or_below_floor'])} dates: {', '.join(ml['dates_at_or_below_floor'])}. Their QLIKE losses sum to {ml['floor_loss_sum']:,.2f}, contributing {ml['floor_contribution_to_mean_qlike']:,.2f} to the 1,241-row mean. The single 2022-05-05 loss was {ml['floor_date_qlike_losses'][0]['loss']:,.2f}. ML-31 reached the floor on 13 dates. This is a post-test diagnosis, not a new scoring or modeling rule.")
sub("Why variance ranking and Gaussian VaR diverge")
p("QLIKE compares variance forecasts against a noisy squared-return proxy, whereas VaR coverage also depends on the assumed conditional return distribution, mean, and tail shape. A variance model can rank well on QLIKE yet underestimate extreme downside quantiles under a Gaussian shock model. In the locked test, GARCH had 81 breaches at 95% and 24 at 99%, above nominal expectations of 62.05 and 12.41. GARCH's 99% breaches by year were 7, 1, 5, 5 and 6 from 2022 through 2026; one pair occurred on adjacent sessions (3-4 April 2025). The test is finite, breaches can cluster, and Kupiec does not test independence. No claim of reliable risk control follows from a favorable or unfavorable single p-value.")
sub("Reproducibility and limitations")
p("The repository provides acquisition, adjustment-audit, validation, independent-recalculation and GARCH-timing-audit scripts; frozen JSON configurations; dependency versions; and locally preserved first-run hashes. Vendor raw prices, daily return tables and the transcript containing a local username are excluded from public Git. Reacquired adjusted data may differ because corporate-action factors can be revised. No high-frequency realized variance, transaction-cost analysis, point-in-time vendor archive or formal loss-difference significance test is included.")
sub("Conclusion")
p("Validation mean QLIKE selected GARCH before the final test; it also had the lowest observed test mean QLIKE. Its absolute-error advantage over simple variance baselines was small, and all Gaussian VaR variants had excess 95% and 99% breaches. The ML baseline's near-zero variance forecasts caused severe QLIKE losses. This study demonstrates a reproducible, locked chronological comparison and transparent tail-risk diagnosis; it does not prove that GARCH generally dominates or that the VaR forecasts provide reliable risk control.")
sub("References")
p("[1] Yahoo Help. 'What is the adjusted close?' https://help.yahoo.com/kb/SLN28256.html<br/>[2] Patton, A. J. (2011). 'Volatility forecast comparison using imperfect volatility proxies.' Journal of Econometrics 160, 246-256. https://public.econ.duke.edu/~ap172/Patton_vol_proxies_JoE_2011.pdf<br/>[3] Kupiec, P. H. (1995). 'Techniques for verifying the accuracy of risk measurement models.' Federal Reserve. https://www.fedinprint.org/item/fedgfe/34596/original<br/>[4] Bollerslev, T. (1986). 'Generalized autoregressive conditional heteroskedasticity.' Journal of Econometrics 31, 307-327. https://public.econ.duke.edu/~boller/Published_Papers/joe_86.pdf","SmallX")

def footer(canvas, doc):
    canvas.saveState()
    w,h=A4
    canvas.setStrokeColor(colors.HexColor("#C7D6DE"))
    canvas.line(20*mm,18*mm,w-20*mm,18*mm)
    canvas.setFont("Helvetica",8)
    canvas.setFillColor(colors.HexColor("#617784"))
    canvas.drawString(20*mm,13*mm,"SPY volatility and VaR | Locked walk-forward study")
    canvas.drawRightString(w-20*mm,13*mm,str(doc.page))
    canvas.restoreState()

doc=SimpleDocTemplate(str(OUT),pagesize=A4,rightMargin=20*mm,leftMargin=20*mm,topMargin=21*mm,bottomMargin=23*mm,title="Forecasting SPY Volatility and Value-at-Risk",author="Portfolio research project")
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
