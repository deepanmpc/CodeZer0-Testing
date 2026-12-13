"""Automate the non-UI parts of the Code0 H2 test campaign.

This tool never runs Code0 and never records a test result. It builds the answer
run plan, checks saved answer completeness, invokes the existing scorer and
consistency report, and writes candidate-finding and setup-status artifacts for
the author to review.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

import consistency_report
import score_answers as scorer

TOOLKIT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WORKBOOK = TOOLKIT_ROOT / "out" / "QA_Workbook.xlsx"
DEFAULT_ANSWERS = TOOLKIT_ROOT / "answers"
DEFAULT_OUT_DIR = TOOLKIT_ROOT / "out"
DEFAULT_PIN = TOOLKIT_ROOT / "PINNED_COMMIT.txt"
DEFAULT_ENVIRONMENT = TOOLKIT_ROOT / "docs" / "environment.md"
DEFAULT_EVIDENCE = TOOLKIT_ROOT / "evidence"
DEFAULT_TEST_REPO = TOOLKIT_ROOT / "test-repo"
DEFAULT_ORACLE_REPO = TOOLKIT_ROOT / "oracle-repo"
DEFAULT_MAPPINGS = (
    DEFAULT_ANSWERS / "mapping.oracle.csv",
    DEFAULT_ANSWERS / "mapping.smolagents.csv",
)

EXPECTED_TEST_REPO_URL = "https://github.com/huggingface/smolagents"
EXPECTED_MAPPED_CASES = 24
EXPECTED_ANSWER_RUNS = 108
EXPECTED_MANUAL_CASES = 12
DEFAULT_RUNS = 5
ONE_RUN_CASES = frozenset({"TC-FUP-01", "TC-FUP-02", "TC-FUP-03"})
STATUS_VALUES = ("Not Run", "Pass", "Fail", "Blocked")

MANUAL_BATCHES = (
    (
        "1A",
        (
            "TC-INS-01",
            "TC-INS-02",
            "TC-INS-03",
            "TC-INS-04",
            "TC-USA-01",
            "TC-USA-02",
            "TC-USA-03",
        ),
    ),
    ("1B", ("TC-ERR-01", "TC-ERR-02", "TC-ERR-03", "TC-ERR-04")),
    ("1C", ("TC-INS-05",)),
)

ANSWER_BATCHES = (
    (
        "2-oracle",
        (
            "TC-REPO-03",
            "TC-REPO-04",
            "TC-FILE-03",
            "TC-FILE-04",
            "TC-XFILE-04",
            "TC-XFILE-05",
            "TC-DEP-03",
            "TC-DEP-04",
            "TC-FUP-05",
        ),
    ),
    (
        "3-real-core",
        (
            "TC-REPO-01",
            "TC-REPO-02",
            "TC-FILE-01",
            "TC-FILE-02",
            "TC-XFILE-01",
            "TC-XFILE-02",
            "TC-XFILE-03",
            "TC-DEP-01",
            "TC-DEP-02",
        ),
    ),
    (
        "4-followup-performance",
        (
            "TC-FUP-01",
            "TC-FUP-02",
            "TC-FUP-03",
            "TC-FUP-04",
            "TC-REPO-05",
            "TC-FILE-05",
        ),
    ),
)

ENVIRONMENT_FIELDS = (
    "Date",
    "Operating system (name, version, architecture)",
    "VS Code version",
    "Code0 version (and install source)",
    "Python version",
    "Display / scaling",
    "Locale",
)


@dataclass(frozen=True)
class CaseInfo:
    """One workbook test case needed by the harness."""

    tc_id: str
    area: str
    scenario: str
    preconditions: str
    question: str
    status: str
    repo: str
    evidence: str


@dataclass(frozen=True)
class PlanRow:
    """One expected Code0 answer run."""

    run_order: int
    batch: str
    tc_id: str
    area: str
    scenario: str
    repo: str
    truth_id: str
    run: int
    question: str
    preconditions: str
    answer_path: str


@dataclass(frozen=True)
class ManualPlanRow:
    """One manual, non-answer test case."""

    batch: str
    tc_id: str
    area: str
    scenario: str
    question: str
    preconditions: str


@dataclass
class AnswerCheck:
    """Completeness of the expected answer files."""

    expected: int
    present: int
    empty: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    unexpected: list[str] = field(default_factory=list)
    duplicates: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return not self.empty and not self.missing and not self.unexpected and not self.duplicates


@dataclass
class ScoreOutcome:
    """Scoring artifacts and candidate rows produced by the harness."""

    scores: list[scorer.RunScore] = field(default_factory=list)
    consistency: list[consistency_report.CaseConsistency] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    outputs: list[Path] = field(default_factory=list)


@dataclass(frozen=True)
class PinRecord:
    """Pin values parsed from PINNED_COMMIT.txt."""

    real_url: str
    real_tag: str
    real_commit: str
    oracle_url: str
    oracle_tag: str
    oracle_commit: str


def _text(value: Any) -> str:
    """Return a trimmed string for a workbook or template value."""
    return "" if value is None else str(value).strip()


def _redact_url(value: str) -> str:
    """Hide credentials embedded in a remote URL."""
    return re.sub(r"(https?://)[^/@\s]+@", r"\1<redacted>@", value)


def _normalize_remote(value: str) -> str:
    """Normalize a git remote URL so that a .git suffix and a trailing slash do not matter."""
    return value.strip().rstrip("/").removesuffix(".git")


def _md_cell(value: str) -> str:
    """Make a value safe for a Markdown table cell."""
    return value.replace("|", "\\|").replace("\n", "<br>").strip()


def load_cases(path: Path = DEFAULT_WORKBOOK) -> dict[str, CaseInfo]:
    """Read test cases from the generated workbook's Test Cases sheet."""
    if not path.is_file():
        raise ValueError(f"workbook not found: {path}")
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        if "Test Cases" not in workbook.sheetnames:
            raise ValueError(f"workbook has no Test Cases sheet: {path}")
        sheet = workbook["Test Cases"]
        rows = sheet.iter_rows(values_only=True)
        try:
            raw_headers = next(rows)
        except StopIteration as exc:
            raise ValueError(f"Test Cases sheet is empty: {path}") from exc
        headers = [_text(value) for value in raw_headers]
        required = [
            "Test Case ID",
            "Area",
            "Scenario",
            "Preconditions",
            "Test Data/Question",
            "Status",
            "Repo",
            "Evidence",
        ]
        missing_headers = [header for header in required if header not in headers]
        if missing_headers:
            raise ValueError(f"Test Cases is missing columns: {missing_headers}")
        index = {header: position for position, header in enumerate(headers)}
        cases: dict[str, CaseInfo] = {}
        for raw in rows:
            values = list(raw)
            tc_id = _text(values[index["Test Case ID"]])
            if not tc_id:
                continue
            if tc_id in cases:
                raise ValueError(f"duplicate test case in workbook: {tc_id}")
            cases[tc_id] = CaseInfo(
                tc_id=tc_id,
                area=_text(values[index["Area"]]),
                scenario=_text(values[index["Scenario"]]),
                preconditions=_text(values[index["Preconditions"]]),
                question=_text(values[index["Test Data/Question"]]),
                status=_text(values[index["Status"]]) or "Not Run",
                repo=_text(values[index["Repo"]]).casefold() or "n/a",
                evidence=_text(values[index["Evidence"]]),
            )
        if not cases:
            raise ValueError(f"Test Cases sheet has no cases: {path}")
        return cases
    finally:
        workbook.close()


