"""Validate the generated Code0 QA workbook.

Fails on structural problems, missing expected results, unnumbered steps, unknown
GT/RT citations, missing areas, and scenario coverage below three cases.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

TOOLKIT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WORKBOOK = TOOLKIT_ROOT / "out" / "QA_Workbook.xlsx"
GT_PATH = TOOLKIT_ROOT / "oracle-repo" / "GROUND_TRUTH.json"
RT_PATH = TOOLKIT_ROOT / "real-truth" / "REAL_TRUTH.json"

SCENARIOS = {
    "S1": "Installation and onboarding",
    "S2": "Repository understanding",
    "S3": "File and function investigation",
    "S4": "Cross-file and module investigation",
    "S5": "Dependency and relationship investigation",
    "S6": "Repeated and follow-up questions",
    "S7": "Response consistency and accuracy against source",
    "S8": "Error handling and recovery",
}
AREAS = {"INS", "REPO", "FILE", "XFILE", "DEP", "FUP", "ERR", "USA", "REL", "WF"}
INVESTIGATION_AREAS = {"REPO", "FILE", "XFILE", "DEP", "FUP"}
AREA_TARGETS = {"INS": 5, "REPO": 5, "FILE": 5, "XFILE": 5, "DEP": 4, "FUP": 5, "ERR": 4, "USA": 3}
VALID_STATUS = {"Not Run", "Pass", "Fail", "Blocked"}
VALID_PRIORITY = {"P1", "P2", "P3"}
VALID_TYPES = {"Functional", "Usability", "Reliability", "Error", "Workflow"}
VALID_REPOS = {"oracle", "smolagents", "n/a"}

GT_ID = re.compile(r"\bGT-[A-Z]{2}-\d{2}\b|\bGT-\d{2,}\b")
RT_ID = re.compile(r"\bRT-\d{2,}\b")
TC_ID = re.compile(r"^TC-(?P<area>[A-Z]+)-(?P<number>\d{2})$")
STEP = re.compile(r"^\d+\.\s+\S")
REQUIRED_HEADERS = {
    "Test Case ID",
    "Area",
    "Scenario",
    "Preconditions",
    "Test Steps",
    "Test Data/Question",
    "Expected Result",
    "Status",
    "Priority",
    "Type",
    "Regression?",
    "Repo",
    "Pinned Commit",
    "Scenario Key",
}


@dataclass
class Report:
    """Validation outcome with machine-checkable details."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    areas: dict[str, int] = field(default_factory=dict)
    scenarios: dict[str, int] = field(default_factory=dict)
    repos: dict[str, int] = field(default_factory=dict)
    regression: int = 0
    performance: int = 0

    @property
    def ok(self) -> bool:
        return not self.errors


def load_ids(path: Path) -> set[str]:
    """Load ground-truth IDs from a JSON list."""
    records = json.loads(path.read_text(encoding="utf-8"))
    return {record["id"] for record in records}


def cell_text(value: Any) -> str:
    """Normalize an openpyxl cell value to stripped text."""
    return "" if value is None else str(value).strip()


def header_map(sheet: Any) -> dict[str, int]:
    """Return a one-based header-to-column map."""
    return {
        cell_text(cell.value): index
        for index, cell in enumerate(sheet[1], start=1)
        if cell_text(cell.value)
    }


