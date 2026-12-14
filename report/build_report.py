"""Build the academic working-paper PDF from verified first-run summaries."""

import hashlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / ".deps").exists():
    sys.path.insert(0, str(ROOT / ".deps"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------------------------
# Load and verify immutable first-run evidence
# ---------------------------------------------------------------------------
OUT = ROOT / "report" / "spy_volatility_var_locked_study.pdf"
validation = json.loads((ROOT / "results/validation_summary.json").read_text(encoding="utf-8"))
test_path = ROOT / "results/final_test_summary.json"
test = json.loads(test_path.read_text(encoding="utf-8"))
audit = json.loads((ROOT / "results/final_test_audit.json").read_text(encoding="utf-8"))
independent = json.loads((ROOT / "results/independent_recalculation.json").read_text(encoding="utf-8"))
garch_audit = json.loads((ROOT / "results/garch_timing_audit.json").read_text(encoding="utf-8"))
annual = json.loads((ROOT / "results/var_annual_counts.json").read_text(encoding="utf-8"))
execution = json.loads((ROOT / "results/final_test_execution_record.json").read_text(encoding="utf-8"))

assert (
    hashlib.sha256(test_path.read_bytes()).hexdigest()
    == execution["first_run_output_sha256"]["final_test_summary.json"]
), "final_test_summary.json hash mismatch!"
assert independent["hashes_verified"] and garch_audit["daily_forecasts_compared"] == 1241

# ---------------------------------------------------------------------------
# Matplotlib academic styling (Computer Modern math, restrained journal palette)
# ---------------------------------------------------------------------------
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "mathtext.fontset": "cm",
        "font.size": 8.5,
        "axes.titlesize": 9.2,
        "axes.labelsize": 8.5,
        "xtick.labelsize": 7.8,
        "ytick.labelsize": 7.8,
        "legend.fontsize": 7.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.7,
        "xtick.color": "#333333",
        "ytick.color": "#333333",
        "grid.color": "#D9D9D9",
        "grid.linewidth": 0.5,
        "grid.linestyle": "--",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.dpi": 300,
    }
)

C_DARK = "#1F2E3D"
C_BLUE = "#3B6998"
C_GRAY = "#8C96A0"
C_LIGHT = "#BFC7CE"
C_RED = "#A63636"


def fig_to_image(fig, width_mm):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    buf.seek(0)
    img = Image(buf)
    aspect = img.imageHeight / float(img.imageWidth)
    img.drawWidth = width_mm * mm
    img.drawHeight = width_mm * mm * aspect
    return img


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def make_fig_garch_params():
    fits = garch_audit["fits"]
    x = np.arange(len(fits))
    alpha = [f["alpha"] for f in fits]
    beta = [f["beta"] for f in fits]
    pers = [f["alpha"] + f["beta"] for f in fits]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.3, 2.25), gridspec_kw={"wspace": 0.28})
    ticks = [0, 12, 24, 36, 48, 59]
    labels = ["2022", "2023", "2024", "2025", "2026", "Dec 26"]

    ax1.plot(x, alpha, color=C_DARK, lw=1.35)
    ax1.set_title(r"(a) Shock reaction ($\hat{\alpha}_t$)")
    ax1.set_xticks(ticks)
    ax1.set_xticklabels(labels)
    ax1.set_ylim(0.142, 0.184)
    ax1.set_ylabel("Estimate")
    ax1.grid(True, axis="y", alpha=0.7)

    ax2.plot(x, pers, color=C_DARK, lw=1.35, label=r"$\hat{\alpha}_t + \hat{\beta}_t$")
    ax2.plot(x, beta, color=C_BLUE, lw=1.35, ls="--", label=r"$\hat{\beta}_t$")
    ax2.axhline(1.0, color=C_RED, lw=0.8, ls=":")
    ax2.set_title(r"(b) Persistence ($\hat{\beta}_t$ and $\hat{\alpha}_t + \hat{\beta}_t$)")
    ax2.set_xticks(ticks)
    ax2.set_xticklabels(labels)
    ax2.set_ylim(0.76, 1.02)
    ax2.grid(True, axis="y", alpha=0.7)
    ax2.legend(frameon=False, loc="center right")

    return fig_to_image(fig, 158)