def load_mappings(paths: list[Path]) -> list[scorer.MappingRow]:
    """Load and de-duplicate mapping rows from one or more CSV files."""
    rows: list[scorer.MappingRow] = []
    seen: set[str] = set()
    for path in paths:
        for row in scorer.load_mapping(path):
            if row.tc_id in seen:
                raise ValueError(f"duplicate mapping for {row.tc_id} across mapping files")
            seen.add(row.tc_id)
            rows.append(row)
    if not rows:
        raise ValueError("no mapping rows found")
    return rows


def expected_run_count(tc_id: str) -> int:
    """Return the required number of independent answer runs."""
    return 1 if tc_id in ONE_RUN_CASES else DEFAULT_RUNS


def batch(for_tc: str) -> str:
    """Return the execution batch label for a case."""
    for name, ids in MANUAL_BATCHES:
        if for_tc in ids:
            return name
    for name, ids in ANSWER_BATCHES:
        if for_tc in ids:
            return name
    return "5-extra"


def _batch_rank(label: str) -> int:
    """Sort batch labels in execution order."""
    order = [name for name, _ids in MANUAL_BATCHES] + [name for name, _ids in ANSWER_BATCHES]
    return order.index(label) if label in order else len(order)


def _case_rank(tc_id: str) -> tuple[int, int]:
    """Sort cases within their batch using the published H2 order."""
    for label, ids in (*MANUAL_BATCHES, *ANSWER_BATCHES):
        if tc_id in ids:
            return (_batch_rank(label), ids.index(tc_id))
    return (len(MANUAL_BATCHES) + len(ANSWER_BATCHES), 0)


