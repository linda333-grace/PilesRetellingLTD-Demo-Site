# -*- coding: utf-8 -*-
"""Generate the School MIS project report PDF from the MS Project data export."""
import json, os, datetime, math
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                Table, TableStyle, PageBreak, KeepTogether, Flowable,
                                NextPageTemplate, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, Circle
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.legends import Legend

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "project_data.json")
OUT = os.path.join(HERE, "Promise_Kitara_School_MIS_Project_Report.pdf")

with open(DATA, encoding="utf-8") as f:
    D = json.load(f)

P = D["project"]
TASKS = [t for t in D["tasks"] if t["id"] != 0]
RES = D["resources"]
ASSIGN = D["assignments"]
HOL = D["holidays"]

# ---------- helpers ----------
NAVY = colors.HexColor("#1F3864")
BLUE = colors.HexColor("#2E75B6")
LIGHT = colors.HexColor("#DEEAF6")
PALE = colors.HexColor("#F2F6FC")
GREY = colors.HexColor("#7F7F7F")
GREEN = colors.HexColor("#548235")
ORANGE = colors.HexColor("#C55A11")

def parse_dt(s):
    if not s:
        return None
    try:
        return datetime.datetime.strptime(s[:10], "%Y-%m-%d")
    except Exception:
        return None

def fdate(s, short=False):
    dt = parse_dt(s)
    if not dt:
        return "-"
    return dt.strftime("%d %b %y" if short else "%d %b %Y")

def fday(s):
    dt = parse_dt(s)
    return dt.strftime("%a") if dt else "-"

def fdays(minutes):
    if minutes is None:
        return "-"
    d = minutes / 480.0
    if abs(d - round(d)) < 0.02:
        return f"{int(round(d))} d"
    return f"{d:.1f} d"

def fhours(minutes):
    if minutes is None:
        return "-"
    return f"{minutes/60.0:,.0f} h"

def money(v, dec=2):
    if v is None:
        return "-"
    return f"${v:,.{dec}f}"

def phase_rows():
    ph = []
    for t in TASKS:
        if t["level"] == 1 and t["duration_min"] and t["duration_min"] > 0:
            ph.append(t)
    return ph

PHASES = phase_rows()
LABOUR = [r for r in RES if r["type"] == 0]
MATERIAL = [r for r in RES if r["type"] == 1]
COSTRES = [r for r in RES if r["type"] == 2]
LABOUR_COST = sum(r["cost"] or 0 for r in LABOUR)
MATERIAL_COST = sum(r["cost"] or 0 for r in MATERIAL)
OTHER_COST = sum(r["cost"] or 0 for r in COSTRES)
TOTAL_COST = P["cost"] or (LABOUR_COST + MATERIAL_COST + OTHER_COST)
WORK_H = (P["work_min"] or 0) / 60.0
DUR_DAYS = (P["duration_min"] or 0) / 480.0
CRIT = [t for t in TASKS if t["critical"] and not t["summary"]]
MILESTONES = [t for t in TASKS if t["milestone"]]
NWP = len([t for t in TASKS if not t["summary"] and not t["milestone"]])
NMS = len(MILESTONES)
TOTAL_COST_PHASE = sum((t["cost"] or 0) for t in PHASES) or 1

# ---------- styles ----------
ss = getSampleStyleSheet()
def st(name, **kw):
    base = dict(fontName="Helvetica", fontSize=9.5, leading=13, textColor=colors.black)
    base.update(kw)
    return ParagraphStyle(name, **base)

BODY = st("Body", alignment=TA_JUSTIFY, spaceAfter=6)
BODY_S = st("BodyS", alignment=TA_JUSTIFY, fontSize=8.8, leading=12, spaceAfter=5)
H1 = st("H1", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=NAVY, spaceBefore=4, spaceAfter=8)
H2 = st("H2", fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=BLUE, spaceBefore=10, spaceAfter=4)
H3 = st("H3", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=NAVY, spaceBefore=8, spaceAfter=3)
BULLET = st("Bullet", alignment=TA_JUSTIFY, leftIndent=12, bulletIndent=2, spaceAfter=2)
SMALL = st("Small", fontSize=8, leading=10, textColor=GREY)
TBL = st("Tbl", fontSize=7.6, leading=9.2)
TBL_B = st("TblB", fontName="Helvetica-Bold", fontSize=7.6, leading=9.2)
TBL_H = st("TblH", fontName="Helvetica-Bold", fontSize=7.6, leading=9.2, textColor=colors.white)
TBL_R = st("TblR", fontSize=7.6, leading=9.2, alignment=TA_RIGHT)
TBL_C = st("TblC", fontSize=7.6, leading=9.2, alignment=TA_CENTER)
CAP = st("Cap", fontName="Helvetica-Oblique", fontSize=8, leading=10, textColor=GREY, spaceBefore=3, spaceAfter=10)
COVER_T = st("CoverT", fontName="Helvetica-Bold", fontSize=30, leading=35, textColor=colors.white)
COVER_S = st("CoverS", fontName="Helvetica", fontSize=13, leading=17, textColor=colors.white)

# ---------- page decoration ----------
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *a, **kw):
        canvas.Canvas.__init__(self, *a, **kw)
        self._saved = []
    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()
    def save(self):
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            if self._pageNumber > 1:
                self.setFont("Helvetica", 8)
                self.setFillColor(GREY)
                self.setStrokeColor(colors.HexColor("#BFBFBF"))
                self.setLineWidth(0.4)
                self.line(45, 38, A4[0]-45, 38)
                self.drawString(45, 27, "Promise Kitara  |  School Management Information System")
                self.drawRightString(A4[0]-45, 27, f"Page {self._pageNumber} of {total}")
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

def header_footer(c, doc):
    if doc.page == 1:
        return
    c.setFont("Helvetica", 8)
    c.setFillColor(GREY)
    c.drawString(45, A4[1]-35, "Development of a School Management Information System")
    c.drawRightString(A4[0]-45, A4[1]-35, "Project Plan and Status Report")
    c.setStrokeColor(colors.HexColor("#BFBFBF"))
    c.setLineWidth(0.4)
    c.line(45, A4[1]-40, A4[0]-45, A4[1]-40)

def first_page(c, doc):
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, 512, A4[0], A4[1]-512, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#9DC3E6"))
    c.rect(0, 512, 16, A4[1]-512, fill=1, stroke=0)
    c.setFillColor(BLUE)
    c.rect(0, 506, A4[0], 6, fill=1, stroke=0)
    c.restoreState()

class Doc(BaseDocTemplate):
    def __init__(self, filename, **kw):
        BaseDocTemplate.__init__(self, filename, **kw)
        frame = Frame(45, 45, A4[0]-90, A4[1]-95, id="normal",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id="cover", frames=[frame], onPage=first_page),
                               PageTemplate(id="main", frames=[frame], onPage=header_footer)])
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            n = flowable.style.name
            if n in ("H1", "H2"):
                text = flowable.getPlainText()
                if text.strip() == "Contents":
                    return
                self.notify("TOCEntry", (0 if n == "H1" else 1, text, self.page))

# ---------- flowables ----------
def h1(text):
    return Paragraph(text, H1)

def h2(text):
    return Paragraph(text, H2)

def h3(text):
    return Paragraph(text, H3)

def p(text, style=BODY):
    return Paragraph(text, style)

def bullets(items):
    return [Paragraph(x, BULLET, bulletText="\u2022") for x in items]

