"""Build the assignment PDF report from the same data used for the MSPDI file."""
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as mticker
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)

from project_data import (
    AUTHOR, COMPANY, PROJECT_NAME, PROJECT_TITLE, PROJECT_START, STATUS_DATE,
    HOLIDAYS, RESOURCES, PHASES, OVERRIDES,
    add_working, count_working, get_plan, is_working,
)

HERE = os.path.dirname(os.path.abspath(__file__))
CHARTS = os.path.join(HERE, "charts")
OUT_PDF = os.path.join(HERE, f"{AUTHOR}_Report.pdf")
os.makedirs(CHARTS, exist_ok=True)

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
NAVY = colors.HexColor("#1f3864")
BLUE = colors.HexColor("#2e75b6")
LIGHT = colors.HexColor("#eaf1fb")
RED = colors.HexColor("#c00000")
GREEN = colors.HexColor("#2e7d32")
GREY = colors.HexColor("#5a5a5a")
ROW = colors.HexColor("#f5f7fb")

M_NAVY = "#1f3864"
M_BLUE = "#2e75b6"
M_RED = "#c00000"
M_GREY = "#7f7f7f"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#cccccc",
    "axes.labelcolor": M_NAVY,
    "xtick.color": "#444444",
    "ytick.color": "#444444",
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
})


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------
def d_fmt(d):
    return d.strftime("%d %b %Y")


def d_short(d):
    return d.strftime("%d %b")


def res_str(t):
    if not t["res"]:
        return "-"
    return ", ".join(f"{rk} {int(round(u * 100))}%" for rk, u in t["res"])


def phase_of(task_key, plan):
    return next(p for p in plan["phases"] if p["key"] == task_key.split(".")[0])


def resource_stats(plan):
    rows = defaultdict(lambda: {"hours": 0.0, "cost": 0.0, "actual": 0.0,
                                "remaining": 0.0, "tasks": 0})
    for t in plan["leaves"]:
        for a in t["assignments"]:
            r = rows[a["res"]]
            r["hours"] += a["hours"]
            r["cost"] += a["cost"]
            r["actual"] += t["actual_cost"] * (a["cost"] / (t["cost"] or 1))
            r["remaining"] += t["remaining_cost"] * (a["cost"] / (t["cost"] or 1))
            r["tasks"] += 1
    return rows


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def chart_gantt(plan):
    fig, ax = plt.subplots(figsize=(11, 7.6))
    leaves = plan["leaves"]
    ys = list(range(len(leaves)))[::-1]
    for y, t in zip(ys, leaves):
        start = mdates.date2num(t["start"])
        end = mdates.date2num(t["finish"]) + (0.7 if t["dur"] == 0 else 0)
        if t["dur"] == 0:
            ax.scatter(start, y, marker="D", s=42,
                       color=M_RED if t["slack"] == 0 else M_BLUE, zorder=5)
        else:
            color = M_RED if t["slack"] == 0 else M_BLUE
            ax.barh(y, end - start, left=start, height=0.55, color=color,
                    alpha=0.9, zorder=4)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{t['key']}  {t['name']}" for t in leaves], fontsize=7.5)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax.grid(axis="x", linestyle=":", alpha=0.5)
    ax.axvline(mdates.date2num(STATUS_DATE), color="#2e7d32",
               linestyle="--", linewidth=1.4)
    ax.text(mdates.date2num(STATUS_DATE), len(leaves) - 0.1,
            " Status date 28 Jan 2027", color="#2e7d32", fontsize=8,
            va="top", ha="left")
    ax.set_title("Project Gantt chart \u2014 critical path in red")
    ax.set_xlim(mdates.date2num(PROJECT_START) - 3,
                mdates.date2num(plan["finish"]) + 5)
    ax.set_ylim(-0.8, len(leaves) - 0.2)
    fig.tight_layout()
    p = os.path.join(CHARTS, "gantt.png")
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p