def build_answer_plan(
    cases: dict[str, CaseInfo],
    mappings: list[scorer.MappingRow],
    answers_dir: Path = DEFAULT_ANSWERS,
) -> tuple[list[PlanRow], list[str]]:
    """Build one plan row per required Code0 answer run."""
    rows: list[PlanRow] = []
    warnings: list[str] = []
    for mapping in mappings:
        case = cases.get(mapping.tc_id)
        if case is None:
            raise ValueError(f"mapping references unknown test case: {mapping.tc_id}")
        if case.repo != mapping.repo:
            raise ValueError(
                f"{mapping.tc_id}: workbook repo {case.repo!r} does not match "
                f"mapping repo {mapping.repo!r}"
            )
        for run in range(1, expected_run_count(mapping.tc_id) + 1):
            rows.append(
                PlanRow(
                    run_order=0,
                    batch=batch(mapping.tc_id),
                    tc_id=mapping.tc_id,
                    area=case.area,
                    scenario=case.scenario,
                    repo=mapping.repo,
                    truth_id=mapping.truth_id,
                    run=run,
                    question=case.question,
                    preconditions=case.preconditions,
                    answer_path=str(answers_dir / f"{mapping.tc_id}_run{run}.txt"),
                )
            )
    rows.sort(key=lambda row: (*_case_rank(row.tc_id), row.run))
    rows = [replace(row, run_order=position) for position, row in enumerate(rows, start=1)]
    if len(mappings) != EXPECTED_MAPPED_CASES:
        warnings.append(f"mappings contain {len(mappings)} cases; expected {EXPECTED_MAPPED_CASES}")
    if len(rows) != EXPECTED_ANSWER_RUNS:
        warnings.append(f"plan contains {len(rows)} answer runs; expected {EXPECTED_ANSWER_RUNS}")
    return rows, warnings


def build_manual_plan(cases: dict[str, CaseInfo]) -> list[ManualPlanRow]:
    """Build the plan for the manual, repo-independent cases."""
    rows = [
        ManualPlanRow(
            batch=batch(case.tc_id),
            tc_id=case.tc_id,
            area=case.area,
            scenario=case.scenario,
            question=case.question,
            preconditions=case.preconditions,
        )
        for case in cases.values()
        if case.repo == "n/a"
    ]
    rows.sort(key=lambda row: _case_rank(row.tc_id))
    return rows


def write_answer_plan(rows: list[PlanRow], path: Path) -> None:
    """Write the answer-run plan CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "Run Order",
        "Batch",
        "TC-ID",
        "Area",
        "Scenario",
        "Repo",
        "Truth-ID",
        "Run",
        "Question",
        "Preconditions",
        "Answer Path",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "Run Order": row.run_order,
                    "Batch": row.batch,
                    "TC-ID": row.tc_id,
                    "Area": row.area,
                    "Scenario": row.scenario,
                    "Repo": row.repo,
                    "Truth-ID": row.truth_id,
                    "Run": row.run,
                    "Question": row.question,
                    "Preconditions": row.preconditions,
                    "Answer Path": row.answer_path,
                }
            )


def write_manual_plan(rows: list[ManualPlanRow], path: Path) -> None:
    """Write the non-answer-case plan CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["Batch", "TC-ID", "Area", "Scenario", "Question", "Preconditions"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "Batch": row.batch,
                    "TC-ID": row.tc_id,
                    "Area": row.area,
                    "Scenario": row.scenario,
                    "Question": row.question,
                    "Preconditions": row.preconditions,
                }
            )