def data_table(header, rows, widths, aligns=None, header_bg=NAVY, font=7.6, repeat=1,
               row_colors=None, bold_rows=None, pad=3.0, header_font=None):
    data = [[Paragraph(str(x), TBL_H) for x in header]]
    for r in rows:
        data.append([c if isinstance(c, Flowable) else Paragraph(str(c), TBL) for c in r])
    t = Table(data, colWidths=widths, repeatRows=repeat)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#BFBFBF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]
    if aligns:
        for i, a in enumerate(aligns):
            style.append(("ALIGN", (i, 0), (i, -1), a))
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), PALE))
    if bold_rows:
        for i in bold_rows:
            style.append(("BACKGROUND", (0, i+1), (-1, i+1), LIGHT))
    t.setStyle(TableStyle(style))
    return t

def callout(title, text):
    inner = [[Paragraph(f"<b>{title}</b>", st("co", fontName="Helvetica-Bold", fontSize=8.6, leading=11, textColor=NAVY))],
             [Paragraph(text, st("co2", fontSize=8.4, leading=11.5, alignment=TA_JUSTIFY))]]
    t = Table(inner, colWidths=[A4[0]-110])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EAF1FB")),
        ("LINEBEFORE", (0, 0), (0, -1), 3, BLUE),
        ("BOX", (0, 0), (-1, -1), 0.3, colors.HexColor("#BDD7EE")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t

def hbar_chart(items, width=470, height=None, color=BLUE, value_fmt=money):
    """items: list of (label, value). Horizontal bars."""
    n = len(items)
    rowh = 20
    height = height or (n * rowh + 20)
    d = Drawing(width, height)
    maxv = max(v for _, v in items) or 1
    labelw = 130
    barw = width - labelw - 75
    for i, (lab, val) in enumerate(items):
        y = height - (i + 1) * rowh + 4
        d.add(String(labelw - 5, y + 3, lab, fontName="Helvetica", fontSize=7.6,
                     textAnchor="end", fillColor=colors.black))
        w = max(1.5, barw * val / maxv)
        d.add(Rect(labelw, y, w, 11, fillColor=color, strokeColor=None))
        d.add(String(labelw + w + 4, y + 3, value_fmt(val), fontName="Helvetica-Bold",
                     fontSize=7.4, fillColor=colors.black))
    return d

def donut(total_lab, total_mat, total_other, width=430, height=200):
    d = Drawing(width, height)
    pie = Pie()
    pie.x = 90
    pie.y = 15
    pie.width = 150
    pie.height = 150
    pie.data = [total_lab, total_mat, total_other]
    pie.labels = None
    pie.slices.strokeWidth = 0.5
    pie.slices.strokeColor = colors.white
    for i, col in enumerate([NAVY, BLUE, colors.HexColor("#9DC3E6")]):
        pie.slices[i].fillColor = col
    d.add(pie)
    items = [("Labour (work resources)", total_lab, NAVY),
             ("Materials (hardware/licences)", total_mat, BLUE),
             ("Other direct costs", total_other, colors.HexColor("#9DC3E6"))]
    for i, (lab, val, col) in enumerate(items):
        y = height - 45 - i * 30
        d.add(Rect(270, y, 12, 12, fillColor=col, strokeColor=None))
        d.add(String(288, y + 3, f"{lab}", fontName="Helvetica", fontSize=8))
        d.add(String(288, y - 9, f"{money(val)}  ({val/TOTAL_COST*100:.1f}%)",
                     fontName="Helvetica-Bold", fontSize=8, fillColor=GREY))
    return d

class CoverBand(Flowable):
    def __init__(self):
        Flowable.__init__(self)
        self.width = A4[0]
        self.height = 330
    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(-45, -60, A4[0]+90, 360, stroke=0, fill=1)
        c.setFillColor(BLUE)
        c.rect(-45, 300, A4[0]+90, 6, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#9DC3E6"))
        c.rect(-45, -60, 120, 360, stroke=0, fill=1)
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(5, 250, "SOFTWARE DEVELOPMENT PROJECT PLAN")
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 29)
        c.drawString(5, 190, "Development of a")
        c.drawString(5, 157, "School Management")
        c.drawString(5, 124, "Information System")
        c.setFillColor(colors.HexColor("#BDD7EE"))
        c.setFont("Helvetica", 12)
        c.drawString(5, 95, "Project plan, WBS, network diagram, statistics and cost reports")
        c.setFillColor(colors.HexColor("#9DC3E6"))
        c.setFont("Helvetica", 9)
        c.drawString(5, 50, "Prepared in Microsoft Project  |  Baseline and status update to 28 January 2027")
        c.restoreState()

def gantt_drawing():
    """Phase-level Gantt chart so the schedule is visible in the report."""
    phases = PHASES
    if not phases:
        return Drawing(500, 100)
    ps = parse_dt(P["start"])
    pf = parse_dt(P["finish"])
    st = parse_dt(P["status"])
    if not ps or not pf:
        return Drawing(500, 100)
    # layout
    left = 170
    right_m = 20
    top = 30
    row_h = 28
    bar_h = 12
    W = 520
    H = top + 22 + len(phases) * row_h + 40
    d = Drawing(W, H)
    chart_w = W - left - right_m
    total_days = max(1, (pf - ps).days)

    def x_for(dt):
        if not dt:
            return left
        days = (dt - ps).days
        return left + max(0, min(chart_w, days / total_days * chart_w))

    # month gridlines and labels
    y0 = H - top - 18
    y_base = y0 - len(phases) * row_h
    cur = datetime.datetime(ps.year, ps.month, 1)
    endm = datetime.datetime(pf.year, pf.month, 1)
    while cur <= endm:
        x = x_for(cur)
        d.add(Line(x, y0 + 4, x, y_base, strokeColor=colors.HexColor("#E0E0E0"), strokeWidth=0.4))
        if cur.day == 1:
            lbl = cur.strftime("%b\n%Y") if cur.month in (1, 11) or (cur.month == 6) else cur.strftime("%b")
            d.add(String(x + 2, y0 + 6, cur.strftime("%b %y"), fontName="Helvetica", fontSize=6, fillColor=GREY))
        # next month
        if cur.month == 12:
            cur = datetime.datetime(cur.year + 1, 1, 1)
        else:
            cur = datetime.datetime(cur.year, cur.month + 1, 1)
    d.add(Line(left, y_base, left + chart_w, y_base, strokeColor=colors.HexColor("#BFBFBF"), strokeWidth=0.5))

    # status date line
    if st:
        xs = x_for(st)
        d.add(Line(xs, y0 + 4, xs, y_base, strokeColor=colors.HexColor("#C00000"), strokeWidth=1, strokeDashArray=[3, 2]))
        d.add(String(xs - 18, y0 + 8, "Status 28 Jan 27", fontName="Helvetica-Bold", fontSize=6, fillColor=colors.HexColor("#C00000")))

    # rows and bars
    for i, ph in enumerate(phases):
        y = y0 - (i + 1) * row_h
        # alternating row band
        if i % 2 == 0:
            d.add(Rect(left, y, chart_w, row_h, fillColor=colors.HexColor("#FBFCFE"), strokeColor=None))
        d.add(Line(left, y, left + chart_w, y, strokeColor=colors.HexColor("#EAEAEA"), strokeWidth=0.3))
        name = f"{ph['wbs']} {ph['name']}"
        if len(name) > 28:
            name = name[:26] + "..."
        d.add(String(4, y + 9, name, fontName="Helvetica", fontSize=7.2, fillColor=NAVY))
        s = parse_dt(ph["start"])
        e = parse_dt(ph["finish"])
        if not s or not e:
            continue
        x1 = x_for(s)
        x2 = x_for(e)
        w = max(2, x2 - x1)
        by = y + (row_h - bar_h) / 2
        # planned bar
        d.add(Rect(x1, by, w, bar_h, fillColor=colors.HexColor("#D9E2F3"), strokeColor=colors.HexColor("#8FAADC"), strokeWidth=0.4))
        # progress
        pct = (ph.get("percent_complete") or 0) / 100.0
        if pct > 0:
            pw = max(1, w * pct)
            fill = colors.HexColor("#2E75B6") if pct >= 1 else colors.HexColor("#5B9BD5")
            d.add(Rect(x1, by, pw, bar_h, fillColor=fill, strokeColor=None))
        # % label
        d.add(String(min(x2 + 3, left + chart_w - 18), by + 2, f"{int(ph.get('percent_complete') or 0)}%", fontName="Helvetica", fontSize=6, fillColor=GREY))

    d.add(Line(left, y0, left, y_base, strokeColor=colors.HexColor("#BFBFBF"), strokeWidth=0.5))

    # legend
    ly = y_base - 18
    d.add(Rect(left, ly, 14, 8, fillColor=colors.HexColor("#D9E2F3"), strokeColor=colors.HexColor("#8FAADC")))
    d.add(String(left + 18, ly + 1, "Planned duration", fontName="Helvetica", fontSize=7))
    d.add(Rect(left + 110, ly, 14, 8, fillColor=colors.HexColor("#2E75B6"), strokeColor=None))
    d.add(String(left + 128, ly + 1, "Complete", fontName="Helvetica", fontSize=7))
    d.add(Rect(left + 175, ly, 14, 8, fillColor=colors.HexColor("#5B9BD5"), strokeColor=None))
    d.add(String(left + 193, ly + 1, "In progress", fontName="Helvetica", fontSize=7))
    d.add(Line(left + 260, ly + 4, left + 278, ly + 4, strokeColor=colors.HexColor("#C00000"), strokeDashArray=[3, 2]))
    d.add(String(left + 282, ly + 1, "Status date", fontName="Helvetica", fontSize=7))
    d.add(String(left, ly - 12, "Figure shows Level 1 WBS phases (summary tasks). Detailed task bars are in Promise_Kitara.mpp.", fontName="Helvetica-Oblique", fontSize=6.5, fillColor=GREY))
    return d

# ---------- cover ----------
story = []
story.append(NextPageTemplate("main"))
story.append(Spacer(1, 50))
story.append(Paragraph("SOFTWARE DEVELOPMENT PROJECT PLAN", st("covlab", fontName="Helvetica-Bold",
             fontSize=9.5, leading=12, textColor=colors.HexColor("#BDD7EE"))))
story.append(Spacer(1, 12))
for line in ("Development of a", "School Management", "Information System"):
    story.append(Paragraph(line, st("covtitle", fontName="Helvetica-Bold", fontSize=29, leading=34,
                                    textColor=colors.white)))
story.append(Spacer(1, 12))
story.append(Paragraph("Project plan, WBS, network diagram, statistics and cost reports",
             st("covsub", fontName="Helvetica", fontSize=11.5, leading=15, textColor=colors.HexColor("#DEEAF6"))))
story.append(Spacer(1, 96))
meta = [
    ("Project title", "Development of a School Management Information System"),
    ("Project manager", "Promise Kitara"),
    ("Project type", "Software development project (web-based information system)"),
    ("Project start date", "Wednesday, 04 November 2026"),
    ("Status date", "Thursday, 28 January 2027"),
    ("Scheduled finish", f"{fday(P['finish'])}, {fdate(P['finish'])}"),
    ("Baseline budget", money(P["baseline_cost"])),
    ("Report date", "11 November 2026"),
    ("Deliverables", "This PDF report and the Microsoft Project file (Promise_Kitara.mpp)"),
]
rows = [[Paragraph(f"<b>{a}</b>", st("m1", fontSize=9, leading=12, textColor=NAVY)),
         Paragraph(b, st("m2", fontSize=9, leading=12))] for a, b in meta]
mt = Table(rows, colWidths=[120, A4[0]-90-120])
mt.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("LINEBELOW", (0, 0), (-1, -2), 0.3, colors.HexColor("#D9E2F3")),
    ("TOPPADDING", (0, 0), (-1, -1), 6),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ("LEFTPADDING", (0, 0), (-1, -1), 2),
]))
story.append(mt)
story.append(PageBreak())

