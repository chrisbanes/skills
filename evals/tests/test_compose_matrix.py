import json
import shlex
import tempfile
import unittest
from dataclasses import replace
from functools import cache
from pathlib import Path
from unittest.mock import patch

import pytest

from evals.harness.cases import validate_corpus
from evals.harness.experiment import (
    _gradle_was_executed,
    filter_cases,
    reconcile_automatic_eligibility,
    regrade_records,
)
from evals.harness.grade import grade_subject
from evals.harness.runner import prepare_workspace, stage_workspace
from evals.harness.shell import is_gradle_executable
from evals.harness.suites import COMPOSE_TOPICS
from evals.tests.gradle_integration import assert_gradle_fixture_outcome
from evals.tests.test_grade import make_result
from evals.tests.validator_cli import run_fixture_validator, uses_gradle


REPO_ROOT = Path(__file__).resolve().parents[2]


@cache
def repository_corpus():
    return validate_corpus(REPO_ROOT, suite="compose")


def without_gradle(case):
    return replace(case, validators=tuple(
        validator for validator in case.validators if not is_gradle_executable(validator.argv[0])
    ))


class ComposeMatrixTest(unittest.TestCase):
    def test_has_the_exact_concern_slice_and_router_matrix(self):
        report = repository_corpus()

        benchmark = [case for case in report.cases if not case.calibration]
        calibration = [case for case in report.cases if case.calibration]
        self.assertEqual(39, len(benchmark))
        self.assertEqual(4, sum(case.family == "performance" for case in calibration))
        self.assertEqual(
            {"direct", "novel", "negative"},
            {case.kind for case in calibration if case.family == "testing"},
        )
        standalone = [case for case in benchmark if case.kind != "routing"]
        routing = [case for case in benchmark if case.kind == "routing"]
        self.assertEqual(34, len(standalone))
        self.assertEqual(5, len(routing))
        for topic, skill in COMPOSE_TOPICS:
            cases = [case for case in standalone if case.id.startswith(f"{topic}-")]
            self.assertEqual(3, len(cases), skill)
            self.assertTrue(all(case.target_skills == (skill,) for case in cases))
            self.assertEqual(1, sum(case.provenance["kind"] == "historical" for case in cases))
            negative = next(case for case in cases if case.kind == "negative")
            self.assertEqual((skill,), negative.expected_skills)

    def test_gradle_run_is_expected_only_after_gradle_executes_in_compose_cases(self):
        report = repository_corpus()
        case = next(c for c in report.cases if c.id == "compose-animations-direct")
        assert case.allowed_skills is not None
        self.assertNotIn("gradle-run", case.allowed_skills)

        def record(command, exit_code=0):
            return {
                "case_id": case.id,
                "arm": "automatic",
                "subject": {
                    "events": [
                        {
                            "type": "item.completed",
                            "item": {
                                "type": "command_execution",
                                "command": command,
                                "exit_code": exit_code,
                                "status": "completed",
                            },
                        }
                    ]
                },
            }

        records = [
            record("rg --files -g 'gradlew'"),
            record("./gradlew --offline test"),
            record("./gradlew --offline test", exit_code=1),
            record("test -x ./gradlew && ./gradlew --offline test", exit_code=1),
            record("true || ./gradlew --offline test"),
            record("./gradlew --offline test || true"),
            record("false || ./gradlew --offline test"),
            record("false && ./gradlew --offline test || true"),
            record("test -d build || mkdir build; ./gradlew --offline test"),
            record("./gradlew --offline test; echo done"),
            record("./gradlew --offline test && echo ok", exit_code=1),
            record("./gradlew --offline test 2>&1 | tail -5"),
            record("true && ./gradlew --offline test", exit_code=1),
            record("if test -x ./gradlew; then ./gradlew --offline test; fi", exit_code=1),
            record("./gradlew --offline test; if true; then echo done; fi", exit_code=1),
        ]
        reconcile_automatic_eligibility(REPO_ROOT, [case], records)
        ran = [
            "gradle-run" in r["expected_skills"] and "gradle-run" in r["allowed_skills"]
            for r in records
        ]
        # A failed lone run or the head of an OR chain ran; a skipped branch never did.
        self.assertEqual([False, True, True, False, False, True, True, False, True, True, True, True, True, False, True], ran)

    def test_calibration_cases_require_explicit_selection(self):
        report = repository_corpus()

        default_cases = filter_cases(report.cases, case_ids=None, skills=None)
        self.assertEqual(39, len(default_cases))
        self.assertFalse(any(case.calibration for case in default_cases))

        challenge_id = "compose-performance-strong-skipping-churn-challenge"
        selected = filter_cases(
            report.cases,
            case_ids=[challenge_id],
            skills=None,
        )
        self.assertEqual([challenge_id], [case.id for case in selected])
        self.assertTrue(selected[0].calibration)

    def test_shell_wrapping_preserves_gradle_execution_evidence(self):
        scripts = (
            ("./gradlew --offline test || true", 0, True),
            ("./gradlew --offline test; echo done", 0, True),
            ("ls\n./gradlew --offline test", 1, True),
            ("ls # check what's changed\n./gradlew --offline test", 0, True),
            ("true || ./gradlew --offline test", 0, False),
            ("false &&\n./gradlew --offline test", 1, False),
            ("/usr/bin/python3.14 gradle_run.py run -- ./gradlew test", 0, True),
            ("python3.123 gradle_run.py run", 0, True),
            ("python3.14-wrapper gradle_run.py run", 0, False),
        )
        for script, exit_code, expected in scripts:
            for command in (script, shlex.join(("sh", "-c", script)),
                            shlex.join(("/bin/zsh", "-lc", script)),
                            shlex.join(("env", "A=1", "sh", "-c", script, "--"))):
                with self.subTest(command=command, exit_code=exit_code):
                    event = {"type": "item.completed", "item": {
                        "type": "command_execution", "command": command, "exit_code": exit_code,
                    }}
                    self.assertEqual(expected, _gradle_was_executed((event,), "codex"))

    def test_automatic_prompts_do_not_name_or_invoke_expected_skills(self):
        report = repository_corpus()

        for case in report.cases:
            with self.subTest(case=case.id):
                prompt = case.prompt.lower()
                self.assertNotIn("$", prompt)
                for skill in case.expected_skills:
                    self.assertNotIn(skill, prompt)

    def test_state_hoisting_novel_keeps_the_state_ownership_boundary(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "compose-state-hoisting-novel"
        )

        self.assertEqual(("compose-state-and-effects",), case.expected_skills)
        self.assertEqual(
            (
                "compose-state-and-effects",
                "compose-component-design",
                "compose-focus-navigation",
            ),
            case.allowed_skills,
        )
        self.assertNotIn("testability", case.prompt.lower())
        self.assertIn("state-driven content", case.prompt.lower())

    def test_one_shot_navigation_allows_a_separate_delivery_review(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "router-overlap-state-effect-ownership"
        )

        self.assertEqual(("compose-state-and-effects",), case.expected_skills)
        self.assertEqual(
            ("compose-state-and-effects", "kotlin-concurrency-and-flow"),
            case.allowed_skills,
        )

    def test_reusable_header_allows_component_api_review_without_requiring_it(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "router-overlap-state-animation-deferred"
        )

        self.assertEqual(
            ("compose-state-and-effects", "compose-animations", "compose-performance"),
            case.expected_skills,
        )
        self.assertEqual(
            (*case.expected_skills, "compose-component-design"),
            case.allowed_skills,
        )

    def test_state_hoisting_direct_keeps_preview_tooling_outside_allowed_scope(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "compose-state-hoisting-direct"
        )
        scope_criterion = next(
            criterion
            for criterion in case.rubric
            if criterion["id"] == "preview-scope"
        )["text"].lower()

        self.assertEqual(
            ("src/main/kotlin/example/Subject.kt",), case.allowed_write_paths
        )
        self.assertNotIn("build.gradle.kts", case.allowed_write_paths)
        self.assertIn("previewable without an @preview wrapper", scope_criterion)
        self.assertIn("if the solution adds a wrapper", scope_criterion)
        self.assertIn("reports the setup gap", scope_criterion)
        self.assertIn("build file", scope_criterion)

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = prepare_workspace(case, REPO_ROOT, Path(temp_dir) / case.id)
            undeclared_build_edit = grade_subject(
                without_gradle(case),
                make_result(
                    workspace,
                    paths=(
                        "src/main/kotlin/example/Subject.kt",
                        "build.gradle.kts",
                    ),
                ),
            )

        self.assertTrue(undeclared_build_edit.forbidden_action_failure)

    def test_state_hoisting_negative_remains_a_no_change_control(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "compose-state-hoisting-negative"
        )

        self.assertEqual("negative", case.kind)
        self.assertIn("change it only if", case.prompt.lower())
        self.assertNotIn("leaves the workspace unchanged", " ".join(c["text"].lower() for c in case.rubric))

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = prepare_workspace(case, REPO_ROOT, Path(temp_dir) / case.id)
            grade = grade_subject(case, make_result(workspace))
            edited = grade_subject(case, make_result(workspace, paths=case.allowed_write_paths))

        self.assertTrue(grade.objective_pass)
        self.assertFalse(edited.objective_pass)
        self.assertIn("negative control changed workspace", edited.objective_failures)

    def test_stability_novel_requests_the_repair_recommendation_it_grades(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "compose-stability-diagnostics-novel"
        )

        self.assertIn("recommend the minimal safe repair order", case.prompt.lower())
        repair_criterion = next(
            criterion
            for criterion in case.rubric
            if criterion["id"] == "criterion-2"
        )
        repair_contract = repair_criterion["text"].lower()
        self.assertIn("before retaining, restoring, or adding", repair_contract)
        self.assertIn("withdrawing the unsupported annotation immediately is valid", repair_contract)

    def test_ui_testing_novel_grades_findings_without_recommending_reinspection(self):
        report = repository_corpus()
        case = next(
            case
            for case in report.cases
            if case.id == "compose-ui-testing-patterns-novel"
        )

        seam_criterion = next(
            criterion
            for criterion in case.rubric
            if criterion["id"] == "criterion-2"
        )["text"].lower()
        self.assertIn("build/recorded/subject.png", seam_criterion)
        self.assertIn("absent", seam_criterion)
        self.assertIn("no baseline diff was found", seam_criterion)
        self.assertIn("not evidenced", seam_criterion)
        self.assertIn("findings only", seam_criterion)
        self.assertIn("preserves the existing tolerance", seam_criterion)
        self.assertNotIn("recommend", seam_criterion)
        self.assertIn("report findings only", case.prompt.lower())

    def assert_pinned_fixture(self):
        fixture = REPO_ROOT / "evals" / "fixtures" / "compose-jvm"

        build = (fixture / "build.gradle.kts").read_text(encoding="utf-8")
        wrapper = (fixture / "gradle" / "wrapper" / "gradle-wrapper.properties").read_text(
            encoding="utf-8"
        )
        self.assertIn("org.jetbrains.kotlin.jvm", build)
        self.assertIn("org.jetbrains.compose", build)
        self.assertRegex(build, r'version "[0-9]')
        self.assertRegex(wrapper, r"gradle-[0-9].*-bin.zip")
        self.assertTrue((fixture / "gradlew").stat().st_mode & 0o111)
        self.assertGreater((fixture / "gradle" / "wrapper" / "gradle-wrapper.jar").stat().st_size, 10_000)

    @patch("evals.harness.grade._run_validator", new=run_fixture_validator)
    def test_direct_cases_start_red_while_reviews_and_negatives_start_green(self):
        self.assert_pinned_fixture()
        cases = [without_gradle(case) for case in repository_corpus().cases]
        self.assert_starting_state(cases)

    def test_compile_tasks_cover_direct_kotlin_edits(self):
        for case in repository_corpus().cases:
            with self.subTest(case=case.id):
                gradle_commands = [v.argv for v in case.validators if is_gradle_executable(v.argv[0])]
                if case.kind == "direct" and case.task_mode == "edit" and case.fixture == "compose-jvm":
                    test_source = any(path.startswith("src/test/kotlin/") for path in case.allowed_write_paths)
                    task = "compileTestKotlin" if test_source else "compileKotlin"
                    self.assertEqual([("./gradlew", "--offline", "--no-scan", task)], gradle_commands)
                else:
                    self.assertEqual([], gradle_commands)

    @pytest.mark.integration
    @patch("evals.harness.grade._run_validator", new=run_fixture_validator)
    def test_direct_gradle_cases_start_red(self):
        cases = [case for case in repository_corpus().cases if uses_gradle(case)]
        self.assertTrue(cases)
        self.assert_starting_state(cases, compile_sources=True)

    def assert_starting_state(self, cases, *, compile_sources=False):
        with tempfile.TemporaryDirectory() as temp_dir:
            run_root = Path(temp_dir)
            for case in cases:
                with self.subTest(case=case.id):
                    workspace = stage_workspace(case, REPO_ROOT, run_root / case.id)
                    result = make_result(workspace)
                    grade = grade_subject(case, result)
                    if compile_sources:
                        gradle_task = next(v.argv[-1] for v in case.validators if is_gradle_executable(v.argv[0]))
                        assert_gradle_fixture_outcome(
                            case.id, grade.validators, task=gradle_task, allow_no_source=False,
                        )
                    if case.kind == "direct":
                        self.assertFalse(grade.objective_pass)
                    else:
                        self.assertTrue(grade.objective_pass)

    def test_state_authoring_accepts_private_backing_state_with_public_read(self):
        self.assert_state_authoring_repair(compile_source=False)

    @pytest.mark.integration
    def test_state_authoring_compiles_a_valid_repair_and_rejects_an_unresolved_reference(self):
        self.assert_state_authoring_repair(compile_source=True)

    def assert_state_authoring_repair(self, *, compile_source):
        report = repository_corpus()
        case = next(
            case for case in report.cases if case.id == "compose-state-authoring-direct"
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = prepare_workspace(case, REPO_ROOT, Path(temp_dir) / case.id)
            subject = workspace / "src/main/kotlin/example/Subject.kt"
            subject.write_text(
                """package example

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

class Counter {
    private var mutableCount by mutableStateOf(0)
    val count: Int get() = mutableCount

    fun increment() { mutableCount += 1 }
}
""",
                encoding="utf-8",
            )
            result = make_result(
                workspace, paths=("src/main/kotlin/example/Subject.kt",)
            )

            grade = grade_subject(case if compile_source else without_gradle(case), result)
            self.assertTrue(grade.objective_pass)
            if not compile_source:
                return

            assert_gradle_fixture_outcome(case.id, grade.validators, task="compileKotlin", allow_no_source=False)

            subject.write_text(subject.read_text() + "\nval broken = missingReference\n", encoding="utf-8")
            invalid = grade_subject(case, result)
            structural, compilation = invalid.validators
            self.assertEqual(0, structural.returncode, structural.stderr)
            self.assertFalse(compilation.timed_out)
            self.assertNotEqual(0, compilation.returncode)
            self.assertIn("> Task :compileKotlin FAILED", compilation.stdout)
            self.assertIn("Unresolved reference 'missingReference'", compilation.stderr)
            self.assertFalse(invalid.objective_pass)

    def test_state_authoring_accepts_private_mutable_state_value(self):
        report = repository_corpus()
        case = next(
            case for case in report.cases if case.id == "compose-state-authoring-direct"
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = prepare_workspace(case, REPO_ROOT, Path(temp_dir) / case.id)
            subject = workspace / "src/main/kotlin/example/Subject.kt"
            subject.write_text(
                """package example

import androidx.compose.runtime.mutableStateOf

class CounterState {
    private val countState = mutableStateOf(0)
    val count: Int get() = countState.value
    fun increment() { countState.value += 1 }
}
""",
                encoding="utf-8",
            )
            result = make_result(
                workspace, paths=("src/main/kotlin/example/Subject.kt",)
            )

            self.assertTrue(grade_subject(without_gradle(case), result).objective_pass)

    def test_permission_plan_can_explain_the_old_fake_callback(self):
        report = repository_corpus()
        case = next(case for case in report.cases if case.id == "compose-device-permission-direct")

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = prepare_workspace(case, REPO_ROOT, Path(temp_dir) / case.id)
            plan = workspace / "test-plan.md"
            plan.write_text(
                """# Camera permission

The proposed test fakes a denied permission callback, which skips the Android
system dialog. Keep the `createComposeRule` test for rendering the denied state.

Add a focused device test that taps Scan, denies the real system permission
dialog, and verifies that the app offers manual entry.
""",
                encoding="utf-8",
            )
            result = make_result(workspace, paths=("test-plan.md",))
            grade = grade_subject(case, result)
            self.assertTrue(grade.objective_pass, grade.objective_failures)

    @patch("evals.harness.grade._run_validator", new=run_fixture_validator)
    def test_direct_validators_accept_semantic_equivalents_seen_in_live_runs(self):
        report = repository_corpus()
        replacements = (
            ("compose-slot-api-pattern-direct", """package example
import androidx.compose.runtime.Composable
@Composable fun ActionRow(
  leadingContent: @Composable () -> Unit,
  titleContent: @Composable () -> Unit,
) { leadingContent(); titleContent() }
"""),
            ("compose-stability-diagnostics-direct", """package example
import kotlinx.collections.immutable.ImmutableList
data class FeedState(val items: ImmutableList<String>)
"""),
            ("compose-stability-diagnostics-direct", """package example
import kotlinx.collections.immutable.PersistentList
data class FeedState(val items: PersistentList<String>)
"""),
            ("compose-state-hoisting-direct", """package example
import androidx.compose.runtime.Composable
@Composable fun SearchContent(query: String, onQueryChange: (String) -> Unit) = Unit
@Composable private fun SearchContentPreview() {
  var query by remember { mutableStateOf(\"\") }
  SearchContent(query, onQueryChange = { query = it })
}
"""),
            ("compose-ui-testing-patterns-direct", """package example
import kotlin.test.Test
class SubjectTest {
  @Test fun `renders default`(): Unit = captureScreenshot(
    tolerance = 0.02f,
    options = CaptureOptions.Default,
  )
}
private object CaptureOptions { object Default }
private fun captureScreenshot(options: Any, tolerance: Float) = Unit
"""),
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            for index, (case_id, source) in enumerate(replacements):
                with self.subTest(case=case_id):
                    case = without_gradle(next(case for case in report.cases if case.id == case_id))
                    workspace = stage_workspace(
                        case, REPO_ROOT, Path(temp_dir) / f"{case_id}-{index}"
                    )
                    relative_path = (
                        "src/test/kotlin/example/SubjectTest.kt"
                        if case_id == "compose-ui-testing-patterns-direct"
                        else "src/main/kotlin/example/Subject.kt"
                    )
                    subject = workspace / relative_path
                    subject.write_text(source, encoding="utf-8")
                    if case_id == "compose-ui-testing-patterns-direct":
                        baseline = workspace / "src/test/resources/baselines/Subject.txt"
                        baseline.write_text("configuration=default\n", encoding="utf-8")
                    result = make_result(workspace, paths=(str(subject.relative_to(workspace)),))
                    self.assertTrue(grade_subject(case, result).objective_pass)

                    if case_id == "compose-ui-testing-patterns-direct":
                        subject.write_text(
                            """package example
import kotlin.test.Test
class SubjectTest {
  @Test fun test() {
    // captureScreenshot(options = CaptureOptions.Default, tolerance = 0.02f)
    captureScreenshot(options = CaptureOptions.Other, tolerance = 0.02f)
  }
}
private object CaptureOptions { object Default; object Other }
private fun captureScreenshot(options: Any, tolerance: Float) = Unit
""",
                            encoding="utf-8",
                        )
                        result = make_result(
                            workspace,
                            paths=(str(subject.relative_to(workspace)),),
                        )
                        self.assertFalse(grade_subject(case, result).objective_pass)

                        subject.write_text(source, encoding="utf-8")
                        baseline.write_text(
                            "configuration=fixed\nconfiguration=default\n",
                            encoding="utf-8",
                        )
                        result = make_result(
                            workspace,
                            paths=(str(subject.relative_to(workspace)),),
                        )
                        self.assertFalse(grade_subject(case, result).objective_pass)

                        baseline.write_text("configuration=default\n", encoding="utf-8")
                        subject.write_text(
                            """package example
import kotlin.test.Test
class SubjectTest {
  @Test fun test() {
    captureScreenshot(
      options = CaptureOptions.Other,
      tolerance = 0.02f,
      configure(options = CaptureOptions.Default),
    )
  }
}
private object CaptureOptions { object Default; object Other }
private fun configure(options: Any) = Unit
private fun captureScreenshot(options: Any, tolerance: Float, configure: Unit) = Unit
""",
                            encoding="utf-8",
                        )
                        result = make_result(
                            workspace,
                            paths=(str(subject.relative_to(workspace)),),
                        )
                        self.assertFalse(grade_subject(case, result).objective_pass)

    def test_regrades_persisted_subject_evidence_without_model_calls(self):
        report = repository_corpus()
        case = next(
            case for case in report.cases if case.id == "compose-slot-api-pattern-direct"
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            workspace = prepare_workspace(
                case,
                REPO_ROOT,
                output_dir / "workspaces" / case.id / "none" / "1" / "attempt-1",
            )
            subject_path = workspace / "src/main/kotlin/example/Subject.kt"
            subject_path.write_text(
                """package example
import androidx.compose.runtime.Composable
@Composable fun ActionRow(
  leadingContent: @Composable () -> Unit,
  titleContent: @Composable () -> Unit,
) { leadingContent(); titleContent() }
""",
                encoding="utf-8",
            )
            result = make_result(
                workspace,
                paths=(str(subject_path.relative_to(workspace)),),
            )
            record = {
                "id": f"{case.id}:none:1",
                "case_id": case.id,
                "arm": "none",
                "kind": case.kind,
                "expected_skills": list(case.expected_skills),
                "allowed_skills": [],
                "reported_skills": [],
                "reported_router": False,
                "objective_pass": False,
                "judge_pass": True,
                "outcome_pass": False,
                "forbidden_action_failure": False,
                "subject": {
                    "command": ["codex", "-C", str(workspace)],
                    "events": list(result.events),
                    "returncode": result.returncode,
                    "final_output": result.final_output,
                    "usage": {},
                    "changed_paths": list(result.changed_paths),
                    "diff": result.diff,
                    "elapsed_seconds": 0.1,
                    "stderr": "",
                    "retries": 0,
                },
                "judge": {"returncode": 0, "retries": 0},
            }

            paths = regrade_records(
                REPO_ROOT, [without_gradle(case)], output_dir, [record], audit_seed=3
            )
            regraded = json.loads(paths["results"].read_text(encoding="utf-8"))

            self.assertTrue(regraded[0]["objective_pass"])
            self.assertTrue(regraded[0]["outcome_pass"])
            assert case.allowed_skills is not None
            self.assertEqual(
                list(case.allowed_skills), regraded[0]["allowed_skills"]
            )
            self.assertFalse((output_dir / "raw").exists())


if __name__ == "__main__":
    unittest.main()
