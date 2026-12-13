"""Tests for the repeated-run consistency report."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import consistency_report  # noqa: E402
import score_answers as scorer  # noqa: E402

TOOLKIT_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = TOOLKIT_ROOT / "tests" / "fixtures" / "answers"
ORACLE_REPO = TOOLKIT_ROOT / "oracle-repo"


def test_flip_flops_and_pass_rate_are_reported() -> None:
    report = scorer.score_directory(
        answers_dir=FIXTURES,
        mapping_path=FIXTURES / "mapping.csv",
        repo_path=ORACLE_REPO,
    )
    rows = consistency_report.build_rows(report.scores)
    row = next(item for item in rows if item.tc_id == "TC-XFILE-01")
    assert row.runs == 2
    assert row.passes == 1
    assert row.pass_rate == 0.5
    assert row.flag == consistency_report.INCONSISTENT
    assert "fact:models/user.py" in row.flipflops
    assert row.stability < 1.0


def test_jaccard_handles_empty_sets() -> None:
    assert consistency_report.jaccard(set(), set()) == 1.0
    assert consistency_report.jaccard({"a"}, {"a"}) == 1.0
    assert consistency_report.jaccard({"a"}, {"b"}) == 0.0


def test_consistency_cli_writes_csv(tmp_path: Path) -> None:
    output = tmp_path / "consistency.csv"
    status = consistency_report.main(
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
    assert rows
    flagged = next(row for row in rows if row["Flag"])
    assert flagged["TC-ID"] == "TC-XFILE-01"
    assert "fact:models/user.py" in flagged["FlipFlops"]