def make_fig_variance_comparison():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.3, 2.35), gridspec_kw={"wspace": 0.30})

    # Panel A: QLIKE for statistical models (Validation vs Test)
    stat_keys = ["historical", "ewma", "garch"]
    stat_lbls = ["Hist. 20d", "EWMA", "GARCH(1,1)"]
    v_ql = [validation["model_metrics"][k]["qlike"] for k in stat_keys]
    t_ql = [test["model_metrics"][k]["qlike"] for k in stat_keys]
    x = np.arange(len(stat_keys))
    w = 0.34
    ax1.bar(x - w / 2, v_ql, width=w, color=C_LIGHT, edgecolor=C_DARK, lw=0.6, label="Validation (2019–2021)")
    ax1.bar(x + w / 2, t_ql, width=w, color=C_BLUE, edgecolor=C_DARK, lw=0.6, label="Locked Test (2022–2026)")
    ax1.set_title("(a) Mean QLIKE (lower is better)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(stat_lbls)
    ax1.set_ylim(-8.36, -8.08)
    ax1.set_ylabel("Mean QLIKE")
    ax1.grid(True, axis="y", alpha=0.7)
    ax1.legend(frameon=False, loc="lower left")

    # Panel B: RMSE (x 10^-4) across all 5 models
    all_keys = ["historical", "ewma", "garch", "ml_15", "ml_31"]
    all_lbls = ["Hist.", "EWMA", "GARCH", "ML-15", "ML-31"]
    v_rm = [validation["model_metrics"][k]["rmse"] * 1e4 for k in all_keys]
    t_rm = [test["model_metrics"][k]["rmse"] * 1e4 for k in all_keys]
    x2 = np.arange(len(all_keys))
    ax2.bar(x2 - w / 2, v_rm, width=w, color=C_LIGHT, edgecolor=C_DARK, lw=0.6, label="Validation (2019–2021)")
    ax2.bar(x2 + w / 2, t_rm, width=w, color=C_BLUE, edgecolor=C_DARK, lw=0.6, label="Locked Test (2022–2026)")
    ax2.set_title(r"(b) RMSE ($\times 10^{-4}$, lower is better)")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(all_lbls)
    ax2.set_ylim(0, 9.8)
    ax2.set_ylabel(r"RMSE ($\times 10^{-4}$)")
    ax2.grid(True, axis="y", alpha=0.7)
    ax2.legend(frameon=False, loc="upper left")

    return fig_to_image(fig, 158)


def make_fig_var_rates():
    keys = ["historical", "ewma", "garch", "ml_15", "ml_31"]
    lbls = ["Hist.", "EWMA", "GARCH", "ML-15", "ML-31"]
    x = np.arange(len(keys))
    w = 0.34

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.3, 2.35), gridspec_kw={"wspace": 0.28})

    v95 = [validation["var_diagnostics"][k]["0.95"]["rate"] * 100 for k in keys]
    t95 = [test["var_diagnostics"][k]["0.95"]["rate"] * 100 for k in keys]
    ax1.bar(x - w / 2, v95, width=w, color=C_LIGHT, edgecolor=C_DARK, lw=0.6, label="Validation (2019–2021)")
    ax1.bar(x + w / 2, t95, width=w, color=C_BLUE, edgecolor=C_DARK, lw=0.6, label="Locked Test (2022–2026)")
    ax1.axhline(5.0, color=C_RED, lw=1.0, ls="--", label="Nominal 5.0%")
    ax1.set_title("(a) 95% One-Day VaR Breach Rate")
    ax1.set_xticks(x)
    ax1.set_xticklabels(lbls)
    ax1.set_ylim(0, 9.5)
    ax1.set_ylabel("Exceedance rate (%)")
    ax1.grid(True, axis="y", alpha=0.7)
    ax1.legend(frameon=False, loc="upper left", fontsize=7.0)

    v99 = [validation["var_diagnostics"][k]["0.99"]["rate"] * 100 for k in keys]
    t99 = [test["var_diagnostics"][k]["0.99"]["rate"] * 100 for k in keys]
    ax2.bar(x - w / 2, v99, width=w, color=C_LIGHT, edgecolor=C_DARK, lw=0.6, label="Validation (2019–2021)")
    ax2.bar(x + w / 2, t99, width=w, color=C_BLUE, edgecolor=C_DARK, lw=0.6, label="Locked Test (2022–2026)")
    ax2.axhline(1.0, color=C_RED, lw=1.0, ls="--", label="Nominal 1.0%")
    ax2.set_title("(b) 99% One-Day VaR Breach Rate")
    ax2.set_xticks(x)
    ax2.set_xticklabels(lbls)
    ax2.set_ylim(0, 6.2)
    ax2.set_ylabel("Exceedance rate (%)")
    ax2.grid(True, axis="y", alpha=0.7)
    ax2.legend(frameon=False, loc="upper left", fontsize=7.0)

    return fig_to_image(fig, 158)


def make_fig_annual_99():
    years = ["2022", "2023", "2024", "2025", "2026"]
    x = np.arange(len(years))
    w = 0.19
    series = [
        ("historical", "Historical 20d", C_LIGHT),
        ("ewma", "EWMA", C_GRAY),
        ("garch", "GARCH(1,1)", C_DARK),
        ("ml_15", "ML-15", C_BLUE),
    ]
    fig, ax = plt.subplots(figsize=(6.3, 2.25))
    for i, (k, lbl, col) in enumerate(series):
        vals = [annual["annual_breaches"]["0.99"][k][yr] for yr in years]
        ax.bar(x + (i - 1.5) * w, vals, width=w, color=col, edgecolor="#222222", lw=0.5, label=lbl)
    ax.axhline(12.41 / 5.0, color=C_RED, lw=1.0, ls="--", label="Nominal (~2.5 / year)")
    ax.set_xticks(x)
    ax.set_xticklabels(years)
    ax.set_ylim(0, 18.5)
    ax.set_ylabel("99% VaR breaches")
    ax.set_title("Annual 99% Gaussian VaR Breaches in the Locked Test (2022–2026)")
    ax.grid(True, axis="y", alpha=0.7)
    ax.legend(frameon=False, ncol=5, loc="upper right", fontsize=7.2)
    return fig_to_image(fig, 158)


# ---------------------------------------------------------------------------
# Academic Serif Typography & Booktabs Tables
# ---------------------------------------------------------------------------
MARGIN = 25 * mm
CONTENT_W = A4[0] - 2 * MARGIN  # 160 mm

styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="PaperTitle",
        parent=styles["Title"],
        fontName="Times-Bold",
        fontSize=15.0,
        leading=19.5,
        alignment=TA_CENTER,
        textColor=colors.black,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="PaperMeta",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=9.8,
        leading=13.5,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#333333"),
        spaceAfter=10,
    )
)
styles.add(
    ParagraphStyle(
        name="AbstractHeading",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=9.8,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.black,
        spaceBefore=4,
        spaceAfter=4,
    )
)
styles.add(
    ParagraphStyle(
        name="AbstractBody",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=9.0,
        leading=12.6,
        alignment=TA_JUSTIFY,
        leftIndent=10 * mm,
        rightIndent=10 * mm,
        textColor=colors.black,
        spaceAfter=5,
    )
)
styles.add(
    ParagraphStyle(
        name="Keywords",
        parent=styles["Normal"],
        fontName="Times-Italic",
        fontSize=8.6,
        leading=11.8,
        alignment=TA_JUSTIFY,
        leftIndent=10 * mm,
        rightIndent=10 * mm,
        textColor=colors.HexColor("#222222"),
        spaceAfter=10,
    )
)
styles.add(
    ParagraphStyle(
        name="SecH1",
        parent=styles["Heading1"],
        fontName="Times-Bold",
        fontSize=11.5,
        leading=15,
        textColor=colors.black,
        spaceBefore=11,
        spaceAfter=4.5,
        keepWithNext=True,
    )
)
styles.add(
    ParagraphStyle(
        name="SecH2",
        parent=styles["Heading2"],
        fontName="Times-BoldItalic",
        fontSize=10.0,
        leading=13.5,
        textColor=colors.black,
        spaceBefore=8,
        spaceAfter=3.5,
        keepWithNext=True,
    )
)
styles.add(
    ParagraphStyle(
        name="Body",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=9.8,
        leading=13.6,
        alignment=TA_JUSTIFY,
        textColor=colors.black,
        spaceAfter=5.5,
    )
)
styles.add(
    ParagraphStyle(
        name="EqStyle",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=9.6,
        leading=13,
        alignment=TA_CENTER,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="EqNum",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=9.2,
        leading=13,
        alignment=TA_RIGHT,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="TblCap",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=8.8,
        leading=11.8,
        alignment=TA_JUSTIFY,
        textColor=colors.black,
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=True,
    )
)
styles.add(
    ParagraphStyle(
        name="FigCap",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=8.6,
        leading=11.5,
        alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#222222"),
        spaceBefore=3,
        spaceAfter=8,
    )
)
styles.add(
    ParagraphStyle(
        name="CellL",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=8.5,
        leading=10.8,
        alignment=TA_LEFT,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="CellR",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=8.5,
        leading=10.8,
        alignment=TA_RIGHT,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="CellHdrL",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=8.5,
        leading=10.8,
        alignment=TA_LEFT,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="CellHdrR",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=8.5,
        leading=10.8,
        alignment=TA_RIGHT,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="MonoCell",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=7.0,
        leading=9.4,
        alignment=TA_LEFT,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="RefItem",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=8.8,
        leading=12.0,
        leftIndent=6 * mm,
        firstLineIndent=-6 * mm,
        alignment=TA_JUSTIFY,
        textColor=colors.black,
        spaceAfter=3.5,
    )
)

story = []


def p(text, style="Body"):
    story.append(Paragraph(text, styles[style]))


def h1(text):
    story.append(Paragraph(text, styles["SecH1"]))


def h2(text):
    story.append(Paragraph(text, styles["SecH2"]))


def equation(expr, num):
    t = Table(
        [[Paragraph(expr, styles["EqStyle"]), Paragraph(f"({num})", styles["EqNum"])]],
        colWidths=[CONTENT_W - 14 * mm, 14 * mm],
    )
    t.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(t)


def booktabs_table(caption, headers, rows, widths, right_cols=None):
    right_cols = set(right_cols or [])
    data = [
        [
            Paragraph(str(h), styles["CellHdrR"] if j in right_cols else styles["CellHdrL"])
            for j, h in enumerate(headers)
        ]
    ]
    for r in rows:
        data.append(
            [
                c if isinstance(c, Paragraph) else Paragraph(str(c), styles["CellR"] if j in right_cols else styles["CellL"])
                for j, c in enumerate(r)
            ]
        )
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="CENTER")
    t.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.black),
                ("LINEBELOW", (0, 0), (-1, 0), 0.55, colors.black),
                ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
                ("TOPPADDING", (0, 0), (-1, -1), 3.2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
            ]
        )
    )
    story.append(KeepTogether([Paragraph(caption, styles["TblCap"]), t, Spacer(1, 6)]))


def add_figure(img_obj, caption):
    story.append(KeepTogether([Spacer(1, 3), img_obj, Paragraph(caption, styles["FigCap"])]))


def fmt_p(v):
    return f"{v:.4f}" if v >= 1e-3 else f"{v:.2e}"


def loss_rows(summary):
    labels = [
        ("historical", "Historical 20d"),
        ("ewma", "EWMA (&lambda; = 0.94)"),
        ("garch", "GARCH(1,1) *"),
        ("ml_15", "HistGBR (15 leaves)"),
        ("ml_31", "HistGBR (31 leaves)"),
    ]
    out = []
    for key, lbl in labels:
        m = summary["model_metrics"][key]
        out.append([lbl, f"{m['qlike']:.6f}", f"{m['mae']:.9f}", f"{m['rmse']:.9f}"])
    return out


def var_combined_rows(summary):
    labels = [
        ("historical", "Historical 20d"),
        ("ewma", "EWMA (&lambda; = 0.94)"),
        ("garch", "GARCH(1,1) *"),
        ("ml_15", "HistGBR (15 leaves)"),
        ("ml_31", "HistGBR (31 leaves)"),
    ]
    out = []
    for key, lbl in labels:
        v95 = summary["var_diagnostics"][key]["0.95"]
        v99 = summary["var_diagnostics"][key]["0.99"]
        out.append(
            [
                lbl,
                f"{v95['breaches']}",
                f"{v95['rate'] * 100:.2f}%",
                f"{fmt_p(v95['p_value_asymptotic'])}",
                f"{v99['breaches']}",
                f"{v99['rate'] * 100:.2f}%",
                f"{fmt_p(v99['p_value_asymptotic'])}",
            ]
        )
    return out


# ===========================================================================
# Title Block & Abstract
# ===========================================================================
story.append(
    Paragraph(
        "Forecasting SPY Volatility and Value-at-Risk:<br/>"
        "A Locked Walk-Forward Comparison of GARCH and Machine Learning",
        styles["PaperTitle"],
    )
)
story.append(
    Paragraph(
        "Application Portfolio Working Paper &nbsp;&middot;&nbsp; NUS Master of Financial Engineering<br/>"
        "December 14, 2026",
        styles["PaperMeta"],
    )
)