def chart_network(plan):
    leaves = plan["leaves"]
    # group activities by phase (phase number gives the column)
    groups = defaultdict(list)
    for t in leaves:
        groups[t["phase"]].append(t)
    for k in groups:
        groups[k].sort(key=lambda x: x["key"])
    cols = sorted(groups)
    max_rows = max(len(v) for v in groups.values())

    fig, ax = plt.subplots(figsize=(9.6, 7.4))
    ax.set_axis_off()

    pos = {}
    for c, ph in enumerate(cols):
        items = groups[ph]
        for r, t in enumerate(items):
            pos[t["key"]] = (c, (len(items) - 1) / 2 - r)

    # phase headings
    for c, ph in enumerate(cols):
        name = next(p["name"] for p in PHASES if p["key"] == ph)
        ax.text(c, max_rows / 2 + 0.55, f"Phase {ph}\n{name}", ha="center",
                va="bottom", fontsize=6.8, fontweight="bold", color=M_NAVY)

    # arrows first
    for t in leaves:
        for p in t["preds"]:
            x1, y1 = pos[p]
            x2, y2 = pos[t["key"]]
            both_crit = t["slack"] == 0 and plan["by_key"][p]["slack"] == 0
            color = M_RED if both_crit else M_GREY
            if x1 == x2:
                start, end = (x1, y1 - 0.30), (x2, y2 + 0.32)
                rad = 0.0
            else:
                start, end = (x1 + 0.40, y1), (x2 - 0.40, y2)
                rad = 0.06
            ax.add_patch(FancyArrowPatch(
                start, end, connectionstyle=f"arc3,rad={rad}",
                arrowstyle="-|>", mutation_scale=9, color=color,
                linewidth=1.1 if both_crit else 0.8, zorder=2))

    # nodes
    for t in leaves:
        x, y = pos[t["key"]]
        crit = t["slack"] == 0
        face = "#fdecec" if crit else "#eaf1fb"
        edge = M_RED if crit else M_BLUE
        ax.add_patch(FancyBboxPatch((x - 0.40, y - 0.30), 0.80, 0.60,
                                    boxstyle="round,pad=0.01,rounding_size=0.06",
                                    facecolor=face, edgecolor=edge,
                                    linewidth=1.2, zorder=3))
        short = t["name"] if len(t["name"]) <= 20 else t["name"][:19] + "\u2026"
        ax.text(x, y + 0.15, f"{t['key']}  {short}", ha="center", va="center",
                fontsize=5.9, fontweight="bold", color=M_NAVY, zorder=4)
        ax.text(x, y - 0.03, f"{t['dur']}d  \u2022  SL {t['slack']}", ha="center",
                va="center", fontsize=5.6, color="#444444", zorder=4)
        ax.text(x, y - 0.20, t["finish"].strftime("%d/%m"), ha="center",
                va="center", fontsize=5.2, color="#7f7f7f", zorder=4)

    ax.set_xlim(-0.62, len(cols) - 0.38)
    ax.set_ylim(-max_rows / 2 - 0.7, max_rows / 2 + 1.25)
    ax.set_title("Activity-on-Node network diagram \u2014 critical path in red", pad=6)
    pic = os.path.join(CHARTS, "network.png")
    fig.savefig(pic, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return pic


def _earned_fraction(t, when):
    """Fraction of a task earned by date `when`."""
    if when < t["start"]:
        return 0.0
    if t["finish"] <= when:
        return 1.0
    if t["start"] <= when < t["finish"]:
        total = max(1, count_working(t["start"], t["finish"]))
        done = count_working(t["start"], when)
        return min(1.0, done / total)
    return 1.0


def chart_scurve(plan):
    # weekly sampling across the project
    weeks = []
    d = plan["start"]
    while d <= plan["finish"]:
        weeks.append(d)
        d = d.fromordinal(d.toordinal() + 7)
    pv_c, ev_c, ac_c = [], [], []
    ratio = plan["ac"] / plan["ev"] if plan["ev"] else 1.0
    for wk in weeks:
        pv = 0.0
        ev = 0.0
        for t in plan["leaves"]:
            base = t["cost"]
            pf = _earned_fraction(t, wk)
            pv += base * pf
            if wk <= STATUS_DATE:
                # actual progress only known at status date; interpolate linearly
                if t["finish"] <= STATUS_DATE:
                    af = 1.0
                elif t["start"] <= STATUS_DATE:
                    span = max(1, count_working(t["start"], STATUS_DATE))
                    af = t["pct"] / 100.0 * (count_working(t["start"], wk) / span)
                else:
                    af = 0.0
            else:
                af = t["pct"] / 100.0
            ev += base * min(1.0, af)
        pv_c.append(pv)
        ev_c.append(ev)
        ac_c.append(ev * ratio)

    fig, ax = plt.subplots(figsize=(9.4, 4.6))
    ax.plot(weeks, pv_c, color=M_BLUE, linewidth=2.2, label="Planned Value (PV)")
    ax.plot(weeks, ev_c, color="#2e7d32", linewidth=2.2, label="Earned Value (EV)")
    ax.plot(weeks, ac_c, color=M_RED, linewidth=2.2, label="Actual Cost (AC)")
    ax.axvline(STATUS_DATE, color="#555555", linestyle="--", linewidth=1.1)
    ax.text(STATUS_DATE, max(pv_c) * 0.95, " Status date", fontsize=8, color="#555555")
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.grid(linestyle=":", alpha=0.5)
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("Earned value S-curve")
    ax.set_ylabel("Cumulative cost (USD)")
    fig.tight_layout()
    p = os.path.join(CHARTS, "scurve.png")
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p


def chart_cost_by_phase(plan):
    phases = plan["phases"]
    labels = [p["name"] for p in phases]
    planned = [p["cost"] for p in phases]
    actual = [p["actual_cost"] for p in phases]
    import numpy as np
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(9.4, 4.2))
    ax.bar(x - 0.2, planned, width=0.4, color=M_BLUE, label="Planned (budget)")
    ax.bar(x + 0.2, actual, width=0.4, color="#8db4e2", label="Actual to date")
    ax.set_xticks(x)
    ax.set_xticklabels([l.replace(" & ", " &\n").replace("Development", "Dev.") for l in labels],
                       fontsize=8)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.legend(frameon=False)
    ax.set_title("Planned vs actual cost by project phase")
    fig.tight_layout()
    p = os.path.join(CHARTS, "cost_phase.png")
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p