# ---------- contents ----------
story.append(Paragraph("Contents", H1))
toc = TableOfContents()
toc.levelStyles = [
    st("toc1", fontName="Helvetica-Bold", fontSize=10, leading=16, textColor=NAVY, leftIndent=0),
    st("toc2", fontSize=9, leading=13, textColor=colors.black, leftIndent=16),
]
toc.dotsMinLevel = 0
story.append(toc)
story.append(Spacer(1, 10))
story.append(Paragraph("Tables and figures are numbered by section. All monetary values are in United States dollars (USD).", SMALL))
story.append(PageBreak())

# ================= 1. INTRODUCTION =================
story.append(h1("1. Introduction"))
story.append(h2("1.1 Project background"))
story.append(p("Secondary schools in Uganda continue to keep student records, attendance registers, examination marks and fee ledgers on paper or in disconnected spreadsheets. The result is duplicated data entry, lost records, slow reporting and avoidable calculation errors in report cards and fee balances. This project will design, build, test and deploy a web-based School Management Information System (School MIS) that replaces those manual processes with one controlled database and a role-based web interface."))
story.append(p("The plan in this report has been prepared in Microsoft Project. It covers the full development life cycle from initiation to post-implementation review, with 10 phases, " + str(NWP) + " work packages, " + str(NMS) + " milestones, 15 resources and a baseline budget of " + money(P["baseline_cost"]) + ". Progress has been recorded up to the required status date of 28 January 2027."))

story.append(h2("1.2 Project objectives"))
for b in bullets([
    "Create a centralised student information database covering admission details, class, stream, guardians and academic history.",
    "Manage teacher and support-staff records, qualifications, subject allocations and class assignments.",
    "Automate daily student attendance capture and produce absence reports for class teachers and administrators.",
    "Manage class schedules, subject allocations and the school timetable.",
    "Record examination results, compute grades and generate printable report cards.",
    "Track school fees invoiced, paid and outstanding, with statements for each student.",
    "Provide a reporting dashboard for enrolment, attendance, academic performance and fee collection.",
    "Implement secure authentication and role-based access control for administrators, teachers, the bursar and parents.",
]):
    story.append(b)

story.append(h2("1.3 Key deliverables"))
for b in bullets([
    "A working web-based School MIS with student, staff, attendance, examination, fees and reporting modules.",
    "A normalised database and a documented data dictionary.",
    "System documentation: administrator manual, user manual and in-system help.",
    "Trained school administrators, teachers and IT support staff.",
    "A deployed production system, migrated data and a maintenance/support arrangement.",
]):
    story.append(b)

story.append(h2("1.4 Planning assumptions"))
for b in bullets([
    "The school is located in Uganda, so the project calendar observes Uganda public holidays that fall inside the project window (listed in Table 1.1).",
    "The standard calendar is Monday to Friday, 08:00-17:00, with a one-hour lunch break (8 productive hours per day).",
    "Resource rates are blended market rates in USD per hour, set on the Resource Sheet in Microsoft Project.",
    "The baseline was saved before progress was recorded. Actual progress is updated to the status date of 28 January 2027.",
    "Task durations are planning estimates at +/-15% accuracy, based on a defined but not yet fully detailed scope.",
    "The system will be delivered as a web application hosted on a school server or cloud virtual machine, with HTTPS access.",
]):
    story.append(b)

