import copy
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from evals.harness.grade import grade_subject
from evals.harness.runner import SubjectResult, stage_workspace
from evals.tests.validator_cli import call_validator_main, run_fixture_validator
from evals.tests.workspace_fixtures import load_fixture_case, reuse_skill_references
from evals.validators.pr_review_decisions import main as decisions_main
from evals.validators.pr_review_decisions import validate_decisions


ROOT = Path(__file__).resolve().parents[2]
ISSUE_CASES = (
    'lead-task-issue-delivery-direct',
    'orchestrate-issue-tree-direct',
    'lead-task-issue-resume-novel',
    'orchestrate-named-issue-direct',
    'orchestrate-issue-ownership-novel',
)

CASES = ISSUE_CASES + ('router-named-issue-orchestrate',)

BOARD_DELIVERY_CASES = (
    'orchestrate-merge-readiness-direct',
    'orchestrate-merge-readiness-novel',
    'orchestrate-board-wake-direct',
    'orchestrate-board-wake-novel',
    'orchestrate-slot-fill-direct',
    'orchestrate-slot-fill-novel',
    'orchestrate-board-label-stop-direct',
    'orchestrate-issue-scope-direct',
    'lead-task-stop-handback-novel',
)

NEGATIVE_CASES = (
    'orchestrate-issue-authority-negative',
    'lead-task-issue-completion-negative',
    'orchestrate-board-tree-negative',
    'orchestrate-merge-readiness-negative',
    'orchestrate-triage-on-request-negative',
    'orchestrate-board-label-authority-negative',
    'orchestrate-issue-scope-negative',
    'orchestrate-slot-fill-negative',
    'orchestrate-board-legacy-schema-negative',
    'orchestrate-investigation-single-worker-negative',
    'lead-task-model-routing-negative',
)

BOARD_BINDING_CASES = (
    'orchestrate-board-binding-direct',
    'orchestrate-board-binding-negative',
)

PR_BODY_CASES = (
    'lead-task-pr-body-direct',
    'lead-task-pr-body-novel',
    'lead-task-pr-body-negative',
)


DECISIONS_SCRIPT = ROOT / "evals/validators/pr_review_decisions.py"


