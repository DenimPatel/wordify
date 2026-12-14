"""Stdlib-only and Python 3.9 runtime-constraint audit (issue #222).

AGENTS.md §5.1-5.2 require the library (``algorithm/`` + ``utils/``)
to stay standard-library only and Python >=3.9 compatible. Until now
that rested on declarations alone (``dependencies = []``,
``requires-python = ">=3.9"``, the Ruff ``py39`` target), so a
non-stdlib import or a ``match`` statement in library code merged
green. These tests machine-check the declarations against the actual
sources: every imported top-level module must be on an explicit
allowlist, the pyproject declarations must still pin an empty
runtime dependency list and the 3.9 floor, every library module must
parse under the 3.9 grammar with no ``match`` node, and any module
using ``|`` in annotation position must carry
``from __future__ import annotations`` (without it, ``X | Y``
annotations fail at runtime on 3.9).

This is a grammar/import screen on the current interpreter, not
execution under a real 3.9 interpreter; that CI leg is owned by #119.
"""

import ast
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_LIBRARY_FILES = {
    "algorithm/__init__.py",
    "algorithm/cli.py",
    "algorithm/dictionary.py",
    "algorithm/trie.py",
    "algorithm/wordifier.py",
    "utils/__init__.py",
    "utils/utils.py",
}

# Exactly the stdlib top-levels the library uses today, plus the two
# internal packages. Adding a library import means updating this set
# (and justifying the new stdlib module) in the same change.
ALLOWED_TOP_LEVELS = frozenset({
    "__future__",
    "algorithm",
    "argparse",
    "collections",
    "functools",
    "importlib",
    "json",
    "pathlib",
    "re",
    "sys",
    "typing",
    "utils",
})


def _library_files():
    files = []
    for directory in ("algorithm", "utils"):
        files.extend(sorted((ROOT / directory).glob("*.py")))
    return files


def _relative(path):
    return path.relative_to(ROOT).as_posix()


def _imported_top_levels(tree):
    top_levels = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top_levels.append(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                # Relative imports stay inside this library's own
                # packages; there are none today.
                continue
            if node.module:
                top_levels.append(node.module.split(".")[0])
    return top_levels


def _has_future_annotations(tree):
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module != "__future__":
            continue
        if any(alias.name == "annotations" for alias in node.names):
            return True
    return False


def _annotation_expressions(tree):
    expressions = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.returns is not None:
                expressions.append(node.returns)
            arguments = node.args
            all_arguments = (
                list(getattr(arguments, "posonlyargs", []))
                + list(arguments.args)
                + list(arguments.kwonlyargs)
            )
            if arguments.vararg is not None:
                all_arguments.append(arguments.vararg)
            if arguments.kwarg is not None:
                all_arguments.append(arguments.kwarg)
            for argument in all_arguments:
                if argument.annotation is not None:
                    expressions.append(argument.annotation)
        elif isinstance(node, ast.AnnAssign):
            expressions.append(node.annotation)
    return expressions


def _uses_pipe_in_annotation(expression):
    return any(
        isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr)
        for node in ast.walk(expression)
    )


class TestRuntimeConstraints:

    @staticmethod
    def test_library_file_inventory_is_pinned():
        discovered = {_relative(path) for path in _library_files()}
        assert discovered == EXPECTED_LIBRARY_FILES

    @staticmethod
    def test_library_imports_are_stdlib_or_internal():
        violations = []
        used = set()
        for path in _library_files():
            tree = ast.parse(
                path.read_text(encoding="utf-8"), filename=str(path))
            for top_level in _imported_top_levels(tree):
                used.add(top_level)
                if top_level not in ALLOWED_TOP_LEVELS:
                    violations.append(f"{_relative(path)}: {top_level}")
        assert violations == [], (
            "imports outside the stdlib/internal allowlist: "
            + "; ".join(sorted(set(violations))))
        assert used == ALLOWED_TOP_LEVELS, (
            "allowlist drifted from the imports in use: "
            f"unused={sorted(ALLOWED_TOP_LEVELS - used)}")

    @staticmethod
    def test_pyproject_declares_no_runtime_dependencies_and_py39_floor():
        config = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        project = config["project"]
        assert project["dependencies"] == []
        assert project["requires-python"] == ">=3.9"

    @staticmethod
    def test_library_modules_parse_under_python39_grammar():
        failures = []
        match_type = getattr(ast, "Match", None)
        for path in _library_files():
            try:
                tree = ast.parse(
                    path.read_text(encoding="utf-8"),
                    filename=str(path),
                    feature_version=(3, 9),
                )
            except SyntaxError as exc:
                failures.append(f"{_relative(path)}: {exc}")
                continue
            if match_type is not None and any(
                    isinstance(node, match_type)
                    for node in ast.walk(tree)):
                failures.append(f"{_relative(path)}: ast.Match node")
        assert failures == [], (
            "modules failing the Python 3.9 grammar screen: "
            + "; ".join(failures))

    @staticmethod
    def test_pipe_annotations_require_future_annotations():
        failures = []
        for path in _library_files():
            tree = ast.parse(
                path.read_text(encoding="utf-8"), filename=str(path))
            if _has_future_annotations(tree):
                continue
            if any(_uses_pipe_in_annotation(expression)
                   for expression in _annotation_expressions(tree)):
                failures.append(_relative(path))
        assert failures == [], (
            "modules using `|` annotations without "
            "`from __future__ import annotations`: "
            + "; ".join(failures))
