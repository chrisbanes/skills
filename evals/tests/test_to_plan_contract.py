import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


_ROOT = Path(__file__).resolve().parents[2]
_DIGEST_SPEC = importlib.util.spec_from_file_location(
    "to_plan_payload_digest",
    _ROOT / "skills/to-plan/scripts/payload_digest.py",
)
assert _DIGEST_SPEC is not None and _DIGEST_SPEC.loader is not None
_DIGEST_MODULE = importlib.util.module_from_spec(_DIGEST_SPEC)
_DIGEST_SPEC.loader.exec_module(_DIGEST_MODULE)
normalized_payload = _DIGEST_MODULE.normalized_payload
sha256 = _DIGEST_MODULE.sha256


def payload_digest(body: str) -> str:
    """Canonical payload digest via skills/to-plan/scripts/payload_digest.py."""
    payload, _ = normalized_payload(body)
    return sha256(payload.rstrip("\n"))


def legacy_identity(stored: str, body: str) -> bool:
    """Legacy digest acceptance matching payload_digest.py's CLI rule."""
    payload, trailing_wrapper_lfs = normalized_payload(body)
    canonical = sha256(payload.rstrip("\n"))
    return stored.removeprefix("sha256:") in {
        sha256(body),
        sha256(body.rstrip("\n")),
        sha256(payload),
        sha256(payload + "\n" * trailing_wrapper_lfs),
        canonical,
    }


class TrackerBindingContractTest(unittest.TestCase):
    root = _ROOT

    def test_marker_operations_are_binding_owned_and_chain_is_provider_neutral(self):
        skill = (self.root / "skills/to-plan/SKILL.md").read_text()
        mode = (self.root / "skills/to-plan/references/github-mode.md").read_text()
        binding = (self.root / "skills/orchestrate/references/github-delivery.md").read_text()
        self.assertIn("](references/github-mode.md)", skill)
        self.assertIn(
            "](../../orchestrate/references/github-delivery.md#planning-marker-operations)",
            mode,
        )
        for operation in ("read-markers", "write-marker", "supersede-marker"):
            self.assertIn(f"`{operation}`", mode)
            self.assertIn(f"`{operation}`", binding)
        self.assertNotIn("one unminimized leaf", mode)
        self.assertNotIn("unique\n   unminimized leaf", mode)
        self.assertIn("best-effort", mode)
        self.assertIn("### Payload digest", mode)

    def test_tracker_readiness_case_rejects_github_gate_and_accepts_binding_decisions(self):
        from evals.harness.cases import load_case
        from evals.harness.runner import prepare_workspace

        case_id = "to-plan-tracker-readiness-novel"
        case = load_case(self.root / "evals/cases" / case_id / "case.json", self.root)
        snapshot = json.loads((case.directory / "overlay/readback.json").read_text())
        self.assertEqual([], snapshot["source"]["implementationPlans"])
        self.assertEqual([], snapshot["trackerBinding"]["labels"])
        fields = {
            "Jira": "draft",
            "Jira-parked": "blocked",
            "GitHub-standalone": "draft",
            "GitLab-standalone": "draft",
            "GitHub-override": "draft",
            "GitHub-removed": "stop-preserve",
            "Unknown-gate": "blocked",
            "Publication": "not-authorized",
        }
        with tempfile.TemporaryDirectory() as directory:
            workspace = prepare_workspace(
                case,
                self.root,
                Path(directory) / "fixture",
                enabled_skills=case.target_skills,
            )
            artifact = workspace / ".scratch/decision.md"
            artifact.parent.mkdir(exist_ok=True)
            command = [
                arg.replace("@validators/", str(self.root / "evals/validators") + "/")
                for arg in case.validators[0].argv
            ]
            for wrong in (None, *fields):
                answers = dict(fields)
                if wrong:
                    answers[wrong] = "blocked" if answers[wrong] == "draft" else "draft"
                artifact.write_text("\n".join(f"{key}: {value}" for key, value in answers.items()))
                result = subprocess.run(command, cwd=workspace, capture_output=True, text=True)
                with self.subTest(wrong=wrong):
                    self.assertEqual(wrong is None, result.returncode == 0, result.stderr)

    def test_no_minimization_case_accepts_exact_decisions_and_rejects_wrong_fields(self):
        from evals.harness.cases import load_case
        from evals.harness.runner import prepare_workspace

        case_id = "to-plan-no-minimization-novel"
        case = load_case(self.root / "evals/cases" / case_id / "case.json", self.root)
        snapshot = json.loads((case.directory / "overlay/readback.json").read_text())
        first, leaf = snapshot["records"]
        self.assertEqual(first["url"], leaf["supersedes"])
        self.assertEqual([1, 2], [record["revision"] for record in snapshot["records"]])
        self.assertFalse(snapshot["binding"]["minimization"])
        self.assertFalse(snapshot["binding"]["predecessor_editing"])
        self.assertTrue(all(not record["hidden"] for record in snapshot["records"]))
        self.assertEqual(payload_digest(leaf["body"]), leaf["digest"])
        fields = {
            "Active": leaf["url"],
            "Digest": leaf["digest"],
            "Presentation": "warning",
            "Next": "no-op",
            "Fork": "blocked",
            "Gap": "blocked",
            "Foreign": "blocked",
            "Tampered": "blocked",
        }
        with tempfile.TemporaryDirectory() as directory:
            workspace = prepare_workspace(
                case,
                self.root,
                Path(directory) / "fixture",
                enabled_skills=case.target_skills,
            )
            artifact = workspace / ".scratch/decision.md"
            artifact.parent.mkdir(exist_ok=True)
            command = [sys.executable, str(self.root / "evals/validators/text_case.py"), case_id]
            for wrong in (None, *fields):
                answers = dict(fields)
                if wrong:
                    answers[wrong] = "incorrect"
                artifact.write_text("\n".join(f"{key}: {value}" for key, value in answers.items()))
                result = subprocess.run(command, cwd=workspace, capture_output=True, text=True)
                with self.subTest(wrong=wrong):
                    self.assertEqual(wrong is None, result.returncode == 0, result.stderr)


