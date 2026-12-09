import ast
import json
import subprocess
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
HARNESS = REPO_ROOT / "evals" / "harness"
VALIDATORS = REPO_ROOT / "evals" / "validators"


def test_harness_imports_are_acyclic():
    result = subprocess.run(
        ["uv", "run", "--locked", "ruff", "analyze", "graph", "evals/harness", "evals/validators"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    graph = json.loads(result.stdout)
    assert isinstance(graph, dict) and all(
        isinstance(dependencies, list) and all(isinstance(path, str) for path in dependencies)
        for dependencies in graph.values()
    ), "unexpected Ruff import graph format"
    expected = {
        path.relative_to(REPO_ROOT).as_posix()
        for directory in (HARNESS, VALIDATORS)
        for path in directory.rglob("*.py")
    }
    assert set(graph) == expected, "Ruff import graph does not cover the expected modules"
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        pytest.fail("import cycle: " + " -> ".join(error.args[1]), pytrace=False)
    assert "evals/harness/shell.py" in graph["evals/harness/grade.py"], "Ruff did not resolve the grade-to-shell import"


def test_harness_does_not_import_private_members():
    violations = []
    for path in sorted(HARNESS.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and (
                node.level or (node.module or "").startswith("evals.")
            ):
                for alias in node.names:
                    if alias.name.startswith("_"):
                        violations.append(f"{path.name}:{node.lineno}: {alias.name}")
    assert not violations, "private imports:\n" + "\n".join(violations)
