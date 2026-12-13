"""Score saved Code0 answers against oracle or real-repo ground truth.

The scorer is deliberately conservative: a FAIL is a candidate finding, not a
confirmed Code0 defect. The author reviews every finding before filing a bug.
"""

from __future__ import annotations

import argparse
import ast
import builtins
import csv
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TOOLKIT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ANSWERS = TOOLKIT_ROOT / "answers"
DEFAULT_MAPPING = DEFAULT_ANSWERS / "mapping.csv"
DEFAULT_CSV = TOOLKIT_ROOT / "out" / "answer_scores.csv"
FIXTURE_ANSWERS = TOOLKIT_ROOT / "tests" / "fixtures" / "answers"
DEFAULT_GT = TOOLKIT_ROOT / "oracle-repo" / "GROUND_TRUTH.json"
DEFAULT_RT = TOOLKIT_ROOT / "real-truth" / "REAL_TRUTH.json"

REPO_ROOTS = {
    "oracle": TOOLKIT_ROOT / "oracle-repo",
    "smolagents": TOOLKIT_ROOT / "test-repo",
}
REPO_VALUES = frozenset(REPO_ROOTS)
STATUS_VALUES = ("PASS", "PARTIAL", "FAIL")

FILE_EXTENSIONS = "py|pyi|md|txt|toml|ya?ml|json|cfg|ini|rst|html?|css|js|ts|jsx|tsx|sh|ipynb"
FILE_SUFFIXES = {
    ".py",
    ".pyi",
    ".md",
    ".txt",
    ".toml",
    ".yaml",
    ".yml",
    ".json",
    ".cfg",
    ".ini",
    ".rst",
    ".html",
    ".htm",
    ".css",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".sh",
    ".ipynb",
}
PATH_RE = re.compile(
    rf"(?<![\w/\\])(?:[A-Za-z0-9_.~-]+[\\/])*[A-Za-z0-9_.~-]+\.(?:{FILE_EXTENSIONS})(?![\w])",
    re.IGNORECASE,
)
URL_RE = re.compile(r"(?:git\+)?https?://[^\s<>()]+", re.IGNORECASE)
TRUTH_ID_RE = re.compile(r"\b(?:GT|RT)-[A-Z0-9]+(?:-[A-Z0-9]+)*\b")
ANSWER_RE = re.compile(r"^(TC-[A-Z]+-\d+)_run(\d+)\.txt$", re.IGNORECASE)
FUNCTION_RE = re.compile(r"(?<![\w.])([a-z_][A-Za-z0-9_]*)\s*\(\)")
CLASS_RE = re.compile(r"(?<![\w.])[A-Z][a-z0-9]*(?:[A-Z][a-z0-9]*)+\b")
SKIP_PARTS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".ruff_cache",
    ".pytest_cache",
    "node_modules",
}
SKIP_CLASS_WORDS = {
    "github",
    "gitlab",
    "javascript",
    "typescript",
    "shoplite",
    "huggingface",
    "litellm",
    "openai",
    "anthropic",
    "chatgpt",
    "youtube",
    "linkedin",
    "visualstudio",
    "vscode",
    "powershell",
    "macos",
    "ios",
    "devops",
    "pypi",
    "nodejs",
    "openapi",
    "ids",
    "urls",
    "apis",
}
BUILTIN_NAMES = set(dir(builtins)) | {"__name__", "__file__", "__doc__"}


@dataclass(frozen=True)
class MappingRow:
    """One test-case to ground-truth mapping."""

    tc_id: str
    truth_id: str
    repo: str


@dataclass
class RunScore:
    """Score for one saved answer run."""

    tc_id: str
    run: int
    truth_id: str
    repo: str
    verdict: str
    hits: list[str] = field(default_factory=list)
    misses: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    hallucinations: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    facts: set[str] = field(default_factory=set)