def validate(path: Path = DEFAULT_WORKBOOK) -> Report:
    """Validate one workbook and return all errors and warnings."""
    report = Report()
    if not path.is_file():
        report.errors.append(f"workbook not found: {path}")
        return report

    gt_ids = load_ids(GT_PATH)
    rt_ids = load_ids(RT_PATH)
    workbook = load_workbook(path, data_only=False)
    required_sheets = {"Test Cases", "Coverage Matrix", "Bugs", "Retest & Regression", "Automation"}
    missing = required_sheets - set(workbook.sheetnames)
    if missing:
        report.errors.append(f"missing sheets: {sorted(missing)}")
        return report

    sheet = workbook["Test Cases"]
    headers = header_map(sheet)
    missing_headers = REQUIRED_HEADERS - set(headers)
    if missing_headers:
        report.errors.append(f"Test Cases missing columns: {sorted(missing_headers)}")
        return report

    ids: dict[str, int] = {}
    case_scenarios: dict[str, set[str]] = {key: set() for key in SCENARIOS}
    for row in range(2, sheet.max_row + 1):
        tc_id = cell_text(sheet.cell(row=row, column=headers["Test Case ID"]).value)
        if not tc_id:
            continue
        area = cell_text(sheet.cell(row=row, column=headers["Area"]).value)
        scenario_key = cell_text(sheet.cell(row=row, column=headers["Scenario Key"]).value)
        scenario_name = cell_text(sheet.cell(row=row, column=headers["Scenario"]).value)
        steps = cell_text(sheet.cell(row=row, column=headers["Test Steps"]).value)
        expected = cell_text(sheet.cell(row=row, column=headers["Expected Result"]).value)
        question = cell_text(sheet.cell(row=row, column=headers["Test Data/Question"]).value)
        status = cell_text(sheet.cell(row=row, column=headers["Status"]).value) or "Not Run"
        priority = cell_text(sheet.cell(row=row, column=headers["Priority"]).value)
        case_type = cell_text(sheet.cell(row=row, column=headers["Type"]).value)
        regression = cell_text(sheet.cell(row=row, column=headers["Regression?"]).value)
        repo = cell_text(sheet.cell(row=row, column=headers["Repo"]).value)
        pinned = cell_text(sheet.cell(row=row, column=headers["Pinned Commit"]).value)

        if tc_id in ids:
            report.errors.append(f"duplicate Test Case ID {tc_id} (rows {ids[tc_id]} and {row})")
        ids[tc_id] = row
        match = TC_ID.match(tc_id)
        if not match:
            report.errors.append(f"{tc_id}: ID must match TC-<AREA>-<NN>")
        elif match.group("area") != area:
            report.errors.append(
                f"{tc_id}: ID area {match.group('area')} does not match Area {area}"
            )
        if not area:
            report.errors.append(f"{tc_id}: Area is empty")
        elif area not in AREAS:
            report.errors.append(f"{tc_id}: unknown Area {area}")
        else:
            report.areas[area] = report.areas.get(area, 0) + 1

        if scenario_key not in SCENARIOS:
            report.errors.append(f"{tc_id}: invalid Scenario Key {scenario_key!r}")
        elif scenario_name != SCENARIOS[scenario_key]:
            report.errors.append(f"{tc_id}: Scenario name does not match key {scenario_key}")
        else:
            case_scenarios[scenario_key].add(tc_id)
            report.scenarios[scenario_key] = report.scenarios.get(scenario_key, 0) + 1

        if not expected:
            report.errors.append(f"{tc_id}: Expected Result is empty")
        if not steps:
            report.errors.append(f"{tc_id}: Test Steps are empty")
        else:
            bad_steps = [
                line for line in steps.splitlines() if line.strip() and not STEP.match(line.strip())
            ]
            if bad_steps:
                report.errors.append(
                    f"{tc_id}: Test Steps contain unnumbered lines: {bad_steps[:2]}"
                )
            if "verify it works" in steps.lower():
                report.errors.append(f"{tc_id}: Test Steps contain vague phrase 'verify it works'")

        if status not in VALID_STATUS:
            report.errors.append(f"{tc_id}: invalid Status {status!r}")
        if priority not in VALID_PRIORITY:
            report.errors.append(f"{tc_id}: invalid Priority {priority!r}")
        if case_type not in VALID_TYPES:
            report.errors.append(f"{tc_id}: invalid Type {case_type!r}")
        if regression not in {"Y", "N"}:
            report.errors.append(f"{tc_id}: Regression? must be Y or N")
        if repo not in VALID_REPOS:
            report.errors.append(f"{tc_id}: invalid Repo {repo!r}")
        else:
            report.repos[repo] = report.repos.get(repo, 0) + 1
        if repo in {"smolagents", "oracle"} and not pinned:
            report.errors.append(f"{tc_id}: Pinned Commit is empty for repo {repo}")

        references = GT_ID.findall(question) + RT_ID.findall(question)
        unknown_gt = sorted({ref for ref in GT_ID.findall(question) if ref not in gt_ids})
        unknown_rt = sorted({ref for ref in RT_ID.findall(question) if ref not in rt_ids})
        for ref in unknown_gt + unknown_rt:
            report.errors.append(f"{tc_id}: cites unknown ground-truth ID {ref}")
        if area in INVESTIGATION_AREAS:
            if not references:
                report.errors.append(f"{tc_id}: {area} case must cite a GT/RT question ID")
            if repo == "smolagents" and not RT_ID.search(question):
                report.errors.append(f"{tc_id}: smolagents case must cite an RT ID")
            if repo == "oracle" and not GT_ID.search(question):
                report.errors.append(f"{tc_id}: oracle case must cite a GT ID")
            if repo == "n/a":
                report.errors.append(f"{tc_id}: investigation case must use oracle or smolagents")
        if regression == "Y":
            report.regression += 1
        if "[SET AFTER BASELINE]" in expected:
            report.performance += 1

    if len(ids) < 25:
        report.errors.append(f"only {len(ids)} cases; minimum is 25")
    elif len(ids) < 36:
        report.warnings.append(f"only {len(ids)} cases; target is at least 36")
    if report.areas != {key: value for key, value in AREA_TARGETS.items() if value}:
        report.warnings.append(f"area distribution differs from target: {report.areas}")
    if report.regression != 8:
        report.warnings.append(f"expected 8 Regression?=Y cases, found {report.regression}")
    if report.repos.get("smolagents", 0) < 12:
        report.errors.append(
            f"only {report.repos.get('smolagents', 0)} smolagents cases; at least 12 are required"
        )
    for scenario in ("S2", "S3", "S4", "S5", "S6"):
        real_in_scenario = any(
            cell_text(sheet.cell(row=row, column=headers["Scenario Key"]).value) == scenario
            and cell_text(sheet.cell(row=row, column=headers["Repo"]).value) == "smolagents"
            for row in range(2, sheet.max_row + 1)
        )
        if not real_in_scenario:
            report.errors.append(f"{SCENARIOS[scenario]} has no real-repo case")
    for key, name in SCENARIOS.items():
        count = len(case_scenarios[key])
        if count < 3:
            report.errors.append(f"scenario {key} {name} has {count} cases; minimum is 3")
    if report.performance < 2:
        report.warnings.append(
            f"expected at least 2 cases with [SET AFTER BASELINE], found {report.performance}"
        )

    coverage = workbook["Coverage Matrix"]
    coverage_names = {cell_text(coverage.cell(row=row, column=1).value) for row in range(2, 10)}
    missing_scenarios = set(SCENARIOS.values()) - coverage_names
    if missing_scenarios:
        report.errors.append(f"Coverage Matrix missing scenarios: {sorted(missing_scenarios)}")
    return report


