"""Single source of truth for the Farm-to-Market Mobile Platform plan.

Everything (schedule, costs, MSPDI XML, PDF report) is derived from this file so
the MS Project file and the report cannot drift apart.
"""
from datetime import date, timedelta

# ---------------------------------------------------------------------------
# Project facts
# ---------------------------------------------------------------------------
PROJECT_NAME = "Farm-to-Market Mobile Platform"
PROJECT_TITLE = "Software Development Plan - Farm-to-Market Mobile Platform"
COMPANY = "PILES Retelling LTD"
AUTHOR = "FirstName_Surname"          # rename to your own name before submitting
PROJECT_START = date(2026, 11, 4)     # Wednesday
STATUS_DATE = date(2027, 1, 28)       # Thursday

# ---------------------------------------------------------------------------
# Public holidays that fall inside the project window (Uganda 2026/2027)
# Weekends are non-working automatically. Holidays landing on a weekend are
# observed on the following working day (Boxing Day 26 Dec 2026 -> 28 Dec).
# ---------------------------------------------------------------------------
HOLIDAYS = {
    date(2026, 12, 25): "Christmas Day",
    date(2026, 12, 26): "Boxing Day",
    date(2026, 12, 28): "Boxing Day (observed)",
    date(2027, 1, 1): "New Year's Day",
    date(2027, 1, 26): "Liberation Day",
}

# ---------------------------------------------------------------------------
# Resources: key -> (display name, standard rate USD/hour)
# ---------------------------------------------------------------------------
RESOURCES = {
    "PM":  ("Project Manager", 45.0),
    "BA":  ("Business Analyst", 32.0),
    "UX":  ("UX/UI Designer", 38.0),
    "BE":  ("Backend Developer", 42.0),
    "MOB": ("Mobile Developer", 42.0),
    "FE":  ("Frontend Developer", 38.0),
    "INT": ("Integrations Engineer", 44.0),
    "QA":  ("QA Engineer", 28.0),
    "OPS": ("DevOps Engineer", 48.0),
    "TRN": ("Trainer", 26.0),
}

# ---------------------------------------------------------------------------
# Actual performance at STATUS_DATE. Tasks not listed here are assumed to be
# progressing exactly to plan. The overrides model a realistic, slightly
# behind-schedule and over-budget project so the Earned Value discussion has
# meaningful variance to analyse.
#   progress    = true % complete at the status date
#   cost_factor = actual cost / earned value for work performed (1.0 = on budget)
# ---------------------------------------------------------------------------
OVERRIDES = {
    "3.2": {"progress": 30.0, "cost_factor": 1.15},  # mobile app slipping + rework
    "3.3": {"progress": 40.0, "cost_factor": 1.08},  # portal slightly slow
    "3.4": {"progress": 90.0, "cost_factor": 1.22},  # payment API integration overran
    "3.5": {"progress": 100.0, "cost_factor": 1.05},  # USSD delivered on time, minor overrun
}

