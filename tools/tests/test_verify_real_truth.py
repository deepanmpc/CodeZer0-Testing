"""Tests for the real-truth verifier and its synthetic fixture checks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verify_real_truth as verifier  # noqa: E402

BASE_SOURCE = """class Base:
    pass


class Child(Base):
    def method(self):
        return 1


class Record:
    first: int
    second: str
"""
OTHER_SOURCE = """from .base import Base, Child


def helper():
    return Child()
"""
CATEGORIES = (
    ["repo-overview"] * 3
    + ["file-level"] * 4
    + ["function-level"] * 4
    + ["cross-file"] * 4
    + ["dependency"] * 3
    + ["follow-up-chain"] * 2
)


def write_fixture(tmp_path: Path) -> Path:
    """Create a tiny synthetic repository with a package and two modules."""
    repo = tmp_path / "repo"
    package = repo / "src" / "pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "base.py").write_text(BASE_SOURCE, encoding="utf-8")
    (package / "other.py").write_text(OTHER_SOURCE, encoding="utf-8")
    return repo


def make_entries() -> list[dict[str, object]]:
    """Build a valid 20-question synthetic ground truth."""
    entries = []
    for position, category in enumerate(CATEGORIES, start=1):
        entries.append(
            {
                "id": f"RT-{position:02d}",
                "category": category,
                "question": f"Synthetic question {position}?",
                "must_include": ["Base"],
                "must_not_include": ["Missing"],
                "notes": "synthetic fixture fact",
                "verified_by": "ast",
                "evidence": "src/pkg/base.py:1",
                "checks": [
                    {
                        "kind": "symbol",
                        "path": "src/pkg/base.py",
                        "name": "Base",
                        "symbol_type": "class",
                        "line": 1,
                    }
                ],
            }
        )
    return entries


def test_metadata_accepts_minimum_questions() -> None:
    assert verifier.validate_metadata(make_entries()) == []


def test_metadata_rejects_too_few_questions() -> None:
    errors = verifier.validate_metadata(make_entries()[:14])
    assert any("minimum is 15" in error for error in errors)


def test_metadata_rejects_duplicate_ids() -> None:
    entries = make_entries()
    entries[1]["id"] = entries[0]["id"]
    errors = verifier.validate_metadata(entries)
    assert any("duplicate id" in error for error in errors)


def test_missing_evidence_is_rejected(tmp_path: Path) -> None:
    repo = write_fixture(tmp_path)
    index = verifier.RepoIndex(repo)
    entry = make_entries()[0]
    entry["evidence"] = ""
    errors = verifier.verify_entries(index, [entry])
    assert any("missing author evidence" in error for error in errors)


def test_evidence_line_must_mention_symbol(tmp_path: Path) -> None:
    repo = write_fixture(tmp_path)
    index = verifier.RepoIndex(repo)
    entry = make_entries()[0]
    entry["evidence"] = "src/pkg/base.py:2"
    errors = verifier.verify_entries(index, [entry])
    assert any("does not mention" in error for error in errors)


def test_evidence_line_must_exist(tmp_path: Path) -> None:
    repo = write_fixture(tmp_path)
    index = verifier.RepoIndex(repo)
    entry = make_entries()[0]
    entry["evidence"] = "src/pkg/base.py:999"
    errors = verifier.verify_entries(index, [entry])
    assert any("outside" in error for error in errors)


def test_symbol_and_base_checks(tmp_path: Path) -> None:
    repo = write_fixture(tmp_path)
    index = verifier.RepoIndex(repo)
    verifier.check_base(
        index,
        {"kind": "base", "path": "src/pkg/base.py", "name": "Child", "base": "Base"},
    )
    with pytest.raises(verifier.VerificationError):
        verifier.check_base(
            index,
            {"kind": "base", "path": "src/pkg/base.py", "name": "Child", "base": "Missing"},
        )


def test_import_check(tmp_path: Path) -> None:
    repo = write_fixture(tmp_path)
    index = verifier.RepoIndex(repo)
    verifier.check_import(
        index, {"kind": "import", "path": "src/pkg/other.py", "module": "pkg.base"}
    )
    verifier.check_import_symbol(
        index,
        {
            "kind": "import_symbol",
            "path": "src/pkg/other.py",
            "module": "pkg.base",
            "name": "Child",
        },
    )
    with pytest.raises(verifier.VerificationError):
        verifier.check_import(
            index,
            {"kind": "import", "path": "src/pkg/other.py", "module": "pkg.missing"},
        )
    with pytest.raises(verifier.VerificationError):
        verifier.check_import_symbol(
            index,
            {
                "kind": "import_symbol",
                "path": "src/pkg/other.py",
                "module": "pkg.base",
                "name": "Missing",
            },
        )


def test_line_count_and_class_fields(tmp_path: Path) -> None:
    repo = write_fixture(tmp_path)
    index = verifier.RepoIndex(repo)
    line_count = len(BASE_SOURCE.splitlines())
    verifier.check_line_count(
        index,
        {"kind": "line_count", "path": "src/pkg/base.py", "value": line_count},
    )
    verifier.check_class_fields(
        index,
        {
            "kind": "class_fields",
            "path": "src/pkg/base.py",
            "name": "Record",
            "fields": ["first", "second"],
        },
    )
    with pytest.raises(verifier.VerificationError):
        verifier.check_line_count(
            index,
            {"kind": "line_count", "path": "src/pkg/base.py", "value": line_count + 1},
        )


def test_cli_passes_with_complete_evidence(tmp_path: Path) -> None:
    repo = write_fixture(tmp_path)
    truth = tmp_path / "truth.json"
    truth.write_text(json.dumps(make_entries()), encoding="utf-8")
    assert verifier.main(["--truth", str(truth), "--repo-root", str(repo)]) == 0


def test_cli_fails_when_evidence_is_missing(tmp_path: Path) -> None:
    repo = write_fixture(tmp_path)
    entries = make_entries()
    entries[0]["evidence"] = ""
    truth = tmp_path / "truth.json"
    truth.write_text(json.dumps(entries), encoding="utf-8")
    assert verifier.main(["--truth", str(truth), "--repo-root", str(repo)]) == 1


def test_cli_fails_when_truth_is_missing(tmp_path: Path) -> None:
    repo = write_fixture(tmp_path)
    missing = tmp_path / "missing.json"
    assert verifier.main(["--truth", str(missing), "--repo-root", str(repo)]) == 1
