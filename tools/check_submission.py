#!/usr/bin/env python3
"""Audit the QA workbook against the Frigga email requirements.

Reads out/QA_Workbook.xlsx and the repo on disk. Prints one line per check
(PASS / WARN / FAIL with detail) and exits non-zero if any FAIL exists.
It never edits the workbook. Run before every submission copy.

Usage: python tools/check_submission.py [--workbook out/QA_Workbook.xlsx]
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {"Pass", "Fail", "Blocked"}  # no "Not Run" may survive to submission
SCENARIO_MIN = 3
CASE_MIN = 25
CASE_TARGET = 36
CATEGORIES = {  # email category -> workbook Type values that satisfy it
    "installation and configuration": {"Workflow"},
    "core functionality": {"Functional"},
    "usability": {"Usability"},
    "reliability": {"Reliability"},
    "error handling": {"Error"},
    "different user workflows": {"Workflow"},
}
SCENARIOS = [  # the 8 email scenarios (workbook Scenario Key S1..S8)
    "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8",
]
REQUIRED_FIELDS = ["Scenario", "Preconditions", "Test Steps",
                   "Expected Result", "Actual Result", "Status"]
BUG_FIELDS = ["Bug ID", "Title", "Classification", "Severity", "Priority",
              "Linked TC", "Reproducibility", "Status", "Evidence"]
ENV_KEYS = ["Operating system", "VS Code version", "Code0 version",
            "Real repo URL", "Real repo full commit hash",
            "Oracle repo URL", "Oracle repo full commit hash"]


def cell(row, idx, name):
    i = idx.get(name)
    return row[i] if i is not None and i < len(row) else None


def blank(v):
    return v is None or str(v).strip() == ""


def evidence_paths(text):
    if blank(text):
        return []
    return [p.strip() for p in re.split(r"[;,]", str(text)) if p.strip()]


def check_workbook(path):
    wb = load_workbook(path, data_only=True)
    sheets = wb.sheetnames
    results = []  # (status, check, detail)

    def add(status, check, detail):
        results.append((status, check, detail))

    for sheet in ("Test Cases", "Coverage Matrix", "Bugs",
                  "Retest & Regression", "Environment"):
        if sheet not in sheets:
            add("FAIL", f"sheet present: {sheet}", "sheet missing from workbook")

    ws = wb["Test Cases"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = rows[0]
    idx = {h: i for i, h in enumerate(hdr) if h}
    cases = [r for r in rows[1:] if not blank(cell(r, idx, "Test Case ID"))]

    add("PASS" if len(cases) >= CASE_MIN else "FAIL", "case count >= 25",
        f"{len(cases)} cases")
    if len(cases) < CASE_TARGET:
        add("WARN", "case count >= 36 target",
            f"{len(cases)} cases (email minimum is 25, project target 36)")

    status = Counter(str(cell(r, idx, "Status") or "") for r in cases)
    add("PASS", "status distribution (info)",
        ", ".join(f"{k or '(empty)'}={v}" for k, v in sorted(status.items())))
    not_run = [str(cell(r, idx, "Test Case ID")) for r in cases
               if str(cell(r, idx, "Status") or "") not in ALLOWED]
    add("FAIL" if not_run else "PASS", "no Not Run / invalid status",
        (", ".join(not_run) if not_run else "all cases Pass/Fail/Blocked")
        + " — author must run each or set Blocked with a reason in Notes")

    for f in REQUIRED_FIELDS:
        missing = [str(cell(r, idx, "Test Case ID")) for r in cases
                   if blank(cell(r, idx, f))]
        add("FAIL" if missing else "PASS", f"field filled: {f}",
            ", ".join(missing) if missing else "all cases")

    fails = [r for r in cases if str(cell(r, idx, "Status")) == "Fail"]
    unlinked = [str(cell(r, idx, "Test Case ID")) for r in fails
                if blank(cell(r, idx, "Linked Bug"))
                and blank(cell(r, idx, "Notes"))]
    add("FAIL" if unlinked else "PASS",
        "every Fail links a bug or has a Notes reason",
        ", ".join(unlinked) if unlinked else
        f"{len(fails)} Fails carry Notes; 0 link a bug "
        "(a bug link is expected once 3/5 repro confirms a defect)")

    by_key = Counter(str(cell(r, idx, "Scenario Key") or "") for r in cases)
    short = [f"{k}={by_key.get(k, 0)}" for k in SCENARIOS
             if by_key.get(k, 0) < SCENARIO_MIN]
    add("FAIL" if short else "PASS", "each of 8 scenarios has >= 3 cases",
        ", ".join(short) if short else "S1..S8 all >= 3")

    types = Counter(str(cell(r, idx, "Type") or "") for r in cases)
    missing_cat = [c for c, ts in CATEGORIES.items()
                   if not any(types.get(t, 0) for t in ts)]
    add("FAIL" if missing_cat else "PASS", "all 6 email categories present",
        ", ".join(missing_cat) if missing_cat else
        ", ".join(f"{k}={v}" for k, v in sorted(types.items())))

    missing_ev = []
    for r in cases:
        for p in evidence_paths(cell(r, idx, "Evidence")):
            if not (ROOT / p).exists():
                missing_ev.append(f"{cell(r, idx, 'Test Case ID')}: {p}")
    add("FAIL" if missing_ev else "PASS", "evidence files exist on disk",
        "; ".join(missing_ev[:10]) if missing_ev else "all referenced files present")

    # Coverage Matrix numbers must equal recomputed counts
    ws = wb["Coverage Matrix"]
    mrows = list(ws.iter_rows(values_only=True))
    mhdr = {h: i for i, h in enumerate(mrows[0]) if h}
    mism = []
    for r in mrows[1:]:
        label = r[mhdr["Scenario"]] if "Scenario" in mhdr else None
        if blank(label) or str(label).strip().upper() == "TOTAL":
            continue
        key = next((k for k, r2 in
                    [(str(cell(c, idx, "Scenario Key")), c) for c in cases]
                    if str(cell(r2, idx, "Scenario")) == str(label)), None)
        group = [c for c in cases if str(cell(c, idx, "Scenario")) == str(label)]
        exp = {"Total Cases": len(group),
               "Pass": sum(1 for c in group if cell(c, idx, "Status") == "Pass"),
               "Fail": sum(1 for c in group if cell(c, idx, "Status") == "Fail"),
               "Blocked": sum(1 for c in group if cell(c, idx, "Status") == "Blocked"),
               "Not Run": sum(1 for c in group if cell(c, idx, "Status") == "Not Run")}
        for col, want in exp.items():
            if col in mhdr:
                got = r[mhdr[col]]
                if got is None or int(got) != want:
                    mism.append(f"{label} / {col}: sheet={got} recomputed={want}")
    add("FAIL" if mism else "PASS", "coverage matrix equals recomputed counts",
        "; ".join(mism[:6]) if mism else "all scenario rows match")
    blank_rows = [str(r[mhdr["Scenario"]]) for r in mrows[1:]
                  if not blank(r[mhdr["Scenario"]])
                  and blank(r[mhdr["Total Cases"]])]
    if blank_rows:
        add("WARN", "coverage rows with blank numbers",
            ", ".join(blank_rows))

    # Bugs sheet
    ws = wb["Bugs"]
    brows = list(ws.iter_rows(values_only=True))
    bidx = {h: i for i, h in enumerate(brows[0]) if h}
    bugs = [r for r in brows[1:] if not blank(cell(r, bidx, "Bug ID"))]
    add("FAIL" if not bugs else "PASS", "Bugs sheet has >= 1 filed bug",
        f"{len(bugs)} bugs filed")
    for r in bugs:
        bid = str(cell(r, bidx, "Bug ID"))
        empty = [f for f in BUG_FIELDS if blank(cell(r, bidx, f))]
        cls = str(cell(r, bidx, "Classification") or "")
        if cls not in ("Defect", "Usability improvement", "Feature request", "Observation"):
            empty.append(f"Classification value '{cls}'")
        repro = str(cell(r, bidx, "Reproducibility") or "")
        if not re.search(r"[1-5]\s*/\s*5", repro):
            empty.append(f"Reproducibility '{repro}' not x/5")
        for p in evidence_paths(cell(r, bidx, "Evidence")):
            if not (ROOT / p).exists():
                empty.append(f"evidence missing: {p}")
        add("FAIL" if empty else "PASS", f"bug {bid} complete",
            ", ".join(empty) if empty else "all 9 fields, evidence on disk")

    # Retest rows for every bug
    ws = wb["Retest & Regression"]
    rrows = list(ws.iter_rows(values_only=True))
    ridx = {h: i for i, h in enumerate(rrows[0]) if h}
    retest_items = {str(cell(r, ridx, "Item (TC/BUG)") or "") for r in rrows[1:]}
    no_retest = [str(cell(r, bidx, "Bug ID")) for r in bugs
                 if not any(str(cell(r, bidx, "Bug ID")) in t for t in retest_items)]
    add("FAIL" if no_retest else "PASS", "every bug has a retest row",
        ", ".join(no_retest) if no_retest else "all bugs have retest rows")
    add("FAIL" if len(retest_items - {""}) == 0 else "PASS",
        "Retest & Regression sheet has rows",
        f"{len(retest_items - {''})} rows")

    # Environment sheet
    ws = wb["Environment"]
    env = {}
    for r in ws.iter_rows(values_only=True):
        if r and len(r) >= 2 and not blank(r[0]):
            env[str(r[0])] = r[1]
    env_missing = [k for k in ENV_KEYS
                   if not any(k.lower() in key.lower() and not blank(v)
                              for key, v in env.items())]
    add("FAIL" if env_missing else "PASS",
        "Environment: OS, VS Code, Code0, repo URL + commit",
        ", ".join(env_missing) if env_missing else "all keys present with values")

    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workbook", default="out/QA_Workbook.xlsx")
    args = ap.parse_args()
    path = Path(args.workbook)
    if not path.is_absolute():
        path = ROOT / path
    if not path.exists():
        print(f"FAIL  workbook not found: {path}")
        return 1
    results = check_workbook(path)
    for status, check, detail in results:
        print(f"{status:4}  {check}: {detail}")
    failed = [r for r in results if r[0] == "FAIL"]
    warned = [r for r in results if r[0] == "WARN"]
    print(f"\n{len(results)} checks: {len(failed)} FAIL, {len(warned)} WARN, "
          f"{len(results) - len(failed) - len(warned)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
