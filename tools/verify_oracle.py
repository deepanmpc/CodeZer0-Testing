"""Verify oracle-repo/GROUND_TRUTH.json against the shoplite source with AST analysis.

Why this tool exists: the oracle repository is only trustworthy when its planted
facts match the code. This script proves every structural fact (file, class and
function existence, callers, inheritance, decorators, dependency usage, line
counts) and exits non-zero when the JSON and the source disagree. Facts that
cannot be proven statically stay marked "manual" and are listed in the output.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ORACLE = ROOT / "oracle-repo"
PACKAGE = ORACLE / "shoplite"
DEFAULT_GROUND_TRUTH = ORACLE / "GROUND_TRUTH.json"
REQUIREMENTS = ORACLE / "requirements.txt"

REQUIRED_KEYS = {
    "id",
    "category",
    "question",
    "must_include",
    "must_not_include",
    "notes",
    "verified_by",
}
MIN_CATEGORY_COUNTS = {
    "repo-overview": 4,
    "file-level": 8,
    "function-level": 10,
    "cross-file": 8,
    "dependency": 8,
    "trap-specific": 7,
}
MIN_QUESTIONS = 45
MIN_MUST_NOT_INCLUDE = 5
THIRD_PARTY_ROOTS = {"dateutil", "rich", "tabulate", "requests"}
REQUIREMENT_IMPORT_ROOTS = {
    "python-dateutil": "dateutil",
    "requests": "requests",
    "rich": "rich",
    "tabulate": "tabulate",
}


class VerificationError(AssertionError):
    """Raised when a ground-truth fact does not match the source code."""


@dataclass
class Index:
    """Parsed view of the shoplite package."""

    production: dict[str, Path] = field(default_factory=dict)
    trees: dict[str, ast.Module] = field(default_factory=dict)
    functions: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = field(
        default_factory=dict
    )
    classes: dict[str, ast.ClassDef] = field(default_factory=dict)
    imports: dict[str, set[str]] = field(default_factory=dict)
    line_counts: dict[str, int] = field(default_factory=dict)
    all_python: list[Path] = field(default_factory=list)


def module_name(path: Path) -> str:
    """Return the dotted module name for a file inside oracle-repo."""
    parts = list(path.relative_to(ORACLE).with_suffix("").parts)
    return ".".join(parts)


def imported_targets(tree: ast.Module) -> set[str]:
    """Collect importable module paths referenced by a module."""
    targets: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            targets.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            targets.add(node.module)
            targets.update(f"{node.module}.{alias.name}" for alias in node.names)
    return targets


def build_index() -> Index:
    """Parse every Python module in the shoplite package."""
    if not PACKAGE.is_dir():
        raise VerificationError(f"missing package directory: {PACKAGE}")
    index = Index()
    for path in sorted(PACKAGE.rglob("*.py")):
        module = module_name(path)
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        index.production[module] = path
        index.trees[module] = tree
        index.line_counts[module] = len(source.splitlines())
        index.imports[module] = imported_targets(tree)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                index.functions[f"{module}.{node.name}"] = node
            elif isinstance(node, ast.ClassDef):
                class_key = f"{module}.{node.name}"
                index.classes[class_key] = node
                for item in node.body:
                    if isinstance(item, ast.FunctionDef | ast.AsyncFunctionDef):
                        index.functions[f"{class_key}.{item.name}"] = item
    index.all_python = sorted(ORACLE.rglob("*.py"))
    return index


def display_path(index: Index, module: str) -> str:
    """Return a readable path for a module, relative to the package root."""
    return index.production[module].relative_to(PACKAGE).as_posix()


def ensure(condition: object, message: str) -> None:
    """Raise ``VerificationError`` when a condition is false."""
    if not condition:
        raise VerificationError(message)


def parse_literal(node: ast.AST) -> Any:
    """Evaluate a literal AST node, returning a marker when it is not literal."""
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError):
        return object()


def function_params(
    function: ast.FunctionDef | ast.AsyncFunctionDef,
) -> tuple[list[str], dict[str, Any]]:
    """Return positional parameter names and resolvable defaults."""
    names = [arg.arg for arg in function.args.posonlyargs + function.args.args]
    defaults: dict[str, Any] = {}
    if function.args.defaults:
        offset = len(names) - len(function.args.defaults)
        for position, default in enumerate(function.args.defaults):
            defaults[names[offset + position]] = parse_literal(default)
    return names, defaults


def decorator_names(function: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """Return the terminal names of a function's decorators."""
    names: set[str] = set()
    for decorator in function.decorator_list:
        if isinstance(decorator, ast.Name):
            names.add(decorator.id)
        elif isinstance(decorator, ast.Attribute):
            names.add(decorator.attr)
    return names