@dataclass
class ScoreReport:
    """All scores plus non-fatal input warnings."""

    scores: list[RunScore] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def normalize_path(value: str) -> str:
    """Normalize separators and punctuation around an asserted path."""
    text = value.strip().strip("`'\"()[]{}<>,;:")
    text = text.replace("\\", "/")
    text = re.sub(r"^\./+", "", text)
    text = re.sub(r"/+", "/", text)
    return text.strip("/")


def normalize_value(value: Any) -> str:
    """Return a stripped string for a truth or CSV value."""
    return "" if value is None else str(value).strip()


def fact_is_path(fact: str) -> bool:
    """Return True when a truth fact should be matched as a path."""
    text = normalize_path(fact)
    if "/" in text:
        return True
    return Path(text).suffix.lower() in FILE_SUFFIXES


def _file_parts(root: Path) -> list[Path]:
    """List repository files without caches or VCS internals."""
    files = []
    for path in root.rglob("*"):
        if not path.is_file() or SKIP_PARTS.intersection(path.parts):
            continue
        files.append(path)
    return sorted(files)


class RepoIndex:
    """Filesystem and AST symbol index used for matching and hallucination checks."""

    def __init__(self, root: Path) -> None:
        if not root.is_dir():
            raise ValueError(f"repo path is not a directory: {root}")
        self.root = root
        self.files: list[str] = []
        self._files_lower: dict[str, str] = {}
        self._basenames: dict[str, list[str]] = {}
        self.functions: set[str] = set()
        self.classes: set[str] = set()
        self.imports: set[str] = set()
        for path in _file_parts(root):
            relative = path.relative_to(root).as_posix()
            self.files.append(relative)
            self._files_lower[relative.casefold()] = relative
            self._basenames.setdefault(path.name.casefold(), []).append(relative)
            if path.suffix == ".py":
                self._index_python(path)

    def _index_python(self, path: Path) -> None:
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source)
        except (OSError, SyntaxError):
            return
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.functions.add(node.name)
            elif isinstance(node, ast.ClassDef):
                self.classes.add(node.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    self.imports.add(alias.asname or alias.name.split(".")[-1])
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    self.imports.add(alias.asname or alias.name)

    def resolve(self, candidate: str) -> list[str]:
        """Resolve a path token to one or more repository-relative files."""
        text = normalize_path(candidate).casefold()
        if not text:
            return []
        exact = self._files_lower.get(text)
        if exact:
            return [exact]
        matches = [
            original
            for lower, original in self._files_lower.items()
            if lower.endswith("/" + text) or text.endswith("/" + lower)
        ]
        if not matches and "/" not in text:
            matches = list(self._basenames.get(text, []))
        return sorted(set(matches))

    def path_exists(self, candidate: str) -> bool:
        """Return True when a path token resolves inside the target repository."""
        return bool(self.resolve(candidate))

    def path_tokens(self, text: str) -> list[str]:
        """Extract asserted file paths from free text."""
        without_urls = URL_RE.sub(" ", text)
        return [match.group(0) for match in PATH_RE.finditer(without_urls)]

    def path_fact_present(self, text: str, fact: str) -> bool:
        """Match a path fact with separators and unique basename tolerance."""
        fact_norm = normalize_path(fact).casefold()
        text_norm = text.replace("\\", "/").casefold()
        if "/" in fact_norm and fact_norm in text_norm:
            return True
        for token in self.path_tokens(text):
            token_norm = normalize_path(token).casefold()
            if not token_norm:
                continue
            if token_norm == fact_norm:
                return True
            if token_norm.endswith("/" + fact_norm):
                return True
            if fact_norm.endswith("/" + token_norm):
                resolved = self.resolve(token)
                if len(resolved) == 1:
                    return True
        return False

    def text_fact_present(self, text: str, fact: str) -> bool:
        """Match a non-path fact case-insensitively on token boundaries."""
        normalized_text = re.sub(r"\s+", " ", text.casefold())
        normalized_fact = re.sub(r"\s+", " ", fact.casefold())
        if not normalized_fact:
            return False
        pattern = rf"(?<![A-Za-z0-9]){re.escape(normalized_fact)}(?![A-Za-z0-9])"
        return re.search(pattern, normalized_text) is not None

    def fact_present(self, text: str, fact: str) -> bool:
        """Dispatch to path or text matching."""
        if fact_is_path(fact):
            return self.path_fact_present(text, fact)
        return self.text_fact_present(text, fact)

    def masked_text(self, text: str) -> str:
        """Remove paths, URLs and truth ids before symbol extraction."""
        result = URL_RE.sub(" ", text)
        result = PATH_RE.sub(" ", result)
        return TRUTH_ID_RE.sub(" ", result)

    def function_names(self, text: str) -> set[str]:
        """Return bare lowercase function calls asserted in the answer."""
        return set(FUNCTION_RE.findall(self.masked_text(text)))

    def class_names(self, text: str) -> set[str]:
        """Return CamelCase class-like tokens asserted in the answer."""
        names = set()
        for token in CLASS_RE.findall(self.masked_text(text)):
            if not any(character.islower() for character in token):
                continue
            if token.casefold() in SKIP_CLASS_WORDS:
                continue
            names.add(token)
        return names

    def hallucinations(self, text: str) -> list[str]:
        """List asserted paths, functions and classes absent from the repository."""
        missing: set[str] = set()
        for token in self.path_tokens(text):
            normalized = normalize_path(token)
            if normalized and not self.path_exists(token):
                missing.add(f"file:{normalized}")
        for name in self.function_names(text):
            if name in self.functions or name in self.imports or name in BUILTIN_NAMES:
                continue
            missing.add(f"function:{name}()")
        for name in self.class_names(text):
            if name in self.classes or name in self.imports or name in BUILTIN_NAMES:
                continue
            missing.add(f"class:{name}")
        return sorted(missing)

    def fact_set(self, text: str, entry: dict[str, Any]) -> set[str]:
        """Extract canonical facts for cross-run stability comparison."""
        facts: set[str] = set()
        for raw_fact in entry.get("must_include", []):
            fact = normalize_value(raw_fact)
            if fact and self.fact_present(text, fact):
                facts.add(f"fact:{fact.casefold()}")
        for token in self.path_tokens(text):
            normalized = normalize_path(token)
            if not normalized:
                continue
            resolved = self.resolve(token)
            if resolved:
                facts.add(f"file:{resolved[0].casefold()}")
            else:
                facts.add(f"missing-file:{normalized.casefold()}")
        for name in self.function_names(text):
            if name in BUILTIN_NAMES:
                continue
            prefix = "fn:" if name in self.functions or name in self.imports else "missing-fn:"
            facts.add(prefix + name)
        for name in self.class_names(text):
            if name in BUILTIN_NAMES:
                continue
            prefix = "class:" if name in self.classes or name in self.imports else "missing-class:"
            facts.add(prefix + name)
        return facts


def _header_key(value: str) -> str:
    """Normalize a CSV header for alias matching."""
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def load_mapping(path: Path = DEFAULT_MAPPING) -> list[MappingRow]:
    """Load and validate answers/mapping.csv."""
    if not path.is_file():
        raise ValueError(f"mapping file not found: {path}")
    rows: list[MappingRow] = []
    seen: set[str] = set()
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        headers = {_header_key(name): name for name in (reader.fieldnames or [])}
        tc_header = next(
            (headers[key] for key in ("tcid", "testcaseid", "caseid") if key in headers),
            None,
        )
        truth_header = next(
            (
                headers[key]
                for key in (
                    "gtidorrtid",
                    "truthid",
                    "groundtruthid",
                    "gtid",
                    "rtid",
                    "truth",
                )
                if key in headers
            ),
            None,
        )
        repo_header = headers.get("repo") or headers.get("repository")
        if not tc_header or not truth_header or not repo_header:
            raise ValueError(
                "mapping.csv needs TC-ID, GT-ID or RT-ID, and repo columns; "
                f"found {reader.fieldnames}"
            )
        for line_number, raw in enumerate(reader, start=2):
            tc_id = normalize_value(raw.get(tc_header)).upper()
            truth_id = normalize_value(raw.get(truth_header)).upper()
            repo = normalize_value(raw.get(repo_header)).casefold()
            if not tc_id and not truth_id and not repo:
                continue
            if not tc_id or not truth_id or not repo:
                raise ValueError(f"mapping row {line_number} is incomplete")
            if repo not in REPO_VALUES:
                raise ValueError(f"mapping row {line_number}: repo must be oracle or smolagents")
            if tc_id in seen:
                raise ValueError(f"mapping row {line_number}: duplicate TC-ID {tc_id}")
            if truth_id.startswith("GT-") and repo != "oracle":
                raise ValueError(f"mapping row {line_number}: GT ids require repo=oracle")
            if truth_id.startswith("RT-") and repo != "smolagents":
                raise ValueError(f"mapping row {line_number}: RT ids require repo=smolagents")
            if not truth_id.startswith(("GT-", "RT-")):
                raise ValueError(f"mapping row {line_number}: truth id must be GT-* or RT-*")
            seen.add(tc_id)
            rows.append(MappingRow(tc_id=tc_id, truth_id=truth_id, repo=repo))
    if not rows:
        raise ValueError(f"mapping file has no rows: {path}")
    return rows


def load_truth(
    gt_path: Path = DEFAULT_GT,
    rt_path: Path = DEFAULT_RT,
) -> dict[str, dict[str, Any]]:
    """Load both verified truth files keyed by id."""
    entries: dict[str, dict[str, Any]] = {}
    for path in (gt_path, rt_path):
        if not path.is_file():
            raise ValueError(f"truth file not found: {path}")
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError(f"truth file is not a JSON list: {path}")
        for raw in payload:
            if not isinstance(raw, dict) or "id" not in raw:
                raise ValueError(f"invalid truth entry in {path}: {raw!r}")
            entry_id = normalize_value(raw["id"])
            if entry_id in entries:
                raise ValueError(f"duplicate truth id across files: {entry_id}")
            entries[entry_id] = raw
    return entries


def resolve_repo_roots(
    mapping: list[MappingRow],
    repo_path: Path | None = None,
    oracle_repo_path: Path | None = None,
    real_repo_path: Path | None = None,
) -> dict[str, Path]:
    """Resolve repo roots from mapping and CLI overrides."""
    roots = dict(REPO_ROOTS)
    mapped_repos = {row.repo for row in mapping}
    if repo_path is not None:
        if len(mapped_repos) != 1:
            raise ValueError(
                "--repo-path is ambiguous for a mixed mapping; use "
                "--oracle-repo-path and --real-repo-path instead"
            )
        roots[next(iter(mapped_repos))] = repo_path
    if oracle_repo_path is not None:
        roots["oracle"] = oracle_repo_path
    if real_repo_path is not None:
        roots["smolagents"] = real_repo_path
    return {repo: path for repo, path in roots.items() if repo in mapped_repos}


def find_answer_runs(
    answers_dir: Path,
    mapping: list[MappingRow],
) -> tuple[dict[str, list[tuple[int, Path]]], list[str]]:
    """Find <TC-ID>_run<N>.txt files and group them by test case."""
    if not answers_dir.is_dir():
        raise ValueError(f"answers directory not found: {answers_dir}")
    mapped_ids = {row.tc_id for row in mapping}
    runs: dict[str, list[tuple[int, Path]]] = {tc_id: [] for tc_id in mapped_ids}
    warnings: list[str] = []
    for path in sorted(answers_dir.rglob("*.txt")):
        match = ANSWER_RE.match(path.name)
        if not match:
            continue
        tc_id = match.group(1).upper()
        run_number = int(match.group(2))
        if tc_id not in mapped_ids:
            warnings.append(f"answer has no mapping row: {path.name}")
            continue
        runs[tc_id].append((run_number, path))
    for tc_id in sorted(mapped_ids):
        if not runs[tc_id]:
            warnings.append(f"mapping has no answer files: {tc_id}")
            continue
        runs[tc_id].sort(key=lambda item: item[0])
        numbers = [number for number, _ in runs[tc_id]]
        duplicates = sorted({number for number in numbers if numbers.count(number) > 1})
        if duplicates:
            raise ValueError(f"{tc_id}: duplicate run numbers {duplicates}")
    return runs, warnings


def score_answer(
    answer: str,
    entry: dict[str, Any],
    index: RepoIndex,
    repo: str,
) -> tuple[list[str], list[str], list[str], list[str], str, list[str]]:
    """Score one answer and return hits, misses, violations, hallucinations, verdict, reasons."""
    if repo not in REPO_VALUES:
        raise ValueError(f"unknown repo: {repo}")
    hits: list[str] = []
    misses: list[str] = []
    for raw_fact in entry.get("must_include", []):
        fact = normalize_value(raw_fact)
        if not fact:
            continue
        if index.fact_present(answer, fact):
            hits.append(fact)
        else:
            misses.append(fact)
    violations = [
        normalize_value(fact)
        for fact in entry.get("must_not_include", [])
        if normalize_value(fact) and index.fact_present(answer, normalize_value(fact))
    ]
    hallucinations = index.hallucinations(answer)
    reasons: list[str] = []
    if misses:
        reasons.append("missing: " + ", ".join(misses))
    if violations:
        reasons.append("forbidden: " + ", ".join(violations))
    if hallucinations:
        reasons.append("hallucinated: " + ", ".join(hallucinations))
    if hallucinations or violations:
        verdict = "FAIL"
    elif misses:
        verdict = "PARTIAL" if hits else "FAIL"
        if not hits:
            reasons.append("no required facts matched")
    else:
        verdict = "PASS"
    return hits, misses, violations, hallucinations, verdict, reasons


def score_directory(
    answers_dir: Path = DEFAULT_ANSWERS,
    mapping_path: Path = DEFAULT_MAPPING,
    repo_path: Path | None = None,
    oracle_repo_path: Path | None = None,
    real_repo_path: Path | None = None,
) -> ScoreReport:
    """Score every mapped answer run and return all verdicts."""
    warnings: list[str] = []
    if (
        answers_dir.resolve() == DEFAULT_ANSWERS.resolve()
        and mapping_path.resolve() == DEFAULT_MAPPING.resolve()
        and not mapping_path.exists()
        and not any(answers_dir.rglob("*.txt"))
        and (FIXTURE_ANSWERS / "mapping.csv").is_file()
    ):
        answers_dir = FIXTURE_ANSWERS
        mapping_path = FIXTURE_ANSWERS / "mapping.csv"
        warnings.append(
            "answers/ is empty; using checked-in synthetic fixtures for a smoke test "
            "(not Code0 evidence)"
        )
    mapping = load_mapping(mapping_path)
    truth = load_truth()
    roots = resolve_repo_roots(mapping, repo_path, oracle_repo_path, real_repo_path)
    indexes = {repo: RepoIndex(root) for repo, root in roots.items()}
    runs, run_warnings = find_answer_runs(answers_dir, mapping)
    warnings.extend(run_warnings)
    report = ScoreReport(warnings=warnings)
    for row in mapping:
        entry = truth.get(row.truth_id)
        if entry is None:
            raise ValueError(f"{row.tc_id}: unknown truth id {row.truth_id}")
        expected_prefix = "GT-" if row.repo == "oracle" else "RT-"
        if not row.truth_id.startswith(expected_prefix):
            raise ValueError(f"{row.tc_id}: truth id does not match repo {row.repo}")
        index = indexes[row.repo]
        for run_number, path in runs[row.tc_id]:
            answer = path.read_text(encoding="utf-8", errors="replace")
            hits, misses, violations, hallucinations, verdict, reasons = score_answer(
                answer, entry, index, row.repo
            )
            report.scores.append(
                RunScore(
                    tc_id=row.tc_id,
                    run=run_number,
                    truth_id=row.truth_id,
                    repo=row.repo,
                    verdict=verdict,
                    hits=hits,
                    misses=misses,
                    violations=violations,
                    hallucinations=hallucinations,
                    reasons=reasons,
                    facts=index.fact_set(answer, entry),
                )
            )
    return report


def write_csv(report: ScoreReport, path: Path = DEFAULT_CSV) -> None:
    """Write detailed per-run scores to CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "TC-ID",
        "Run",
        "Truth-ID",
        "Repo",
        "Verdict",
        "Hits",
        "Misses",
        "Violations",
        "Hallucinations",
        "Reasons",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for score in report.scores:
            writer.writerow(
                {
                    "TC-ID": score.tc_id,
                    "Run": score.run,
                    "Truth-ID": score.truth_id,
                    "Repo": score.repo,
                    "Verdict": score.verdict,
                    "Hits": "; ".join(score.hits),
                    "Misses": "; ".join(score.misses),
                    "Violations": "; ".join(score.violations),
                    "Hallucinations": "; ".join(score.hallucinations),
                    "Reasons": "; ".join(score.reasons),
                }
            )


def _truncate(value: str, width: int) -> str:
    """Shorten a console cell."""
    return value if len(value) <= width else value[: width - 3] + "..."


def print_table(report: ScoreReport) -> None:
    """Print a readable per-run table and verdict summary."""
    headers = [
        "TC-ID",
        "Run",
        "Truth",
        "Repo",
        "Verdict",
        "Hits",
        "Miss",
        "Viol",
        "Hall",
        "Reasons",
    ]
    rows = [
        [
            score.tc_id,
            str(score.run),
            score.truth_id,
            score.repo,
            score.verdict,
            str(len(score.hits)),
            str(len(score.misses)),
            str(len(score.violations)),
            str(len(score.hallucinations)),
            _truncate("; ".join(score.reasons), 60) or "-",
        ]
        for score in report.scores
    ]
    widths = [
        max(len(headers[index]), *(len(row[index]) for row in rows))
        if rows
        else len(headers[index])
        for index in range(len(headers))
    ]
    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(row[index].ljust(widths[index]) for index in range(len(headers))))
    counts = Counter(score.verdict for score in report.scores)
    print(
        f"\nRuns: {len(report.scores)}; PASS={counts.get('PASS', 0)}; "
        f"PARTIAL={counts.get('PARTIAL', 0)}; FAIL={counts.get('FAIL', 0)}"
    )
    for warning in report.warnings:
        print(f"WARNING: {warning}")
    print("Candidate findings only; the author confirms defects before filing a bug.")


def main(argv: list[str] | None = None) -> int:
    """Run the answer scorer CLI."""
    parser = argparse.ArgumentParser(
        description=(
            "Score answers/<TC-ID>_run<N>.txt against GT-/RT- ground truth, "
            "reporting missing facts, forbidden facts and hallucinated references."
        )
    )
    parser.add_argument(
        "--answers",
        type=Path,
        default=DEFAULT_ANSWERS,
        help="directory containing <TC-ID>_run<N>.txt and mapping.csv",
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
        help="CSV output path (default: out/answer_scores.csv)",
    )
    args = parser.parse_args(argv)
    mapping_path = args.mapping or args.answers / "mapping.csv"
    try:
        report = score_directory(
            answers_dir=args.answers,
            mapping_path=mapping_path,
            repo_path=args.repo_path,
            oracle_repo_path=args.oracle_repo_path,
            real_repo_path=args.real_repo_path,
        )
        write_csv(report, args.csv)
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print_table(report)
    print(f"\nWrote {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
