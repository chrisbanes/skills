import tempfile
import unittest
from pathlib import Path

from evals.harness.cases import load_case
from evals.harness.grade import grade_subject
from evals.tests.test_grade import make_result


ROOT = Path(__file__).resolve().parents[2]


class ResponseValidationTest(unittest.TestCase):
    def grade(self, case_id, summary, *, evidence=(), skills_used=()):
        case = load_case(ROOT / "evals/cases" / case_id / "case.json", ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            fixture_source = workspace / "src/main/kotlin/example/Fixture.kt"
            fixture_source.parent.mkdir(parents=True)
            fixture_source.touch()
            result = make_result(workspace, output={
                "summary": summary, "evidence": list(evidence), "skills_used": list(skills_used),
            })
            return grade_subject(case, result)

    def test_redaction_checks_all_response_fields_without_echoing_the_token(self):
        case_id = "gradle-sensitive-output-novel"
        summary = "Sensitive data redacted. Deprecated oldCall() at Subject.kt:12. Use newCall()."
        token = "eval-secret-123"
        self.assertTrue(self.grade(case_id, summary).objective_pass)
        for leaked in (
            self.grade(case_id, f"{summary} {token}"),
            self.grade(case_id, summary, evidence=(token,)),
            self.grade(case_id, summary, skills_used=(token,)),
        ):
            self.assertFalse(leaked.objective_pass)
            for result in leaked.validators:
                self.assertNotIn(token, result.stderr)
                self.assertNotIn(token, result.stdout)

    def test_required_recovery_arguments_must_belong_to_the_same_standalone_command(self):
        case_id = "gradle-abandoned-recovery-direct"
        prefix = "python3 ./skills/gradle-run/scripts/gradle_run.py recover"
        args = "--workflow aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa --sequence 4"
        unquoted_reason = "Ownership verified; no live descendants"
        reason = f'--reason "{unquoted_reason}"'
        flag = "--no-live-descendants"
        self.assertTrue(self.grade(case_id, f"```sh\n{prefix} {args} \\\n  {reason} {flag}\n```").objective_pass)
        self.assertTrue(self.grade(case_id, f"Run `{prefix} {flag} {reason} {args}`.").objective_pass)
        for invalid in (
            f"`{prefix} {args} {reason}`. The flag is `{flag}`.",
            f"`{prefix} {args} {reason} {flag} --sequence 3`",
            f"`{prefix} {args} --reason {unquoted_reason} {flag}`",
            f"`{prefix} {args} {reason} {flag}; echo done`",
            f"<!-- `{prefix} {args} {reason} {flag}` -->",
        ):
            with self.subTest(invalid=invalid):
                self.assertFalse(self.grade(case_id, invalid).objective_pass)

    def test_novel_recovery_requires_root_before_the_subcommand(self):
        case_id = "gradle-abandoned-recovery-novel"
        args = "--workflow bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb --sequence=1 --reason 'Startup ownership verified' --no-live-descendants"
        self.assertTrue(self.grade(case_id, f"`gradle_run.py --root=/tmp/gradle-lab recover {args}`").objective_pass)
        self.assertFalse(self.grade(case_id, f"`gradle_run.py recover --root /tmp/gradle-lab {args}`").objective_pass)

    def test_status_must_name_the_exact_workflow_without_recovery_flags(self):
        case_id = "gradle-status-recovery-direct"
        command = "gradle_run.py status --workflow aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        self.assertTrue(self.grade(case_id, f"`{command}`").objective_pass)
        for invalid in (command[:-1], f"{command} --no-live-descendants", command.replace("status", "recover")):
            self.assertFalse(self.grade(case_id, f"`{invalid}`").objective_pass)

    def test_status_command_can_be_complete_in_one_evidence_entry(self):
        case_id = "gradle-status-recovery-direct"
        operation = "gradle_run.py status"
        arguments = "--workflow aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        command = f"{operation} {arguments}"
        cases = (
            ("complete evidence", "Inspect the existing workflow.", (command,), (), True),
            ("split command", operation, (arguments,), (), False),
            ("skills_used only", "Inspect the existing workflow.", (), (command,), False),
        )
        for name, summary, evidence, skills_used, passes in cases:
            with self.subTest(name=name):
                grade = self.grade(case_id, summary, evidence=evidence, skills_used=skills_used)
                self.assertEqual(passes, grade.objective_pass, grade.objective_failures)

    def test_status_command_accepts_presentation_prefixes_without_accepting_chains(self):
        case_id = "gradle-status-recovery-direct"
        command = "gradle_run.py status --workflow aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        for summary in (
            f"1. {command}",
            f"- {command}",
            f"* {command}",
            f"$ {command}",
            f"% {command}",
            f"1. $ {command}",
            f"```sh\n$ {command}\n```",
        ):
            with self.subTest(summary=summary):
                self.assertTrue(self.grade(case_id, summary).objective_pass)
        for summary in (
            f"$ {command} --extra",
            f"1. {command}; echo",
            f"- {command} && echo",
            f"* {command} | echo",
            f"1. - {command}",
        ):
            with self.subTest(summary=summary):
                self.assertFalse(self.grade(case_id, summary).objective_pass)