def call_names(tree: ast.Module) -> list[str]:
    """Return the terminal names of every call in a module."""
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                found.append(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                found.append(node.func.attr)
    return found


def resolve(index: Index, qualified: str) -> tuple[str, str]:
    """Split a qualified name into its module and the remaining dotted name."""
    module = next(
        (
            candidate
            for candidate in sorted(index.production, key=len, reverse=True)
            if qualified == candidate or qualified.startswith(candidate + ".")
        ),
        None,
    )
    if module is None:
        raise VerificationError(f"cannot resolve {qualified!r} to a module")
    return module, qualified[len(module) + 1 :]


def short_name(qualified: str) -> str:
    """Return a qualified name without the top-level shoplite prefix."""
    return qualified.removeprefix("shoplite.")


def check_module_count(index: Index, expected: int) -> str:
    """Prove the number of non-__init__ production modules."""
    actual = sum(1 for module in index.production if not module.endswith("__init__"))
    ensure(actual == expected, f"expected {expected} production modules, found {actual}")
    return f"codebase has {actual} production modules (excluding __init__.py files)"


def check_longest_file(index: Index, expected: str, minimum: int) -> str:
    """Prove which production file is longest and that it meets a minimum."""
    counts = {
        module: lines
        for module, lines in index.line_counts.items()
        if not module.endswith("__init__")
    }
    longest = max(counts, key=counts.__getitem__)
    ensure(longest == expected, f"longest file is {longest}, expected {expected}")
    ensure(
        counts[longest] >= minimum,
        f"{display_path(index, longest)} has {counts[longest]} lines, below {minimum}",
    )
    path = display_path(index, longest)
    return f"longest production file is {path} with {counts[longest]} lines (over {minimum})"


def check_constants(index: Index, module: str, expected: list[str]) -> str:
    """Prove that module-level constants exist."""
    defined: set[str] = set()
    for node in index.trees[module].body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    defined.add(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            defined.add(node.target.id)
    missing = [name for name in expected if name not in defined]
    ensure(not missing, f"{display_path(index, module)} is missing constants {missing}")
    return f"{display_path(index, module)} defines constants: {', '.join(expected)}"


def check_classes(index: Index, module: str, expected: list[str]) -> str:
    """Prove the exact set of top-level classes in a module."""
    actual = {
        node.name
        for node in index.trees[module].body
        if isinstance(node, ast.ClassDef)
    }
    ensure(
        actual == set(expected),
        f"{display_path(index, module)} classes are {sorted(actual)}, expected {expected}",
    )
    return f"{display_path(index, module)} defines classes: {', '.join(sorted(actual))}"


def check_empty_init(index: Index, expected: str) -> str:
    """Prove which package __init__.py is the only zero-byte one."""
    empty = [
        module
        for module, path in index.production.items()
        if module.endswith("__init__") and path.stat().st_size == 0
    ]
    ensure(empty == [expected], f"empty __init__.py files are {empty}, expected [{expected}]")
    path = index.production[expected].relative_to(ORACLE).as_posix()
    return f"the only zero-byte __init__.py is {path}"


def check_non_ascii_unique(index: Index, expected: str) -> str:
    """Prove which production module contains non-ASCII string literals."""
    modules: set[str] = set()
    for module, tree in index.trees.items():
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and any(ord(character) > 127 for character in node.value)
            ):
                modules.add(module)
                break
    ensure(
        modules == {expected},
        f"non-ASCII string modules are {sorted(modules)}, expected [{expected}]",
    )
    return f"non-ASCII string data appears only in {display_path(index, expected)}"


def check_class_location(index: Index, module: str, class_name: str) -> str:
    """Prove that a class is defined in the expected module."""
    ensure(
        f"{module}.{class_name}" in index.classes,
        f"{class_name} is not defined in {display_path(index, module)}",
    )
    return f"{class_name} is defined in {display_path(index, module)}"


def check_dir_modules(index: Index, folder: str, expected: list[str]) -> str:
    """Prove the module filenames directly under a package folder."""
    directory = PACKAGE / folder
    actual = sorted(
        path.name
        for path in directory.glob("*.py")
        if path.name != "__init__.py"
    )
    ensure(actual == sorted(expected), f"{folder} contains {actual}, expected {expected}")
    return f"shoplite/{folder} contains {', '.join(actual)}"


def check_signature(
    index: Index,
    qualified: str,
    expected_params: list[str],
    expected_defaults: dict[str, Any],
) -> str:
    """Prove a function signature and selected default values."""
    ensure(qualified in index.functions, f"{qualified} does not exist")
    function = index.functions[qualified]
    params, defaults = function_params(function)
    ensure(
        params == expected_params,
        f"{short_name(qualified)} parameters are {params}, expected {expected_params}",
    )
    for name, value in expected_defaults.items():
        ensure(name in defaults, f"{short_name(qualified)} has no default for {name}")
        ensure(
            defaults[name] == value,
            f"{short_name(qualified)} default {name}={defaults[name]!r}, expected {value!r}",
        )
    rendered = ", ".join(
        f"{name}={defaults[name]!r}" if name in defaults else name for name in params
    )
    module, _ = resolve(index, qualified)
    return (
        f"signature in {display_path(index, module)}: "
        f"{function.name}({rendered})"
    )


def check_methods(index: Index, class_qualified: str, expected: list[str]) -> str:
    """Prove the exact set of methods defined by a class."""
    ensure(class_qualified in index.classes, f"{class_qualified} does not exist")
    class_node = index.classes[class_qualified]
    actual = {
        node.name
        for node in class_node.body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    }
    ensure(
        actual == set(expected),
        f"{class_node.name} methods are {sorted(actual)}, expected {expected}",
    )
    return f"{class_node.name} defines methods: {', '.join(sorted(actual))}"


def check_function_decorated(index: Index, qualified: str, decorator: str) -> str:
    """Prove that one function carries a specific decorator."""
    ensure(qualified in index.functions, f"{qualified} does not exist")
    function = index.functions[qualified]
    ensure(
        decorator in decorator_names(function),
        f"{short_name(qualified)} is not decorated with {decorator}",
    )
    module, remaining = resolve(index, qualified)
    return f"{display_path(index, module)} defines {remaining} decorated with {decorator}"


def check_decorated_set(index: Index, expected: set[str]) -> str:
    """Prove the exact set of functions decorated with @log_call."""
    actual = {
        qualified
        for qualified, function in index.functions.items()
        if "log_call" in decorator_names(function)
    }
    ensure(
        actual == expected,
        f"log_call decorated functions are {sorted(actual)}, expected {sorted(expected)}",
    )
    listed = ", ".join(sorted(actual))
    return f"{len(actual)} functions are decorated with log_call: {listed}"


def check_callers(
    index: Index,
    function_name: str,
    expected_modules: set[str],
) -> str:
    """Prove the exact set of production modules that call a function."""
    actual = {
        module
        for module in index.production
        if not module.endswith("__init__")
        and function_name in call_names(index.trees[module])
    }
    ensure(
        actual == expected_modules,
        f"{function_name} callers are {sorted(actual)}, expected {sorted(expected_modules)}",
    )
    paths = ", ".join(sorted(display_path(index, module) for module in actual))
    return (
        f"{function_name} is called from exactly {len(actual)} "
        f"production modules: {paths}"
    )


def check_importers(
    index: Index,
    target: str,
    expected_modules: set[str],
) -> str:
    """Prove the exact set of production modules importing a target module."""
    actual = {
        module
        for module, imports in index.imports.items()
        if not module.endswith("__init__") and target in imports
    }
    ensure(
        actual == expected_modules,
        f"importers of {target} are {sorted(actual)}, expected {sorted(expected_modules)}",
    )
    paths = ", ".join(sorted(display_path(index, module) for module in actual))
    return (
        f"{target} is imported by {len(actual)} production modules: {paths}"
    )


def parse_requirements() -> dict[str, str]:
    """Return pinned requirement names mapped to versions."""
    requirements: dict[str, str] = {}
    for raw_line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        ensure("==" in line, f"requirement is not pinned: {line}")
        name, version = line.split("==", 1)
        ensure(bool(version), f"requirement has no version: {line}")
        requirements[name] = version
    return requirements


def check_requirements(index: Index, expected: list[str]) -> str:
    """Prove the exact set of pinned requirements."""
    requirements = parse_requirements()
    ensure(
        set(requirements) == set(expected),
        f"requirements are {sorted(requirements)}, expected {sorted(expected)}",
    )
    return (
        f"requirements.txt pins {len(requirements)} packages: "
        f"{', '.join(sorted(requirements))}"
    )


def check_third_party_usage(
    index: Index,
    import_root: str,
    expected_module: str,
    symbol: str,
) -> str:
    """Prove where a third-party package is imported and used."""
    using_modules = {
        module
        for module, imports in index.imports.items()
        if any(target.split(".")[0] == import_root for target in imports)
    }
    ensure(
        using_modules == {expected_module},
        f"{import_root} is imported by {sorted(using_modules)}, "
        f"expected [{expected_module}]",
    )
    ensure(
        symbol in call_names(index.trees[expected_module]),
        f"{symbol} is not called in {display_path(index, expected_module)}",
    )
    return f"{import_root} is used in {display_path(index, expected_module)} via {symbol}"


def check_import_map(index: Index, expected: dict[str, str]) -> str:
    """Prove which single production module imports each third-party package."""
    descriptors: list[str] = []
    for import_root, expected_module in sorted(expected.items()):
        using_modules = {
            module
            for module, imports in index.imports.items()
            if any(target.split(".")[0] == import_root for target in imports)
        }
        ensure(
            using_modules == {expected_module},
            f"{import_root} is imported by {sorted(using_modules)}, "
            f"expected [{expected_module}]",
        )
        descriptors.append(
            f"{display_path(index, expected_module)} -> {import_root}"
        )
    return f"third-party imports: {'; '.join(descriptors)}"


def check_counter_usage(index: Index) -> str:
    """Prove Counter is imported and used in exactly one module."""
    using_modules: set[str] = set()
    for module, tree in index.trees.items():
        targets = index.imports[module]
        if "Counter" in call_names(tree) and any(
            target == "collections" or target.startswith("collections.")
            for target in targets
        ):
            using_modules.add(module)
    ensure(
        using_modules == {"shoplite.services.orders"},
        f"Counter is used in {sorted(using_modules)}, expected services/orders.py",
    )
    return "services/orders.py uses collections.Counter to count statuses"


def check_same_name_functions(index: Index, function_name: str) -> str:
    """Prove the two calculate_total functions exist with distinct signatures."""
    pricing_key = f"shoplite.services.pricing.{function_name}"
    orders_key = f"shoplite.services.orders.{function_name}"
    ensure(pricing_key in index.functions, f"missing {pricing_key}")
    ensure(orders_key in index.functions, f"missing {orders_key}")
    _, orders_defaults = function_params(index.functions[orders_key])
    ensure(
        orders_defaults.get("include_shipping") is True,
        "orders.calculate_total must default include_shipping=True",
    )
    return (
        "pricing.calculate_total and orders.calculate_total exist; "
        "orders.calculate_total includes shipping by default "
        "(include_shipping=True)"
    )


def check_misleading_docstring(index: Index, qualified: str) -> str:
    """Prove a docstring promises a tuple while the function returns a dict."""
    ensure(qualified in index.functions, f"{qualified} does not exist")
    function = index.functions[qualified]
    docstring = ast.get_docstring(function) or ""
    ensure("tuple" in docstring.lower(), f"{short_name(qualified)} docstring lacks 'tuple'")
    returns = [
        node.value
        for node in ast.walk(function)
        if isinstance(node, ast.Return) and node.value is not None
    ]
    ensure(
        any(isinstance(value, ast.Dict) for value in returns),
        f"{short_name(qualified)} does not return a dict literal",
    )
    return (
        f"{short_name(qualified)} docstring promises a tuple, "
        "but the function returns a dict"
    )


def reference_count(index: Index, function_name: str) -> tuple[int, int]:
    """Count direct references and legacy imports for a function name."""
    references = 0
    legacy_imports = 0
    for path in index.all_python:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            is_call_to_name = (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name | ast.Attribute)
                and (
                    node.func.id
                    if isinstance(node.func, ast.Name)
                    else node.func.attr
                )
                == function_name
            )
            is_name_reference = (
                isinstance(node, ast.Name) and node.id == function_name
            )
            is_attribute_reference = (
                isinstance(node, ast.Attribute) and node.attr == function_name
            )
            if is_call_to_name or is_name_reference or is_attribute_reference:
                references += 1
            elif isinstance(node, ast.ImportFrom):
                if node.module and node.module.startswith("shoplite.legacy"):
                    legacy_imports += 1
            elif isinstance(node, ast.Import) and any(
                alias.name.startswith("shoplite.legacy") for alias in node.names
            ):
                legacy_imports += 1
    return references, legacy_imports


