"""Generate an MS Project XML (MSPDI) file that opens natively in MS Project.

The output is ``FirstName_Surname.xml``. Open it in Microsoft Project and
"Save As" .mpp under your own name before submitting.
"""
from datetime import datetime, time
from xml.sax.saxutils import escape

from project_data import (
    AUTHOR, COMPANY, PROJECT_NAME, PROJECT_TITLE, PROJECT_START, STATUS_DATE,
    RESOURCES, PHASES, OVERRIDES, HOLIDAYS, get_plan,
)

OUT_FILE = f"{AUTHOR}.xml"


# ---------------------------------------------------------------------------
# MSPDI helpers
# ---------------------------------------------------------------------------
def dt(d, hh=8, mm=0):
    return datetime.combine(d, time(hh, mm)).strftime("%Y-%m-%dT%H:%M:%S")


def hours(h):
    """Duration / work string in hours."""
    return f"PT{HH(h)}H0M0S"


def HH(h):
    # keep integers clean, allow .5
    h = round(float(h), 2)
    if h == int(h):
        return str(int(h))
    return f"{h:g}"


def days(dur):
    return hours(dur * 8)


# ---------------------------------------------------------------------------
# Build XML
# ---------------------------------------------------------------------------
def build_xml():
    plan = get_plan()
    leaves = plan["leaves"]
    by_key = plan["by_key"]

    lines = []
    w = lines.append

    w('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>')
    w('<Project xmlns="http://schemas.microsoft.com/project">')
    w('  <SaveVersion>14</SaveVersion>')
    w(f'  <Name>{escape(PROJECT_NAME)}</Name>')
    w(f'  <Title>{escape(PROJECT_TITLE)}</Title>')
    w(f'  <Company>{escape(COMPANY)}</Company>')
    w('  <CreationDate>2026-11-01T09:00:00</CreationDate>')
    w('  <ScheduleFromStart>1</ScheduleFromStart>')
    w(f'  <StartDate>{dt(plan["start"])}</StartDate>')
    w(f'  <FinishDate>{dt(plan["finish"], 17)}</FinishDate>')
    w(f'  <StatusDate>{dt(STATUS_DATE, 17)}</StatusDate>')
    w('  <CalendarUID>1</CalendarUID>')
    w('  <DefaultStartTime>08:00:00</DefaultStartTime>')
    w('  <DefaultFinishTime>17:00:00</DefaultFinishTime>')
    w('  <MinutesPerDay>480</MinutesPerDay>')
    w('  <MinutesPerWeek>2400</MinutesPerWeek>')
    w('  <DaysPerMonth>20</DaysPerMonth>')
    w('  <DefaultTaskType>0</DefaultTaskType>')
    w('  <CriticalSlackLimit>0</CriticalSlackLimit>')
    w('  <CurrencyDigits>2</CurrencyDigits>')
    w('  <CurrencySymbol>$</CurrencySymbol>')
    w('  <CurrencyCode>USD</CurrencyCode>')
    w('  <NewTasksEffortDriven>0</NewTasksEffortDriven>')
    w('  <HonorConstraints>0</HonorConstraints>')
    w('  <ShowProjectSummaryTask>1</ShowProjectSummaryTask>')

    # ----- Calendar -------------------------------------------------------
    w('  <Calendars>')
    w('    <Calendar>')
    w('      <UID>1</UID>')
    w('      <Name>Standard (Uganda)</Name>')
    w('      <IsBaseCalendar>1</IsBaseCalendar>')
    w('      <WeekDays>')
    for day_type, working in ((1, 0), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 0)):
        w('        <WeekDay>')
        w(f'          <DayType>{day_type}</DayType>')
        w(f'          <DayWorking>{working}</DayWorking>')
        if working:
            w('          <WorkingTimes>')
            w('            <WorkingTime><FromTime>08:00:00</FromTime><ToTime>12:00:00</ToTime></WorkingTime>')
            w('            <WorkingTime><FromTime>13:00:00</FromTime><ToTime>17:00:00</ToTime></WorkingTime>')
            w('          </WorkingTimes>')
        w('        </WeekDay>')
    w('      </WeekDays>')
    w('      <Exceptions>')
    for d, name in sorted(HOLIDAYS.items()):
        w('        <Exception>')
        w('          <EnteredByOccurrences>0</EnteredByOccurrences>')
        w('          <TimePeriod>')
        w(f'            <FromDate>{dt(d, 0)}</FromDate>')
        w(f'            <ToDate>{dt(d, 23)}</ToDate>')
        w('          </TimePeriod>')
        w('          <Occurrences>1</Occurrences>')
        w(f'          <Name>{escape(name)}</Name>')
        w('          <Type>1</Type>')
        w('          <DayWorking>0</DayWorking>')
        w('        </Exception>')
    w('      </Exceptions>')
    w('    </Calendar>')
    w('  </Calendars>')

    # ----- Tasks ----------------------------------------------------------
    w('  <Tasks>')
    uid = 0
    id_ = 0
    key_to_uid = {}

    def emit_task(t, level, outline, wbs, summary, milestone, work, cost,
                  actual_cost, remaining_cost, pct, duration_days,
                  remaining_hours, actual_hours):
        nonlocal uid, id_
        uid += 1
        id_ += 1
        t["uid"] = uid
        w('    <Task>')
        w(f'      <UID>{uid}</UID>')
        w(f'      <ID>{id_}</ID>')
        w(f'      <Name>{escape(t["name"])}</Name>')
        w('      <Type>0</Type>')
        w('      <IsNull>0</IsNull>')
        w('      <CreateDate>2026-11-01T09:00:00</CreateDate>')
        w(f'      <WBS>{escape(wbs)}</WBS>')
        w(f'      <OutlineNumber>{escape(outline)}</OutlineNumber>')
        w(f'      <OutlineLevel>{level}</OutlineLevel>')
        w('      <Priority>500</Priority>')
        w(f'      <Start>{dt(t["start"])}</Start>')
        w(f'      <Finish>{dt(t["finish"], 17)}</Finish>')
        w(f'      <Duration>{days(duration_days)}</Duration>')
        w('      <DurationFormat>7</DurationFormat>')
        w(f'      <Work>{hours(work)}</Work>')
        w('      <ResumeValid>0</ResumeValid>')
        w('      <EffortDriven>0</EffortDriven>')
        w('      <Recurring>0</Recurring>')
        w('      <OverAllocated>0</OverAllocated>')
        w('      <Estimated>0</Estimated>')
        w(f'      <Milestone>{1 if milestone else 0}</Milestone>')
        w(f'      <Summary>{1 if summary else 0}</Summary>')
        w(f'      <Critical>{1 if t.get("slack", 1) == 0 else 0}</Critical>')
        w('      <IsSubproject>0</IsSubproject>')
        w('      <IsSubprojectReadOnly>0</IsSubprojectReadOnly>')
        w('      <ExternalTask>0</ExternalTask>')
        w(f'      <EarlyStart>{dt(t["start"])}</EarlyStart>')
        w(f'      <EarlyFinish>{dt(t["finish"], 17)}</EarlyFinish>')
        if "late_start" in t:
            w(f'      <LateStart>{dt(t["late_start"])}</LateStart>')
            w(f'      <LateFinish>{dt(t["late_finish"], 17)}</LateFinish>')
            slack = t.get("slack", 0) * 8
            w(f'      <StartSlack>{hours(slack)}</StartSlack>')
            w(f'      <FinishSlack>{hours(slack)}</FinishSlack>')
            w(f'      <FreeSlack>{hours(slack)}</FreeSlack>')
            w(f'      <TotalSlack>{hours(slack)}</TotalSlack>')
        w(f'      <PercentComplete>{int(round(pct))}</PercentComplete>')
        w(f'      <PercentWorkComplete>{int(round(pct))}</PercentWorkComplete>')
        if pct > 0:
            w(f'      <ActualStart>{dt(t["start"])}</ActualStart>')
        if pct >= 100:
            w(f'      <ActualFinish>{dt(t["finish"], 17)}</ActualFinish>')
        w(f'      <ActualDuration>{days(duration_days * pct / 100.0)}</ActualDuration>')
        w(f'      <ActualWork>{hours(actual_hours)}</ActualWork>')
        w(f'      <ActualCost>{actual_cost:.2f}</ActualCost>')
        w(f'      <RemainingDuration>{days(duration_days * (100 - pct) / 100.0)}</RemainingDuration>')
        w(f'      <RemainingWork>{hours(remaining_hours)}</RemainingWork>')
        w(f'      <RemainingCost>{remaining_cost:.2f}</RemainingCost>')
        w(f'      <Cost>{cost:.2f}</Cost>')
        w('      <FixedCostAccrual>3</FixedCostAccrual>')
        w('      <FixedCost>0</FixedCost>')
        # predecessors (leaves only)
        for p in t.get("preds", []):
            w('      <PredecessorLink>')
            w(f'        <PredecessorUID>{key_to_uid[p]}</PredecessorUID>')
            w('        <Type>1</Type>')
            w('        <CrossProject>0</CrossProject>')
            w('        <LinkLag>0</LinkLag>')
            w('        <LagFormat>7</LagFormat>')
            w('      </PredecessorLink>')
        w('    </Task>')

    # summaries first, but tasks must appear in outline order: summary then children
    for ph in PHASES:
        pkey = ph["key"]
        pdata = next(p for p in plan["phases"] if p["key"] == pkey)
        kids = [by_key[t["key"]] for t in ph["tasks"]]
        summary_task = {
            "key": pkey, "name": ph["name"],
            "start": pdata["start"], "finish": pdata["finish"],
            "slack": 0, "preds": [],
        }
        # summary UID must exist before children reference predecessors, so emit first
        emit_task(
            summary_task, level=1, outline=pkey, wbs=pkey, summary=True,
            milestone=False, work=pdata["work"],
            cost=pdata["actual_cost"] + pdata["remaining_cost"],
            actual_cost=pdata["actual_cost"], remaining_cost=pdata["remaining_cost"],
            pct=pdata["pct"], duration_days=pdata["dur"],
            remaining_hours=pdata["remaining_hours"], actual_hours=pdata["actual_hours"],
        )
        key_to_uid[pkey] = summary_task["uid"]

        for t in kids:
            # emit leaf (uid assigned inside); store after
            emit_task(
                t, level=2, outline=t["key"], wbs=t["key"], summary=False,
                milestone=t.get("milestone", False), work=t["work"],
                cost=t["actual_cost"] + t["remaining_cost"],
                actual_cost=t["actual_cost"], remaining_cost=t["remaining_cost"],
                pct=t["pct"], duration_days=t["dur"],
                remaining_hours=t["remaining_hours"], actual_hours=t["actual_hours"],
            )
            key_to_uid[t["key"]] = t["uid"]

    w('  </Tasks>')

    # ----- Resources ------------------------------------------------------
    w('  <Resources>')
    res_uid = {}
    for i, (rk, (name, rate)) in enumerate(RESOURCES.items(), start=1):
        res_uid[rk] = i
        w('    <Resource>')
        w(f'      <UID>{i}</UID>')
        w(f'      <ID>{i}</ID>')
        w(f'      <Name>{escape(name)}</Name>')
        w('      <Type>1</Type>')
        w('      <IsNull>0</IsNull>')
        w(f'      <Initials>{escape(rk)}</Initials>')
        w('      <MaxUnits>1</MaxUnits>')
        w(f'      <StandardRate>{rate:g}</StandardRate>')
        w('      <StandardRateFormat>2</StandardRateFormat>')
        w('      <OvertimeRate>0</OvertimeRate>')
        w('      <OvertimeRateFormat>2</OvertimeRateFormat>')
        w('      <CostPerUse>0</CostPerUse>')
        w('      <AccrueAt>3</AccrueAt>')
        w('      <WorkGroup>0</WorkGroup>')
        w('    </Resource>')
    w('  </Resources>')

    # ----- Assignments ----------------------------------------------------
    w('  <Assignments>')
    auid = 0
    for t in leaves:
        total_baseline = t["cost"] or 1.0
        for a in t["assignments"]:
            auid += 1
            pct = t["pct"]
            share = a["cost"] / total_baseline
            ac = t["actual_cost"] * share
            rc = t["remaining_cost"] * share
            w('    <Assignment>')
            w(f'      <UID>{auid}</UID>')
            w(f'      <TaskUID>{t["uid"]}</TaskUID>')
            w(f'      <ResourceUID>{res_uid[a["res"]]}</ResourceUID>')
            w(f'      <PercentWorkComplete>{int(round(pct))}</PercentWorkComplete>')
            w(f'      <Units>{a["units"]:g}</Units>')
            w(f'      <Work>{hours(a["hours"])}</Work>')
            w(f'      <RemainingWork>{hours(a["hours"] * (100 - pct) / 100.0)}</RemainingWork>')
            w(f'      <ActualWork>{hours(a["hours"] * pct / 100.0)}</ActualWork>')
            w(f'      <Start>{dt(t["start"])}</Start>')
            w(f'      <Finish>{dt(t["finish"], 17)}</Finish>')
            w(f'      <Cost>{ac + rc:.2f}</Cost>')
            w(f'      <ActualCost>{ac:.2f}</ActualCost>')
            w(f'      <RemainingCost>{rc:.2f}</RemainingCost>')
            w('    </Assignment>')
    w('  </Assignments>')

    w('</Project>')
    return "\n".join(lines)


def main():
    xml = build_xml()
    # well-formedness check
    import xml.dom.minidom as minidom
    minidom.parseString(xml.encode("utf-8"))
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"Wrote {OUT_FILE} ({len(xml):,} bytes) - valid XML")


if __name__ == "__main__":
    main()