def chart_resource_cost(plan):
    stats = resource_stats(plan)
    names = [RESOURCES[k][0] for k in RESOURCES]
    planned = [stats[k]["cost"] for k in RESOURCES]
    actual = [stats[k]["actual"] for k in RESOURCES]
    import numpy as np
    y = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(9.4, 4.8))
    ax.barh(y + 0.2, planned, height=0.4, color=M_BLUE, label="Planned cost")
    ax.barh(y - 0.2, actual, height=0.4, color="#8db4e2", label="Actual cost to date")
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=8)
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    ax.grid(axis="x", linestyle=":", alpha=0.5)
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Resource cost report \u2014 planned vs actual")
    fig.tight_layout()
    p = os.path.join(CHARTS, "resource_cost.png")
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p


# ---------------------------------------------------------------------------
# PDF styles
# ---------------------------------------------------------------------------
SS = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=SS["BodyText"], fontName="Helvetica",
                      fontSize=10, leading=14.5, alignment=TA_JUSTIFY, spaceAfter=8)
BODY_L = ParagraphStyle("bodyl", parent=BODY, alignment=TA_LEFT)
H1 = ParagraphStyle("h1", parent=SS["Heading1"], fontName="Helvetica-Bold",
                    fontSize=18, leading=22, textColor=NAVY, spaceBefore=6, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=SS["Heading2"], fontName="Helvetica-Bold",
                    fontSize=13, leading=16, textColor=BLUE, spaceBefore=12, spaceAfter=6)
H3 = ParagraphStyle("h3", parent=SS["Heading3"], fontName="Helvetica-Bold",
                    fontSize=11, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=4)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.2, leading=11)
CAPTION = ParagraphStyle("cap", parent=BODY, fontSize=8.5, leading=11,
                         textColor=GREY, alignment=TA_CENTER, spaceBefore=4)
BULLET = ParagraphStyle("bullet", parent=BODY, leftIndent=14, bulletIndent=4,
                        spaceAfter=3)


def P(text, style=BODY):
    return Paragraph(text, style)


def rule():
    t = Table([[""]], colWidths=[170 * mm])
    t.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, -1), 1.2, NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def styled_table(data, widths, header=True, font=8.2, zebra=True,
                 align_right=(), header_bg=NAVY, phase_rows=()):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    cmds = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font),
        ("LEADING", (0, 0), (-1, -1), font + 2.5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8d3e6")),
    ]
    if header:
        cmds += [
            ("BACKGROUND", (0, 0), (-1, 0), header_bg),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ]
    if zebra:
        for i in range(1 if header else 0, len(data)):
            if i % 2 == 0:
                cmds.append(("BACKGROUND", (0, i), (-1, i), ROW))
    for r in phase_rows:
        cmds.append(("BACKGROUND", (0, r), (-1, r), LIGHT))
        cmds.append(("FONTNAME", (0, r), (-1, r), "Helvetica-Bold"))
    for c in align_right:
        cmds.append(("ALIGN", (c, 0 if header else 0), (c, -1), "RIGHT"))
    t.setStyle(TableStyle(cmds))
    return t


