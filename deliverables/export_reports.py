# -*- coding: utf-8 -*-
import os, time, win32com.client as win32, win32gui, win32con
import pymupdf

OUT = r"C:\PILESITES\PILES HOME\PilesRetellingLTD-Demo-Site\deliverables\exports"
MPP = r"C:\PILESITES\PILES HOME\PilesRetellingLTD-Demo-Site\deliverables\Promise_Kitara.mpp"
os.makedirs(OUT, exist_ok=True)

def dismiss():
    h = win32gui.FindWindow(None, "Enter your product key")
    if h:
        win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0); time.sleep(2)

os.system("taskkill /IM WINPROJ.EXE /F >nul 2>&1")
time.sleep(2)
app = None
for i in range(10):
    try:
        app = win32.gencache.EnsureDispatch("MSProject.Application"); break
    except Exception as e:
        print("dispatch retry", e); time.sleep(3)
app.Visible = True; app.DisplayAlerts = False
dismiss()

def R(fn, tries=40):
    for i in range(tries):
        try: return fn()
        except Exception as e:
            if "rejected" in str(e).lower() or "busy" in str(e).lower():
                dismiss(); time.sleep(1); continue
            raise
    raise RuntimeError("retry")

try: app.FileClose(0)
except Exception: pass
R(lambda: app.FileOpen(MPP))
time.sleep(3); dismiss()
p = R(lambda: app.ActiveProject)
print("open", R(lambda: p.Name))

def setup(view, portrait, scale, wide=1, header="Development of a School Management Information System"):
    R(lambda: app.FilePageSetupPage(view, portrait, scale, 0, wide, 9, 1))
    for al in (0, 1, 2):
        try: R(lambda: app.FilePageSetupHeader(view, al, ""))
        except Exception: pass
        try: R(lambda: app.FilePageSetupFooter(view, al, ""))
        except Exception: pass
    R(lambda: app.FilePageSetupHeader(view, 1, header))
    R(lambda: app.FilePageSetupFooter(view, 1, "Page &P of &N"))
    R(lambda: app.FilePageSetupMargins(view, 0.4, 0.4, 0.3, 0.3, False))

def export(view, name, table=None, portrait=False, scale=60):
    R(lambda: app.ViewApply(view))
    if table:
        R(lambda: app.TableApply(table))
    time.sleep(1)
    setup(view, portrait, scale)
    for col in (1, 2, 3, 4, 5, 6, 7, 8):
        try: R(lambda: app.ColumnBestFit(col))
        except Exception: pass
    time.sleep(1)
    path = os.path.join(OUT, name)
    R(lambda: app.DocumentExport(path, 0, True))
    print(name, os.path.exists(path), pymupdf.open(path).page_count if os.path.exists(path) else "-")

export("Task Sheet", "wbs_task_sheet.pdf", "Entry", False, 55)
export("Resource Sheet", "resource_sheet.pdf", "Entry", True, 55)
export("Task Sheet", "task_cost.pdf", "Cost", False, 55)
export("Resource Sheet", "resource_work.pdf", "Work", True, 55)
export("Gantt Chart", "gantt.pdf", "Entry", False, 35)

R(lambda: app.FileClose(0))
print("closed")
