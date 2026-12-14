# -*- coding: utf-8 -*-
"""Build the School MIS MS Project file from the software development plan template."""
import os, sys, json, time, shutil, datetime
import win32com.client as win32
import win32gui, win32con

SRC = r"C:\Users\ELISON\Downloads\Software Development Plan.mpp"
OUTDIR = r"C:\PILESITES\PILES HOME\PilesRetellingLTD-Demo-Site\deliverables"
MPP = os.path.join(OUTDIR, "Promise_Kitara.mpp")
DATA = os.path.join(OUTDIR, "project_data.json")
os.makedirs(OUTDIR, exist_ok=True)

PROJECT_TITLE = "Development of a School Management Information System"
PROJECT_MANAGER = "Promise Kitara"
START = datetime.datetime(2026, 11, 4, 8, 0)
STATUS = datetime.datetime(2027, 1, 28, 17, 0)

TASK_NAMES = {
    1: "Project Initiation and Scoping",
    2: "Define school MIS project scope",
    3: "Secure school board and head teacher sponsorship",
    4: "Define preliminary project resources",
    5: "Secure core project team",
    6: "Scope phase complete",
    7: "Requirements Analysis",
    8: "Conduct needs analysis with school administration and teachers",
    9: "Draft School MIS software requirements specification",
    10: "Develop project budget and cost estimate",
    11: "Review requirements and budget with project team",
    12: "Incorporate stakeholder feedback into requirements",
    13: "Develop project delivery timeline",
    14: "Obtain approval of concept, timeline and budget",
    15: "Procure required development resources",
    16: "Requirements analysis complete",
    17: "System Design",
    18: "Review approved requirements specification",
    19: "Develop functional specifications for school modules",
    20: "Develop UI/UX prototype and validate with users",
    21: "Review functional specifications and prototype with school",
    22: "Incorporate feedback into functional design",
    23: "Obtain design sign-off",
    24: "Design phase complete",
    25: "Development",
    26: "Review functional specifications with development team",
    27: "Set up development environment and coding standards",
    28: "Assign module development tasks to developers",
    29: "Develop School MIS modules (students, staff, attendance, exams, fees)",
    30: "Developer unit testing and debugging",
    31: "Development phase complete",
    32: "Testing and Quality Assurance",
    33: "Prepare unit test plans from requirements",
    34: "Prepare integration and user acceptance test plans",
    35: "Unit Testing",
    36: "Review modular code for student, staff and attendance modules",
    37: "Test component modules against specifications",
    38: "Log defects and anomalies",
    39: "Fix defects",
    40: "Re-test fixed modules",
    41: "Unit testing complete",
    42: "Integration and System Testing",
    43: "Test integration of academic, attendance and fees modules",
    44: "Log integration defects",
    45: "Fix integration defects",
    46: "Re-test integrated system",
    47: "Integration testing complete",
    48: "Training",
    49: "Identify end-user training needs (admin, teachers, bursar)",
    50: "Develop training plan for IT support staff",
    51: "Select training delivery method (on-site and computer-based)",
    52: "Develop user guides and training materials",
    53: "Pilot training with sample user group",
    54: "Finalize training materials",
    55: "Schedule training sessions and venue",
    56: "Training materials complete",
    57: "Documentation",
    58: "Define online help and documentation standards",
    59: "Build in-system help and knowledge base",
    60: "Review help documentation",
    61: "Incorporate help documentation feedback",
    62: "Define user manual structure",
    63: "Write administrator and user manuals",
    64: "Technical review of all documentation",
    65: "Incorporate documentation feedback",
    66: "Documentation complete",
    67: "Pilot Deployment",
    68: "Select pilot users (one class stream and bursar's office)",
    69: "Prepare pilot deployment plan",
    70: "Deploy pilot system to test environment",
    71: "Collect pilot user feedback",
    72: "Evaluate pilot results and defect reports",
    73: "Pilot deployment complete",
    74: "Live Deployment and Go-Live",
    75: "Finalize deployment and go-live strategy",
    76: "Prepare data migration and cut-over plan",
    77: "Procure server, hosting and software licences",
    78: "Train school IT support staff",
    79: "Deploy live School MIS and migrate data",
    80: "Deployment complete",
    81: "Post-Implementation Review",
    82: "Document lessons learned",
    83: "Hand over system and documentation to school",
    84: "Establish maintenance and support arrangement",
    85: "Post-implementation review complete",
    86: "School MIS project complete",
}

