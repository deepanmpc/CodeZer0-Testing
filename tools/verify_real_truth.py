"""Verify REAL_TRUTH.json against the pinned real test repository.

AST-checkable facts (symbols, base classes, import edges, files, line counts,
dataclass fields) are proved directly. Every entry must also carry an author
``evidence`` citation ``path:line``; the cited line must exist and mention the
fact symbol. The tool exits non-zero until all evidence is filled and correct.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

TOOLKIT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPO = TOOLKIT_ROOT / "test-repo"
DEFAULT_TRUTH = TOOLKIT_ROOT / "real-truth" / "REAL_TRUTH.json"
REQUIRED_KEYS = {
    "id",
    "category",
    "question",
    "must_include",
    "must_not_include",
    "notes",
    "verified_by",
    "evidence",
}
MIN_QUESTIONS = 15
MIN_CATEGORY_COUNTS = {
    "repo-overview": 3,
    "file-level": 4,
    "function-level": 4,
    "cross-file": 4,
    "dependency": 3,
    "follow-up-chain": 2,
}
EVIDENCE_PATTERN = re.compile(r"^(?P<path>.+):(?P<line>\d+)$")
ID_PATTERN = re.compile(r"^RT-\d{2,}$")


class VerificationError(Exception):
    """Raised when a fact or evidence citation cannot be proved."""


def ensure(condition: object, message: str) -> None:
    """Raise ``VerificationError`` when a condition is false."""
    if not condition:
        raise VerificationError(message)


class RepoIndex:
    """Parsed, cached view of the real test repository."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        if not self.root.is_dir():
            raise VerificationError(f"repository root not found: {self.root}")
        self._trees: dict[Path, ast.Module] = {}
        self._sources: dict[Path, str] = {}

    def resolve(self, relative: str) -> Path:
        """Resolve a repo-relative path and refuse escapes."""
        path = (self.root / relative).resolve()
        ensure(
            path == self.root or self.root in path.parents,
            f"path escapes repository: {relative}",
        )
        return path

    def source(self, path: Path) -> str:
        """Read a source file once."""
        if path not in self._sources:
            self._sources[path] = path.read_text(encoding="utf-8")
        return self._sources[path]

    def tree(self, path: Path) -> ast.Module:
        """Parse a source file once."""
        if path not in self._trees:
            self._trees[path] = ast.parse(self.source(path), filename=str(path))
        return self._trees[path]

    def module_name(self, path: Path) -> str:
        """Return the dotted module name used for import resolution."""
        parts = list(path.relative_to(self.root).with_suffix("").parts)
        if parts and parts[0] == "src":
            parts = parts[1:]
        if parts and parts[-1] == "__init__":
            parts.pop()
        return ".".join(parts)

    def imported_modules(self, path: Path) -> set[str]:
        """Return every module imported by a file, including local imports."""
        tree = self.tree(path)
        module = self.module_name(path)
        context = module if path.name == "__init__" else module.rsplit(".", 1)[0]
        targets: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.level:
                    base = context
                    for _ in range(node.level - 1):
                        base = base.rsplit(".", 1)[0] if "." in base else ""
                    if node.module:
                        targets.add(".".join(part for part in (base, node.module) if part))
                    else:
                        targets.update(f"{base}.{alias.name}" for alias in node.names)
                elif node.module:
                    targets.add(node.module)
            elif isinstance(node, ast.Import):
                targets.update(alias.name for alias in node.names)
        return targets