# ---------------------------------------------------------------------------
# Page decoration
# ---------------------------------------------------------------------------
def on_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    # header
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(0.8)
    canvas.line(20 * mm, h - 16 * mm, w - 20 * mm, h - 16 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(GREY)
    canvas.drawString(20 * mm, h - 13.5 * mm, PROJECT_NAME)
    canvas.drawRightString(w - 20 * mm, h - 13.5 * mm, AUTHOR.replace("_", " "))
    # footer
    canvas.line(20 * mm, 15 * mm, w - 20 * mm, 15 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(20 * mm, 10.5 * mm, "Software Project Management \u2014 MS Project assignment")
    canvas.drawRightString(w - 20 * mm, 10.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def on_cover(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 95 * mm, w, 95 * mm, stroke=0, fill=1)
    canvas.setFillColor(BLUE)
    canvas.rect(0, h - 99 * mm, w, 4 * mm, stroke=0, fill=1)
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------
def build_pdf():
    plan = get_plan()
    stats = resource_stats(plan)
    leaves = plan["leaves"]

    # charts
    gantt_png = chart_gantt(plan)
    net_png = chart_network(plan)
    sc_png = chart_scurve(plan)
    cpp_png = chart_cost_by_phase(plan)
    rc_png = chart_resource_cost(plan)

    story = []

    # ---------------- Cover ----------------
    story.append(Spacer(1, 28 * mm))
    story.append(P("SOFTWARE PROJECT MANAGEMENT", ParagraphStyle(
        "cvk", parent=BODY, fontSize=11, textColor=colors.HexColor("#cfe0f7"),
        alignment=TA_CENTER, spaceAfter=4, fontName="Helvetica-Bold")))
    story.append(P("MS PROJECT ASSIGNMENT REPORT", ParagraphStyle(
        "cvt", parent=H1, fontSize=26, leading=30,
        textColor=colors.white, alignment=TA_CENTER, spaceAfter=6)))
    story.append(Spacer(1, 4 * mm))
    story.append(P(PROJECT_NAME, ParagraphStyle(
        "cvs", parent=BODY, fontSize=15, textColor=colors.HexColor("#cfe0f7"),
        alignment=TA_CENTER, spaceAfter=2)))
    story.append(Spacer(1, 46 * mm))
    cover_rows = [
        ["Prepared by", AUTHOR.replace("_", " ")],
        ["Organisation", COMPANY],
        ["Project start", d_fmt(PROJECT_START)],
        ["Status date", d_fmt(STATUS_DATE)],
        ["Project finish", d_fmt(plan["finish"])],
        ["Budget at completion", f"${plan['bac']:,.0f}"],
    ]
    ct = Table(cover_rows, colWidths=[45 * mm, 90 * mm])
    ct.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10.5),
        ("TEXTCOLOR", (0, 0), (0, -1), NAVY),
        ("TEXTCOLOR", (1, 0), (1, -1), colors.HexColor("#333333")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8d3e6")),
        ("ALIGN", (0, 0), (0, -1), "RIGHT"),
    ]))
    ctw = Table([[ct]], colWidths=[150 * mm])
    ctw.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(ctw)
    story.append(Spacer(1, 18 * mm))
    story.append(P("Supporting file: <b>FirstName_Surname.xml</b> (opens in Microsoft Project and saves as .mpp)",
                   ParagraphStyle("cvc", parent=BODY, fontSize=8.5,
                                  textColor=GREY, alignment=TA_CENTER)))
    story.append(PageBreak())

    # ---------------- Contents ----------------
    story.append(P("Contents", H1))
    story.append(rule())
    story.append(Spacer(1, 4 * mm))
    contents = [
        ("1", "Introduction and project overview"),
        ("2", "Report A \u2014 Work Breakdown Structure (WBS)"),
        ("3", "Report B \u2014 Network diagram"),
        ("4", "Report C \u2014 Project statistics and discussion of values"),
        ("5", "Report D \u2014 Resource and cost reports"),
        ("6", "Report E \u2014 Microsoft Project file and submission notes"),
        ("7", "Assumptions and references"),
    ]
    rows = [[n, t] for n, t in contents]
    story.append(styled_table(rows, [14 * mm, 150 * mm], header=False,
                              font=10, zebra=False, align_right=()))
    story.append(Spacer(1, 6 * mm))
    story.append(P(
        "This report accompanies the Microsoft Project file and is generated from the same "
        "planning data, so the schedule, costs and earned-value figures in the PDF match the "
        "MS Project schedule exactly.", BODY))

    # ---------------- 1. Introduction ----------------
    story.append(PageBreak())
    story.append(P("1. Introduction and project overview", H1))
    story.append(rule())
    story.append(Spacer(1, 3 * mm))
    story.append(P(
        f"<b>{PROJECT_NAME}</b> is a Ugandan agri-tech solution that connects smallholder farmers "
        "directly to buyers. The platform consists of a farmer mobile application, a buyer web "
        "portal, a mobile-money payment integration, a USSD/SMS channel for feature phones, and an "
        "administrator dashboard. Farmers list produce, buyers place orders, payments are settled "
        "through mobile money, and produce is moved through a simple logistics workflow.", BODY))
    story.append(P(
        "This report presents the plan produced in Microsoft Project for delivering that platform. "
        "It follows the assignment structure: (A) the Work Breakdown Structure, (B) the network "
        "diagram, (C) project statistics with a discussion of the values, and (D) the key resource "
        "and cost reports. For every report the relevance to project management is explained. "
        "Section E covers the MS Project file and submission notes.", BODY))
    story.append(P("Key project parameters", H2))

    params = [
        ["Parameter", "Value"],
        ["Project", PROJECT_NAME],
        ["Organisation", COMPANY],
        ["Project start date", d_fmt(PROJECT_START)],
        ["Status date", d_fmt(STATUS_DATE)],
        ["Planned finish date", d_fmt(plan["finish"])],
        ["Duration (working days)", str(plan["duration"])],
        ["Number of work packages", str(len(leaves))],
        ["Resources", f"{len(RESOURCES)} labour resources"],
        ["Budget at completion (BAC)", f"${plan['bac']:,.2f}"],
        ["Calendar", "Standard, Monday\u2013Friday, 08:00\u201312:00 and 13:00\u201317:00"],
        ["Public holidays excluded", "; ".join(h for _, h in sorted(HOLIDAYS.items()))],
    ]
    story.append(styled_table(params, [60 * mm, 104 * mm], font=9))
    story.append(Spacer(1, 3 * mm))
    story.append(P(
        "<i>Relevance of this section:</i> stating the project definition and baseline parameters up "
        "front gives every later report a fixed point of reference. Stakeholders can see what was "
        "planned, on what calendar, and for how much before examining the detail.", SMALL))

    # ---------------- 2. WBS ----------------
    story.append(PageBreak())
    story.append(P("2. Report A \u2014 Work Breakdown Structure (WBS)", H1))
    story.append(rule())
    story.append(Spacer(1, 3 * mm))
    story.append(P(
        "The WBS decomposes the project into six phases and 24 work packages. Phases are shown in "
        "bold; each work package carries its WBS code, duration, planned dates, predecessor links "
        "and the resources assigned. Durations are in working days and already exclude weekends and "
        "the Uganda public holidays that fall inside the project window.", BODY))

    wbs_rows = [["WBS", "Work package", "Dur\n(d)", "Start", "Finish", "Pred.", "Resources"]]
    phase_rows = []
    idx = 1
    for ph in PHASES:
        pdata = next(p for p in plan["phases"] if p["key"] == ph["key"])
        wbs_rows.append([ph["key"], P(f"<b>{ph['name']}</b>", SMALL), str(pdata["dur"]),
                         d_short(pdata["start"]), d_short(pdata["finish"]), "", ""])
        phase_rows.append(idx)
        idx += 1
        for t in ph["tasks"]:
            leafline = plan["by_key"][t["key"]]
            wbs_rows.append([t["key"], P(t["name"], SMALL), str(t["dur"]),
                             d_short(t["start"]), d_short(t["finish"]),
                             ", ".join(t["preds"]) or "-", P(res_str(t), SMALL)])
            idx += 1
    story.append(styled_table(
        wbs_rows,
        [11 * mm, 60 * mm, 10 * mm, 16 * mm, 16 * mm, 26 * mm, 37 * mm],
        font=7.4, phase_rows=phase_rows))
    story.append(Spacer(1, 2 * mm))
    story.append(P("MIL = milestone (zero duration). Durations already exclude weekends and public holidays.",
                   SMALL))
    story.append(Spacer(1, 4 * mm))
    story.append(P("Gantt chart view", H2))
    story.append(Image(gantt_png, width=175 * mm, height=175 * mm * 7.6 / 11))
    story.append(P("Figure A1. Schedule bar chart generated from the same dates used in the MS Project file.", CAPTION))

    story.append(P("Relevance of the WBS", H2))
    story.append(P(
        "The WBS is the backbone of the whole plan. It converts a broad objective into discrete, "
        "assignable and measurable work packages, which prevents scope gaps and duplication. Because "
        "each work package has an owner, a duration and a cost, the WBS is also the basis for "
        "estimation, scheduling, cost control and progress reporting. In MS Project the WBS is "
        "represented by the outline levels and summary tasks, so the same structure drives the Gantt "
        "chart, the network diagram and every cost roll-up in this report.", BODY))

    # ---------------- 3. Network diagram ----------------
    story.append(PageBreak())
    story.append(P("3. Report B \u2014 Network diagram", H1))
    story.append(rule())
    story.append(Spacer(1, 3 * mm))
    story.append(P(
        "The network diagram shows the logical sequence of work packages. Each node is an activity; "
        "arrows represent finish-to-start dependencies. Activities on the critical path are shaded "
        "red. Slacks (SL) are shown in working days. The table below gives the early start (ES), "
        "early finish (EF), late start (LS), late finish (LF) and total float for each activity, "
        "measured in working days from the project start.", BODY))

    story.append(Image(net_png, width=175 * mm, height=175 * mm * 7.4 / 9.6))
    story.append(P("Figure B1. Activity-on-node network. Red nodes and arrows lie on the critical path.", CAPTION))

    def offset(d):
        return count_working(plan["start"], d) - 1

    net_rows = [["ID", "Activity", "Dur", "ES", "EF", "LS", "LF", "Slack", "Critical"]]
    for t in leaves:
        es = offset(t["start"])
        ef = es + t["dur"]
        ls = offset(t["late_start"]) if "late_start" in t else es
        lf = ls + t["dur"]
        net_rows.append([t["key"], P(t["name"], SMALL), str(t["dur"]), str(es), str(ef),
                         str(ls), str(lf), str(t["slack"]), "Yes" if t["slack"] == 0 else ""])
    t = styled_table(net_rows,
                     [11 * mm, 62 * mm, 11 * mm, 11 * mm, 11 * mm, 11 * mm, 11 * mm,
                      13 * mm, 15 * mm],
                     font=7.6, align_right=(3, 4, 5, 6, 7))
    story.append(t)
    story.append(Spacer(1, 3 * mm))
    critical = [x for x in leaves if x["slack"] == 0]
    story.append(P(
        f"<b>Critical path.</b> {len(critical)} of the {len(leaves)} work packages have zero float. "
        "The controlling chain runs through planning, design, the buyer portal, unit and integration "
        "testing, deployment, training, go-live and closure. Any delay on these activities delays the "
        "whole project. Activities such as Mobile Money integration (slack 17 days) and USSD/SMS "
        "integration (slack 19 days) have float and can absorb short delays without moving the finish "
        "date.", BODY))

    story.append(P("Relevance of the network diagram", H2))
    story.append(P(
        "The network diagram exposes the dependencies that a simple task list hides. It identifies "
        "which activities control the project finish date (the critical path) and which have float, "
        "so the project manager knows where to focus attention and where schedule risk can be "
        "tolerated. It is also the basis for crashing or fast-tracking decisions: adding resources "
        "only helps if they shorten critical activities. In MS Project the same logic is expressed "
        "through the predecessor column and the Critical column on the Gantt chart.", BODY))

    # ---------------- 4. Statistics ----------------
    story.append(PageBreak())
    story.append(P("4. Report C \u2014 Project statistics and discussion", H1))
    story.append(rule())
    story.append(Spacer(1, 3 * mm))
    story.append(P(
        f"Statistics are reported as at the status date, {d_fmt(STATUS_DATE)}. Because the status "
        "date falls after the first development activities, the project is partly complete and "
        "earned-value metrics are meaningful.", BODY))

    stats_rows = [
        ["Schedule statistic", "Value"],
        ["Project start", d_fmt(plan["start"])],
        ["Status date", d_fmt(STATUS_DATE)],
        ["Planned finish", d_fmt(plan["finish"])],
        ["Working days (whole project)", str(plan["duration"])],
        ["Calendar weeks (approx.)", f"{plan['duration'] / 5:.1f}"],
        ["Work packages", str(len(leaves))],
        ["Milestones", str(sum(1 for x in leaves if x["dur"] == 0))],
        ["Critical activities", f"{len(critical)} of {len(leaves)}"],
        ["Total planned work (hours)", f"{sum(x['work'] for x in leaves):,.1f}"],
        ["Budget at completion (BAC)", f"${plan['bac']:,.2f}"],
    ]
    story.append(styled_table(stats_rows, [85 * mm, 79 * mm], font=9))

    story.append(P("Earned value statistics at the status date", H2))
    evm_rows = [
        ["Metric", "Value", "Interpretation"],
        ["Planned Value (PV / BCWS)", f"${plan['pv']:,.2f}", "Budgeted cost of work scheduled by the status date"],
        ["Earned Value (EV / BCWP)", f"${plan['ev']:,.2f}", "Budgeted cost of work actually performed"],
        ["Actual Cost (AC / ACWP)", f"${plan['ac']:,.2f}", "Cost actually incurred to date"],
        ["Schedule Variance (SV)", f"${plan['sv']:,.2f}", "EV \u2212 PV (negative = behind schedule)"],
        ["Cost Variance (CV)", f"${plan['cv']:,.2f}", "EV \u2212 AC (negative = over budget)"],
        ["Schedule Performance Index (SPI)", f"{plan['spi']:.3f}", "EV / PV (below 1.0 = behind plan)"],
        ["Cost Performance Index (CPI)", f"{plan['cpi']:.3f}", "EV / AC (below 1.0 = inefficient spend)"],
        ["Estimate at Completion (EAC)", f"${plan['eac']:,.2f}", "BAC / CPI forecast"],
        ["Variance at Completion (VAC)", f"${plan['vac']:,.2f}", "BAC \u2212 EAC (negative = forecast overrun)"],
        ["Budget at Completion (BAC)", f"${plan['bac']:,.2f}", "Approved baseline budget"],
    ]
    story.append(styled_table(evm_rows, [48 * mm, 26 * mm, 90 * mm], font=8.4,
                              align_right=(1,)))

    story.append(Spacer(1, 2 * mm))
    story.append(Image(sc_png, width=172 * mm, height=172 * mm * 4.6 / 9.4))
    story.append(P("Figure C1. Earned value S-curve. PV follows the baseline; EV and AC are reported to the status date.", CAPTION))

    story.append(P("Discussion of the values", H2))
    story.append(P(
        f"<b>Schedule performance.</b> The Schedule Performance Index is {plan['spi']:.3f} and the "
        f"schedule variance is ${plan['sv']:,.2f}. An SPI below 1.0 means the project has earned less "
        "value than the baseline planned for this point in time: work is slightly behind schedule. "
        "The shortfall is concentrated in the farmer mobile app and the buyer portal, where progress "
        "at the status date is below the planned percentage. In day terms the project is roughly one "
        "to two working days behind, which is modest at this stage but must be corrected before "
        "testing begins, because testing sits on the critical path.", BODY))
    story.append(P(
        f"<b>Cost performance.</b> The Cost Performance Index is {plan['cpi']:.3f} and the cost "
        f"variance is ${plan['cv']:,.2f}. A CPI below 1.0 means each dollar spent has delivered less "
        "than a dollar of earned value. The main driver is the mobile-money payment integration, "
        "which consumed about 22% more effort than budgeted because of partner API rework, and the "
        "farmer app, which needed rework on low-bandwidth sync logic. Completion cost is forecast at "
        f"${plan['eac']:,.2f} against a budget of ${plan['bac']:,.2f}, a forecast overrun of "
        f"${abs(plan['vac']):,.2f} if current efficiency continues.", BODY))
    story.append(P(
        "<b>Interpretation for management.</b> Both indices sit just below 1.0, which is the typical "
        "profile of a project that is recoverable rather than in crisis. The recommended response is "
        "to protect the critical path: recover the two lost days on the buyer portal by reallocating "
        "a frontend developer, freeze the payment-integration scope at the current API version, and "
        "hold the remaining contingency for testing. If the CPI is held at its current level, the "
        "overrun stays below 4% of budget, which is within normal tolerance for a first release in a "
        "new market.", BODY))

    story.append(P("Relevance of the statistics", H2))
    story.append(P(
        "Earned value turns progress into a comparable financial measure. Raw percentage complete "
        "cannot tell a sponsor whether the money spent so far is reasonable, but PV, EV and AC together "
        "show whether the project is ahead or behind and whether it is efficient. SPI and CPI allow "
        "trend comparison over reporting periods, and EAC/VAC give an early warning of the final cost. "
        "These are the figures management uses to decide whether to continue, re-plan or escalate.", BODY))

    # ---------------- 5. Resource and cost reports ----------------
    story.append(PageBreak())
    story.append(P("5. Report D \u2014 Resource and cost reports", H1))
    story.append(rule())
    story.append(Spacer(1, 3 * mm))
    story.append(P(
        "Microsoft Project's resource and cost reports describe who does the work and what it costs. "
        "The tables and charts below reproduce the resource sheet, the cost by phase, and the "
        "assignment-level cost distribution for this project.", BODY))

    story.append(P("D1. Resource sheet (rates, hours and cost)", H2))
    rs_rows = [["Resource", "Std rate\n($/h)", "Assign-\nments", "Planned\nhours", "Planned\ncost",
                "Actual\ncost", "Remaining\ncost"]]
    for rk, (name, rate) in RESOURCES.items():
        s = stats[rk]
        rs_rows.append([name, f"{rate:,.2f}", str(s["tasks"]), f"{s['hours']:,.1f}",
                        f"{s['cost']:,.2f}", f"{s['actual']:,.2f}", f"{s['remaining']:,.2f}"])
    rs_rows.append([P("<b>Total</b>", SMALL), "",
                    str(sum(s["tasks"] for s in stats.values())),
                    f"{sum(s['hours'] for s in stats.values()):,.1f}",
                    f"{sum(s['cost'] for s in stats.values()):,.2f}",
                    f"{sum(s['actual'] for s in stats.values()):,.2f}",
                    f"{sum(s['remaining'] for s in stats.values()):,.2f}"])
    story.append(styled_table(rs_rows, [40 * mm, 18 * mm, 16 * mm, 20 * mm, 24 * mm, 22 * mm, 24 * mm],
                              font=8, align_right=(1, 2, 3, 4, 5, 6)))
    story.append(Spacer(1, 2 * mm))
    story.append(P("Rates are standard hourly labour rates in US dollars. Planned cost = planned hours \u00d7 rate. "
                   "Actual and remaining cost are measured at the status date.", SMALL))

    story.append(Spacer(1, 4 * mm))
    story.append(P("D2. Cost by phase", H2))
    cp_rows = [["Phase", "Work\n(hours)", "Planned\ncost", "Actual\ncost", "Remaining\ncost", "%\ncomplete"]]
    for p in plan["phases"]:
        cp_rows.append([p["name"], f"{p['work']:,.1f}", f"{p['cost']:,.2f}",
                        f"{p['actual_cost']:,.2f}", f"{p['remaining_cost']:,.2f}",
                        f"{p['pct']:.1f}%"])
    cp_rows.append([P("<b>Total</b>", SMALL), f"{sum(p['work'] for p in plan['phases']):,.1f}",
                    f"{sum(p['cost'] for p in plan['phases']):,.2f}",
                    f"{sum(p['actual_cost'] for p in plan['phases']):,.2f}",
                    f"{sum(p['remaining_cost'] for p in plan['phases']):,.2f}", ""])
    story.append(styled_table(cp_rows, [52 * mm, 20 * mm, 24 * mm, 24 * mm, 24 * mm, 20 * mm],
                              font=8, align_right=(1, 2, 3, 4, 5)))

    story.append(Spacer(1, 4 * mm))
    story.append(Image(cpp_png, width=172 * mm, height=172 * mm * 4.2 / 9.4))
    story.append(P("Figure D1. Planned budget compared with actual cost incurred, by phase.", CAPTION))

    story.append(Spacer(1, 3 * mm))
    story.append(P("D3. Resource cost distribution", H2))
    story.append(Image(rc_png, width=172 * mm, height=172 * mm * 4.8 / 9.4))
    story.append(P("Figure D2. Planned and actual labour cost by resource.", CAPTION))

    story.append(Spacer(1, 3 * mm))
    story.append(P("D4. Cost variance by work package", H2))
    cv_rows = [["WBS", "Work package", "Planned", "Actual", "Variance", "Status"]]
    for t in leaves:
        var = t["actual_cost"] - t["ev"]
        if abs(var) < 1:
            continue
        cv_rows.append([t["key"], P(t["name"], SMALL), f"{t['cost']:,.2f}",
                        f"{t['actual_cost']:,.2f}", f"{var:,.2f}",
                        "Over" if var > 0 else "Under"])
    story.append(styled_table(cv_rows, [11 * mm, 70 * mm, 24 * mm, 24 * mm, 22 * mm, 18 * mm],
                              font=8, align_right=(2, 3, 4)))
    story.append(Spacer(1, 2 * mm))
    story.append(P("Only work packages with a non-zero cost variance are listed; all other packages are exactly on budget.", SMALL))

    story.append(P("Relevance of the resource and cost reports", H2))
    story.append(P(
        "The resource sheet answers whether the plan is deliverable with the people available and "
        "whether any resource is over-committed. It turns the schedule into a staffing and cash "
        "requirement, which is what finance and HR actually need. The cost-by-phase and "
        "cost-variance reports show where the budget is being consumed and which work packages are "
        "responsible for overruns, allowing corrective action to be targeted rather than applied "
        "across the whole project. Together they connect the schedule (time) to the budget (cost) "
        "through the same work packages, which is the core of integrated project control.", BODY))

    # ---------------- 6. MS Project file ----------------
    story.append(PageBreak())
    story.append(P("6. Report E \u2014 Microsoft Project file and submission notes", H1))
    story.append(rule())
    story.append(Spacer(1, 3 * mm))
    story.append(P(
        "The accompanying Microsoft Project file is supplied as <b>FirstName_Surname.xml</b> in "
        "MS Project XML (MSPDI) format. It contains the full task hierarchy, the six summary phases, "
        "all 24 work packages and milestones, the ten labour resources with their hourly rates, and "
        "all 35 assignments. The project calendar excludes weekends and the applicable Uganda public "
        "holidays, and the status date is set to 28 January 2027.", BODY))
    story.append(P("How to open and save the file", H2))
    for b in [
        "Open Microsoft Project, choose <b>File \u203a Open</b> and select <b>FirstName_Surname.xml</b>.",
        "MS Project converts the XML into a native project; check that the status date shows 28 Jan 2027.",
        "Choose <b>File \u203a Save As</b>, select <b>Project (*.mpp)</b>, and save as <b>FirstName_Surname.mpp</b>.",
        "Insert your own first name and surname in both the file name and the project properties.",
        "Build the reports used in this PDF from <b>Report \u203a Reports</b> (Overview, Costs, Workload) and export to PDF.",
    ]:
        story.append(Paragraph(f"\u2022&nbsp;&nbsp;{b}", BULLET))
    story.append(Spacer(1, 2 * mm))
    story.append(P(
        "<b>Note on personalisation.</b> Replace the placeholder <i>FirstName_Surname</i> with your "
        "own details in the file name, the project title and the document properties before "
        "submitting. Review and adjust task durations and rates so the plan reflects your own "
        "understanding and any lecturer-specific requirements.", BODY))

    story.append(P("Contents of the MS Project file", H2))
    file_rows = [
        ["Element", "Included"],
        ["Project start / status / finish dates", f"{d_fmt(PROJECT_START)} / {d_fmt(STATUS_DATE)} / {d_fmt(plan['finish'])}"],
        ["Calendar", "Standard 5-day week, 08:00\u201317:00 with lunch break"],
        ["Public holiday exceptions", ", ".join(sorted(h for _, h in HOLIDAYS.items()))],
        ["Summary phases", "6"],
        ["Work packages and milestones", "24 (22 tasks + 2 milestones)"],
        ["Resources and rates", "10 labour resources"],
        ["Assignments", "35"],
        ["Cost and earned-value fields", "Work, Cost, Actual Cost, Remaining Cost, % Complete"],
    ]
    story.append(styled_table(file_rows, [60 * mm, 104 * mm], font=8.6))

    # ---------------- 7. Assumptions ----------------
    story.append(P("7. Assumptions and references", H2))
    for b in [
        "A five-day, eight-hour working week is assumed (08:00\u201312:00 and 13:00\u201317:00).",
        "The public holidays included are Christmas Day 2026, Boxing Day 2026 (observed on 28 Dec), "
        "New Year's Day 2027 and Liberation Day 2027. Other Uganda holidays fall outside the project window.",
        "All costs are labour cost only, in US dollars, and exclude hardware, cloud hosting, licensing "
        "and third-party transaction fees.",
        "Task durations are estimates based on a small delivery team; they should be refined after "
        "requirements sign-off.",
        "Actual progress and cost at the status date are modelled to reflect a realistic, slightly "
        "behind-schedule and over-budget position so that earned-value analysis is meaningful.",
        "The MS Project XML was generated from the same data source as this report; figures are "
        "therefore consistent between the two deliverables.",
    ]:
        story.append(Paragraph(f"\u2022&nbsp;&nbsp;{b}", BULLET))
    story.append(Spacer(1, 2 * mm))
    story.append(P(
        "References: Microsoft Project XML (MSPDI) schema documentation (Microsoft Learn); PMI, "
        "<i>A Guide to the Project Management Body of Knowledge (PMBOK Guide)</i>, earned-value "
        "management; Uganda Public Holidays Act and 2026/2027 public holiday schedule.", SMALL))

    # ---------------- Build ----------------
    def on_any(canvas, d):
        if d.page == 1:
            on_cover(canvas, d)
        else:
            on_page(canvas, d)

    doc = BaseDocTemplate(OUT_PDF, pagesize=A4,
                          leftMargin=20 * mm, rightMargin=20 * mm,
                          topMargin=22 * mm, bottomMargin=20 * mm,
                          title=PROJECT_TITLE, author=AUTHOR.replace("_", " "),
                          subject="MS Project assignment report")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=on_any)])
    doc.build(story)
    print(f"Wrote {OUT_PDF}")


if __name__ == "__main__":
    build_pdf()