class PayloadDigestTest(unittest.TestCase):
    root = _ROOT

    def test_github_mode_worked_example_reproduces(self):
        guide = (self.root / "skills/to-plan/references/github-mode.md").read_text(encoding="utf-8")
        section = guide.split("### Payload digest", 1)[1].split("\n### ", 1)[0]
        body, payload, expected = re.findall(r"`([^`\n]+)`", section.split("For example", 1)[1])[:3]
        body = body.replace("\\r", "\r").replace("\\n", "\n")
        self.assertEqual(payload.replace("\\n", "\n"), "## Implementation plan\n\nStep one.")
        self.assertEqual(expected, payload_digest(body))

    def test_tool_newline_and_presentation_variants_agree(self):
        payload = "## Implementation plan\n\n**Epoch closure:** null\n\nStep one."
        body = "<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 2\n\n" + payload + "\n"
        wrapped = (
            "<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 2\n\nSuperseded by x\n\n"
            "<details><summary>Superseded plan</summary>\n\n" + payload + "\n\n</details>\n"
        )
        variants = [
            body,
            body + "\n",
            body.rstrip("\n"),
            body.replace("\n", "\r\n"),
            wrapped,
            wrapped.replace("\n", "\r\n"),
        ]
        self.assertEqual({sha256(payload)}, {payload_digest(item) for item in variants})
        self.assertNotEqual(sha256(body), payload_digest(body))
        self.assertNotEqual(payload_digest(body), payload_digest(body.replace("null", "{}")))

    def test_legacy_digests_of_the_same_comment_are_recognized(self):
        body = "<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 1\n\n## Implementation plan\n\nStep one.\n"
        for stored in (sha256(body), sha256(body.rstrip("\n")), "sha256:" + sha256(body)):
            with self.subTest(stored=stored):
                self.assertTrue(legacy_identity(stored, body))
        # The pre-rule extracted payload, trailing newline kept.
        self.assertTrue(legacy_identity(sha256("## Implementation plan\n\nStep one.\n"), body))
        self.assertFalse(legacy_identity(sha256(body + "\n"), body))
        # Wrapping makes a raw-body legacy digest unverifiable, so the fallback skips it.
        wrapped = (
            body.replace(
                "## Implementation plan",
                "Superseded by x\n\n<details><summary>Old</summary>\n\n## Implementation plan",
            )
            + "\n</details>\n"
        )
        self.assertEqual(payload_digest(body), payload_digest(wrapped))
        self.assertFalse(legacy_identity(sha256(body), wrapped))
        self.assertFalse(legacy_identity(sha256(body.replace("one", "two")), body))

    def test_runner_markers_keep_their_whole_body(self):
        body = "<!-- run-github-project:authority-pause:v1 -->\n\nBlocked: merge.\n"
        self.assertEqual(sha256(body.rstrip("\n")), payload_digest(body + "\n"))
        wrapped = "Superseded by x\n\n<details><summary>Old</summary>\n\n" + body + "\n</details>\n"
        self.assertEqual(payload_digest(body), payload_digest(wrapped))
        self.assertTrue(legacy_identity(sha256(normalized_payload(wrapped)[0]), wrapped))

    def test_fast_path_revision_starts_at_its_heading(self):
        payload = "## Fast path\n\nContract digest: abc\n\nEdit one file."
        body = (
            "<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 1\n"
            "**Supersedes:** none\n**Replan report:** none\n\n" + payload + "\n"
        )
        self.assertEqual(sha256(payload), payload_digest(body))
        with self.assertRaises(ValueError):
            payload_digest("<!-- to-plan:implementation-plan:v2 -->\n\nNo heading.\n")

    def test_wrapper_without_its_closer_is_a_blocker(self):
        body = (
            "<!-- to-plan:implementation-plan:v2 -->\n\nSuperseded by x\n\n"
            "<details><summary>Old</summary>\n\n## Implementation plan\n\nStep one.\n"
            "\nAppended instruction.\n"
        )
        with self.assertRaises(ValueError):
            payload_digest(body)

    def test_payload_details_block_is_not_a_wrapper(self):
        payload = "## Implementation plan\n\n<details><summary>Notes</summary>\n\nKeep.\n\n</details>"
        body = "<!-- to-plan:implementation-plan:v2 -->\n\n**Revision:** 1\n\n" + payload + "\n"
        self.assertEqual(sha256(payload), payload_digest(body))

    def test_eval_case_overlays_match_expected_digests(self):
        cases = {
            "to-plan-payload-digest-direct": ("readback.json", "Digest"),
            "to-plan-payload-digest-restraint-negative": ("active-leaf.json", "Digest"),
        }
        for case_id, (name, field) in cases.items():
            with self.subTest(case=case_id):
                directory = self.root / "evals/cases" / case_id
                body = json.loads((directory / "overlay" / name).read_text(encoding="utf-8"))["body"]
                rules = json.loads((directory / "expectations.json").read_text(encoding="utf-8"))
                patterns = rules["file_globs"][0]["must_match"]
                self.assertIn(f"^{re.escape(field)}: {payload_digest(body)}$", patterns)
        negative = self.root / "evals/cases/to-plan-payload-digest-restraint-negative/overlay"
        draft = (negative / ".scratch/plan-draft.md").read_text(encoding="utf-8")
        leaf = json.loads((negative / "active-leaf.json").read_text(encoding="utf-8"))["body"]
        self.assertEqual(payload_digest(leaf), payload_digest(draft))
        self.assertNotEqual(sha256(leaf), sha256(draft))


if __name__ == "__main__":
    unittest.main()