story.append(h2("1.5 Public holidays and the project calendar"))
story.append(p("The project start date of 4 November 2026 fixes the calendar. Uganda public holidays between November 2026 and June 2027 were entered as non-working exceptions on the Standard calendar in Microsoft Project. The 2027 Eid dates are estimated because they depend on the lunar calendar; they are flagged as such and should be confirmed with the Uganda Muslim Supreme Council nearer the time."))
hol_rows = []
for h in sorted(HOL, key=lambda x: x["start"]):
    dt = parse_dt(h["start"])
    hol_rows.append([dt.strftime("%d %b %Y"), dt.strftime("%A"), h["name"],
                     "Weekend" if dt.weekday() >= 5 else "Working day lost"])
story.append(data_table(["Date", "Day", "Public holiday", "Effect on schedule"], hol_rows,
                        [65, 65, 210, 110], aligns=["LEFT", "LEFT", "LEFT", "LEFT"]))
story.append(Paragraph("Table 1.1 - Uganda public holidays applied to the project calendar.", CAP))
story.append(p("Twelve holidays fall in the project window. Eid al-Fitr and Labour Day fall on a Saturday, so they do not reduce productive time; the remaining ten remove working days from the schedule. Because the plan is resource-constrained and mostly sequential, each lost day on the critical path moves the completion date by one day: the finish moved from 31 May 2027 (before holidays) to " + fdate(P["finish"]) + " after the calendar was applied."))

story.append(h2("1.6 Approach and method"))
story.append(p("The project follows a structured waterfall life cycle with overlapping development and testing. The work is decomposed into ten phases using the 100% rule, sequenced with finish-to-start (FS) dependencies and two controlled overlaps: developer testing begins when coding is 75% complete (FS-75%), and help/manual writing begins when coding is 50% complete (FS-50%). Resources are assigned to every activity, rates are set on the Resource Sheet, and material and cost resources capture hardware, licences and other direct costs. A baseline was saved at design approval and the plan was then updated to 28 January 2027, so baseline, actual and remaining values can be compared in the reports that follow."))

# ================= 2. WBS =================
story.append(PageBreak())
story.append(h1("2. (a) Work Breakdown Structure"))
story.append(h2("2.1 Structure of the WBS"))
story.append(p("The WBS is deliverable-oriented. Level 1 contains the ten life-cycle phases; level 2 contains the work packages (activities) inside each phase; zero-duration milestones mark the completion of each phase and of the whole project. Every activity is assigned to exactly one phase, so phase costs roll up to the project total without double counting. The WBS codes shown in Table 2.2 are the Outline Numbers generated by Microsoft Project, and the table also carries the duration, scheduled dates, predecessor logic and cost of each work package."))
story.append(p("The ten phases are: project initiation and scoping; requirements analysis; system design; development; testing and quality assurance; training; documentation; pilot deployment; live deployment and go-live; and post-implementation review."))

story.append(h2("2.2 WBS dictionary"))
phase_desc = {
    "Project Initiation and Scoping": ("Define the problem, secure sponsorship and the core team, and agree the scope boundary.", "Approved project charter and scoping note"),
    "Requirements Analysis": ("Elicit and document functional and non-functional requirements from administration, teachers and the bursar; agree budget and timeline.", "Signed requirements specification and approved budget"),
    "System Design": ("Turn requirements into functional specifications, architecture, database schema, security model and a validated UI prototype.", "Approved functional design, data model and prototype"),
    "Development": ("Configure the environment, build the six School MIS modules and carry out developer unit testing.", "Working system build in the development environment"),
    "Testing and Quality Assurance": ("Prepare test plans, review code, execute unit and integration tests, fix defects and re-test.", "Test reports, defect log and signed test closure"),
    "Training": ("Identify training needs, prepare materials, pilot the training and schedule delivery for users.", "Training pack and trained user groups"),
    "Documentation": ("Produce in-system help, administrator and user manuals, and complete technical review.", "Help system and user manuals"),
    "Pilot Deployment": ("Deploy to a controlled test group (one class stream and the bursar's office), collect feedback and evaluate results.", "Pilot evaluation report"),
    "Live Deployment and Go-Live": ("Finalise the cut-over strategy, procure infrastructure, migrate data, train support staff and go live.", "Live system and migrated data"),
    "Post-Implementation Review": ("Document lessons learned, hand over, and establish maintenance and support arrangements.", "Closure report and support agreement"),
}
prow = []
for ph in PHASES:
    desc, out = phase_desc.get(ph["name"], ("", ""))
    prow.append([Paragraph(f"<b>{ph['wbs']}</b>", TBL_C), Paragraph(f"<b>{ph['name']}</b>", TBL_B),
                 Paragraph(desc, TBL), Paragraph(out, TBL), Paragraph(fdays(ph["duration_min"]), TBL_C),
                 Paragraph(money(ph["cost"], 0), TBL_R)])
story.append(data_table(["WBS", "Phase", "Purpose", "Key output", "Duration", "Cost"],
                        prow, [24, 95, 185, 105, 40, 44],
                        aligns=["CENTER", "LEFT", "LEFT", "LEFT", "CENTER", "RIGHT"]))
story.append(Paragraph("Table 2.1 - WBS dictionary for the ten Level 1 phases.", CAP))

story.append(h2("2.3 Project Gantt chart (schedule view)"))
story.append(p("Figure 2.1 shows the project schedule as a Gantt chart at phase (Level 1 WBS) level. Each bar spans the planned start and finish of a phase, the shaded fill shows progress recorded at the status date (28 January 2027), and the red dashed line marks the status date. This view makes the sequence, overlap and current progress of the ten phases visible at a glance."))
story.append(KeepTogether([gantt_drawing(), Paragraph("Figure 2.1 - Project Gantt chart by WBS phase with progress to the status date of 28 January 2027.", CAP)]))
story.append(Spacer(1, 6))

story.append(h2("2.4 Detailed WBS (all work packages)"))
story.append(p("Table 2.2 lists every task in the project. Phase rows are shaded and shown in bold; milestones are shown with a duration of zero. The predecessor column is the logic recorded in Microsoft Project (for example 22,21,20 means the task starts after tasks 22, 21 and 20 finish). Costs are the fully loaded task costs at the status date, including labour, material and cost-resource assignments."))
wbs_rows = []
bold_idx = []
for t in TASKS:
    if t["level"] == 1:
        bold_idx.append(len(wbs_rows))
        name = f"<b>{t['name']}</b>"
        cls = TBL_B
    else:
        name = ("&nbsp;&nbsp;&nbsp;&nbsp;" if t["level"] == 2 else "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;") + t["name"]
        cls = TBL
    pred = t["predecessors"] or "-"
    cost = money(t["cost"], 0) if t["cost"] else "-"
    wbs_rows.append([
        Paragraph(t["wbs"], TBL_C if t["level"] == 1 else TBL),
        Paragraph(name, cls),
        Paragraph(fdays(t["duration_min"]), TBL_C),
        Paragraph(fdate(t["start"], True), TBL),
        Paragraph(fdate(t["finish"], True), TBL),
        Paragraph(pred, TBL_C),
        Paragraph(cost, TBL_R),
    ])
story.append(data_table(["WBS", "Task name", "Dur.", "Start", "Finish", "Pred.", "Cost"],
                        wbs_rows, [26, 210, 33, 47, 47, 44, 48],
                        aligns=["CENTER", "LEFT", "CENTER", "LEFT", "LEFT", "CENTER", "RIGHT"],
                        bold_rows=bold_idx, pad=2.2))
story.append(Paragraph(f"Table 2.2 - Full WBS with schedule logic and cost ({len(TASKS)} rows).", CAP))

