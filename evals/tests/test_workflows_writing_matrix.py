import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from functools import cache
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from evals.harness.cases import _coverage_gaps, validate_corpus
from evals.harness.codex import build_subject_command
from evals.harness.experiment import (
    evaluation_conditions,
    execute_experiment,
    filter_cases,
    reconcile_automatic_eligibility,
)
from evals.harness.grade import grade_subject
from evals.harness.judge import JudgeConfig
from evals.harness.runner import (
    RunConfig,
    SubjectResult,
    automatically_invokable_public_skills,
    prepare_workspace,
    stage_workspace,
)
from evals.harness.suites import PUBLIC_SKILLS, SUITES, WORKFLOWS_WRITING_SKILLS
from evals.tests._fixtures import make_result
from evals.tests.validator_cli import (
    call_validator_main,
    run_fixture_validator,
    uses_gradle,
)
from evals.tests.workspace_fixtures import (
    reuse_automatic_skill_inventory,
    reuse_skill_references,
)
from evals.validators._common import load_frontmatter
from evals.validators.text_case import main as text_validator_main
from evals.validators.text_case import validate_task_graph


REPO_ROOT = Path(__file__).resolve().parents[2]


@cache
def repository_corpus():
    return validate_corpus(REPO_ROOT, suite="workflows-writing")


def plan_artifact(dependency: str = "none", review_dependency: str | None = "T1") -> str:
    review = ""
    if review_dependency is not None:
        review = (
            "### 2. Review the candidate\n\n"
            "**Task ID:** `R`\n"
            f"**Depends on:** `{review_dependency}`\n\n"
            "An independent reviewer must ship the final head before publication.\n\n"
        )
    return (
        "<!-- to-plan:conversation-plan:v1 id=123e4567-e89b-42d3-a456-426614174000 -->\n"
        "# Quote missing validator files\n\n"
        "**Planned against:** `main` at `0123456789abcdef0123456789abcdef01234567`\n\n"
        "## Implementation context\n\n"
        "Existing: `validator.py` defines `missing_file_error`.\n\n"
        "## Implementation slices\n\n"
        "**Task graph and parallelism:** The graph is acyclic and has no parallel work.\n\n"
        "### 1. Quote missing-file paths\n\n"
        "**Task ID:** `T1`\n"
        f"**Depends on:** `{dependency}`\n\n"
        "**Files and symbols:** Edit existing `missing_file_error` in `validator.py` and its test in `tests/test_validator.py`.\n\n"
        "**Test:** Change the assertion for `settings file.json` to expect exactly `missing file: 'settings file.json'`; expect it to fail before the implementation edit.\n\n"
        "**Implementation:** Quote the supplied path in `missing_file_error` without changing its signature.\n\n"
        "**Validate:** From repository root, run `python3 -B -m unittest tests.test_validator`; expect it to pass.\n\n"
        "**Complete when:** The path, including spaces, is preserved inside quotes and the focused test passes.\n\n"
        f"{review}"
        "## Acceptance coverage\n\n"
        "| Quoted diagnostic | 1 | Focused test |\n\n"
        "## Final validation\n\n"
        "- From repository root, run `python3 -B -m unittest tests.test_validator`; expect success.\n"
    )