def terminal_name(node: ast.AST) -> str:
    """Return the terminal name of a base-class expression."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return terminal_name(node.value)
    return ast.unparse(node)


def find_symbol(
    index: RepoIndex,
    path_text: str,
    name: str,
    symbol_type: str,
    parent: str | None = None,
) -> ast.AST:
    """Find a class, function or method at a repo-relative path."""
    path = index.resolve(path_text)
    ensure(path.is_file(), f"file not found: {path_text}")
    tree = index.tree(path)
    scope: list[ast.stmt] = tree.body
    if parent:
        parents = [
            node
            for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == parent
        ]
        ensure(bool(parents), f"parent class {parent} not found in {path_text}")
        scope = parents[0].body
    nodes: list[ast.AST] = []
    for node in scope:
        is_class = symbol_type == "class" and isinstance(node, ast.ClassDef)
        is_function = symbol_type in {"function", "method"} and isinstance(
            node, ast.FunctionDef | ast.AsyncFunctionDef
        )
        if (is_class or is_function) and node.name == name:
            nodes.append(node)
    ensure(bool(nodes), f"{symbol_type} {name} not found in {path_text}")
    return nodes[0]


def check_file(index: RepoIndex, check: dict[str, Any]) -> None:
    """Prove that a repo-relative file exists."""
    path = index.resolve(check["path"])
    ensure(path.is_file(), f"file not found: {check['path']}")


def check_symbol(index: RepoIndex, check: dict[str, Any]) -> None:
    """Prove that a symbol exists at its path (and optional line)."""
    node = find_symbol(
        index,
        check["path"],
        check["name"],
        check.get("symbol_type", "class"),
        check.get("parent"),
    )
    expected_line = check.get("line")
    if expected_line is not None:
        ensure(
            node.lineno == expected_line,
            f"{check['name']} is at line {node.lineno}, expected {expected_line}",
        )


def check_base(index: RepoIndex, check: dict[str, Any]) -> None:
    """Prove that a class lists the expected base class."""
    node = find_symbol(index, check["path"], check["name"], "class")
    ensure(isinstance(node, ast.ClassDef), f"{check['name']} is not a class")
    bases = {terminal_name(base) for base in node.bases}
    ensure(
        check["base"] in bases,
        f"{check['name']} bases are {sorted(bases)}, expected {check['base']}",
    )


def check_import(index: RepoIndex, check: dict[str, Any]) -> None:
    """Prove that a file imports the expected module."""
    path = index.resolve(check["path"])
    ensure(path.is_file(), f"file not found: {check['path']}")
    imported = index.imported_modules(path)
    ensure(
        check["module"] in imported,
        f"{check['path']} does not import {check['module']}",
    )


def check_import_symbol(index: RepoIndex, check: dict[str, Any]) -> None:
    """Prove that a file imports a specific symbol from a module."""
    path = index.resolve(check["path"])
    ensure(path.is_file(), f"file not found: {check['path']}")
    tree = index.tree(path)
    module = index.module_name(path)
    context = module if path.name == "__init__" else module.rsplit(".", 1)[0]
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level:
            base = context
            for _ in range(node.level - 1):
                base = base.rsplit(".", 1)[0] if "." in base else ""
            source = ".".join(part for part in (base, node.module) if part)
        else:
            source = node.module or ""
        if source == check["module"] and any(
            alias.name == check["name"] for alias in node.names
        ):
            return
    raise VerificationError(
        f"{check['path']} does not import {check['name']} from {check['module']}"
    )


def check_line_count(index: RepoIndex, check: dict[str, Any]) -> None:
    """Prove a file's line count (exact ``value`` or ``min``)."""
    path = index.resolve(check["path"])
    ensure(path.is_file(), f"file not found: {check['path']}")
    actual = len(index.source(path).splitlines())
    if "value" in check:
        ensure(
            actual == check["value"],
            f"{check['path']} has {actual} lines, expected {check['value']}",
        )
    if "min" in check:
        ensure(
            actual >= check["min"],
            f"{check['path']} has {actual} lines, expected at least {check['min']}",
        )


def check_class_fields(index: RepoIndex, check: dict[str, Any]) -> None:
    """Prove the ordered annotated field names of a class."""
    node = find_symbol(index, check["path"], check["name"], "class")
    ensure(isinstance(node, ast.ClassDef), f"{check['name']} is not a class")
    fields = [
        item.target.id
        for item in node.body
        if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)
    ]
    ensure(
        fields == check["fields"],
        f"{check['name']} fields are {fields}, expected {check['fields']}",
    )


CHECKERS = {
    "file": check_file,
    "symbol": check_symbol,
    "base": check_base,
    "import": check_import,
    "import_symbol": check_import_symbol,
    "line_count": check_line_count,
    "class_fields": check_class_fields,
}


def validate_metadata(entries: list[dict[str, Any]]) -> list[str]:
    """Check required keys, category minimums and identity rules."""
    errors: list[str] = []
    if len(entries) < MIN_QUESTIONS:
        errors.append(f"ground truth has {len(entries)} questions, minimum is {MIN_QUESTIONS}")
    counts: dict[str, int] = {}
    for entry in entries:
        category = entry.get("category")
        counts[category] = counts.get(category, 0) + 1
    for category, minimum in MIN_CATEGORY_COUNTS.items():
        actual = counts.get(category, 0)
        if actual < minimum:
            errors.append(f"category {category} has {actual}, minimum is {minimum}")
    seen_ids: set[str] = set()
    for position, entry in enumerate(entries, start=1):
        missing = REQUIRED_KEYS - set(entry)
        if missing:
            errors.append(f"entry {position} is missing keys {sorted(missing)}")
            continue
        gt_id = entry["id"]
        if not isinstance(gt_id, str) or not ID_PATTERN.match(gt_id):
            errors.append(f"entry {position} has invalid id {gt_id!r}")
        if gt_id in seen_ids:
            errors.append(f"duplicate id {gt_id}")
        seen_ids.add(gt_id)
        if entry["verified_by"] not in {"ast", "author-grep"}:
            errors.append(f"{gt_id} has invalid verified_by {entry['verified_by']!r}")
        if not isinstance(entry["must_include"], list) or not entry["must_include"]:
            errors.append(f"{gt_id} must_include must be a non-empty list")
        if not isinstance(entry["must_not_include"], list):
            errors.append(f"{gt_id} must_not_include is not a list")
        if not isinstance(entry["notes"], str):
            errors.append(f"{gt_id} notes is not a string")
        if not isinstance(entry["evidence"], str) or not entry["evidence"].strip():
            errors.append(f"{gt_id} is missing author evidence (path:line)")
        checks = entry.get("checks", [])
        if not isinstance(checks, list):
            errors.append(f"{gt_id} checks is not a list")
        else:
            for check in checks:
                if not isinstance(check, dict) or check.get("kind") not in CHECKERS:
                    errors.append(f"{gt_id} has invalid machine check {check!r}")
    return errors


