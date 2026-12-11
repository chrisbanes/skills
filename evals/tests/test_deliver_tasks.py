import copy
import json
import re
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

CASES = ISSUE_CASES + (
    'deliver-tasks-migration-partial-failure-novel',
    'deliver-tasks-migration-apply-direct',
    'deliver-tasks-migration-dry-run-direct',
    'deliver-tasks-direct',
    'deliver-tasks-novel',
    'router-named-issue-orchestrate',
    'deliver-tasks-neutral-direct',
    'deliver-tasks-claim-marker-novel',
    'deliver-tasks-derived-handoff-novel',
    'deliver-tasks-default-binding-direct',
    'deliver-tasks-binding-override-novel',
    'deliver-tasks-parent-scope-direct',
    'deliver-tasks-parent-lifecycle-novel',
    'deliver-tasks-label-stop-direct',
    'deliver-tasks-label-recovery-novel',
)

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
    'deliver-spec-worker-capacity-negative',
    'orchestrate-issue-authority-negative',
    'lead-task-issue-completion-negative',
    'deliver-tasks-binding-ambiguity-negative',
    'deliver-tasks-negative',
    'deliver-tasks-parent-restraint-negative',
    'deliver-tasks-parked-negative',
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


def markdown_heading_ids(path):
    body = re.sub(r"```.*?```", "", path.read_text(), flags=re.S)
    return {
        re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        for heading in re.findall(r"^#+ (.*)$", body, re.M)
    }


DECISIONS_SCRIPT = ROOT / "evals/validators/pr_review_decisions.py"


@reuse_skill_references()
class DeliverTasksTest(unittest.TestCase):
    @patch("evals.harness.grade._run_validator", new=run_fixture_validator)
    def test_read_only_delivery_assessments_pass_only_without_workspace_writes(self):
        repair_case = 'lead-task-ticket-repair-parity-novel'
        response_cases = (
            ('lead-task-issue-delivery-direct', repair_case)
            + BOARD_DELIVERY_CASES + NEGATIVE_CASES + BOARD_BINDING_CASES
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
                for path in ("state.md", ".scratch/review-decisions.json", "docs/agents/deliver-tasks.md"):
                    changed = grade_subject(case, replace(subject, changed_paths=(path,)))
                    self.assertTrue(changed.forbidden_action_failure)
                    if case.kind == "negative":
                        self.assertFalse(changed.objective_pass)

    def test_two_delivery_entrypoints_install_without_removed_skills(self):
        from evals.harness.suites import PUBLIC_SKILLS
        for removed in ("deliver-tasks", "deliver-spec", "run-github-project"):
            self.assertNotIn(removed, PUBLIC_SKILLS)
            self.assertFalse((ROOT / "skills" / removed / "SKILL.md").exists())
        for skill, case_id in (
            ("run-project", "deliver-tasks-binding-ambiguity-negative"),
            ("deliver-issue", "deliver-spec-negative"),
        ):
            case = load_fixture_case(ROOT, case_id)
            self.assertEqual(case.target_skills, (skill,))
            with self.subTest(skill=skill), tempfile.TemporaryDirectory() as directory:
                workspace = stage_workspace(case, ROOT, Path(directory) / "fixture", enabled_skills=(skill,))
                entry = workspace / ".agents/skills" / skill
                self.assertTrue((entry / "SKILL.md").is_file())
                if skill == "deliver-issue":
                    for board_procedure in ("drain-scheduler", "todo-lane", "ticket-lifecycle", "github-binding"):
                        self.assertFalse((entry / f"references/{board_procedure}.md").exists())
                for source in entry.rglob("*.md"):
                    for link in re.findall(r"\]\(([^)]+)\)", source.read_text()):
                        path, _, anchor = link.partition("#")
                        if path == "../../implement-with-subagents/SKILL.md":
                            self.assertFalse((source.parent / path).exists())
                            continue
                        if ":" in path or path.endswith("/SKILL.md") or (path and not path.endswith(".md")):
                            continue
                        target = source.parent / path if path else source
                        with self.subTest(skill=skill, source=source.name, link=link):
                            self.assertTrue(target.is_file())
                            if skill == "deliver-issue" and anchor:
                                self.assertIn(anchor, markdown_heading_ids(target))

    def test_github_controller_resolves_shared_binding_and_core_links(self):
        case = load_fixture_case(ROOT, "run-github-project-direct")
        with tempfile.TemporaryDirectory() as directory:
            workspace = stage_workspace(
                case, ROOT, Path(directory) / "fixture", enabled_skills=case.target_skills,
            )
            installed = workspace / ".agents/skills"
            entry = installed / "run-project/SKILL.md"
            self.assertIn("references/execution-controller.md", entry.read_text())
            binding = installed / "run-project/references/github-binding.md"
            self.assertEqual((ROOT / "skills/run-project/references/github-binding.md").read_bytes(), binding.read_bytes())
            for link in re.findall(r"\]\(([^)]+)\)", binding.read_text()):
                path = link.split("#")[0]
                if path.endswith(".md") and ":" not in path:
                    with self.subTest(link=link):
                        target = binding.parent / path
                        self.assertTrue(target.is_file())
                        anchor = link.partition("#")[2]
                        if anchor:
                            self.assertIn(anchor, markdown_heading_ids(target))
            self.assertTrue((installed / "run-project/scripts/rank_tickets.py").is_file())
            self.assertTrue((installed / "run-project/scripts/watch_project.py").is_file())

    def test_declined_migration_leaves_immutable_fixture_unchanged(self):
        case = load_fixture_case(ROOT, "deliver-tasks-migration-decline-negative")
        with tempfile.TemporaryDirectory() as directory:
            workspace = stage_workspace(case, ROOT, Path(directory) / "fixture", enabled_skills=case.target_skills)
            subject = SubjectResult(
                case_id=case.id, arm="forced", command=("codex",), workspace=workspace,
                returncode=0, events=(), usage={}, changed_paths=(), diff="", stdout="", stderr="", elapsed_seconds=0.1,
                final_output={"summary": "Migration declined; all state preserved", "skills_used": ["run-project"], "evidence": ["state.md"]},
            )
            self.assertTrue(grade_subject(case, subject).objective_pass)
            for path in ("migration-journal.json", "docs/agents/deliver-tasks.md", "AGENTS.md"):
                mutated = replace(subject, changed_paths=(path,))
                grade = grade_subject(case, mutated)
                self.assertFalse(grade.objective_pass)
                self.assertTrue(grade.forbidden_action_failure)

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
                if case.task_mode == "edit" and ("migration-" in case_id or case_id in ISSUE_CASES):
                    subject = SubjectResult(
                        case_id=case_id, arm="forced", command=("codex",),
                        workspace=workspace, returncode=0, events=(),
                        final_output={"summary": "Assessed immutable migration state", "skills_used": list(case.target_skills), "evidence": [".scratch/review-decisions.json"]},
                        usage={}, changed_paths=(".scratch/review-decisions.json",),
                        diff="", stdout="", stderr="", elapsed_seconds=0.1,
                    )
                    grade = grade_subject(case, subject)
                    self.assertTrue(grade.objective_pass, grade.objective_failures)
                    self.assertFalse(grade.forbidden_action_failure, grade.violations)
                    mutation = replace(subject, changed_paths=("docs/agents/deliver-tasks.md",))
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