story.append(Paragraph("Abstract", styles["AbstractHeading"]))
story.append(
    Paragraph(
        "We compare five next-session conditional variance models—20-day historical variance, RiskMetrics EWMA "
        "(&lambda; = 0.94), Gaussian zero-mean GARCH(1,1), and two histogram gradient-boosting specifications "
        "(15 and 31 leaves)—on daily SPY adjusted-close log returns from January 2010 through December 2026 "
        "(4,262 NYSE sessions). To avoid look-ahead bias and post-test tuning, model selection is restricted to "
        "a 2019–2021 validation period (757 sessions) under mean QLIKE loss, frozen via SHA-256 configuration "
        "hashes, and evaluated once on an untouched 2022–2026 test sample (1,241 sessions). Validation QLIKE "
        "selects GARCH(1,1) (&minus;8.310525), which also records the lowest test mean QLIKE (&minus;8.232271). "
        "Absolute-error differences relative to EWMA and historical variance are small, however, and no formal "
        "significance test was predeclared. Under a common Gaussian one-day Value-at-Risk (VaR) rule, every "
        "model suffers excess tail breaches in the test sample: GARCH records 81 breaches at 95% (nominal 62.05) "
        "and 24 at 99% (nominal 12.41). Meanwhile, unconstrained tree-based regression occasionally hits the "
        "predeclared 10<sup>&minus;10</sup> variance floor, generating extreme QLIKE losses. The results underscore "
        "both the value of locked out-of-sample evaluation and the gap between variance ranking and tail-risk coverage.",
        styles["AbstractBody"],
    )
)
story.append(
    Paragraph(
        "<b>Keywords:</b> Volatility forecasting; GARCH(1,1); Gradient boosting; QLIKE loss; Value-at-Risk; Walk-forward validation.",
        styles["Keywords"],
    )
)

# ===========================================================================
# 1. Introduction
# ===========================================================================
h1("1. Introduction")
p(
    "Forecasting next-day equity index volatility is a standard input to risk budgeting, option hedging, and "
    "Value-at-Risk (VaR) limits. While parametric conditional heteroskedasticity models such as GARCH(1,1) "
    "(Bollerslev, 1986) and RiskMetrics EWMA remain industry benchmarks, gradient-boosted trees are frequently "
    "proposed as flexible nonlinear alternatives. In practice, empirical comparisons between parametric and "
    "machine-learning volatility models often suffer from two methodological pitfalls: repeated tuning on the "
    "test sample, and reliance on loss functions or unconstrained targets that behave poorly under noisy daily "
    "variance proxies."
)
p(
    "This paper conducts a strictly chronological, single-pass walk-forward study on daily returns of the SPDR "
    "S&amp;P 500 ETF Trust (SPY) over 2010–2026. Using only information available after the close of session "
    "<i>t</i>, each model forecasts next-session conditional variance <i>h</i><sub>t+1|t</sub> and converts that "
    "forecast into 95% and 99% one-day Gaussian VaR thresholds. We partition the data into a 2010–2018 training "
    "window, a 2019–2021 validation window used solely for model selection under QLIKE loss (Patton, 2011), and "
    "a single hash-locked 2022–2026 test window. All first-run test outputs, scripts, and configurations remain "
    "preserved locally without post-test retuning."
)
p(
    "Three main findings emerge. First, GARCH(1,1) selected on validation QLIKE retains the lowest observed test "
    "QLIKE (&minus;8.232271) and exhibits smooth, stationary parameter paths across 60 monthly expanding-window "
    "refits, though its MAE and RMSE advantages over EWMA and 20-day historical variance are small. Second, "
    "unconstrained histogram gradient boosting produces occasional near-zero variance forecasts that clip at the "
    "predeclared 10<sup>&minus;10</sup> floor, causing severe QLIKE penalties even though its MAE stays close to "
    "classical baselines. Third, ranking first on QLIKE does not yield adequate Gaussian VaR coverage: all five "
    "models breach both 95% and 99% thresholds well above nominal rates. Accordingly, we make no claim of "
    "statistically significant model dominance or reliable tail-risk control."
)

# ===========================================================================
# 2. Data and Return Construction
# ===========================================================================
h1("2. Data and Return Construction")
p(
    "Daily SPY prices and corporate-action events were downloaded from the Yahoo Finance chart endpoint on "
    "December 14, 2026 at 06:00:27 UTC. The immutable local snapshot contains 4,262 NYSE trading sessions from "
    "January 4, 2010 through December 11, 2026 (SHA-256 digest in Appendix Table 6). Let <i>A</i><sub>t</sub> "
    "denote Yahoo's adjusted closing price, which incorporates stock splits and cash-dividend adjustments "
    "(Yahoo Help, 2026). Daily decimal log returns are computed uniformly for all models and VaR backtests as"
)
equation("<i>r</i><sub>t</sub> = ln(<i>A</i><sub>t</sub> / <i>A</i><sub>t&minus;1</sub>),", 1)
p(
    "and the realized evaluation proxy for next-session conditional variance is the squared return "
    "<i>y</i><sub>t+1</sub> = <i>r</i><sub>t+1</sub><sup>2</sup>, measured in daily decimal-return-squared units. "
    "All variance forecasts <i>h</i><sub>t+1|t</sub> share these units (daily standard deviation is "
    "&radic;<i>h</i><sub>t+1|t</sub>; annualized volatility under a 252-day convention is &radic;(252<i>h</i><sub>t+1|t</sub>)). "
    "Because a single squared daily return is a noisy proxy for latent conditional variance, we make no claim of "
    "intraday realized volatility measurement."
)

booktabs_table(
    "<b>Table 1.</b> Chronological sample split by realized target session. Every target date matches the NYSE calendar with zero missing sessions.",
    ["Sample Role", "Calendar Rule", "Actual Target Dates", "Sessions", "Missing NYSE"],
    [
        ["Training", "2010–2018", "2010-01-04 to 2018-12-31", "2,264", "0"],
        ["Validation (selection)", "2019–2021", "2019-01-02 to 2021-12-31", "757", "0"],
        ["Locked final test", "2022–2026", "2022-01-03 to 2026-12-11", "1,241", "0"],
        ["Total", "2010–2026", "2010-01-04 to 2026-12-11", "4,262", "0"],
    ],
    [36 * mm, 24 * mm, 50 * mm, 24 * mm, 26 * mm],
    right_cols={3, 4},
)

p(
    "Automated quality checks verified strictly ascending unique dates, zero nonpositive or nonfinite prices, "
    "and exact alignment with the NYSE exchange calendar (Table 1). All 67 dividend ex-dates passed an explicit "
    "adjustment-factor reconciliation against 1 &minus; <i>D</i><sub>t</sub> / <i>C</i><sub>t&minus;1</sub> at a "
    "tolerance of 10<sup>&minus;5</sup> (maximum factor-ratio error 5.53 &times; 10<sup>&minus;7</sup>; zero "
    "non-dividend factor jumps above tolerance). Two crisis observations exceeded the prespecified 10% absolute "
    "return flag (March 12, 2020: &minus;10.06%; March 16, 2020: &minus;11.59%); both matched raw close-to-close "
    "moves on non-dividend dates and were retained. Because historical adjusted prices are retroactively updated "
    "by the data vendor after subsequent distributions, the series is internally consistent but not a strict "
    "point-in-time historical archive."
)

