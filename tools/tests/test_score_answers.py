"""Tests for the answer scorer and its synthetic controllers."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import score_answers as scorer  # noqa: E402

TOOLKIT_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = TOOLKIT_ROOT / "tests" / "fixtures" / "answers"
ORACLE_REPO = TOOLKIT_ROOT / "oracle-repo"


def write_repo(tmp_path: Path, extra_orders: bool = False) -> Path:
    """Create a small synthetic repo with real and resolvable paths."""
    repo = tmp_path / "repo"
    services = repo / "shoplite" / "services"
    services.mkdir(parents=True)
    (services / "orders.py").write_text(
        "class OrderService:\n    pass\n\ndef calculate_total():\n    return 0\n",
        encoding="utf-8",
    )
    legacy = repo / "shoplite" / "legacy"
    legacy.mkdir(parents=True)
    (legacy / "discounts.py").write_text("def apply_legacy_discount():\n    return 0\n")
    if extra_orders:
        (legacy / "orders.py").write_text("def old_orders():\n    return 0\n")
    return repo


def test_path_matching_is_separator_and_basename_tolerant(tmp_path: Path) -> None:
    index = scorer.RepoIndex(write_repo(tmp_path))
    assert index.fact_present("See services\\orders.py for the service.", "services/orders.py")
    assert index.fact_present("The file is orders.py.", "services/orders.py")
    assert index.fact_present("The file is shoplite/services/orders.py.", "orders.py")
    assert not index.fact_present("The file is missing.py.", "services/orders.py")


def test_ambiguous_basename_is_not_accepted(tmp_path: Path) -> None:
    index = scorer.RepoIndex(write_repo(tmp_path, extra_orders=True))
    assert not index.fact_present("See orders.py.", "services/orders.py")
    assert index.fact_present("See services/orders.py.", "services/orders.py")


def test_hallucinated_file_function_and_class_are_flagged(tmp_path: Path) -> None:
    index = scorer.RepoIndex(write_repo(tmp_path))
    entry = {
        "id": "GT-TEST-01",
        "must_include": ["services/orders.py", "calculate_total"],
        "must_not_include": [],
    }
    answer = (
        "services/orders.py defines calculate_total() and OrderService. "
        "ghost.py contains ghost_helper() and GhostClass."
    )
    hits, misses, violations, hallucinations, verdict, reasons = scorer.score_answer(
        answer, entry, index, "oracle"
    )
    assert hits == ["services/orders.py", "calculate_total"]
    assert misses == []
    assert violations == []
    assert "file:ghost.py" in hallucinations
    assert "function:ghost_helper()" in hallucinations
    assert "class:GhostClass" in hallucinations
    assert verdict == "FAIL"
    assert any(reason.startswith("hallucinated:") for reason in reasons)


def test_must_not_include_is_a_violation(tmp_path: Path) -> None:
    index = scorer.RepoIndex(write_repo(tmp_path))
    entry = {
        "id": "GT-TEST-02",
        "must_include": ["services/orders.py"],
        "must_not_include": ["legacy/discounts.py"],
    }
    hits, _misses, violations, hallucinations, verdict, reasons = scorer.score_answer(
        "services/orders.py is used, not legacy/discounts.py.", entry, index, "oracle"
    )
    assert hits == ["services/orders.py"]
    assert violations == ["legacy/discounts.py"]
    assert hallucinations == []
    assert verdict == "FAIL"
    assert any(reason.startswith("forbidden:") for reason in reasons)


def test_partial_when_only_some_expected_facts_match(tmp_path: Path) -> None:
    index = scorer.RepoIndex(write_repo(tmp_path))
    entry = {
        "id": "GT-TEST-03",
        "must_include": ["services/orders.py", "dispatch_request"],
        "must_not_include": [],
    }
    hits, misses, violations, hallucinations, verdict, _reasons = scorer.score_answer(
        "services/orders.py is the answer.", entry, index, "oracle"
    )
    assert hits == ["services/orders.py"]
    assert misses == ["dispatch_request"]
    assert violations == []
    assert hallucinations == []
    assert verdict == "PARTIAL"


def test_mapping_accepts_documented_headers(tmp_path: Path) -> None:
    mapping = tmp_path / "mapping.csv"
    mapping.write_text(
        "TC-ID,GT-ID or RT-ID,repo\nTC-REPO-01,GT-XF-05,oracle\n",
        encoding="utf-8",
    )
    rows = scorer.load_mapping(mapping)
    assert rows[0].tc_id == "TC-REPO-01"
    assert rows[0].truth_id == "GT-XF-05"
    assert rows[0].repo == "oracle"


def test_mapping_rejects_repo_truth_mismatch(tmp_path: Path) -> None:
    mapping = tmp_path / "mapping.csv"
    mapping.write_text(
        "TC-ID,GT-ID or RT-ID,repo\nTC-REPO-01,GT-XF-05,smolagents\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="require repo=oracle"):
        scorer.load_mapping(mapping)


def test_cli_scores_synthetic_fixture(tmp_path: Path) -> None:
    output = tmp_path / "scores.csv"
    status = scorer.main(
        [
            "--answers",
            str(FIXTURES),
            "--repo-path",
            str(ORACLE_REPO),
            "--csv",
            str(output),
        ]
    )
    assert status == 0
    with output.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 4
    verdicts = {row["TC-ID"]: row["Verdict"] for row in rows}
    assert verdicts["TC-REPO-01"] == "PASS"
    assert verdicts["TC-REPO-02"] == "FAIL"
    assert verdicts["TC-XFILE-01"] == "PARTIAL"
    failing = next(row for row in rows if row["TC-ID"] == "TC-REPO-02")
    assert "ghost.py" in failing["Hallucinations"]


def test_real_repo_rt_mapping_scores(tmp_path: Path) -> None:
    answers = tmp_path / "answers"
    answers.mkdir()
    (answers / "mapping.csv").write_text(
        "TC-ID,GT-ID or RT-ID,repo\nTC-REPO-03,RT-05,smolagents\n",
        encoding="utf-8",
    )
    (answers / "TC-REPO-03_run1.txt").write_text(
        "memory.py defines AgentMemory; ActionStep, PlanningStep, TaskStep, "
        "SystemPromptStep and FinalAnswerStep subclass MemoryStep.",
        encoding="utf-8",
    )
    report = scorer.score_directory(
        answers_dir=answers,
        mapping_path=answers / "mapping.csv",
        real_repo_path=TOOLKIT_ROOT / "test-repo",
    )
    assert len(report.scores) == 1
    assert report.scores[0].truth_id == "RT-05"
    assert report.scores[0].verdict == "PASS"


def test_empty_default_answers_fall_back_to_fixture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty = tmp_path / "answers"
    empty.mkdir()
    monkeypatch.setattr(scorer, "DEFAULT_ANSWERS", empty)
    monkeypatch.setattr(scorer, "DEFAULT_MAPPING", empty / "mapping.csv")
    report = scorer.score_directory(
        answers_dir=empty,
        mapping_path=empty / "mapping.csv",
        repo_path=ORACLE_REPO,
    )
    assert len(report.scores) == 4
    assert any("synthetic fixtures" in warning for warning in report.warnings)