# Existing resources: id -> (name, rate, group)
RES = {
    1: ("School Board / Steering Committee", "60", "Governance"),
    2: ("Project Manager", "45", "Management"),
    3: ("Business Analyst", "35", "Technical"),
    4: ("Software Developer", "28", "Technical"),
    5: ("QA Tester", "22", "Quality Assurance"),
    6: ("Trainer", "25", "Training"),
    7: ("Technical Writer", "20", "Documentation"),
    8: ("Deployment Engineer", "30", "Technical"),
}

HOLIDAYS = [
    (datetime.datetime(2026, 12, 25, 8), "Christmas Day"),
    (datetime.datetime(2026, 12, 26, 8), "Boxing Day"),
    (datetime.datetime(2027, 1, 1, 8), "New Year's Day"),
    (datetime.datetime(2027, 1, 26, 8), "Liberation Day"),
    (datetime.datetime(2027, 2, 16, 8), "Janani Luwum Day"),
    (datetime.datetime(2027, 3, 8, 8), "International Women's Day"),
    (datetime.datetime(2027, 3, 20, 8), "Eid al-Fitr (estimated)"),
    (datetime.datetime(2027, 3, 26, 8), "Good Friday"),
    (datetime.datetime(2027, 3, 29, 8), "Easter Monday"),
    (datetime.datetime(2027, 5, 1, 8), "Labour Day"),
    (datetime.datetime(2027, 5, 27, 8), "Eid al-Adha (estimated)"),
    (datetime.datetime(2027, 6, 3, 8), "Martyrs' Day"),
]

def log(*a):
    print(*a, flush=True)

def dismiss_key():
    h = win32gui.FindWindow(None, "Enter your product key")
    if h:
        win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
        time.sleep(2)

def connect():
    app = None
    for i in range(10):
        try:
            app = win32.gencache.EnsureDispatch("MSProject.Application")
            break
        except Exception as e:
            log("dispatch retry", i, e)
            time.sleep(4)
    if app is None:
        raise RuntimeError("cannot start Project")
    app.Visible = True
    app.DisplayAlerts = False
    dismiss_key()
    def R(fn, tries=40):
        for i in range(tries):
            try:
                return fn()
            except Exception as e:
                msg = str(e).lower()
                if "rejected" in msg or "busy" in msg:
                    dismiss_key(); time.sleep(1); continue
                raise
        raise RuntimeError("COM retry exhausted")
    return app, R