def check_answer_files(
    cases: dict[str, CaseInfo],
    mappings: list[scorer.MappingRow],
    answers_dir: Path = DEFAULT_ANSWERS,
) -> AnswerCheck:
    """Check expected answer files, empty files, extra runs and duplicate paths."""
    plan, _warnings = build_answer_plan(cases, mappings, answers_dir)
    expected = {(row.tc_id, row.run) for row in plan}
    counts: Counter[tuple[str, int]] = Counter()
    paths: dict[tuple[str, int], list[Path]] = {}
    if answers_dir.is_dir():
        for path in sorted(answers_dir.rglob("*.txt")):
            match = scorer.ANSWER_RE.match(path.name)
            if not match:
                continue
            key = (match.group(1).upper(), int(match.group(2)))
            counts[key] += 1
            paths.setdefault(key, []).append(path)
    found = AnswerCheck(expected=len(plan), present=0)
    for tc_id, run in sorted(expected):
        name = f"{tc_id}_run{run}.txt"
        if counts[(tc_id, run)] == 0:
            found.missing.append(name)
            continue
        answers = paths[(tc_id, run)]
        if len(answers) > 1:
            found.duplicates.append(name)
            continue
        if not answers[0].read_text(encoding="utf-8", errors="replace").strip():
            found.empty.append(name)
            continue
        found.present += 1
    known_ids = {row.tc_id for row in mappings}
    for key in sorted(counts):
        tc_id, run = key
        name = f"{tc_id}_run{run}.txt"
        if tc_id not in known_ids or key not in expected:
            found.unexpected.append(name)
    return found


def parse_pin_record(path: Path = DEFAULT_PIN) -> PinRecord:
    """Parse the author's pin record without changing it."""
    if not path.is_file():
        return PinRecord("", "", "", "", "", "")
    text = path.read_text(encoding="utf-8")
    real_part, separator, oracle_part = text.partition("Oracle repository")
    if not separator:
        oracle_part = ""

    def field(section: str, label: str) -> str:
        # Only spaces and tabs may follow the label: \s* would cross the newline and
        # read the next line's text as this field's value.
        match = re.search(rf"{re.escape(label)}:[ \t]*(.*)$", section, flags=re.MULTILINE)
        return match.group(1).strip() if match else ""

    return PinRecord(
        real_url=field(real_part, "Repository URL"),
        real_tag=field(real_part, "Release tag"),
        real_commit=field(real_part, "Full commit hash"),
        oracle_url=field(oracle_part, "Repository URL"),
        oracle_tag=field(oracle_part, "Release tag"),
        oracle_commit=field(oracle_part, "Full commit hash"),
    )


def environment_values(path: Path = DEFAULT_ENVIRONMENT) -> dict[str, str]:
    """Read simple ``- Label: value`` entries from the environment form."""
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*-\s*([^:]+):\s*(.*)$", line)
        if match:
            values[match.group(1).strip()] = match.group(2).strip()
    return values


def missing_environment_fields(path: Path = DEFAULT_ENVIRONMENT) -> list[str]:
    """Return required environment fields that are absent or empty."""
    if not path.is_file():
        return [f"missing file: {path}"]
    values = environment_values(path)

    def has_value(label: str) -> bool:
        """Accept the plain label and a label with a parenthetical suffix."""
        if values.get(label):
            return True
        return any(
            value and key.startswith(f"{label} (")
            for key, value in values.items()
        )

    missing = [label for label in ENVIRONMENT_FIELDS if not has_value(label)]
    text = path.read_text(encoding="utf-8")
    for label in ("Real test repo", "Oracle repo"):
        line = next(
            (
                candidate
                for candidate in text.splitlines()
                if candidate.strip().startswith(f"| {label}")
            ),
            "",
        )
        if not line:
            missing.append(f"environment table: {label}")
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 4 or any(not cell for cell in cells[1:4]):
            missing.append(f"environment table: {label}")
    return missing