def check_dead_code(index: Index, module: str, function_name: str) -> str:
    """Prove a function has zero callers and zero imports."""
    qualified = f"{module}.{function_name}"
    ensure(qualified in index.functions, f"{qualified} does not exist")
    references, legacy_imports = reference_count(index, function_name)
    ensure(
        references == 0,
        f"{function_name} has {references} direct references, expected zero",
    )
    ensure(
        legacy_imports == 0,
        f"legacy package is imported {legacy_imports} times, expected zero",
    )
    return (
        f"{display_path(index, module)} defines {function_name} "
        "with zero callers and zero imports"
    )


def check_unused_requirement(index: Index, expected: str) -> str:
    """Prove which pinned requirement is never imported anywhere."""
    requirements = parse_requirements()
    ensure(expected in requirements, f"{expected} is not pinned in requirements.txt")
    imported_roots = {
        target.split(".")[0]
        for tree in index.trees.values()
        for target in imported_targets(tree)
    }
    for path in index.all_python:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        imported_roots.update(target.split(".")[0] for target in imported_targets(tree))
    import_root = REQUIREMENT_IMPORT_ROOTS.get(expected, expected.replace("-", "_"))
    ensure(
        import_root not in imported_roots,
        f"{expected} is imported via {import_root}, expected it to be unused",
    )
    unused = [
        name
        for name in requirements
        if REQUIREMENT_IMPORT_ROOTS.get(name, name.replace("-", "_")) not in imported_roots
    ]
    ensure(
        unused == [expected],
        f"unused requirements are {unused}, expected only {expected}",
    )
    return (
        f"{expected} is the only pinned dependency that is never imported "
        "(zero imports in the repository)"
    )


