"""Exercise the reference verifiers with injected HTTP responses."""

import importlib.util
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from email.message import Message
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError


SCRIPT = Path(__file__).with_name("verify_release.py")
URLS = ["https://maven.example.invalid/library/1.2.0/library-1.2.0." + suffix for suffix in ("pom", "jar")]
SHA = "a" * 40


def load_adapter():
    spec = importlib.util.spec_from_file_location("verify_release", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    with patch.object(sys, "path", [str(SCRIPT.parent), *sys.path]):
        spec.loader.exec_module(module)
    return module


class Response(io.BytesIO):
    def __init__(self, status, body=b""):
        super().__init__(body)
        self.status = status


def http_error(status):
    return HTTPError(URLS[0], status, "synthetic provider body", Message(), io.BytesIO(b"synthetic provider body"))


def ci_run(**overrides):
    return {"head_sha": SHA, "head_branch": "1.2.0", "event": "push", "workflow_id": 8, "run_number": 42,
            "status": "completed", "conclusion": "success", **overrides}


def ci_response(*runs, total=None):
    body = {"total_count": len(runs) if total is None else total, "workflow_runs": runs}
    return Response(200, json.dumps(body).encode("utf-8"))


class VerificationTest(unittest.TestCase):
    def setUp(self):
        self.adapter = load_adapter()

    def test_artifact_absence_requires_every_exact_file_to_return_404(self):
        for replies, expected in [
            ([Response(200), Response(200)], "published"),
            ([http_error(404), http_error(404)], "absent"),
            ([Response(200), http_error(404)], "unknown"),
            ([http_error(404), http_error(503)], "unknown"),
            ([http_error(401)], "unknown"),
            ([http_error(403)], "unknown"),
            ([http_error(429)], "unknown"),
            ([http_error(302)], "unknown"),
            ([URLError("synthetic provider timeout")], "unknown"),
        ]:
            with self.subTest(expected=expected, replies=replies):
                opener = Mock(side_effect=replies)
                self.assertEqual(self.adapter.artifact_check(URLS, opener=opener), expected)
                self.assertEqual(opener.call_args_list[0].args[0].full_url, URLS[0])
                self.assertEqual(opener.call_args_list[0].kwargs["timeout"], 10)

    def test_artifact_rejects_url_credentials_and_redirect_following(self):
        opener = Mock()
        self.assertEqual(self.adapter.artifact_check(["https://user:secret@maven.example.invalid/file"], opener=opener), "unknown")
        self.assertEqual(self.adapter.artifact_check(["https://maven.example.invalid/file?token=secret"], opener=opener), "unknown")
        opener.assert_not_called()
        self.assertIsNone(self.adapter.NoRedirect().redirect_request(None, None, 302, "Found", {}, URLS[0]))

    def test_ci_requires_the_configured_workflow_tag_commit_and_latest_exact_run(self):
        for reply, expected in [
            (ci_response(ci_run()), "passed"),
            (ci_response(ci_run(head_sha="1" * 40), ci_run(head_branch="main"), ci_run(event="pull_request")), "pending"),
            (ci_response(ci_run(workflow_id=7)), "unknown"),
            (ci_response(ci_run(run_number=45, conclusion="failure"), ci_run()), "failed"),
            (ci_response(ci_run(run_number=45, status="in_progress", conclusion=None), ci_run()), "pending"),
            (ci_response(ci_run(), total=101), "unknown"),
            (ci_response(ci_run(), ci_run()), "unknown"),
            (ci_response(), "pending"),
            (Response(200, b'{"secret":"canary", "workflow_runs":null}'), "unknown"),
            (Response(200, b"x" * (self.adapter.MAX_CI_BODY + 1)), "unknown"),
            (http_error(404), "unknown"),
            (http_error(403), "unknown"),
            (TimeoutError("synthetic provider timeout"), "unknown"),
        ]:
            with self.subTest(expected=expected, reply=reply):
                opener = Mock(side_effect=[reply])
                self.assertEqual(self.adapter.ci_check("owner/repo", "8", SHA, "1.2.0", opener=opener), expected)
                self.assertEqual(opener.call_args.args[0].full_url,
                                 f"https://api.github.com/repos/owner/repo/actions/workflows/8/runs?head_sha={SHA}&event=push&per_page=100")

    def test_ci_cli_binds_local_tag_and_polls_only_pending_without_echoing_credentials(self):
        token = "synthetic-ci-secret"
        argv = ["ci-check", "--repository", "owner/repo", "--workflow", "8", "--tag", "1.2.0",
                "--token-env", "RELEASE_TEST_READ_TOKEN", "--attempts", "3"]
        opener = Mock(side_effect=[ci_response(), ci_response(ci_run())])
        stdout = io.StringIO()
        with (
            patch.dict(self.adapter.os.environ, {"RELEASE_TEST_READ_TOKEN": token}),
            patch.object(self.adapter, "run_git", return_value=SHA) as git,
            patch.object(self.adapter, "build_opener", return_value=Mock(open=opener)),
            patch.object(self.adapter.time, "sleep") as sleep,
            redirect_stdout(stdout),
        ):
            self.assertEqual(self.adapter.main(argv), 0)
        self.assertEqual(git.call_args.args[1], ["rev-parse", "--verify", "refs/tags/1.2.0^{commit}"])
        self.assertEqual(json.loads(stdout.getvalue()), {"state": "passed"})
        self.assertNotIn(token, stdout.getvalue())
        self.assertEqual(opener.call_count, 2)
        request = opener.call_args.args[0]
        self.assertNotIn("Authorization", request.headers)
        self.assertEqual(request.unredirected_hdrs["Authorization"], f"Bearer {token}")
        sleep.assert_called_once_with(5)


if __name__ == "__main__":
    unittest.main()