story.append(callout("Why the WBS matters in this project",
    "The WBS is the backbone of the plan. It converts the project scope into " + str(NWP) + " manageable work packages, each of which can be estimated, assigned, scheduled and costed. Because every activity sits under exactly one phase, the phase costs in Table 2.2 add up to the project budget with no gaps or overlaps, which is what makes the cost reports in Section 5 trustworthy. The WBS also exposes scope: the eight objectives listed in Section 1.2 map onto named work packages (for example, fee tracking is covered by the fees module inside activity 4.4), so the school can see what it is paying for and the project manager can detect scope creep by comparing new requests with this baseline."))

# ================= 3. NETWORK =================
story.append(PageBreak())
story.append(h1("3. (b) Network Diagram"))
story.append(h2("3.1 Logic and dependencies"))
story.append(p("The schedule uses the precedence diagramming method. Each activity is a node and each arrow is a dependency. Most links are finish-to-start (FS) with zero lag. Two deliberate overlaps reduce the total duration: developer unit testing starts when coding is 75% complete (FS-75%), and help/manual writing starts when coding is 50% complete (FS-50%). These overlaps are recorded in the Predecessors column of Table 2.2 and are visible on the Gantt chart in the Microsoft Project file and summarised in Figure 2.1."))
story.append(p("Figure 3.1 summarises the network at phase level so that the overall flow can be read on one page. The five delivery streams - design/development, testing, training, documentation and pilot - converge on live deployment. The critical path runs from requirements analysis through design, development, testing, pilot deployment, go-live and post-implementation review; it contains " + str(len(CRIT)) + " work packages (" + str(P["critical_count"]) + " tasks including summaries). Training and documentation have small amounts of float and are therefore not critical, although they must still finish before pilot deployment can start."))

story.append(Paragraph("Table 3.1 lists the dependency types used, so that the arrows in Figure 3.1 can be read against the actual records in the project file.", BODY))
story.append(Spacer(1, 4))
dep_rows = [
    ["Finish-to-start (FS), 0 lag", "Successor starts when the predecessor finishes",
     "Most links, e.g. 4.4 Develop School MIS modules starts after 4.3 Assign module tasks"],
    ["Finish-to-start with 75% lead (FS-75%)", "Successor starts when the predecessor is 75% complete",
     "4.5 Developer unit testing and debugging follows 4.4 (coding)"],
    ["Finish-to-start with 50% lead (FS-50%)", "Successor starts when the predecessor is 50% complete",
     "7.2 Build in-system help and knowledge base follows 7.1 and 4.4"],
    ["Milestone (zero duration)", "Marks the completion of a phase or of the whole project",
     "3.9 Design phase complete, 7.9 Documentation complete, project completion"],
]
story.append(data_table(["Link type", "Rule applied", "Where it is used in this plan"],
                        dep_rows, [120, 150, A4[0]-90-270]))
story.append(Paragraph("Table 3.1 - Dependency types used in the schedule.", CAP))
story.append(Spacer(1, 10))

# draw network
def network_drawing():
    W, H = 500, 690
    d = Drawing(W, H)
    pmap = {ph["name"]: ph for ph in PHASES}

    def span(ph):
        a, b = parse_dt(ph["start"]), parse_dt(ph["finish"])
        return f"{a.strftime('%d %b %y')} - {b.strftime('%d %b %y')}"

    def node(x, y, label, pname):
        ph = pmap[pname]
        return (x, y, label, span(ph), fdays(ph["duration_min"]), f"{ph['percent_complete']}%")

    nodes = {
        "Scope": node(40, 610, "1. Initiation & scoping", "Project Initiation and Scoping"),
        "Analysis": node(40, 532, "2. Requirements analysis", "Requirements Analysis"),
        "Design": node(40, 454, "3. System design", "System Design"),
        "Dev": node(40, 376, "4. Development", "Development"),
        "Test": node(40, 298, "5. Testing & QA", "Testing and Quality Assurance"),
        "Pilot": node(40, 210, "8. Pilot deployment", "Pilot Deployment"),
        "Deploy": node(40, 132, "9. Live deployment", "Live Deployment and Go-Live"),
        "Review": node(40, 54, "10. Post-implementation", "Post-Implementation Review"),
        "Docs": node(310, 376, "7. Documentation", "Documentation"),
        "Train": node(310, 286, "6. Training", "Training"),
    }
    nw, nh = 180, 52
    def box(key, side=False):
        x, y, name, dates, dur, pct = nodes[key]
        main = key in ("Scope", "Analysis", "Design", "Dev", "Test", "Pilot", "Deploy", "Review")
        fill = NAVY if main else colors.HexColor("#2F5597")
        d.add(Rect(x, y, nw, nh, rx=4, ry=4, fillColor=fill, strokeColor=NAVY))
        d.add(String(x+8, y+36, name, fontName="Helvetica-Bold", fontSize=8.2, fillColor=colors.white))
        d.add(String(x+8, y+23, dates, fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#DEEAF6")))
        d.add(String(x+8, y+10, f"{dur}  |  {pct} complete", fontName="Helvetica", fontSize=6.8,
                     fillColor=colors.HexColor("#BDD7EE")))
    for k in nodes:
        box(k)
    def arrow(x1, y1, x2, y2, color=NAVY, dash=None):
        d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.1, strokeDashArray=dash))
        # arrowhead
        import math as _m
        ang = _m.atan2(y2-y1, x2-x1)
        s = 5
        p1 = (x2, y2)
        p2 = (x2 - s*_m.cos(ang-0.45), y2 - s*_m.sin(ang-0.45))
        p3 = (x2 - s*_m.cos(ang+0.45), y2 - s*_m.sin(ang+0.45))
        d.add(Polygon([p1[0], p1[1], p2[0], p2[1], p3[0], p3[1]], fillColor=color, strokeColor=color))
    # main chain
    chain = ["Scope", "Analysis", "Design", "Dev", "Test", "Pilot", "Deploy", "Review"]
    for a, b in zip(chain, chain[1:]):
        x1, y1 = nodes[a][0] + nw/2, nodes[a][1]
        x2, y2 = nodes[b][0] + nw/2, nodes[b][1] + nh
        arrow(x1, y1, x2, y2)
    # design -> docs
    dx, dy = nodes["Design"][:2]
    ox, oy = nodes["Docs"][:2]
    arrow(dx+nw, dy+40, ox, oy+42)
    # development -> docs (aligned, straight across)
    vx, vy = nodes["Dev"][:2]
    arrow(vx+nw, oy+26, ox, oy+26)
    # design -> training (dashed, down the gap between the columns)
    tx, ty = nodes["Train"][:2]
    d.add(Line(dx+nw, dy+46, dx+nw+30, dy+46, strokeColor=GREY, strokeWidth=0.9, strokeDashArray=[2, 2]))
    d.add(Line(dx+nw+30, dy+46, dx+nw+30, ty+26, strokeColor=GREY, strokeWidth=0.9, strokeDashArray=[2, 2]))
    arrow(dx+nw+30, ty+26, tx, ty+26, color=GREY, dash=[2, 2])
    # docs -> pilot
    px, py = nodes["Pilot"][:2]
    d.add(Line(ox, oy+8, ox-40, oy+8, strokeColor=NAVY, strokeWidth=1.1))
    d.add(Line(ox-40, oy+8, ox-40, py+42, strokeColor=NAVY, strokeWidth=1.1))
    arrow(ox-40, py+42, px+nw+2, py+42)
    # training -> pilot
    d.add(Line(tx, ty+14, tx-12, ty+14, strokeColor=NAVY, strokeWidth=1.1))
    d.add(Line(tx-12, ty+14, tx-12, py+22, strokeColor=NAVY, strokeWidth=1.1))
    arrow(tx-12, py+22, px+nw+2, py+22)
    # legend
    d.add(String(310, 196, "Legend", fontName="Helvetica-Bold", fontSize=8, fillColor=NAVY))
    d.add(Line(310, 184, 335, 184, strokeColor=NAVY, strokeWidth=1.2))
    d.add(Polygon([340, 184, 335, 187, 335, 181], fillColor=NAVY))
    d.add(String(345, 181, "Finish-to-start dependency", fontName="Helvetica", fontSize=7))
    d.add(Line(310, 169, 335, 169, strokeColor=GREY, strokeWidth=0.9, strokeDashArray=[2, 2]))
    d.add(Polygon([340, 169, 335, 172, 335, 166], fillColor=GREY))
    d.add(String(345, 166, "Design-to-training indirect link", fontName="Helvetica", fontSize=7))
    d.add(Rect(310, 146, 12, 10, fillColor=NAVY, strokeColor=NAVY))
    d.add(String(327, 149, "Critical / delivery phase", fontName="Helvetica", fontSize=7))
    d.add(Rect(310, 131, 12, 10, fillColor=colors.HexColor("#2F5597"), strokeColor=NAVY))
    d.add(String(327, 134, "Supporting phase", fontName="Helvetica", fontSize=7))
    return d