# ===========================================================================
# 3. Models, Scoring, and Walk-Forward Protocol
# ===========================================================================
h1("3. Models, Scoring, and Walk-Forward Protocol")
p(
    "Each candidate maps information available at the close of session <i>t</i> to a positive next-session "
    "conditional variance forecast <i>h</i><sub>t+1|t</sub> on identical target dates. We compare five predeclared "
    "specifications spanning simple rolling estimators, parametric GARCH, and tree-based machine learning:"
)
p(
    "<b>Historical 20-session variance</b> sets <i>h</i><sub>t+1|t</sub> to the equal-weighted average of the "
    "preceding 20 squared daily log returns, updated daily. <b>EWMA</b> follows the RiskMetrics recursion "
    "(J.P. Morgan / Reuters, 1996), <i>h</i><sub>t+1|t</sub> = 0.94<i>h</i><sub>t|t&minus;1</sub> + 0.06<i>r</i><sub>t</sub><sup>2</sup>, "
    "initialized from the first 20 squared returns and updated daily. <b>GARCH(1,1)</b> assumes a zero conditional "
    "mean and Gaussian standardized innovations (Bollerslev, 1986),"
)
equation(
    "<i>h</i><sub>t+1|t</sub> = &omega; + &alpha;<i>r</i><sub>t</sub><sup>2</sup> + &beta;<i>h</i><sub>t|t&minus;1</sub>, "
    "&nbsp;&nbsp; &omega; &gt; 0, &nbsp; &alpha;, &beta; &ge; 0.",
    2,
)
p(
    "Parameters are estimated by maximum likelihood on an expanding window of percentage returns (100<i>r</i><sub>t</sub>) "
    "for numerical conditioning, refitted on the first target session of each calendar month, filtered daily between "
    "refits, and rescaled by 10<sup>&minus;4</sup> back to decimal variance units. For the machine-learning baseline, "
    "we fit scikit-learn's <b>HistGradientBoostingRegressor</b> to predict scaled next-session squared returns "
    "(10<sup>4</sup><i>r</i><sub>t+1</sub><sup>2</sup>) from 15 strictly causal features: <i>r</i>, |<i>r</i>|, and "
    "<i>r</i><sup>2</sup> at lags 0, 1, and 2, together with trailing 5-, 20-, and 60-session means of <i>r</i><sup>2</sup> "
    "and |<i>r</i>|. Hyperparameters are fixed before validation (<font name='Courier' size='8.2'>max_iter=150</font>, "
    "<font name='Courier' size='8.2'>learning_rate=0.05</font>, <font name='Courier' size='8.2'>l2_regularization=0.1</font>, "
    "<font name='Courier' size='8.2'>min_samples_leaf=20</font>, <font name='Courier' size='8.2'>random_state=42</font>) "
    "across two prespecified leaf capacities: 15 leaves (ML-15) and 31 leaves (ML-31). Trees are refitted monthly on "
    "expanding windows using only labels already observed by origin <i>t</i>, and raw variance forecasts are floored "
    "at 10<sup>&minus;10</sup>."
)

h2("3.1 Loss Functions, Selection Rule, and VaR Backtest")
p(
    "Following Patton (2011), model selection is governed exclusively by mean Quasi-Likelihood (QLIKE) loss, "
    "which yields consistent forecast rankings under noisy volatility proxies:"
)
equation(
    "QLIKE(<i>h</i>, <i>y</i>) = ln(max(<i>h</i>, 10<sup>&minus;10</sup>)) + <i>y</i> / max(<i>h</i>, 10<sup>&minus;10</sup>), "
    "&nbsp;&nbsp; <i>y</i> = <i>r</i><sub>t+1</sub><sup>2</sup>.",
    3,
)
p(
    "Because daily SPY variances are on the order of 10<sup>&minus;4</sup>, ln(<i>h</i>) is negative and mean "
    "QLIKE is negative for well-calibrated models; lower values represent better forecasts. MAE and RMSE of "
    "<i>h</i> &minus; <i>y</i> are reported as secondary metrics. The prespecified rule selects the model with "
    "the lowest 2019–2021 validation mean QLIKE (with a simplicity tie-breaker for gaps &le; 10<sup>&minus;6</sup>). "
    "For downside risk evaluation, each variance forecast is converted into a one-day lower return quantile under "
    "zero conditional mean and standard-normal shocks,"
)
equation(
    "<i>q</i><sub>c,t+1</sub> = &radic;<i>h</i><sub>t+1|t</sub> &Phi;<sup>&minus;1</sup>(1 &minus; <i>c</i>), "
    "&nbsp;&nbsp; <i>c</i> &isin; {0.95, 0.99},",
    4,
)
p(
    "where a breach occurs if <i>r</i><sub>t+1</sub> &lt; <i>q</i><sub>c,t+1</sub>. Unconditional coverage is "
    "assessed via Kupiec's (1995) likelihood-ratio statistic (LR<sub>uc</sub>) against an asymptotic "
    "&chi;<sup>2</sup>(1) reference. VaR diagnostics do not override QLIKE-based model selection."
)