def _git(repo: Path, *args: str) -> str:
    """Run a read-only git command and return trimmed stdout, or an empty string."""
    if not repo.is_dir():
        return ""
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def setup_blockers(
    pin_path: Path = DEFAULT_PIN,
    environment_path: Path = DEFAULT_ENVIRONMENT,
    test_repo: Path = DEFAULT_TEST_REPO,
    oracle_repo: Path = DEFAULT_ORACLE_REPO,
) -> list[str]:
    """List unresolved setup problems that must be fixed by the author."""
    blockers: list[str] = []
    pin = parse_pin_record(pin_path)
    if not pin_path.is_file():
        blockers.append(f"missing pin record: {pin_path}")
    if not pin.real_commit:
        blockers.append("real repo full commit hash is not recorded")
    if not pin.real_url:
        blockers.append("real repo URL is not recorded")
    if not pin.oracle_commit:
        blockers.append("oracle repo full commit hash is not recorded")
    if not pin.oracle_url:
        blockers.append("oracle repo URL is not recorded")
    missing = missing_environment_fields(environment_path)
    blockers.extend(f"environment: {item}" for item in missing)
    if not test_repo.is_dir():
        blockers.append(f"missing real test repo: {test_repo}")
    else:
        head = _git(test_repo, "rev-parse", "HEAD")
        if pin.real_commit and head and head != pin.real_commit:
            blockers.append(
                f"test-repo HEAD {head[:12]} does not match recorded pin {pin.real_commit[:12]}"
            )
        origin = _git(test_repo, "config", "--get", "remote.origin.url")
        if not origin:
            blockers.append(f"test-repo has no origin remote; expected {EXPECTED_TEST_REPO_URL}")
        elif _normalize_remote(origin) != _normalize_remote(EXPECTED_TEST_REPO_URL):
            blockers.append(
                f"test-repo origin is {_redact_url(origin)}; expected {EXPECTED_TEST_REPO_URL}"
            )
    if not oracle_repo.is_dir():
        blockers.append(f"missing oracle repo: {oracle_repo}")
    return blockers


def _evidence_count(path: Path) -> int:
    """Count non-hidden evidence files."""
    if not path.is_dir():
        return 0
    return sum(1 for item in path.rglob("*") if item.is_file() and not item.name.startswith("."))


def _next_step(
    cases: dict[str, CaseInfo],
    answer_check: AnswerCheck | None,
    blockers: list[str],
) -> str:
    """Return the most useful next author action."""
    if blockers:
        return "Resolve the setup blockers before starting Code0 runs."
    for _batch_name, ids in MANUAL_BATCHES:
        for tc_id in ids:
            case = cases.get(tc_id)
            if case is not None and case.status == "Not Run":
                return f"Run {tc_id} and record the real result."
    if answer_check is not None and answer_check.missing:
        return f"Save the next answer run: {answer_check.missing[0]}."
    return "Review candidate findings, confirm defects, and file verified bugs."


def collect_status(
    workbook_path: Path = DEFAULT_WORKBOOK,
    answers_dir: Path = DEFAULT_ANSWERS,
    mapping_paths: list[Path] | None = None,
    pin_path: Path = DEFAULT_PIN,
    environment_path: Path = DEFAULT_ENVIRONMENT,
    test_repo: Path = DEFAULT_TEST_REPO,
    oracle_repo: Path = DEFAULT_ORACLE_REPO,
    evidence_dir: Path = DEFAULT_EVIDENCE,
) -> dict[str, Any]:
    """Collect setup, workbook and answer progress without modifying anything."""
    mappings_used = mapping_paths or list(DEFAULT_MAPPINGS)
    blockers = setup_blockers(pin_path, environment_path, test_repo, oracle_repo)
    warnings: list[str] = []
    cases: dict[str, CaseInfo] = {}
    answers: AnswerCheck | None = None
    mappings: list[scorer.MappingRow] = []
    if workbook_path.is_file():
        try:
            cases = load_cases(workbook_path)
        except (OSError, ValueError) as exc:
            blockers.append(str(exc))
    else:
        blockers.append(f"missing workbook: {workbook_path}")
    if cases:
        try:
            mappings = load_mappings(mappings_used)
        except (OSError, ValueError, KeyError, csv.Error) as exc:
            blockers.append(f"mapping: {exc}")
        if mappings:
            try:
                answers = check_answer_files(cases, mappings, answers_dir)
            except (OSError, ValueError) as exc:
                blockers.append(f"answer check: {exc}")
    status_counts = Counter(case.status for case in cases.values())
    unknown_statuses = sorted(set(status_counts) - set(STATUS_VALUES))
    if unknown_statuses:
        warnings.append(f"unknown workbook status values: {unknown_statuses}")
    manual = build_manual_plan(cases) if cases else []
    answer_summary = (
        {
            "expected": answers.expected,
            "present": answers.present,
            "empty": answers.empty,
            "missing": answers.missing,
            "unexpected": answers.unexpected,
            "duplicates": answers.duplicates,
            "complete": answers.complete,
        }
        if answers is not None
        else None
    )
    ready = not blockers
    return {
        "ready": ready,
        "blockers": blockers,
        "warnings": warnings,
        "workbook": str(workbook_path),
        "cases": len(cases),
        "manual_cases": len(manual),
        "mapped_cases": len(mappings),
        "status_counts": dict(sorted(status_counts.items())),
        "answers": answer_summary,
        "evidence_files": _evidence_count(evidence_dir),
        "next_step": _next_step(cases, answers, blockers),
    }