def print_report(report: Report, path: Path) -> None:
    """Print a readable summary."""
    print(f"Validating {path}")
    print(f"Cases: {sum(report.areas.values())}")
    areas = ", ".join(f"{area}={report.areas.get(area, 0)}" for area in AREA_TARGETS)
    print(f"Area counts: {areas}")
    print("Scenario counts:")
    for key, name in SCENARIOS.items():
        print(f"  {key} {name}: {report.scenarios.get(key, 0)}")
    repos = ", ".join(
        f"{repo}={report.repos.get(repo, 0)}" for repo in ("smolagents", "oracle", "n/a")
    )
    print(f"Repo counts: {repos}")
    print(f"Regression cases: {report.regression}; performance placeholders: {report.performance}")
    for warning in report.warnings:
        print(f"WARNING: {warning}")
    for error in report.errors:
        print(f"ERROR: {error}")
    print("PASS" if report.ok else f"FAILED with {len(report.errors)} error(s)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate Test Cases structure, expected results, numbered steps, GT/RT citations, "
            "and scenario coverage in out/QA_Workbook.xlsx."
        )
    )
    parser.add_argument(
        "--workbook",
        type=Path,
        default=DEFAULT_WORKBOOK,
        help="workbook to validate (default: out/QA_Workbook.xlsx)",
    )
    args = parser.parse_args(argv)
    try:
        report = validate(args.workbook)
    except (OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print_report(report, args.workbook)
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
