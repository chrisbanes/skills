#!/usr/bin/env python3
"""CLI behavior tests for the normalized tracker item ranker."""

import importlib.util
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).with_name("rank_tickets.py")
SPEC = importlib.util.spec_from_file_location("rank_tickets", SCRIPT)
assert SPEC and SPEC.loader
RANK_TICKETS = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RANK_TICKETS
SPEC.loader.exec_module(RANK_TICKETS)
DEFAULT_PRIORITY_ARGUMENTS = (
    "--priority",
    "Critical",
    "--priority",
    "High",
    "--priority",
    "Medium",
    "--priority",
    "Low",
)
DEFAULT_PROJECT_ARGUMENTS = (
    "--repository",
    "acme/repo",
    "--configuration-digest",
    "sha256:config",
    "--base-branch",
    "main",
)
DEFAULT_STATUS_ARGUMENTS = (
    "--claim-marker",
    '{"status":"In progress","requiresAssignment":true}',
    "--in-progress-status",
    "In progress",
    "--needs-triage-label",
    "needs-triage",
    "--epic-label",
    "epic",
    "--human-work-label",
    "ready-for-human",
)
DEFAULT_WAYFINDER_ARGUMENTS = (
    "--wayfinder-map-label",
    "wayfinder:map",
    "--wayfinder-research-label",
    "wayfinder:research",
    "--wayfinder-prototype-label",
    "wayfinder:prototype",
    "--wayfinder-grilling-label",
    "wayfinder:grilling",
    "--wayfinder-task-label",
    "wayfinder:task",
)


def implementation_plan(number: int, **overrides: object) -> dict:
    result = {
        "commentId": f"IC_plan_{number}",
        "permalink": (
            f"https://github.com/acme/repo/issues/{number}#issuecomment-plan"
        ),
        "author": "chris",
        "digest": f"sha256:plan-{number}",
        "createdAt": "2026-07-28T09:00:00Z",
        "publishedAt": "2026-07-28T09:00:00Z",
        "updatedAt": "2026-07-28T09:00:00Z",
        "plannedBranch": "main",
        "plannedSha": f"base-{number}",
        "markerVersion": 2,
        "revision": 1,
        "supersedes": None,
        "replanRequest": None,
        "isMinimized": False,
    }
    result.update(overrides)
    return result


def run_ranker(
    items: list[dict],
    *arguments: str,
    mode: str = "drain",
) -> tuple[int, dict]:
    argv = [
        "--mode",
        mode,
        "--current-user",
        "chris",
        *DEFAULT_PROJECT_ARGUMENTS,
        *DEFAULT_PRIORITY_ARGUMENTS,
        *DEFAULT_STATUS_ARGUMENTS,
        *arguments,
    ]
    stdout = io.StringIO()
    with patch("sys.stdin", io.StringIO(json.dumps(items))), redirect_stdout(stdout):
        code = RANK_TICKETS.main(argv)
    return code, json.loads(stdout.getvalue())


def ticket(number: int, **overrides: object) -> dict:
    result = {
        "number": number,
        "title": f"Issue {number}",
        "itemRef": f"https://github.com/acme/repo/issues/{number}",
        "state": "OPEN",
        "itemId": f"PVTI_{number}",
        "parked": False,
        "projectStatus": "Todo",
        "projectPriority": "High",
        "projectPosition": number,
        "labels": ["ready-for-agent"],
        "assignees": [],
        "blockerRefs": [],
        "openDescendants": [],
        "openPullRequests": [],
        "implementationPlans": [implementation_plan(number)],
    }
    if "implementationPlan" in overrides:
        result.pop("implementationPlans")
    result.update(overrides)
    return result


def todo_role_ticket(number: int, **overrides: object) -> dict:
    result = ticket(
        number,
        projectStatus="Todo",
        labels=["needs-triage"],
        implementationPlan=None,
    )
    result.update(overrides)
    return result


def wayfinder_ticket(
    number: int,
    *,
    ticket_type: str = "research",
    **overrides: object,
) -> dict:
    result = ticket(
        number,
        projectStatus="Todo",
        labels=[f"wayfinder:{ticket_type}", "ready-for-agent"],
        implementationPlan=None,
        parentIssue={
            "number": 1,
            "state": "OPEN",
            "projectStatus": "Todo",
            "labels": ["wayfinder:map"],
        },
    )
    result.update(overrides)
    return result


def wayfinder_reconciliation(number: int, **overrides: object) -> dict:
    result = {
        "commentId": f"IC_wayfinder_reconciliation_{number}",
        "permalink": (
            f"https://github.com/acme/repo/issues/{number}#issuecomment-reconcile"
        ),
        "author": "chris",
        "createdAt": "2026-07-28T09:00:00Z",
        "markerVersion": 1,
        "disposition": "resolved",
        "mapNumber": 1,
        "itemId": f"PVTI_{number}",
        "outcomePermalink": (
            f"https://github.com/acme/repo/issues/{number}#issuecomment-resolution"
        ),
        "configurationDigest": "sha256:config",
        "planDigest": f"sha256:wayfinder-{number}",
    }
    result.update(overrides)
    return result


def configuration_renewal(number: int, **overrides: object) -> dict:
    result: dict[str, object] = {
        "commentId": f"IC_renewal_{number}",
        "permalink": f"https://github.com/acme/repo/issues/{number}#issuecomment-renewal",
        "author": "chris",
        "markerCommentId": f"IC_wayfinder_reconciliation_{number}",
        "markerPermalink": (
            f"https://github.com/acme/repo/issues/{number}#issuecomment-reconcile"
        ),
        "markerPayloadDigest": f"sha256:marker-{number}",
        "originalConfigurationDigest": "sha256:old-config",
        "configurationDigest": "sha256:config",
    }
    result.update(overrides)
    return result


def pull_request(number: int, **overrides: object) -> dict:
    result = {
        "number": number,
        "url": f"https://github.com/acme/repo/pull/{number}",
        "author": "chris",
        "closesIssue": True,
        "headRepository": "acme/repo",
        "headRefName": f"cb/issue-{number}",
        "headSha": f"head-{number}",
        "baseRepository": "acme/repo",
        "baseRefName": "main",
        "isDraft": False,
    }
    result.update(overrides)
    return result


def replan_request(
    number: int,
    *,
    disposition: str = "autonomous-replan",
    **overrides: object,
) -> dict:
    result = {
        "commentId": f"IC_replan_{number}",
        "permalink": (
            f"https://github.com/acme/repo/issues/{number}#issuecomment-replan"
        ),
        "author": "chris",
        "createdAt": "2026-07-28T11:00:00Z",
        "disposition": disposition,
        "previousPlanPermalink": (
            f"https://github.com/acme/repo/issues/{number}#issuecomment-plan"
        ),
        "previousPlanDigest": f"sha256:plan-{number}",
        "baseSha": f"base-{number}",
        "implementationHeadSha": None,
        "pullRequestUrl": None,
    }
    result.update(overrides)
    return result


def first_entry(output: dict) -> dict:
    entries = output["claims"] or output["candidates"]
    return entries[0]