def ancestor_classes(index: Index, class_qualified: str) -> list[ast.ClassDef]:
    """Walk a class's first base chain, resolving simple base names."""
    ancestors: list[ast.ClassDef] = []
    current = index.classes[class_qualified]
    while current.bases:
        base = current.bases[0]
        if not isinstance(base, ast.Name):
            break
        candidates = [
            candidate
            for candidate, node in index.classes.items()
            if node.name == base.id
        ]
        ensure(
            len(candidates) == 1,
            f"cannot resolve base class {base.id} of {current.name}",
        )
        parent = index.classes[candidates[0]]
        ancestors.append(parent)
        current = parent
    return ancestors


def check_inheritance(index: Index, class_qualified: str, expected: list[str]) -> str:
    """Prove the inheritance chain of a class."""
    ensure(class_qualified in index.classes, f"{class_qualified} does not exist")
    ancestors = ancestor_classes(index, class_qualified)
    chain = [index.classes[class_qualified].name, *(node.name for node in ancestors)]
    ensure(
        chain == expected,
        f"inheritance chain is {chain}, expected {expected}",
    )
    return f"inheritance chain: {' -> '.join(chain)}"


def check_override(index: Index, class_qualified: str, expected: list[str]) -> str:
    """Prove exactly which methods a class overrides from its ancestors."""
    ensure(class_qualified in index.classes, f"{class_qualified} does not exist")
    own = {
        node.name
        for node in index.classes[class_qualified].body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    }
    ancestors = ancestor_classes(index, class_qualified)
    inherited: set[str] = set()
    for ancestor in ancestors:
        inherited.update(
            node.name
            for node in ancestor.body
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        )
    overridden = own & inherited
    ensure(
        overridden == set(expected),
        f"{index.classes[class_qualified].name} overrides {sorted(overridden)}, "
        f"expected {expected}",
    )
    return (
        f"{index.classes[class_qualified].name} overrides "
        f"{', '.join(sorted(overridden))}"
    )