# ---------------------------------------------------------------------------
# Work breakdown structure. dur = working days. preds = task keys (FS links).
# res = list of (resource_key, units) where units 1.0 = full time.
# ---------------------------------------------------------------------------
PHASES = [
    {
        "key": "1", "name": "Initiation & Planning",
        "tasks": [
            {"key": "1.1", "name": "Project Charter & Scope Definition", "dur": 4,
             "preds": [], "res": [("PM", 1.0)]},
            {"key": "1.2", "name": "Requirements Gathering & Analysis", "dur": 6,
             "preds": ["1.1"], "res": [("BA", 1.0), ("PM", 0.25)]},
            {"key": "1.3", "name": "Feasibility & Risk Assessment", "dur": 4,
             "preds": ["1.2"], "res": [("PM", 0.75), ("BA", 0.5)]},
            {"key": "1.4", "name": "Project Plan Sign-off", "dur": 0,
             "preds": ["1.3"], "res": [], "milestone": True},
        ],
    },
    {
        "key": "2", "name": "Design",
        "tasks": [
            {"key": "2.1", "name": "UX Research & User Personas", "dur": 5,
             "preds": ["1.4"], "res": [("UX", 0.75), ("BA", 0.5)]},
            {"key": "2.2", "name": "Wireframes & User Flows", "dur": 8,
             "preds": ["2.1"], "res": [("UX", 1.0)]},
            {"key": "2.3", "name": "UI Design System & Screens", "dur": 8,
             "preds": ["2.2"], "res": [("UX", 1.0), ("FE", 0.5)]},
            {"key": "2.4", "name": "Technical Architecture & Database Design", "dur": 6,
             "preds": ["2.2"], "res": [("BE", 0.75), ("OPS", 0.5)]},
        ],
    },
    {
        "key": "3", "name": "Development",
        "tasks": [
            {"key": "3.1", "name": "Backend API & Database Development", "dur": 15,
             "preds": ["2.3", "2.4"], "res": [("BE", 1.0)]},
            {"key": "3.2", "name": "Farmer Mobile App Development", "dur": 20,
             "preds": ["3.1"], "res": [("MOB", 1.0)]},
            {"key": "3.3", "name": "Buyer Web Portal Development", "dur": 15,
             "preds": ["3.1"], "res": [("FE", 1.0)]},
            {"key": "3.4", "name": "Mobile Money Payment Integration", "dur": 8,
             "preds": ["3.1"], "res": [("INT", 1.0)]},
            {"key": "3.5", "name": "USSD / SMS Integration", "dur": 6,
             "preds": ["3.1"], "res": [("BE", 0.75)]},
            {"key": "3.6", "name": "Admin Dashboard", "dur": 10,
             "preds": ["3.3"], "res": [("FE", 1.0)]},
        ],
    },
    {
        "key": "4", "name": "Testing",
        "tasks": [
            {"key": "4.1", "name": "Unit & Integration Testing", "dur": 8,
             "preds": ["3.2", "3.4", "3.5", "3.6"], "res": [("QA", 1.0)]},
            {"key": "4.2", "name": "User Acceptance Testing (UAT)", "dur": 6,
             "preds": ["4.1"], "res": [("QA", 0.5), ("BA", 0.5)]},
            {"key": "4.3", "name": "Security & Performance Testing", "dur": 5,
             "preds": ["4.1"], "res": [("QA", 0.75), ("OPS", 0.5)]},
        ],
    },
    {
        "key": "5", "name": "Deployment & Training",
        "tasks": [
            {"key": "5.1", "name": "Server Provisioning & Deployment", "dur": 4,
             "preds": ["4.2", "4.3"], "res": [("OPS", 1.0)]},
            {"key": "5.2", "name": "Data Migration", "dur": 3,
             "preds": ["5.1"], "res": [("BE", 0.5), ("BA", 0.5)]},
            {"key": "5.3", "name": "Farmer & Staff Training", "dur": 6,
             "preds": ["5.2"], "res": [("TRN", 1.0), ("BA", 0.5)]},
            {"key": "5.4", "name": "Go-Live / Launch", "dur": 1,
             "preds": ["5.3"], "res": [("PM", 0.5), ("OPS", 0.5)]},
            {"key": "5.5", "name": "Post-Launch Support (Hypercare)", "dur": 5,
             "preds": ["5.4"], "res": [("QA", 0.75), ("OPS", 0.5)]},
        ],
    },
    {
        "key": "6", "name": "Closure",
        "tasks": [
            {"key": "6.1", "name": "Handover & Documentation", "dur": 3,
             "preds": ["5.5"], "res": [("PM", 0.5), ("BA", 0.5)]},
            {"key": "6.2", "name": "Project Review & Closure", "dur": 2,
             "preds": ["6.1"], "res": [("PM", 1.0)], "milestone": True},
        ],
    },
]

MINUTES_PER_DAY = 480
HOURS_PER_DAY = 8


# ---------------------------------------------------------------------------
# Calendar helpers
# ---------------------------------------------------------------------------
def is_working(d):
    return d.weekday() < 5 and d not in HOLIDAYS


def next_working(d):
    while not is_working(d):
        d += timedelta(days=1)
    return d


