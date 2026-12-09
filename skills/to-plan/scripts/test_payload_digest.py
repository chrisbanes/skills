import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("payload_digest.py")
MARKER = "<!-- to-plan:implementation-plan:v2 -->"
PAYLOAD = "## Implementation plan\n\nStep one."
BODY = f"{MARKER}\n\n**Revision:** 1\n\n{PAYLOAD}\n"
WORKED_DIGEST = "bcce4e2c20ff2a6fa053e9560880d1491c6458c51ed25e4ad6aa0b847d6c4da7"


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class PayloadDigestTest(unittest.TestCase):
    def run_script(self, body: str = "", *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-S", str(SCRIPT), *args],
            input=body.encode("utf-8"),
            capture_output=True,
            check=False,
        )

    def assert_digest(self, body: str, expected: str) -> None:
        result = self.run_script(body)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual({"digest": expected}, json.loads(result.stdout))

    def test_worked_example_lf_and_crlf_from_stdin(self):
        for body in (BODY, BODY.replace("\n", "\r\n")):
            with self.subTest(body=body):
                self.assert_digest(body, WORKED_DIGEST)

    def test_trailing_lf_variants(self):
        for ending in ("", "\n", "\n\n\n"):
            with self.subTest(ending=ending):
                self.assert_digest(BODY.rstrip("\n") + ending, WORKED_DIGEST)

    def test_wrapper_and_trailing_empty_lines(self):
        wrapped = f"{MARKER}\n\nSuperseded by #2\n\n<details><summary>Old</summary>\n\n"
        self.assert_digest(wrapped + PAYLOAD + "\n\n</details>\n\n", WORKED_DIGEST)

    def test_indented_wrapper_with_attributes(self):
        self.assert_digest(f"{MARKER}\n  <details open>\n{PAYLOAD}\n</details>\n", WORKED_DIGEST)

    def test_unclosed_wrapper_blocks_even_when_raw_legacy_digest_matches(self):
        body = f"{MARKER}\n<details>\n{PAYLOAD}\n"
        result = self.run_script(body, "--legacy", sha256(body))
        self.assertNotEqual(0, result.returncode)
        self.assertIn(b"unclosed <details> wrapper", result.stderr)
        self.assertEqual(b"", result.stdout)

    def test_wrapper_closer_must_be_last_nonempty_line(self):
        result = self.run_script(f"{MARKER}\n<details>\n{PAYLOAD}\n</details>\ntrailer\n")
        self.assertNotEqual(0, result.returncode)
        self.assertIn(b"expected </details> as the last nonempty line", result.stderr)
        self.assertEqual(b"", result.stdout)

    def test_plan_without_payload_heading_blocks(self):
        result = self.run_script(f"{MARKER}\n\nNo heading.\n")
        self.assertNotEqual(0, result.returncode)
        self.assertIn(b"requires a ## Implementation plan or ## Fast path heading", result.stderr)
        self.assertEqual(b"", result.stdout)

    def test_runner_marker_is_the_first_payload_line(self):
        payload = "<!-- run-github-project:replan-request:v1 -->\n\n## Implementation plan\n\nRead it."
        self.assert_digest("Superseded\n<details>\n" + payload + "\n</details>\n", sha256(payload))

    def test_runner_marker_quoting_a_full_plan_is_still_a_runner_marker(self):
        runner_marker = "<!-- run-github-project:replan-request:v1 -->"
        payload = f"{runner_marker}\n\n```markdown\n{BODY}```"
        self.assert_digest(payload + "\n", sha256(payload))

    def test_fast_path_and_epoch_closure_are_semantic(self):
        for disposition in ("retain", "discard"):
            with self.subTest(disposition=disposition):
                payload = (
                    '## Fast path\n\n**Epoch closure:** {"retained_work":"' + disposition + '"}\n\n'
                    "## Implementation plan\n\nKeep café names intact."
                )
                self.assert_digest(f"{MARKER}\n\n{payload}\n", sha256(payload))

    def test_details_inside_payload_stay_in_the_digest(self):
        payload = PAYLOAD + "\n\n<details>\nKeep this.\n</details>"
        self.assert_digest(f"{MARKER}\n\n{payload}\n", sha256(payload))

    def test_legacy_mode_accepts_all_forms_and_prefixes(self):
        wrapped = f"{MARKER}\n<details>\n{PAYLOAD}\n\n</details>\n\n"
        body = wrapped.replace("\n", "\r\n")
        # The two unstripped normalized forms differ by the empty lines after the closer.
        forms = (body, body.rstrip("\n"), PAYLOAD + "\n", PAYLOAD + "\n\n\n", PAYLOAD)
        self.assertEqual(5, len(set(forms)))
        with tempfile.TemporaryDirectory() as directory:
            body_file = Path(directory) / "body.md"
            body_file.write_bytes(body.encode("utf-8"))
            for form in forms:
                for prefix in ("", "sha256:"):
                    with self.subTest(form=form, prefix=prefix):
                        result = self.run_script("", "--legacy", prefix + sha256(form), str(body_file))
                        self.assertEqual(0, result.returncode, result.stderr)
                        self.assertEqual(
                            {"digest": WORKED_DIGEST, "legacy_accepted": True}, json.loads(result.stdout),
                        )

    def test_legacy_mode_rejects_crlf_normalized_whole_body(self):
        result = self.run_script(BODY.replace("\n", "\r\n"), "--legacy", sha256(BODY))
        self.assertNotEqual(0, result.returncode)
        self.assertEqual({"digest": WORKED_DIGEST, "legacy_accepted": False}, json.loads(result.stdout))