class NeutralContractTest(unittest.TestCase):
    def test_removed_agent_label_stops_owned_work_and_releases_capacity(self):
        for marker, fields in (
            ({"status": "In progress", "requiresAssignment": True},
             {"projectStatus": "In progress", "assignees": ["chris"]}),
            ({"label": "agent:active", "requiresAssignment": True},
             {"projectStatus": "Todo", "assignees": ["chris"], "labels": ["agent:active"]}),
            ({"status": "In progress", "requiresAssignment": False},
             {"projectStatus": "In progress"}),
            ({"status": "In progress", "requiresAssignment": True},
             {"projectStatus": "Todo", "assignees": ["chris"]}),
        ):
            with self.subTest(marker=marker, fields=fields):
                stopped = ticket(501, labels=[], openPullRequests=[pull_request(501)],
                                 **{k: v for k, v in fields.items() if k != "labels"})
                stopped["labels"] = fields.get("labels", [])
                stopped["implementationPlans"] = "unhydrated preserved artifact"
                for _ in range(2):  # A later run has the same absence of human authority.
                    code, output = run_ranker([stopped, ticket(502)],
                                               "--claim-marker", json.dumps(marker))
                    self.assertEqual(0, code)
                    self.assertEqual([], output["claims"])
                    self.assertEqual([], output["blockedClaims"])
                    self.assertEqual([], output["blockedPlanningClaims"])
                    self.assertEqual([502], [x["ticket"]["number"] for x in output["candidates"]])
                    self.assertEqual(stopped, output["stoppedItems"][0]["ticket"])
                    self.assertEqual("stop-preserve", output["stoppedItems"][0]["action"])

    def test_status_only_claim_can_recover_its_verified_partial_pr(self):
        item = ticket(1, projectStatus="Working", openPullRequests=[
            pull_request(100, closesIssue=False, linksIssue=True, verifiedPartial=True),
        ])
        code, output = run_ranker([item], "--claim-marker",
                                  '{"status":"Working","requiresAssignment":false}')
        self.assertEqual(0, code)
        self.assertEqual("resume-pr", output["claims"][0]["action"])

    def test_conflicting_todo_role_cannot_bypass_an_active_label_claim(self):
        item = todo_role_ticket(1, labels=["ready-for-agent", "needs-triage", "agent:active"], assignees=["chris"])
        code, output = run_ranker([item], "--claim-marker",
                                  '{"label":"agent:active","requiresAssignment":true}')
        self.assertEqual(0, code)
        self.assertEqual([], output["triageCandidates"])
        self.assertEqual([1], [item["number"] for item in output["blockedClaims"]])
        self.assertEqual([], output["blockedPlanningClaims"])

    def test_label_claim_in_todo_resumes_its_pr_without_a_replan_report(self):
        item = ticket(1, projectStatus="Todo", labels=["ready-for-agent", "agent:active"],
                      assignees=["chris"], openPullRequests=[pull_request(100)])
        code, output = run_ranker([item], "--claim-marker",
                                  '{"label":"agent:active","requiresAssignment":true}')
        self.assertEqual(0, code)
        self.assertEqual("resume-pr", output["claims"][0]["action"])

    def test_gitlab_claim_resumes_only_verified_github_runner_pr(self):
        runner = "gitlab.com:7"
        source = "https://gitlab.com/team/mobile/-/issues/42"
        item = ticket(
            42, itemRef=source, itemId="gitlab.com:560",
            projectStatus="In progress", labels=["ready-for-agent", "agent:in-progress"],
            assignees=[runner],
            implementationPlans=[implementation_plan(42, author=runner, permalink=source + "#note_101")],
        )
        for author, owned in ((runner, True), ("github:github.com:7", False)):
            with self.subTest(author=author):
                item["openPullRequests"] = [
                    pull_request(100, author=author, closesIssue=False, linksIssue=True),
                ]
                code, output = run_ranker(
                    [item], "--current-user", runner, "--issue-closure", "close-after-merge",
                    "--claim-marker", '{"label":"agent:in-progress","requiresAssignment":true}',
                )
                self.assertEqual(0, code)
                if owned:
                    self.assertEqual(["resume-pr"], [claim["action"] for claim in output["claims"]])
                    self.assertEqual([], output["blockedClaims"])
                else:
                    self.assertEqual([], output["claims"])
                    self.assertEqual([42], [claim["number"] for claim in output["blockedClaims"]])

    def test_invalid_binding_markers_fail_closed(self):
        for marker in ("null", "[]", "{", "{}", '{"status":"Working"}',
                       '{"status":"","requiresAssignment":true}',
                       '{"label":"agent:active","requiresAssignment":"yes"}',
                       '{"status":"Working","label":"active","requiresAssignment":true}',
                       '{"status":"Working","requiresAssignment":true,"extra":1}'):
            with self.subTest(marker=marker):
                code, output = run_ranker([ticket(1)], "--claim-marker", marker)
                self.assertEqual(2, code)
                self.assertIn("claim marker", str(output))

    def test_binding_rejects_empty_cli_values(self):
        for option in (
            "--current-user", "--repository", "--configuration-digest", "--base-branch",
            "--planning-status", "--in-progress-status", "--done-status", "--priority",
            "--human-work-label", "--wayfinder-map-label",
        ):
            for value in ("", " "):
                with self.subTest(option=option, value=value):
                    code, output = run_ranker([], *DEFAULT_WAYFINDER_ARGUMENTS, option, value)
                    self.assertEqual(2, code)
                    self.assertIn("non-empty", str(output))

    def test_claim_marker_cannot_double_as_a_non_claim_status_or_role(self):
        for field, value in (
            ("status", "Todo"), ("status", "Done"), ("label", "ready-for-agent"),
            ("label", "ready-for-human"), ("label", "needs-triage"), ("label", "epic"),
            ("label", "wayfinder:map"), ("label", "wayfinder:research"),
        ):
            with self.subTest(field=field, value=value):
                marker = json.dumps({field: value, "requiresAssignment": False})
                code, output = run_ranker([], *DEFAULT_WAYFINDER_ARGUMENTS, "--claim-marker", marker)
                self.assertEqual(2, code)
                self.assertIn(f"claim marker {field} cannot match", str(output))

    def test_ticket_number_must_be_positive(self):
        code, output = run_ranker([ticket(0), ticket(-1)])
        self.assertEqual(0, code)
        self.assertEqual([], output["candidates"])
        self.assertEqual([0, -1], [item["number"] for item in output["excluded"]])
        for item in output["excluded"]:
            self.assertIn("number must be a positive integer", item["reasons"][0])

    def test_stopped_claim_requires_ticket_shape(self):
        item = ticket(1, projectStatus="In progress", assignees=["chris"], labels=[])
        del item["itemId"]
        code, output = run_ranker([item])
        self.assertEqual(0, code)
        self.assertEqual([], output["stoppedItems"])
        self.assertEqual([{"number": 1, "reasons": ["ticket 1: missing itemId"]}],
                         output["blockedClaims"])

    def test_runner_assigned_todo_with_conflicting_action_labels_blocks_planning(self):
        item = ticket(1, assignees=["chris"], labels=["ready-for-agent", "ready-for-human"])
        code, output = run_ranker([item])
        self.assertEqual(0, code)
        self.assertEqual([], output["excluded"])
        self.assertEqual([1], [claim["number"] for claim in output["blockedPlanningClaims"]])
        self.assertIn("conflicting Todo action labels", output["blockedPlanningClaims"][0]["reasons"])

    def test_parked_must_be_an_explicit_boolean(self):
        for value in (None, "false", 0, []):
            with self.subTest(value=value):
                code, output = run_ranker([ticket(1, parked=value)])
                self.assertEqual(0, code)
                self.assertEqual([], output["candidates"])
                self.assertIn("parked must be a boolean", str(output["excluded"]))
        item = ticket(1)
        item.pop("parked")
        code, output = run_ranker([item])
        self.assertEqual(0, code)
        self.assertEqual([], output["candidates"])
        self.assertIn("missing parked", str(output["excluded"]))

    def test_claim_label_needs_runner_assignment_and_never_uses_column_as_fallback(self):
        marker = '{"label":"agent:active","requiresAssignment":true}'
        for assignees in ([], ["other"], ["chris", "other"]):
            with self.subTest(assignees=assignees):
                item = ticket(1, labels=["ready-for-agent", "agent:active"], assignees=assignees)
                code, output = run_ranker([item], "--claim-marker", marker)
                self.assertEqual(0, code)
                self.assertEqual([], output["claims"])
                self.assertEqual([], output["candidates"])
        code, output = run_ranker([ticket(1, projectStatus="In progress", assignees=["chris"])],
                                  "--claim-marker", marker)
        self.assertEqual(0, code)
        self.assertEqual([], output["claims"])
        self.assertEqual([1], [item["number"] for item in output["blockedClaims"]])

    def test_blocked_status_only_claims_still_occupy_capacity(self):
        marker = '{"status":"Working","requiresAssignment":false}'
        for overrides in ({"blockerRefs": ["TRACK-9"]}, {"parked": True},
                          {"projectPosition": "unknown"}):
            with self.subTest(overrides=overrides):
                item = ticket(1, projectStatus="Working", **overrides)
                code, output = run_ranker([item, ticket(2)], "--claim-marker", marker)
                self.assertEqual(0, code)
                self.assertEqual([], output["claims"])
                self.assertEqual([1], [item["number"] for item in output["blockedClaims"]])
                second = ticket(3, projectStatus="Working")
                code, output = run_ranker([item, second], "--claim-marker", marker)
                self.assertEqual(2, code)
                self.assertEqual("over-capacity-claims", output["reason"])

    def test_label_claim_in_todo_still_requires_a_verified_plan(self):
        item = ticket(2, projectStatus="Todo", labels=["ready-for-agent", "agent:active"],
                      assignees=["chris"], implementationPlan=None)
        code, output = run_ranker([item], "--claim-marker",
                                  '{"label":"agent:active","requiresAssignment":true}')
        self.assertEqual(0, code)
        self.assertEqual([], output["claims"])
        self.assertEqual([2], [item["number"] for item in output["blockedClaims"]])

    def test_binding_claim_shapes_resume_before_ready_work(self):
        for marker, overrides in (
            ({"status": "Working", "requiresAssignment": True}, {"projectStatus": "Working", "assignees": ["chris"]}),
            ({"label": "agent:active", "requiresAssignment": True}, {"projectStatus": "Todo", "labels": ["ready-for-agent", "agent:active"], "assignees": ["chris"]}),
            ({"status": "Working", "requiresAssignment": False}, {"projectStatus": "Working"}),
        ):
            with self.subTest(marker=marker):
                code, output = run_ranker([ticket(1), ticket(2, **overrides)], "--claim-marker", json.dumps(marker))
                self.assertEqual(0, code)
                self.assertEqual([2], [claim["ticket"]["number"] for claim in output["claims"]])
                self.assertEqual("resume-implementation", output["claims"][0]["action"])
                self.assertEqual([1], [item["ticket"]["number"] for item in output["candidates"]])

    def test_parked_items_never_enter_any_candidate_lane(self):
        items = [ticket(1, parked=True), ticket(2, projectStatus="Todo", parked=True),
                 todo_role_ticket(3, parked=True),
                 todo_role_ticket(4, labels=["epic"], parked=True),
                 todo_role_ticket(5, labels=["ready-for-human"], parked=True),
                 wayfinder_ticket(6, parked=True)]
        code, output = run_ranker(items, *DEFAULT_WAYFINDER_ARGUMENTS)
        self.assertEqual(0, code)
        for field in ("claims", "candidates", "triageCandidates", "readyEpics", "humanActions"):
            self.assertEqual([], output[field], field)
        self.assertCountEqual([1, 2, 3, 4, 5, 6], [item["number"] for item in output["excluded"]])

    def test_neutral_identity_and_references_are_preserved(self):
        item = ticket(1)
        item["itemId"] = "tracker-id-1"
        item["itemRef"] = "TRACK-1"
        code, output = run_ranker([item])
        self.assertEqual(0, code)
        self.assertEqual("TRACK-1", output["candidates"][0]["ticket"]["itemRef"])
        self.assertEqual("tracker-id-1", output["candidates"][0]["ticket"]["itemId"])
        blocked = {**item, "blockerRefs": ["TRACK-2"]}
        code, output = run_ranker([blocked])
        self.assertEqual(0, code)
        self.assertEqual([], output["candidates"])
        self.assertIn("TRACK-2", str(output["excluded"]))