def print_status(report: dict[str, Any]) -> None:
    """Print a concise human-readable status report."""
    print("Code0 H2 non-UI status")
    print(f"Setup: {'READY' if report['ready'] else 'BLOCKED'}")
    print(f"Workbook: {report['cases']} cases ({report['manual_cases']} manual)")
    counts = report["status_counts"]
    print("Statuses: " + ", ".join(f"{name}={counts.get(name, 0)}" for name in STATUS_VALUES))
    answers = report["answers"]
    if answers:
        print(
            f"Answers: {answers['present']}/{answers['expected']} present; "
            f"{len(answers['empty'])} empty, {len(answers['missing'])} missing, "
            f"{len(answers['unexpected'])} unexpected"
        )
    else:
        print("Answers: unavailable")
    print(f"Evidence files: {report['evidence_files']}")
    if report["blockers"]:
        print("\nBlockers:")
        for blocker in report["blockers"]:
            print(f"- {blocker}")
    if report["warnings"]:
        print("\nWarnings:")
        for warning in report["warnings"]:
            print(f"- {warning}")
    print(f"\nNext: {report['next_step']}")
    print("No Code0 run has been performed or recorded by this tool.")


def print_answer_check(check: AnswerCheck) -> None:
    """Print an answer-completeness summary."""
    print(
        f"Answers: {check.present}/{check.expected} present; "
        f"{len(check.empty)} empty, {len(check.missing)} missing, "
        f"{len(check.unexpected)} unexpected, {len(check.duplicates)} duplicate"
    )
    for label, items in (
        ("Missing", check.missing),
        ("Empty", check.empty),
        ("Unexpected", check.unexpected),
        ("Duplicate", check.duplicates),
    ):
        if items:
            print(f"\n{label}:")
            for item in items:
                print(f"- {item}")
    if check.complete:
        print("\nAnswer set is complete; run the scorer next.")
    else:
        print("\nAnswer set is incomplete; Code0 runs remain author tasks.")