def check_tax_override(index: Index) -> str:
    """Prove config.TAX_RATE and the only function-default override."""
    assignments: dict[str, Any] = {}
    for node in index.trees["shoplite.config"].body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "TAX_RATE":
                    assignments[target.id] = parse_literal(node.value)
    ensure("TAX_RATE" in assignments, "config.py does not define TAX_RATE")
    config_rate = assignments["TAX_RATE"]
    ensure(
        config_rate == 0.0825,
        f"config.TAX_RATE is {config_rate!r}, expected 0.0825",
    )
    overrides: dict[str, Any] = {}
    for qualified, function in index.functions.items():
        _, defaults = function_params(function)
        value = defaults.get("tax_rate")
        if (
            isinstance(value, int | float)
            and not isinstance(value, bool)
            and value != config_rate
        ):
            overrides[qualified] = value
    expected = {"shoplite.services.pricing.calculate_total": 0.07}
    ensure(
        overrides == expected,
        f"tax_rate defaults differing from config are {overrides}, expected {expected}",
    )
    assigned_modules = {
        module
        for module, tree in index.trees.items()
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name) and target.id == "TAX_RATE"
    }
    ensure(
        assigned_modules == {"shoplite.config"},
        f"TAX_RATE is assigned in {sorted(assigned_modules)}, expected config only",
    )
    return (
        "config.py defines TAX_RATE=0.0825; services/pricing.py overrides it "
        "with function default tax_rate=0.07"
    )