class DefaultBindingTest(unittest.TestCase):
    def test_default_board_without_priority_field_ranks_by_position(self):
        result = subprocess.run([
            sys.executable, str(SCRIPT), "--mode", "next", "--current-user", "chris",
            *DEFAULT_PROJECT_ARGUMENTS, *DEFAULT_STATUS_ARGUMENTS,
        ], input=json.dumps([
            ticket(905, projectStatus="Todo", projectPriority=None, projectPosition=2, implementationPlan=None),
            ticket(904, projectStatus="Todo", projectPriority=None, projectPosition=1, implementationPlan=None),
        ]), capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([904, 905], [x["ticket"]["number"] for x in json.loads(result.stdout)["candidates"]])

    def test_agent_role_override_routes_planning_and_stops_only_when_removed(self):
        code, result = run_ranker([
            ticket(901, projectStatus="Todo", labels=["agent:ready"], implementationPlan=None),
            ticket(902, labels=["agent:ready"], assignees=["chris"]),
            ticket(903, labels=["ready-for-agent"], assignees=["chris"]),
        ], "--agent-work-label", "agent:ready")
        self.assertEqual(0, code, result)
        self.assertEqual([901], [x["ticket"]["number"] for x in result["candidates"]])
        self.assertEqual([902], [x["ticket"]["number"] for x in result["claims"]])
        self.assertEqual([903], [x["ticket"]["number"] for x in result["stoppedItems"]])

    def test_agent_override_still_rejects_conflicting_or_empty_roles(self):
        for label in ("", "ready-for-human", "epic", "needs-triage"):
            with self.subTest(label=label):
                code, result = run_ranker([], "--agent-work-label", label)
                self.assertEqual(2, code)
                self.assertEqual("invalid-input", result["reason"])
        code, result = run_ranker([
            ticket(906, labels=["agent:ready", "epic"]),
            todo_role_ticket(907, labels=["agent:ready", "needs-triage"]),
            wayfinder_ticket(908, labels=["agent:ready", "wayfinder:research"]),
        ], "--agent-work-label", "agent:ready", *DEFAULT_WAYFINDER_ARGUMENTS)
        self.assertEqual(0, code, result)
        self.assertEqual([908], [x["ticket"]["number"] for x in result["candidates"]])
        self.assertEqual({906, 907}, {x["number"] for x in result["excluded"]})


class RankTicketsTest(unittest.TestCase):
    def test_ready_status_is_no_longer_a_cli_input(self) -> None:
        result = subprocess.run([
            sys.executable, str(SCRIPT), "--mode", "drain", "--current-user", "chris",
            *DEFAULT_PROJECT_ARGUMENTS, *DEFAULT_PRIORITY_ARGUMENTS,
            *DEFAULT_STATUS_ARGUMENTS, "--ready-status", "Ready",
        ], input="[]", capture_output=True, text=True, check=False)
        self.assertEqual(2, result.returncode)
        self.assertIn("unrecognized arguments: --ready-status Ready", result.stderr)

    def test_todo_derives_implementation_readiness_from_active_plan(self) -> None:
        returncode, output = run_ranker([
            ticket(418, projectStatus="Todo"),
            ticket(419, projectStatus="Todo", implementationPlan=None),
        ])
        self.assertEqual(0, returncode)
        self.assertEqual([(418, "claim"), (419, "plan")], [
            (entry["ticket"]["number"], entry["action"])
            for entry in output["candidates"]
        ])

    def test_duplicate_identities_reject_contradictory_columns_in_any_order(self) -> None:
        for status in ("Backlog", "Todo"):
            first = ticket(417, projectStatus=status)
            if status == "Backlog":
                first["implementationPlans"] = "malformed"
                first["openPullRequests"] = "malformed"
            second = ticket(417, projectStatus="Todo")
            for items in ([first, second], [second, first]):
                with self.subTest(status=status, order=[item["projectStatus"] for item in items]):
                    returncode, output = run_ranker(items)
                    self.assertEqual(2, returncode)
                    self.assertEqual("invalid-input", output["reason"])
                    self.assertEqual("duplicate ticket number 417", output["error"])
                    self.assertNotIn("candidates", output)

    def test_wayfinder_parent_requires_current_authorized_column(self) -> None:
        for status in ("Backlog", "Preapproval", None):
            with self.subTest(status=status):
                contender = wayfinder_ticket(413)
                if status is None:
                    contender["parentIssue"].pop("projectStatus")
                else:
                    contender["parentIssue"]["projectStatus"] = status
                returncode, output = run_ranker([contender], *DEFAULT_WAYFINDER_ARGUMENTS)
                self.assertEqual(0, returncode)
                self.assertEqual([], output["candidates"])
                self.assertIn(
                    "Wayfinder map parent is not in an authorized Project status",
                    output["excluded"][0]["reasons"],
                )

    def test_wayfinder_reconciliation_cannot_bypass_parent_column(self) -> None:
        for status in ("Backlog", "Preapproval", None):
            with self.subTest(status=status):
                contender = wayfinder_ticket(
                    414, projectStatus="Done", state="CLOSED", assignees=["chris"],
                    wayfinderReconciliation=wayfinder_reconciliation(414),
                )
                contender["parentIssue"]["state"] = "CLOSED"
                if status is None:
                    contender["parentIssue"].pop("projectStatus")
                else:
                    contender["parentIssue"]["projectStatus"] = status
                returncode, output = run_ranker([contender], *DEFAULT_WAYFINDER_ARGUMENTS)
                self.assertEqual(0, returncode)
                self.assertEqual([], output["claims"])
                self.assertIn(
                    "Wayfinder map parent is not in an authorized Project status",
                    output["blockedPlanningClaims"][0]["reasons"],
                )

    def test_wayfinder_parent_accepts_configured_authorized_columns(self) -> None:
        for status in ("Todo", "In progress", "Done"):
            with self.subTest(status=status):
                contender = wayfinder_ticket(415)
                contender["parentIssue"]["projectStatus"] = status
                returncode, output = run_ranker([contender], *DEFAULT_WAYFINDER_ARGUMENTS)
                self.assertEqual(0, returncode)
                self.assertEqual("wayfind", first_entry(output)["action"])
        contender = wayfinder_ticket(
            416, projectStatus="Completed", assignees=["chris"], state="CLOSED",
            wayfinderReconciliation=wayfinder_reconciliation(416),
        )
        contender["parentIssue"].update(state="CLOSED", projectStatus="Completed")
        returncode, output = run_ranker(
            [contender], *DEFAULT_WAYFINDER_ARGUMENTS, "--done-status", "Completed",
        )
        self.assertEqual(0, returncode)
        self.assertEqual("resume-wayfinder-reconciliation", first_entry(output)["action"])

    def test_current_column_ignores_all_legacy_transition_evidence(self) -> None:
        variants = (
            None, "malformed", {},
            {"actor": "outsider", "status": "Backlog", "wasAutomated": True,
             "createdAt": "1900-01-01T00:00:00Z"},
            {"id": "legacy", "actor": "automation", "status": "unknown",
             "wasAutomated": True, "createdAt": "2999-01-01T00:00:00Z"},
        )
        for status, assignment, action in (
            ("Todo", [], "claim"),
            ("Todo", ["chris"], "resume-planning-handoff"),
            ("In progress", ["chris"], "resume-implementation"),
        ):
            for variant in (*variants, "missing"):
                with self.subTest(status=status, assignment=assignment, transition=variant):
                    authorized = ticket(401, projectStatus=status, assignees=assignment)
                    for field in ("planningTransition", "readyTransition", "backlogTransition"):
                        if variant == "missing":
                            authorized.pop(field, None)
                        else:
                            authorized[field] = variant
                    returncode, output = run_ranker([authorized])
                    self.assertEqual(0, returncode)
                    self.assertEqual(action, first_entry(output)["action"])
                    self.assertEqual([], output["excluded"])
                    self.assertEqual([], output["blockedPlanningClaims"])
                    self.assertEqual([], output["blockedClaims"])

    def test_todo_without_plan_ignores_missing_or_malformed_transitions(self) -> None:
        for transition in (None, "malformed", {}):
            with self.subTest(transition=transition):
                authorized = ticket(
                    402, projectStatus="Todo", assignees=["chris"],
                    implementationPlan=None, planningTransition=transition,
                    readyTransition=transition, backlogTransition=transition,
                )
                returncode, output = run_ranker([authorized])
                self.assertEqual(0, returncode)
                self.assertEqual("resume-planning", first_entry(output)["action"])

    def test_requeue_ignores_transition_identity_and_timestamps(self) -> None:
        requeued = ticket(
            403, projectStatus="Todo", assignees=["chris"],
            replanRequest=replan_request(403), openPullRequests=[pull_request(403)],
        )
        requeued["replanRequest"].update(
            baseSha="newly-observed-base",
            pullRequestUrl="https://github.com/acme/repo/pull/403",
            implementationHeadSha="head-403",
        )
        for field in ("planningTransition", "readyTransition", "backlogTransition"):
            requeued[field] = {"actor": "outsider", "wasAutomated": True,
                               "createdAt": "malformed", "status": "unknown"}
        returncode, output = run_ranker([requeued])
        self.assertEqual(0, returncode)
        self.assertEqual("resume-planning", first_entry(output)["action"])

    def test_requeue_retains_plan_report_identity_guards(self) -> None:
        for field, value in (
            ("author", "outsider"), ("previousPlanDigest", "wrong"),
            ("previousPlanPermalink", "wrong"),
        ):
            with self.subTest(field=field):
                report = replan_request(404, **{field: value})
                requeued = ticket(404, projectStatus="Todo", assignees=["chris"],
                                  replanRequest=report)
                returncode, output = run_ranker([requeued])
                self.assertEqual(0, returncode)
                self.assertEqual([], output["claims"])
                self.assertIn("Todo requeue lacks a verified replan report",
                              output["blockedPlanningClaims"][0]["reasons"])

    def test_human_restored_agent_label_resumes_same_claim_and_artifacts(self):
        item = ticket(503, projectStatus="In progress", assignees=["chris"],
                      openPullRequests=[pull_request(503)])
        code, output = run_ranker([item])
        self.assertEqual(0, code)
        self.assertEqual("resume-pr", output["claims"][0]["action"])
        self.assertEqual(item["openPullRequests"], output["claims"][0]["ticket"]["openPullRequests"])
        self.assertEqual([], output["stoppedItems"])

    def test_backlog_status_is_no_longer_a_cli_input(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--mode", "drain",
                                 "--current-user", "chris", *DEFAULT_PROJECT_ARGUMENTS,
                                 *DEFAULT_PRIORITY_ARGUMENTS, *DEFAULT_STATUS_ARGUMENTS,
                                 "--backlog-status", "Backlog"],
                                input="[]", text=True, capture_output=True)
        self.assertEqual(2, result.returncode)
        self.assertIn("unrecognized arguments: --backlog-status Backlog", result.stderr)

    def test_unlabelled_todo_never_enters_any_work_lane(self):
        for plans in ([], [implementation_plan(405)]):
            code, output = run_ranker([ticket(405, labels=[], implementationPlans=plans)])
            self.assertEqual(0, code)
            for key in ("claims", "candidates", "triageCandidates", "readyEpics", "humanActions"):
                self.assertEqual([], output[key], key)

    def test_wayfinder_agent_role_rejects_contradictory_roles(self):
        for role in ("ready-for-human", "needs-triage", "epic"):
            code, output = run_ranker([wayfinder_ticket(504,
                labels=["wayfinder:research", "ready-for-agent", role])],
                *DEFAULT_WAYFINDER_ARGUMENTS)
            self.assertEqual(0, code)
            self.assertEqual([], output["candidates"])
            self.assertIn("conflicting Wayfinder role labels", str(output["excluded"]))

    def test_wayfinder_type_does_not_authorize_work_or_recovery(self):
        for retained in (None, wayfinder_reconciliation(408)):
            item = wayfinder_ticket(408, labels=["wayfinder:research"],
                                    wayfinderReconciliation=retained)
            code, output = run_ranker([item], *DEFAULT_WAYFINDER_ARGUMENTS)
            self.assertEqual(0, code)
            self.assertEqual([], output["claims"])
            self.assertEqual([], output["candidates"])
            self.assertIn("missing ready-for-agent label", str(output["excluded"]))

    def test_new_wayfinder_resolution_requires_current_todo(self) -> None:
        for status in ("Ready", "In progress", "Done", "Preapproval"):
            with self.subTest(status=status):
                contender = wayfinder_ticket(409, projectStatus=status)
                returncode, output = run_ranker([contender], *DEFAULT_WAYFINDER_ARGUMENTS)
                self.assertEqual(0, returncode)
                self.assertEqual([], output["candidates"])
                self.assertIn("not in 'Todo'", output["excluded"][0]["reasons"])

    def test_wayfinder_reconciliation_rejects_unknown_current_status(self) -> None:
        contender = wayfinder_ticket(
            410, projectStatus="Preapproval", assignees=["chris"],
            wayfinderReconciliation=wayfinder_reconciliation(410),
        )
        returncode, output = run_ranker([contender], *DEFAULT_WAYFINDER_ARGUMENTS)
        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertIn("not in an authorized Wayfinder recovery status",
                      output["blockedPlanningClaims"][0]["reasons"])

    def test_wayfinder_reconciliation_honors_custom_done_status(self) -> None:
        contender = wayfinder_ticket(
            411, projectStatus="Completed", assignees=["chris"], state="CLOSED",
            wayfinderReconciliation=wayfinder_reconciliation(411),
        )
        returncode, output = run_ranker(
            [contender], *DEFAULT_WAYFINDER_ARGUMENTS, "--done-status", "Completed",
        )
        self.assertEqual(0, returncode)
        self.assertEqual("resume-wayfinder-reconciliation", first_entry(output)["action"])

    def test_wayfinder_resolution_ignores_legacy_transition_fields(self) -> None:
        contender = wayfinder_ticket(
            412, planningTransition="malformed", readyTransition="malformed",
            backlogTransition="malformed",
        )
        returncode, output = run_ranker([contender], *DEFAULT_WAYFINDER_ARGUMENTS)
        self.assertEqual(0, returncode)
        self.assertEqual("wayfind", first_entry(output)["action"])

    def test_disabled_wayfinder_preserves_the_existing_output_shape(self) -> None:
        returncode, output = run_ranker([ticket(199)])

        self.assertEqual(0, returncode)
        self.assertNotIn("wayfinderHumanFrontier", output)
        self.assertNotIn("wayfinderClaimedHitl", output)

    def test_selects_the_unique_unsuperseded_plan_revision(self) -> None:
        old_permalink = (
            "https://github.com/acme/repo/issues/202#issuecomment-plan-v1"
        )
        replan_permalink = (
            "https://github.com/acme/repo/issues/202#issuecomment-replan"
        )
        versioned = ticket(
            202,
            implementationPlans=[
                implementation_plan(
                    202,
                    commentId="IC_plan_202_v1",
                    permalink=old_permalink,
                    digest="sha256:plan-202-v1",
                    updatedAt="2026-07-28T13:30:00Z",
                    markerVersion=1,
                    isMinimized=True,
                ),
                implementation_plan(
                    202,
                    commentId="IC_plan_202_v2",
                    permalink=(
                        "https://github.com/acme/repo/issues/202#issuecomment-plan-v2"
                    ),
                    digest="sha256:plan-202-v2",
                    createdAt="2026-07-28T13:00:00Z",
                    publishedAt="2026-07-28T13:00:00Z",
                    updatedAt="2026-07-28T13:00:00Z",
                    revision=2,
                    supersedes=old_permalink,
                    replanRequest=replan_permalink,
                ),
            ],
        )

        returncode, output = run_ranker([versioned])

        self.assertEqual(0, returncode)
        self.assertEqual("claim", output["candidates"][0]["action"])

    def test_requeued_ticket_hands_off_after_a_new_plan_revision(self) -> None:
        old_permalink = (
            "https://github.com/acme/repo/issues/203#issuecomment-plan-v1"
        )
        replan = replan_request(
            203,
            previousPlanPermalink=old_permalink,
            previousPlanDigest="sha256:plan-203-v1",
        )
        requeued = ticket(
            203,
            projectStatus="Todo",
            assignees=["chris"],
            implementationPlans=[
                implementation_plan(
                    203,
                    commentId="IC_plan_203_v1",
                    permalink=old_permalink,
                    digest="sha256:plan-203-v1",
                    updatedAt="2026-07-28T13:30:00Z",
                    markerVersion=1,
                    isMinimized=True,
                ),
                implementation_plan(
                    203,
                    commentId="IC_plan_203_v2",
                    permalink=(
                        "https://github.com/acme/repo/issues/203#issuecomment-plan-v2"
                    ),
                    digest="sha256:plan-203-v2",
                    createdAt="2026-07-28T13:00:00Z",
                    publishedAt="2026-07-28T13:00:00Z",
                    updatedAt="2026-07-28T13:00:00Z",
                    revision=2,
                    supersedes=old_permalink,
                    replanRequest=replan["permalink"],
                ),
            ],
            replanRequest=replan,
        )

        for status, assignment, action in (
            ("Todo", ["chris"], "resume-planning-handoff"),
            ("Todo", [], "claim"),
            ("In progress", ["chris"], "resume-implementation"),
        ):
            for report_link in (replan["permalink"], None):
                with self.subTest(status=status, assignment=assignment, link=report_link):
                    requeued.update(projectStatus=status, assignees=assignment)
                    requeued["implementationPlans"][1]["replanRequest"] = report_link
                    returncode, output = run_ranker([requeued])
                    self.assertEqual(0, returncode)
                    if report_link:
                        self.assertEqual(action, first_entry(output)["action"])
                    else:
                        self.assertEqual([], output["claims"])
                        self.assertEqual([], output["candidates"])
                        reasons = [reason for key in
                                   ("excluded", "blockedPlanningClaims", "blockedClaims")
                                   for entry in output[key] for reason in entry["reasons"]]
                        self.assertIn("active plan revision does not link the verified "
                                      "replan report", reasons)

    def test_replan_report_invalidates_predecessor_in_every_execution_column(self) -> None:
        for status, assignment in (
            ("Todo", []), ("Todo", ["chris"]),
            ("In progress", ["chris"]),
        ):
            for retained_pr in (False, True):
                with self.subTest(status=status, assignment=assignment, pr=retained_pr):
                    report = replan_request(413)
                    if retained_pr:
                        report.update(pullRequestUrl="https://github.com/acme/repo/pull/413",
                                      implementationHeadSha="head-413")
                    requeued = ticket(
                        413, projectStatus=status, assignees=assignment,
                        replanRequest=report,
                        openPullRequests=[pull_request(413)] if retained_pr else [],
                    )
                    returncode, output = run_ranker([requeued])
                    self.assertEqual(0, returncode)
                    if status == "Todo":
                        self.assertEqual("resume-planning" if assignment else "plan",
                                         first_entry(output)["action"])
                    else:
                        self.assertEqual([], output["claims"])
                        self.assertEqual([], output["candidates"])
                    if status != "Todo":
                        reasons = [reason for key in
                                   ("excluded", "blockedPlanningClaims", "blockedClaims")
                                   for entry in output[key] for reason in entry["reasons"]]
                        self.assertIn("implementation plan awaits a verified replan revision",
                                      reasons)

    def test_replan_revision_can_be_superseded_without_repeating_the_report_link(self):
        report = replan_request(413)
        original = implementation_plan(413)
        replanned = implementation_plan(
            413, revision=2, commentId="IC_v2", permalink="plan-v2",
            supersedes=original["permalink"], replanRequest=report["permalink"],
        )
        amended = implementation_plan(
            413, revision=3, commentId="IC_v3", permalink="plan-v3", supersedes="plan-v2",
        )
        item = ticket(413, assignees=["chris"], replanRequest=report,
                      implementationPlans=[amended, original, replanned])
        code, output = run_ranker([item])
        self.assertEqual(0, code)
        self.assertEqual("resume-planning-handoff", first_entry(output)["action"])

    def test_unassigned_todo_with_historical_human_report_starts_planning(self) -> None:
        planning = ticket(
            205,
            projectStatus="Todo",
            assignees=[],
            replanRequest=replan_request(205, disposition="human-required"),
            implementationPlan=None,
        )

        returncode, output = run_ranker([planning])

        self.assertEqual(0, returncode)
        self.assertEqual("plan", output["candidates"][0]["action"])

    def test_broken_plan_revision_chain_is_ineligible(self) -> None:
        broken = ticket(
            206,
            implementationPlans=[
                implementation_plan(
                    206,
                    revision=2,
                    supersedes=(
                        "https://github.com/acme/repo/issues/206"
                        "#issuecomment-missing"
                    ),
                ),
            ],
        )

        returncode, output = run_ranker([broken])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["candidates"])
        self.assertIn(
            "implementation plan chain must have exactly one root",
            output["excluded"][0]["reasons"][0],
        )

    def test_returns_multiple_claims_and_candidates_up_to_limit(self) -> None:
        implementation = ticket(
            1,
            projectStatus="In progress",
            projectPriority="Low",
            assignees=["chris"],
        )
        pull_request_claim = ticket(
            2,
            projectStatus="In progress",
            projectPriority="High",
            assignees=["chris"],
            openPullRequests=[pull_request(200)],
        )
        candidate = ticket(3, projectPriority="Critical")

        returncode, output = run_ranker(
            [implementation, pull_request_claim, candidate],
            "--max-claims",
            "3",
        )

        self.assertEqual(0, returncode)
        self.assertNotIn("eligible", output)
        self.assertEqual(
            [2, 1],
            [entry["ticket"]["number"] for entry in output["claims"]],
        )
        self.assertEqual(
            [3],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )

    def test_accepts_more_than_three_claims_with_a_permitted_limit(self) -> None:
        claims = [
            ticket(number, projectStatus="In progress", assignees=["chris"])
            for number in (1, 2, 3, 4)
        ]

        returncode, output = run_ranker(claims, "--max-claims", "4")

        self.assertEqual(0, returncode)
        self.assertEqual(4, output["claimLimit"])
        self.assertEqual(
            [1, 2, 3, 4],
            [entry["ticket"]["number"] for entry in output["claims"]],
        )

    def test_larger_limit_still_counts_blocked_claims(self) -> None:
        claims = [
            ticket(number, projectStatus="In progress", assignees=["chris"])
            for number in (1, 2, 3, 4, 5)
        ]
        claims[-1]["blockerRefs"] = ["TRACK-blocker"]

        returncode, output = run_ranker(claims, "--max-claims", "4")

        self.assertEqual(2, returncode)
        self.assertEqual("over-capacity-claims", output["reason"])
        self.assertEqual(4, output["claimLimit"])
        self.assertEqual([1, 2, 3, 4, 5], output["claimed"])

    def test_claim_limit_must_be_positive(self) -> None:
        for limit in ("0", "-1"):
            with self.subTest(limit=limit):
                returncode, output = run_ranker([], "--max-claims", limit)
                self.assertEqual(2, returncode)
                self.assertEqual("invalid-input", output["reason"])
                self.assertEqual("max claims must be a positive integer", output["error"])

    def test_noninteger_claim_limit_is_rejected_by_cli(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--mode", "drain",
             "--current-user", "chris", *DEFAULT_PROJECT_ARGUMENTS,
             *DEFAULT_PRIORITY_ARGUMENTS, *DEFAULT_STATUS_ARGUMENTS,
             "--max-claims", "1.5"],
            input="[]", capture_output=True, text=True, check=False,
        )
        self.assertEqual(2, result.returncode)
        self.assertIn("--max-claims: invalid int value", result.stderr)
        self.assertEqual("", result.stdout)

    def test_stops_when_claims_exceed_limit(self) -> None:
        first = ticket(4, projectStatus="In progress", assignees=["chris"])
        second = ticket(5, projectStatus="In progress", assignees=["chris"])

        returncode, output = run_ranker([first, second])

        self.assertEqual(2, returncode)
        self.assertEqual("over-capacity-claims", output["reason"])
        self.assertEqual(1, output["claimLimit"])
        self.assertEqual([4, 5], output["claimed"])

    def test_blocked_claims_count_toward_the_limit(self) -> None:
        blocked = ticket(
            6,
            projectStatus="In progress",
            assignees=["chris"],
            blockerRefs=["TRACK-blocker"],
        )
        valid = ticket(7, projectStatus="In progress", assignees=["chris"])

        returncode, output = run_ranker(
            [blocked, valid],
            "--max-claims",
            "1",
        )

        self.assertEqual(2, returncode)
        self.assertEqual("over-capacity-claims", output["reason"])
        self.assertEqual([6, 7], output["claimed"])

    def test_returns_all_candidates_in_scheduler_order(self) -> None:
        resumable_later = ticket(
            8,
            projectPriority="Low",
            projectPosition=99,
            openPullRequests=[pull_request(800)],
        )
        resumable_earlier = ticket(
            11,
            projectPriority="High",
            projectPosition=3,
            openPullRequests=[pull_request(1100)],
        )
        high = ticket(9, projectPriority="High", projectPosition=2)
        critical = ticket(10, projectPriority="Critical", projectPosition=20)

        returncode, output = run_ranker(
            [resumable_later, high, critical, resumable_earlier],
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [11, 8, 10, 9],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )
        self.assertEqual(
            ["resume-pr", "resume-pr", "claim", "claim"],
            [entry["action"] for entry in output["candidates"]],
        )

    def test_resumes_current_users_in_progress_item_before_ready_work(self) -> None:
        ready = ticket(1, projectPriority="Critical")
        in_progress = ticket(
            2,
            projectStatus="In progress",
            projectPriority="Low",
            projectPosition=99,
            assignees=["chris"],
        )

        returncode, output = run_ranker([ready, in_progress])

        self.assertEqual(0, returncode)
        self.assertEqual(2, first_entry(output)["ticket"]["number"])
        self.assertEqual("resume-implementation", first_entry(output)["action"])

    def test_ranks_ready_items_by_priority_then_project_position(self) -> None:
        later_on_board = ticket(3, projectPosition=20)
        earlier_on_board = ticket(4, projectPosition=2)
        critical = ticket(
            5,
            projectPriority="Critical",
            projectPosition=200,
        )

        returncode, output = run_ranker(
            [later_on_board, earlier_on_board, critical],
        )

        self.assertEqual(0, returncode)
        self.assertEqual(5, first_entry(output)["ticket"]["number"])

        returncode, output = run_ranker([later_on_board, earlier_on_board])

        self.assertEqual(0, returncode)
        self.assertEqual(4, first_entry(output)["ticket"]["number"])

    def test_open_descendants_make_a_parent_ineligible(self) -> None:
        parent = ticket(
            10,
            projectPriority="Critical",
            projectPosition=1,
            openDescendants=[11, 12],
        )
        child = ticket(11, projectPosition=2)

        returncode, output = run_ranker([parent, child])

        self.assertEqual(0, returncode)
        self.assertEqual(11, first_entry(output)["ticket"]["number"])
        self.assertEqual(
            [{"number": 10, "reasons": ["open descendants ['11', '12']"]}],
            output["excluded"],
        )

    def test_ranks_unblocked_todo_triage_candidates_separately(self) -> None:
        later = todo_role_ticket(12, projectPosition=20)
        earlier = todo_role_ticket(13, projectPosition=2)
        critical = todo_role_ticket(
            14,
            projectPriority="Critical",
            projectPosition=200,
        )
        implementation = ticket(15, projectPriority="Low")

        returncode, output = run_ranker(
            [later, earlier, critical, implementation],
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [14, 13, 12],
            [
                entry["ticket"]["number"]
                for entry in output["triageCandidates"]
            ],
        )
        self.assertEqual(
            ["triage", "triage", "triage"],
            [entry["action"] for entry in output["triageCandidates"]],
        )
        self.assertEqual(
            [15],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )

    def test_parks_todo_item_with_open_native_blocker(self) -> None:
        blocked = todo_role_ticket(16, blockerRefs=[17])

        returncode, output = run_ranker([blocked])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["triageCandidates"])
        self.assertEqual(
            [
                {
                    "ticket": blocked,
                    "role": "triage",
                    "reasons": ["blocked by ['17']"],
                },
            ],
            output["parkedBlocked"],
        )
        self.assertEqual([], output["excluded"])

    def test_parks_todo_parent_with_open_descendant(self) -> None:
        parent = todo_role_ticket(18, openDescendants=[19])

        returncode, output = run_ranker([parent])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["triageCandidates"])
        self.assertEqual(
            [
                {
                    "ticket": parent,
                    "role": "triage",
                    "reasons": ["open descendants ['19']"],
                },
            ],
            output["parkedBlocked"],
        )

    def test_parent_scope_orders_only_authorized_children_by_subissue_position(self):
        items = [ticket(90, projectPosition=0, projectPriority=None, labels=[]),
                 ticket(8, projectPosition=2, projectPriority=None),
                 ticket(70, projectPosition=1, projectPriority=None)]
        code, output = run_ranker(items, "--candidate-order", "scope-position")
        self.assertEqual(0, code)
        self.assertEqual([70, 8], [x["ticket"]["number"] for x in output["candidates"]])

    def test_canonical_wayfinder_example_remains_an_eligible_candidate(self):
        guide = (SCRIPT.parents[1] / "references/github-binding.md").read_text()
        section = guide.split("When Wayfinder is enabled, a configured Wayfinder child", 1)[1]
        example = json.loads(section.split("```json\n", 1)[1].split("```", 1)[0])
        child = wayfinder_ticket(307)
        child.update(example)
        code, output = run_ranker([child], *DEFAULT_WAYFINDER_ARGUMENTS)
        self.assertEqual(0, code)
        self.assertEqual([(307, "wayfind")],
                         [(x["ticket"]["number"], x["action"]) for x in output["candidates"]])

    def test_parent_scope_keeps_subissue_order_across_plan_states(self):
        items = [ticket(8, projectPosition=1, projectPriority=None),
                 ticket(70, projectPosition=0, projectPriority=None, implementationPlans=[])]
        code, output = run_ranker(
            items, "--candidate-order", "scope-position",
            "--claim-marker", '{"label":"agent:in-progress","requiresAssignment":true}',
        )
        self.assertEqual(0, code)
        self.assertEqual([(70, "plan"), (8, "claim")],
                         [(x["ticket"]["number"], x["action"]) for x in output["candidates"]])

    def test_jira_positions_keep_priority_and_rank_and_ignore_unclaimed_parked_items(self):
        items = [
            ticket(901, itemId="901", itemRef="https://fixture.atlassian.net/browse/KAN-31",
                   projectPosition=2, projectPriority="Low"),
            ticket(902, itemId="902", itemRef="https://fixture.atlassian.net/browse/KAN-32",
                   projectPosition=0, implementationPlans=[]),
            ticket(903, itemId="903", itemRef="https://fixture.atlassian.net/browse/KAN-33",
                   projectPosition=1),
            ticket(904, itemId="904", itemRef="https://fixture.atlassian.net/browse/KAN-34",
                   projectPosition=0, parked=True),
            ticket(905, itemId="905", itemRef="https://fixture.atlassian.net/browse/KAN-35",
                   projectPosition=0, blockerRefs=["https://other.atlassian.net/browse/OPS-1"]),
        ]
        code, output = run_ranker(items, "--candidate-order", "scope-position")
        self.assertEqual(0, code)
        self.assertEqual([(902, "plan"), (903, "claim"), (901, "claim")],
                         [(x["ticket"]["number"], x["action"]) for x in output["candidates"]])

    def test_project_scope_keeps_action_precedence_across_plan_states(self):
        items = [ticket(70, projectPosition=0, projectPriority=None, implementationPlans=[]),
                 ticket(8, projectPosition=1, projectPriority=None)]
        code, output = run_ranker(items)
        self.assertEqual(0, code)
        self.assertEqual([(8, "claim"), (70, "plan")],
                         [(x["ticket"]["number"], x["action"]) for x in output["candidates"]])

    def test_parent_label_claim_requires_runner_assignment_and_stop_preserves_it(self):
        marker = '{"label":"agent:in-progress","requiresAssignment":true}'
        for assignees, expected in ((["chris"], True), ([], False), (["other"], False)):
            with self.subTest(assignees=assignees):
                child = ticket(71, projectPriority=None, assignees=assignees,
                               labels=["ready-for-agent", "agent:in-progress"])
                code, output = run_ranker([child], "--claim-marker", marker)
                self.assertEqual(0, code)
                self.assertEqual(expected, bool(output["claims"]))
        child = ticket(71, assignees=["chris"], labels=["agent:in-progress"])
        code, output = run_ranker([child], "--claim-marker", marker)
        self.assertEqual(0, code)
        self.assertEqual(child, output["stoppedItems"][0]["ticket"])
        self.assertEqual([], output["claims"])
        self.assertEqual([], output["blockedClaims"])

    def test_parent_scope_root_uses_epic_roles_and_open_descendant_gate(self):
        root = todo_role_ticket(50, scopeParent=True, labels=["ready-for-agent"])
        code, output = run_ranker([root, ticket(51)])
        self.assertEqual(0, code)
        self.assertEqual([51], [x["ticket"]["number"] for x in output["candidates"]])
        self.assertIn("epic cannot be ready for agent implementation", output["excluded"][0]["reasons"])
        for descendants in (["acme/repo#51"], []):
            root = todo_role_ticket(50, scopeParent=True, labels=["ready-for-human"],
                                    openDescendants=descendants)
            code, output = run_ranker([root])
            self.assertEqual(0, code)
            self.assertEqual([], output["readyEpics"])
            self.assertEqual(bool(descendants), bool(output["parkedBlocked"]))
            self.assertEqual(not descendants, bool(output["humanActions"]))
        code, output = run_ranker([todo_role_ticket(50, scopeParent=True, labels=[])])
        self.assertEqual(0, code)
        self.assertEqual([], output["readyEpics"])
        self.assertEqual([], output["candidates"])

    def test_epic_shape_without_role_never_authorizes_automatic_closure(self):
        for descendants in ([], [21]):
            code, output = run_ranker([todo_role_ticket(19, labels=["epic"],
                                                       openDescendants=descendants)])
            self.assertEqual(0, code)
            self.assertEqual([], output["readyEpics"])
            self.assertEqual([], output["parkedBlocked"])
            self.assertIn("missing next-action role label", str(output["excluded"]))

    def test_human_gated_epic_is_never_automatically_closed(self) -> None:
        epic = todo_role_ticket(
            21,
            labels=["epic", "ready-for-human"],
        )

        returncode, output = run_ranker([epic])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["readyEpics"])
        self.assertEqual(
            [{"ticket": epic, "action": "perform-human-work"}],
            output["humanActions"],
        )

    def test_human_work_waits_for_native_blockers(self) -> None:
        human_work = todo_role_ticket(
            22,
            labels=["ready-for-human"],
            blockerRefs=[20],
        )

        returncode, output = run_ranker([human_work])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["humanActions"])
        self.assertEqual(
            [
                {
                    "ticket": human_work,
                    "role": "human",
                    "reasons": ["blocked by ['20']"],
                },
            ],
            output["parkedBlocked"],
        )

    def test_relabelled_todo_claim_remains_a_blocked_planning_claim(self) -> None:
        for labels in (
            ["ready-for-agent", "needs-triage"], ["ready-for-agent", "epic"],
        ):
            with self.subTest(labels=labels):
                claimed = ticket(414, projectStatus="Todo", labels=labels,
                                 assignees=["chris"])
                returncode, output = run_ranker([claimed, ticket(415)])
                self.assertEqual(0, returncode)
                self.assertEqual([414], [entry["number"]
                                         for entry in output["blockedPlanningClaims"]])
                self.assertTrue(output["blockedPlanningClaims"][0]["reasons"])
                for key in ("claims", "excluded", "triageCandidates", "readyEpics",
                            "humanActions", "parkedBlocked"):
                    self.assertEqual([], output[key], key)
                self.assertEqual([415], [entry["ticket"]["number"]
                                         for entry in output["candidates"]])

    def test_current_user_assignment_does_not_turn_human_work_into_cleanup(self) -> None:
        human_work = todo_role_ticket(
            23,
            labels=["ready-for-human"],
            assignees=["chris"],
        )

        returncode, output = run_ranker([human_work])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertEqual([], output["blockedPlanningClaims"])
        self.assertEqual(
            [{"ticket": human_work, "action": "perform-human-work"}],
            output["humanActions"],
        )

    def test_historical_execution_state_does_not_hide_human_work(self) -> None:
        human_work = ticket(
            27,
            projectStatus="Todo",
            labels=["ready-for-human"],
            assignees=["chris"],
            replanRequest=None,
        )

        returncode, output = run_ranker([human_work])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertEqual([], output["blockedPlanningClaims"])
        self.assertEqual(
            [{"ticket": human_work, "action": "perform-human-work"}],
            output["humanActions"],
        )

    def test_historical_replan_report_does_not_hide_human_work(self) -> None:
        reports = (
            replan_request(28),
            replan_request(
                28,
                disposition="human-required",
                author="maintainer",
            ),
        )
        for report in reports:
            with self.subTest(report=report):
                human_work = ticket(
                    28,
                    projectStatus="Todo",
                    labels=["ready-for-human"],
                    assignees=["chris"],
                    replanRequest=report,
                )

                returncode, output = run_ranker([human_work])

                self.assertEqual(0, returncode)
                self.assertEqual([], output["claims"])
                self.assertEqual([], output["blockedPlanningClaims"])
                self.assertEqual(
                    [{"ticket": human_work, "action": "perform-human-work"}],
                    output["humanActions"],
                )

    def test_unrelated_runner_owned_pr_does_not_hide_human_work(self) -> None:
        human_work = ticket(
            29,
            projectStatus="Todo",
            labels=["ready-for-human"],
            assignees=["chris"],
            openPullRequests=[pull_request(29, closesIssue=False)],
            replanRequest=None,
        )

        returncode, output = run_ranker([human_work])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertEqual([], output["blockedPlanningClaims"])
        self.assertEqual(
            [{"ticket": human_work, "action": "perform-human-work"}],
            output["humanActions"],
        )

    def test_malformed_assigned_human_work_is_not_a_planning_claim(self) -> None:
        human_work = todo_role_ticket(
            24,
            labels=["ready-for-human"],
            assignees=["chris"],
        )
        del human_work["projectPosition"]

        returncode, output = run_ranker([human_work])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["blockedPlanningClaims"])
        self.assertEqual(
            [{"number": 24, "reasons": ["ticket 24: missing projectPosition"]}],
            output["excluded"],
        )

    def test_ready_for_agent_todo_item_is_a_planning_candidate(self) -> None:
        ready = todo_role_ticket(22, labels=["ready-for-agent"])

        returncode, output = run_ranker([ready])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["triageCandidates"])
        self.assertEqual([], output["parkedBlocked"])
        self.assertEqual("plan", output["candidates"][0]["action"])
        self.assertEqual(22, output["candidates"][0]["ticket"]["number"])
        self.assertEqual([], output["humanActions"])

    def test_human_action_does_not_hide_runnable_agent_work(self) -> None:
        human_work = todo_role_ticket(24, labels=["ready-for-human"])
        agent_work = ticket(25)

        returncode, output = run_ranker([human_work, agent_work])

        self.assertEqual(0, returncode)
        self.assertEqual(
            [25],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )
        self.assertEqual(
            [24],
            [entry["ticket"]["number"] for entry in output["humanActions"]],
        )

    def test_rejects_conflicting_todo_action_labels(self) -> None:
        conflicting = todo_role_ticket(
            26,
            labels=["ready-for-agent", "ready-for-human"],
        )
        implementation_epic = todo_role_ticket(
            27,
            labels=["epic", "ready-for-agent"],
        )

        returncode, output = run_ranker([conflicting, implementation_epic])

        self.assertEqual(0, returncode)
        self.assertEqual(
            [
                {"number": 26, "reasons": ["conflicting Todo action labels"]},
                {
                    "number": 27,
                    "reasons": ["epic cannot be ready for agent implementation"],
                },
            ],
            output["excluded"],
        )

    def test_does_not_automatically_triage_assigned_todo_item(self) -> None:
        assigned = todo_role_ticket(23, assignees=["maintainer"])

        returncode, output = run_ranker([assigned])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["triageCandidates"])
        self.assertEqual(
            [{"number": 23, "reasons": ["assigned to ['maintainer']"]}],
            output["excluded"],
        )

    def test_does_not_automatically_triage_todo_item_with_open_pr(self) -> None:
        with_pull_request = todo_role_ticket(
            24,
            openPullRequests=[
                {
                    "number": 240,
                    "url": "https://github.com/acme/repo/pull/240",
                    "closesIssue": True,
                },
            ],
        )

        returncode, output = run_ranker([with_pull_request])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["triageCandidates"])
        self.assertEqual(
            [
                {
                    "number": 24,
                    "reasons": [
                        "has open implementation PRs "
                        "['https://github.com/acme/repo/pull/240']",
                    ],
                },
            ],
            output["excluded"],
        )

    def test_invalid_unclaimed_item_does_not_stop_other_ready_work(self) -> None:
        invalid = ticket(
            20,
            projectPriority="Emergency",
            projectPosition=1,
        )
        valid = ticket(
            21,
            projectPriority="Low",
            projectPosition=2,
        )

        returncode, output = run_ranker([invalid, valid])

        self.assertEqual(0, returncode)
        self.assertEqual(21, first_entry(output)["ticket"]["number"])
        self.assertEqual(
            [{"number": 20, "reasons": ["unknown project priority 'Emergency'"]}],
            output["excluded"],
        )

    def test_unassigned_in_progress_item_is_stale_not_claimable(self) -> None:
        stale = ticket(
            40,
            projectStatus="In progress",
            projectPriority="Critical",
            projectPosition=1,
        )
        ready = ticket(
            41,
            projectPriority="Low",
            projectPosition=2,
        )

        returncode, output = run_ranker([stale, ready])

        self.assertEqual(0, returncode)
        self.assertEqual(41, first_entry(output)["ticket"]["number"])
        self.assertEqual(
            [{"number": 40, "reasons": ["claim marker without an assignee"]}],
            output["excluded"],
        )

    def test_todo_assignment_without_verified_replan_blocks_even_with_owned_pr(self) -> None:
        partial_claim = ticket(
            50,
            projectPosition=1,
            assignees=["chris"],
            openPullRequests=[pull_request(500)],
            implementationPlan=None,
        )

        returncode, output = run_ranker([partial_claim])

        self.assertEqual(0, returncode)
        self.assertEqual(
            [
                {
                    "number": 50,
                    "reasons": [
                        "Todo requeue lacks a verified replan report",
                    ],
                },
            ],
            output["blockedPlanningClaims"],
        )

    def test_invalid_claim_blocks_only_its_slot(self) -> None:
        invalid_claim = ticket(
            51,
            projectPosition=1,
            assignees=["chris"],
            projectStatus="In progress",
            blockerRefs=["TRACK-blocker"],
        )
        valid_claim = ticket(
            52,
            projectStatus="In progress",
            assignees=["chris"],
        )
        candidate = ticket(53)

        returncode, output = run_ranker(
            [invalid_claim, valid_claim, candidate],
            "--max-claims",
            "3",
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [51],
            [claim["number"] for claim in output["blockedClaims"]],
        )
        self.assertEqual(
            [52],
            [claim["ticket"]["number"] for claim in output["claims"]],
        )
        self.assertEqual(
            [53],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )

    def test_does_not_resume_own_pr_that_does_not_close_issue(self) -> None:
        unrelated_pr = ticket(
            60,
            projectPriority="Critical",
            projectPosition=1,
            openPullRequests=[
                pull_request(600, closesIssue=False),
            ],
        )
        valid = ticket(
            61,
            projectPriority="Low",
            projectPosition=2,
        )

        returncode, output = run_ranker([unrelated_pr, valid])

        self.assertEqual(0, returncode)
        self.assertEqual(61, first_entry(output)["ticket"]["number"])
        self.assertEqual(
            [
                {
                    "number": 60,
                    "reasons": [
                        "current user's PR does not close the issue "
                        "https://github.com/acme/repo/pull/600",
                    ],
                },
            ],
            output["excluded"],
        )

    def test_resumes_exact_linked_pr_under_close_after_merge(self) -> None:
        for assignees in ([], ["chris"]):
            with self.subTest(assignees=assignees):
                linked = ticket(
                    60,
                    projectStatus="In progress" if assignees else "Todo",
                    assignees=assignees,
                    openPullRequests=[
                        pull_request(600, closesIssue=False, linksIssue=True),
                    ],
                )
                returncode, output = run_ranker(
                    [linked], "--issue-closure", "close-after-merge",
                )
                self.assertEqual(0, returncode)
                self.assertEqual("resume-pr", first_entry(output)["action"])

    def test_recovers_verified_partial_pr_before_authority_pause(self) -> None:
        for policy in ("closing-keyword", "close-after-merge"):
            with self.subTest(policy=policy):
                retained = ticket(
                    60, projectStatus="In progress", assignees=["chris"],
                    openPullRequests=[pull_request(
                        600, closesIssue=False, linksIssue=True, verifiedPartial=True,
                    )],
                )
                returncode, output = run_ranker([retained], "--issue-closure", policy)
                self.assertEqual(0, returncode)
                self.assertEqual("resume-pr", first_entry(output)["action"])
                self.assertEqual(60, first_entry(output)["ticket"]["number"])
                self.assertFalse(first_entry(output)["ticket"]["openPullRequests"][0]["closesIssue"])

    def test_partial_pr_recovery_preserves_verification_and_ownership_gates(self) -> None:
        for overrides, assignees, competitor in (
            ({"verifiedPartial": False}, ["chris"], False),
            ({"verifiedPartial": "true"}, ["chris"], False),
            ({"linksIssue": False}, ["chris"], False),
            ({"author": "other-user"}, ["chris"], False),
            ({"baseRefName": "other-base"}, ["chris"], False),
            ({"baseRepository": "other/repo"}, ["chris"], False),
            ({}, [], False),
            ({}, ["other-user"], False),
            ({}, ["chris", "other-user"], False),
            ({}, ["chris"], True),
        ):
            with self.subTest(overrides=overrides, assignees=assignees, competitor=competitor):
                pr = pull_request(600, closesIssue=False, linksIssue=True, verifiedPartial=True)
                pr.update(overrides)
                retained = ticket(
                    60, projectStatus="In progress" if assignees else "Todo",
                    assignees=assignees,
                    openPullRequests=[pr, pull_request(601)] if competitor else [pr],
                )
                returncode, output = run_ranker([retained], "--issue-closure", "closing-keyword")
                self.assertEqual(0, returncode)
                self.assertEqual([], output["candidates"])
                self.assertFalse(any(entry["action"] == "resume-pr" for entry in output["claims"]))
                self.assertTrue(output["excluded"] or output["blockedClaims"])

    def test_nonclosing_pr_requires_policy_and_exact_link(self) -> None:
        for policy, link in (
            ("closing-keyword", True),
            ("close-after-merge", False),
            ("close-after-merge", None),
        ):
            with self.subTest(policy=policy, link=link):
                pr = pull_request(600, closesIssue=False)
                if link is not None:
                    pr["linksIssue"] = link
                returncode, output = run_ranker(
                    [ticket(60, openPullRequests=[pr])],
                    "--issue-closure", policy,
                )
                self.assertEqual(0, returncode)
                self.assertEqual([], output["candidates"])
                self.assertEqual(60, output["excluded"][0]["number"])

    def test_linked_pr_keeps_owner_base_and_competitor_gates(self) -> None:
        for overrides, competitor in (
            ({"author": "other-user"}, False),
            ({"baseRefName": "other-base"}, False),
            ({"baseRepository": "other/repo"}, False),
            ({}, True),
            ({"linksIssue": "true"}, False),
        ):
            with self.subTest(overrides=overrides, competitor=competitor):
                pr = pull_request(600, closesIssue=False, linksIssue=True)
                pr.update(overrides)
                prs = [pr, pull_request(601)] if competitor else [pr]
                returncode, output = run_ranker(
                    [ticket(60, openPullRequests=prs)],
                    "--issue-closure", "close-after-merge",
                )
                self.assertEqual(0, returncode)
                self.assertEqual([], output["candidates"])
                self.assertTrue(output["excluded"])

    def test_linked_pr_requeue_matches_report_head(self) -> None:
        for status, disposition, action in (
            ("Todo", "autonomous-replan", "resume-planning"),
        ):
            with self.subTest(status=status):
                retained = ticket(
                    208,
                    projectStatus=status,
                    labels=["ready-for-agent"],
                    assignees=["chris"],
                    openPullRequests=[
                        pull_request(208, closesIssue=False, linksIssue=True),
                    ],
                    replanRequest=replan_request(
                        208, disposition=disposition,
                        pullRequestUrl="https://github.com/acme/repo/pull/208",
                        implementationHeadSha="wrong-head",
                    ),
                )
                for head in ("wrong-head", "head-208"):
                    retained["replanRequest"]["implementationHeadSha"] = head
                    returncode, output = run_ranker(
                        [retained], "--issue-closure", "close-after-merge",
                    )
                    self.assertEqual(0, returncode)
                    if head == "wrong-head":
                        self.assertEqual([], output["claims"])
                        self.assertTrue(output["blockedPlanningClaims"])
                    else:
                        self.assertEqual(action, output["claims"][0]["action"])

    def test_malformed_unclaimed_item_is_reported_without_stopping(self) -> None:
        malformed = {
            "number": 70,
            "assignees": [],
        }
        valid = ticket(71, projectPosition=1)

        returncode, output = run_ranker([malformed, valid])

        self.assertEqual(0, returncode)
        self.assertEqual(71, first_entry(output)["ticket"]["number"])
        self.assertEqual(70, output["excluded"][0]["number"])
        self.assertIn("missing", output["excluded"][0]["reasons"][0])

    def test_unset_priority_ranks_after_configured_priorities(self) -> None:
        unset = ticket(80, projectPriority=None, projectPosition=1)
        low = ticket(81, projectPriority="Low", projectPosition=100)

        returncode, output = run_ranker([unset, low])

        self.assertEqual(0, returncode)
        self.assertEqual(81, first_entry(output)["ticket"]["number"])

    def test_malformed_claimed_item_blocks_its_slot(self) -> None:
        malformed_claim = {
            "number": 90,
            "assignees": [{"login": "chris"}],
        }

        returncode, output = run_ranker([malformed_claim, ticket(91)])

        self.assertEqual(0, returncode)
        self.assertEqual(90, output["blockedClaims"][0]["number"])
        self.assertEqual(91, output["candidates"][0]["ticket"]["number"])

    def test_status_names_must_be_unique(self) -> None:
        returncode, output = run_ranker(
            [],
            "--done-status",
            "Todo",
        )

        self.assertEqual(2, returncode)
        self.assertEqual("invalid-input", output["reason"])
        self.assertEqual("project statuses must be unique", output["error"])

    def test_assignee_objects_use_login_as_identity(self) -> None:
        claimed = ticket(
            100,
            projectStatus="In progress",
            assignees=[{"login": "chris", "name": "Chris Banes"}],
        )

        returncode, output = run_ranker([claimed])

        self.assertEqual(0, returncode)
        self.assertEqual(100, first_entry(output)["ticket"]["number"])
        self.assertEqual("resume-implementation", first_entry(output)["action"])


    def test_resume_pr_must_target_configured_repository_and_base(self) -> None:
        wrong_base = ticket(
            140,
            openPullRequests=[
                pull_request(1400, baseRepository="acme/other", baseRefName="release"),
            ],
        )
        valid = ticket(141)

        returncode, output = run_ranker([wrong_base, valid])

        self.assertEqual(0, returncode)
        self.assertEqual(141, first_entry(output)["ticket"]["number"])
        self.assertEqual(
            [
                {
                    "number": 140,
                    "reasons": [
                        "current user's PR targets acme/other:release, expected acme/repo:main",
                    ],
                },
            ],
            output["excluded"],
        )

    def test_resume_pr_matches_configured_repository_case_insensitively(self):
        active = ticket(140, projectStatus="In progress", assignees=["chris"],
                        openPullRequests=[pull_request(140, baseRepository="Acme/REPO")])
        code, output = run_ranker([active])
        self.assertEqual(0, code)
        self.assertEqual("resume-pr", first_entry(output)["action"])

    def test_resumes_pr_without_head_repository(self):
        pr = pull_request(140)
        del pr["headRepository"]
        active = ticket(140, projectStatus="In progress", assignees=["chris"],
                        openPullRequests=[pr])

        code, output = run_ranker([active])

        self.assertEqual(0, code)
        self.assertEqual("resume-pr", first_entry(output)["action"])
        self.assertEqual([pr], first_entry(output)["ticket"]["openPullRequests"])

    def test_assignee_display_name_is_not_treated_as_login(self) -> None:
        ambiguous = ticket(150, assignees=[{"name": "chris"}])
        valid = ticket(151)

        returncode, output = run_ranker([ambiguous, valid])

        self.assertEqual(0, returncode)
        self.assertEqual(151, first_entry(output)["ticket"]["number"])
        self.assertEqual(150, output["excluded"][0]["number"])
        self.assertIn("assignee", output["excluded"][0]["reasons"][0])

    def test_non_finite_project_position_is_invalid(self) -> None:
        invalid = ticket(160, projectPosition=float("nan"))
        valid = ticket(161)

        returncode, output = run_ranker([invalid, valid])

        self.assertEqual(0, returncode)
        self.assertEqual(161, first_entry(output)["ticket"]["number"])
        self.assertEqual(
            [{"number": 160, "reasons": ["ticket 160: projectPosition must be finite"]}],
            output["excluded"],
        )

    def test_blocker_objects_must_be_normalized_to_identifiers(self) -> None:
        invalid = ticket(170, blockerRefs=[{"number": 171}])
        valid = ticket(171)

        returncode, output = run_ranker([invalid, valid])

        self.assertEqual(0, returncode)
        self.assertEqual(171, first_entry(output)["ticket"]["number"])
        self.assertEqual(170, output["excluded"][0]["number"])
        self.assertIn("strings or integers", output["excluded"][0]["reasons"][0])

    def test_returns_planning_item_after_implementation_work(self) -> None:
        planning = ticket(
            180,
            projectStatus="Todo",
            projectPriority="Critical",
            projectPosition=1,
            labels=["ready-for-agent"],
            implementationPlan=None,
        )
        implementation = ticket(
            181,
            projectPriority="Low",
            projectPosition=99,
        )

        returncode, output = run_ranker([planning, implementation])

        self.assertEqual(0, returncode)
        self.assertEqual(
            [(181, "claim"), (180, "plan")],
            [
                (entry["ticket"]["number"], entry["action"])
                for entry in output["candidates"]
            ],
        )

    def test_planning_requires_ready_for_agent_label(self) -> None:
        planning = ticket(
            182,
            projectStatus="Todo",
            labels=[],
            implementationPlan=None,
        )

        returncode, output = run_ranker([planning])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["candidates"])
        self.assertEqual(
            [{"number": 182, "reasons": ["missing ready-for-agent label"]}],
            output["excluded"],
        )


    def test_planning_honors_explicit_status_name(self) -> None:
        for status in ("Planning", "To-do", "Queued for planning"):
            with self.subTest(status=status):
                planning = ticket(
                    183,
                    projectStatus=status,
                    implementationPlan=None,
                )

                returncode, output = run_ranker(
                    [planning], "--planning-status", status,
                )

                self.assertEqual(0, returncode)
                self.assertEqual("plan", output["candidates"][0]["action"])
                self.assertEqual(status, output["candidates"][0]["ticket"]["projectStatus"])
                self.assertEqual([], output["excluded"])

    def test_legacy_status_requires_explicit_configuration(self) -> None:
        planning = ticket(
            183,
            projectStatus="Planning",
            implementationPlan=None,
        )

        returncode, output = run_ranker([planning])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["candidates"])
        self.assertEqual(183, output["excluded"][0]["number"])

    def test_resumes_assigned_planning_claim(self) -> None:
        planning = ticket(
            184,
            projectStatus="Todo",
            assignees=["chris"],
            implementationPlan=None,
        )

        returncode, output = run_ranker([planning])

        self.assertEqual(0, returncode)
        self.assertEqual(
            [(184, "resume-planning")],
            [
                (entry["ticket"]["number"], entry["action"])
                for entry in output["claims"]
            ],
        )

    def test_planning_claim_does_not_consume_implementation_slot(self) -> None:
        planning = ticket(
            185,
            projectStatus="Todo",
            assignees=["chris"],
            implementationPlan=None,
        )
        implementation = ticket(
            186,
            projectStatus="In progress",
            assignees=["chris"],
        )

        returncode, output = run_ranker(
            [planning, implementation],
            "--max-claims",
            "1",
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            ["resume-implementation", "resume-planning"],
            [entry["action"] for entry in output["claims"]],
        )

    def test_resumes_planning_handoff_when_current_plan_is_published(self) -> None:
        planning = ticket(
            187,
            projectStatus="Todo",
            assignees=["chris"],
        )

        returncode, output = run_ranker([planning])

        self.assertEqual(0, returncode)
        self.assertEqual(
            "resume-planning-handoff",
            output["claims"][0]["action"],
        )


    def test_planning_item_with_wrong_branch_is_replanned(self) -> None:
        planning = ticket(
            192,
            projectStatus="Todo",
            assignees=["chris"],
            implementationPlan={
                "commentId": "IC_plan_192",
                "permalink": "https://github.com/acme/repo/issues/192#issuecomment-plan",
                "author": "chris",
                "digest": "sha256:plan-192",
                "createdAt": "2026-07-28T09:00:00Z",
                "updatedAt": "2026-07-28T09:00:00Z",
                "plannedBranch": "release",
                "plannedSha": "base-192",
            },
        )

        returncode, output = run_ranker([planning])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["blockedPlanningClaims"])
        self.assertEqual("resume-planning", output["claims"][0]["action"])

    def test_planning_item_with_another_authors_marker_is_blocked(self) -> None:
        planning = ticket(
            193,
            projectStatus="Todo",
            assignees=["chris"],
            implementationPlan={
                "commentId": "IC_plan_193",
                "permalink": "https://github.com/acme/repo/issues/193#issuecomment-plan",
                "author": "mallory",
                "digest": "sha256:plan-193",
                "createdAt": "2026-07-28T09:00:00Z",
                "updatedAt": "2026-07-28T09:00:00Z",
                "plannedBranch": "main",
                "plannedSha": "base-193",
            },
        )

        returncode, output = run_ranker([planning])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertEqual(
            [
                {
                    "number": 193,
                    "reasons": [
                        "implementation plan author 'mallory' "
                        "does not match current user 'chris'",
                    ],
                },
            ],
            output["blockedPlanningClaims"],
        )

    def test_resumes_verified_runner_requeue_in_planning(self) -> None:
        requeued = ticket(
            197,
            projectStatus="Todo",
            assignees=["chris"],
            replanRequest=replan_request(197),
        )

        returncode, output = run_ranker([requeued])

        self.assertEqual(0, returncode)
        self.assertEqual("resume-planning", output["claims"][0]["action"])

    def test_planning_without_replan_state_reuses_usable_plan(self) -> None:
        requeued = ticket(
            199,
            projectStatus="Todo",
            assignees=["chris"],
        )

        returncode, output = run_ranker([requeued])

        self.assertEqual(0, returncode)
        self.assertEqual("resume-planning-handoff", output["claims"][0]["action"])

    def test_planning_requeue_requires_report_to_name_retained_pr(self) -> None:
        report = replan_request(
            208,
            pullRequestUrl="https://github.com/acme/repo/pull/208",
            implementationHeadSha="wrong-head",
        )
        predecessor = implementation_plan(208, isMinimized=True)
        current = implementation_plan(
            208,
            commentId="IC_plan_208_v2",
            permalink="https://github.com/acme/repo/issues/208#issuecomment-plan-v2",
            digest="sha256:plan-208-v2",
            createdAt="2026-07-28T13:00:00Z",
            publishedAt="2026-07-28T13:00:00Z",
            updatedAt="2026-07-28T13:00:00Z",
            revision=2,
            supersedes=predecessor["permalink"],
            replanRequest=report["permalink"],
        )
        invalid_requeue = ticket(
            208,
            projectStatus="Todo",
            assignees=["chris"],
            replanRequest=report,
            implementationPlans=[predecessor, current],
            openPullRequests=[pull_request(208)],
        )

        returncode, output = run_ranker([invalid_requeue])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertIn(
            "Todo requeue lacks verified retained PR evidence",
            output["blockedPlanningClaims"][0]["reasons"],
        )

        invalid_requeue["replanRequest"]["implementationHeadSha"] = "head-208"
        returncode, output = run_ranker([invalid_requeue])

        self.assertEqual(0, returncode)
        self.assertEqual("resume-planning-handoff", output["claims"][0]["action"])

    def test_ready_handoff_rejects_another_authors_marker(self) -> None:
        handoff = ticket(
            196,
            assignees=["chris"],
            implementationPlan={
                "commentId": "IC_plan_196",
                "permalink": "https://github.com/acme/repo/issues/196#issuecomment-plan",
                "author": "mallory",
                "digest": "sha256:plan-196",
                "createdAt": "2026-07-28T09:00:00Z",
                "updatedAt": "2026-07-28T09:00:00Z",
                "plannedBranch": "main",
                "plannedSha": "base-196",
            },
        )

        returncode, output = run_ranker([handoff])

        self.assertEqual(0, returncode)
        self.assertEqual(
            [
                {
                    "number": 196,
                    "reasons": [
                        "implementation plan author 'mallory' "
                        "does not match current user 'chris'",
                    ],
                },
            ],
            output["blockedPlanningClaims"],
        )

    def test_resumes_current_ready_handoff(self) -> None:
        handoff = ticket(
            188,
            assignees=["chris"],
        )

        returncode, output = run_ranker([handoff])

        self.assertEqual(0, returncode)
        self.assertEqual([], output["blockedClaims"])
        self.assertEqual(
            "resume-planning-handoff",
            output["claims"][0]["action"],
        )

    def test_ready_handoff_does_not_consume_implementation_slot(self) -> None:
        handoff = ticket(190, assignees=["chris"])
        implementation = ticket(
            191,
            projectStatus="In progress",
            assignees=["chris"],
        )

        returncode, output = run_ranker(
            [handoff, implementation],
            "--max-claims",
            "1",
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            ["resume-implementation", "resume-planning-handoff"],
            [entry["action"] for entry in output["claims"]],
        )

    def test_ready_handoff_attests_reuse_of_an_older_verified_plan(self) -> None:
        handoff = ticket(
            194,
            assignees=["chris"],
            implementationPlan={
                "commentId": "IC_plan_194",
                "permalink": "https://github.com/acme/repo/issues/194#issuecomment-plan",
                "author": "chris",
                "digest": "sha256:plan-194",
                "createdAt": "2026-07-28T07:00:00Z",
                "updatedAt": "2026-07-28T07:00:00Z",
                "plannedBranch": "main",
                "plannedSha": "base-194",
            },
        )

        returncode, output = run_ranker([handoff])

        self.assertEqual(0, returncode)
        self.assertEqual(
            "resume-planning-handoff",
            output["claims"][0]["action"],
        )

    def test_ranks_unclaimed_wayfinder_research_in_the_planning_lane(self) -> None:
        ordinary_planning = ticket(
            301,
            projectStatus="Todo",
            projectPriority="High",
            projectPosition=30,
            labels=["ready-for-agent"],
            implementationPlan=None,
        )
        wayfinder_research = wayfinder_ticket(
            302,
            projectPriority="Critical",
            projectPosition=40,
        )

        returncode, output = run_ranker(
            [ordinary_planning, wayfinder_research],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [302, 301],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )
        self.assertEqual(
            ["wayfind", "plan"],
            [entry["action"] for entry in output["candidates"]],
        )

    def test_wayfinder_requires_one_type_and_an_open_map(self) -> None:
        valid = wayfinder_ticket(303)
        wrong_parent = wayfinder_ticket(
            304,
            parentIssue={
                "number": 1,
                "state": "CLOSED",
                "projectStatus": "Done",
                "labels": ["wayfinder:map"],
            },
        )
        ambiguous_type = wayfinder_ticket(
            305,
            labels=["wayfinder:research", "wayfinder:task"],
        )

        returncode, output = run_ranker(
            [valid, wrong_parent, ambiguous_type],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [303],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )
        self.assertEqual(
            [304, 305],
            [entry["number"] for entry in output["excluded"]],
        )

    def test_surfaces_hitl_wayfinder_work_without_blocking_afk_work(self) -> None:
        research = wayfinder_ticket(307, ticket_type="research")
        afk_task = wayfinder_ticket(
            308,
            ticket_type="task",
            wayfinderTaskMode="afk",
            wayfinderAfkEvidence="The ticket lists only a safe local inventory command.",
        )
        prototype = wayfinder_ticket(309, ticket_type="prototype")
        ambiguous_task = wayfinder_ticket(310, ticket_type="task")
        ordinary = ticket(311, projectPriority="Low")

        returncode, output = run_ranker(
            [ordinary, prototype, ambiguous_task, research, afk_task],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [311, 307, 308],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )
        self.assertEqual(
            [309, 310],
            [entry["ticket"]["number"] for entry in output["wayfinderHumanFrontier"]],
        )
        self.assertEqual([], output["wayfinderClaimedHitl"])
        self.assertEqual(
            ["prototype", "task"],
            [entry["type"] for entry in output["wayfinderHumanFrontier"]],
        )

    def test_malformed_unclaimed_wayfinder_does_not_block_ordinary_execution(self) -> None:
        malformed = wayfinder_ticket(
            312,
            parentIssue={
                "number": 1,
                "state": "OPEN",
                "projectStatus": "Todo",
                "labels": [],
            },
        )
        ordinary = ticket(313)

        returncode, output = run_ranker(
            [malformed, ordinary],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [313],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )
        self.assertEqual(
            [{"number": 312, "reasons": ["parent is not an open Wayfinder map"]}],
            output["excluded"],
        )

    def test_map_label_alone_is_not_a_wayfinder_child(self) -> None:
        map_only = ticket(
            314,
            projectStatus="Todo",
            labels=["wayfinder:map", "ready-for-agent"],
            implementationPlan=None,
        )

        returncode, output = run_ranker(
            [map_only],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual([], output["candidates"])
        self.assertEqual(
            [
                {
                    "number": 314,
                    "reasons": ["Wayfinder map is not a child candidate"],
                },
            ],
            output["excluded"],
        )

    def test_preserves_an_assigned_invalid_wayfinder_as_a_planning_blocker(self) -> None:
        claimed = wayfinder_ticket(
            315,
            assignees=["chris"],
            openDescendants=[316],
        )

        returncode, output = run_ranker(
            [claimed],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual([], output["candidates"])
        self.assertEqual(
            [{"number": 315, "reasons": ["open descendants ['316']"]}],
            output["blockedPlanningClaims"],
        )

    def test_assigned_map_without_a_child_label_blocks_planning(self):
        map_only = ticket(314, labels=["wayfinder:map", "ready-for-agent"], assignees=["chris"])
        code, output = run_ranker([map_only], *DEFAULT_WAYFINDER_ARGUMENTS)
        self.assertEqual(0, code)
        self.assertEqual([], output["excluded"])
        self.assertEqual([{"number": 314, "reasons": ["Wayfinder map is not a child candidate"]}],
                         output["blockedPlanningClaims"])

    def test_unassigned_wayfinder_child_with_status_claim_uses_implementation_capacity(self):
        child = wayfinder_ticket(315, projectStatus="In progress", assignees=[])
        marker = '{"status":"In progress","requiresAssignment":false}'
        arguments = (*DEFAULT_WAYFINDER_ARGUMENTS, "--claim-marker", marker)
        code, output = run_ranker([child], *arguments)
        self.assertEqual(0, code)
        self.assertEqual([], output["excluded"])
        self.assertEqual([315], [claim["number"] for claim in output["blockedClaims"]])
        self.assertIn("without an assignee", output["blockedClaims"][0]["reasons"][0])

        second_claim = ticket(316, projectStatus="In progress")
        code, output = run_ranker([child, second_claim], *arguments)
        self.assertEqual(2, code)
        self.assertEqual("over-capacity-claims", output["reason"])
        self.assertEqual([315, 316], output["claimed"])

    def test_preserves_an_assigned_map_and_child_collision_as_a_planning_blocker(
        self,
    ) -> None:
        collision = wayfinder_ticket(
            316,
            assignees=["chris"],
            labels=["wayfinder:map", "wayfinder:research", "ready-for-agent"],
        )

        returncode, output = run_ranker(
            [collision],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [
                {
                    "number": 316,
                    "reasons": ["Wayfinder map cannot carry a child type label"],
                },
            ],
            output["blockedPlanningClaims"],
        )

    def test_assigned_hitl_wayfinder_is_not_called_frontier_work(self) -> None:
        assigned_prototype = wayfinder_ticket(
            317,
            ticket_type="prototype",
            assignees=["chris"],
        )
        afk_research = wayfinder_ticket(318)

        returncode, output = run_ranker(
            [assigned_prototype, afk_research],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertEqual(
            [318],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )
        self.assertEqual([], output["wayfinderHumanFrontier"])
        self.assertEqual(
            [317],
            [entry["ticket"]["number"] for entry in output["wayfinderClaimedHitl"]],
        )
        self.assertEqual(
            "resume-wayfinder-hitl",
            output["wayfinderClaimedHitl"][0]["action"],
        )

    def test_next_selects_hitl_wayfinder_by_planning_rank(self) -> None:
        prototype = wayfinder_ticket(
            319,
            ticket_type="prototype",
            projectPriority="Critical",
        )
        research = wayfinder_ticket(320, projectPriority="High")

        returncode, output = run_ranker(
            [research, prototype],
            *DEFAULT_WAYFINDER_ARGUMENTS,
            mode="next",
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [319, 320],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )
        self.assertEqual([], output["wayfinderHumanFrontier"])

    def test_next_honors_an_explicit_wayfinder_ticket_over_project_rank(self) -> None:
        selected = wayfinder_ticket(324, projectPriority="Low")
        higher_wayfinder = wayfinder_ticket(325, projectPriority="Critical")
        ordinary = ticket(326, projectPriority="Critical")

        returncode, output = run_ranker(
            [ordinary, higher_wayfinder, selected],
            *DEFAULT_WAYFINDER_ARGUMENTS,
            "--wayfinder-ticket",
            "324",
            mode="next",
        )

        self.assertEqual(0, returncode)
        self.assertEqual(324, output["selectedWayfinderTicket"])
        self.assertEqual(
            [324],
            [entry["ticket"]["number"] for entry in output["candidates"]],
        )

    def test_explicit_wayfinder_ticket_cannot_bypass_an_existing_claim(self) -> None:
        selected = wayfinder_ticket(327)
        existing_claim = ticket(
            328,
            projectStatus="In progress",
            assignees=["chris"],
        )

        returncode, output = run_ranker(
            [selected, existing_claim],
            *DEFAULT_WAYFINDER_ARGUMENTS,
            "--wayfinder-ticket",
            "327",
            mode="next",
        )

        self.assertEqual(2, returncode)
        self.assertIn("cannot bypass existing claims [328]", output["error"])

    def test_explicit_wayfinder_ticket_is_not_available_in_drain(self) -> None:
        returncode, output = run_ranker(
            [wayfinder_ticket(329)],
            *DEFAULT_WAYFINDER_ARGUMENTS,
            "--wayfinder-ticket",
            "329",
        )

        self.assertEqual(2, returncode)
        self.assertEqual(
            "an explicit Wayfinder ticket requires next mode",
            output["error"],
        )

    def test_explicit_wayfinder_ticket_does_not_fall_back_when_ineligible(self) -> None:
        selected = wayfinder_ticket(
            331,
            blockerRefs=[330],
        )
        fallback = wayfinder_ticket(332, projectPriority="Critical")

        returncode, output = run_ranker(
            [fallback, selected],
            *DEFAULT_WAYFINDER_ARGUMENTS,
            "--wayfinder-ticket",
            "331",
            mode="next",
        )

        self.assertEqual(2, returncode)
        self.assertIn(
            "selected Wayfinder ticket 331 is ineligible: blocked by ['330']",
            output["error"],
        )

    def test_next_resumes_an_assigned_hitl_wayfinder_claim(self) -> None:
        prototype = wayfinder_ticket(
            321,
            ticket_type="prototype",
            assignees=["chris"],
        )

        returncode, output = run_ranker(
            [prototype],
            *DEFAULT_WAYFINDER_ARGUMENTS,
            mode="next",
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [321],
            [entry["ticket"]["number"] for entry in output["claims"]],
        )
        self.assertEqual("resume-wayfind", output["claims"][0]["action"])

    def test_resumes_terminal_wayfinder_reconciliation_after_closure(self) -> None:
        interrupted = wayfinder_ticket(
            322,
            assignees=["chris"],
            state="CLOSED",
            projectStatus="Done",
            parentIssue={
                "number": 1,
                "state": "CLOSED",
                "projectStatus": "Done",
                "labels": ["wayfinder:map"],
            },
            wayfinderReconciliation=wayfinder_reconciliation(322),
        )

        returncode, output = run_ranker(
            [interrupted],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [322],
            [entry["ticket"]["number"] for entry in output["claims"]],
        )
        self.assertEqual(
            "resume-wayfinder-reconciliation",
            output["claims"][0]["action"],
        )

    def test_wayfinder_reconciliation_stays_behind_earlier_claim_classes(self) -> None:
        cleanup = ticket(
            335,
            projectStatus="Todo",
            projectPriority="Low",
            assignees=["chris"],
            replanRequest=replan_request(335),
        )
        implementation = ticket(
            336,
            projectStatus="In progress",
            projectPriority="Low",
            assignees=["chris"],
        )
        reconciliation = wayfinder_ticket(
            337,
            assignees=["chris"],
            state="CLOSED",
            projectStatus="Done",
            projectPriority="Critical",
            wayfinderReconciliation=wayfinder_reconciliation(337),
        )
        planning = ticket(338, assignees=["chris"], implementationPlans=[], projectPriority="High")
        handoff = ticket(339, assignees=["chris"], projectPriority="High")
        wayfind = wayfinder_ticket(340, assignees=["chris"], projectPriority="High")

        returncode, output = run_ranker(
            [reconciliation, implementation, cleanup, planning, handoff, wayfind],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            [
                (336, "resume-implementation"),
                (335, "resume-planning"),
                (338, "resume-planning"),
                (339, "resume-planning-handoff"),
                (340, "resume-wayfind"),
                (337, "resume-wayfinder-reconciliation"),
            ],
            [(entry["ticket"]["number"], entry["action"]) for entry in output["claims"]],
        )

    def test_rejects_a_wayfinder_reconciliation_for_another_project_item(self) -> None:
        interrupted = wayfinder_ticket(
            323,
            assignees=["chris"],
            state="CLOSED",
            projectStatus="Done",
            wayfinderReconciliation=wayfinder_reconciliation(
                323,
                itemId="PVTI_other",
            ),
        )

        returncode, output = run_ranker(
            [interrupted],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertEqual(
            [
                {
                    "number": 323,
                    "reasons": [
                        "ticket 323: Wayfinder reconciliation item identity changed",
                    ],
                },
            ],
            output["blockedPlanningClaims"],
        )

    def test_accepts_an_out_of_scope_wayfinder_reconciliation(self) -> None:
        interrupted = wayfinder_ticket(
            330,
            assignees=["chris"],
            wayfinderReconciliation=wayfinder_reconciliation(
                330,
                disposition="out-of-scope",
            ),
        )

        returncode, output = run_ranker(
            [interrupted],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual(
            "resume-wayfinder-reconciliation",
            output["claims"][0]["action"],
        )

    def test_rejects_an_unknown_wayfinder_reconciliation_disposition(self) -> None:
        interrupted = wayfinder_ticket(
            333,
            assignees=["chris"],
            wayfinderReconciliation=wayfinder_reconciliation(
                333,
                disposition="invalid",
            ),
        )

        returncode, output = run_ranker(
            [interrupted],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertIn(
            "wayfinderReconciliation.disposition must be 'resolved' or 'out-of-scope'",
            output["blockedPlanningClaims"][0]["reasons"][0],
        )

    def test_resumes_wayfinder_with_marker_bound_configuration_renewal(self) -> None:
        interrupted = wayfinder_ticket(
            334, assignees=["chris"], state="CLOSED", projectStatus="Done",
            wayfinderReconciliation=wayfinder_reconciliation(
                334, configurationDigest="sha256:old-config",
                payloadDigest="sha256:marker-334",
                configurationRenewal=configuration_renewal(334),
            ),
        )

        returncode, output = run_ranker([interrupted], *DEFAULT_WAYFINDER_ARGUMENTS)

        self.assertEqual(0, returncode)
        self.assertEqual([], output["blockedPlanningClaims"])
        self.assertEqual("resume-wayfinder-reconciliation", output["claims"][0]["action"])
        marker = output["claims"][0]["ticket"]["wayfinderReconciliation"]
        self.assertEqual("sha256:old-config", marker["configurationDigest"])
        self.assertEqual(configuration_renewal(334), marker["configurationRenewal"])

    def test_rejects_misbound_configuration_renewal(self) -> None:
        for field in (
            "author", "markerCommentId", "markerPermalink", "markerPayloadDigest",
            "originalConfigurationDigest", "configurationDigest",
        ):
            with self.subTest(field=field):
                marker = wayfinder_reconciliation(
                    334, configurationDigest="sha256:old-config",
                    payloadDigest="sha256:marker-334",
                    configurationRenewal=configuration_renewal(334, **{field: "wrong"}),
                )
                interrupted = wayfinder_ticket(
                    334, assignees=["chris"], wayfinderReconciliation=marker,
                )
                returncode, output = run_ranker(
                    [interrupted], *DEFAULT_WAYFINDER_ARGUMENTS,
                )
                self.assertEqual(0, returncode)
                self.assertEqual([], output["claims"])
                self.assertEqual(334, output["blockedPlanningClaims"][0]["number"])
                self.assertIn(
                    f"configurationRenewal.{field} does not match",
                    output["blockedPlanningClaims"][0]["reasons"][0],
                )

    def test_rejects_incomplete_configuration_renewal(self) -> None:
        variants = [None, True, [], {}]
        for field in configuration_renewal(334):
            missing = configuration_renewal(334)
            del missing[field]
            variants.extend((missing, configuration_renewal(334, **{field: ""})))
        for renewal in variants:
            with self.subTest(renewal=renewal):
                interrupted = wayfinder_ticket(
                    334, assignees=["chris"],
                    wayfinderReconciliation=wayfinder_reconciliation(
                        334, payloadDigest="sha256:marker-334",
                        configurationRenewal=renewal,
                    ),
                )
                returncode, output = run_ranker(
                    [interrupted], *DEFAULT_WAYFINDER_ARGUMENTS,
                )
                self.assertEqual(0, returncode)
                self.assertEqual([], output["claims"])
                self.assertEqual(334, output["blockedPlanningClaims"][0]["number"])

    def test_configuration_renewal_requires_fresh_marker_payload_digest(self) -> None:
        interrupted = wayfinder_ticket(
            334, assignees=["chris"],
            wayfinderReconciliation=wayfinder_reconciliation(
                334, configurationDigest="sha256:old-config",
                configurationRenewal=configuration_renewal(334),
            ),
        )
        returncode, output = run_ranker([interrupted], *DEFAULT_WAYFINDER_ARGUMENTS)
        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertIn(
            "wayfinderReconciliation.payloadDigest",
            output["blockedPlanningClaims"][0]["reasons"][0],
        )

    def test_latest_renewal_retains_original_marker_after_repeated_renames(self) -> None:
        interrupted = wayfinder_ticket(
            334, assignees=["chris"], state="CLOSED", projectStatus="Done",
            wayfinderReconciliation=wayfinder_reconciliation(
                334, configurationDigest="sha256:old-config",
                payloadDigest="sha256:marker-334",
                configurationRenewal=configuration_renewal(
                    334, commentId="IC_second_renewal",
                    permalink="https://github.com/acme/repo/issues/334#issuecomment-renewal-2",
                    configurationDigest="sha256:second-renamed-config",
                ),
            ),
        )
        for _ in range(2):
            returncode, output = run_ranker(
                [interrupted], *DEFAULT_WAYFINDER_ARGUMENTS,
                "--configuration-digest", "sha256:second-renamed-config",
            )
            self.assertEqual(0, returncode)
            self.assertEqual([], output["blockedPlanningClaims"])
            self.assertEqual("resume-wayfinder-reconciliation", output["claims"][0]["action"])
            marker = output["claims"][0]["ticket"]["wayfinderReconciliation"]
            self.assertEqual("sha256:old-config", marker["configurationDigest"])

    def test_configuration_renewal_does_not_authorize_backlog_parent(self) -> None:
        interrupted = wayfinder_ticket(
            334, assignees=["chris"],
            wayfinderReconciliation=wayfinder_reconciliation(
                334, configurationDigest="sha256:old-config",
                payloadDigest="sha256:marker-334",
                configurationRenewal=configuration_renewal(334),
            ),
        )
        interrupted["parentIssue"]["projectStatus"] = "Backlog"
        returncode, output = run_ranker([interrupted], *DEFAULT_WAYFINDER_ARGUMENTS)
        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertIn(
            "Wayfinder map parent is not in an authorized Project status",
            output["blockedPlanningClaims"][0]["reasons"][0],
        )

    def test_blocks_a_wayfinder_reconciliation_from_stale_configuration(self) -> None:
        interrupted = wayfinder_ticket(
            334,
            assignees=["chris"],
            state="CLOSED",
            projectStatus="Done",
            wayfinderReconciliation=wayfinder_reconciliation(
                334,
                configurationDigest="sha256:stale-config",
            ),
        )

        returncode, output = run_ranker(
            [interrupted],
            *DEFAULT_WAYFINDER_ARGUMENTS,
        )

        self.assertEqual(0, returncode)
        self.assertEqual([], output["claims"])
        self.assertEqual(
            [
                {
                    "number": 334,
                    "reasons": [
                        "ticket 334: Wayfinder reconciliation configuration changed",
                    ],
                },
            ],
            output["blockedPlanningClaims"],
        )


if __name__ == "__main__":
    unittest.main()