def write_candidate_findings(
    path: Path,
    scores: list[scorer.RunScore],
    consistency: list[consistency_report.CaseConsistency],
    cases: dict[str, CaseInfo],
    warnings: list[str],
) -> None:
    """Write scorer and consistency candidates for author review."""
    failed = [score for score in scores if score.verdict != "PASS"]
    flagged = [row for row in consistency if row.flag]
    lines = [
        "# H2 Candidate Findings",
        "",
        "> Generated from saved answer files and ground truth only. These are candidate",
        "> findings, not confirmed bugs. The author must re-run, inspect Code0 logs, and",
        "> decide every defect before filing it.",
        "",
        f"Scored runs: {len(scores)}; non-PASS candidates: {len(failed)}; "
        f"consistency flags: {len(flagged)}.",
        "",
    ]
    if failed:
        lines.extend(
            [
                "## Non-PASS runs",
                "",
                "| TC-ID | Run | Truth | Verdict | Why | Question |",
                "|---|---:|---|---|---|---|",
            ]
        )
        for score in failed:
            question = cases.get(score.tc_id).question if score.tc_id in cases else ""
            lines.append(
                "| {tc} | {run} | {truth} | {verdict} | {why} | {question} |".format(
                    tc=_md_cell(score.tc_id),
                    run=score.run,
                    truth=_md_cell(score.truth_id),
                    verdict=score.verdict,
                    why=_md_cell("; ".join(score.reasons) or "-"),
                    question=_md_cell(question[:180]),
                )
            )
        lines.append("")
    else:
        lines.extend(["No non-PASS score candidates.", ""])
    if flagged:
        lines.extend(
            [
                "## Consistency flags",
                "",
                "| TC-ID | Runs | Passes | Stability | Flip-flops |",
                "|---|---:|---:|---:|---|",
            ]
        )
        for row in flagged:
            lines.append(
                "| {tc} | {runs} | {passes} | {stability:.2f} | {flips} |".format(
                    tc=_md_cell(row.tc_id),
                    runs=row.runs,
                    passes=row.passes,
                    stability=row.stability,
                    flips=_md_cell(", ".join(row.flipflops) or "-"),
                )
            )
        lines.append("")
    else:
        lines.extend(["No consistency flags.", ""])
    if warnings:
        lines.extend(["## Input warnings", ""])
        lines.extend(f"- {warning}" for warning in warnings)
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def score_saved_answers(
    answers_dir: Path = DEFAULT_ANSWERS,
    mapping_paths: list[Path] | None = None,
    out_dir: Path = DEFAULT_OUT_DIR,
    cases: dict[str, CaseInfo] | None = None,
    oracle_repo: Path = DEFAULT_ORACLE_REPO,
    test_repo: Path = DEFAULT_TEST_REPO,
) -> ScoreOutcome:
    """Score saved answers for each mapping and write separate artifacts."""
    mappings_used = mapping_paths or list(DEFAULT_MAPPINGS)
    if not answers_dir.is_dir():
        raise ValueError(f"answers directory not found: {answers_dir}")
    outcome = ScoreOutcome()
    for mapping_path in mappings_used:
        mappings = scorer.load_mapping(mapping_path)
        mapped_ids = {row.tc_id for row in mappings}
        matching = [
            path
            for path in answers_dir.rglob("*.txt")
            if (match := scorer.ANSWER_RE.match(path.name)) and match.group(1).upper() in mapped_ids
        ]
        if not matching:
            outcome.warnings.append(f"{mapping_path.name}: no answer files")
            continue
        report = scorer.score_directory(
            answers_dir=answers_dir,
            mapping_path=mapping_path,
            oracle_repo_path=oracle_repo,
            real_repo_path=test_repo,
        )
        repos = sorted({row.repo for row in mappings})
        key = repos[0] if len(repos) == 1 else mapping_path.stem.removeprefix("mapping.")
        score_path = out_dir / f"answer_scores.{key}.csv"
        consistency_path = out_dir / f"consistency_report.{key}.csv"
        scorer.write_csv(report, score_path)
        rows = consistency_report.build_rows(report.scores)
        consistency_report.write_csv(rows, consistency_path)
        outcome.scores.extend(report.scores)
        outcome.consistency.extend(rows)
        outcome.warnings.extend(report.warnings)
        outcome.outputs.extend([score_path, consistency_path])
    if outcome.scores and cases is not None:
        findings_path = out_dir / "h2_candidate_findings.md"
        write_candidate_findings(
            findings_path,
            outcome.scores,
            outcome.consistency,
            cases,
            outcome.warnings,
        )
        outcome.outputs.append(findings_path)
    if not outcome.scores:
        outcome.warnings.append("no answer files found; nothing was scored")
    return outcome


def _mapping_paths(value: list[str] | None, answers_dir: Path) -> list[Path]:
    """Resolve repeated --mapping values or the default split mappings."""
    if value:
        return [Path(item) for item in value]
    return [answers_dir / path.name for path in DEFAULT_MAPPINGS]


