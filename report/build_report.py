"""Build the submission-ready NUS MFE application report from verified first-run summaries."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / ".deps").exists():
    sys.path.insert(0, str(ROOT / ".deps"))

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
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
# Palette & Typography
# ---------------------------------------------------------------------------
NAVY = colors.HexColor("#0F2B46")
TEAL = colors.HexColor("#1B6B85")
SLATE = colors.HexColor("#334E68")
MUTED = colors.HexColor("#627D98")
CORAL = colors.HexColor("#C0392B")
AMBER = colors.HexColor("#C87D1A")
ICE = colors.HexColor("#F1F6FA")
ICE_DARK = colors.HexColor("#DCE8F0")
BORDER = colors.HexColor("#C4D3DF")
TEXT = colors.HexColor("#1F2933")
HIGHLIGHT = colors.HexColor("#E8F3F8")

CONTENT_W = A4[0] - 36 * mm  # 18mm margins left/right -> 174mm usable width

styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="CoverTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=19.5,
        leading=24,
        alignment=TA_LEFT,
        textColor=colors.white,
        spaceAfter=4,
    )
)
styles.add(
    ParagraphStyle(
        name="CoverSub",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.8,
        leading=13.5,
        textColor=colors.HexColor("#D9E6F2"),
        spaceAfter=0,
    )
)
styles.add(
    ParagraphStyle(
        name="H1X",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16.5,
        textColor=NAVY,
        spaceBefore=6,
        spaceAfter=5,
    )
)
styles.add(
    ParagraphStyle(
        name="H2X",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13.5,
        textColor=TEAL,
        spaceBefore=7,
        spaceAfter=3.5,
    )
)
styles.add(
    ParagraphStyle(
        name="BodyX",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.8,
        leading=12.8,
        alignment=TA_JUSTIFY,
        textColor=TEXT,
        spaceAfter=5.5,
    )
)
styles.add(
    ParagraphStyle(
        name="BulletX",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.6,
        leading=12.4,
        leftIndent=10,
        firstLineIndent=-8,
        textColor=TEXT,
        spaceAfter=3.5,
    )
)
styles.add(
    ParagraphStyle(
        name="CaptionX",
        parent=styles["BodyText"],
        fontName="Helvetica-Oblique",
        fontSize=7.8,
        leading=10.6,
        textColor=MUTED,
        spaceBefore=2,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="CellL",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.8,
        leading=10.2,
        alignment=TA_LEFT,
        textColor=TEXT,
    )
)
styles.add(
    ParagraphStyle(
        name="CellR",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.8,
        leading=10.2,
        alignment=TA_RIGHT,
        textColor=TEXT,
    )
)
styles.add(
    ParagraphStyle(
        name="CellHdrL",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=7.8,
        leading=10.2,
        alignment=TA_LEFT,
        textColor=NAVY,
    )
)
styles.add(
    ParagraphStyle(
        name="CellHdrR",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=7.8,
        leading=10.2,
        alignment=TA_RIGHT,
        textColor=NAVY,
    )
)
styles.add(
    ParagraphStyle(
        name="KpiNum",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=15,
        alignment=TA_CENTER,
        textColor=NAVY,
    )
)
styles.add(
    ParagraphStyle(
        name="KpiLbl",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.2,
        leading=9.5,
        alignment=TA_CENTER,
        textColor=SLATE,
    )
)
styles.add(
    ParagraphStyle(
        name="CalloutTitle",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=8.8,
        leading=12,
        textColor=NAVY,
        spaceAfter=2.5,
    )
)
styles.add(
    ParagraphStyle(
        name="CalloutBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.3,
        leading=11.8,
        textColor=TEXT,
        spaceAfter=2,
    )
)
styles.add(
    ParagraphStyle(
        name="MonoX",
        parent=styles["BodyText"],
        fontName="Courier",
        fontSize=7.1,
        leading=9.6,
        textColor=SLATE,
    )
)
styles.add(
    ParagraphStyle(
        name="RefX",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.8,
        leading=10.8,
        leftIndent=14,
        firstLineIndent=-14,
        textColor=TEXT,
        spaceAfter=3.5,
    )
)

story = []


def p(text, style="BodyX"):
    story.append(Paragraph(text, styles[style]))


def heading(text):
    d = Drawing(CONTENT_W, 2)
    d.add(Line(0, 1, CONTENT_W, 1, strokeColor=ICE_DARK, strokeWidth=1.0))
    story.append(KeepTogether([Paragraph(text, styles["H1X"]), d, Spacer(1, 3)]))


def sub(text):
    story.append(Paragraph(text, styles["H2X"]))


def bullets(items):
    for item in items:
        story.append(Paragraph(f"&bull;&nbsp; {item}", styles["BulletX"]))


def callout(title, items, border_color=TEAL, bg_color=ICE):
    rows = [[Paragraph(title, styles["CalloutTitle"])]]
    for item in items:
        rows.append([Paragraph(f"&bull;&nbsp; {item}", styles["CalloutBody"])])
    t = Table(rows, colWidths=[CONTENT_W])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg_color),
                ("LINEBEFORE", (0, 0), (0, -1), 3, border_color),
                ("TOPPADDING", (0, 0), (-1, 0), 6),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
                ("TOPPADDING", (0, 1), (-1, -1), 1.5),
                ("BOTTOMPADDING", (0, 0), (-1, -2), 1.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 6))


def styled_table(headers, rows, widths, right_cols=None, highlight_row=None):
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
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), ICE_DARK),
        ("LINEABOVE", (0, 0), (-1, 0), 1.0, NAVY),
        ("LINEBELOW", (0, 0), (-1, 0), 0.75, NAVY),
        ("LINEBELOW", (0, -1), (-1, -1), 1.0, NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ICE]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5.5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if highlight_row is not None:
        cmds.append(("BACKGROUND", (0, highlight_row), (-1, highlight_row), HIGHLIGHT))
    t.setStyle(TableStyle(cmds))
    story.append(t)
    story.append(Spacer(1, 4))


def fmt_p(v):
    return f"{v:.3g}" if v >= 1e-4 else f"{v:.2e}"


def metric_table(summary):
    labels = [
        ("historical", "Historical 20d"),
        ("ewma", "EWMA (&lambda; = 0.94)"),
        ("garch", "<b>GARCH(1,1) [Preselected]</b>"),
        ("ml_15", "HistGBR, 15 leaves (ML-15)"),
        ("ml_31", "HistGBR, 31 leaves (ML-31)"),
    ]
    rows = []
    for key, label in labels:
        m = summary["model_metrics"][key]
        b = "<b>" if key == "garch" else ""
        be = "</b>" if key == "garch" else ""
        rows.append(
            [
                label,
                f"{b}{m['qlike']:.6f}{be}",
                f"{b}{m['mae']:.9f}{be}",
                f"{b}{m['rmse']:.9f}{be}",
            ]
        )
    styled_table(
        ["Model", "Mean QLIKE (lower better)", "MAE (decimal sq.)", "RMSE (decimal sq.)"],
        rows,
        [58 * mm, 42 * mm, 37 * mm, 37 * mm],
        right_cols={1, 2, 3},
        highlight_row=3,
    )


def var_table(summary, level):
    labels = [
        ("historical", "Historical 20d"),
        ("ewma", "EWMA (&lambda; = 0.94)"),
        ("garch", "<b>GARCH(1,1) [Preselected]</b>"),
        ("ml_15", "ML-15"),
        ("ml_31", "ML-31"),
    ]
    rows = []
    for key, label in labels:
        v = summary["var_diagnostics"][key][str(level)]
        b = "<b>" if key == "garch" else ""
        be = "</b>" if key == "garch" else ""
        rows.append(
            [
                label,
                f"{b}{v['breaches']}{be}",
                f"{b}{v['rate'] * 100:.2f}%{be}",
                f"{b}{v['lr_uc']:.3f}{be}",
                f"{b}{fmt_p(v['p_value_asymptotic'])}{be}",
            ]
        )
    styled_table(
        ["Model", "Breaches", "Empirical Rate", "Kupiec LR", "Asymptotic p-value"],
        rows,
        [58 * mm, 24 * mm, 30 * mm, 28 * mm, 34 * mm],
        right_cols={1, 2, 3, 4},
        highlight_row=3,
    )


# ---------------------------------------------------------------------------
# Vector Figures (pure ReportLab graphics, zero external image files)
# ---------------------------------------------------------------------------
def fig_timeline():
    w, h = CONTENT_W, 64
    d = Drawing(w, h)
    # Proportions by session count: 2264 / 757 / 1241 (total 4262)
    total = 4262.0
    pad_l, pad_r = 4, 4
    bar_w = w - pad_l - pad_r
    w1 = bar_w * (2264 / total)
    w2 = bar_w * (757 / total)
    w3 = bar_w - w1 - w2
    y_bar, bh = 22, 22

    # Training block
    d.add(Rect(pad_l, y_bar, w1 - 2, bh, fillColor=NAVY, strokeColor=None, rx=2, ry=2))
    d.add(String(pad_l + w1 / 2, y_bar + 12, "Training (2010–2018)", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.white, textAnchor="middle"))
    d.add(String(pad_l + w1 / 2, y_bar + 3.5, "2,264 sessions", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#D9E6F2"), textAnchor="middle"))

    # Validation block
    x2 = pad_l + w1
    d.add(Rect(x2, y_bar, w2 - 2, bh, fillColor=TEAL, strokeColor=None, rx=2, ry=2))
    d.add(String(x2 + w2 / 2, y_bar + 12, "Validation (19–21)", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.white, textAnchor="middle"))
    d.add(String(x2 + w2 / 2, y_bar + 3.5, "757 sessions", fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#D9E6F2"), textAnchor="middle"))

    # Locked test block
    x3 = x2 + w2
    d.add(Rect(x3, y_bar, w3, bh, fillColor=AMBER, strokeColor=None, rx=2, ry=2))
    d.add(String(x3 + w3 / 2, y_bar + 12, "One Locked Final Test (2022–2026)", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.white, textAnchor="middle"))
    d.add(String(x3 + w3 / 2, y_bar + 3.5, "1,241 sessions (single evaluation)", fontName="Helvetica", fontSize=7, fillColor=colors.white, textAnchor="middle"))

    # Lock gate marker between validation and test
    d.add(Line(x3 - 1, 18, x3 - 1, 56, strokeColor=CORAL, strokeWidth=1.5, strokeDashArray=[2, 2]))
    d.add(String(x3 - 1, 58, "SHA-256 Pretest Lock Gate", fontName="Helvetica-Bold", fontSize=7.2, fillColor=CORAL, textAnchor="middle"))

    # Date ticks along bottom
    ticks = [
        (pad_l, "2010-01-04", "start"),
        (x2, "2019-01-02", "middle"),
        (x3, "2022-01-03", "middle"),
        (pad_l + bar_w, "2026-12-11", "end"),
    ]
    for tx, lbl, anc in ticks:
        d.add(String(tx, 9, lbl, fontName="Helvetica", fontSize=6.8, fillColor=SLATE, textAnchor=anc))
    return d


def fig_garch_params():
    fits = garch_audit["fits"]
    w, h = CONTENT_W, 138
    d = Drawing(w, h)
    d.add(Rect(0, 0, w, h, fillColor=colors.white, strokeColor=BORDER, strokeWidth=0.5))

    # Left subplot: Persistence (alpha + beta) and beta; Right subplot: alpha
    # Actually one clean dual-panel chart: Left = alpha (0.14–0.19), Right = beta & alpha+beta (0.76–1.00)
    def make_panel(x0, pw, title, series_list, ymin, ymax, ystep, colors_list, legend_labels):
        d.add(String(x0 + pw / 2, h - 13, title, fontName="Helvetica-Bold", fontSize=8.2, fillColor=NAVY, textAnchor="middle"))
        lp = LinePlot()
        lp.x = x0 + 30
        lp.y = 24
        lp.width = pw - 40
        lp.height = h - 54
        lp.data = series_list
        for idx, col in enumerate(colors_list):
            lp.lines[idx].strokeColor = col
            lp.lines[idx].strokeWidth = 1.6
        lp.xValueAxis.valueMin = 0
        lp.xValueAxis.valueMax = len(fits) - 1
        lp.xValueAxis.valueSteps = [0, 12, 24, 36, 48, 59]
        lp.xValueAxis.labelTextFormat = lambda v: ["2022", "2023", "2024", "2025", "2026", "End"][
            {0: 0, 12: 1, 24: 2, 36: 3, 48: 4, 59: 5}.get(int(round(v)), 0)
        ]
        lp.xValueAxis.labels.fontName = "Helvetica"
        lp.xValueAxis.labels.fontSize = 6.8
        lp.xValueAxis.strokeColor = MUTED
        lp.yValueAxis.valueMin = ymin
        lp.yValueAxis.valueMax = ymax
        lp.yValueAxis.valueStep = ystep
        lp.yValueAxis.labelTextFormat = "%.2f"
        lp.yValueAxis.labels.fontName = "Helvetica"
        lp.yValueAxis.labels.fontSize = 6.8
        lp.yValueAxis.strokeColor = MUTED
        lp.yValueAxis.visibleGrid = True
        lp.yValueAxis.gridStrokeColor = ICE_DARK
        lp.yValueAxis.gridStrokeWidth = 0.5
        d.add(lp)
        # Compact inline legend at top-right of panel
        lx = x0 + 34
        for idx, (col, lbl) in enumerate(zip(colors_list, legend_labels)):
            d.add(Line(lx, h - 24, lx + 12, h - 24, strokeColor=col, strokeWidth=1.8))
            d.add(String(lx + 15, h - 26.5, lbl, fontName="Helvetica", fontSize=6.8, fillColor=SLATE))
            lx += 62

    alpha_pts = [(i, f["alpha"]) for i, f in enumerate(fits)]
    beta_pts = [(i, f["beta"]) for i, f in enumerate(fits)]
    pers_pts = [(i, f["alpha"] + f["beta"]) for i, f in enumerate(fits)]

    half = w / 2
    make_panel(4, half - 8, "Shock Reaction (alpha) across 60 Monthly Refits", [alpha_pts], 0.14, 0.19, 0.01, [TEAL], ["alpha"])
    make_panel(half + 4, half - 8, "Persistence (beta and alpha + beta)", [beta_pts, pers_pts], 0.75, 1.00, 0.05, [NAVY, CORAL], ["beta", "alpha + beta"])
    return d


def fig_test_stat_comparison():
    """Compare QLIKE and RMSE across the three non-degenerate statistical baselines in the locked test."""
    w, h = CONTENT_W, 132
    d = Drawing(w, h)
    d.add(Rect(0, 0, w, h, fillColor=colors.white, strokeColor=BORDER, strokeWidth=0.5))

    models = ["Historical", "EWMA", "GARCH(1,1)"]
    keys = ["historical", "ewma", "garch"]
    qlikes = [test["model_metrics"][k]["qlike"] for k in keys]
    # Show QLIKE improvement relative to Historical (positive = better, i.e., lower QLIKE)
    qlike_gain = [qlikes[0] - q for q in qlikes]
    rmses_e4 = [test["model_metrics"][k]["rmse"] * 1e4 for k in keys]

    half = w / 2

    # Panel A: QLIKE Improvement vs Historical baseline (lower QLIKE is better)
    d.add(String(half / 2, h - 13, "Test QLIKE Reduction vs. Historical (higher = better)", fontName="Helvetica-Bold", fontSize=7.8, fillColor=NAVY, textAnchor="middle"))
    bc1 = VerticalBarChart()
    bc1.x = 34
    bc1.y = 24
    bc1.width = half - 48
    bc1.height = h - 50
    bc1.data = [qlike_gain]
    bc1.categoryAxis.categoryNames = models
    bc1.categoryAxis.labels.fontName = "Helvetica"
    bc1.categoryAxis.labels.fontSize = 7
    bc1.valueAxis.valueMin = 0.0
    bc1.valueAxis.valueMax = 0.10
    bc1.valueAxis.valueStep = 0.02
    bc1.valueAxis.labelTextFormat = "%.2f"
    bc1.valueAxis.labels.fontName = "Helvetica"
    bc1.valueAxis.labels.fontSize = 6.8
    bc1.valueAxis.visibleGrid = True
    bc1.valueAxis.gridStrokeColor = ICE_DARK
    bc1.bars[0].fillColor = TEAL
    bc1.bars[(0, 2)].fillColor = NAVY
    bc1.bars[0].strokeColor = None
    bc1.barLabels.nudge = 5
    bc1.barLabelFormat = "%.4f"
    bc1.barLabels.fontName = "Helvetica-Bold"
    bc1.barLabels.fontSize = 6.6
    bc1.barLabels.fillColor = SLATE
    d.add(bc1)

    # Panel B: Test RMSE (x 10^-4) across all 5 models to show small absolute differences
    d.add(String(half + half / 2, h - 13, "Test RMSE across All Five Models (x 10^-4, lower = better)", fontName="Helvetica-Bold", fontSize=7.8, fillColor=NAVY, textAnchor="middle"))
    all_keys = ["historical", "ewma", "garch", "ml_15", "ml_31"]
    all_names = ["Hist", "EWMA", "GARCH", "ML-15", "ML-31"]
    all_rmse = [test["model_metrics"][k]["rmse"] * 1e4 for k in all_keys]
    bc2 = VerticalBarChart()
    bc2.x = half + 32
    bc2.y = 24
    bc2.width = half - 44
    bc2.height = h - 50
    bc2.data = [all_rmse]
    bc2.categoryAxis.categoryNames = all_names
    bc2.categoryAxis.labels.fontName = "Helvetica"
    bc2.categoryAxis.labels.fontSize = 6.8
    bc2.valueAxis.valueMin = 3.4
    bc2.valueAxis.valueMax = 4.1
    bc2.valueAxis.valueStep = 0.1
    bc2.valueAxis.labelTextFormat = "%.1f"
    bc2.valueAxis.labels.fontName = "Helvetica"
    bc2.valueAxis.labels.fontSize = 6.8
    bc2.valueAxis.visibleGrid = True
    bc2.valueAxis.gridStrokeColor = ICE_DARK
    bc2.bars[0].fillColor = colors.HexColor("#7B9BB3")
    bc2.bars[(0, 2)].fillColor = NAVY
    bc2.bars[(0, 3)].fillColor = AMBER
    bc2.bars[(0, 4)].fillColor = AMBER
    bc2.bars[0].strokeColor = None
    bc2.barLabels.nudge = 4
    bc2.barLabelFormat = "%.2f"
    bc2.barLabels.fontName = "Helvetica"
    bc2.barLabels.fontSize = 6.4
    bc2.barLabels.fillColor = SLATE
    d.add(bc2)
    return d


def fig_var_rates():
    """Observed vs nominal 95% and 99% VaR exceedance rates in the locked test."""
    w, h = CONTENT_W, 114
    d = Drawing(w, h)
    d.add(Rect(0, 0, w, h, fillColor=colors.white, strokeColor=BORDER, strokeWidth=0.5))

    keys = ["historical", "ewma", "garch", "ml_15", "ml_31"]
    names = ["Hist", "EWMA", "GARCH", "ML-15", "ML-31"]
    r95 = [test["var_diagnostics"][k]["0.95"]["rate"] * 100 for k in keys]
    r99 = [test["var_diagnostics"][k]["0.99"]["rate"] * 100 for k in keys]
    half = w / 2

    def add_var_panel(x0, pw, title, vals, nominal, ymax, ystep):
        d.add(String(x0 + pw / 2, h - 12, title, fontName="Helvetica-Bold", fontSize=7.8, fillColor=NAVY, textAnchor="middle"))
        bc = VerticalBarChart()
        bc.x = x0 + 30
        bc.y = 18
        bc.width = pw - 42
        bc.height = h - 42
        bc.data = [vals]
        bc.categoryAxis.categoryNames = names
        bc.categoryAxis.labels.fontName = "Helvetica"
        bc.categoryAxis.labels.fontSize = 6.6
        bc.valueAxis.valueMin = 0.0
        bc.valueAxis.valueMax = ymax
        bc.valueAxis.valueStep = ystep
        bc.valueAxis.labelTextFormat = "%.1f%%"
        bc.valueAxis.labels.fontName = "Helvetica"
        bc.valueAxis.labels.fontSize = 6.4
        bc.valueAxis.visibleGrid = True
        bc.valueAxis.gridStrokeColor = ICE_DARK
        bc.bars[0].fillColor = TEAL
        bc.bars[(0, 2)].fillColor = NAVY
        bc.bars[(0, 3)].fillColor = AMBER
        bc.bars[(0, 4)].fillColor = AMBER
        bc.bars[0].strokeColor = None
        bc.barLabels.nudge = 3.5
        bc.barLabelFormat = "%.2f%%"
        bc.barLabels.fontName = "Helvetica"
        bc.barLabels.fontSize = 6.1
        bc.barLabels.fillColor = SLATE
        d.add(bc)

        # Dashed nominal reference line
        ref_y = bc.y + (nominal / ymax) * bc.height
        d.add(Line(bc.x, ref_y, bc.x + bc.width, ref_y, strokeColor=CORAL, strokeWidth=1.2, strokeDashArray=[3, 2]))

    add_var_panel(4, half - 8, "95% VaR Breach Rate (dashed red = 5.0% nominal)", r95, 5.0, 9.0, 1.5)
    add_var_panel(half + 4, half - 8, "99% VaR Breach Rate (dashed red = 1.0% nominal)", r99, 1.0, 3.6, 0.6)
    return d


def fig_annual_99():
    """Grouped bar chart of annual 99% VaR breaches (2022–2026) across models."""
    w, h = CONTENT_W, 118
    d = Drawing(w, h)
    d.add(Rect(0, 0, w, h, fillColor=colors.white, strokeColor=BORDER, strokeWidth=0.5))
    d.add(String(w / 2, h - 13, "Annual 99% VaR Breaches by Calendar Year (2022–2026; nominal ~2.5/year)", fontName="Helvetica-Bold", fontSize=8.0, fillColor=NAVY, textAnchor="middle"))

    years = ["2022", "2023", "2024", "2025", "2026"]
    series_keys = [("historical", "Historical", colors.HexColor("#8FA8BC")), ("ewma", "EWMA", TEAL), ("garch", "GARCH(1,1)", NAVY), ("ml_15", "ML-15", AMBER)]
    data = [[annual["annual_breaches"]["0.99"][k][yr] for yr in years] for k, _, _ in series_keys]

    bc = VerticalBarChart()
    bc.x = 34
    bc.y = 22
    bc.width = w - 50
    bc.height = h - 50
    bc.data = data
    bc.groupSpacing = 12
    bc.barSpacing = 1.5
    bc.categoryAxis.categoryNames = years
    bc.categoryAxis.labels.fontName = "Helvetica"
    bc.categoryAxis.labels.fontSize = 7.2
    bc.valueAxis.valueMin = 0
    bc.valueAxis.valueMax = 16
    bc.valueAxis.valueStep = 4
    bc.valueAxis.labels.fontName = "Helvetica"
    bc.valueAxis.labels.fontSize = 6.8
    bc.valueAxis.visibleGrid = True
    bc.valueAxis.gridStrokeColor = ICE_DARK
    for i, (_, _, col) in enumerate(series_keys):
        bc.bars[i].fillColor = col
        bc.bars[i].strokeColor = None
    d.add(bc)

    # Nominal ~2.48/yr dashed line
    nom_y = bc.y + (2.48 / 16.0) * bc.height
    d.add(Line(bc.x, nom_y, bc.x + bc.width, nom_y, strokeColor=CORAL, strokeWidth=1.1, strokeDashArray=[3, 2]))

    # Legend centered under title (including nominal dashed reference)
    lx = 62
    for _, lbl, col in series_keys:
        d.add(Rect(lx, h - 25, 8, 6, fillColor=col, strokeColor=None))
        d.add(String(lx + 11, h - 24.5, lbl, fontName="Helvetica", fontSize=6.8, fillColor=SLATE))
        lx += 68
    d.add(Line(lx, h - 22, lx + 12, h - 22, strokeColor=CORAL, strokeWidth=1.2, strokeDashArray=[3, 2]))
    d.add(String(lx + 15, h - 24.5, "Nominal (~2.5/yr)", fontName="Helvetica-Bold", fontSize=6.8, fillColor=CORAL))
    return d


# ===========================================================================
# PAGE 1: Cover Banner, Abstract, Executive KPIs, Research Question, Timeline
# ===========================================================================
banner = Table(
    [
        [
            Paragraph(
                "Forecasting SPY Volatility and Value-at-Risk:<br/>"
                "A Locked Walk-Forward Comparison of GARCH and Machine Learning",
                styles["CoverTitle"],
            )
        ],
        [
            Paragraph(
                "NUS Master of Financial Engineering Application Portfolio &nbsp;|&nbsp; Independent Research Report &nbsp;|&nbsp; 14 December 2026",
                styles["CoverSub"],
            )
        ],
    ],
    colWidths=[CONTENT_W],
)
banner.setStyle(
    TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, -1), NAVY),
            ("TOPPADDING", (0, 0), (-1, 0), 14),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 4),
            ("TOPPADDING", (0, 1), (-1, 1), 2),
            ("BOTTOMPADDING", (0, 1), (-1, 1), 12),
            ("LEFTPADDING", (0, 0), (-1, -1), 13),
            ("RIGHTPADDING", (0, 0), (-1, -1), 13),
        ]
    )
)
story.append(banner)
story.append(Spacer(1, 9))

# KPI Strip
g_test = test["model_metrics"]["garch"]
g_var95 = test["var_diagnostics"]["garch"]["0.95"]
g_var99 = test["var_diagnostics"]["garch"]["0.99"]
kpi_data = [
    [
        Paragraph("4,262", styles["KpiNum"]),
        Paragraph(f"{g_test['qlike']:.6f}", styles["KpiNum"]),
        Paragraph(f"{g_var95['breaches']} / 62.1", styles["KpiNum"]),
        Paragraph(f"{g_var99['breaches']} / 12.4", styles["KpiNum"]),
    ],
    [
        Paragraph("NYSE Sessions<br/>(2010–2026)", styles["KpiLbl"]),
        Paragraph("GARCH Test QLIKE<br/>(Lowest of 5 Models)", styles["KpiLbl"]),
        Paragraph("GARCH 95% VaR Breaches<br/>(Observed / Nominal)", styles["KpiLbl"]),
        Paragraph("GARCH 99% VaR Breaches<br/>(Observed / Nominal)", styles["KpiLbl"]),
    ],
]
kpi_t = Table(kpi_data, colWidths=[CONTENT_W / 4] * 4)
kpi_t.setStyle(
    TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, -1), ICE),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("LINEBEFORE", (1, 0), (3, -1), 0.5, BORDER),
            ("TOPPADDING", (0, 0), (-1, 0), 7),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
            ("TOPPADDING", (0, 1), (-1, 1), 1),
            ("BOTTOMPADDING", (0, 1), (-1, 1), 6),
        ]
    )
)
story.append(kpi_t)
story.append(Spacer(1, 8))

sub("Abstract")
p(
    "This study evaluates next-session conditional variance forecasting and one-day downside Value-at-Risk (VaR) for "
    "the SPDR S&amp;P 500 ETF Trust (SPY) under a strictly chronological, hash-locked walk-forward protocol. Using only "
    "information observable after each market close, five predeclared models—a 20-day historical variance baseline, "
    "RiskMetrics-style EWMA (&lambda; = 0.94), Gaussian zero-mean GARCH(1,1), and two histogram gradient-boosting "
    "specifications (15 and 31 leaves)—are trained from 2010 through 2018, selected exclusively on 2019–2021 validation "
    "QLIKE, and evaluated once on an untouched 2022–2026 final test (1,241 sessions). Validation mean QLIKE selected "
    "GARCH(1,1) (-8.310525), which retained the lowest mean QLIKE in the locked test (-8.232271). However, absolute "
    "error gaps versus EWMA and historical variance were small (MAE difference 2.01 &times; 10<sup>&minus;7</sup> vs. EWMA), "
    "no formal loss-difference significance test was run, and every Gaussian VaR model suffered excess tail breaches "
    "(GARCH recorded 81 breaches at 95% and 24 at 99%, versus nominal expectations of 62.05 and 12.41). Meanwhile, the "
    "unconstrained tree-based baselines occasionally predicted variance at the predeclared 10<sup>&minus;10</sup> floor, "
    "incurring severe QLIKE penalties. Accordingly, this report demonstrates disciplined out-of-sample governance and "
    "transparent tail-risk diagnosis rather than universal GARCH superiority or reliable Gaussian risk control."
)

sub("Research Question & Chronological Protocol")
p(
    "<b>Core question:</b> Using information strictly available at the close of trading session <i>t</i>, how accurately "
    "do classical parametric volatility models and a tabular machine-learning baseline forecast next-session SPY "
    "conditional variance <i>h</i><sub>t+1|t</sub> and one-day Gaussian downside risk?"
)
story.append(Spacer(1, 2))
story.append(fig_timeline())
p(
    "Figure 1. Chronological sample partition across 4,262 NYSE sessions. Model selection was frozen at the SHA-256 "
    "pretest lock gate before any 2022–2026 forecast or loss was computed.",
    "CaptionX",
)

callout(
    "Interpretation Guardrails (Non-Negotiable Scope Boundaries)",
    [
        "<b>Noisy target proxy:</b> True conditional variance is latent; the squared next-session return <i>y</i><sub>t+1</sub> = <i>r</i><sub>t+1</sub><sup>2</sup> is an unbiased but highly noisy evaluation proxy (Patton, 2011). No intraday realized volatility is claimed.",
        "<b>Consistent daily variance units:</b> Returns <i>r</i><sub>t</sub> are decimal log returns; forecasts <i>h</i><sub>t+1|t</sub> are daily decimal-return squared. Daily standard deviation is &radic;<i>h</i>; annualized volatility under a 252-day convention is &radic;(252<i>h</i>).",
        "<b>Zero post-test optimization:</b> All first-run outputs remain preserved locally as read-only SHA-256 verified files. Neither model parameters, the 10<sup>&minus;10</sup> variance floor, nor the scoring rules were altered after observing test outcomes.",
    ],
    border_color=NAVY,
)
story.append(PageBreak())

# ===========================================================================
# PAGE 2: Section 1 (Data & Quality) & Section 2 (Models & Selection)
# ===========================================================================
heading("1. Data, Return Convention and Quality Audit")
p(
    "Daily SPY market data were retrieved from the Yahoo Finance chart endpoint on 14 December 2026 at 06:00:27 UTC, "
    "spanning 4,262 verified NYSE sessions from 4 January 2010 through 11 December 2026 (immutable raw SHA-256: "
    "<font name='Courier' size='7.3'>a686328db504...c4806</font>; full hash in Appendix Table 9). Adjusted close "
    "prices <i>A</i><sub>t</sub> incorporate provider split and cash-dividend adjustments [1]. Daily log returns are "
    "defined uniformly across all models and VaR backtests as <i>r</i><sub>t</sub> = ln(<i>A</i><sub>t</sub> / <i>A</i><sub>t&minus;1</sub>). "
    "This represents a total-return-style adjusted series rather than an unadjusted executable closing-price series."
)
styled_table(
    ["Sample Role", "Calendar Rule", "Actual Target Sessions", "Session Count", "Missing NYSE Days"],
    [
        ["Training", "2010–2018", "2010-01-04 to 2018-12-31", "2,264", "0"],
        ["Validation & Selection", "2019–2021", "2019-01-02 to 2021-12-31", "757", "0"],
        ["Locked Final Test", "2022–2026", "2022-01-03 to 2026-12-11", "1,241", "0"],
    ],
    [40 * mm, 26 * mm, 50 * mm, 28 * mm, 30 * mm],
    right_cols={3, 4},
)
p("Table 1. Chronological partition by realized target date. Target dates (not forecast origins) govern split membership.", "CaptionX")

p(
    "<b>Automated QA and Corporate-Action Reconciliation:</b> Against the official NYSE exchange calendar, the snapshot "
    "exhibits zero missing or unexpected sessions, strictly ascending unique timestamps, and zero nonpositive or nonfinite "
    "prices. All 67 dividend events in 2010–2026 passed an explicit adjustment-factor audit at a tolerance of 10<sup>&minus;5</sup>: "
    "the maximum deviation between observed adjacent adjustment-factor ratios and 1 &minus; <i>D</i><sub>t</sub> / <i>C</i><sub>t&minus;1</sub> "
    "was 5.53 &times; 10<sup>&minus;7</sup>, with zero non-dividend factor jumps above tolerance. Two extreme returns exceeded "
    "the prespecified 10% review flag (12 March 2020: &minus;10.06%; 16 March 2020: &minus;11.59%); both matched raw price "
    "moves on non-dividend dates and were retained without winsorization. Because historical vendor adjustment factors "
    "are retroactively updated after subsequent distributions, this single snapshot is internally reconciled but does "
    "not constitute a strict point-in-time historical archive."
)

heading("2. Forecasting Models and Prespecified Selection Rule")
p(
    "All five predeclared models produce positive next-session conditional variance forecasts <i>h</i><sub>t+1|t</sub> "
    "on identical target dates using strictly causal inputs observable at close <i>t</i>:"
)
bullets(
    [
        "<b>Historical 20-Session Variance:</b> Equal-weighted mean of the trailing 20 squared daily log returns, "
        "<i>h</i><sub>t+1|t</sub> = (1/20) &Sigma;<sub>i=0..19</sub> <i>r</i><sub>t&minus;i</sub><sup>2</sup>, updated daily.",
        "<b>EWMA (RiskMetrics &lambda; = 0.94):</b> Exponentially weighted recursion <i>h</i><sub>t+1|t</sub> = 0.94<i>h</i><sub>t|t&minus;1</sub> + 0.06<i>r</i><sub>t</sub><sup>2</sup> [6], initialized from the first 20 squared returns and updated daily.",
        "<b>GARCH(1,1) (Zero Mean, Gaussian Innovations):</b> Conditional variance recursion <i>h</i><sub>t+1|t</sub> = &omega; + &alpha;<i>r</i><sub>t</sub><sup>2</sup> + &beta;<i>h</i><sub>t|t&minus;1</sub> [4]. Estimated by maximum likelihood on an expanding window of percentage returns (100<i>r</i><sub>t</sub>) for numerical stability, refitted on the first target session of each calendar month, and filtered daily between refits before rescaling back by 10<sup>&minus;4</sup>.",
        "<b>HistGradientBoostingRegressor (ML-15 and ML-31):</b> Histogram-based gradient boosted trees predicting scaled next-session squared return (10<sup>4</sup><i>r</i><sub>t+1</sub><sup>2</sup>) using 15 causal features: <i>r</i>, |<i>r</i>|, and <i>r</i><sup>2</sup> at lags 0, 1, and 2, plus trailing 5-, 20-, and 60-session means of <i>r</i><sup>2</sup> and |<i>r</i>|. Fixed hyperparameters: <font name='Courier' size='7.4'>max_iter=150, learning_rate=0.05, l2_regularization=0.1, min_samples_leaf=20, random_state=42</font>, with prespecified leaf capacities of 15 and 31. Refitted monthly on expanding windows using only labels already realized by origin <i>t</i>; raw predictions are clipped at a fixed variance floor of 10<sup>&minus;10</sup>.",
    ]
)

sub("Primary Loss Function and Pretest Selection Protocol")
p(
    "Following Patton (2011) [2], model selection is governed solely by mean Quasi-Likelihood (QLIKE) loss, which is "
    "robust to noisy volatility proxies such as squared daily returns: "
    "QLIKE(<i>h</i>, <i>y</i>) = ln(max(<i>h</i>, 10<sup>&minus;10</sup>)) + <i>y</i> / max(<i>h</i>, 10<sup>&minus;10</sup>), "
    "where <i>y</i> = <i>r</i><sub>t+1</sub><sup>2</sup>. Because daily variances are on the order of 10<sup>&minus;4</sup>, "
    "ln(<i>h</i>) is negative and mean QLIKE is typically negative for well-calibrated models; lower values indicate better "
    "fit. Mean Absolute Error (MAE) and Root Mean Squared Error (RMSE) of <i>h</i> &minus; <i>y</i> are reported as secondary "
    "diagnostics. The rule predeclared before validation selects the candidate with the lowest 2019–2021 validation "
    "mean QLIKE (with a simplicity tie-breaker for gaps &le; 10<sup>&minus;6</sup>); VaR diagnostics do not override "
    "variance selection. Both ML variants remain reported in the locked test because both were fixed in the predeclared comparator suite."
)
story.append(PageBreak())

# ===========================================================================
# PAGE 3: Section 3 (Walk-Forward Governance, Timing Audit, GARCH Stability)
# ===========================================================================
heading("3. Walk-Forward Governance, Timing Audit and Parameter Stability")
p(
    "A central vulnerability in empirical asset-pricing and volatility studies is inadvertent look-ahead bias or "
    "iterative post-test tuning. To enforce strict scientific discipline, this study separated validation and final "
    "testing into physically distinct stages locked by cryptographic hashes:"
)
bullets(
    [
        "<b>Physical truncation during validation:</b> The validation script truncates the source series at 31 December 2021 prior to feature generation and model fitting. All 757 validation forecasts were completed, audited, and hashed before <font name='Courier' size='7.4'>configs/final_test_lock_v1.json</font> was created.",
        "<b>Exact one-step alignment:</b> Every prediction row is indexed by its realized target session <i>t</i>+1, with forecast origin verified to equal the immediately preceding NYSE session <i>t</i> in the raw response (0 mismatches across all 1,241 test rows; 0 missing values; 0 duplicate dates).",
        "<b>Independent metric recalculation:</b> An independently authored post-test verification script (<font name='Courier' size='7.4'>scripts/verify_locked_results.py</font>) verified all SHA-256 hashes against the pretest lock and execution record, then recomputed QLIKE, MAE, RMSE, 95%/99% VaR breaches, and Kupiec statistics from the archived daily prediction tables. Every metric matched saved summaries within 10<sup>&minus;9</sup>.",
        "<b>Independent 60-month GARCH timing reconstruction:</b> A second read-only audit (<font name='Courier' size='7.4'>scripts/audit_garch_timing.py</font>) independently refitted GARCH(1,1) at all 60 monthly origins (January 2022–December 2026) using strictly causal expanding returns and reconstructed all 1,241 daily forecasts. The maximum absolute variance discrepancy against the archived first-run GARCH column was <b>1.08 &times; 10<sup>&minus;19</sup></b> (floating-point machine epsilon).",
    ]
)

sub("Monthly Expanding-Window GARCH(1,1) Parameter Dynamics (2022–2026)")
fits = garch_audit["fits"]
alphas = [f["alpha"] for f in fits]
betas = [f["beta"] for f in fits]
pers = [f["alpha"] + f["beta"] for f in fits]
p(
    f"Figure 2 plots the parameter trajectories across all {len(fits)} expanding-window GARCH(1,1) refits in the locked "
    f"test (training sample expanding from {fits[0]['training_rows']:,} to {fits[-1]['training_rows']:,} daily returns). "
    f"Parameters evolved smoothly without regime-break instability: shock reaction &alpha; ranged from {min(alphas):.4f} "
    f"to {max(alphas):.4f}, variance persistence &beta; ranged from {min(betas):.4f} to {max(betas):.4f}, and total "
    f"persistence &alpha; + &beta; remained tightly bounded in [{min(pers):.4f}, {max(pers):.4f}] (&lt; 1 throughout, "
    "preserving covariance stationarity). The intercept &omega; stayed between 3.43 &times; 10<sup>&minus;6</sup> and "
    "4.10 &times; 10<sup>&minus;6</sup> in daily variance units."
)
story.append(Spacer(1, 2))
story.append(fig_garch_params())
p(
    "Figure 2. Monthly expanding-window GARCH(1,1) parameter estimates from the independent 60-month timing audit "
    "(2022-01 through 2026-12). All 60 refits terminated with convergence flag 0 and 0 captured warnings.",
    "CaptionX",
)

callout(
    "Audit Transparency Note: Convergence Warning Logging",
    [
        "In the original locked test run, the runner enforced strict failure on any nonzero <font name='Courier' size='7.4'>arch</font> convergence flag or fit exception (all 60 flags were 0), but passed <font name='Courier' size='7.4'>show_warning=False</font>, meaning textual optimizer warnings were not independently captured during the first execution.",
        "The independent 60-month reconstruction ran with warnings enabled and captured <b>0 textual warnings</b>. While this supports numerical stability, it does not retroactively create a warning transcript from the original run—an explicit logging limitation retained in the execution record.",
    ],
    border_color=AMBER,
    bg_color=colors.HexColor("#FDF8F0"),
)
story.append(PageBreak())

# ===========================================================================
# PAGE 4: Section 4 (Validation Period Results: 2019–2021)
# ===========================================================================
heading("4. Validation Period Results and Model Selection (2019–2021)")
p(
    "Tables 2 through 4 summarize performance over the 757-session validation window (2 January 2019 through 31 December "
    "2021), which spanned both low-volatility 2019 markets and the March 2020 COVID-19 volatility shock. Validation "
    "results are reported strictly separately from the locked final test and are never pooled with test observations."
)
metric_table(validation)
p(
    "Table 2. Validation variance-forecast losses (n = 757). GARCH(1,1) achieved the lowest mean QLIKE (-8.310525), "
    "MAE (0.000183285), and RMSE (0.000671473), and was locked as the preselected model prior to test access.",
    "CaptionX",
)

p(
    "Within the validation sample, GARCH(1,1) outperformed EWMA by 0.118851 QLIKE points and Historical 20d by 0.165265 "
    "QLIKE points, reflecting faster responsiveness during the sharp March 2020 volatility spike and subsequent mean "
    "reversion. By contrast, both gradient-boosting models suffered extreme QLIKE degradation (34,265.99 for ML-15; "
    "41,005.43 for ML-31) despite competitive MAE values (0.000187 and 0.000188). The mechanism was already visible "
    "before test execution: 15 raw ML-15 predictions and 21 raw ML-31 predictions fell to or below the fixed "
    "10<sup>&minus;10</sup> floor. Because ML-15 had lower validation QLIKE than ML-31, it was recorded as the better "
    "predefined ML comparator, while GARCH(1,1) was locked as the overall selected model."
)

sub("Validation One-Day Gaussian VaR Diagnostics")
p(
    "Under the common zero-mean Gaussian rule <i>q</i><sub>c,t+1</sub> = &radic;<i>h</i><sub>t+1|t</sub> &Phi;<sup>&minus;1</sup>(1 &minus; <i>c</i>), "
    "nominal expected breaches over 757 sessions are 37.85 at 95% confidence and 7.57 at 99% confidence. Even during "
    "validation, a sharp divergence between 95% and 99% tail calibration emerged:"
)
var_table(validation, 0.95)
p("Table 3. Validation 95% one-day Gaussian VaR unconditional-coverage diagnostics (nominal = 37.85 breaches / 5.00%).", "CaptionX")

var_table(validation, 0.99)
p("Table 4. Validation 99% one-day Gaussian VaR diagnostics (nominal = 7.57 breaches / 1.00%). Every model substantially exceeded 1%.", "CaptionX")

p(
    "At 95% VaR, Historical (5.55%), EWMA (5.15%), GARCH (5.28%), and ML-15 (5.68%) stayed near the 5% nominal rate "
    "(Kupiec <i>p</i> &gt; 0.40), whereas ML-31 breached 7.79% of days (<i>p</i> = 0.00107). At 99% VaR, however, "
    "<b>every single model</b> recorded roughly three to five times the nominal 1% breach rate (2.91%–5.15%, all "
    "Kupiec <i>p</i> &lt; 2 &times; 10<sup>&minus;5</sup>). This provided an early diagnostic signal that Gaussian "
    "standardized innovations underestimate SPY left-tail risk—a pattern that persisted into the locked test."
)
story.append(PageBreak())

# ===========================================================================
# PAGE 5: Section 5 (Locked Final-Test Variance Results: 2022–2026)
# ===========================================================================
heading("5. Locked Final-Test Variance Results (2022–2026)")
p(
    "The unchanged specification was executed once on 14 December 2026 over the 1,241-session locked test window "
    "(3 January 2022 through 11 December 2026). All five predeclared models were evaluated on identical target dates "
    "with zero missing forecasts. Table 5 reports the complete locked variance-forecast loss metrics."
)
metric_table(test)
p(
    "Table 5. Locked final-test variance-forecast losses (n = 1,241). Preselected GARCH(1,1) retained the lowest mean "
    "QLIKE (-8.232271), MAE (0.000134329), and RMSE (0.000369965) among the prespecified candidates.",
    "CaptionX",
)

story.append(Spacer(1, 2))
story.append(fig_test_stat_comparison())
p(
    "Figure 3. Left: Locked test QLIKE reduction relative to the Historical 20d baseline (ML-15/ML-31 omitted due to "
    "extreme floor-driven penalties &gt; 12,000). Right: Locked test RMSE across all five candidates, illustrating "
    "narrow absolute-error separations in daily variance units.",
    "CaptionX",
)

sub("Economic Magnitude and Statistical Restraint")
g = test["model_metrics"]["garch"]
e = test["model_metrics"]["ewma"]
hist = test["model_metrics"]["historical"]
p(
    f"Preselected GARCH(1,1) achieved a lower mean QLIKE than EWMA by <b>{e['qlike'] - g['qlike']:.6f}</b> and lower "
    f"than Historical 20d by <b>{hist['qlike'] - g['qlike']:.6f}</b>. On absolute-error metrics, however, the "
    f"separations between GARCH(1,1) and the simple variance baselines were very small: GARCH's MAE was lower than "
    f"EWMA's by only <b>{e['mae'] - g['mae']:.9f}</b> ({(e['mae'] - g['mae']) / e['mae'] * 100:.2f}%) and lower than "
    f"Historical 20d by <b>{hist['mae'] - g['mae']:.9f}</b> ({(hist['mae'] - g['mae']) / hist['mae'] * 100:.2f}%). "
    f"Similarly, RMSE differed by <b>{e['rmse'] - g['rmse']:.9f}</b> against EWMA and <b>{hist['rmse'] - g['rmse']:.9f}</b> "
    f"against Historical 20d."
)
p(
    "<b>Why no significance claim is made:</b> Daily volatility forecast losses exhibit strong serial dependence across "
    "volatility clusters, and the single squared return proxy <i>r</i><sub>t+1</sub><sup>2</sup> has high variance "
    "relative to latent conditional variance. Because no Diebold–Mariano or Model Confidence Set test was predeclared "
    "before test access, no formal significance test was added post hoc. Consequently, while GARCH(1,1) preserved its "
    "validation ranking in the locked test, the small observed MAE/RMSE margins over EWMA and Historical 20d cannot be "
    "claimed as statistically significant or universally dominant."
)

sub("Machine-Learning QLIKE Instability Under Unconstrained Regression")
p(
    "Consistent with validation, both ML-15 (mean QLIKE 12,884.43) and ML-31 (mean QLIKE 16,902.98) suffered catastrophic "
    "QLIKE losses despite test MAE values (0.000142 and 0.000143) that stayed within 6% of GARCH(1,1). Because "
    "HistGradientBoostingRegressor minimizes squared error on raw scaled variance without a positivity-preserving link "
    "function (such as log-variance), out-of-sample tree leaves occasionally output near-zero or nonpositive variance "
    "estimates that clip at 10<sup>&minus;10</sup>. Under QLIKE, dividing a moderate realized squared return by "
    "10<sup>&minus;10</sup> generates a single-day penalty on the order of 10<sup>6</sup>–10<sup>7</sup>. Section 7 "
    "decomposes this failure mode to exact dates."
)
story.append(PageBreak())

# ===========================================================================
# PAGE 6: Section 6 (VaR Coverage & Calendar-Year Diagnostics)
# ===========================================================================
heading("6. Value-at-Risk Backtesting and Calendar-Year Diagnostics")
p(
    "To evaluate downside risk calibration, each model's variance forecast <i>h</i><sub>t+1|t</sub> is mapped to a "
    "one-day lower return quantile <i>q</i><sub>c,t+1</sub> = &radic;<i>h</i><sub>t+1|t</sub> &Phi;<sup>&minus;1</sup>(1 &minus; <i>c</i>) "
    "under zero conditional mean and standard-normal shocks. A VaR violation occurs whenever <i>r</i><sub>t+1</sub> &lt; <i>q</i><sub>c,t+1</sub>. "
    "Kupiec's likelihood-ratio test (LR<sub>uc</sub>) evaluates unconditional coverage against the nominal exceedance "
    "probability 1 &minus; <i>c</i> using an asymptotic &chi;<sup>2</sup>(1) reference [3]. Over 1,241 locked test "
    "sessions, nominal expectations are <b>62.05 breaches</b> at 95% and <b>12.41 breaches</b> at 99%."
)

var_table(test, 0.95)
p("Table 6. Locked test 95% one-day Gaussian VaR diagnostics (nominal = 62.05 breaches / 5.00%). All models breached excessively.", "CaptionX")

var_table(test, 0.99)
p("Table 7. Locked test 99% one-day Gaussian VaR diagnostics (nominal = 12.41 breaches / 1.00%). Observed counts were roughly 2x–3x nominal.", "CaptionX")

story.append(Spacer(1, 2))
story.append(fig_var_rates())
p(
    "Figure 4. Observed locked-test Gaussian VaR exceedance rates versus nominal targets (dashed red lines). Every "
    "model exceeded both the 5.0% and 1.0% nominal rates, with undercoverage most severe in the 99% left tail.",
    "CaptionX",
)

sub("Calendar-Year Distribution of VaR Violations (2022–2026)")
cal_rows = []
for year in range(2022, 2027):
    cal_rows.append(
        [str(year)]
        + [str(annual["annual_breaches"]["0.95"][name][str(year)]) for name in ("historical", "ewma", "garch", "ml_15", "ml_31")]
        + [str(annual["annual_breaches"]["0.99"][name][str(year)]) for name in ("historical", "ewma", "garch", "ml_15", "ml_31")]
    )
styled_table(
    ["Year", "95% Hist", "95% EWMA", "95% GARCH", "95% ML15", "95% ML31", "99% Hist", "99% EWMA", "99% GARCH", "99% ML15", "99% ML31"],
    cal_rows,
    [14 * mm] + [16 * mm] * 10,
    right_cols={1, 2, 3, 4, 5, 6, 7, 8, 9, 10},
)
p("Table 8. Locked test 95% (left five columns, nominal ~12.4/yr) and 99% (right five columns, nominal ~2.5/yr) VaR breaches by calendar year.", "CaptionX")

story.append(PageBreak())

# ===========================================================================
# PAGE 7: Section 7 (Failure-Mode Diagnosis, Tail Risk & Future Work)
# ===========================================================================
heading("7. Failure-Mode Diagnosis, Tail-Risk Interpretation and Extensions")

story.append(fig_annual_99())
p(
    "Figure 5. Calendar-year 99% VaR breach profiles across regimes (2022–2026). ML-15 spiked to 15 breaches in 2022; "
    "even preselected GARCH(1,1) recorded 5–7 tail breaches in four of the five test years.",
    "CaptionX",
)

sub("7.1 Exact Decomposition of the ML Variance-Floor Penalty")
ml15 = audit["model_diagnostics"]["ml_15"]
ml31 = audit["model_diagnostics"]["ml_31"]
p(
    f"Post-test diagnostics trace virtually the entire ML QLIKE failure to a handful of floor-clipped dates. ML-15 hit "
    f"the fixed 10<sup>&minus;10</sup> variance floor on exactly <b>{len(ml15['dates_at_or_below_floor'])} dates</b>: "
    f"{', '.join(ml15['dates_at_or_below_floor'])}. Those 7 rows generated a cumulative QLIKE loss of "
    f"<b>{ml15['floor_loss_sum']:,.2f}</b>—contributing <b>+{ml15['floor_contribution_to_mean_qlike']:,.2f}</b> to the "
    f"1,241-day mean (the single session 2022-05-05 alone incurred a loss of {ml15['floor_date_qlike_losses'][0]['loss']:,.2f}). "
    f"Across the remaining 1,234 unclipped sessions, ML-15 averaged <b>{ml15['mean_qlike_unclipped_dates_only']:.4f}</b>, "
    f"still notably worse than GARCH(1,1)'s &minus;8.2323. ML-31 clipped on <b>{len(ml31['dates_at_or_below_floor'])} dates</b>, "
    f"contributing +{ml31['floor_contribution_to_mean_qlike']:,.2f} to its mean QLIKE (unclipped mean: "
    f"{ml31['mean_qlike_unclipped_dates_only']:.4f}). This diagnosis explains the failure mechanism without modifying "
    f"the locked model or score."
)

sub("7.2 Why QLIKE Variance Ranking Diverges from Gaussian VaR Coverage")
p(
    "A key quantitative risk-management takeaway from this study is that <b>winning a variance-loss ranking does not "
    "guarantee adequate VaR calibration</b>. QLIKE evaluates the conditional second moment against squared returns, "
    "whereas downside VaR depends simultaneously on conditional variance, conditional mean, skewness, and tail kurtosis. "
    "Equity index returns like SPY exhibit negative skewness, leverage effects (asymmetric volatility response to "
    "negative shocks), and leptokurtic tails. Imposing a symmetric Gaussian quantile (&Phi;<sup>&minus;1</sup>(0.01) = &minus;2.326) "
    "systematically underprices extreme left-tail losses even when variance tracking is relatively accurate."
)
p(
    "In the locked test, preselected GARCH(1,1) recorded 81 breaches at 95% (6.53%, Kupiec <i>p</i> = 0.0182) and 24 "
    "breaches at 99% (1.93%, Kupiec <i>p</i> = 0.00338)—nearly double the nominal 12.41 expectation. By year, GARCH's "
    "99% breaches were 7 (2022), 1 (2023), 5 (2024), 5 (2025), and 6 (2026), including one adjacent-session pair "
    "(3–4 April 2025; longest consecutive run = 2). Historical (1 pair), EWMA (1 pair), ML-15 (3 pairs), and ML-31 "
    "(4 pairs) similarly exhibited consecutive tail breaches. Moreover, Kupiec tests only unconditional coverage under "
    "asymptotic approximations and does not test breach independence [5]. Therefore, none of the evaluated Gaussian "
    "VaR specifications can be claimed to provide reliable tail-risk control."
)

sub("7.3 Disciplined Avenues for Future Research (Non-Retroactive)")
p(
    "To preserve the integrity of the single locked test, no modifications were applied after seeing 2022–2026 results. "
    "In a separate, newly locked study, three targeted methodological improvements follow directly from these diagnostics:"
)
bullets(
    [
        "<b>Heavy-tailed & asymmetric parametric models:</b> Replace Gaussian innovations with Student-<i>t</i> or skewed-<i>t</i> distributions, and incorporate asymmetric leverage dynamics (GJR-GARCH / EGARCH) alongside Christoffersen's conditional-coverage independence test [5].",
        "<b>Positivity-preserving ML targets:</b> Train gradient-boosted or neural models on log-transformed variance proxies (or optimize QLIKE directly via custom objectives with positive link functions) to eliminate floor-clipping singularities.",
        "<b>Higher-signal volatility targets & inference:</b> Incorporate licensed intraday realized variance benchmarks where redistribution and cost permit, and predeclare formal loss-difference tests (e.g., Diebold–Mariano with HAC standard errors) prior to test access.",
    ]
)
story.append(PageBreak())

# ===========================================================================
# PAGE 8: Section 8 (Reproducibility), Section 9 (Conclusion), Appendix & Refs
# ===========================================================================
heading("8. Reproducibility, Data Rights and Study Limitations")
p(
    "The public GitHub repository provides all scripts (acquisition, NYSE calendar QA, dividend reconciliation, "
    "validation, locked test runner, independent recalculation, GARCH timing audit, and PDF report builder), frozen "
    "JSON configurations, pinned Python 3.14.7 dependencies, unit tests, aggregate summaries, and SHA-256 execution "
    "records. Because free Yahoo Finance access does not confer third-party data redistribution rights, raw chart JSON "
    "responses, detailed corporate-action tables, daily SPY return prediction CSVs, and the local execution transcript "
    "(which contains a local machine username) are excluded from Git. Re-running <font name='Courier' size='7.4'>scripts/acquire_spy.py</font> "
    "retrieves a fresh vendor snapshot whose adjusted-close history and SHA-256 may differ from the frozen 14 December "
    "2026 snapshot due to vendor revisions; exact byte-for-byte replication of the locked run requires the original "
    "snapshot hash. Additional study limitations include the absence of intraday realized variance, transaction-cost "
    "or portfolio-overlay modeling, strict point-in-time vendor archives, and predeclared loss-difference significance tests."
)

heading("9. Conclusion")
p(
    "Under a strictly chronological, hash-locked walk-forward design spanning 17 years of SPY daily returns, "
    "validation mean QLIKE selected GARCH(1,1) before test access, and GARCH(1,1) maintained the lowest observed "
    "mean QLIKE (&minus;8.232271) in the single 2022–2026 final test across 60 stable expanding-window refits. "
    "Yet the empirical evidence warrants disciplined restraint: absolute-error differences relative to EWMA and a "
    "20-day historical baseline were tiny, unconstrained tree-based variance regression broke down severely at the "
    "10<sup>&minus;10</sup> variance floor, and every Gaussian VaR model suffered substantial 95% and 99% undercoverage "
    "(81 and 24 breaches for GARCH). Taken together, this study demonstrates rigorous out-of-sample governance, "
    "independent code and timing verification, and transparent tail-risk diagnosis—without overstating model dominance "
    "or risk-control reliability."
)

sub("Appendix: Verified First-Run Cryptographic Provenance (SHA-256)")
prov_rows = [
    ["Raw Yahoo SPY Snapshot (local)", Paragraph(execution["source_data_sha256"], styles["MonoX"])],
    ["Validation Lock Config (configs/validation_v1.json)", Paragraph(execution["validation_config_sha256"], styles["MonoX"])],
    ["Final Test Lock Config (configs/final_test_lock_v1.json)", Paragraph(execution["final_config_sha256"], styles["MonoX"])],
    ["Model Implementation (src/validation.py)", Paragraph(execution["model_code_sha256"], styles["MonoX"])],
    ["Final Test Runner (scripts/run_final_test.py)", Paragraph(execution["runner_code_sha256"], styles["MonoX"])],
    ["Archived First-Run Predictions CSV (local read-only)", Paragraph(execution["first_run_output_sha256"]["final_test_predictions.csv"], styles["MonoX"])],
    ["Archived First-Run Summary JSON (tracked)", Paragraph(execution["first_run_output_sha256"]["final_test_summary.json"], styles["MonoX"])],
    ["Post-Test Floor & VaR Audit JSON (tracked)", Paragraph(execution["audit_file_sha256"], styles["MonoX"])],
]
styled_table(
    ["Artifact", "Verified SHA-256 Digest"],
    prov_rows,
    [66 * mm, 108 * mm],
)
p(
    f"Table 9. Cryptographic provenance from results/final_test_execution_record.json "
    f"(executed once on {execution['start_local']}–{execution['end_local']} {execution['local_timezone']}, Python {execution['python_version']}, exit code {execution['exit_code']}).",
    "CaptionX",
)

sub("References")
refs = [
    "[1] Yahoo Help. \"What is the adjusted close?\" https://help.yahoo.com/kb/SLN28256.html",
    "[2] Patton, A. J. (2011). \"Volatility forecast comparison using imperfect volatility proxies.\" <i>Journal of Econometrics</i>, 160(1), 246–256.",
    "[3] Kupiec, P. H. (1995). \"Techniques for verifying the accuracy of risk measurement models.\" <i>Journal of Derivatives</i>, 3(2), 73–84.",
    "[4] Bollerslev, T. (1986). \"Generalized autoregressive conditional heteroskedasticity.\" <i>Journal of Econometrics</i>, 31(3), 307–327.",
    "[5] Christoffersen, P. F. (1998). \"Evaluating interval forecasts.\" <i>International Economic Review</i>, 39(4), 841–862.",
    "[6] J.P. Morgan / Reuters (1996). <i>RiskMetrics Technical Document</i> (4th ed.). New York.",
]
for ref in refs:
    story.append(Paragraph(ref, styles["RefX"]))


# ---------------------------------------------------------------------------
# Running Header & Footer
# ---------------------------------------------------------------------------
def chrome(canvas, doc):
    canvas.saveState()
    w, h = A4
    if doc.page > 1:
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, h - 13 * mm, w - 18 * mm, h - 13 * mm)
        canvas.setFont("Helvetica", 7.3)
        canvas.setFillColor(MUTED)
        canvas.drawString(18 * mm, h - 11.2 * mm, "Forecasting SPY Volatility and Value-at-Risk  |  Locked Walk-Forward Study")
        canvas.drawRightString(w - 18 * mm, h - 11.2 * mm, "NUS MFE Application Portfolio")
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, 13.5 * mm, w - 18 * mm, 13.5 * mm)
    canvas.setFont("Helvetica", 7.3)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 9.5 * mm, "Immutable First-Run Evidence (14 Dec 2026)  |  No Post-Test Optimization")
    canvas.drawRightString(w - 18 * mm, 9.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(
    str(OUT),
    pagesize=A4,
    leftMargin=18 * mm,
    rightMargin=18 * mm,
    topMargin=18 * mm,
    bottomMargin=18 * mm,
    title="Forecasting SPY Volatility and Value-at-Risk: A Locked Walk-Forward Comparison of GARCH and Machine Learning",
    author="NUS MFE Application Portfolio",
    subject="Locked walk-forward volatility and Value-at-Risk forecasting study on SPY (2010-2026)",
)
doc.build(story, onFirstPage=chrome, onLaterPages=chrome)
print(OUT)