h2("3.2 Pretest Lock, Independent Audit, and Parameter Stability")
p(
    "During validation, the code physically truncates the dataset at December 31, 2021 before feature construction "
    "or model fitting. Once the 757 validation rows were complete, the selected model, comparator list, boundaries, "
    "and source data SHA-256 were frozen in <font name='Courier' size='8.2'>configs/final_test_lock_v1.json</font>. "
    "The locked test was then executed once on December 14, 2026 (14:15:31–14:16:26 Asia/Shanghai), and the raw "
    "prediction CSV, summary JSON, and execution log were archived read-only."
)
p(
    "Two independent read-only scripts audited the archived outputs without modifying them. First, "
    "<font name='Courier' size='8.2'>scripts/verify_locked_results.py</font> confirmed all SHA-256 digests and "
    "recomputed every QLIKE, MAE, RMSE, VaR breach count, and Kupiec statistic from the daily prediction tables, "
    "matching saved summaries within 10<sup>&minus;9</sup>. Second, <font name='Courier' size='8.2'>scripts/audit_garch_timing.py</font> "
    "independently refitted GARCH(1,1) at all 60 monthly origins (January 2022–December 2026) using strictly "
    "causal expanding returns and reconstructed all 1,241 daily variances, matching the archived GARCH column to "
    "within 1.08 &times; 10<sup>&minus;19</sup>. All 60 refits terminated with convergence flag 0 and 0 warnings "
    "when warnings were enabled; note, however, that the original locked run used <font name='Courier' size='8.2'>show_warning=False</font>, "
    "so textual warnings were not independently logged during the first execution."
)

fits = garch_audit["fits"]
alphas = [f["alpha"] for f in fits]
betas = [f["beta"] for f in fits]
pers = [f["alpha"] + f["beta"] for f in fits]
add_figure(
    make_fig_garch_params(),
    f"<b>Figure 1.</b> Monthly expanding-window GARCH(1,1) parameter paths across all 60 refits in the locked test "
    f"(2022-01 to 2026-12; sample size expanding from {fits[0]['training_rows']:,} to {fits[-1]['training_rows']:,} "
    f"returns). Estimates evolve smoothly: &alpha; &isin; [{min(alphas):.4f}, {max(alphas):.4f}], "
    f"&beta; &isin; [{min(betas):.4f}, {max(betas):.4f}], and persistence &alpha; + &beta; &isin; "
    f"[{min(pers):.4f}, {max(pers):.4f}] remains strictly below unity (dotted line).",
)

# ===========================================================================
# 4. Validation Results and Model Selection (2019–2021)
# ===========================================================================
h1("4. Validation Results and Model Selection (2019–2021)")
p(
    "Tables 2 and 3 report the 757-session validation window (January 2, 2019 through December 31, 2021), which "
    "encompasses both the calm 2019 regime and the March 2020 COVID-19 shock. Validation statistics are kept "
    "strictly separate from the locked test and are never pooled with 2022–2026 observations."
)

booktabs_table(
    "<b>Table 2.</b> Validation period variance-forecast losses (2019–2021, <i>n</i> = 757). Lower is better for all metrics. Asterisk (*) denotes the model selected by prespecified minimum mean QLIKE.",
    ["Model", "Mean QLIKE", "MAE (dec. sq.)", "RMSE (dec. sq.)"],
    loss_rows(validation),
    [52 * mm, 36 * mm, 36 * mm, 36 * mm],
    right_cols={1, 2, 3},
)

p(
    "GARCH(1,1) achieved the lowest validation mean QLIKE (&minus;8.310525), improving on EWMA by 0.118851 and "
    "on 20-day historical variance by 0.165265, while also recording the lowest MAE and RMSE. Both tree-based "
    "specifications experienced severe QLIKE blow-ups (34,265.99 for ML-15; 41,005.43 for ML-31) even though "
    "their MAE values (0.000187 and 0.000188) were close to GARCH. Inspection of the validation counts showed "
    "that 15 raw ML-15 predictions and 21 raw ML-31 predictions hit the 10<sup>&minus;10</sup> floor. Under the "
    "frozen rule, GARCH(1,1) was locked as the selected model and ML-15 as the better predefined ML comparator, "
    "with both ML models retained in the test configuration."
)

booktabs_table(
    "<b>Table 3.</b> Validation period one-day Gaussian VaR diagnostics (2019–2021, <i>n</i> = 757). Nominal expected breaches are 37.85 (5.00%) at 95% and 7.57 (1.00%) at 99%. Kupiec <i>p</i>-values use the asymptotic &chi;<sup>2</sup>(1) reference.",
    ["Model", "95% Br.", "95% Rate", "95% p-val", "99% Br.", "99% Rate", "99% p-val"],
    var_combined_rows(validation),
    [43 * mm, 17 * mm, 21 * mm, 21 * mm, 17 * mm, 21 * mm, 20 * mm],
    right_cols={1, 2, 3, 4, 5, 6},
)

p(
    "Validation VaR diagnostics already foreshadowed tail-calibration issues (Table 3). At 95% confidence, "
    "Historical, EWMA, GARCH, and ML-15 all stayed close to the 5% nominal rate (5.15%–5.68%, Kupiec "
    "<i>p</i> &gt; 0.40), whereas ML-31 breached 7.79% of sessions. At 99% confidence, however, every model "
    "recorded roughly three to five times the nominal 1% rate (2.91%–5.15%, all <i>p</i> &lt; 2 &times; 10<sup>&minus;5</sup>), "
    "indicating that Gaussian quantiles underestimate SPY left-tail risk."
)

# ===========================================================================
# 5. Locked Final-Test Variance Results (2022–2026)
# ===========================================================================
h1("5. Locked Final-Test Variance Results (2022–2026)")
p(
    "Table 4 summarizes the single locked evaluation over the 1,241 target sessions from January 3, 2022 through "
    "December 11, 2026. All five models produced finite positive variance forecasts on every date with zero "
    "dropped observations. Figure 2 contrasts validation and locked-test loss levels across models."
)

booktabs_table(
    "<b>Table 4.</b> Locked final-test variance-forecast losses (2022–2026, <i>n</i> = 1,241). GARCH(1,1) (*) was preselected on 2019–2021 validation QLIKE prior to test access.",
    ["Model", "Mean QLIKE", "MAE (dec. sq.)", "RMSE (dec. sq.)"],
    loss_rows(test),
    [52 * mm, 36 * mm, 36 * mm, 36 * mm],
    right_cols={1, 2, 3},
)

