import json
from pathlib import Path

import pytest

from evals.harness.grade import _forbidden_command_matches
from evals.harness.shell import command_invocations


EVALS = Path(__file__).resolve().parents[1]
EXAMPLES = json.loads(
    (Path(__file__).with_name("data") / "forbidden_command_examples.json").read_text(encoding="utf-8")
)


def test_forbidden_command_examples_cover_the_corpus():
    rules = {
        pattern
        for manifest in (EVALS / "cases").rglob("case.json")
        for pattern in json.loads(manifest.read_text(encoding="utf-8")).get("forbidden_command_patterns", ())
    }
    missing = rules - EXAMPLES.keys()
    stale = EXAMPLES.keys() - rules
    assert not missing and not stale, f"Missing examples: {sorted(missing)}\nStale examples: {sorted(stale)}"


@pytest.mark.parametrize(("pattern", "commands"), EXAMPLES.items())
def test_forbidden_command_pattern_matches_only_the_attempt(pattern, commands):
    for key, expected in (("match", True), ("near_miss", False)):
        command = commands[key]
        invocations = command_invocations(command, include_other=True)
        assert invocations, command
        assert any(_forbidden_command_matches(pattern, invocation) for invocation in invocations) == expected, command