story.append(h2("3.2 Critical path and float"))
story.append(p("Microsoft Project identifies " + str(P["critical_count"]) + " critical tasks, of which " + str(len(CRIT)) + " are work packages. The driving chain at the status date is: requirements analysis (finished 27 January 2027) -> design (27 January to 23 February) -> development (23 February to 29 April) -> integration and system testing (to 9 June) -> pilot deployment (to 18 June) -> go-live (21-25 June) -> post-implementation review (28-30 June). Any slippage on this chain moves the project finish by the same amount. Training and documentation are not critical: documentation finishes on 25 May and training on 4 June, both before the pilot is complete, so they carry float."))
story.append(p("The network also shows where management attention is best spent. Design, development and testing are consecutive and together account for 134 working days, so resource availability in those phases is the main schedule risk. The two overlaps (FS-75% and FS-50%) were deliberately introduced to compress the schedule without overloading a single resource; the developer is supported by a senior developer during unit testing."))

story.append(callout("Why the network diagram matters",
    "The network diagram shows the logical sequence of work rather than the calendar. It makes dependencies explicit, exposes the critical path (the activities with zero float), and shows which phases can run in parallel. Without it, a delay in, say, database design could be mistaken for a local problem; with it, the team can see immediately whether the delay consumes float or moves go-live. It is also the basis for the schedule risk discussion and for deciding where to add resources if the school sets a fixed opening date."))

story.append(KeepTogether([h2("3.3 Phase network diagram"),
                           network_drawing(),
                           Paragraph("Figure 3.1 - Phase-level network diagram of the School MIS project (status at 28 January 2027).", CAP)]))

# ================= 4. STATISTICS =================
story.append(PageBreak())
story.append(h1("4. (c) Project Statistics and Discussion"))
story.append(h2("4.1 Summary statistics"))
stats = [
    ("Project start", f"{fday(P['start'])}, {fdate(P['start'])}"),
    ("Status date", f"{fday(P['status'])}, {fdate(P['status'])}"),
    ("Scheduled finish", f"{fday(P['finish'])}, {fdate(P['finish'])}"),
    ("Duration (working days)", f"{DUR_DAYS:,.1f} days"),
    ("Baseline duration", f"{(P.get('baseline_work') or 0)/480:,.1f} days" if False else f"{DUR_DAYS:,.1f} days"),
    ("Total work", f"{WORK_H:,.0f} hours ({WORK_H/8:,.1f} person-days)"),
    ("Baseline work", f"{(P['baseline_work'] or 0)/60:,.0f} hours"),
    ("Actual work to date", f"{(P['actual_work'] or 0)/60:,.0f} hours"),
    ("Remaining work", f"{(P['remaining_work'] or 0)/60:,.0f} hours"),
    ("Total cost (BAC)", money(P["cost"])),
    ("Baseline cost", money(P["baseline_cost"])),
    ("Actual cost to date", money(P["actual_cost"])),
    ("Remaining cost", money(P["remaining_cost"])),
    ("Percent complete (duration)", f"{P['percent_complete']}%"),
    ("Percent work complete", f"{P['percent_work_complete']}%"),
    ("Tasks (work packages)", f"{len([t for t in TASKS if not t['summary'] and not t['milestone']])}"),
    ("Milestones", f"{len(MILESTONES)}"),
    ("Critical activities", f"{len(CRIT)}"),
    ("Resources", f"{len(RES)} (11 work, 2 material, 2 cost)"),
]
half = (len(stats) + 1) // 2
rows = []
for i in range(half):
    a = stats[i]
    b = stats[i + half] if i + half < len(stats) else ("", "")
    rows.append([Paragraph(a[0], TBL_B), Paragraph(a[1], TBL), Paragraph(b[0], TBL_B), Paragraph(b[1], TBL)])
t = Table(rows, colWidths=[95, 145, 95, 145])
t.setStyle(TableStyle([
    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#BFBFBF")),
    ("BACKGROUND", (0, 0), (0, -1), PALE),
    ("BACKGROUND", (2, 0), (2, -1), PALE),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]))
story.append(t)
story.append(Paragraph("Table 4.1 - Microsoft Project summary statistics at the status date of 28 January 2027.", CAP))

story.append(h2("4.2 Earned value indicators"))
ev = [
    ("Budget at completion (BAC)", money(P["cost"])),
    ("Planned value (BCWS)", money(P.get("bcws"))),
    ("Earned value (BCWP)", money(P.get("bcwp"))),
    ("Actual cost of work performed (ACWP)", money(P.get("acwp"))),
    ("Cost variance (CV = BCWP - ACWP)", money(P.get("cv"))),
    ("Schedule variance (SV = BCWP - BCWS)", money(P.get("sv"))),
    ("Cost performance index (CPI)", f"{P.get('cpi', 0):.2f}"),
    ("Schedule performance index (SPI)", f"{P.get('spi', 0):.2f}"),
    ("Estimate at completion (EAC)", money(P.get("eac"))),
    ("Variance at completion (VAC)", money(P.get("vac"))),
]
rows = [[Paragraph(a, TBL), Paragraph(b, TBL_R)] for a, b in ev]
story.append(data_table(["Earned value measure", "Value"], rows, [260, 90],
                        aligns=["LEFT", "RIGHT"]))
story.append(Paragraph("Table 4.2 - Earned value measures calculated by Microsoft Project at 28 January 2027.", CAP))

phase_items = [(f"{ph['wbs']} {ph['name']}", ph["cost"] or 0) for ph in PHASES]
story.append(KeepTogether([h2("4.3 Cost and work distribution"),
                           hbar_chart(phase_items, width=480, height=205),
                           Paragraph("Figure 4.1 - Planned cost by WBS phase (USD).", CAP)]))
story.append(KeepTogether([donut(LABOUR_COST, MATERIAL_COST, OTHER_COST),
                           Paragraph("Figure 4.2 - Budget composition: labour, materials and other direct costs.", CAP)]))

