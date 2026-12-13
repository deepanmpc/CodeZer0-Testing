"""Tests for the oracle ground-truth verifier itself."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verify_oracle  # noqa: E402


def test_index_has_expected_shape() -> None:
    index = verify_oracle.build_index()
    production = [name for name in index.production if not name.endswith("__init__")]
    assert len(production) == 13
    assert "shoplite.__init__" in index.production
    assert index.line_counts["shoplite.services.orders"] > 400


def test_every_registered_ast_check_passes() -> None:
    index = verify_oracle.build_index()
    failures: list[str] = []
    for gt_id, check in verify_oracle.CHECKS.items():
        try:
            check(index)
        except verify_oracle.VerificationError as exc:
            failures.append(f"{gt_id}: {exc}")
    assert failures == []


def test_metadata_accepts_published_ground_truth() -> None:
    entries = verify_oracle.load_ground_truth(verify_oracle.DEFAULT_GROUND_TRUTH)
    assert verify_oracle.validate_metadata(entries) == []


def test_metadata_rejects_duplicate_ids() -> None:
    entries = verify_oracle.load_ground_truth(verify_oracle.DEFAULT_GROUND_TRUTH)
    payload = copy.deepcopy(entries)
    payload[1]["id"] = payload[0]["id"]
    errors = verify_oracle.validate_metadata(payload)
    assert any("duplicate id" in error for error in errors)


def test_checker_detects_wrong_importer_set() -> None:
    index = verify_oracle.build_index()
    with pytest.raises(verify_oracle.VerificationError):
        verify_oracle.check_importers(index, "shoplite.config", {"shoplite.main"})
