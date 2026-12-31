import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from evals.harness.cases import (
    CaseValidationError,
    load_case,
    validate_corpus,
    validate_skill_entrypoint_sizes,
)
from evals.harness.skills import automatically_invokable_public_skills
from evals.harness.suites import PUBLIC_SKILLS


def valid_manifest(**overrides):
    manifest = {
        "id": "compose-state-authoring-direct",
        "title": "Replace unsafe public mutable state",
        "family": "state-effects",
        "target_skills": ["compose-state-and-effects"],
        "expected_skills": ["compose-state-and-effects"],
        "task_mode": "edit",
        "kind": "direct",
        "fixture": "compose-jvm",
        "allowed_write_paths": ["src/main/kotlin/example/Subject.kt"],
        "validators": [
            {"argv": ["python3", "checks/check_subject.py"], "timeout_seconds": 30}
        ],
        "rubric": [{"id": "safe-state", "text": "State writes are snapshot-aware"}],
        "provenance": {"kind": "synthetic"},
    }
    manifest.update(overrides)
    return manifest


class CaseContractTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        (self.root / "skills" / "compose-state-and-effects").mkdir(parents=True)
        (self.root / "skills" / "compose-state-and-effects" / "SKILL.md").write_text(
            "---\nname: compose-state-and-effects\ndescription: Use when testing skill contracts.\n---\n",
            encoding="utf-8",
        )
        (self.root / "evals" / "fixtures" / "compose-jvm").mkdir(parents=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_case(self, manifest):
        case_dir = self.root / "evals" / "cases" / manifest["id"]
        case_dir.mkdir(parents=True)
        (case_dir / "case.json").write_text(json.dumps(manifest), encoding="utf-8")
        (case_dir / "prompt.md").write_text("Fix the subject.\n", encoding="utf-8")
        return case_dir

    def write_skill_entrypoint(self, name, size):
        entrypoint = self.root / "skills" / name / "SKILL.md"
        entrypoint.parent.mkdir(parents=True, exist_ok=True)
        entrypoint.write_bytes(b"x" * size)
        return entrypoint

    def test_allows_skill_entrypoint_at_exact_utf8_byte_limit(self):
        self.write_skill_entrypoint("exact-limit", 8_000)

        validate_skill_entrypoint_sizes(self.root)

    def test_reports_every_skill_entrypoint_over_utf8_byte_limit(self):
        self.write_skill_entrypoint("too-large", 8_001)
        self.write_skill_entrypoint("also-too-large", 9_999)

        with self.assertRaisesRegex(
            CaseValidationError,
            r"(?s)skills/also-too-large/SKILL.md: 9999 bytes \(maximum 8000\).*"
            r"skills/too-large/SKILL.md: 8001 bytes \(maximum 8000\)",
        ):
            validate_skill_entrypoint_sizes(self.root)

    def test_loads_a_valid_case_through_the_manifest_contract(self):
        case_dir = self.write_case(valid_manifest())

        case = load_case(case_dir / "case.json", self.root)

        self.assertEqual("compose-state-authoring-direct", case.id)
        self.assertEqual(("compose-state-and-effects",), case.expected_skills)
        self.assertEqual(("compose-state-and-effects",), case.allowed_skills)
        self.assertFalse(case.calibration)
        self.assertFalse(case.automatic_no_skill_control)
        self.assertEqual("Fix the subject.\n", case.prompt)

    def test_allows_a_no_skill_automatic_control(self):
        case_dir = self.write_case(valid_manifest(automatic_no_skill_control=True))

        case = load_case(case_dir / "case.json", self.root)

        self.assertTrue(case.automatic_no_skill_control)

    def test_requires_automatic_no_skill_control_to_be_boolean(self):
        case_dir = self.write_case(valid_manifest(automatic_no_skill_control="yes"))

        with self.assertRaisesRegex(
            CaseValidationError, "automatic_no_skill_control must be a boolean"
        ):
            load_case(case_dir / "case.json", self.root)

    def test_allowed_skills_must_include_every_expected_skill(self):
        case_dir = self.write_case(
            valid_manifest(
                allowed_skills=[],
            )
        )

        with self.assertRaisesRegex(
            CaseValidationError, "allowed_skills must include expected_skills"
        ):
            load_case(case_dir / "case.json", self.root)

    def test_case_rejects_invalid_field_combinations_when_constructed_directly(self):
        case_dir = self.write_case(valid_manifest())
        case = load_case(case_dir / "case.json", self.root)
        for fields, reason in (
            ({"allowed_skills": ()}, "allowed_skills must include expected_skills"),
            ({"kind": "routing", "expected_skills": ()}, "routing cases require"),
            ({"task_mode": "review"}, "review cases cannot declare writable paths"),
            ({"allow_skill_reference_reads": True}, "requires forbid_all_commands"),
        ):
            with self.subTest(fields=fields), self.assertRaisesRegex(CaseValidationError, reason):
                replace(case, **fields)

    def test_requires_calibration_marker_to_be_boolean(self):
        case_dir = self.write_case(valid_manifest(calibration="yes"))

        with self.assertRaisesRegex(CaseValidationError, "calibration must be a boolean"):
            load_case(case_dir / "case.json", self.root)

    def test_rejects_validator_paths_that_escape_the_case_contract(self):
        for argv in (["../check.py"], ["/tmp/check.py"]):
            with self.subTest(argv=argv):
                case_dir = self.write_case(
                    valid_manifest(
                        id="unsafe-" + str(len(argv[0])),
                        validators=[{"argv": argv, "timeout_seconds": 30}],
                    )
                )

                with self.assertRaisesRegex(CaseValidationError, "validator argv"):
                    load_case(case_dir / "case.json", self.root)

    def test_rejects_mutable_or_ambiguous_historical_provenance(self):
        historical = {
            "kind": "historical",
            "source_url": "https://github.com/example/project",
            "revision": "main",
            "license": "Apache-2.0",
            "normalization_note": "Package only",
        }
        case_dir = self.write_case(
            valid_manifest(id="historical-case", provenance=historical)
        )

        with self.assertRaisesRegex(CaseValidationError, "full lowercase Git SHA"):
            load_case(case_dir / "case.json", self.root)

    def test_rejects_unknown_manifest_fields(self):
        manifest = valid_manifest()
        manifest["validators"][0]["timeout_second"] = 30
        case_dir = self.write_case(manifest)

        with self.assertRaisesRegex(CaseValidationError, r"\$\.validators\[0\].*timeout_second"):
            load_case(case_dir / "case.json", self.root)

    def test_requires_referenced_validator_file(self):
        case_dir = self.write_case(valid_manifest(
            validators=[{"argv": ["python3", "@validators/check.py"], "timeout_seconds": 30}],
        ))
        manifest = case_dir / "case.json"
        with self.assertRaisesRegex(CaseValidationError, "missing validator file: @validators/check.py"):
            load_case(manifest, self.root)

        validator = self.root / "evals" / "validators" / "check.py"
        validator.parent.mkdir()
        validator.touch()
        self.assertEqual(load_case(manifest, self.root).directory, case_dir.resolve())

    def test_requires_expectations_only_for_validators_that_read_them(self):
        manifest = valid_manifest()
        case_dir = self.write_case(manifest)
        self.assertEqual(1, validate_corpus(self.root, allow_incomplete=True).case_count)

        validator = self.root / "evals" / "validators" / "text_case.py"
        validator.parent.mkdir()
        validator.touch()
        manifest["validators"][0]["argv"] = ["python3", "@validators/text_case.py", manifest["id"]]
        (case_dir / "case.json").write_text(json.dumps(manifest), encoding="utf-8")

        with self.assertRaisesRegex(
            CaseValidationError, r"expectations\.json.*required by @validators/text_case\.py",
        ):
            validate_corpus(self.root, allow_incomplete=True)

        (case_dir / "expectations.json").write_text("{}", encoding="utf-8")
        self.assertEqual(1, validate_corpus(self.root, allow_incomplete=True).case_count)

    def test_requires_decision_fields_to_be_named_in_prompt(self):
        source = self.write_case(valid_manifest()) / "expectations.json"
        source.write_text('{"decisions": {"s1": {"action": "stop", "lanes": "blocked"}}}', encoding="utf-8")
        prompt = source.parent / "prompt.md"
        prompt.write_text("Report `action` for each scenario.\n", encoding="utf-8")

        with self.assertRaisesRegex(CaseValidationError, r"expectations\.json.*decision fields: lanes"):
            validate_corpus(self.root, allow_incomplete=True)

        prompt.write_text("Report `action` and `lanes` for each scenario.\n", encoding="utf-8")
        self.assertEqual(1, validate_corpus(self.root, allow_incomplete=True).case_count)

    def test_rejects_invalid_expectations_even_with_incomplete_corpus_allowed(self):
        source = self.write_case(valid_manifest()) / "expectations.json"
        for payload, message in (
            ("{", r"cannot read .*expectations\.json"),
            ('{"must_matc": []}', "must_matc"),
            ('{"file_globs": [{"pattern": "src/*.kt", "count": 1, "must_match": ["["]}]}', "not a 'regex'"),
            ('{"exact_content_by_file": {"../outside.txt": "value"}}', "not a 'relative-path'"),
            ('{"file_globs": [{"pattern": "src/**.kt", "count": 1}]}', "not a 'relative-glob'"),
        ):
            with self.subTest(payload=payload):
                source.write_text(payload, encoding="utf-8")
                with self.assertRaisesRegex(CaseValidationError, message):
                    validate_corpus(self.root, allow_incomplete=True)

    def test_reports_invalid_skill_metadata_during_corpus_validation(self):
        entrypoint = self.root / "skills" / "compose-state-and-effects" / "SKILL.md"
        original = entrypoint.read_text(encoding="utf-8")
        entrypoint.write_text(original.replace("Use when", "Use whenever"), encoding="utf-8")
        with self.assertRaisesRegex(CaseValidationError, r"SKILL\.md \$\.description"):
            validate_corpus(self.root, allow_incomplete=True)

        entrypoint.write_text(original.replace("name: compose-state-and-effects", "name: other"), encoding="utf-8")
        with self.assertRaisesRegex(CaseValidationError, "name must match skill directory"):
            validate_corpus(self.root, allow_incomplete=True)

        entrypoint.write_text(original, encoding="utf-8")
        policy = entrypoint.parent / "agents" / "openai.yaml"
        policy.parent.mkdir()
        policy.write_text("policy:\n  allow_implicit_invocations: false\n", encoding="utf-8")
        with self.assertRaisesRegex(CaseValidationError, r"openai\.yaml \$\.policy.*allow_implicit_invocations"):
            validate_corpus(self.root, allow_incomplete=True)

    def test_automatically_invokable_public_skills_parses_yaml_policy(self):
        for skill in PUBLIC_SKILLS:
            skill_dir = self.root / "skills" / skill
            skill_dir.mkdir(parents=True, exist_ok=True)
            (skill_dir / "SKILL.md").write_text(
                f"---\nname: {skill}\ndescription: Use when testing {skill}.\n---\n",
                encoding="utf-8",
            )

        commented = self.root / "skills" / "compose-animations" / "agents" / "openai.yaml"
        commented.parent.mkdir(parents=True, exist_ok=True)
        commented.write_text(
            "policy:\n  # allow_implicit_invocation: false\n  allow_implicit_invocation: true\n",
            encoding="utf-8",
        )

        double_spaced = self.root / "skills" / "shepherd" / "agents" / "openai.yaml"
        double_spaced.parent.mkdir(parents=True, exist_ok=True)
        double_spaced.write_text(
            "policy:\n  allow_implicit_invocation:  false\n",
            encoding="utf-8",
        )

        enabled = automatically_invokable_public_skills(self.root)
        self.assertIn("compose-animations", enabled)
        self.assertNotIn("shepherd", enabled)

    def test_reports_incomplete_corpus_without_weakening_strict_validation(self):
        self.write_case(valid_manifest())

        report = validate_corpus(self.root, allow_incomplete=True)

        self.assertEqual(1, report.case_count)
        self.assertIn("compose-state-hoisting", "\n".join(report.missing_coverage))
        with self.assertRaisesRegex(CaseValidationError, "corpus coverage"):
            validate_corpus(self.root)


if __name__ == "__main__":
    unittest.main()