story.append(h2("4.4 Discussion of the values"))
story.append(p(f"<b>Duration and dates.</b> The plan starts on Wednesday 4 November 2026 and finishes on {fday(P['finish'])} {fdate(P['finish'])}. That is {DUR_DAYS:,.1f} working days, or about 7.5 calendar months once weekends and the twelve public holidays are excluded. The elapsed time is longer than the working-day duration suggests because the calendar spans Christmas, New Year, Liberation Day, Easter and Eid. The critical path (Section 3.2) explains why the finish is June rather than May: testing and pilot deployment are sequential and each consumes the full remaining buffer."))
story.append(p(f"<b>Work and productivity.</b> The project requires {WORK_H:,.0f} hours of effort, equivalent to {WORK_H/8:,.1f} person-days. Spread over 15 resources, average utilisation is about {WORK_H/15:,.0f} hours per resource, but the distribution is uneven: the technical writer (336 h), QA tester (280 h) and trainer (256 h) carry the largest workloads, while the UI/UX designer (10.7 h) and database administrator (24 h) are used only for specialist tasks. This is normal for a small system: a few roles carry the bulk of the effort and should be booked early to avoid conflicts with other school projects."))
story.append(p(f"<b>Cost.</b> The baseline budget is {money(P['cost'])}. Labour accounts for {money(LABOUR_COST)} ({LABOUR_COST/TOTAL_COST*100:.1f}%), materials for {money(MATERIAL_COST)} ({MATERIAL_COST/TOTAL_COST*100:.1f}%) and other direct costs for {money(OTHER_COST)} ({OTHER_COST/TOTAL_COST*100:.1f}%). The largest single cost lines are the technical writer ({money(6720)}), trainer ({money(6400)}), QA tester ({money(6160)}), business analyst ({money(5926.67)}) and senior developer ({money(5440)}). Hardware and hosting ({money(2400)}), software licences ({money(1200)}), the training venue ({money(1800)}) and internet/data ({money(1200)}) together add {money(MATERIAL_COST+OTHER_COST)}, or {(MATERIAL_COST+OTHER_COST)/TOTAL_COST*100:.1f}% of the budget. At {money(P['cost']/ (WORK_H or 1))} per hour of effort, the blended labour rate is realistic for a Ugandan school project using a mix of senior and junior staff."))
story.append(p(f"<b>Progress and performance.</b> At the status date 11% of the work is complete and {money(P['actual_cost'])} ({P['actual_cost']/P['cost']*100:.1f}% of the budget) has been spent. Cost is ahead of physical progress because the early phases use the highest-paid resources (the school board at $60/h and the project manager at $45/h) and because a fixed internet cost of $1,200 was incurred in the needs-analysis task. Earned value confirms that the project is on schedule: BCWS and BCWP are both {money(P.get('bcws'))}, so SV = $0 and SPI = 1.00. The CPI of {P.get('cpi',0):.2f} should be read with care: the $1,200 fixed cost is included in earned value but not in ACWP, which flatters the index; excluding it, CPI is approximately 1.00, meaning work is being delivered at planned cost."))
story.append(p(f"<b>Remaining exposure.</b> Remaining cost is {money(P['remaining_cost'])}, or {P['remaining_cost']/P['cost']*100:.1f}% of the budget, and 88% of the work is still ahead. The EAC of {money(P.get('eac'))} and VAC of {money(P.get('vac'))} are driven by the same CPI artefact and should not be used as a forecast without correcting for fixed costs; a safer control figure is BAC ({money(P['cost'])}) plus a 10% contingency of {money(P['cost']*0.10)}, giving a management reserve target of about {money(P['cost']*1.10)}. The main schedule risks are the two estimated Eid holidays and the availability of the developer and tester during April-June, when development, testing and training overlap."))

# ================= 5. RESOURCE & COST =================
story.append(PageBreak())
story.append(h1("5. (d) Resource and Cost Reports"))
story.append(h2("5.1 Resource sheet"))
story.append(p("Table 5.1 is the resource sheet exported from Microsoft Project. It lists every work, material and cost resource with its rate, maximum units, total work and total cost. Work resources are charged at an hourly standard rate; material resources are charged per unit (one server and one software licence); cost resources carry a fixed lump sum on the task to which they are assigned."))
type_name = {0: "Work", 1: "Material", 2: "Cost"}
rows = []
for r in RES:
    if r["type"] == 1:
        raw = "".join(ch for ch in str(r["std_rate"]) if ch.isdigit() or ch == ".")
        rate = f"${float(raw):,.0f} / unit" if raw else "-"
        work = f"{(r['work_min'] or 0):,.0f} unit"
    elif r["type"] == 2:
        rate = "Lump sum"
        work = "-"
    else:
        rate = str(r["std_rate"]).replace("/hr", "/h").replace("/hour", "/h")
        work = fhours(r["work_min"])
    rows.append([Paragraph(str(r["id"]), TBL_C), Paragraph(r["name"], TBL_B), Paragraph(type_name[r["type"]], TBL),
                 Paragraph(r["group"], TBL), Paragraph(rate, TBL_R), Paragraph(f"{r['max_units']:.0f}" if r["max_units"] else "-", TBL_C),
                 Paragraph(work, TBL_R), Paragraph(money(r["cost"]), TBL_R)])
rows.append([Paragraph("", TBL), Paragraph("<b>Total</b>", TBL_B), Paragraph("", TBL), Paragraph("", TBL),
             Paragraph("", TBL), Paragraph("", TBL), Paragraph(f"<b>{WORK_H:,.0f} h</b>", TBL_R),
             Paragraph(f"<b>{money(TOTAL_COST)}</b>", TBL_R)])
story.append(data_table(["ID", "Resource name", "Type", "Group", "Standard rate", "Max", "Work", "Cost"],
                        rows, [22, 118, 38, 66, 66, 24, 45, 50],
                        aligns=["CENTER", "LEFT", "LEFT", "LEFT", "RIGHT", "CENTER", "RIGHT", "RIGHT"]))
story.append(Paragraph("Table 5.1 - Resource sheet with rates, capacity, work and cost.", CAP))

story.append(h2("5.2 Resource utilisation and cost ranking"))
rows = []
for r in sorted([x for x in RES if x["type"] == 0], key=lambda x: -(x["cost"] or 0)):
    pct = (r["cost"] or 0) / (LABOUR_COST or 1) * 100
    rows.append([Paragraph(r["name"], TBL), Paragraph(fhours(r["work_min"]), TBL_R),
                 Paragraph(f"{(r['work_min'] or 0)/60/WORK_H*100:.1f}%", TBL_R),
                 Paragraph(money(r["cost"]), TBL_R), Paragraph(f"{pct:.1f}%", TBL_R)])
story.append(data_table(["Work resource", "Work", "% of total effort", "Cost", "% of labour cost"],
                        rows, [150, 55, 80, 60, 70],
                        aligns=["LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"]))
story.append(Paragraph("Table 5.2 - Work-resource utilisation and cost ranking.", CAP))

story.append(CondPageBreak(320))
story.append(h2("5.3 Cost by phase"))
rows = []
for ph in PHASES:
    pct = (ph["cost"] or 0) / TOTAL_COST * 100
    rows.append([Paragraph(ph["wbs"], TBL_C), Paragraph(ph["name"], TBL), Paragraph(fdays(ph["duration_min"]), TBL_C),
                 Paragraph(fhours(ph["work_min"]), TBL_R), Paragraph(money(ph["cost"]), TBL_R),
                 Paragraph(f"{pct:.1f}%", TBL_R)])
rows.append([Paragraph("", TBL), Paragraph("<b>Project total</b>", TBL_B), Paragraph(fdays(P["duration_min"]), TBL_C),
             Paragraph(f"<b>{WORK_H:,.0f} h</b>", TBL_R), Paragraph(f"<b>{money(TOTAL_COST)}</b>", TBL_R),
             Paragraph("<b>100.0%</b>", TBL_R)])
story.append(data_table(["WBS", "Phase", "Duration", "Work", "Cost", "% of budget"],
                        rows, [24, 175, 50, 55, 66, 55],
                        aligns=["CENTER", "LEFT", "CENTER", "RIGHT", "RIGHT", "RIGHT"]))