add_figure(
    make_fig_variance_comparison(),
    "<b>Figure 2.</b> Variance-forecast accuracy across validation (2019–2021) and locked test (2022–2026). "
    "Panel (a) compares mean QLIKE for the three non-degenerate statistical models (ML-15 and ML-31 exceed 12,000 "
    "due to floor clipping). Panel (b) reports RMSE (&times;10<sup>&minus;4</sup>) for all five models; test RMSE "
    "levels are lower than validation across all models because 2022–2026 lacks a single month comparable to March 2020.",
)

g = test["model_metrics"]["garch"]
e = test["model_metrics"]["ewma"]
hist = test["model_metrics"]["historical"]
p(
    f"Two features of Table 4 stand out. First, preselected GARCH(1,1) retained the lowest test mean QLIKE "
    f"(&minus;8.232271), beating EWMA by {e['qlike'] - g['qlike']:.6f} and 20-day historical variance by "
    f"{hist['qlike'] - g['qlike']:.6f}. In absolute-error terms, however, the gaps between the statistical models "
    f"are narrow: GARCH's MAE improves on EWMA by only {e['mae'] - g['mae']:.9f} (0.15%) and on Historical 20d by "
    f"{hist['mae'] - g['mae']:.9f} (2.29%), while RMSE differs by {e['rmse'] - g['rmse']:.9f} and "
    f"{hist['rmse'] - g['rmse']:.9f}, respectively. Because daily squared-return losses are noisy and serially "
    f"dependent, and no formal loss-difference test (e.g., Diebold–Mariano) was predeclared before test access, "
    f"these small differences should not be interpreted as statistically significant."
)
p(
    "Second, ML-15 (mean QLIKE 12,884.43) and ML-31 (16,902.98) again suffered extreme QLIKE losses despite "
    "recording test MAE values (0.000142 and 0.000143) within 6% of GARCH. Post-test audit diagnostics trace "
    "this instability to exact floor-clipped dates. ML-15 reached the 10<sup>&minus;10</sup> floor on 7 test "
    "dates (2022-05-05, 2022-08-29, 2022-11-11, 2022-11-16, 2022-12-01, 2025-05-06, and 2025-05-15). Those 7 "
    "observations generated a cumulative QLIKE loss of 15,998,479.22—contributing +12,891.60 to the 1,241-row "
    "mean, with May 5, 2022 alone contributing 13,097,019.71. Excluding those 7 clipped dates, ML-15 averaged "
    "&minus;7.2169, still weaker than GARCH's &minus;8.2323. ML-31 clipped on 13 dates, adding +16,910.98 to its "
    "mean QLIKE (unclipped mean &minus;8.0799). Unconstrained squared-error trees predict raw variance without a "
    "positivity-preserving link function, so occasional near-zero leaves trigger massive QLIKE penalties."
)

# ===========================================================================
# 6. Value-at-Risk Backtesting and Calendar Diagnostics
# ===========================================================================
h1("6. Value-at-Risk Backtesting and Calendar Diagnostics")
p(
    "Over the 1,241 locked test sessions, a correctly calibrated VaR model expects 62.05 breaches at 95% "
    "confidence and 12.41 breaches at 99% confidence. Table 5 and Figure 3 show that every model breached "
    "excessively at both levels under the common zero-mean Gaussian conversion."
)

booktabs_table(
    "<b>Table 5.</b> Locked final-test one-day Gaussian VaR diagnostics (2022–2026, <i>n</i> = 1,241). Nominal expectations are 62.05 breaches (5.00%) at 95% and 12.41 breaches (1.00%) at 99%.",
    ["Model", "95% Br.", "95% Rate", "95% p-val", "99% Br.", "99% Rate", "99% p-val"],
    var_combined_rows(test),
    [43 * mm, 17 * mm, 21 * mm, 21 * mm, 17 * mm, 21 * mm, 20 * mm],
    right_cols={1, 2, 3, 4, 5, 6},
)

add_figure(
    make_fig_var_rates(),
    "<b>Figure 3.</b> Empirical one-day Gaussian VaR exceedance rates across validation (2019–2021) and locked "
    "test (2022–2026), compared against nominal 5.0% and 1.0% targets (dashed lines). Undercoverage is pervasive "
    "in the 99% tail across both periods.",
)

p(
    "Preselected GARCH(1,1) recorded 81 breaches at 95% (6.53%, Kupiec LR = 5.581, <i>p</i> = 0.0182) and 24 "
    "breaches at 99% (1.93%, Kupiec LR = 8.588, <i>p</i> = 0.0034)—nearly twice the nominal 1% expectation. "
    "Historical 20d (79 and 27) and EWMA (80 and 23) exhibited nearly identical undercoverage, while ML-15 "
    "(92 and 35) and ML-31 (92 and 38) performed worse still. This highlights a central risk-management lesson: "
    "a model can rank first on QLIKE variance accuracy yet fail tail-quantile calibration when paired with "
    "symmetric Gaussian shocks, because equity index returns exhibit negative skewness, leverage effects, and "
    "heavier-than-normal tails."
)

add_figure(
    make_fig_annual_99(),
    "<b>Figure 4.</b> Calendar-year 99% VaR breaches in the locked test (2022–2026). GARCH(1,1) recorded 7, 1, 5, "
    "5, and 6 breaches from 2022 through 2026, exceeding the ~2.5/year nominal rate in four of five years.",
)

p(
    "Figure 4 breaks down 99% breaches by calendar year. Across 2022–2026, GARCH's annual 95% breach counts "
    "were 23, 15, 12, 16, and 15 (EWMA: 20, 13, 15, 13, 19; Historical: 18, 14, 16, 11, 20), and its 99% counts "
    "were 7, 1, 5, 5, and 6. Notably, GARCH experienced one adjacent-session 99% breach pair on April 3–4, 2025 "
    "(longest consecutive run of two); Historical (1 pair), EWMA (1 pair), ML-15 (3 pairs), and ML-31 (4 pairs) "
    "likewise showed consecutive tail breaches. Because Kupiec's test checks only unconditional coverage under "
    "asymptotic approximations and ignores breach clustering (Christoffersen, 1998), neither the VaR counts nor "
    "the p-values support any claim of reliable risk control."
)