def main():
    # prep
    for proc in ("WINPROJ",):
        os.system(f"taskkill /IM {proc}.EXE /F >nul 2>&1")
    time.sleep(2)
    if os.path.exists(MPP):
        try: os.remove(MPP)
        except Exception: pass
    shutil.copyfile(SRC, MPP)

    app, R = connect()
    try: R(lambda: app.FileClose(0))
    except Exception: pass
    R(lambda: app.FileOpen(MPP))
    time.sleep(3); dismiss_key()
    p = R(lambda: app.ActiveProject)
    log("opened", R(lambda: p.Name))

    # ---- project information ----
    R(lambda: app.ProjectSummaryInfo(Project=p.Name, Start=START, StatusDate=STATUS))
    time.sleep(1)
    for prop, val in (("Title", PROJECT_TITLE), ("Manager", PROJECT_MANAGER),
                      ("Author", PROJECT_MANAGER), ("Company", "School MIS Project Office"),
                      ("Subject", "Software development project plan")):
        try:
            R(lambda: setattr(p, prop, val))
        except Exception as e:
            log("meta fail", prop, e)
    log("start", R(lambda: p.ProjectStart), "finish", R(lambda: p.ProjectFinish))

    # ---- rename tasks ----
    for tid, name in TASK_NAMES.items():
        try:
            R(lambda: setattr(p.Tasks(tid), "Name", name))
        except Exception as e:
            log("rename fail", tid, e)
    log("tasks renamed")

    # ---- insert two design tasks before old ID 20 ----
    db = R(lambda: p.Tasks.Add("Design database schema and data model", 20))
    R(lambda: setattr(db, "Duration", "3d"))
    R(lambda: setattr(db, "Predecessors", "19"))
    arch = R(lambda: p.Tasks.Add("Design system architecture and security model", 20))
    R(lambda: setattr(arch, "Duration", "2d"))
    R(lambda: setattr(arch, "Predecessors", "19"))
    db_name = R(lambda: db.Name); arch_name = R(lambda: arch.Name)
    log("inserted", db_name, arch_name)

    # review task now depends on prototype + both new design tasks
    def task_by_name(name):
        for t in R(lambda: list(p.Tasks)):
            if R(lambda: t.Name) == name:
                return t
        raise KeyError(name)
    review = task_by_name("Review functional specifications and prototype with school")
    proto = task_by_name("Develop UI/UX prototype and validate with users")
    preds = ",".join(str(x) for x in (R(lambda: proto.ID), R(lambda: db.ID), R(lambda: arch.ID)))
    try:
        R(lambda: setattr(review, "Predecessors", preds))
    except Exception as e:
        log("multi-pred failed, using single", e)
        R(lambda: setattr(review, "Predecessors", str(R(lambda: proto.ID))))
    log("review preds", R(lambda: review.Predecessors))

    # resolve resource overallocations: remove partial-overlap links
    mod = task_by_name("Develop School MIS modules (students, staff, attendance, exams, fees)")
    devtest = task_by_name("Developer unit testing and debugging")
    R(lambda: setattr(devtest, "Predecessors", f"{R(lambda: mod.ID)}FS-75%"))
    plan = task_by_name("Develop training plan for IT support staff")
    method = task_by_name("Select training delivery method (on-site and computer-based)")
    R(lambda: setattr(method, "Predecessors", str(R(lambda: plan.ID))))
    struct = task_by_name("Define user manual structure")
    helpdoc = task_by_name("Build in-system help and knowledge base")
    manuals = task_by_name("Write administrator and user manuals")
    R(lambda: setattr(manuals, "Predecessors", f"{R(lambda: struct.ID)},{R(lambda: helpdoc.ID)}"))
    log("dependencies adjusted for resource leveling")

    # ---- resources ----
    for rid, (name, rate, group) in RES.items():
        r = R(lambda: p.Resources(rid))
        R(lambda: setattr(r, "Name", name))
        R(lambda: setattr(r, "StandardRate", rate))
        R(lambda: setattr(r, "OvertimeRate", rate))
        R(lambda: setattr(r, "Group", group))
    log("base resources updated")

    def add_res(name, group):
        r = R(lambda: p.Resources.Add(name))
        R(lambda: setattr(r, "Group", group))
        return r

    dba = add_res("Database Administrator", "Technical")
    R(lambda: setattr(dba, "StandardRate", "35")); R(lambda: setattr(dba, "OvertimeRate", "35"))
    senior = add_res("Senior Developer", "Technical")
    R(lambda: setattr(senior, "StandardRate", "40")); R(lambda: setattr(senior, "OvertimeRate", "40"))
    designer = add_res("UI/UX Designer", "Design")
    R(lambda: setattr(designer, "StandardRate", "30")); R(lambda: setattr(designer, "OvertimeRate", "30"))

    server = add_res("Server and Hosting", "Infrastructure")
    R(lambda: setattr(server, "Type", 1))
    R(lambda: setattr(server, "StandardRate", "2400"))
    R(lambda: setattr(server, "MaterialLabel", "server"))

    lic = add_res("Software Licences", "Infrastructure")
    R(lambda: setattr(lic, "Type", 1))
    R(lambda: setattr(lic, "StandardRate", "1200"))
    R(lambda: setattr(lic, "MaterialLabel", "licence"))

    venue = add_res("Training Venue and Refreshments", "Training")
    R(lambda: setattr(venue, "Type", 2))
    internet = add_res("Internet and Communication", "Operations")
    R(lambda: setattr(internet, "Type", 2))
    log("new resources added")

    # senior developer supervises unit testing so the developer is not overallocated
    for a in R(lambda: list(devtest.Assignments)):
        if R(lambda: a.ResourceName) == "Software Developer":
            R(lambda: a.Delete())
    R(lambda: devtest.Assignments.Add(ResourceID=R(lambda: senior.ID), Units=1))

    # ---- assignments ----
    R(lambda: task_by_name(db_name).Assignments.Add(ResourceID=R(lambda: dba.ID), Units=1))
    R(lambda: task_by_name(arch_name).Assignments.Add(ResourceID=R(lambda: senior.ID), Units=1))
    R(lambda: proto.Assignments.Add(ResourceID=R(lambda: designer.ID), Units=0.5))

    proc = task_by_name("Procure server, hosting and software licences")
    R(lambda: proc.Assignments.Add(ResourceID=R(lambda: server.ID), Units=1))
    R(lambda: proc.Assignments.Add(ResourceID=R(lambda: lic.ID), Units=1))

    tr = task_by_name("Schedule training sessions and venue")
    a = R(lambda: tr.Assignments.Add(ResourceID=R(lambda: venue.ID), Units=1))
    R(lambda: setattr(a, "Cost", 1800))

    na = task_by_name("Conduct needs analysis with school administration and teachers")
    a = R(lambda: na.Assignments.Add(ResourceID=R(lambda: internet.ID), Units=1))
    R(lambda: setattr(a, "Cost", 1200))
    log("assignments added")

    # ---- holidays (Uganda public holidays) ----
    cal = R(lambda: p.Calendar)
    existing = set()
    for ex in R(lambda: list(cal.Exceptions)):
        existing.add(R(lambda: ex.Name))
    for d, name in HOLIDAYS:
        if name in existing:
            continue
        try:
            R(lambda: cal.Exceptions.Add(1, d, d.replace(hour=17), 1, name))
            log("holiday added", name)
        except Exception as e:
            log("holiday fail", name, e)
    log("finish after holidays", R(lambda: p.ProjectFinish))

    # repair any missing task names / make sure summary links updated
    time.sleep(1)

    # ---- baseline ----
    R(lambda: app.BaselineSave(True))
    log("baseline saved", R(lambda: p.BaselineSavedDate(0)))

    # ---- progress to status date ----
    st = STATUS.replace(tzinfo=None)
    total = 0; done = 0
    for t in R(lambda: list(p.Tasks)):
        if R(lambda: t.Summary):
            continue
        total += 1
        fin = R(lambda: t.Finish)
        s = R(lambda: t.Start)
        if fin is None:
            continue
        fin = fin.replace(tzinfo=None); s = s.replace(tzinfo=None)
        if fin <= st:
            R(lambda: setattr(t, "PercentComplete", 100)); done += 1
        elif s < st < fin:
            dur = (fin - s).total_seconds()
            pct = int(round(((st - s).total_seconds() / dur) * 100 / 5.0)) * 5
            pct = max(5, min(95, pct))
            R(lambda: setattr(t, "PercentComplete", pct))
            log("in progress", R(lambda: t.Name), pct)
    log("completed", done, "of", total)

    time.sleep(1)
    R(lambda: app.CalculateProject())
    ps = R(lambda: p.ProjectSummaryTask)
    log("project %", R(lambda: ps.PercentComplete), "cost", R(lambda: ps.Cost), "finish", R(lambda: ps.Finish))

    R(lambda: app.FileSave())
    log("saved mpp")

    # ---- dump data ----
    def dt(v):
        if v is None: return None
        try:
            return v.strftime("%Y-%m-%d %H:%M")
        except Exception:
            return str(v)

    data = {"project": {
        "title": PROJECT_TITLE, "manager": PROJECT_MANAGER,
        "start": dt(R(lambda: p.ProjectStart)), "finish": dt(R(lambda: p.ProjectFinish)),
        "status": dt(R(lambda: p.StatusDate)),
        "duration_min": R(lambda: ps.Duration), "work_min": R(lambda: ps.Work),
        "cost": R(lambda: ps.Cost), "baseline_cost": R(lambda: ps.BaselineCost),
        "actual_cost": R(lambda: ps.ActualCost), "remaining_cost": R(lambda: ps.RemainingCost),
        "baseline_work": R(lambda: ps.BaselineWork), "actual_work": R(lambda: ps.ActualWork),
        "remaining_work": R(lambda: ps.RemainingWork),
        "percent_complete": R(lambda: ps.PercentComplete),
        "percent_work_complete": R(lambda: ps.PercentWorkComplete),
        "fixed_cost": R(lambda: ps.FixedCost),
        "critical_count": 0,
    }, "tasks": [], "resources": [], "assignments": [], "holidays": []}

    for key in ("BCWS", "BCWP", "ACWP", "SPI", "CPI", "CV", "SV", "EAC", "BAC", "VAC"):
        try:
            data["project"][key.lower()] = R(lambda: getattr(ps, key))
        except Exception:
            pass

    for t in R(lambda: list(p.Tasks)):
        try:
            if R(lambda: t.ID) == 0:
                continue
        except Exception:
            pass
        g = lambda f: R(lambda: getattr(t, f))
        rec = {
            "id": g("ID"), "wbs": g("WBS"), "level": g("OutlineLevel"),
            "name": g("Name"), "summary": g("Summary"), "milestone": g("Milestone"),
            "duration_min": g("Duration"), "start": dt(g("Start")), "finish": dt(g("Finish")),
            "predecessors": g("Predecessors"), "successors": g("Successors") if hasattr(t, "Successors") else "",
            "resources": g("ResourceNames"), "work_min": g("Work"),
            "cost": g("Cost"), "baseline_cost": g("BaselineCost"), "actual_cost": g("ActualCost"),
            "remaining_cost": g("RemainingCost"), "fixed_cost": g("FixedCost"),
            "percent_complete": g("PercentComplete"), "critical": g("Critical"),
            "baseline_start": dt(g("BaselineStart")), "baseline_finish": dt(g("BaselineFinish")),
            "actual_start": dt(g("ActualStart")), "actual_finish": dt(g("ActualFinish")),
            "notes": g("Notes") or "",
        }
        if rec["critical"]:
            data["project"]["critical_count"] += 1
        data["tasks"].append(rec)

    for r in R(lambda: list(p.Resources)):
        if r is None: continue
        g = lambda f: R(lambda: getattr(r, f))
        data["resources"].append({
            "id": g("ID"), "name": g("Name"), "type": g("Type"), "group": g("Group") or "",
            "std_rate": g("StandardRate"), "ot_rate": g("OvertimeRate"), "max_units": g("MaxUnits"),
            "work_min": g("Work"), "cost": g("Cost"), "baseline_work": g("BaselineWork"),
            "actual_work": g("ActualWork"), "remaining_work": g("RemainingWork"),
            "actual_cost": g("ActualCost"), "remaining_cost": g("RemainingCost"),
            "material_label": g("MaterialLabel") if g("Type") == 1 else "",
        })

    for t in R(lambda: list(p.Tasks)):
        for a in R(lambda: list(t.Assignments)):
            g = lambda f: R(lambda: getattr(a, f))
            data["assignments"].append({
                "task_id": g("TaskID"), "task": g("TaskName"), "resource_id": g("ResourceID"),
                "resource": g("ResourceName"), "units": g("Units"), "work_min": g("Work"),
                "cost": g("Cost"), "start": dt(g("Start")), "finish": dt(g("Finish")),
            })

    for ex in R(lambda: list(p.Calendar.Exceptions)):
        data["holidays"].append({"name": R(lambda: ex.Name), "start": dt(R(lambda: ex.Start)), "finish": dt(R(lambda: ex.Finish))})

    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, default=str)
    log("data dumped", len(data["tasks"]), "tasks", len(data["resources"]), "resources", len(data["assignments"]), "assignments")
    log("TOTAL COST", data["project"]["cost"], "WORK H", data["project"]["work_min"]/60)

    # keep file open for export stage? close cleanly
    R(lambda: app.FileSave())
    R(lambda: app.FileClose(0))
    log("done")

if __name__ == "__main__":
    main()