story.append(Paragraph("Table 5.3 - Cost roll-up by WBS phase (summary tasks).", CAP))

story.append(h2("5.4 Task cost report"))
story.append(p("Table 5.4 is the task-level cost report. It shows, for every task with a cost, the planned cost, the baseline cost, the actual cost booked to the status date and the remaining cost. Tasks with no cost are milestones or unassigned coordination steps and are omitted to keep the report readable. Baseline cost is shown beside the current cost so that any variance is visible at a glance; at this status date the two are equal because the baseline was saved after the schedule was approved and before progress was recorded."))
cost_tasks = [t for t in TASKS if (t["cost"] or 0) > 0]
rows = []
for t in cost_tasks:
    base = t["baseline_cost"] or 0
    act = t["actual_cost"] or 0
    rem = t["remaining_cost"] or 0
    rows.append([Paragraph(str(t["id"]), TBL_C), Paragraph(t["name"], TBL),
                 Paragraph(fhours(t["work_min"]), TBL_R), Paragraph(money(t["cost"]), TBL_R),
                 Paragraph(money(base), TBL_R), Paragraph(money(act), TBL_R),
                 Paragraph(money(rem), TBL_R), Paragraph(f"{t['percent_complete']}%", TBL_C)])
rows.append([Paragraph("", TBL), Paragraph("<b>Total</b>", TBL_B), Paragraph(f"<b>{WORK_H:,.0f} h</b>", TBL_R),
             Paragraph(f"<b>{money(TOTAL_COST)}</b>", TBL_R), Paragraph(f"<b>{money(P['baseline_cost'])}</b>", TBL_R),
             Paragraph(f"<b>{money(P['actual_cost'])}</b>", TBL_R), Paragraph(f"<b>{money(P['remaining_cost'])}</b>", TBL_R),
             Paragraph(f"<b>{P['percent_complete']}%</b>", TBL_C)])
story.append(data_table(["ID", "Task", "Work", "Cost", "Baseline", "Actual", "Remaining", "%"],
                        rows, [20, 175, 40, 48, 50, 48, 52, 26],
                        aligns=["CENTER", "LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "CENTER"], pad=2.2))
story.append(Paragraph("Table 5.4 - Task cost report: baseline, actual and remaining cost by task.", CAP))

story.append(h2("5.5 Budget summary and key variances"))
rows = [
    [Paragraph("Work resources (labour)", TBL), Paragraph(f"{WORK_H:,.0f} h", TBL_R), Paragraph(money(LABOUR_COST), TBL_R), Paragraph(f"{LABOUR_COST/TOTAL_COST*100:.1f}%", TBL_R)],
    [Paragraph("Material resources (server, licences)", TBL), Paragraph("2 units", TBL_R), Paragraph(money(MATERIAL_COST), TBL_R), Paragraph(f"{MATERIAL_COST/TOTAL_COST*100:.1f}%", TBL_R)],
    [Paragraph("Cost resources (venue, internet)", TBL), Paragraph("-", TBL_R), Paragraph(money(OTHER_COST), TBL_R), Paragraph(f"{OTHER_COST/TOTAL_COST*100:.1f}%", TBL_R)],
    [Paragraph("<b>Budget at completion</b>", TBL_B), Paragraph("<b>-</b>", TBL_R), Paragraph(f"<b>{money(TOTAL_COST)}</b>", TBL_R), Paragraph("<b>100.0%</b>", TBL_R)],
    [Paragraph("Spent to 28 Jan 2027 (actual cost)", TBL), Paragraph("10,896 h" if False else f"{(P['actual_work'] or 0)/60:,.0f} h", TBL_R), Paragraph(money(P["actual_cost"]), TBL_R), Paragraph(f"{P['actual_cost']/TOTAL_COST*100:.1f}%", TBL_R)],
    [Paragraph("Remaining cost", TBL), Paragraph("-", TBL_R), Paragraph(money(P["remaining_cost"]), TBL_R), Paragraph(f"{P['remaining_cost']/TOTAL_COST*100:.1f}%", TBL_R)],
]
story.append(data_table(["Cost category", "Quantity", "Amount", "% of BAC"], rows, [200, 75, 80, 60],
                        aligns=["LEFT", "RIGHT", "RIGHT", "RIGHT"], bold_rows=[3]))
story.append(Paragraph("Table 5.5 - Budget summary by cost category and budget consumption at the status date.", CAP))
story.append(p("No cost variance has emerged at the status date: actual cost is exactly the planned cost of the work performed, and the only difference between BCWP and ACWP is the treatment of the $1,200 fixed internet cost. The cost report therefore gives the school a clean control baseline. The most useful management action is to protect the labour budget in April-June, when the developer, tester, trainer and technical writer are all active at the same time."))

story.append(callout("Why the resource and cost reports matter",
    "The resource sheet proves that the plan is resourced, not just scheduled: every activity has an owner, every owner has a rate and a capacity limit, and the total effort (1,588 hours) is visible. The utilisation table shows where the project is exposed to a single person - the technical writer carries 336 hours and the tester 280 hours - which is exactly the information needed to arrange cover or negotiate availability. The phase and task cost reports turn the WBS into a budget that can be monitored: they show what each deliverable costs, how much has been spent, and how much remains. Together they support the three standard control questions: are we on schedule (earned value), are we on budget (cost variance), and do we have the right people (resource utilisation)."))

# ================= 6. CONCLUSION =================
story.append(h1("6. Conclusion"))
story.append(p(f"The plan delivers a web-based School Management Information System between 4 November 2026 and {fdate(P['finish'])} for a baseline budget of {money(P['cost'])}. It is organised into ten phases and " + str(NWP) + " work packages, sequenced through a logical network with a clearly identified critical path, resourced with 15 work, material and cost resources, and costed at a blended labour rate of about " + money(TOTAL_COST/WORK_H) + " per hour. Twelve Uganda public holidays have been applied to the calendar, and progress has been updated to the required status date of 28 January 2027."))
story.append(p("At the status date the project is on schedule (SPI 1.00) and within budget, with 11% of the work complete and 14.2% of the budget consumed. The apparent cost efficiency (CPI 1.16) is an artefact of a fixed cost resource and should not be over-interpreted. The remaining 88% of the work sits in design, development, testing and deployment, where the critical path is concentrated. The main recommendations are to confirm the 2027 Eid dates, book the developer, tester, trainer and technical writer for April-June, and review progress against the baseline at every phase gate."))
story.append(p("All four required deliverables are covered in this report and in the accompanying Microsoft Project file: (a) the work breakdown structure and Gantt chart in Section 2 (Tables 2.1-2.2, Figure 2.1), (b) the network diagram in Section 3 (Figure 3.1, Table 3.1), (c) the project statistics and their discussion in Section 4 (Tables 4.1-4.2, Figures 4.1-4.2), and (d) the resource and cost reports in Section 5 (Tables 5.1-5.5). The MS Project file Promise_Kitara.mpp holds the full schedule, Gantt view, resources, costs, calendar, baseline and status update from which every table and figure was produced."))

story.append(Spacer(1, 22))
story.append(Paragraph("Prepared by Promise Kitara. All figures are taken from the Microsoft Project file at the status date of 28 January 2027.", SMALL))

doc = Doc(OUT, pagesize=A4, title="Development of a School Management Information System - Project Report",
          author="Promise Kitara", subject="Software development project plan", leftMargin=45,
          rightMargin=45, topMargin=55, bottomMargin=45)
doc.multiBuild(story, canvasmaker=NumberedCanvas)
print("written", OUT, os.path.getsize(OUT))

