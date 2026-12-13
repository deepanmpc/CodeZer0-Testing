"""Tests for the non-UI H2 workflow harness."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import consistency_report  # noqa: E402
import h2_workflow as harness  # noqa: E402
import score_answers as scorer  # noqa: E402

TOOLKIT_ROOT = Path(__file__).resolve().parents[2]
ORACLE_REPO = TOOLKIT_ROOT / "oracle-repo"
FIXTURES = TOOLKIT_ROOT / "tests" / "fixtures" / "answers"

HEADERS = [
    "Test Case ID",
    "Area",
    "Scenario",
    "Preconditions",
    "Test Data/Question",
    "Status",
    "Repo",
    "Evidence",
]


def write_workbook(path: Path) -> None:
    """Create a small workbook shaped like the generated assessment workbook."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Test Cases"
    sheet.append(HEADERS)
    sheet.append(
        [
            "TC-REPO-01",
            "REPO",
            "Repository understanding",
            "Pinned repo indexed.",
            "Question: Where is the package source?",
            "Not Run",
            "smolagents",
            "",
        ]
    )
    sheet.append(
        [
            "TC-FUP-01",
            "FUP",
            "Repeated and follow-up questions",
            "Pinned repo indexed.",
            "Question: What is the default model?",
            "Not Run",
            "smolagents",
            "",
        ]
    )
    sheet.append(
        [
            "TC-INS-01",
            "INS",
            "Installation and onboarding",
            "Clean profile.",
            "Marketplace query: Code0.",
            "Not Run",
            "n/a",
            "",
        ]
    )
    workbook.save(path)


def write_mapping(path: Path) -> None:
    """Create a mapping for the two answer-scored test cases."""
    path.write_text(
        "TC-ID,GT-ID or RT-ID,repo\nTC-REPO-01,RT-01,smolagents\nTC-FUP-01,RT-18,smolagents\n",
        encoding="utf-8",
    )