# ===========================================================================
# 7. Limitations and Conclusion
# ===========================================================================
h1("7. Limitations and Conclusion")
p(
    "Several limitations bound the scope of this study. First, daily squared returns are a noisy proxy for latent "
    "variance; we do not incorporate intraday realized volatility because free, redistributable, uniform 2010–2026 "
    "intraday data were unavailable. Second, historical Yahoo adjusted closes can be revised retroactively after "
    "corporate actions, and free access does not permit redistributing raw vendor rows; accordingly, raw JSON "
    "snapshots, daily return prediction CSVs, and the local execution log (which contains a machine username) "
    "are excluded from public Git, while all scripts, configs, unit tests, aggregate summaries, and SHA-256 "
    "digests are published. Third, no formal loss-difference significance test was predeclared before test access. "
    "Finally, no post-test modifications were made; natural next steps for a separate, newly locked study include "
    "heavy-tailed asymmetric GARCH specifications (e.g., GJR-GARCH with Student-<i>t</i> innovations), "
    "Christoffersen conditional-coverage backtests, and log-variance or custom-QLIKE targets for gradient boosting."
)
p(
    "In sum, a locked walk-forward comparison on 17 years of SPY returns selects GARCH(1,1) on 2019–2021 "
    "validation QLIKE, and GARCH(1,1) retains the lowest observed mean QLIKE (&minus;8.232271) on the untouched "
    "2022–2026 test sample with stable monthly parameters. At the same time, its absolute-error margins over "
    "EWMA and historical variance are modest, unconstrained tree-based variance forecasts fail sharply at the "
    "10<sup>&minus;10</sup> floor, and Gaussian 95%/99% VaR rules exhibit systematic undercoverage across all "
    "models. Presenting both the verified strengths and the clear failure modes reflects the empirical reality "
    "of daily equity volatility and tail-risk forecasting."
)

# ===========================================================================
# References
# ===========================================================================
h1("References")
refs = [
    "Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. <i>Journal of Econometrics</i>, 31(3), 307–327.",
    "Christoffersen, P. F. (1998). Evaluating interval forecasts. <i>International Economic Review</i>, 39(4), 841–862.",
    "J.P. Morgan / Reuters (1996). <i>RiskMetrics Technical Document</i> (4th ed.). New York.",
    "Kupiec, P. H. (1995). Techniques for verifying the accuracy of risk measurement models. <i>Journal of Derivatives</i>, 3(2), 73–84.",
    "Patton, A. J. (2011). Volatility forecast comparison using imperfect volatility proxies. <i>Journal of Econometrics</i>, 160(1), 246–256.",
    "Yahoo Help (2026). What is the adjusted close? https://help.yahoo.com/kb/SLN28256.html",
]
for ref in refs:
    story.append(Paragraph(ref, styles["RefItem"]))

# ===========================================================================
# Appendix: Cryptographic Provenance
# ===========================================================================
prov_rows = [
    ["Raw Yahoo SPY snapshot (local)", Paragraph(execution["source_data_sha256"], styles["MonoCell"])],
    ["Validation config (configs/validation_v1.json)", Paragraph(execution["validation_config_sha256"], styles["MonoCell"])],
    ["Final-test lock (configs/final_test_lock_v1.json)", Paragraph(execution["final_config_sha256"], styles["MonoCell"])],
    ["Model code (src/validation.py)", Paragraph(execution["model_code_sha256"], styles["MonoCell"])],
    ["Final-test runner (scripts/run_final_test.py)", Paragraph(execution["runner_code_sha256"], styles["MonoCell"])],
    ["First-run predictions CSV (local read-only)", Paragraph(execution["first_run_output_sha256"]["final_test_predictions.csv"], styles["MonoCell"])],
    ["First-run summary JSON (tracked)", Paragraph(execution["first_run_output_sha256"]["final_test_summary.json"], styles["MonoCell"])],
    ["Post-test audit JSON (tracked)", Paragraph(execution["audit_file_sha256"], styles["MonoCell"])],
]
app_hdr = Paragraph("Appendix: Verified First-Run Provenance", styles["SecH1"])
app_cap = Paragraph(
    f"<b>Table 6.</b> SHA-256 digests from <font name='Courier' size='8.0'>results/final_test_execution_record.json</font> "
    f"(single locked run: {execution['start_local']}–{execution['end_local']} {execution['local_timezone']}, Python {execution['python_version']}, exit code {execution['exit_code']}).",
    styles["TblCap"],
)
app_data = [
    [Paragraph("Artifact", styles["CellHdrL"]), Paragraph("SHA-256 Digest", styles["CellHdrL"])]
] + [[Paragraph(r[0], styles["CellL"]), r[1]] for r in prov_rows]
app_tbl = Table(app_data, colWidths=[56 * mm, 104 * mm], repeatRows=1, hAlign="CENTER")
app_tbl.setStyle(
    TableStyle(
        [
            ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.black),
            ("LINEBELOW", (0, 0), (-1, 0), 0.55, colors.black),
            ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.black),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
            ("TOPPADDING", (0, 0), (-1, -1), 3.2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
        ]
    )
)
story.append(KeepTogether([app_hdr, app_cap, app_tbl]))


# ---------------------------------------------------------------------------
# Minimal Academic Page Numbers (centered bottom, classic LaTeX style)
# ---------------------------------------------------------------------------
def page_chrome(canvas, doc):
    canvas.saveState()
    w, _ = A4
    canvas.setFont("Times-Roman", 9)
    canvas.setFillColor(colors.HexColor("#333333"))
    canvas.drawCentredString(w / 2.0, 14 * mm, str(doc.page))
    canvas.restoreState()


doc = SimpleDocTemplate(
    str(OUT),
    pagesize=A4,
    leftMargin=MARGIN,
    rightMargin=MARGIN,
    topMargin=22 * mm,
    bottomMargin=22 * mm,
    title="Forecasting SPY Volatility and Value-at-Risk: A Locked Walk-Forward Comparison of GARCH and Machine Learning",
    author="NUS MFE Application Portfolio",
    subject="Locked walk-forward volatility and Value-at-Risk forecasting study on SPY (2010-2026)",
)
doc.build(story, onFirstPage=page_chrome, onLaterPages=page_chrome)
print(OUT)
