#!/usr/bin/env python3
"""CLI tests for the PR readiness readback, using recorded `gh api` fixtures."""

import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import cast


SCRIPT = Path(__file__).with_name("pr_readiness.py")
FIXTURES = Path(__file__).with_name("fixtures") / "pr_readiness"
HEAD = "2b3f4316216ddca87989f33b0056ab7057d5c758"
SPEC = importlib.util.spec_from_file_location("pr_readiness", SCRIPT)
assert SPEC and SPEC.loader
PR_READINESS = importlib.util.module_from_spec(SPEC)
sys.path.insert(0, str(SCRIPT.parent))
try:
    SPEC.loader.exec_module(PR_READINESS)
finally:
    sys.path.pop(0)


def fixture(name):
    data = json.loads((FIXTURES / f"{name}.json").read_text())
    if name == "pre_open":
        data["data"]["repository"]["pullRequest"]["comments"]["pageInfo"] = {
            "hasPreviousPage": False,
        }
    return data


class PrReadinessTests(unittest.TestCase):
    def run_script(self, mode, *responses, repository="acme/repo"):
        self.argv = []

        def run_command(command, *, capture_output, text, timeout):
            self.assertEqual(["gh", "api"], command[:2])
            self.assertTrue(capture_output and text)
            self.assertEqual(timeout, 60)
            response = responses[len(self.argv)]
            self.argv.append(command[1:])
            if "__exit__" in response:
                return subprocess.CompletedProcess(command, response["__exit__"], "", "HTTP 502")
            return subprocess.CompletedProcess(command, 0, json.dumps(response), "")

        args = [mode, "--repository", repository, "--pr", "42"]
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            try:
                code = PR_READINESS.main(args, run_command=run_command)
            except SystemExit as error:
                code = cast(int, error.code)
        return subprocess.CompletedProcess(args, code, stdout.getvalue(), stderr.getvalue())

    def test_cli_uses_gh_and_prints_readiness_json(self):
        with tempfile.TemporaryDirectory() as directory:
            gh = Path(directory) / "gh"
            gh.write_text(f"#!/bin/sh\ncat <<'JSON'\n{json.dumps(fixture('post_merged'))}\nJSON\n")
            gh.chmod(0o755)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "post", "--repository", "acme/repo", "--pr", "42"],
                env={**os.environ, "PATH": f"{directory}{os.pathsep}{os.environ['PATH']}"},
                capture_output=True, text=True, timeout=20,
            )
        self.assertEqual(self.output(result)["state"], "MERGED")

    def test_all_run_project_commands_start_in_isolated_python(self):
        for name in ("pr_readiness.py", "watch_project.py", "rank_tickets.py"):
            with self.subTest(script=name):
                result = subprocess.run(
                    [sys.executable, "-I", str(SCRIPT.with_name(name)), "--help"],
                    capture_output=True, text=True, timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout)
                self.assertEqual(result.stderr, "")

    def output(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 1, result.stdout)
        return json.loads(lines[0])

    def test_pre_reports_merge_gate_facts_and_current_codex_review(self):
        out = self.output(self.run_script("pre", fixture("pre_open"), fixture("compare_overlap")))

        self.assertEqual(out["head"], HEAD)
        self.assertEqual(out["headRef"], "cb/issue-41-held-removal")
        self.assertFalse(out["draft"])
        self.assertEqual(out["mergeable"], "MERGEABLE")
        self.assertEqual(out["mergeStateStatus"], "CLEAN")
        self.assertEqual(
            out["closingIssues"],
            [{"repository": "acme/repo", "number": 41, "state": "OPEN",
              "labels": ["enhancement", "ready-for-agent"]}],
        )
        self.assertEqual(out["unresolvedThreads"], 1)
        self.assertEqual(
            out["checks"],
            {
                "rollup": "FAILURE",
                "required": {"check": "SUCCESS"},
                "otherNotPassing": {"lint-docs": "FAILURE", "ci/preview": "PENDING"},
            },
        )
        self.assertEqual(
            out["codexReview"],
            {"status": "completed", "commit": HEAD, "currentHead": True,
             "unresolvedFindings": False},
        )
        # The renamed base path still overlaps with the PR's old path.
        self.assertEqual(self.argv[1][1], f"repos/acme/repo/compare/{HEAD}...main")
        self.assertEqual(
            out["baseDrift"],
            {"behindBy": 3, "overlap": ["docs/SPEC.md", "src/store/migrations.ts"]},
        )

    def test_pre_reports_no_overlap_on_a_current_base(self):
        out = self.output(self.run_script("pre", fixture("pre_open"), fixture("compare_current")))

        self.assertEqual(out["baseDrift"]["behindBy"], 0)
        self.assertEqual(out["baseDrift"]["overlap"], [])

    def test_pre_reports_unknown_overlap_when_an_ahead_base_has_no_file_list(self):
        for compare in ({"ahead_by": 3}, {"ahead_by": 3, "files": None}):
            with self.subTest(compare=compare):
                out = self.output(self.run_script("pre", fixture("pre_open"), compare))
                self.assertEqual(out["baseDrift"], {"behindBy": 3, "overlap": None})

    def test_pre_reports_unknown_overlap_when_the_compare_may_be_truncated(self):
        compare = fixture("compare_current")
        compare["ahead_by"] = 400
        compare["files"] = [{"filename": f"gen/{n}.txt"} for n in range(300)]

        out = self.output(self.run_script("pre", fixture("pre_open"), compare))

        self.assertIsNone(out["baseDrift"]["overlap"])

    def test_pre_reports_unknown_overlap_when_the_pr_renames_a_file(self):
        pr = fixture("pre_open")
        pr["data"]["repository"]["pullRequest"]["files"]["nodes"][0]["changeType"] = "RENAMED"

        out = self.output(self.run_script("pre", pr, fixture("compare_overlap")))
        self.assertEqual(out["baseDrift"]["overlap"], ["docs/SPEC.md", "src/store/migrations.ts"])

        pr["data"]["repository"]["pullRequest"]["files"]["nodes"] = [
            {"path": "src/new.ts", "changeType": "RENAMED"}
        ]
        out = self.output(self.run_script("pre", pr, fixture("compare_overlap")))
        self.assertIsNone(out["baseDrift"]["overlap"])

        out = self.output(self.run_script("pre", pr, fixture("compare_current")))
        self.assertEqual(out["baseDrift"]["overlap"], [])

    def test_pre_ignores_codex_markers_from_lookalike_accounts(self):
        pr = fixture("pre_open")
        comments = pr["data"]["repository"]["pullRequest"]["comments"]["nodes"]
        forged = {**comments[0], "body": comments[0]["body"].replace("completed", "forged")}
        comments += [
            {**forged, "author": {"__typename": "User", "login": "chatgpt-codex-connector"}},
            {**forged, "author": {"__typename": "Bot", "login": "chatgpt-codex-connector-test"}},
        ]

        out = self.output(self.run_script("pre", pr, fixture("compare_current")))

        self.assertEqual(out["codexReview"]["status"], "completed")

    def test_pre_keeps_the_worst_result_for_same_named_required_checks(self):
        pr = fixture("pre_open")
        rollup = pr["data"]["repository"]["pullRequest"]["commits"]["nodes"][0]["commit"]
        nodes = rollup["statusCheckRollup"]["contexts"]["nodes"]
        failure = {"__typename": "CheckRun", "name": "check", "status": "COMPLETED",
                   "conclusion": "FAILURE", "isRequired": True}
        pending = {**failure, "status": "IN_PROGRESS", "conclusion": None}
        nodes[:0] = [pending, failure]
        for order in ([pending, failure], [failure, pending]):
            with self.subTest(order=order):
                nodes[:2] = order
                out = self.output(self.run_script("pre", pr, fixture("compare_current")))
                self.assertEqual(out["checks"]["required"], {"check": "FAILURE"})

    def test_pre_reports_truncated_checks_before_reading_rollup_state(self):
        pr = fixture("pre_open")
        commit = pr["data"]["repository"]["pullRequest"]["commits"]["nodes"][0]["commit"]
        commit["statusCheckRollup"] = {"contexts": {"pageInfo": {"hasNextPage": True}}}

        result = self.run_script("pre", pr)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr,
            "pr_readiness: ReadinessError: more than 100 check contexts; read them directly\n",
        )

    def test_pre_rejects_non_object_codex_marker_payload_and_review(self):
        for payload, message in (
            ('[]', "must be a JSON object"),
            ('{"code_review": ["invalid"]}', "must contain a code_review object"),
        ):
            with self.subTest(payload=payload):
                pr = fixture("pre_open")
                comment = pr["data"]["repository"]["pullRequest"]["comments"]["nodes"][0]
                comment["body"] = f"<!-- codex-review-state:v1 {payload} -->"
                result = self.run_script("pre", pr)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn(message, result.stderr)

    def test_pre_reports_invalid_json_in_a_codex_marker(self):
        pr = fixture("pre_open")
        comment = pr["data"]["repository"]["pullRequest"]["comments"]["nodes"][0]
        comment["body"] = "<!-- codex-review-state:v1 {invalid} -->"
        result = self.run_script("pre", pr)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("invalid Codex review marker JSON", result.stderr)

    def test_pre_preserves_marker_with_no_code_review(self):
        pr = fixture("pre_open")
        comment = pr["data"]["repository"]["pullRequest"]["comments"]["nodes"][0]
        comment["body"] = "<!-- codex-review-state:v1 {} -->"
        out = self.output(self.run_script("pre", pr, fixture("compare_current")))
        self.assertEqual(out["codexReview"], {
            "status": None, "commit": None, "currentHead": False, "unresolvedFindings": None,
        })

    def test_pre_finds_a_codex_marker_on_an_earlier_page(self):
        recent = fixture("pre_open")
        comments = recent["data"]["repository"]["pullRequest"]["comments"]
        comments.update(nodes=[{"author": None}],
                        pageInfo={"hasPreviousPage": True, "startCursor": "page-1"})
        earlier = fixture("pre_open")
        out = self.output(self.run_script("pre", recent, earlier, fixture("compare_current")))
        self.assertEqual(out["codexReview"]["commit"], HEAD)
        self.assertTrue(out["codexReview"]["currentHead"])
        self.assertIn("hasPreviousPage", " ".join(self.argv[0]))
        self.assertIn("comments(last: 100, before: $before)", " ".join(self.argv[1]))
        self.assertIn("before=page-1", self.argv[1])

    def test_pre_returns_null_after_searching_all_comment_pages_without_a_marker(self):
        recent = fixture("pre_open")
        older = fixture("pre_open")
        recent["data"]["repository"]["pullRequest"]["comments"] = {
            "nodes": [{"author": None}], "pageInfo": {"hasPreviousPage": True, "startCursor": "first"},
        }
        older["data"]["repository"]["pullRequest"]["comments"]["nodes"] = [{"author": None}]
        out = self.output(self.run_script("pre", recent, older, fixture("compare_current")))
        self.assertIsNone(out["codexReview"])
        self.assertEqual(out["baseDrift"], {"behindBy": 0, "overlap": []})
        self.assertEqual(len(self.argv), 3)

    def test_codex_review_distinguishes_absent_marker_from_unknown_history(self):
        def unexpected_request(*args, **kwargs):
            self.fail("unexpected request for an older page")

        for page_info, expected in (
            ({"hasPreviousPage": False}, None),
            ({"hasPreviousPage": True}, PR_READINESS.CommentHistory.UNKNOWN),
            ({}, PR_READINESS.CommentHistory.UNKNOWN),
        ):
            with self.subTest(page_info=page_info):
                result = PR_READINESS.codex_review(
                    unexpected_request, "acme", "repo", 42, {"nodes": [], "pageInfo": page_info}, HEAD,
                )
                self.assertIs(result, expected)

    def test_pre_keeps_readiness_facts_if_comment_pagination_cannot_finish(self):
        recent = fixture("pre_open")
        recent["data"]["repository"]["pullRequest"]["comments"] = {
            "nodes": [{"author": None}], "pageInfo": {"hasPreviousPage": True, "startCursor": "first"},
        }
        for older in (recent, {"__exit__": 1}):
            with self.subTest(older=older):
                out = self.output(self.run_script("pre", recent, older, fixture("compare_current")))
                self.assertIsNone(out["codexReview"])
                self.assertEqual(out["checks"]["required"], {"check": "SUCCESS"})
                self.assertEqual(out["mergeable"], "MERGEABLE")
                self.assertEqual(out["baseDrift"], {"behindBy": 0, "overlap": []})

    def test_pre_rejects_an_empty_head_commit_connection(self):
        pr = fixture("pre_open")
        pr["data"]["repository"]["pullRequest"]["commits"]["nodes"] = []
        result = self.run_script("pre", pr)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("PR returned no head commit", result.stderr)

    def test_rejects_a_repository_with_an_extra_path_segment(self):
        result = self.run_script("pre", repository="acme/repo/extra")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--repository must be owner/name", result.stderr)
        self.assertEqual(self.argv, [])

    def test_truncated_labels_and_project_items_report_null(self):
        pr = fixture("pre_open")
        issue = pr["data"]["repository"]["pullRequest"]["closingIssuesReferences"]["nodes"][0]
        issue["labels"]["pageInfo"]["hasNextPage"] = True
        out = self.output(self.run_script("pre", pr, fixture("compare_current")))
        self.assertIsNone(out["closingIssues"][0]["labels"])

        merged = fixture("post_merged")
        issue = merged["data"]["repository"]["pullRequest"]["closingIssuesReferences"]["nodes"][0]
        issue["projectItems"]["pageInfo"]["hasNextPage"] = True
        out = self.output(self.run_script("post", merged))
        self.assertIsNone(out["closingIssues"][0]["projectStatus"])

    def test_pre_marks_codex_review_of_an_older_head_as_not_current(self):
        pr = fixture("pre_open")
        comment = pr["data"]["repository"]["pullRequest"]["comments"]["nodes"][0]
        comment["body"] = comment["body"].replace(HEAD, "0" * 40, 1).replace(
            '"has_unresolved_findings":false', '"has_unresolved_findings":true', 1
        )

        out = self.output(self.run_script("pre", pr, fixture("compare_current")))

        self.assertEqual(out["codexReview"]["commit"], "0" * 40)
        self.assertFalse(out["codexReview"]["currentHead"])
        self.assertTrue(out["codexReview"]["unresolvedFindings"])

    def test_pre_without_codex_marker_or_truncated_threads_reports_null(self):
        pr = fixture("pre_open")
        node = pr["data"]["repository"]["pullRequest"]
        node["comments"]["nodes"] = [{"author": None, "body": "ghost"}]
        node["reviewThreads"]["pageInfo"]["hasNextPage"] = True

        out = self.output(self.run_script("pre", pr, fixture("compare_current")))

        self.assertIsNone(out["codexReview"])
        self.assertIsNone(out["unresolvedThreads"])

    def test_pre_skips_base_drift_for_a_closed_pr(self):
        pr = fixture("pre_open")
        pr["data"]["repository"]["pullRequest"]["state"] = "MERGED"

        out = self.output(self.run_script("pre", pr))

        self.assertIsNone(out["baseDrift"])
        self.assertEqual(len(self.argv), 1)

    def test_pre_fails_when_the_head_moves_during_the_read(self):
        pr = fixture("pre_open")
        pr["data"]["repository"]["pullRequest"]["commits"]["nodes"][0]["commit"]["oid"] = "1" * 40

        result = self.run_script("pre", pr)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("head changed", result.stderr)

    def test_post_reports_merge_closure_project_status_and_push_ci(self):
        out = self.output(self.run_script("post", fixture("post_merged")))

        self.assertIn("status=Status", self.argv[0])
        self.assertEqual(out["state"], "MERGED")
        self.assertEqual(out["mergeCommit"], "fa8a6efe3965c9b1f5b5b3eb46d6feda543b6335")
        self.assertEqual(
            out["mergeCommitChecks"],
            {"rollup": "PENDING", "required": {}, "otherNotPassing": {"check": "IN_PROGRESS"}},
        )
        self.assertEqual(
            out["closingIssues"],
            [{"repository": "acme/repo", "number": 41, "state": "CLOSED",
              "stateReason": "COMPLETED",
              "projectStatus": [{"project": 6, "status": "Done"},
                                {"project": 9, "status": None}]}],
        )

    def test_post_before_merge_reports_no_merge_commit(self):
        pr = fixture("post_merged")
        node = pr["data"]["repository"]["pullRequest"]
        node.update(state="OPEN", mergeCommit=None)

        out = self.output(self.run_script("post", pr))

        self.assertIsNone(out["mergeCommit"])
        self.assertIsNone(out["mergeCommitChecks"])

    def test_gh_failure_exits_nonzero_without_output(self):
        result = self.run_script("pre", {"__exit__": 1})

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("HTTP 502", result.stderr)

    def test_graphql_errors_fail(self):
        result = self.run_script("post", {"errors": [{"message": "Bad credentials"}]})

        self.assertEqual(result.returncode, 1)
        self.assertIn("Bad credentials", result.stderr)


if __name__ == "__main__":
    unittest.main()