def evidence_tokens(entry: dict[str, Any]) -> list[str]:
    """Return symbols the cited evidence line is expected to mention."""
    tokens: set[str] = set()
    for check in entry.get("checks", []):
        kind = check.get("kind")
        if kind in {"symbol", "base", "class_fields"}:
            tokens.add(check["name"])
            if check.get("base"):
                tokens.add(check["base"])
            if kind == "class_fields":
                tokens.update(check.get("fields", []))
        elif kind == "import":
            tokens.add(check["module"].rsplit(".", 1)[-1])
        elif kind == "import_symbol":
            tokens.add(check["name"])
            tokens.add(check["module"].rsplit(".", 1)[-1])
        elif kind in {"file", "line_count"}:
            tokens.add(Path(check["path"]).stem)
    tokens.update(str(item) for item in entry.get("evidence_contains", []))
    if not tokens:
        for token in entry.get("must_include", []):
            text = str(token)
            if (
                re.search(r"[A-Za-z]", text)
                and "/" not in text
                and "\\" not in text
                and not text.endswith(".py")
                and not re.fullmatch(r"[\d.]+", text)
            ):
                tokens.add(text)
    return sorted(tokens)


def check_evidence(index: RepoIndex, entry: dict[str, Any]) -> None:
    """Require a valid path:line citation whose text mentions a fact symbol."""
    evidence = entry.get("evidence")
    ensure(isinstance(evidence, str) and evidence.strip(), "missing author evidence")
    match = EVIDENCE_PATTERN.match(evidence.strip())
    ensure(bool(match), f"evidence must be path:line, got {evidence!r}")
    path = index.resolve(match.group("path"))
    ensure(path.is_file(), f"evidence file not found: {match.group('path')}")
    line_number = int(match.group("line"))
    lines = index.source(path).splitlines()
    ensure(
        1 <= line_number <= len(lines),
        f"evidence line {line_number} is outside {match.group('path')} "
        f"(1..{len(lines)})",
    )
    text = lines[line_number - 1].strip()
    ensure(bool(text), f"evidence line {evidence} is blank")
    tokens = evidence_tokens(entry)
    ensure(bool(tokens), f"{entry.get('id')} has no evidence symbol to check")
    ensure(
        any(token.lower() in text.lower() for token in tokens),
        f"evidence line {evidence} does not mention any of {tokens}",
    )


def verify_entries(
    index: RepoIndex, entries: list[dict[str, Any]]
) -> list[str]:
    """Run machine checks and evidence checks for every entry."""
    errors: list[str] = []
    for entry in entries:
        gt_id = entry.get("id", "<missing>")
        try:
            check_evidence(index, entry)
        except VerificationError as exc:
            errors.append(f"{gt_id}: {exc}")
        for check in entry.get("checks", []):
            checker = CHECKERS.get(check.get("kind"))
            if checker is None:
                continue
            try:
                checker(index, check)
            except VerificationError as exc:
                errors.append(f"{gt_id}: {exc}")
    return errors


def load_truth(path: Path) -> list[dict[str, Any]]:
    """Load and type-check the real-truth JSON document."""
    data = json.loads(path.read_text(encoding="utf-8"))
    ensure(isinstance(data, list), "REAL_TRUTH.json must contain a list")
    ensure(bool(data), "REAL_TRUTH.json is empty")
    return data


def main(argv: list[str] | None = None) -> int:
    """Verify the author-reviewed real ground truth."""
    parser = argparse.ArgumentParser(
        description=(
            "Prove AST-checkable REAL_TRUTH.json facts and require author "
            "path:line evidence for every question."
        )
    )
    parser.add_argument(
        "--truth",
        type=Path,
        default=DEFAULT_TRUTH,
        help="path to REAL_TRUTH.json (default: real-truth/REAL_TRUTH.json)",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=DEFAULT_REPO,
        help="path to the cloned real test repository (default: test-repo)",
    )
    args = parser.parse_args(argv)

    if not args.truth.is_file():
        print(
            f"ERROR: {args.truth} not found. The final truth file is written only "
            "after author review and must contain author evidence.",
            file=sys.stderr,
        )
        return 1

    try:
        index = RepoIndex(args.repo_root)
        entries = load_truth(args.truth)
    except (OSError, ValueError, VerificationError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    errors = validate_metadata(entries)
    errors.extend(verify_entries(index, entries))

    print(f"Verifying {len(entries)} real-truth questions against {index.root}...")
    for error in errors:
        print(f"  [ERROR] {error}")
    if errors:
        print(f"\nFAILED with {len(errors)} error(s).")
        return 1
    print(f"All {len(entries)} questions verified with author evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