def fixture_paths(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Create a workbook, mapping and answers directory."""
    workbook = tmp_path / "QA_Workbook.xlsx"
    mapping = tmp_path / "mapping.csv"
    answers = tmp_path / "answers"
    answers.mkdir()
    write_workbook(workbook)
    write_mapping(mapping)
    return workbook, mapping, answers


ENVIRONMENT_TEXT = (
    "- Date: 2026-12-13\n"
    "- Operating system (name, version, architecture): macOS arm64\n"
    "- VS Code version: 1.145.0\n"
    "- Code0 version (and install source): 2.3.2 (Marketplace)\n"
    "- Python version: 3.14.3\n"
    "- Display / scaling (for UI evidence): 2x\n"
    "- Locale: en_US\n\n"
    "| Repository | URL | Pinned commit (full hash) | Release tag |\n"
    "|---|---|---|---|\n"
    "| Real test repo (`smolagents`) | https://github.com/huggingface/smolagents "
    "| abc123 | none |\n"
    "| Oracle repo (`shoplite`) | https://github.com/example/shoplite | def456 | none |\n"
)


def write_environment(path: Path) -> None:
    """Write a complete environment form."""
    path.write_text(ENVIRONMENT_TEXT, encoding="utf-8")


def write_pin(
    path: Path,
    real_url: str = "https://github.com/huggingface/smolagents",
    real_commit: str = "abc123",
    oracle_url: str = "https://github.com/example/shoplite",
    oracle_commit: str = "def456",
) -> None:
    """Write a complete pin record."""
    path.write_text(
        "Real test repository (huggingface/smolagents) - pin record\n"
        f"Repository URL: {real_url}\n"
        "Release tag: none\n"
        f"Full commit hash: {real_commit}\n\n"
        "Oracle repository (shoplite) - pin record\n"
        f"Repository URL: {oracle_url}\n"
        "Release tag: none\n"
        f"Full commit hash: {oracle_commit}\n",
        encoding="utf-8",
    )


def write_answer(path: Path, text: str = "answer") -> None:
    """Write a saved answer file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_plan_has_five_runs_and_one_chain_run(tmp_path: Path) -> None:
    workbook, mapping, answers = fixture_paths(tmp_path)
    cases = harness.load_cases(workbook)
    mappings = harness.load_mappings([mapping])
    rows, warnings = harness.build_answer_plan(cases, mappings, answers)
    assert len(rows) == 6
    assert warnings
    repo_runs = [row.run for row in rows if row.tc_id == "TC-REPO-01"]
    assert repo_runs == [1, 2, 3, 4, 5]
    chain = [row for row in rows if row.tc_id == "TC-FUP-01"]
    assert len(chain) == 1
    assert chain[0].run == 1
    assert chain[0].answer_path.endswith("TC-FUP-01_run1.txt")
    manual = harness.build_manual_plan(cases)
    assert [row.tc_id for row in manual] == ["TC-INS-01"]


def test_answer_check_reports_missing_empty_duplicate_and_unexpected(tmp_path: Path) -> None:
    workbook, mapping, answers = fixture_paths(tmp_path)
    cases = harness.load_cases(workbook)
    mappings = harness.load_mappings([mapping])
    write_answer(answers / "TC-REPO-01_run1.txt")
    write_answer(answers / "nested" / "TC-REPO-01_run1.txt")
    write_answer(answers / "TC-REPO-01_run2.txt")
    write_answer(answers / "TC-REPO-01_run3.txt")
    write_answer(answers / "TC-REPO-01_run4.txt", "")
    write_answer(answers / "TC-REPO-01_run6.txt")
    write_answer(answers / "TC-UNKNOWN-01_run1.txt")
    write_answer(answers / "TC-FUP-01_run1.txt")
    check = harness.check_answer_files(cases, mappings, answers)
    assert check.expected == 6
    assert check.present == 3
    assert "TC-REPO-01_run1.txt" in check.duplicates
    assert "TC-REPO-01_run4.txt" in check.empty
    assert "TC-REPO-01_run5.txt" in check.missing
    assert "TC-REPO-01_run6.txt" in check.unexpected
    assert "TC-UNKNOWN-01_run1.txt" in check.unexpected
    assert not check.complete


def test_plan_cli_writes_csv(tmp_path: Path) -> None:
    workbook, mapping, answers = fixture_paths(tmp_path)
    out_dir = tmp_path / "out"
    status = harness.main(
        [
            "plan",
            "--workbook",
            str(workbook),
            "--mapping",
            str(mapping),
            "--answers",
            str(answers),
            "--out-dir",
            str(out_dir),
        ]
    )
    assert status == 0
    with (out_dir / "h2_answer_plan.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 6
    assert rows[0]["TC-ID"] == "TC-REPO-01"
    with (out_dir / "h2_manual_plan.csv").open(newline="", encoding="utf-8") as handle:
        manual = list(csv.DictReader(handle))
    assert manual[0]["TC-ID"] == "TC-INS-01"


def test_check_cli_strict_exits_nonzero(tmp_path: Path) -> None:
    workbook, mapping, answers = fixture_paths(tmp_path)
    status = harness.main(
        [
            "check",
            "--strict",
            "--workbook",
            str(workbook),
            "--mapping",
            str(mapping),
            "--answers",
            str(answers),
        ]
    )
    assert status == 1


def test_pin_and_environment_parsers(tmp_path: Path) -> None:
    pin = tmp_path / "PINNED_COMMIT.txt"
    pin.write_text(
        "Real test repository (huggingface/smolagents) - pin record\n"
        "Repository URL: https://github.com/huggingface/smolagents\n"
        "Release tag: v1.0.0\n"
        "Full commit hash: abc123\n\n"
        "Oracle repository (shoplite) - pin record\n"
        "Repository URL: https://github.com/example/shoplite\n"
        "Release tag: v0.1.0\n"
        "Full commit hash: def456\n",
        encoding="utf-8",
    )
    parsed = harness.parse_pin_record(pin)
    assert parsed.real_commit == "abc123"
    assert parsed.oracle_url == "https://github.com/example/shoplite"
    environment = tmp_path / "environment.md"
    environment.write_text(
        "- Date: 2026-12-13\n"
        "- Operating system (name, version, architecture): macOS arm64\n"
        "- VS Code version:\n"
        "- Code0 version (and install source):\n"
        "- Python version: 3.14\n"
        "- Display / scaling: 2x\n"
        "- Locale: en-US\n\n"
        "| Repository | URL | Pinned commit (full hash) | Release tag |\n"
        "|---|---|---|---|\n"
        "| Real test repo (`smolagents`) | | | |\n"
        "| Oracle repo (`shoplite`) | | | |\n",
        encoding="utf-8",
    )
    missing = harness.missing_environment_fields(environment)
    assert "VS Code version" in missing
    assert "Code0 version (and install source)" in missing
    assert "environment table: Real test repo" in missing


def test_blank_pin_fields_do_not_borrow_next_line_text(tmp_path: Path) -> None:
    pin = tmp_path / "PINNED_COMMIT.txt"
    pin.write_text(
        "Real test repository (huggingface/smolagents) - pin record\n"
        "Repository URL:\n"
        "Release tag:\n"
        "Full commit hash:\n\n"
        "Oracle repository (shoplite) - pin record\n"
        "Repository URL:\n"
        "Release tag:\n"
        "Full commit hash:\n\n"
        "Rules:\n"
        "- Pin exactly ONE release tag or commit.\n",
        encoding="utf-8",
    )
    parsed = harness.parse_pin_record(pin)
    assert parsed == harness.PinRecord("", "", "", "", "", "")
    environment = tmp_path / "environment.md"
    write_environment(environment)
    blockers = harness.setup_blockers(
        pin_path=pin,
        environment_path=environment,
        test_repo=tmp_path / "no-test-repo",
        oracle_repo=tmp_path / "no-oracle-repo",
    )
    assert "real repo URL is not recorded" in blockers
    assert "real repo full commit hash is not recorded" in blockers
    assert "oracle repo URL is not recorded" in blockers
    assert "oracle repo full commit hash is not recorded" in blockers


def test_missing_test_repo_origin_is_a_blocker(tmp_path: Path, monkeypatch) -> None:
    pin = tmp_path / "PINNED_COMMIT.txt"
    write_pin(pin)
    environment = tmp_path / "environment.md"
    write_environment(environment)
    repo = tmp_path / "test-repo"
    repo.mkdir()
    monkeypatch.setattr(harness, "_git", lambda _path, *_args: "")
    blockers = harness.setup_blockers(pin, environment, repo, tmp_path / "oracle-repo")
    assert any("no origin remote" in item for item in blockers)


def test_test_repo_origin_is_compared_without_git_suffix(tmp_path: Path, monkeypatch) -> None:
    pin = tmp_path / "PINNED_COMMIT.txt"
    write_pin(pin)
    environment = tmp_path / "environment.md"
    write_environment(environment)
    repo = tmp_path / "test-repo"
    repo.mkdir()
    oracle = tmp_path / "oracle-repo"
    oracle.mkdir()

    def git_for(origin: str) -> object:
        def fake_git(_path: Path, *args: str) -> str:
            if args[:2] == ("config", "--get"):
                return origin
            if args[0] == "rev-parse":
                return "abc123"
            return ""

        return fake_git

    monkeypatch.setattr(
        harness, "_git", git_for("https://github.com/huggingface/smolagents.git")
    )
    assert harness.setup_blockers(pin, environment, repo, oracle) == []

    monkeypatch.setattr(harness, "_git", git_for("https://github.com/deepanmpc/code0-oracle-repo"))
    blockers = harness.setup_blockers(pin, environment, repo, oracle)
    assert any("test-repo origin is" in item for item in blockers)


def test_environment_parenthetical_label_counts_as_filled(tmp_path: Path) -> None:
    environment = tmp_path / "environment.md"
    write_environment(environment)
    assert harness.missing_environment_fields(environment) == []


def test_candidate_report_is_explicitly_non_confirmatory(tmp_path: Path) -> None:
    path = tmp_path / "candidates.md"
    score = scorer.RunScore(
        tc_id="TC-REPO-01",
        run=1,
        truth_id="RT-01",
        repo="smolagents",
        verdict="FAIL",
        reasons=["hallucinated: file:ghost.py"],
    )
    row = consistency_report.CaseConsistency(
        tc_id="TC-REPO-01",
        truth_id="RT-01",
        repo="smolagents",
        runs=5,
        passes=2,
        pass_rate=0.4,
        stability=0.5,
        flipflops=["fact:src/smolagents"],
        flag=consistency_report.INCONSISTENT,
    )
    cases = {
        "TC-REPO-01": harness.CaseInfo(
            tc_id="TC-REPO-01",
            area="REPO",
            scenario="Repository understanding",
            preconditions="Pinned.",
            question="Where is the package source?",
            status="Not Run",
            repo="smolagents",
            evidence="",
        )
    }
    harness.write_candidate_findings(path, [score], [row], cases, ["warning"])
    text = path.read_text(encoding="utf-8")
    assert "candidate" in text.lower()
    assert "not confirmed bugs" in text
    assert "TC-REPO-01" in text
    assert "ghost.py" in text
    assert "fact:src/smolagents" in text


def test_score_writes_reports_and_candidate_artifact(tmp_path: Path) -> None:
    outcome = harness.score_saved_answers(
        answers_dir=FIXTURES,
        mapping_paths=[FIXTURES / "mapping.csv"],
        out_dir=tmp_path,
        cases={},
        oracle_repo=ORACLE_REPO,
        test_repo=TOOLKIT_ROOT / "test-repo",
    )
    assert len(outcome.scores) == 4
    names = {path.name for path in outcome.outputs}
    assert "answer_scores.oracle.csv" in names
    assert "consistency_report.oracle.csv" in names
    assert "h2_candidate_findings.md" in names
    findings = (tmp_path / "h2_candidate_findings.md").read_text(encoding="utf-8")
    assert "not confirmed bugs" in findings
    assert "TC-XFILE-01" in findings


def test_missing_workbook_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="workbook not found"):
        harness.load_cases(tmp_path / "missing.xlsx")