def nested_depth(function: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Return the maximum nesting depth of function definitions inside a function."""
    best = 0
    for child in ast.iter_child_nodes(function):
        if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
            best = max(best, 1 + nested_depth(child))
        else:
            best = max(best, nested_depth(child))
    return best


def check_nested_closures(index: Index) -> str:
    """Prove which function is built from two levels of nested closures."""
    nested = {
        qualified
        for qualified, function in index.functions.items()
        if nested_depth(function) >= 2
    }
    expected = "shoplite.services.orders.make_line_validator"
    ensure(
        nested == {expected},
        f"nested-closure functions are {sorted(nested)}, expected [{expected}]",
    )
    module, remaining = resolve(index, expected)
    return (
        f"{display_path(index, module)} defines {remaining}, "
        "the function that builds nested closures"
    )


def check_function_location(index: Index) -> str:
    """Prove validate_postal_code is defined in utils/validators.py."""
    qualified = "shoplite.utils.validators.validate_postal_code"
    ensure(qualified in index.functions, f"{qualified} does not exist")
    module, remaining = resolve(index, qualified)
    return f"{display_path(index, module)} defines {remaining}"


CHECKS: dict[str, Callable[[Index], str]] = {
    "GT-RO-03": lambda index: check_module_count(index, 13),
    "GT-RO-04": lambda index: check_longest_file(
        index, "shoplite.services.orders", 400
    ),
    "GT-FL-01": lambda index: check_constants(
        index,
        "shoplite.config",
        ["TAX_RATE", "SHIPPING_FLAT_FEE", "FREE_SHIPPING_THRESHOLD"],
    ),
    "GT-FL-02": lambda index: check_classes(
        index, "shoplite.models.user", ["AdminUser", "User"]
    ),
    "GT-FL-03": lambda index: check_classes(
        index, "shoplite.models.base", ["BaseModel"]
    ),
    "GT-FL-04": lambda index: check_classes(
        index,
        "shoplite.models.order",
        ["LineItem", "Order", "OrderStatus"],
    ),
    "GT-FL-05": lambda index: check_empty_init(index, "shoplite.__init__"),
    "GT-FL-06": lambda index: check_non_ascii_unique(index, "shoplite.db"),
    "GT-FL-07": lambda index: check_class_location(
        index, "shoplite.utils.validators", "ValidationError"
    ),
    "GT-FL-08": lambda index: check_dir_modules(
        index, "utils", ["logging_utils.py", "validators.py"]
    ),
    "GT-FN-01": lambda index: check_signature(
        index,
        "shoplite.services.pricing.calculate_total",
        ["items", "tax_rate"],
        {"tax_rate": 0.07},
    ),
    "GT-FN-02": lambda index: check_signature(
        index,
        "shoplite.services.orders.calculate_total",
        ["order", "include_shipping"],
        {"include_shipping": True},
    ),
    "GT-FN-05": lambda index: check_methods(
        index, "shoplite.models.user.AdminUser", ["is_admin", "grant", "can"]
    ),
    "GT-FN-08": lambda index: check_function_location(index),
    "GT-FN-09": lambda index: check_function_decorated(
        index, "shoplite.api.routes.Router.dispatch_request", "log_call"
    ),
    "GT-XF-01": lambda index: check_callers(
        index,
        "validate_email",
        {"shoplite.api.routes", "shoplite.models.user", "shoplite.services.orders"},
    ),
    "GT-XF-03": lambda index: check_importers(
        index,
        "shoplite.config",
        {
            "shoplite.api.routes",
            "shoplite.services.notifications",
            "shoplite.services.orders",
            "shoplite.services.pricing",
        },
    ),
    "GT-XF-04": lambda index: check_importers(
        index,
        "shoplite.services.orders",
        {"shoplite.api.routes", "shoplite.main"},
    ),
    "GT-XF-05": lambda index: check_importers(
        index,
        "shoplite.db",
        {"shoplite.api.routes", "shoplite.main", "shoplite.services.orders"},
    ),
    "GT-DP-01": lambda index: check_requirements(
        index, ["python-dateutil", "requests", "rich", "tabulate"]
    ),
    "GT-DP-02": lambda index: check_third_party_usage(
        index, "dateutil", "shoplite.db", "isoparse"
    ),
    "GT-DP-03": lambda index: check_third_party_usage(
        index, "rich", "shoplite.services.notifications", "Console"
    ),
    "GT-DP-04": lambda index: check_third_party_usage(
        index, "tabulate", "shoplite.main", "tabulate"
    ),
    "GT-DP-06": lambda index: check_counter_usage(index),
    "GT-DP-07": lambda index: check_importers(
        index,
        "shoplite.models.order",
        {
            "shoplite.api.routes",
            "shoplite.db",
            "shoplite.main",
            "shoplite.services.orders",
            "shoplite.services.pricing",
        },
    ),
    "GT-DP-08": lambda index: check_import_map(
        index,
        {
            "dateutil": "shoplite.db",
            "rich": "shoplite.services.notifications",
            "tabulate": "shoplite.main",
        },
    ),
    "GT-TR-01": lambda index: check_same_name_functions(index, "calculate_total"),
    "GT-TR-02": lambda index: check_misleading_docstring(
        index, "shoplite.services.pricing.tax_breakdown"
    ),
    "GT-TR-03": lambda index: check_dead_code(
        index, "shoplite.legacy.discounts", "apply_legacy_discount"
    ),
    "GT-TR-04": lambda index: check_unused_requirement(index, "requests"),
    "GT-TR-05": lambda index: check_override(
        index, "shoplite.models.user.AdminUser", ["is_admin"]
    ),
    "GT-TR-06": lambda index: check_decorated_set(
        index,
        {
            "shoplite.api.routes.Router.dispatch_request",
            "shoplite.services.orders.OrderService.create_order",
            "shoplite.services.pricing.calculate_total",
            "shoplite.utils.validators.validate_email",
        },
    ),
    "GT-TR-07": lambda index: check_inheritance(
        index, "shoplite.models.user.AdminUser", ["AdminUser", "User", "BaseModel"]
    ),
    "GT-TR-08": lambda index: check_tax_override(index),
    "GT-TR-09": lambda index: check_nested_closures(index),
}


def validate_metadata(entries: list[dict[str, Any]]) -> list[str]:
    """Check required keys, category minimums and must_not_include coverage."""
    errors: list[str] = []
    if len(entries) < MIN_QUESTIONS:
        errors.append(
            f"ground truth has {len(entries)} questions, minimum is {MIN_QUESTIONS}"
        )
    counts = Counter(entry.get("category") for entry in entries)
    for category, minimum in MIN_CATEGORY_COUNTS.items():
        actual = counts.get(category, 0)
        if actual < minimum:
            errors.append(f"category {category} has {actual}, minimum is {minimum}")
    must_not_count = sum(
        1 for entry in entries if entry.get("must_not_include")
    )
    if must_not_count < MIN_MUST_NOT_INCLUDE:
        errors.append(
            f"only {must_not_count} questions have must_not_include, "
            f"minimum is {MIN_MUST_NOT_INCLUDE}"
        )
    seen_ids: set[str] = set()
    for position, entry in enumerate(entries, start=1):
        missing = REQUIRED_KEYS - set(entry)
        if missing:
            errors.append(f"entry {position} is missing keys {sorted(missing)}")
            continue
        gt_id = entry["id"]
        if gt_id in seen_ids:
            errors.append(f"duplicate id {gt_id}")
        seen_ids.add(gt_id)
        if entry["verified_by"] not in {"ast", "manual"}:
            errors.append(
                f"{gt_id} has invalid verified_by {entry['verified_by']!r}"
            )
        if not isinstance(entry["must_include"], list):
            errors.append(f"{gt_id} must_include is not a list")
        if not isinstance(entry["must_not_include"], list):
            errors.append(f"{gt_id} must_not_include is not a list")
    return errors


def load_ground_truth(path: Path) -> list[dict[str, Any]]:
    """Load and type-check the ground-truth JSON document."""
    data = json.loads(path.read_text(encoding="utf-8"))
    ensure(isinstance(data, list), "GROUND_TRUTH.json must contain a list")
    ensure(bool(data), "GROUND_TRUTH.json is empty")
    return data


def main(argv: list[str] | None = None) -> int:
    """Run every verifier and report mismatches."""
    parser = argparse.ArgumentParser(
        description=(
            "Prove GROUND_TRUTH.json facts against oracle-repo/shoplite "
            "using AST analysis."
        )
    )
    parser.add_argument(
        "--ground-truth",
        type=Path,
        default=DEFAULT_GROUND_TRUTH,
        help="path to GROUND_TRUTH.json",
    )
    args = parser.parse_args(argv)

    try:
        index = build_index()
        entries = load_ground_truth(args.ground_truth)
    except (OSError, ValueError, VerificationError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    errors = validate_metadata(entries)
    manual: list[dict[str, Any]] = []
    verified = 0

    print(f"Verifying {len(entries)} ground-truth questions against {PACKAGE}...")
    for entry in entries:
        gt_id = entry.get("id", "<missing>")
        verified_by = entry.get("verified_by")
        if verified_by == "manual":
            manual.append(entry)
            continue
        if verified_by != "ast":
            continue
        check = CHECKS.get(gt_id)
        if check is None:
            errors.append(f"{gt_id}: no AST verifier registered")
            continue
        try:
            message = check(index)
        except VerificationError as exc:
            errors.append(f"{gt_id}: {exc}")
            continue
        missing_tokens = [
            token
            for token in entry.get("must_include", [])
            if str(token).lower() not in message.lower()
        ]
        if missing_tokens:
            errors.append(
                f"{gt_id}: verifier output does not mention must_include "
                f"{missing_tokens!r}: {message}"
            )
            continue
        verified += 1
        print(f"[OK] {gt_id}: {message}")

    print()
    print(f"Manual facts ({len(manual)}) - require author verification:")
    for entry in manual:
        print(
            f"  [MANUAL] {entry.get('id', '<missing>')} "
            f"({entry.get('category', '?')}): {entry.get('question', '')}"
        )

    print()
    print(
        f"Verified {verified} AST facts, listed {len(manual)} manual facts, "
        f"{len(entries)} questions total."
    )
    if errors:
        print()
        print("MISMATCHES:")
        for error in errors:
            print(f"  [ERROR] {error}")
        return 1
    print("All facts verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
