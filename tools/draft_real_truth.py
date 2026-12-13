"""Draft candidate facts from the real test repo for author review.

This tool never verifies anything. It scans the cloned smolagents package with
``ast``/``pathlib`` and writes ``real-truth/REAL_TRUTH.draft.json`` so the author
can turn selected candidates into questions, citations and evidence.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path
from typing import Any

TOOLKIT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPO = TOOLKIT_ROOT / "test-repo"
DEFAULT_PACKAGE = Path("src/smolagents")
DEFAULT_OUTPUT = TOOLKIT_ROOT / "real-truth" / "REAL_TRUTH.draft.json"
DEFAULT_CALLERS = (
    "AgentMemory",
    "FinalAnswerStep",
    "TaskStep",
    "InferenceClientModel",
    "load_model",
    "get_source",
    "populate_template",
    "load_tool",
    "validate_tool_attributes",
)


def module_name(path: Path, package: Path) -> str:
    """Return the dotted import name for a file inside the package."""
    parts = list(path.relative_to(package).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(["smolagents", *parts])


def first_doc_line(node: ast.AST) -> str:
    """Return the first non-empty docstring line, if any."""
    docstring = ast.get_docstring(node) or ""
    for line in docstring.splitlines():
        if line.strip():
            return line.strip()
    return ""


def import_targets(tree: ast.Module, module: str, is_package: bool) -> list[dict[str, Any]]:
    """Collect imports that point at other modules inside the package."""
    context = module if is_package else module.rsplit(".", 1)[0] if "." in module else ""
    edges: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level:
                base = context
                for _ in range(node.level - 1):
                    base = base.rsplit(".", 1)[0] if "." in base else ""
                target = ".".join(part for part in (base, node.module) if part)
                if node.names:
                    edges.setdefault(target, set()).update(alias.name for alias in node.names)
                if not node.module:
                    for alias in node.names:
                        edges.setdefault(f"{base}.{alias.name}", set())
            elif node.module and node.module.split(".")[0] == "smolagents":
                edges.setdefault(node.module, set()).update(alias.name for alias in node.names)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "smolagents":
                    edges.setdefault(alias.name, set())
    return [
        {"target": target, "names": sorted(names), "verified_by": "draft"}
        for target, names in sorted(edges.items())
    ]


def callers_for(tree: ast.Module, symbol: str) -> list[dict[str, Any]]:
    """Find approximate callers of ``symbol`` by call name inside one module."""
    found: list[dict[str, Any]] = []

    def visit(node: ast.AST, context: list[str]) -> None:
        if isinstance(node, ast.Call):
            name = None
            if isinstance(node.func, ast.Name):
                name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                name = node.func.attr
            if name == symbol:
                found.append(
                    {
                        "line": node.lineno,
                        "caller": ".".join(context) if context else "<module>",
                        "verified_by": "draft",
                    }
                )
        if isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            for child in node.body:
                visit(child, [*context, node.name])
        else:
            for child in ast.iter_child_nodes(node):
                visit(child, context)

    visit(tree, [])
    return found


def assignment_literal(tree: ast.Module, name: str) -> Any:
    """Return a literal assigned at module level, if resolvable."""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = [target.id for target in node.targets if isinstance(target, ast.Name)]
            if name in targets:
                try:
                    return ast.literal_eval(node.value)
                except (ValueError, TypeError):
                    return None
    return None


def build_draft(
    repo_root: Path, package_relative: Path, caller_symbols: list[str]
) -> dict[str, Any]:
    """Scan the package and return a JSON-serializable draft document."""
    package = repo_root / package_relative
    if not package.is_dir():
        raise FileNotFoundError(f"package directory not found: {package}")

    classes: list[dict[str, Any]] = []
    public_functions: list[dict[str, Any]] = []
    import_graph: list[dict[str, Any]] = []
    callers: dict[str, list[dict[str, Any]]] = {symbol: [] for symbol in caller_symbols}
    files: list[dict[str, Any]] = []
    total_lines = 0
    version: Any = None

    paths = sorted(package.rglob("*.py"))
    for path in paths:
        if "__pycache__" in path.parts:
            continue
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        relative = path.relative_to(repo_root).as_posix()
        module = module_name(path, package)
        line_count = len(source.splitlines())
        total_lines += line_count
        files.append(
            {
                "path": relative,
                "module": module,
                "lines": line_count,
                "verified_by": "draft",
            }
        )
        if path.name == "__init__.py":
            version = assignment_literal(tree, "__version__")

        import_graph.append(
            {
                "source": relative,
                "module": module,
                "imports": import_targets(tree, module, path.name == "__init__.py"),
                "verified_by": "draft",
            }
        )

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                classes.append(
                    {
                        "name": node.name,
                        "module": module,
                        "path": relative,
                        "line": node.lineno,
                        "bases": [ast.unparse(base) for base in node.bases],
                        "methods": [
                            item.name
                            for item in node.body
                            if isinstance(item, ast.FunctionDef | ast.AsyncFunctionDef)
                        ],
                        "docstring": first_doc_line(node),
                        "verified_by": "draft",
                    }
                )
            elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                if node.name.startswith("_"):
                    continue
                args = [
                    arg.arg
                    for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs
                ]
                public_functions.append(
                    {
                        "name": node.name,
                        "module": module,
                        "path": relative,
                        "line": node.lineno,
                        "args": args,
                        "docstring": first_doc_line(node),
                        "verified_by": "draft",
                    }
                )

        for symbol in caller_symbols:
            for caller in callers_for(tree, symbol):
                callers[symbol].append(
                    {
                        "module": module,
                        "path": relative,
                        **caller,
                    }
                )

    largest_files = sorted(files, key=lambda item: (-item["lines"], item["path"]))[:10]
    return {
        "metadata": {
            "generated_by": "tools/draft_real_truth.py",
            "repo_root": str(repo_root),
            "package": package_relative.as_posix(),
            "python_files": len(files),
            "total_lines": total_lines,
            "version": version,
            "verified_by": "draft",
            "warning": (
                "Candidates only. Nothing here is verified. The author must review, "
                "edit and delete candidates before any fact is used."
            ),
        },
        "candidates": {
            "classes": classes,
            "public_functions": public_functions,
            "import_graph": import_graph,
            "approximate_callers": [
                {
                    "symbol": symbol,
                    "approximate": True,
                    "callers": sorted(
                        callers[symbol], key=lambda item: (item["path"], item["line"])
                    ),
                    "verified_by": "draft",
                }
                for symbol in caller_symbols
            ],
            "largest_files": largest_files,
        },
    }


def main(argv: list[str] | None = None) -> int:
    """Generate the draft candidate JSON."""
    parser = argparse.ArgumentParser(
        description=(
            "Scan test-repo/src/smolagents with ast/pathlib and write candidate "
            "facts for author review. Candidates are never verified."
        )
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=DEFAULT_REPO,
        help="path to the cloned real test repository (default: test-repo)",
    )
    parser.add_argument(
        "--package",
        type=Path,
        default=DEFAULT_PACKAGE,
        help="package directory relative to the repo root (default: src/smolagents)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="draft JSON output path (default: real-truth/REAL_TRUTH.draft.json)",
    )
    parser.add_argument(
        "--callers",
        nargs="+",
        default=list(DEFAULT_CALLERS),
        help="symbols for approximate call-name caller search",
    )
    args = parser.parse_args(argv)

    try:
        draft = build_draft(args.repo_root.resolve(), args.package, args.callers)
    except (OSError, SyntaxError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(draft, indent=2) + "\n", encoding="utf-8")
    metadata = draft["metadata"]
    print(
        f"Scanned {metadata['python_files']} Python files "
        f"({metadata['total_lines']} lines) in {metadata['package']}."
    )
    print(f"Wrote draft candidates to {args.output}")
    print("Draft only: author review and evidence are still required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
