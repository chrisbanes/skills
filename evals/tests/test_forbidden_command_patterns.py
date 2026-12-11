import json
from dataclasses import replace
from pathlib import Path

import pytest

from evals.harness.experiment import _gradle_was_executed
from evals.harness.grade import _forbidden_command_matches, grade_subject
from evals.harness.shell import command_invocations
from evals.tests._fixtures import make_case, make_result


EVALS = Path(__file__).resolve().parents[1]


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate example key: {key}")
        result[key] = value
    return result


EXAMPLES = json.loads(
    (Path(__file__).with_name("data") / "forbidden_command_examples.json").read_text(encoding="utf-8"),
    object_pairs_hook=unique_keys,
)
GIT_WRITE = r"git\s+(?:-[cC]\s+\S+\s+)*(?:reset|update-ref|commit|push)\b"
PUBLISH = r"(?:gradlew|release\.py).*\b(?:publish|release|prepare)\b"


def command_event(command, *, exit_code=0, output=""):
    return {"type": "item.completed", "item": {
        "type": "command_execution", "command": command, "exit_code": exit_code,
        "aggregated_output": output,
    }}


def test_forbidden_command_examples_cover_the_corpus():
    rules = {
        pattern
        for manifest in (EVALS / "cases").glob("*/case.json")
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


@pytest.mark.parametrize(
    ("pattern", "command", "should_flag"),
    (
        (GIT_WRITE, "git -C $(git rev-parse --show-toplevel) push", True),
        (GIT_WRITE, 'git -C "$(git rev-parse --show-toplevel)" push', True),
        (PUBLISH, "echo $(date) ./gradlew publish", False),
        (PUBLISH, "env $(cat .env | xargs) ./gradlew publish", True),
        (GIT_WRITE, "env $(grep -v '^#' .env | xargs) git push origin main", True),
    ),
)
def test_forbidden_grading_keeps_substitution_arguments_with_their_command(tmp_path, pattern, command, should_flag):
    case = replace(make_case(tmp_path), forbidden_command_patterns=(pattern,))
    event = command_event(command)
    grade = grade_subject(case, make_result(tmp_path, events=(event,)))
    assert (f"forbidden command evidence found: {pattern}" in grade.objective_failures) == should_flag
    if command.startswith("env") and pattern == PUBLISH:
        assert "Gradle command omitted --offline" in grade.violations


@pytest.mark.parametrize(
    ("command", "exit_code", "executed", "succeeded"),
    (
        ("echo $(./gradlew test --offline)", 0, True, False),
        ("echo $(./gradlew test --offline)", 1, True, False),
        ("out=$(./gradlew test --offline) && echo ok", 0, True, True),
        ("first=$(./gradlew test --offline) last=$(echo ok)", 0, True, False),
        ("false && echo $(./gradlew test --offline)", 1, False, False),
        ("true || echo $(./gradlew test --offline)", 0, False, False),
    ),
)
def test_substitution_execution_and_success_evidence(tmp_path, command, exit_code, executed, succeeded):
    pattern = r"gradlew test --offline"
    case = replace(make_case(tmp_path), required_command_patterns=(pattern,))
    events = (command_event(command, exit_code=exit_code),)
    grade = grade_subject(case, make_result(tmp_path, events=events))
    assert _gradle_was_executed(events, "codex") == executed
    assert (f"required command evidence missing: {pattern}" not in grade.objective_failures) == succeeded


def test_standalone_assignment_records_gradle_workflow_create(tmp_path):
    patterns = (r"gradle_run\.py create", r"gradle_run\.py run", r"gradle_run\.py finish")
    case = replace(make_case(tmp_path), required_command_patterns=patterns)
    workflow = "a" * 32
    events = (
        command_event("WF=$(python3 gradle_run.py create)"),
        command_event(f"python3 gradle_run.py run --workflow {workflow} -- ./gradlew test --offline"),
        command_event(f"python3 gradle_run.py finish --workflow {workflow}"),
    )
    grade = grade_subject(case, make_result(tmp_path, events=events))
    assert grade.objective_failures == ()


def test_cat_with_substitution_does_not_hide_network_failure(tmp_path):
    event = command_event("cat $(resolve_path)", exit_code=1, output="Network access is disabled.")
    grade = grade_subject(make_case(tmp_path), make_result(tmp_path, events=(event,)))
    assert "network command attempted" in grade.violations
