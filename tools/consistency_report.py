"""Report answer consistency and fact flip-flops across repeated runs.

A flag is a candidate finding for the author to investigate; the tool does not
decide whether Code0 has a bug.
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass, field
from pathlib import Path

import score_answers as scorer

TOOLKIT_ROOT = scorer.TOOLKIT_ROOT
DEFAULT_CSV = TOOLKIT_ROOT / "out" / "consistency_report.csv"
INCONSISTENT = "inconsistent – investigate"


@dataclass
class CaseConsistency:
    """Consistency summary for one test case's repeated runs."""

    tc_id: str
    truth_id: str
    repo: str
    runs: int
    passes: int
    pass_rate: float
    stability: float
    flipflops: list[str] = field(default_factory=list)
    flag: str = ""


def jaccard(left: set[str], right: set[str]) -> float:
    """Return Jaccard similarity, treating two empty sets as identical."""
    union = left | right
    if not union:
        return 1.0
    return len(left & right) / len(union)


def build_rows(scores: list[scorer.RunScore]) -> list[CaseConsistency]:
    """Aggregate per-run scores into one consistency row per test case."""
    grouped: dict[str, list[scorer.RunScore]] = {}
    for score in scores:
        grouped.setdefault(score.tc_id, []).append(score)
    rows = []
    for tc_id, case_scores in grouped.items():
        case_scores.sort(key=lambda score: score.run)
        fact_sets = [score.facts for score in case_scores]
        similarities = [
            jaccard(fact_sets[left], fact_sets[right])
            for left in range(len(fact_sets))
            for right in range(left + 1, len(fact_sets))
        ]
        stability = sum(similarities) / len(similarities) if similarities else 1.0
        union = set().union(*fact_sets) if fact_sets else set()
        intersection = set.intersection(*fact_sets) if fact_sets else set()
        flipflops = sorted(union - intersection)
        passes = sum(score.verdict == "PASS" for score in case_scores)
        runs = len(case_scores)
        pass_rate = passes / runs if runs else 0.0
        flag = INCONSISTENT if 0.2 <= pass_rate <= 0.8 else ""
        rows.append(
            CaseConsistency(
                tc_id=tc_id,
                truth_id=case_scores[0].truth_id,
                repo=case_scores[0].repo,
                runs=runs,
                passes=passes,
                pass_rate=pass_rate,
                stability=stability,
                flipflops=flipflops,
                flag=flag,
            )
        )
    return rows


def consistency_report(
    answers_dir: Path = scorer.DEFAULT_ANSWERS,
    mapping_path: Path | None = None,
    repo_path: Path | None = None,
    oracle_repo_path: Path | None = None,
    real_repo_path: Path | None = None,
) -> tuple[list[CaseConsistency], list[str]]:
    """Score all runs and return consistency rows plus input warnings."""
    report = scorer.score_directory(
        answers_dir=answers_dir,
        mapping_path=mapping_path or answers_dir / "mapping.csv",
        repo_path=repo_path,
        oracle_repo_path=oracle_repo_path,
        real_repo_path=real_repo_path,
    )
    return build_rows(report.scores), report.warnings


def write_csv(rows: list[CaseConsistency], path: Path = DEFAULT_CSV) -> None:
    """Write consistency rows to CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "TC-ID",
        "Truth-ID",
        "Repo",
        "Runs",
        "Passes",
        "PassRate",
        "Stability",
        "FlipFlops",
        "Flag",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "TC-ID": row.tc_id,
                    "Truth-ID": row.truth_id,
                    "Repo": row.repo,
                    "Runs": row.runs,
                    "Passes": row.passes,
                    "PassRate": f"{row.pass_rate:.3f}",
                    "Stability": f"{row.stability:.3f}",
                    "FlipFlops": "; ".join(row.flipflops),
                    "Flag": row.flag,
                }
            )


def print_table(rows: list[CaseConsistency], warnings: list[str]) -> None:
    """Print the consistency table and flip-flop details."""
    headers = ["TC-ID", "Runs", "Pass", "Pass rate", "Stability", "Flips", "Flag"]
    body = [
        [
            row.tc_id,
            str(row.runs),
            str(row.passes),
            f"{row.passes}/{row.runs} ({row.pass_rate:.0%})",
            f"{row.stability:.2f}",
            str(len(row.flipflops)),
            row.flag or "-",
        ]
        for row in rows
    ]
    widths = [
        max(len(headers[index]), *(len(item[index]) for item in body))
        if body
        else len(headers[index])
        for index in range(len(headers))
    ]
    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("  ".join("-" * width for width in widths))
    for item in body:
        print("  ".join(item[index].ljust(widths[index]) for index in range(len(headers))))
    for row in rows:
        if row.flipflops:
            print(f"\n{row.tc_id} flip-flops: " + ", ".join(row.flipflops))
    flagged = sum(bool(row.flag) for row in rows)
    print(f"\nCases: {len(rows)}; flagged: {flagged}")
    for warning in warnings:
        print(f"WARNING: {warning}")
    print("Candidate findings only; the author confirms defects before filing a bug.")


def main(argv: list[str] | None = None) -> int:
    """Run the consistency report CLI."""
    parser = argparse.ArgumentParser(
        description=(
            "Report pass rate, fact flip-flops and average Jaccard stability "
            "for repeated answers/<TC-ID>_run<N>.txt files."
        )
    )
    parser.add_argument(
        "--answers",
        type=Path,
        default=scorer.DEFAULT_ANSWERS,
        help="directory containing answer runs and mapping.csv",
    )
    parser.add_argument(
        "--mapping",
        type=Path,
        default=None,
        help="mapping CSV (default: <answers>/mapping.csv)",
    )
    parser.add_argument(
        "--repo-path",
        type=Path,
        default=None,
        help="override the repo root for a single-repo mapping",
    )
    parser.add_argument(
        "--oracle-repo-path",
        type=Path,
        default=None,
        help="override the oracle repo root",
    )
    parser.add_argument(
        "--real-repo-path",
        type=Path,
        default=None,
        help="override the real (test-repo) root",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV,
        help="CSV output path (default: out/consistency_report.csv)",
    )
    args = parser.parse_args(argv)
    try:
        rows, warnings = consistency_report(
            answers_dir=args.answers,
            mapping_path=args.mapping,
            repo_path=args.repo_path,
            oracle_repo_path=args.oracle_repo_path,
            real_repo_path=args.real_repo_path,
        )
        write_csv(rows, args.csv)
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print_table(rows, warnings)
    print(f"\nWrote {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