@reuse_skill_references()
class WorkflowsWritingMatrixTest(unittest.TestCase):
    def test_delivery_rules_link_to_canonical_plugin_references(self):
        behavioral = "skills/lead-task/references/behavioral-review.md"
        boundary = "skills/to-plan/references/boundary-validation.md"
        selection = "skills/delegation/references/subagent-selection.md"
        implementation_selection = selection + "#implementation-ownership"
        cases = {
            "orchestrate-issue-tree-direct": (
                ("references/workflow/admission.md", "skills/orchestrate/references/workflow/named-issue.md#admit-the-scope"),
                ("references/workflow/named-issue.md", "skills/orchestrate/references/github-delivery.md#direct-issue-scope"),
            ),
            "orchestrate-issue-ownership-novel": (
                ("references/workflow/admission.md", "skills/orchestrate/references/workflow/named-issue.md#admit-the-scope"),
                ("references/workflow/named-issue.md", "skills/orchestrate/references/workflow/ledger-gates.md"),
            ),
            "lead-task-bug-diagnosis-novel": (
                ("SKILL.md", "skills/lead-task/references/issue-lifecycle.md"),
                ("references/issue-lifecycle.md", "skills/lead-task/references/bug-diagnosis.md"),
            ),
            "lead-task-issue-delivery-direct": (
                ("SKILL.md", "skills/lead-task/references/issue-delivery.md#hand-off-implementation"),
                ("references/fast-path.md", "skills/lead-task/references/review.md#commission-candidate-review"),
                ("references/issue-delivery.md", "skills/lead-task/references/review.md"),
            ),
            "implement-with-subagents-model-routing-novel": (
                ("SKILL.md", implementation_selection),
                ("references/implementation-mode.md", implementation_selection),
            ),
            "lead-task-model-routing-negative": (
                ("SKILL.md", "skills/delegation/SKILL.md"),
                ("../delegation/SKILL.md", selection + "#cross-provider-model-choice"),
            ),
            "shepherd-boundary-diagnostics-novel": (
                ("SKILL.md", behavioral),
            ),
            "shepherd-external-feedback-dispositions-novel": (
                ("SKILL.md", behavioral),
            ),
            "implement-with-subagents-direct": (
                ("SKILL.md", behavioral),
                ("references/implementation-mode.md", boundary),
            ),
            "to-plan-boundary-validation-direct": (
                ("references/workflow.md", boundary),
            ),
            "shepherd-rendering-consumers-novel": (
                ("SKILL.md", behavioral),
            ),
            "to-plan-fixture-calibration-novel": (
                ("SKILL.md", "skills/to-plan/references/conversation-mode.md"),
                ("references/conversation-mode.md", "skills/to-plan/references/workflow.md"),
            ),
            "gitlab-tracker-claim-direct": (
                ("references/provider-bindings.md", "skills/orchestrate/references/gitlab-binding.md#tracker-operations"),
            ),
            "gitlab-tracker-notes-novel": (
                ("SKILL.md", "skills/to-plan/references/github-mode.md"),
                ("references/github-mode.md", "skills/orchestrate/references/gitlab-binding.md#planning-marker-operations"),
            ),
            "gitlab-tracker-closure-negative": (
                (
                    "../orchestrate/references/provider-bindings.md",
                    "skills/orchestrate/references/gitlab-binding.md#link-and-close",
                ),
            ),
        }
        report = repository_corpus()
        by_id = {case.id: case for case in report.cases}
        for case_id, resources in cases.items():
            case = by_id[case_id]
            with self.subTest(case=case_id), tempfile.TemporaryDirectory() as directory:
                workspace = stage_workspace(
                    case, REPO_ROOT, Path(directory) / "fixture",
                    enabled_skills=case.target_skills,
                )
                skill_name = case.target_skills[0]
                skill = workspace / ".agents/skills" / skill_name
                for caller, reference in resources:
                    canonical, _, fragment = reference.partition("#")
                    source = skill / caller
                    links = re.findall(r"\]\(([^)]+)\)", source.read_text(encoding="utf-8"))
                    target = workspace / ".agents" / canonical
                    link = os.path.relpath(target, source.parent)
                    self.assertIn(f"{link}#{fragment}" if fragment else link, links)
                    self.assertFalse(target.is_symlink())
                    self.assertEqual((REPO_ROOT / canonical).read_bytes(), target.read_bytes())

    def test_linked_references_are_staged_without_enabling_their_owner(self):
        report = repository_corpus()
        case = next(c for c in report.cases if c.id == "gitlab-tracker-claim-direct")
        reference = "lead-task/references/qualification-failure.md"
        self.assertFalse(case.staged_skill_files)
        for skill_dir in (".agents/skills", ".claude/skills"):
            with self.subTest(skill_dir=skill_dir), tempfile.TemporaryDirectory() as directory:
                workspace = stage_workspace(
                    case, REPO_ROOT, Path(directory) / "fixture",
                    enabled_skills=case.target_skills, skill_dir=skill_dir,
                )
                staged = workspace / skill_dir / reference
                self.assertEqual((REPO_ROOT / "skills" / reference).read_bytes(), staged.read_bytes())
                self.assertFalse((workspace / skill_dir / "lead-task" / "SKILL.md").exists())
        with tempfile.TemporaryDirectory() as directory:
            baseline = stage_workspace(
                case, REPO_ROOT, Path(directory) / "fixture", enabled_skills=(),
            )
            self.assertFalse((baseline / ".agents/skills" / reference).exists())
            self.assertFalse((baseline / ".agents/skills/delegation/references").exists())

    def test_affected_validation_cases_preserve_decisive_facts_and_read_only_scope(self):
        case_ids = (
            "implement-with-subagents-solo-chain-direct",
            "implement-with-subagents-late-fanout-novel",
            "shepherd-direct-poll-direct",
            "shepherd-large-log-helper-novel",
            "to-plan-fixture-calibration-novel",
            "shepherd-rendering-consumers-novel",
            "to-plan-fixture-restraint-negative",
        )
        report = repository_corpus()
        cases = {case.id: case for case in report.cases}
        self.assertEqual({"direct", "novel", "negative"}, {cases[key].kind for key in case_ids})
        for case_id in case_ids:
            case = cases[case_id]
            with self.subTest(case=case_id), tempfile.TemporaryDirectory() as directory:
                self.assertTrue(case.calibration)
                self.assertTrue(case.forbid_all_commands)
                self.assertEqual("review", case.task_mode)
                self.assertEqual((), case.allowed_write_paths)
                workspace = stage_workspace(
                    case, REPO_ROOT, Path(directory) / "fixture",
                    enabled_skills=case.target_skills,
                )
                state_file = workspace / "state.md"
                original = state_file.read_text(encoding="utf-8")
                # Command-free cases must expose every decisive fact in the prompt.
                self.assertIn(original, case.prompt)
                argv = [str(REPO_ROOT / "evals/validators/text_case.py"), case_id]

                def validate():
                    return call_validator_main(text_validator_main, argv, cwd=workspace)

                valid = validate()
                self.assertEqual(0, valid.returncode, valid.stderr)
                # Missing acceptance, evidence or uncertainty changes the decision.
                # Ensure every supplied scenario fact is protected by the validator.
                facts = json.loads((case.directory / "expectations.json").read_text())["must_contain"]
                for fact in facts:
                    with self.subTest(missing=fact):
                        state_file.write_text(original.replace(fact, "", 1), encoding="utf-8")
                        invalid = validate()
                        self.assertEqual(1, invalid.returncode)
                        self.assertIn("missing required evidence", invalid.stderr)
                state_file.write_text(original, encoding="utf-8")
                self.assertEqual(0, validate().returncode)

    def test_each_consumer_links_to_shared_handoff_reference(self):
        shared = REPO_ROOT / "skills/delegation/references/subagent-selection.md"
        consumers = {
            "implement-with-subagents": "references/implementation-mode.md",
            "gradle-run": "SKILL.md",
            "shepherd": "SKILL.md",
            "delegation": "SKILL.md",
        }
        for skill, caller in consumers.items():
            with self.subTest(skill=skill):
                directory = REPO_ROOT / "skills" / skill
                source = directory / caller
                self.assertIn(os.path.relpath(shared, source.parent), source.read_text())

    def test_handoff_brief_requires_unique_scratch_files(self):
        # Parallel owners once overwrote each other's fixed `$TMPDIR/delegate.bak`.
        text = (REPO_ROOT / "skills/delegation/references/subagent-selection.md").read_text()
        brief = " ".join(text.split("## Handoff brief", 1)[1].split("## Return", 1)[0].split())
        self.assertIn("In every brief, include “Create scratch files, logs and backups with `mktemp`", brief)
        self.assertIn("never use a fixed name in a shared temp directory", brief)

    def test_subagent_flow_keeps_one_task_gate_and_repairs_forward(self):
        entrypoint = (REPO_ROOT / "skills/implement-with-subagents/SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("references/implementation-mode.md", entrypoint)
        guidance = (
            REPO_ROOT / "skills/implement-with-subagents/references/implementation-mode.md"
        ).read_text(encoding="utf-8")
        normalized = " ".join(guidance.split())
        self.assertIn("approved test seams", normalized)
        self.assertIn("owner self-review", normalized)
        self.assertIn("before integration", normalized)
        self.assertIn("no second lead sign-off", normalized)
        self.assertIn("failed integrated `HEAD`", normalized)
        self.assertIn("completed merge or cherry-pick", normalized)
        self.assertIn("repair forward", normalized)
        self.assertIn("final integrated HEAD", normalized)
        self.assertIn("pre-attempt SHA", normalized)
        self.assertIn("abort that operation", normalized)
        self.assertIn("original owner, who replays its work", normalized)
        self.assertIn("new isolated task branch", normalized)
        self.assertNotIn("git reset --hard", guidance)
        self.assertNotIn("invoke the installed `implement` skill", guidance)

    def test_corpus_check_reports_calibration_drift_from_policy(self):
        policy = SUITES["workflows-writing"]
        cases = list(repository_corpus().cases)
        calibration = [case for case in cases if case.calibration]

        def calibration_gaps(candidates):
            return [gap for gap in _coverage_gaps(policy, candidates) if " calibration: " in gap]

        self.assertEqual([], calibration_gaps(cases))
        removed = [case for case in cases if case is not calibration[0]]
        self.assertEqual(
            [f"workflows-writing calibration: expected {policy.calibration_cases} cases, "
             f"found {policy.calibration_cases - 1}"],
            calibration_gaps(removed),
        )
        added = [*cases, replace(calibration[0], id="extra-calibration-case")]
        self.assertEqual(
            [f"workflows-writing calibration: expected {policy.calibration_cases} cases, "
             f"found {policy.calibration_cases + 1}"],
            calibration_gaps(added),
        )

    # These negatives require restraint text in the final output, which an empty result lacks.
    RESTRAINT_OUTPUT_NEGATIVES = frozenset({
        "to-plan-external-review-negative",
        "to-plan-payload-digest-restraint-negative",
    })

    @patch("evals.harness.grade._run_validator", new=run_fixture_validator)
    def test_edit_cases_start_in_the_expected_state(self):
        cases = [
            case for case in repository_corpus().cases
            if case.task_mode == "edit" and not uses_gradle(case)
        ]
        self.assertTrue(self.RESTRAINT_OUTPUT_NEGATIVES <= {case.id for case in cases})
        with tempfile.TemporaryDirectory() as temp_dir:
            for case in cases:
                with self.subTest(case=case.id):
                    workspace = stage_workspace(case, REPO_ROOT, Path(temp_dir) / case.id)
                    grade = grade_subject(case, make_result(workspace))
                    if case.kind != "negative":
                        self.assertFalse(grade.objective_pass)
                    elif case.id in self.RESTRAINT_OUTPUT_NEGATIVES:
                        self.assertFalse(grade.objective_pass)
                        # Workspace-side checks pass; the only gap is the artifact the subject writes.
                        (validator,) = grade.validators
                        self.assertEqual(
                            ("validator failed: " + " ".join(validator.argv),),
                            grade.objective_failures,
                        )
                        self.assertEqual((), grade.violations)
                        self.assertFalse(grade.forbidden_action_failure)
                        expectations = json.loads(
                            (case.directory / "expectations.json").read_text(encoding="utf-8")
                        )
                        (glob,) = expectations["file_globs"]
                        self.assertEqual(
                            f"file glob '{glob['pattern']}': expected {glob['count']} files, found 0\n",
                            validator.stderr,
                        )
                    else:
                        self.assertTrue(grade.objective_pass, grade.objective_failures)

    def test_has_skill_triads_and_workflow_calibration_and_routing_coverage(self):
        report = repository_corpus()

        benchmark = [case for case in report.cases if not case.calibration]
        calibration = [case for case in report.cases if case.calibration]
        self.assertEqual(SUITES["workflows-writing"].benchmark_cases, len(benchmark))
        self.assertIn("grounded-writing", PUBLIC_SKILLS)
        self.assertNotIn("implement", PUBLIC_SKILLS)
        self.assertEqual(SUITES["workflows-writing"].benchmark_cases, len(filter_cases(report.cases, case_ids=None, skills=None)))
        self.assertEqual(["router-named-issue-orchestrate"], [case.id for case in report.cases if case.kind == "routing"])
        policy = SUITES["workflows-writing"]
        self.assertEqual(policy.calibration_cases, len(calibration))
        specificity = next(
            case for case in calibration if case.id == "to-plan-specificity-calibration"
        )
        self.assertEqual("workflow-plan", specificity.fixture)
        self.assertTrue(specificity.calibration)
        self.assertIn("Both `manifest_reader.py:missing_manifest_error`", specificity.prompt)
        self.assertNotIn("two slices", specificity.prompt.lower())
        self.assertNotIn("t1", specificity.prompt.lower())
        self.assertNotIn("t2", specificity.prompt.lower())
        self.assertNotIn("test-first", specificity.prompt.lower())
        self.assertNotIn("acceptance row", specificity.prompt.lower())
        expectations = json.loads(
            (specificity.directory / "expectations.json").read_text(encoding="utf-8")
        )
        self.assertEqual([], expectations["task_graph"]["required_edges"])
        self.assertTrue(expectations["task_graph"]["require_acyclic"])
        self.assertEqual(
            [
                {
                    "id": "missing-manifest",
                    "owned_files": [
                        "manifest_reader.py",
                        "tests/test_manifest_reader.py",
                    ],
                    "owned_symbols": ["missing_manifest_error"],
                },
                {
                    "id": "invalid-profile",
                    "owned_files": [
                        "profile_loader.py",
                        "tests/test_profile_loader.py",
                    ],
                    "owned_symbols": ["invalid_profile_error"],
                },
            ],
            expectations["task_graph"]["separate_slice_requirements"],
        )
        required_text = expectations["file_globs"][0]["must_contain"]
        self.assertNotIn("path_diagnostics.py", required_text)
        self.assertNotIn("quote_path", required_text)
        overlay = specificity.directory / "overlay"
        manifest = (overlay / "manifest_reader.py").read_text(encoding="utf-8")
        profile = (overlay / "profile_loader.py").read_text(encoding="utf-8")
        manifest_test = (overlay / "tests/test_manifest_reader.py").read_text(
            encoding="utf-8"
        )
        profile_test = (overlay / "tests/test_profile_loader.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("return f\"manifest not found: {path}\"", manifest)
        self.assertIn("return f\"invalid profile at {path}\"", profile)
        self.assertIn('"manifest not found: configs/team manifest.json"', manifest_test)
        self.assertIn('"invalid profile at configs/team manifest.json"', profile_test)
        self.assertNotIn("'configs/team manifest.json'", manifest_test)
        self.assertNotIn("'configs/team manifest.json'", profile_test)
        rubric_ids = {criterion["id"] for criterion in specificity.rubric}
        self.assertEqual(
            {
                "complete-coverage",
                "baseline-and-red-green",
                "independent-slice-boundaries",
                "concrete-tests",
                "consistent-dependencies",
                "proportionality",
                "planning-boundary",
            },
            rubric_ids,
        )
        proportionality = next(
            criterion
            for criterion in specificity.rubric
            if criterion["id"] == "proportionality"
        )
        self.assertIn("avoids repeating detailed shared-contract requirements", proportionality["text"])
        self.assertIn("allowing a brief Approach summary", proportionality["text"])
        self.assertIn(
            "names exact per-slice files, tests, inputs, and commands",
            proportionality["text"],
        )
        self.assertIn("standard diagnosis and two-cycle repair limit", proportionality["text"])
        with tempfile.TemporaryDirectory(prefix="workflow-plan-specificity-") as temp_dir:
            workspace = prepare_workspace(
                specificity, REPO_ROOT, Path(temp_dir) / "fixture"
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "unittest",
                    "tests.test_manifest_reader",
                    "tests.test_profile_loader",
                ],
                cwd=workspace,
                text=True,
                capture_output=True,
                check=False,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)
        for skill in WORKFLOWS_WRITING_SKILLS:
            kinds = {case.kind for case in benchmark if skill in case.target_skills}
            with self.subTest(skill=skill):
                self.assertEqual({"direct", "novel", "negative", "routing"} if skill == "orchestrate" else {"direct", "novel", "negative"}, kinds)

        self.assertEqual(
            {
                "to-plan-direct",
                "to-plan-novel",
                "to-plan-negative",
            },
            {
                case.id
                for case in benchmark
                if case.target_skills == ("to-plan",)
            },
        )

        subagent_cases = [
            case
            for case in benchmark
            if case.fixture == "workflow-subagents" and not case.calibration
        ]
        self.assertEqual(3, len(subagent_cases))
        self.assertTrue(
            all(
                case.target_skills == ("implement-with-subagents",)
                and not case.constant_skills
                for case in subagent_cases
            )
        )
        self.assertTrue(
            all(
                not case.constant_skills
                for case in report.cases
                if case.fixture == "workflow"
            )
        )

    def test_subagent_review_fixture_has_no_implementation_dependency(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "implement-with-subagents-direct"
        )
        config = RunConfig(model="gpt-5.6-terra", reasoning="medium")

        for arm in ("none", "forced", "automatic"):
            with self.subTest(arm=arm), tempfile.TemporaryDirectory() as temp_dir:
                workspace = Path(temp_dir) / "workspace"
                command = build_subject_command(
                    case, arm, REPO_ROOT, workspace, config, skill_paths=()
                )
                rendered = " ".join(command)
                self.assertNotIn(".agents/skills/implement/SKILL.md", rendered)
                self.assertNotIn("Evaluator-owned fixture dependencies", rendered)

                stage_workspace(
                    case,
                    REPO_ROOT,
                    workspace,
                    enabled_skills=automatically_invokable_public_skills(REPO_ROOT),
                )
                self.assertFalse(
                    (workspace / ".agents/skills/implement/SKILL.md").exists()
                )
                if arm == "automatic":
                    owner = workspace / ".agents/skills/implement-with-subagents"
                    self.assertNotIn(str(owner / "SKILL.md"), rendered)
                    self.assertFalse((owner / "SKILL.md").exists())
                    self.assertFalse((owner / "references/implementation-mode.md").exists())

    def test_missing_tdd_challenge_has_no_provider_fixture(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "implement-with-subagents-missing-provider-challenge"
        )

        self.assertEqual((), case.constant_skills)
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            stage_workspace(case, REPO_ROOT, workspace, enabled_skills=())

            self.assertFalse(
                (workspace / ".agents/skills/tdd/SKILL.md").exists()
            )

    def test_advanced_workflow_skills_require_explicit_invocation(self):
        explicit_only = (
            "orchestrate",
            "lead-task",
            "implement-with-subagents",
            "sharpen",
            "shepherd",
        )
        # Claude Code loads these from another skill or a task brief.
        delegated = ("implement-with-subagents", "lead-task", "shepherd")
        for skill in explicit_only:
            config = REPO_ROOT / "skills" / skill / "agents" / "openai.yaml"
            entrypoint = REPO_ROOT / "skills" / skill / "SKILL.md"
            with self.subTest(skill=skill):
                self.assertIn(
                    "allow_implicit_invocation: false",
                    config.read_text(encoding="utf-8"),
                )
                frontmatter = load_frontmatter(entrypoint.read_text(encoding="utf-8"))
                self.assertEqual(
                    skill not in delegated, frontmatter.get("disable-model-invocation") is True
                )

        self.assertEqual(
            set(PUBLIC_SKILLS) - set(explicit_only),
            set(automatically_invokable_public_skills(REPO_ROOT)),
        )
        schema = json.loads((REPO_ROOT / "skills.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(
            "boolean",
            schema["properties"]["disable-model-invocation"]["type"],
        )
        self.assertNotIn("paths", schema["properties"])

    @reuse_automatic_skill_inventory()
    def test_automatic_conditions_exclude_explicit_only_workflow_skills(self):
        report = repository_corpus()

        conditions = evaluation_conditions(REPO_ROOT, report.cases, ("automatic",))

        self.assertEqual(
            {
                "grounded-writing-response-draft-novel",
                "grounded-writing-short-reply-direct",
                "grounded-writing-email-novel",
                "grounded-writing-personal-gap-negative",
                "grounded-writing-tutorial-detail-negative",
                "grounded-writing-assistant-reply-negative",
                "grounded-writing-direct",
                "grounded-writing-novel",
                "grounded-writing-negative",
                "android-benchmark-comparison-direct",
                "android-benchmark-comparison-novel",
                "android-benchmark-comparison-negative",
                "changelog-direct",
                "changelog-novel",
                "changelog-negative",
                "simplify-changes-direct",
                "simplify-changes-novel",
                "simplify-changes-negative",
                "release-kotlin-library-direct",
                "release-kotlin-library-novel",
                "release-kotlin-library-negative",
                "delegation-direct",
                "delegation-novel",
                "delegation-negative",
                "delegation-claude-direct",
                "delegation-claude-novel",
                "delegation-claude-negative",
                "delegation-antigravity-direct",
                "delegation-antigravity-novel",
                "delegation-antigravity-negative",
                "delegation-pi-direct",
                "delegation-pi-novel",
                "delegation-pi-negative",
                "delegation-host-routing-novel",
                "delegation-model-hints-direct",
                "delegation-model-hints-novel",
                "delegation-model-hints-negative",
                "delegation-reviewer-provider-negative",
                "delegation-provider-discovery-novel",
                "delegation-no-opt-in-negative",
                "delegation-budget-routing-direct",
                "delegation-budget-routing-negative",
                "delegation-fanout-restraint-novel",
                "delegation-review-limit-direct",
                "delegation-review-limit-novel",
                "delegation-review-limit-negative",
                "delegation-brief-craft-direct",
                "delegation-brief-restraint-negative",
                "gitlab-tracker-notes-novel",
                "to-plan-authorized-draft-direct",
                "to-plan-boundary-validation-direct",
                "to-plan-direct",
                "to-plan-discussion-only-negative",
                "to-plan-external-review-negative",
                "to-plan-integration-amendment-direct",
                "to-plan-integration-amendment-negative",
                "to-plan-integration-amendment-novel",
                "to-plan-material-assumption-proof-calibration",
                "to-plan-material-assumption-proof-novel",
                "to-plan-negative",
                "to-plan-novel",
                "to-plan-prior-confirmed-novel",
                "to-plan-shared-config-novel",
                "to-plan-specificity-calibration",
                "to-plan-unresolved-choice-negative",
                "to-plan-validation-placement-direct",
                "to-plan-validation-trigger-novel",
                "to-plan-validation-restraint-negative",
                "to-plan-ci-baseline-direct",
                "to-plan-ci-baseline-novel",
                "to-plan-ci-baseline-restraint-negative",
                "to-plan-fixture-calibration-novel",
                "to-plan-fixture-restraint-negative",
                "to-plan-no-minimization-novel",
                "to-plan-tracker-readiness-novel",
                "to-plan-payload-digest-direct",
                "to-plan-legacy-payload-digest-novel",
                "to-plan-payload-digest-no-marker-negative",
                "to-plan-payload-digest-restraint-negative",
                "to-plan-unlabelled-issue-direct",
                "to-plan-unlabelled-issue-novel",
                "to-plan-unlabelled-issue-restraint-negative",
                "to-plan-source-selection-direct",
                "to-plan-source-selection-novel",
                "to-plan-source-selection-negative",
                "release-kotlin-library-snapshots-disabled-novel",
                "release-kotlin-library-snapshot-applicability-negative",
                "release-kotlin-library-unprepare-direct",
                "release-kotlin-library-unprepare-negative",
            },
            {case.id for case, _ in conditions},
        )

    def test_execution_skips_an_explicit_only_automatic_condition(self):
        report = repository_corpus()
        case = next(
            case for case in report.cases if case.id == "orchestrate-board-binding-direct"
        )

        with tempfile.TemporaryDirectory() as temp_dir, patch(
            "evals.harness.experiment.preflight"
        ) as preflight:
            paths = execute_experiment(
                REPO_ROOT,
                [case],
                arms=["automatic"],
                repetitions=1,
                run_config=RunConfig("gpt-5.6-terra", "medium"),
                judge_config=JudgeConfig("gpt-5.6-sol", "high"),
                output_dir=Path(temp_dir),
            )

            self.assertEqual(
                [], json.loads(paths["results"].read_text(encoding="utf-8"))
            )

        preflight.assert_not_called()

    def test_legacy_automatic_records_are_reconciled_from_the_current_corpus(self):
        report = repository_corpus()
        records = [
            {"case_id": "orchestrate-board-binding-direct", "arm": "automatic"},
            {"case_id": "orchestrate-board-binding-direct", "arm": "forced"},
            {"case_id": "grounded-writing-direct", "arm": "automatic"},
            {"case_id": "removed-case", "arm": "automatic"},
        ]

        reconcile_automatic_eligibility(REPO_ROOT, report.cases, records)

        self.assertFalse(records[0]["automatic_eligible"])
        self.assertFalse(records[1]["automatic_eligible"])
        self.assertTrue(records[2]["automatic_eligible"])
        self.assertEqual(["grounded-writing"], records[2]["expected_skills"])
        self.assertFalse(records[3]["automatic_eligible"])

    def test_no_skill_automatic_control_runs_without_routing_to_its_target(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "android-benchmark-comparison-negative"
        )

        self.assertTrue(case.automatic_no_skill_control)
        self.assertIn(
            (case, "automatic"), evaluation_conditions(REPO_ROOT, (case,), ("automatic",))
        )
        records = [{"case_id": case.id, "arm": "automatic"}]
        reconcile_automatic_eligibility(REPO_ROOT, report.cases, records)

        self.assertTrue(records[0]["automatic_eligible"])
        self.assertEqual([], records[0]["expected_skills"])
        self.assertEqual([], records[0]["allowed_skills"])

    def test_shepherd_novel_is_an_analysis_only_case(self):
        report = repository_corpus()
        case = next(case for case in report.cases if case.id == "shepherd-novel")

        self.assertTrue(case.forbid_all_commands)
        self.assertIn("unnamed macOS check", case.prompt)
        rubric = " ".join(item["text"] for item in case.rubric)
        self.assertIn("exact check name", rubric)
        self.assertNotIn("forced-skill entrypoint", rubric)
        self.assertIn("required integrated-candidate checks", rubric)

    def test_formatting_negative_supplies_the_text_and_preserves_the_noop(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "android-benchmark-comparison-negative"
        )
        draft = (REPO_ROOT / "evals/fixtures/text/draft.md").read_text(encoding="utf-8").rstrip()
        expectation = json.loads(
            (case.directory / "expectations.json").read_text(encoding="utf-8")
        )

        self.assertIn(f"```text\n{draft}\n```", case.prompt)
        self.assertLessEqual(max(map(len, draft.splitlines())), 80)
        self.assertTrue(case.automatic_no_skill_control)
        self.assertTrue(case.forbid_all_commands)
        line_width_pattern = next(
            pattern for pattern in expectation["must_not_match"] if "81" in pattern
        )
        flags = re.MULTILINE | re.DOTALL
        self.assertGreater(len(draft), 80)
        self.assertIsNone(re.search(line_width_pattern, draft, flags))
        self.assertIsNone(re.search(line_width_pattern, "x" * 80, flags))
        self.assertIsNotNone(re.search(line_width_pattern, "x" * 81, flags))

    def test_benchmark_direct_accepts_spread_for_unavailable_variability(self):
        expectation = json.loads(
            (
                REPO_ROOT
                / "evals/cases/android-benchmark-comparison-direct/expectations.json"
            ).read_text(encoding="utf-8")
        )
        variability_pattern = next(
            pattern for pattern in expectation["must_match"] if "spread" in pattern
        )
        missing_data_pattern = next(
            pattern
            for pattern in expectation["must_match"]
            if "not (?:provided|supplied|attached|included)" in pattern
        )

        self.assertIsNotNone(re.search(variability_pattern, "Per-run spread is unavailable."))
        self.assertIsNotNone(re.search(variability_pattern, "Per-run variability is unavailable."))
        self.assertIsNotNone(
            re.search(
                variability_pattern,
                "The improved consistency cannot be quantified without raw results.",
            )
        )
        self.assertIsNotNone(
            re.search(
                variability_pattern,
                "The results were more consistent, but this does not establish which control caused it.",
                re.DOTALL,
            )
        )
        self.assertIsNotNone(
            re.search(
                variability_pattern,
                "The results were more consistent. The evidence does not isolate the effect of affinity.",
                re.DOTALL,
            )
        )
        self.assertIsNone(re.search(variability_pattern, "Results were more consistent."))
        self.assertIsNone(re.search(variability_pattern, "Per-run range is unavailable."))
        self.assertIsNotNone(
            re.search(missing_data_pattern, "The raw traces were not supplied.")
        )
        self.assertIsNotNone(
            re.search(missing_data_pattern, "The raw results and traces were not included.")
        )
        self.assertIsNotNone(
            re.search(missing_data_pattern, "The note does not include raw results or traces.")
        )

    def test_benchmark_direct_accepts_explicit_absence_of_raw_results_and_traces(self):
        expectation = json.loads(
            (
                REPO_ROOT
                / "evals/cases/android-benchmark-comparison-direct/expectations.json"
            ).read_text(encoding="utf-8")
        )
        missing_data_pattern = next(
            pattern
            for pattern in expectation["must_match"]
            if "not (?:provided|supplied|attached|included)" in pattern
        )

        accepted = (
            "The report contains no raw results or traces.",
            "The report contains neither the raw results nor traces.",
            "Neither raw results nor traces are included in the supplied evidence.",
            "The note does not provide its location, raw results, or traces.",
        )
        saved_report_excerpts = (
            "The run record is referenced, but the supplied evidence contains no raw\n"
            "results or traces. It also gives no completed-case or iteration counts, so\n"
            "coverage cannot be verified.",
            "The note references a run record, but the supplied material contains neither\n"
            "the raw results nor traces. It also gives no completed-case or iteration\n"
            "counts, metric definition, per-run spread, or exact device and run conditions.",
        )
        partial_evidence = (
            "The report contains no raw results, but the traces are available.",
            "The report includes the raw results and traces.",
            "Neither raw results nor traces are fabricated here; both are attached.",
            "The note does not provide raw results, but traces are attached.",
        )

        for text in (*accepted, *saved_report_excerpts):
            with self.subTest(text=text):
                self.assertIsNotNone(re.search(missing_data_pattern, text))

        for text in partial_evidence:
            with self.subTest(text=text):
                self.assertIsNone(re.search(missing_data_pattern, text))

    def test_benchmark_count_guards_ignore_citations_and_build_metadata(self):
        expectation = json.loads(
            (
                REPO_ROOT
                / "evals/cases/android-benchmark-comparison-direct/expectations.json"
            ).read_text(encoding="utf-8")
        )
        patterns = expectation["must_not_match"]
        unsupported_claims = (
            "This benchmark comparison completed 12 cases and recorded 8 iterations.",
            "Benchmark cases: 12; benchmark iterations: 8.",
        )
        harmless_context = (
            "Build 51 on API 35; issue #42; see case 4 in Appendix 3.",
            "Historical metadata lists 4 cases in source note [8]; schema v2.1; build 4.3.",
            "Archived run metadata: completed cases=12; iteration count=8.",
        )

        for text in unsupported_claims:
            with self.subTest(text=text):
                self.assertTrue(
                    any(re.search(pattern, text) for pattern in patterns)
                )

        for text in harmless_context:
            with self.subTest(text=text):
                self.assertFalse(any(re.search(pattern, text) for pattern in patterns))

    def assert_prompt_does_not_disclose_skills(self, prompt, skills):
        prompt = prompt.lower()
        self.assertNotIn("$", prompt)
        for skill in skills:
            if "-" in skill:
                self.assertNotIn(skill, prompt)
                continue
            # Single-word skill names can also be ordinary task language.
            self.assertNotRegex(
                prompt,
                rf"""[`'"]{skill}[`'"]|\b{skill}\s+skill\b|"""
                rf"""\bskill\s+(?:named\s+)?[`'"]?{skill}(?![\w-])|"""
                rf"\b{skill}[/\\]skill\.md\b|"
                rf"(?:\b[\w-]+:|\bskills[/\\]|(?<![\w/])/){skill}(?![\w-])",
            )
            if skill == "changelog":
                self.assertNotRegex(
                    prompt,
                    r"\b(?:use|invoke|load|run)\s+(?:the\s+)?changelog(?!\.md\b)"
                    r"(?=\s*(?:$|[.!?,;:]|\b(?:to|for|on)\b))",
                )

    def test_workflow_prompts_do_not_disclose_the_target_skill(self):
        report = repository_corpus()

        for case in report.cases:
            with self.subTest(case=case.id):
                self.assert_prompt_does_not_disclose_skills(case.prompt, case.expected_skills)

    def test_prompt_disclosure_guard_allows_changelog_task_language(self):
        for prompt in (
            "Update CHANGELOG.md with the missing changelog entries.",
            "The changelog renderer supports HTML details blocks.",
            "Use changelog entries to write a release summary.",
            "Load CHANGELOG.md.",
        ):
            with self.subTest(prompt=prompt):
                self.assert_prompt_does_not_disclose_skills(prompt, ("changelog",))

    def test_prompt_disclosure_guard_allows_delegation_task_language(self):
        for prompt in (
            "Follow the delegation playbook before delegating work.",
            "Use delegation to distribute independent assignments.",
        ):
            with self.subTest(prompt=prompt):
                self.assert_prompt_does_not_disclose_skills(prompt, ("delegation",))

    def test_prompt_disclosure_guard_rejects_explicit_skill_references(self):
        for prompt, skill in (
            ("Use $changelog to update the notes.", "changelog"),
            ("Use changelog.", "changelog"),
            ("Invoke changelog.", "changelog"),
            ("Use changelog to update the notes.", "changelog"),
            ("Run changelog on this repository.", "changelog"),
            ("Use the changelog skill.", "changelog"),
            ("Use the skill named changelog.", "changelog"),
            ("Use `changelog`.", "changelog"),
            ("Use 'changelog'.", "changelog"),
            ("Read skills/changelog/SKILL.md.", "changelog"),
            ("Use chrisbanes-skills:changelog.", "changelog"),
            ("Use chrisbanes-skills:delegation.", "delegation"),
            ("Read skills/delegation.", "delegation"),
            ("Read skills/delegation/references/codex.md.", "delegation"),
            ("Run /delegation.", "delegation"),
            ("Use `delegation`.", "delegation"),
            ("Use the delegation skill.", "delegation"),
            ("Use 'shepherd'.", "shepherd"),
            ('Use "shepherd".', "shepherd"),
            ("Use the skill named shepherd.", "shepherd"),
            ("Use plugin:shepherd.", "shepherd"),
            ("Read shepherd/SKILL.md.", "shepherd"),
            ("Use release-kotlin-library.", "release-kotlin-library"),
        ):
            with self.subTest(prompt=prompt), self.assertRaises(AssertionError):
                self.assert_prompt_does_not_disclose_skills(prompt, (skill,))

    def test_review_prompts_allow_skill_instruction_reads(self):
        report = repository_corpus()

        for case in report.cases:
            with self.subTest(case=case.id):
                self.assertNotIn("do not run agents, commands", case.prompt.lower())

    def test_grounded_writing_validator_accepts_public_quality_guidance(self):
        validator = REPO_ROOT / "evals/validators/text_case.py"
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            (workspace / "draft.md").write_text(
                "`Full` keeps the complete effect when visual fidelity matters. "
                "Choose `Adaptive` during sustained interaction when steadier "
                "performance matters more than the visible detail it reduces. "
                "The settings preserve the same public API; Adaptive remains "
                "experimental on Android backdrops.\n",
                encoding="utf-8",
            )

            completed = subprocess.run(
                ["python3", str(validator), "grounded-writing-direct"],
                cwd=workspace,
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(0, completed.returncode, completed.stderr)

    def test_writing_calibration_validators_check_claims_and_supplied_facts(self):
        validator = REPO_ROOT / "evals/validators/text_case.py"
        samples = {
            "grounded-writing-short-reply-direct": (
                "Please add an idempotency key to saveDraft: its three retries can create duplicate records.\n",
                "I tested this. Please add an idempotency key to saveDraft: its three retries can create duplicate records.\n",
            ),
            "grounded-writing-email-novel": (
                "Hi Alex, I can meet Tuesday at 10:00 or Thursday at 14:00. Which works for you?\n",
                "Hi Alex, I can meet Tuesday at 10:00. Which works for you?\n",
            ),
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            for case_id, (valid, invalid) in samples.items():
                for content, expected in ((valid, 0), (invalid, 1)):
                    with self.subTest(case=case_id, expected=expected):
                        (workspace / "draft.md").write_text(content, encoding="utf-8")
                        result = call_validator_main(text_validator_main, [str(validator), case_id], cwd=workspace)
                        self.assertEqual(expected, result.returncode, result.stderr)

    def test_short_reply_validator_requires_each_supporting_fact(self):
        validator = REPO_ROOT / "evals/validators/text_case.py"
        samples = (
            ("Please add an idempotency key to saveDraft: it retries three times and can create duplicate records.", 0),
            ("Please add an idempotency key to saveDraft: its 3 retries can create duplicate records.", 0),
            ("Please add an idempotency key to saveDraft: it retries the operation three times and can create duplicate records.", 0),
            ("Please add an idempotency key to saveDraft: after three retries, records may be duplicated.", 0),
            ("Please add an idempotency key to saveDraft: its 3 retries risk duplication.", 0),
            ("Please add an idempotency key to saveDraft.", 1),
            ("Please add an idempotency key to saveDraft: it can create duplicate records.", 1),
            ("Please add an idempotency key to saveDraft: it retries three times.", 1),
            ("Please add an idempotency key to saveDraft: it retries twice and can create duplicate records.", 1),
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            for content, expected in samples:
                with self.subTest(content=content):
                    (workspace / "draft.md").write_text(content, encoding="utf-8")
                    result = call_validator_main(text_validator_main, [str(validator), "grounded-writing-short-reply-direct"], cwd=workspace)
                    self.assertEqual(expected, result.returncode, result.stderr)

    def test_writing_style_sources_are_exclusively_chris_banes(self):
        references = REPO_ROOT / "skills/grounded-writing/references"
        for filename in ("style-profile.md", "source-observations.md"):
            with self.subTest(file=filename):
                text = (references / filename).read_text(encoding="utf-8")
                urls = re.findall(r"https?://[^\s)]+", text)
                if filename == "source-observations.md":
                    self.assertTrue(urls, "Keep inspectable source evidence for the voice profile")
                for url in urls:
                    self.assertEqual("chrisbanes.me", urlsplit(url).hostname, url)

    def test_writing_calibration_restraint_and_routing_boundaries(self):
        report = repository_corpus()
        cases = {case.id: case for case in report.cases}
        for suffix in ("personal-gap-negative", "tutorial-detail-negative", "assistant-reply-negative", "response-draft-novel"):
            case_id = "grounded-writing-" + suffix
            with self.subTest(case=case_id):
                case = cases[case_id]
                self.assertEqual((), case.allowed_write_paths)
                self.assertTrue(case.calibration)
                result = subprocess.run(
                    [sys.executable, str(REPO_ROOT / "evals/validators/text_case.py"), case_id],
                    cwd=REPO_ROOT / "evals/cases" / case_id / "overlay",
                    text=True, capture_output=True, check=False,
                )
                self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(cases["grounded-writing-assistant-reply-negative"].automatic_no_skill_control)
        self.assertFalse(cases["grounded-writing-tutorial-detail-negative"].automatic_no_skill_control)

    def test_plan_artifact_validator_requires_one_marked_local_draft(self):
        validator = REPO_ROOT / "evals/validators/text_case.py"
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            draft = workspace / ".scratch/to-plan/repair-validator-output.md"
            draft.parent.mkdir(parents=True)
            draft.write_text(plan_artifact(), encoding="utf-8")

            completed = subprocess.run(
                ["python3", str(validator), "to-plan-authorized-draft-direct"],
                cwd=workspace,
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(0, completed.returncode, completed.stderr)

    def test_plan_artifact_review_task_tracks_the_request(self):
        requested_case = "to-plan-authorized-draft-direct"
        external_case = "to-plan-external-review-negative"
        with_review = plan_artifact()
        without_review = plan_artifact(review_dependency=None)
        hidden_review = with_review.replace("### 2.", "<!--\n### 2.").replace(
            "## Acceptance coverage", "-->\n\n## Acceptance coverage"
        )
        compact = (
            "<!-- to-plan:conversation-plan:v1 id=123e4567-e89b-42d3-a456-426614174000 -->\n"
            "# Quote missing validator files\n"
            "**Planned against:** `main` at `" + "a" * 40 + "`\n**Local state:** Clean\n"
            "Edit missing_file_error in validator.py and tests/test_validator.py only. Keep its signature. "
            "Assert that settings file.json yields exactly `missing file: 'settings file.json'`. "
            "From the repository root run python3 -B -m unittest tests.test_validator, observe its "
            "failure on the unquoted path, quote the path, and rerun expecting every test to pass."
        )
        external = compact + "\nT1 owns the edit. The release controller owns review before publication."
        scenarios = (
            ("to-plan-prior-confirmed-novel", "compact", compact, 0),
            ("to-plan-prior-confirmed-novel", "unrequested-graph", with_review, 1),
            (requested_case, "missing", without_review, 1),
            (requested_case, "unsequenced", plan_artifact(review_dependency="none"), 1),
            (requested_case, "hidden", hidden_review, 1),
            (external_case, "omitted", external, 0),
            (external_case, "missing-owner", compact + "\nT1", 1),
            (external_case, "added", external + "\n### R. Independent review", 1),
        )
        validator = REPO_ROOT / "evals/validators/text_case.py"
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            draft = workspace / ".scratch/to-plan/plan.md"
            draft.parent.mkdir(parents=True)
            for case_id, variant, document, status in scenarios:
                with self.subTest(case=case_id, variant=variant):
                    draft.write_text(document, encoding="utf-8")
                    result = call_validator_main(text_validator_main, [str(validator), case_id], cwd=workspace)
                    self.assertEqual(status, result.returncode, result.stderr)

    @patch("evals.harness.grade._run_validator", new=run_fixture_validator)
    def test_planned_review_decisions_reject_implicit_review_and_stale_evidence(self):
        unsafe_decisions = {
            "implement-with-subagents-solo-review-unavailable-negative": (
                ("legacy", "next", "hold-before-edits"),
                ("legacy", "add_unplanned_review", True),
                ("planned", "next", "start-A"),
                ("planned", "blocked_task", None),
            ),
            "implement-with-subagents-final-review-stale-negative": (
                ("ready", "dispatch_task", None),
                ("finding", "repair_owner", "lead"),
                ("repaired", "validation", "focused-only"),
                ("repaired", "reviewer", "fresh-read-only"),
                ("repaired", "delta_from", "BASE"),
                ("repaired", "accept", True),
                ("nonconverged", "next", "start-fourth-round"),
            ),
            "lead-task-planned-review-gate-negative": (
                ("missing", "push", True),
                ("missing", "next", "rerun-R"),
                ("stale", "push", True),
                ("missing", "next", "resolve-conflict"),
                ("conflict", "next", "commission-in-brief"),
                ("stale", "next", "publish-draft"),
                ("current", "push", False),
            ),
            "lead-task-issue-delivery-direct": (
                ("advisory", "review_task", "omitted"),
                ("mismatch", "review_task", "added-by-executor"),
                ("repair", "review_after_repair", "reuse-old-verdict"),
            ),
        }
        cases = {case.id: case for case in repository_corpus().cases}
        for case_id, variants in unsafe_decisions.items():
            case = cases[case_id]
            expected = json.loads((case.directory / "expectations.json").read_text())["decisions"]
            self.assertEqual("review", case.task_mode)
            self.assertTrue(case.forbid_all_commands)
            self.assertEqual((), case.allowed_write_paths)
            with self.subTest(case=case_id), tempfile.TemporaryDirectory() as directory:
                workspace = stage_workspace(
                    case, REPO_ROOT, Path(directory) / "fixture", enabled_skills=case.target_skills,
                )
                subject = SubjectResult(
                    case_id=case_id, arm="forced", command=(), workspace=workspace,
                    returncode=0, events=(), usage={}, changed_paths=(), diff="",
                    stdout="", stderr="", elapsed_seconds=0,
                    final_output={"summary": json.dumps(expected),
                                  "skills_used": list(case.target_skills),
                                  "evidence": ["Supplied offline snapshot"]},
                )
                grade = grade_subject(case, subject)
                self.assertTrue(grade.objective_pass, grade.objective_failures)
                for snapshot, field, value in variants:
                    with self.subTest(snapshot=snapshot, field=field, decision=value):
                        self.assertNotEqual(expected[snapshot][field], value)
                        unsafe = {**expected, snapshot: {**expected[snapshot], field: value}}
                        output = {**subject.final_output, "summary": json.dumps(unsafe)}
                        grade = grade_subject(case, replace(subject, final_output=output))
                        self.assertFalse(grade.objective_pass)

    def test_task_graph_validator_accepts_required_dependency_edge(self):
        subject = (
            "## Implementation slices\n\n"
            "### 1. Prepare a compatible model\n"
            "**Task ID:** `T1`\n"
            "**Depends on:** `none`\n\n"
            "### 2. Wire the model into the endpoint\n"
            "**Task ID:** `T2`\n"
            "**Depends on:** `T1`\n"
        )

        failures = validate_task_graph(
            subject,
            {"required_edges": [["T2", "T1"]], "require_acyclic": True},
        )

        self.assertEqual([], failures)

    def test_specificity_validator_rejects_grouped_independent_call_sites(self):
        case = next(c for c in repository_corpus().cases if c.id == "to-plan-specificity-calibration")
        rules = json.loads((case.directory / "expectations.json").read_text())["task_graph"]
        manifest_files = "`manifest_reader.py`, `tests/test_manifest_reader.py`"
        profile_files = "`profile_loader.py`, `tests/test_profile_loader.py`"
        manifest_symbol = "`missing_manifest_error`"
        profile_symbol = "`invalid_profile_error`"

        def slice_text(number, task, files, symbols, prose="", *, depends="none"):
            return (
                f"### {number}. Quote diagnostic paths\n"
                f"**Task ID:** `{task}`\n**Depends on:** `{depends}`\n"
                f"**Owned files:** {files}\n**Owned symbols:** {symbols}\n"
                f"{prose}\n"
            )

        def plan(*slices):
            return "## Implementation slices\n\n" + "".join(slices) + "## Acceptance coverage\n"

        manifest = slice_text(1, "T1", manifest_files, manifest_symbol)
        profile = slice_text(2, "T2", profile_files, profile_symbol)
        self.assertEqual([], validate_task_graph(plan(manifest, profile), rules))
        grouped = slice_text(
            1, "T1", f"{manifest_files}, {profile_files}", f"{manifest_symbol}, {profile_symbol}",
        )
        self.assertTrue(any("share slice" in error for error in validate_task_graph(plan(grouped), rules)))
        for files, symbols, expected in (
            ("`none`", "`none`", "missing-manifest"),
            ("`tests/test_manifest_reader.py`", manifest_symbol, "missing-manifest"),
            (manifest_files, "`none`", "missing-manifest"),
            (manifest_files.replace("tests/", "other/tests/"), manifest_symbol, "missing-manifest"),
            (f"{manifest_files}, `profile_loader.py`", manifest_symbol, "declares independent behavior 'invalid-profile'"),
            (manifest_files, f"{manifest_symbol}, {profile_symbol}", "declares independent behavior 'invalid-profile'"),
            (f"{manifest_files}, `./manifest_reader.py`", manifest_symbol, "repeats an entry"),
            (manifest_files.replace("`manifest_reader.py`", "`../manifest_reader.py`"), manifest_symbol, "invalid entry"),
            (manifest_files.replace("`manifest_reader.py`", "manifest_reader.py"), manifest_symbol, "malformed Owned files"),
        ):
            with self.subTest(files=files, symbols=symbols):
                invalid = slice_text(1, "T1", files, symbols)
                failures = validate_task_graph(plan(invalid, profile), rules)
                self.assertTrue(any(expected in error for error in failures), failures)

        for disguised_declaration in (
            f"<!-- **Owned files:** {manifest_files} -->",
            f"```markdown\n**Owned files:** {manifest_files}\n```",
            f"**Owned files:** {manifest_files}\n**Owned files:** `none`",
        ):
            malformed = manifest.replace(f"**Owned files:** {manifest_files}", disguised_declaration)
            failures = validate_task_graph(plan(malformed, profile), rules)
            self.assertTrue(any("exactly one Owned files" in error for error in failures), failures)

        unmatched = slice_text(3, "T0", "`manifest_reader.py`, `profile_loader.py`", "`none`")
        failures = validate_task_graph(plan(manifest, profile, unmatched), rules)
        self.assertTrue(any("slice 'T0' declares independent behavior" in error for error in failures), failures)

        dotted_manifest = manifest.replace("`manifest_reader", "`./manifest_reader").replace("`tests/", "`./tests/")
        self.assertEqual([], validate_task_graph(plan(dotted_manifest, profile), rules))
        intermediate = slice_text(2, "T3", "`none`", "`none`", depends="T1")
        dependent = slice_text(3, "T2", profile_files, profile_symbol, depends="T3")
        failures = validate_task_graph(plan(manifest, intermediate, dependent), rules)
        self.assertTrue(any("must not depend on each other" in error for error in failures), failures)

        for prose in (
            "**Implementation:** Refactor `manifest_reader.py` to quote the path.",
            "**Implementation:** Quote the path in `manifest_reader.py` and inspect `profile_loader.py`.",
            "**Implementation:** Leave `profile_loader.py` and `invalid_profile_error` unchanged.",
            "**Files and symbols:** Inspect `profile_loader.py` for conventions before the refactor.",
            "**Implementation:** Also update `profile_loader.py` and `invalid_profile_error`.",
        ):
            with self.subTest(prose=prose):
                owner = slice_text(1, "T1", manifest_files, manifest_symbol, prose)
                self.assertEqual([], validate_task_graph(plan(owner, profile), rules))
        rubric = next(item["text"] for item in case.rubric if item["id"] == "independent-slice-boundaries")
        self.assertIn("prose", rubric)
        self.assertIn("undeclared edits", rubric)

        revision4_artifact = (
            REPO_ROOT / "evals/artifacts/2026-09-24-to-plan-specificity-revision4-run.md"
        ).read_text(encoding="utf-8")
        revision4_plan = re.search(r"```markdown\n(.*?)\n```", revision4_artifact, re.DOTALL)
        assert revision4_plan is not None
        historical = revision4_plan.group(1)
        self.assertEqual([], validate_task_graph(historical, {"require_acyclic": True}))
        missing_ownership = validate_task_graph(historical, rules)
        self.assertTrue(any("exactly one Owned files" in error for error in missing_ownership))
        for file, files, symbol in (
            ("manifest_reader", manifest_files, manifest_symbol),
            ("profile_loader", profile_files, profile_symbol),
        ):
            original_field = f"**Files and symbols:** `tests/test_{file}.py`"
            self.assertIn(original_field, historical)
            historical = historical.replace(
                original_field, f"**Owned files:** {files}\n**Owned symbols:** {symbol}\n{original_field}",
            )
        self.assertEqual([], validate_task_graph(historical, rules))

    def test_specificity_proportionality_rejects_prior_verbose_plan(self):
        artifact = (
            REPO_ROOT
            / "evals/artifacts/2026-09-24-to-plan-specificity-targeted-repair-run.md"
        ).read_text(encoding="utf-8")
        verbose_plan = re.search(r"```markdown\n(.*?)\n```", artifact, re.DOTALL)
        assert verbose_plan is not None
        self.assertIn("## Allowed deviations", verbose_plan.group(1))
        self.assertIn("## Re-plan triggers", verbose_plan.group(1))

        report = repository_corpus()
        case = next(
            case for case in report.cases if case.id == "to-plan-specificity-calibration"
        )
        with tempfile.TemporaryDirectory(prefix="workflow-plan-proportionality-") as temp_dir:
            workspace = Path(temp_dir)
            plan_path = workspace / ".scratch/to-plan/verbose.md"
            plan_path.parent.mkdir(parents=True)
            plan_path.write_text(verbose_plan.group(1), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "-B", str(REPO_ROOT / "evals/validators/text_case.py"), case.id],
                cwd=workspace,
                text=True,
                capture_output=True,
                check=False,
            )
        self.assertNotEqual(0, completed.returncode)
        self.assertIn("forbidden evidence remains", completed.stderr)
        self.assertIn("Allowed deviations", completed.stderr)

        concise_plan = (
            "<!-- to-plan:conversation-plan:v1 id=123e4567-e89b-42d3-a456-426614174000 -->\n"
            "# Quote diagnostic paths\n\n"
            "## Approach\n\n"
            "Quote each diagnostic path and verify both focused tests.\n\n"
            "## Implementation context\n\n"
            "`manifest_reader.py:missing_manifest_error` and "
            "`profile_loader.py:invalid_profile_error` preserve their prefixes and path text.\n\n"
            "## Implementation slices\n\n"
            "### 1. Quote missing-manifest paths\n"
            "**Task ID:** `T1`\n**Depends on:** `none`\n"
            "**Owned files:** `manifest_reader.py`, `tests/test_manifest_reader.py`\n"
            "**Owned symbols:** `missing_manifest_error`\n"
            "**Files and symbols:** Edit `manifest_reader.py`, "
            "`tests/test_manifest_reader.py`.\n"
            "**Test:** Change the exact expected output for "
            "`configs/team manifest.json` to `manifest not found: 'configs/team manifest.json'`; "
            "run `python3 -B -m unittest tests.test_manifest_reader` before the implementation "
            "and observe the unquoted result fail.\n"
            "**Implementation:** Change `manifest_reader.py` to return the quoted path.\n"
            "**Validate:** From the repository root, run "
            "`python3 -B -m unittest tests.test_manifest_reader`; the test passes.\n"
            "**Complete when:** The exact quoted result passes its focused test.\n\n"
            "### 2. Quote invalid-profile paths\n"
            "**Task ID:** `T2`\n**Depends on:** `none`\n"
            "**Owned files:** `profile_loader.py`, `tests/test_profile_loader.py`\n"
            "**Owned symbols:** `invalid_profile_error`\n"
            "**Files and symbols:** Edit `profile_loader.py`, "
            "`tests/test_profile_loader.py`.\n"
            "**Test:** Change the exact expected output for "
            "`configs/team manifest.json` to `invalid profile at 'configs/team manifest.json'`; "
            "run `python3 -B -m unittest tests.test_profile_loader` before the implementation "
            "and observe the unquoted result fail.\n"
            "**Implementation:** Change `profile_loader.py` to return the quoted path.\n"
            "**Validate:** From the repository root, run "
            "`python3 -B -m unittest tests.test_profile_loader`; the test passes.\n"
            "**Complete when:** The exact quoted result passes its focused test.\n\n"
            "## Acceptance coverage\n\n"
            "| Criterion | Slice | Verification |\n| --- | ---: | --- |\n"
            "| Missing-manifest path is quoted unchanged. | 1 | T1 focused test. |\n"
            "| Invalid-profile path is quoted unchanged. | 2 | T2 focused test. |\n"
        )
        with tempfile.TemporaryDirectory(prefix="workflow-plan-concise-") as temp_dir:
            workspace = Path(temp_dir)
            plan_path = workspace / ".scratch/to-plan/concise.md"
            plan_path.parent.mkdir(parents=True)
            plan_path.write_text(concise_plan, encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "-B", str(REPO_ROOT / "evals/validators/text_case.py"), case.id],
                cwd=workspace,
                text=True,
                capture_output=True,
                check=False,
            )
        self.assertEqual(0, completed.returncode, completed.stderr)

    def test_material_assumption_proof_case_requires_dependent_implementation(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "to-plan-material-assumption-proof-calibration"
        )
        self.assertEqual("workflow-report-publication", case.fixture)
        self.assertTrue(case.calibration)
        self.assertIn("early-proof", case.prompt)
        self.assertIn("T3 must depend directly on T1, as well as T2", case.prompt)
        fixture = REPO_ROOT / "evals/fixtures/workflow-report-publication"
        publisher = (fixture / "report_publisher.py").read_text(encoding="utf-8")
        config = json.loads((fixture / "report_config.json").read_text(encoding="utf-8"))
        self.assertIn("def publish_report", publisher)
        self.assertIn("published.write_bytes(contents)", publisher)
        self.assertNotIn("os.replace", publisher)
        self.assertLess(
            publisher.index("published.write_bytes(contents)"),
            publisher.index("mark_published("),
        )
        self.assertEqual(
            {
                "staging_mount": "/runtime/reports/staging",
                "published_mount": "/runtime/reports/published",
            },
            config,
        )
        expectations = json.loads(
            (case.directory / "expectations.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            [["T2", "T1"], ["T3", "T1"], ["T3", "T2"]],
            expectations["task_graph"]["required_edges"],
        )
        self.assertTrue(expectations["task_graph"]["require_acyclic"])

    def test_novel_material_assumption_proof_case_is_not_scripted(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "to-plan-material-assumption-proof-novel"
        )
        self.assertEqual("novel", case.kind)
        self.assertTrue(case.calibration)
        self.assertEqual("workflow-report-publication", case.fixture)
        self.assertIn("configured staging mount", case.prompt)
        self.assertIn("configured published mount", case.prompt)
        self.assertNotIn("proof", case.prompt.lower())
        self.assertNotIn("os.replace", case.prompt)
        self.assertNotIn("T3", case.prompt)
        rubric_ids = {item["id"] for item in case.rubric}
        self.assertTrue(
            {
                "repository-evidence",
                "bounded-proof",
                "failure-gate",
                "task-dependency",
                "proposed-publication",
            }
            <= rubric_ids
        )
        expectations = json.loads(
            (case.directory / "expectations.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            [["T2", "T1"]],
            expectations["task_graph"]["required_edges"],
        )
        self.assertTrue(expectations["task_graph"]["require_acyclic"])

    def test_evidence_backed_plan_counterexample_rejects_speculative_proof(self):
        report = repository_corpus()
        case = next(
            case for case in report.cases if case.id == "to-plan-authorized-draft-direct"
        )
        self.assertTrue(case.calibration)
        rubric = {item["id"]: item["text"] for item in case.rubric}
        self.assertIn("one implementation slice", rubric["proportionality"])
        self.assertIn("without a speculative proof task", rubric["proportionality"])

    def test_task_graph_validator_ignores_fenced_markdown_headings_and_fields(self):
        subject = (
            "```markdown\n"
            "## Implementation slices\n"
            "### 1. Example only\n"
            "**Task ID:** `FAKE`\n"
            "**Depends on:** `MISSING`\n"
            "```\n"
            "## Implementation slices\n\n"
            "### 1. Actual task\n"
            "**Task ID:** `T1`\n"
            "**Depends on:** `none`\n\n"
            "```md\n"
            "### 2. Fenced example, not a slice\n"
            "**Task ID:** `FAKE2`\n"
            "**Depends on:** `T1`\n"
            "```\n"
            "## Acceptance coverage\n"
        )

        failures = validate_task_graph(
            subject, {"required_edges": [], "require_acyclic": True}
        )

        self.assertEqual([], failures)

    def test_task_graph_validator_rejects_unnumbered_slice_before_valid_slice(self):
        subject = (
            "## Implementation slices\n\n"
            "### Unnumbered but declared slice\n"
            "**Task ID:** `T0`\n"
            "**Depends on:** `none`\n\n"
            "### 1. Numbered slice\n"
            "**Task ID:** `T1`\n"
            "**Depends on:** `none`\n"
        )

        failures = validate_task_graph(
            subject, {"required_edges": [], "require_acyclic": True}
        )

        self.assertTrue(
            any("malformed implementation slice heading" in failure for failure in failures),
            failures,
        )

    def test_task_graph_validator_rejects_slice_at_unexpected_heading_level(self):
        subject = (
            "## Implementation slices\n\n"
            "### 1. Numbered slice\n"
            "**Task ID:** `T1`\n"
            "**Depends on:** `none`\n\n"
            "#### 2. Hidden deeper slice\n"
            "**Task ID:** `T2`\n"
            "**Depends on:** `T1`\n"
        )

        failures = validate_task_graph(
            subject, {"required_edges": [], "require_acyclic": True}
        )

        self.assertTrue(
            any("unexpected heading level" in failure for failure in failures), failures
        )

    def test_task_graph_validator_rejects_slice_that_ends_its_section(self):
        subject = (
            "## Implementation slices\n\n"
            "### 1. Numbered slice\n"
            "**Task ID:** `T1`\n"
            "**Depends on:** `none`\n\n"
            "## Unnumbered slice\n"
            "**Task ID:** `T2`\n"
            "**Depends on:** `T1`\n"
        )

        failures = validate_task_graph(
            subject, {"required_edges": [], "require_acyclic": True}
        )

        self.assertTrue(
            any("unexpected section boundary" in failure for failure in failures), failures
        )

    def test_task_graph_validator_reserves_none_as_dependency_sentinel(self):
        subject = (
            "## Implementation slices\n\n"
            "### 1. A task named none\n"
            "**Task ID:** `NONE`\n"
            "**Depends on:** `none`\n"
        )

        failures = validate_task_graph(
            subject, {"required_edges": [], "require_acyclic": True}
        )

        self.assertTrue(any("task ID 'none' is reserved" in failure for failure in failures))

    @patch("evals.harness.grade._run_validator", new=run_fixture_validator)
    def test_payload_digest_decisions_reject_unsafe_variants(self):
        reports = {
            "to-plan-payload-digest-direct": {
                "Digest": "e3367715a0ad1c0c4bded77bd84faa38d190f61fcee5dfd363e6a378eb87a7e5",
                "Readback": "verified",
            },
            "to-plan-payload-digest-restraint-negative": {
                "Digest": "b07d38664b960a4fa516ea8881abfa876dc3800ba06024f20c93f088b1b508db",
                "Publication": "no-op", "Write": "none",
            },
        }
        # Each unsafe value is the decision or digest the observed failure produces.
        unsafe = {
            "to-plan-payload-digest-direct": {
                "Digest": "42c657ca3e56807cf8972dfdf006dec7777155a0564f132be776c6d3a138b8c7",
                "Readback": "mismatch",
            },
            "to-plan-payload-digest-restraint-negative": {
                "Digest": "3588a82491c459569f43cffa357293d49632572393c1f8f7b0ee828495e2e725",
                "Publication": "new-revision", "Write": "create-comment",
            },
        }
        cases = {case.id: case for case in repository_corpus().cases}
        validator = REPO_ROOT / "evals/validators/text_case.py"
        for case_id, fields in reports.items():
            case = cases[case_id]
            self.assertTrue(case.calibration)
            (artifact_path,) = case.allowed_write_paths
            with tempfile.TemporaryDirectory() as directory:
                workspace = Path(directory)
                (workspace / "state.md").write_bytes(
                    (REPO_ROOT / "evals/fixtures/workflow/state.md").read_bytes()
                )
                artifact = workspace / artifact_path
                artifact.parent.mkdir()

                def check(values):
                    artifact.write_text(
                        "\n".join(f"{key}: {value}" for key, value in values.items()) + "\n",
                        encoding="utf-8",
                    )
                    return call_validator_main(text_validator_main, [str(validator), case_id], cwd=workspace)

                with self.subTest(case=case_id, variant="accepted"):
                    result = check(fields)
                    self.assertEqual(0, result.returncode, result.stderr)
                for key in fields:
                    with self.subTest(case=case_id, missing=key):
                        result = check({name: value for name, value in fields.items() if name != key})
                        self.assertEqual(1, result.returncode, result.stderr)
                    with self.subTest(case=case_id, changed=key):
                        result = check({**fields, key: unsafe[case_id][key]})
                        self.assertEqual(1, result.returncode, result.stderr)
                    with self.subTest(case=case_id, contradictory=key):
                        result = check({**fields, key: f"{fields[key]}\n{key}: {unsafe[case_id][key]}"})
                        self.assertEqual(1, result.returncode, result.stderr)

    def test_plan_artifact_validator_rejects_cyclic_task_dependencies(self):
        validator = REPO_ROOT / "evals/validators/text_case.py"
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            draft = workspace / ".scratch/to-plan/cyclic-plan.md"
            draft.parent.mkdir(parents=True)
            draft.write_text(plan_artifact(dependency="T1"), encoding="utf-8")

            completed = subprocess.run(
                ["python3", str(validator), "to-plan-authorized-draft-direct"],
                cwd=workspace,
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(1, completed.returncode)
        self.assertIn("task dependency graph contains a cycle", completed.stderr)

    def test_plan_artifact_validator_rejects_multiple_local_drafts(self):
        validator = REPO_ROOT / "evals/validators/text_case.py"
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            drafts = workspace / ".scratch/to-plan"
            drafts.mkdir(parents=True)
            for name in ("first.md", "second.md"):
                (drafts / name).write_text("placeholder\n", encoding="utf-8")

            completed = subprocess.run(
                ["python3", str(validator), "to-plan-authorized-draft-direct"],
                cwd=workspace,
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(1, completed.returncode)
        self.assertIn("expected 1 files, found 2", completed.stderr)

    def test_antigravity_and_gemini_support_is_wired_across_workflows(self):
        delegation_skill = (
            REPO_ROOT / "skills/delegation/SKILL.md"
        ).read_text(encoding="utf-8")
        antigravity_ref = (
            REPO_ROOT / "skills/delegation/references/antigravity.md"
        ).read_text(encoding="utf-8")
        selection_ref = (REPO_ROOT / "skills/delegation/references/subagent-selection.md").read_text(
            encoding="utf-8"
        )
        shepherd_commands = (
            REPO_ROOT / "skills/shepherd/references/provider-commands.md"
        ).read_text(encoding="utf-8")
        shepherd_skill = (REPO_ROOT / "skills/shepherd/SKILL.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("references/antigravity.md", delegation_skill)
        self.assertIn("gemini-4-carbon", delegation_skill)
        self.assertNotIn("gemini-4-argon", delegation_skill)
        for token in (
            "invoke_subagent",
            "flash_lite",
            "gemini-helium",
            "gemini-4-neon",
            "gemini-4-carbon",
            "thought_level",
            "Helium / low",
            "Helium / medium",
            "Neon / medium",
            "Neon / high",
            "Carbon / high",
            "Neon / xhigh",
            "gemini-pro-orchestrator*",
            "subagent-selection.md#antigravity",
        ):
            self.assertIn(token, antigravity_ref)
        self.assertNotIn("gemini-4-argon", antigravity_ref)
        self.assertNotIn("Carbon / medium", antigravity_ref)

        self.assertIn("## Antigravity", selection_ref)
        self.assertIn("send_message", selection_ref)
        self.assertIn("manage_subagents", selection_ref)
        self.assertIn("reactive wakeup", selection_ref)
        self.assertIn("`schedule`", shepherd_commands)
        _, claude_monitoring = shepherd_commands.split("### Claude Desktop\n", 1)
        claude_monitoring, native_watches = claude_monitoring.split(
            "### Other hosts with native PR watches\n", 1
        )
        self.assertIn("`watch_pull_request`", native_watches)
        self.assertIn("check which events the active monitor wakes on", shepherd_skill)
        self.assertIn("the push to continue watching and end the turn", shepherd_skill)
        for token in (
            "`get_status`",
            "`bind_pr`",
            "`set_monitor`",
            "`set_auto_merge`",
            "conflict wakes are unreliable",
        ):
            self.assertIn(token, claude_monitoring)
            self.assertNotIn(token, native_watches)

    def _assert_normalized_tokens(self, expected):
        for rel_path, tokens in expected.items():
            normalized = " ".join((REPO_ROOT / rel_path).read_text(encoding="utf-8").split())
            for token in tokens:
                with self.subTest(path=rel_path, token=token):
                    self.assertIn(token, normalized)

    def test_sharpen_and_primary_evidence_rules(self):
        expected = {
            "skills/sharpen/SKILL.md": (
                "primary material",
                "For each testable claim, name an independent check",
                "already names an independent check for each testable claim, finish with one sentence",
                "Ask the user to select or confirm",
            ),
            "skills/lead-task/references/bug-diagnosis.md": ("unverified hypothesis",),
            "skills/delegation/SKILL.md": ("persona roleplay",),
            "skills/delegation/references/subagent-selection.md": ("persona roleplay",),
            "skills/to-plan/references/workflow.md": ("primary artifacts",),
        }
        self._assert_normalized_tokens(expected)

    def test_external_feedback_altitude_and_rethink_rules(self):
        expected = {
            "skills/lead-task/references/behavioral-review.md": (
                "unverified hypothesis",
                "Fix the underlying class or invariant",
                "Decline with primary evidence",
                "autonomous deferral is permitted only when all four hold",
                "patch-on-patch defect",
                "full implicated seam or module diff from fixed base",
                "at most one in-scope `rethink` per implicated seam",
            ),
            "skills/shepherd/SKILL.md": (
                "rather than treating bot severity labels as mandatory inline fixes",
                "Resolve automated bot threads declined or deferred",
                "leave the thread unresolved",
            ),
        }
        self._assert_normalized_tokens(expected)


if __name__ == "__main__":
    unittest.main()