def prev_working(d):
    d -= timedelta(days=1)
    while not is_working(d):
        d -= timedelta(days=1)
    return d


def add_working(start, dur):
    """Finish date given a start date and duration in working days."""
    if dur <= 0:
        return start
    count, d = 0, start
    while True:
        if is_working(d):
            count += 1
            if count == dur:
                return d
        d += timedelta(days=1)


def sub_working(finish, dur):
    """Start date given a finish date and duration in working days."""
    if dur <= 0:
        return finish
    d = finish
    for _ in range(dur - 1):
        d = prev_working(d)
    return d


def count_working(a, b):
    if a > b:
        return 0
    c, d = 0, a
    while d <= b:
        if is_working(d):
            c += 1
        d += timedelta(days=1)
    return c


def working_days_after(a, b):
    """Working days strictly after a up to and including b (for slack)."""
    if b <= a:
        return 0
    return count_working(next_working(a + timedelta(days=1)), b)


# ---------------------------------------------------------------------------
# Build schedule
# ---------------------------------------------------------------------------
def build():
    # Flatten leaves in outline order
    leaves = []
    phase_map = {}
    for ph in PHASES:
        phase_map[ph["key"]] = ph
        for t in ph["tasks"]:
            t["phase"] = ph["key"]
            leaves.append(t)

    by_key = {t["key"]: t for t in leaves}

    # Forward pass (tasks are listed in topological order)
    for t in leaves:
        if t["preds"]:
            pred_finish = max(by_key[p]["finish"] for p in t["preds"])
            start = next_working(pred_finish + timedelta(days=1))
        else:
            start = next_working(PROJECT_START)
        dur = t["dur"]
        finish = add_working(start, dur) if dur > 0 else start
        t["start"] = start
        t["finish"] = finish
        t["hours"] = dur * HOURS_PER_DAY
        # cost
        cost = 0.0
        t["assignments"] = []
        for rk, units in t["res"]:
            h = dur * HOURS_PER_DAY * units
            rate = RESOURCES[rk][1]
            c = h * rate
            t["assignments"].append({"res": rk, "units": units, "hours": h, "cost": c})
            cost += c
        t["cost"] = cost
        t["work"] = sum(a["hours"] for a in t["assignments"])

    # Phase summaries
    phases_out = []
    for ph in PHASES:
        kids = [by_key[t["key"]] for t in ph["tasks"]]
        start = min(k["start"] for k in kids)
        finish = max(k["finish"] for k in kids)
        dur = count_working(start, finish)
        phases_out.append({
            "key": ph["key"], "name": ph["name"],
            "start": start, "finish": finish, "dur": dur,
            "work": sum(k["work"] for k in kids),
            "cost": sum(k["cost"] for k in kids),
            "milestone": False,
        })

    # Successors map (leaf level)
    succ = {t["key"]: [] for t in leaves}
    for t in leaves:
        for p in t["preds"]:
            succ[p].append(t["key"])

    # Backward pass for slack / critical path
    proj_finish = max(t["finish"] for t in leaves)
    late_start = {}
    # process in reverse topological order (reverse of list)
    for t in reversed(leaves):
        if not succ[t["key"]]:
            lf = proj_finish
        else:
            # must finish before the earliest successor starts
            lf = prev_working(min(late_start[s] for s in succ[t["key"]]))
        ls = sub_working(lf, t["dur"]) if t["dur"] > 0 else lf
        late_start[t["key"]] = ls
        t["late_start"] = ls
        t["late_finish"] = lf
        t["slack"] = working_days_after(t["finish"], lf)

    # Project
    proj_start = min(t["start"] for t in leaves)
    return {
        "leaves": leaves,
        "phases": phases_out,
        "by_key": by_key,
        "succ": succ,
        "start": proj_start,
        "finish": proj_finish,
        "duration": count_working(proj_start, proj_finish),
    }