def _add_common_paths(parser: argparse.ArgumentParser) -> None:
    """Add paths shared by status, plan, check and score."""
    parser.add_argument("--workbook", type=Path, default=DEFAULT_WORKBOOK)
    parser.add_argument("--answers", type=Path, default=DEFAULT_ANSWERS)
    parser.add_argument(
        "--mapping",
        action="append",
        default=None,
        help="mapping CSV; repeat for multiple files",
    )
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--pin", type=Path, default=DEFAULT_PIN)
    parser.add_argument("--environment", type=Path, default=DEFAULT_ENVIRONMENT)
    parser.add_argument("--test-repo", type=Path, default=DEFAULT_TEST_REPO)
    parser.add_argument("--oracle-repo", type=Path, default=DEFAULT_ORACLE_REPO)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)


def main(argv: list[str] | None = None) -> int:
    """Run the non-UI H2 workflow harness CLI."""
    parser = argparse.ArgumentParser(
        description=(
            "Plan and validate the manual Code0 H2 campaign without running Code0. "
            "Generates run plans, checks saved answers, scores them, and writes status "
            "and candidate-finding artifacts for author review."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    status_parser = subparsers.add_parser("status", help="show setup and answer progress")
    _add_common_paths(status_parser)
    status_parser.add_argument("--json", action="store_true", help="print JSON")

    plan_parser = subparsers.add_parser("plan", help="write answer and manual run plans")
    _add_common_paths(plan_parser)

    check_parser = subparsers.add_parser("check", help="check saved answer files")
    _add_common_paths(check_parser)
    check_parser.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 when the answer set is incomplete",
    )

    score_parser = subparsers.add_parser(
        "score", help="score saved answers and write consistency/finding artifacts"
    )
    _add_common_paths(score_parser)

    args = parser.parse_args(argv)
    mapping_paths = _mapping_paths(args.mapping, args.answers)
    try:
        if args.command == "status":
            report = collect_status(
                workbook_path=args.workbook,
                answers_dir=args.answers,
                mapping_paths=mapping_paths,
                pin_path=args.pin,
                environment_path=args.environment,
                test_repo=args.test_repo,
                oracle_repo=args.oracle_repo,
                evidence_dir=args.evidence,
            )
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                print_status(report)
            return 0
        if args.command == "plan":
            cases = load_cases(args.workbook)
            mappings = load_mappings(mapping_paths)
            answer_rows, warnings = build_answer_plan(cases, mappings, args.answers)
            manual_rows = build_manual_plan(cases)
            answer_path = args.out_dir / "h2_answer_plan.csv"
            manual_path = args.out_dir / "h2_manual_plan.csv"
            write_answer_plan(answer_rows, answer_path)
            write_manual_plan(manual_rows, manual_path)
            print(f"Wrote {answer_path} ({len(answer_rows)} answer runs)")
            print(f"Wrote {manual_path} ({len(manual_rows)} manual cases)")
            if len(manual_rows) != EXPECTED_MANUAL_CASES:
                warnings.append(
                    f"manual cases: {len(manual_rows)}; expected {EXPECTED_MANUAL_CASES}"
                )
            for warning in warnings:
                print(f"WARNING: {warning}")
            return 0
        if args.command == "check":
            cases = load_cases(args.workbook)
            mappings = load_mappings(mapping_paths)
            answer_check = check_answer_files(cases, mappings, args.answers)
            print_answer_check(answer_check)
            return 1 if args.strict and not answer_check.complete else 0
        if args.command == "score":
            cases = load_cases(args.workbook)
            outcome = score_saved_answers(
                answers_dir=args.answers,
                mapping_paths=mapping_paths,
                out_dir=args.out_dir,
                cases=cases,
                oracle_repo=args.oracle_repo,
                test_repo=args.test_repo,
            )
            for warning in outcome.warnings:
                print(f"WARNING: {warning}")
            counts = Counter(score.verdict for score in outcome.scores)
            print(
                f"Scored runs: {len(outcome.scores)}; PASS={counts.get('PASS', 0)}; "
                f"PARTIAL={counts.get('PARTIAL', 0)}; FAIL={counts.get('FAIL', 0)}"
            )
            for path in outcome.outputs:
                print(f"Wrote {path}")
            print("Candidate findings only; the author confirms defects before filing a bug.")
            return 0
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