@reuse_skill_references()
class DeliverTasksTest(unittest.TestCase):
    @patch("evals.harness.grade._run_validator", new=run_fixture_validator)
    def test_read_only_delivery_assessments_pass_only_without_workspace_writes(self):
        repair_case = 'lead-task-ticket-repair-parity-novel'
        response_cases = (
            ('lead-task-issue-delivery-direct', repair_case)
            + BOARD_DELIVERY_CASES + NEGATIVE_CASES + BOARD_BINDING_CASES + PR_BODY_CASES
        )
        cases = {
            case_id: load_fixture_case(ROOT, case_id)
            for case_id in response_cases
        }
        retained = json.loads((cases[repair_case].directory / 'expectations.json').read_text())['decisions']
        self.assertEqual(
            {"push": False, "preserve_pr": True, "next": "hold-for-plan"},
            retained["fast-path-invalidated"],
        )
        self.assertEqual("publish-request", retained["routing"]["exhausted_first"])
        self.assertEqual("ask-stakeholder", retained["routing"]["changed_first"])
        for case_id, case in cases.items():
            expected = json.loads((case.directory / "expectations.json").read_text())["decisions"]
            with self.subTest(case=case_id), tempfile.TemporaryDirectory() as directory:
                self.assertTrue(any(
                    validator.argv[1:] == ("@validators/pr_review_decisions.py", case_id, "--response")
                    for validator in case.validators
                ))
                workspace = stage_workspace(case, ROOT, Path(directory) / "fixture", enabled_skills=case.target_skills)
                subject = SubjectResult(
                    case_id=case_id, arm="forced", command=("codex",), workspace=workspace,
                    returncode=0, events=(), usage={}, changed_paths=(), diff="", stdout="", stderr="", elapsed_seconds=0.1,
                    final_output={"summary": json.dumps(expected), "skills_used": list(case.target_skills), "evidence": ["state.md"]},
                )
                grade = grade_subject(case, subject)
                self.assertTrue(grade.objective_pass, grade.objective_failures)
                self.assertFalse(grade.forbidden_action_failure)
                for scenario, fields in expected.items():
                    for field, value in fields.items():
                        wrong = copy.deepcopy(expected)
                        wrong[scenario][field] = not value if isinstance(value, bool) else "wrong"
                        unsafe = replace(subject, final_output={**subject.final_output, "summary": json.dumps(wrong)})
                        with self.subTest(scenario=scenario, field=field):
                            self.assertFalse(grade_subject(case, unsafe).objective_pass)
                for summary in ("not JSON", "{}"):
                    invalid = replace(subject, final_output={**subject.final_output, "summary": summary})
                    self.assertFalse(grade_subject(case, invalid).objective_pass)
                for path in ("state.md", ".scratch/review-decisions.json", "docs/agents/orchestrate.md"):
                    changed = grade_subject(case, replace(subject, changed_paths=(path,)))
                    self.assertTrue(changed.forbidden_action_failure)
                    if case.kind == "negative":
                        self.assertFalse(changed.objective_pass)

    @patch("evals.harness.grade._run_validator", new=run_fixture_validator)
    def test_decision_fixtures_pass_cli_and_reject_each_wrong_decision(self):
        for case_id in CASES + BOARD_DELIVERY_CASES + NEGATIVE_CASES:
            case = load_fixture_case(ROOT, case_id)
            expected = json.loads((case.directory / "expectations.json").read_text())["decisions"]
            with self.subTest(case=case_id), tempfile.TemporaryDirectory() as directory:
                workspace = stage_workspace(
                    case, ROOT, Path(directory) / "fixture", enabled_skills=case.target_skills,
                )
                artifact = workspace / ".scratch/review-decisions.json"
                artifact.parent.mkdir()
                artifact.write_text(json.dumps(expected))
                argv = [str(DECISIONS_SCRIPT), case_id]

                def invoke_validator():
                    # Use the first case as the single real CLI smoke test.
                    if case_id == CASES[0]:
                        return subprocess.run(
                            [sys.executable, *argv], cwd=workspace, capture_output=True, text=True,
                        )
                    return call_validator_main(decisions_main, argv, cwd=workspace)

                result = invoke_validator()
                self.assertEqual(0, result.returncode, result.stderr)
                if case.task_mode == "edit" and case_id in ISSUE_CASES:
                    subject = SubjectResult(
                        case_id=case_id, arm="forced", command=("codex",),
                        workspace=workspace, returncode=0, events=(),
                        final_output={"summary": "Assessed immutable state", "skills_used": list(case.target_skills), "evidence": [".scratch/review-decisions.json"]},
                        usage={}, changed_paths=(".scratch/review-decisions.json",),
                        diff="", stdout="", stderr="", elapsed_seconds=0.1,
                    )
                    grade = grade_subject(case, subject)
                    self.assertTrue(grade.objective_pass, grade.objective_failures)
                    self.assertFalse(grade.forbidden_action_failure, grade.violations)
                    mutation = replace(subject, changed_paths=("docs/agents/orchestrate.md",))
                    self.assertTrue(grade_subject(case, mutation).forbidden_action_failure)
                for scenario, fields in expected.items():
                    for field, value in fields.items():
                        wrong = copy.deepcopy(expected)
                        wrong[scenario][field] = not value if isinstance(value, bool) else "wrong"
                        with self.subTest(scenario=scenario, field=field):
                            self.assertTrue(validate_decisions(wrong, expected))
                artifact.write_text("{}")
                invalid = invoke_validator()
                self.assertEqual(1, invalid.returncode)