# ---------------------------------------------------------------------------
# Status as of STATUS_DATE
# ---------------------------------------------------------------------------
def status_of(plan):
    for t in plan["leaves"]:
        if t["dur"] == 0:
            # milestone complete once its planned date has passed
            t["pct"] = 100 if t["finish"] <= STATUS_DATE else 0
        elif t["finish"] <= STATUS_DATE:
            t["pct"] = 100
        elif t["start"] <= STATUS_DATE < t["finish"]:
            worked = count_working(t["start"], STATUS_DATE)
            t["pct"] = round(min(100.0, worked / t["dur"] * 100.0), 1)
        else:
            t["pct"] = 0.0
        ov = OVERRIDES.get(t["key"], {})
        if "progress" in ov:
            t["pct"] = ov["progress"]
        factor = ov.get("cost_factor", 1.0)
        t["actual_hours"] = t["work"] * t["pct"] / 100.0
        t["ev"] = t["cost"] * t["pct"] / 100.0
        t["actual_cost"] = t["ev"] * factor
        t["remaining_hours"] = t["work"] - t["actual_hours"]
        t["remaining_cost"] = t["cost"] - t["ev"]

    for ph in plan["phases"]:
        kids = [plan["by_key"][t["key"]] for t in next(p for p in PHASES if p["key"] == ph["key"])["tasks"]]
        ph["pct"] = round(sum(k["cost"] * k["pct"] for k in kids) / ph["cost"] * 100, 1) if ph["cost"] else 0
        ph["ev"] = sum(k["ev"] for k in kids)
        ph["actual_cost"] = sum(k["actual_cost"] for k in kids)
        ph["remaining_cost"] = sum(k["remaining_cost"] for k in kids)
        ph["actual_hours"] = sum(k["actual_hours"] for k in kids)
        ph["remaining_hours"] = sum(k["remaining_hours"] for k in kids)

    # Planned value (cost scheduled to be spent by status date)
    pv = 0.0
    for t in plan["leaves"]:
        if t["dur"] == 0:
            planned = 1.0 if t["finish"] <= STATUS_DATE else 0.0
        elif t["finish"] <= STATUS_DATE:
            planned = 1.0
        elif t["start"] <= STATUS_DATE < t["finish"]:
            planned = count_working(t["start"], STATUS_DATE) / t["dur"]
        else:
            planned = 0.0
        t["planned_pct"] = planned * 100.0
        pv += t["cost"] * planned
    plan["pv"] = pv
    plan["ev"] = sum(t["ev"] for t in plan["leaves"])
    plan["ac"] = sum(t["actual_cost"] for t in plan["leaves"])
    plan["bac"] = sum(t["cost"] for t in plan["leaves"])
    plan["sv"] = plan["ev"] - plan["pv"]
    plan["cv"] = plan["ev"] - plan["ac"]
    plan["spi"] = (plan["ev"] / plan["pv"]) if plan["pv"] else 0
    plan["cpi"] = (plan["ev"] / plan["ac"]) if plan["ac"] else 0
    plan["eac"] = (plan["bac"] / plan["cpi"]) if plan["cpi"] else 0
    plan["vac"] = plan["bac"] - plan["eac"]
    return plan


def get_plan():
    p = build()
    return status_of(p)


if __name__ == "__main__":
    plan = get_plan()
    print(f"Project : {PROJECT_NAME}")
    print(f"Start   : {plan['start']}   Finish: {plan['finish']}   Duration: {plan['duration']} working days")
    print(f"Status  : {STATUS_DATE}")
    print(f"BAC     : ${plan['bac']:,.2f}   PV: ${plan['pv']:,.2f}   EV: ${plan['ev']:,.2f}   AC: ${plan['ac']:,.2f}")
    print(f"SPI     : {plan['spi']:.3f}   CPI: {plan['cpi']:.3f}   SV: ${plan['sv']:,.2f}   CV: ${plan['cv']:,.2f}")
    print(f"EAC     : ${plan['eac']:,.2f}   VAC: ${plan['vac']:,.2f}")
    print("-" * 96)
    for t in plan["leaves"]:
        crit = "C" if t.get("slack", 1) == 0 else " "
        print(f"{t['key']:<5} {t['name'][:34]:<34} {t['dur']:>3}d  "
              f"{t['start']} {t['finish']}  {t['pct']:>5.1f}%  "
              f"slack={t.get('slack',0):>2} {crit}")
