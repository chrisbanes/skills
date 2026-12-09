#!/usr/bin/env python3
"""Validate and rank normalized tracker items."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal, TypedDict, Union, cast


class InputError(ValueError):
    """Raised when a normalized query violates the queue contract."""


ExecutionAction = Literal[
    "resume-pr", "resume-implementation", "resume-planning-handoff", "resume-planning", "plan"
]
WayfinderAction = Literal["resume-wayfinder-reconciliation", "resume-wayfind", "wayfind"]
ResumeAction = Union[ExecutionAction, WayfinderAction]
Role = Literal["human", "human-epic", "triage"]
RoleAction = Literal["perform-human-work", "triage"]
ResolutionMode = Literal["afk", "hitl"]
Action = Union[ResumeAction, RoleAction, Literal["stop-preserve", "claim"]]


class TicketEvidence(TypedDict, total=False):
    scopeParent: bool
    implementationPlan: Any
    implementationPlans: Any
    replanRequest: Any
    parentIssue: Any
    wayfinderReconciliation: Any
    wayfinderTaskMode: Any
    wayfinderAfkEvidence: Any


class TicketPayload(TicketEvidence):
    """Validated envelope with original values retained for controller readback."""

    number: int
    state: Any
    itemId: str
    parked: bool
    projectStatus: str
    projectPriority: str | None
    projectPosition: Any
    labels: Any
    assignees: Any
    blockerRefs: Any
    openDescendants: Any
    openPullRequests: Any


class PullRequestFlags(TypedDict, total=False):
    linksIssue: bool
    verifiedPartial: bool


class PullRequest(PullRequestFlags):
    url: str
    closesIssue: bool


class ExecutionPullRequest(PullRequest):
    author: str
    headSha: str
    baseRepository: str
    baseRefName: str


@dataclass(frozen=True)
class Ticket:
    state: str
    status: str
    scope_parent: bool
    assignees: list[str]
    labels: list[str]
    blockers: list[str]
    open_descendants: list[str]
    pull_requests: list[PullRequest]
    position: float
    priority_rank: int
    errors: list[str]
    exclusions: list[str]


class RankedTicket(TypedDict):
    ticket: TicketPayload
    priorityRank: int
    projectPosition: float
    errors: list[str]
    exclusions: list[str]


class Contender(RankedTicket):
    assignedToCurrentUser: bool
    activeClaim: bool
    preservedReplan: bool
    resumeAction: ResumeAction
    resolutionMode: ResolutionMode


class WayfinderAnalysis(Contender):
    wayfinderType: str


class RoleAnalysis(RankedTicket):
    role: Role | None
    action: RoleAction | None
    blockerReasons: list[str]


class ActionEntry(TypedDict):
    ticket: TicketPayload
    action: Action


class StoppedItem(ActionEntry):
    reasons: list[str]


class ParkedItem(TypedDict):
    ticket: TicketPayload
    role: Role | None
    reasons: list[str]


class WayfinderHitl(TypedDict):
    ticket: TicketPayload
    action: Literal["resolve-wayfinder-hitl", "resume-wayfinder-hitl"]
    type: str


class RejectedTicket(TypedDict):
    number: Any
    reasons: list[str]


@dataclass(frozen=True)
class ClaimMarker:
    field: Literal["status", "label"]
    value: str
    requires_assignment: bool


class WayfinderOutput(TypedDict, total=False):
    wayfinderHumanFrontier: list[WayfinderHitl]
    wayfinderClaimedHitl: list[WayfinderHitl]
    selectedWayfinderTicket: int


class RankOutput(WayfinderOutput):
    claimLimit: int
    stoppedItems: list[StoppedItem]
    blockedClaims: list[RejectedTicket]
    blockedPlanningClaims: list[RejectedTicket]
    claims: list[ActionEntry]
    candidates: list[ActionEntry]
    triageCandidates: list[ActionEntry]
    readyEpics: list[object]
    humanActions: list[ActionEntry]
    parkedBlocked: list[ParkedItem]
    excluded: list[RejectedTicket]


IMPLEMENTATION_ACTIONS: set[ResumeAction] = {"resume-pr", "resume-implementation"}
AGENT_WORK_LABEL = "ready-for-agent"
CANDIDATE_ACTION_RANK: dict[ResumeAction, int] = {
    "resume-pr": 0,
    "resume-implementation": 1,
    "plan": 2,
    "wayfind": 2,
}
CANDIDATE_OUTPUT_ACTIONS: dict[ResumeAction, Action] = {"resume-implementation": "claim"}


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate claims and rank eligible normalized tracker items.",
    )
    parser.add_argument(
        "--mode",
        required=True,
        choices=("next", "drain"),
        help="Invocation mode; next may select HITL Wayfinder work, drain may not.",
    )
    parser.add_argument(
        "--wayfinder-ticket",
        type=int,
        help="Explicit Wayfinder child number selected by the user in next mode.",
    )
    parser.add_argument(
        "--current-user",
        required=True,
        help="Authenticated runner identity used to detect resumable claims.",
    )
    parser.add_argument(
        "--repository",
        required=True,
        help="Configured owner/repository targeted by resumable pull requests.",
    )
    parser.add_argument(
        "--configuration-digest",
        required=True,
        help="Effective binding identity: committed override digest or runtime fingerprint.",
    )
    parser.add_argument(
        "--base-branch",
        required=True,
        help="Configured base branch targeted by resumable pull requests.",
    )
    parser.add_argument(
        "--issue-closure",
        choices=("closing-keyword", "close-after-merge"),
        default="closing-keyword",
        help="Configured issue-closure policy for identifying linked pull requests.",
    )
    parser.add_argument(
        "--planning-status",
        default="Todo",
        help="Configured GitHub Project status display name that queues planning.",
    )
    parser.add_argument(
        "--in-progress-status",
        default="In progress",
        help="Configured GitHub Project status display name that marks an item active.",
    )
    parser.add_argument(
        "--candidate-order",
        choices=("action-priority", "scope-position"),
        default="action-priority",
        help="Order new candidates by action/priority or binding-supplied scope position.",
    )
    parser.add_argument(
        "--claim-marker",
        required=True,
        help='Binding JSON: exactly one status or label, plus requiresAssignment boolean.',
    )
    parser.add_argument(
        "--done-status",
        default="Done",
        help="Configured terminal Project status allowed for recorded Wayfinder recovery.",
    )
    parser.add_argument(
        "--agent-work-label",
        default=AGENT_WORK_LABEL,
        help="Resolved human-applied label authorizing agent work.",
    )
    parser.add_argument(
        "--needs-triage-label",
        default="needs-triage",
        help="Configured issue label that queues an unblocked Todo item for triage.",
    )
    parser.add_argument(
        "--epic-label",
        required=True,
        help="Configured issue label that identifies a non-implementation parent.",
    )
    parser.add_argument(
        "--human-work-label",
        required=True,
        help="Configured issue label that identifies work a human must perform.",
    )
    parser.add_argument(
        "--wayfinder-map-label",
        help="Configured label for an open Wayfinder map parent.",
    )
    parser.add_argument(
        "--wayfinder-research-label",
        help="Configured label for an AFK Wayfinder research ticket.",
    )
    parser.add_argument(
        "--wayfinder-prototype-label",
        help="Configured label for a HITL Wayfinder prototype ticket.",
    )
    parser.add_argument(
        "--wayfinder-grilling-label",
        help="Configured label for a HITL Wayfinder grilling ticket.",
    )
    parser.add_argument(
        "--wayfinder-task-label",
        help="Configured label for an AFK-or-HITL Wayfinder task ticket.",
    )
    parser.add_argument(
        "--priority",
        action="append",
        dest="priorities",
        default=[],
        help="Project priority display name in descending order. Repeat for each rank.",
    )
    parser.add_argument(
        "--max-claims",
        type=int,
        default=1,
        help="Positive implementation-claim limit established by the controller.",
    )
    return parser.parse_args(argv)


def configured_wayfinder_labels(args: argparse.Namespace) -> dict[str, str] | None:
    labels = {
        "map": args.wayfinder_map_label,
        "research": args.wayfinder_research_label,
        "prototype": args.wayfinder_prototype_label,
        "grilling": args.wayfinder_grilling_label,
        "task": args.wayfinder_task_label,
    }
    supplied = [name for name, label in labels.items() if label is not None]
    if not supplied:
        return None
    if len(supplied) != len(labels):
        missing = sorted(name for name, label in labels.items() if label is None)
        raise InputError(
            "Wayfinder labels must be configured together; missing "
            + ", ".join(missing),
        )
    if any(not isinstance(label, str) or not label.strip() for label in labels.values()):
        raise InputError("Wayfinder labels must be non-empty strings")
    if len(set(labels.values())) != len(labels):
        raise InputError("Wayfinder labels must be unique")
    return labels


def string_values(values: Any, field: str, number: Any) -> list[str]:
    if not isinstance(values, list):
        raise InputError(f"ticket {number}: {field} must be an array")
    if any(
        isinstance(value, bool)
        or not isinstance(value, (str, int))
        or value == ""
        for value in values
    ):
        raise InputError(
            f"ticket {number}: {field} entries must be strings or integers",
        )
    return [str(value) for value in values]


def assignee_values(values: Any, number: Any) -> list[str]:
    if not isinstance(values, list):
        raise InputError(f"ticket {number}: assignees must be an array")
    result: list[str] = []
    for value in values:
        if isinstance(value, str) and value:
            result.append(value)
            continue
        if isinstance(value, dict):
            login = value.get("login")
            if isinstance(login, str) and login:
                result.append(login)
                continue
        raise InputError(
            f"ticket {number}: assignee entries must contain a non-empty login",
        )
    return result


def nonempty_string(value: Any, field: str, number: Any) -> str:
    if not isinstance(value, str) or not value:
        raise InputError(f"ticket {number}: {field} must be a non-empty string")
    return value


def timestamp(value: Any, field: str, number: Any) -> datetime:
    text = nonempty_string(value, field, number)
    try:
        result = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise InputError(
            f"ticket {number}: {field} must be an ISO 8601 timestamp",
        ) from error
    if result.tzinfo is None:
        raise InputError(f"ticket {number}: {field} must include a timezone")
    return result


def pull_request_values(
    values: Any,
    number: Any,
    *,
    require_execution_fields: bool,
) -> list[PullRequest]:
    if not isinstance(values, list):
        raise InputError(f"ticket {number}: openPullRequests must be an array")
    result: list[PullRequest] = []
    for value in values:
        if not isinstance(value, dict):
            raise InputError(
                f"ticket {number}: openPullRequests entries must be objects",
            )
        pr_number = value.get("number")
        if (
            not isinstance(pr_number, int)
            or isinstance(pr_number, bool)
            or pr_number <= 0
        ):
            raise InputError(
                f"ticket {number}: pull request number must be a positive integer",
            )
        nonempty_string(value.get("url"), "pull request url", number)
        if not isinstance(value.get("closesIssue"), bool):
            raise InputError(
                f"ticket {number}: pull request closesIssue must be a boolean",
            )
        for field in ("linksIssue", "verifiedPartial"):
            if field in value and not isinstance(value[field], bool):
                raise InputError(
                    f"ticket {number}: pull request {field} must be a boolean",
                )
        if not require_execution_fields:
            result.append(cast(PullRequest, value))
            continue
        for field in (
            "author",
            "headRefName",
            "headSha",
            "baseRepository",
            "baseRefName",
        ):
            nonempty_string(value.get(field), f"pull request {field}", number)
        if not isinstance(value.get("isDraft"), bool):
            raise InputError(
                f"ticket {number}: pull request isDraft must be a boolean",
            )
        result.append(cast(ExecutionPullRequest, value))
    return result


def parse_project_position(value: Any, number: Any) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise InputError(f"ticket {number}: projectPosition must be a non-negative number")
    if not math.isfinite(value):
        raise InputError(f"ticket {number}: projectPosition must be finite")
    if value < 0:
        raise InputError(f"ticket {number}: projectPosition must be a non-negative number")
    return float(value)


def project_priority_rank(
    project_priority: str | None,
    priorities: tuple[str, ...],
) -> tuple[int, str | None]:
    if project_priority is not None and project_priority not in priorities:
        return len(priorities), f"unknown project priority {project_priority!r}"
    return (
        priorities.index(project_priority)
        if project_priority is not None
        else len(priorities)
    ), None


def require_ticket_shape(ticket: Any) -> TicketPayload:
    if not isinstance(ticket, dict):
        raise InputError(f"ticket entry must be an object, got {ticket!r}")
    required = {
        "number",
        "title",
        "itemRef",
        "state",
        "itemId",
        "parked",
        "projectStatus",
        "projectPriority",
        "projectPosition",
        "labels",
        "assignees",
        "blockerRefs",
        "openDescendants",
        "openPullRequests",
    }
    missing = sorted(required - ticket.keys())
    if missing:
        raise InputError(f"ticket {ticket.get('number', '?')}: missing {', '.join(missing)}")
    if "implementationPlan" not in ticket and "implementationPlans" not in ticket:
        raise InputError(
            f"ticket {ticket.get('number', '?')}: missing implementationPlans",
        )
    number = ticket["number"]
    if type(number) is not int or number <= 0:
        raise InputError(f"ticket {number!r}: number must be a positive integer")
    if not isinstance(ticket["title"], str) or not isinstance(ticket["itemRef"], str):
        raise InputError(f"ticket {number}: title and itemRef must be strings")
    if not isinstance(ticket["itemId"], str) or not ticket["itemId"]:
        raise InputError(f"ticket {number}: itemId must be a non-empty string")
    if not isinstance(ticket["projectStatus"], str) or not ticket["projectStatus"]:
        raise InputError(f"ticket {number}: projectStatus must be a non-empty string")
    if not isinstance(ticket["parked"], bool):
        raise InputError(f"ticket {number}: parked must be a boolean")
    if "scopeParent" in ticket and not isinstance(ticket["scopeParent"], bool):
        raise InputError(f"ticket {number}: scopeParent must be a boolean")
    project_priority = ticket["projectPriority"]
    if project_priority is not None and (
        not isinstance(project_priority, str) or not project_priority
    ):
        raise InputError(f"ticket {number}: projectPriority must be a string or null")
    return cast(TicketPayload, ticket)


def has_current_user_assignment(ticket: Any, current_user: str) -> bool:
    if not isinstance(ticket, dict):
        return False
    assignees = ticket.get("assignees")
    if not isinstance(assignees, list):
        return False
    return any(
        assignee == current_user
        or isinstance(assignee, dict)
        and assignee.get("login") == current_user
        for assignee in assignees
    )


def parse_claim_marker(value: str) -> ClaimMarker:
    try:
        marker = json.loads(value)
    except json.JSONDecodeError as error:
        raise InputError("claim marker must be a JSON object") from error
    target = marker.get("status", marker.get("label")) if isinstance(marker, dict) else None
    if (
        not isinstance(marker, dict)
        or set(marker) not in ({"status", "requiresAssignment"}, {"label", "requiresAssignment"})
        or not isinstance(marker["requiresAssignment"], bool)
        or not isinstance(target, str)
        or not target.strip()
    ):
        raise InputError("claim marker requires exactly one non-empty status or label and requiresAssignment boolean")
    return ClaimMarker("status" if "status" in marker else "label", target, marker["requiresAssignment"])


def matches_claim_marker(ticket: Mapping[str, Any], marker: ClaimMarker) -> bool:
    if marker.field == "status":
        return ticket.get("projectStatus") == marker.value
    labels = ticket.get("labels")
    return isinstance(labels, list) and marker.value in labels


def is_active_claim(ticket: Mapping[str, Any], marker: ClaimMarker, current_user: str) -> bool:
    return matches_claim_marker(ticket, marker) and (
        not marker.requires_assignment
        or has_current_user_assignment(ticket, current_user)
    )


def matches_issue_policy(
    pull_request: PullRequest, issue_closure: str, *, retained_claim: bool,
) -> bool:
    return pull_request.get("closesIssue") is True or (
        pull_request.get("linksIssue") is True
        and (
            issue_closure == "close-after-merge"
            or (retained_claim and pull_request.get("verifiedPartial") is True)
        )
    )


def parse_replan_request(value: Any, number: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InputError(f"ticket {number}: replanRequest must be an object")
    result: dict[str, Any] = {
        field: nonempty_string(
            value.get(field),
            f"replanRequest.{field}",
            number,
        )
        for field in (
            "commentId",
            "permalink",
            "author",
            "disposition",
            "previousPlanPermalink",
            "previousPlanDigest",
            "baseSha",
        )
    }
    result["createdAt"] = timestamp(
        value.get("createdAt"),
        "replanRequest.createdAt",
        number,
    )
    for field in ("implementationHeadSha", "pullRequestUrl"):
        optional = value.get(field)
        if optional is not None and (not isinstance(optional, str) or not optional):
            raise InputError(
                f"ticket {number}: replanRequest.{field} "
                "must be a non-empty string or null",
            )
        result[field] = optional
    if result["disposition"] not in ("autonomous-replan", "human-required"):
        raise InputError(
            f"ticket {number}: replanRequest.disposition must be "
            "'autonomous-replan' or 'human-required'",
        )
    return result


def parse_implementation_plan_chain(
    ticket: TicketPayload,
    number: Any,
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    values = ticket.get("implementationPlans")
    if values is None:
        legacy = ticket.get("implementationPlan")
        if legacy is None:
            return [], None
        if not isinstance(legacy, dict):
            raise InputError(
                f"ticket {number}: implementationPlan must be an object or null",
            )
        values = [
            {
                **legacy,
                "markerVersion": 1,
                "revision": 1,
                "supersedes": None,
                "replanRequest": None,
                "publishedAt": legacy.get("updatedAt"),
                "isMinimized": False,
            },
        ]
    if not isinstance(values, list):
        raise InputError(f"ticket {number}: implementationPlans must be an array")

    plans: list[dict[str, Any]] = []
    for value in values:
        if not isinstance(value, dict):
            raise InputError(
                f"ticket {number}: implementationPlans entries must be objects",
            )
        plan = dict(value)
        for field in (
            "commentId",
            "permalink",
            "author",
            "digest",
            "plannedBranch",
            "plannedSha",
        ):
            nonempty_string(plan.get(field), f"implementationPlan.{field}", number)
        created_at = timestamp(
            plan.get("createdAt"),
            "implementationPlan.createdAt",
            number,
        )
        published_at = timestamp(
            plan.get("publishedAt"),
            "implementationPlan.publishedAt",
            number,
        )
        updated_at = timestamp(
            plan.get("updatedAt"),
            "implementationPlan.updatedAt",
            number,
        )
        if published_at < created_at or updated_at < published_at:
            raise InputError(
                f"ticket {number}: implementation plan timestamps are out of order",
            )
        marker_version = plan.get("markerVersion")
        revision = plan.get("revision")
        if marker_version not in (1, 2):
            raise InputError(
                f"ticket {number}: implementationPlan.markerVersion must be 1 or 2",
            )
        if (
            not isinstance(revision, int)
            or isinstance(revision, bool)
            or revision <= 0
        ):
            raise InputError(
                f"ticket {number}: implementationPlan.revision "
                "must be a positive integer",
            )
        for field in ("supersedes", "replanRequest"):
            optional = plan.get(field)
            if optional is not None and (
                not isinstance(optional, str) or not optional
            ):
                raise InputError(
                    f"ticket {number}: implementationPlan.{field} "
                    "must be a non-empty string or null",
                )
        if not isinstance(plan.get("isMinimized"), bool):
            raise InputError(
                f"ticket {number}: implementationPlan.isMinimized "
                "must be a boolean",
            )
        if marker_version == 1 and (
            revision != 1
            or plan.get("supersedes") is not None
            or plan.get("replanRequest") is not None
        ):
            raise InputError(
                f"ticket {number}: a v1 implementation plan must be a revision-one root",
            )
        plans.append(plan)

    if not plans:
        return [], None

    permalinks = [plan["permalink"] for plan in plans]
    comment_ids = [plan["commentId"] for plan in plans]
    revisions = [plan["revision"] for plan in plans]
    if len(set(permalinks)) != len(permalinks):
        raise InputError(f"ticket {number}: duplicate implementation plan permalink")
    if len(set(comment_ids)) != len(comment_ids):
        raise InputError(f"ticket {number}: duplicate implementation plan comment ID")
    if len(set(revisions)) != len(revisions):
        raise InputError(f"ticket {number}: duplicate implementation plan revision")

    chain = sorted(plans, key=lambda plan: plan["revision"])
    if (
        chain[0]["supersedes"] is not None
        or any(plan["supersedes"] is None for plan in chain[1:])
    ):
        raise InputError(
            f"ticket {number}: implementation plan chain must have exactly one root",
        )
    if [plan["revision"] for plan in chain] != list(range(1, len(chain) + 1)):
        raise InputError(
            f"ticket {number}: implementation plan revisions must be contiguous",
        )
    for parent, child in zip(chain, chain[1:]):
        if child["supersedes"] == parent["permalink"]:
            continue
        if child["supersedes"] not in permalinks:
            raise InputError(
                f"ticket {number}: implementation plan revision "
                f"{child['revision']} has a missing predecessor",
            )
        raise InputError(f"ticket {number}: implementation plan chain forks")
    active = chain[-1]
    if active["isMinimized"]:
        raise InputError(
            f"ticket {number}: active implementation plan is minimized",
        )
    return plans, active


def parse_ticket(
    ticket: TicketPayload,
    priorities: tuple[str, ...],
    *,
    require_execution_pr_fields: bool,
) -> Ticket:
    number = ticket["number"]
    priority_rank, priority_error = project_priority_rank(
        ticket["projectPriority"],
        priorities,
    )
    return Ticket(
        state=str(ticket["state"]).upper(),
        status=ticket["projectStatus"],
        scope_parent=ticket.get("scopeParent") is True,
        assignees=assignee_values(ticket["assignees"], number),
        labels=string_values(ticket["labels"], "labels", number),
        blockers=string_values(ticket["blockerRefs"], "blockerRefs", number),
        open_descendants=string_values(
            ticket["openDescendants"],
            "openDescendants",
            number,
        ),
        pull_requests=pull_request_values(
            ticket["openPullRequests"],
            number,
            require_execution_fields=require_execution_pr_fields,
        ),
        position=parse_project_position(
            ticket["projectPosition"],
            number,
        ),
        priority_rank=priority_rank,
        errors=[priority_error] if priority_error is not None else [],
        exclusions=["item is parked"] if ticket["parked"] else [],
    )


def analyze_ticket(
    ticket: TicketPayload,
    *,
    agent_work_label: str,
    current_user: str,
    planning_status: str,
    claim_marker: ClaimMarker,
    needs_triage_label: str,
    human_work_label: str,
    epic_label: str,
    priorities: tuple[str, ...],
    repository: str,
    base_branch: str,
    issue_closure: str,
) -> Contender:
    number = ticket["number"]
    common = parse_ticket(
        ticket,
        priorities,
        require_execution_pr_fields=True,
    )
    assignees = common.assignees
    labels = common.labels
    blockers = common.blockers
    open_descendants = common.open_descendants
    pull_requests = cast(list[ExecutionPullRequest], common.pull_requests)
    project_status = common.status
    assigned_to_current_user = current_user in assignees
    marker_matches = matches_claim_marker(ticket, claim_marker)
    active_claim = marker_matches and (not claim_marker.requires_assignment or assigned_to_current_user)
    errors = common.errors
    exclusions = common.exclusions
    if agent_work_label not in labels:
        exclusions.append(f"missing {agent_work_label} label")
    if human_work_label in labels or needs_triage_label in labels:
        exclusions.append("conflicting execution role labels")
    if epic_label in labels or common.scope_parent:
        exclusions.append("epic cannot be ready for agent implementation")

    implementation_plans, implementation_plan = parse_implementation_plan_chain(
        ticket,
        number,
    )
    ticket = {
        **ticket,
        "implementationPlan": implementation_plan,
        "implementationPlans": implementation_plans,
    }
    plan_is_usable = False
    if implementation_plan is not None:
        plan_targets_base = implementation_plan["plannedBranch"] == base_branch
        plan_authored_by_runner = implementation_plan["author"] == current_user
        if not plan_targets_base and (project_status != planning_status or marker_matches):
            exclusions.append(
                "implementation plan targets "
                f"{implementation_plan['plannedBranch']!r}, expected {base_branch!r}",
            )
        if not plan_authored_by_runner:
            exclusions.append(
                "implementation plan author "
                f"{implementation_plan['author']!r} does not match "
                f"current user {current_user!r}",
            )
        plan_is_usable = plan_targets_base and plan_authored_by_runner
        foreign_plan_authors = sorted(
            {
                plan["author"]
                for plan in implementation_plans
                if plan["author"] != current_user
            },
        )
        if foreign_plan_authors and plan_authored_by_runner:
            exclusions.append(
                "implementation plan history authors "
                f"{foreign_plan_authors} do not match current user {current_user!r}",
            )
    if (project_status != planning_status or marker_matches) and implementation_plan is None:
        exclusions.append("missing current implementation plan")

    replan_request = (
        parse_replan_request(ticket.get("replanRequest"), number)
        if ticket.get("replanRequest") is not None
        else None
    )
    prior_plan = None
    if replan_request is not None:
        prior_plan = next(
            (
                plan for plan in implementation_plans
                if (
                    plan["permalink"] == replan_request["previousPlanPermalink"]
                    and plan["digest"] == replan_request["previousPlanDigest"]
                )
            ),
            None,
        )
    valid_autonomous_replan_report = (
        replan_request is not None
        and prior_plan is not None
        and replan_request["author"] == current_user
        and replan_request["disposition"] == "autonomous-replan"
    )
    own_pull_requests = [
        pull_request for pull_request in pull_requests
        if pull_request["author"] == current_user
    ]
    own_linked_pull_requests = [
        pull_request for pull_request in own_pull_requests
        if matches_issue_policy(
            pull_request, issue_closure, retained_claim=assigned_to_current_user or active_claim,
        )
    ]
    retained_pr_matches_report = (
        replan_request is not None
        and (
            (
                replan_request["pullRequestUrl"] is None
                and not own_linked_pull_requests
            )
            or (
                len(own_linked_pull_requests) == 1
                and replan_request["pullRequestUrl"]
                == own_linked_pull_requests[0]["url"]
                and replan_request["implementationHeadSha"]
                == own_linked_pull_requests[0]["headSha"]
            )
        )
    )
    if (
        project_status == planning_status
        and not marker_matches
        and assigned_to_current_user
        and (replan_request is not None or bool(own_linked_pull_requests))
    ):
        if not valid_autonomous_replan_report:
            exclusions.append(f"{planning_status} requeue lacks a verified replan report")
        elif not retained_pr_matches_report:
            exclusions.append(f"{planning_status} requeue lacks verified retained PR evidence")
    if valid_autonomous_replan_report:
        assert prior_plan is not None and replan_request is not None
        replan_revisions = [
            plan for plan in implementation_plans
            if plan["revision"] > prior_plan["revision"]
        ]
        plan_is_usable = bool(replan_revisions) and plan_is_usable
        if not replan_revisions and (project_status != planning_status or marker_matches):
            exclusions.append("implementation plan awaits a verified replan revision")
        revision = min(replan_revisions, key=lambda plan: plan["revision"], default=None)
        report_link = replan_request["permalink"]
        if revision is not None and (
            revision["replanRequest"] != report_link
            or any(plan["replanRequest"] not in (None, report_link) for plan in replan_revisions)
        ):
            exclusions.append("active plan revision does not link the verified replan report")

    if common.state != "OPEN":
        exclusions.append("not open")
    if project_status != planning_status and not marker_matches:
        errors.append(
            "expected project status "
            f"{planning_status!r} or the binding claim marker, "
            f"found {project_status!r}",
        )
    if blockers:
        exclusions.append(f"blocked by {blockers}")
    if open_descendants:
        exclusions.append(f"open descendants {open_descendants}")
    other_assignees = [assignee for assignee in assignees if assignee != current_user]
    if other_assignees:
        exclusions.append(f"assigned to {other_assignees}")
    if marker_matches and claim_marker.requires_assignment and not assignees:
        exclusions.append("claim marker without an assignee")

    wrong_target_pull_requests = [
        pull_request for pull_request in own_linked_pull_requests
        if (
            pull_request["baseRepository"].casefold() != repository.casefold()
            or pull_request["baseRefName"] != base_branch
        )
    ]
    resumable_pull_requests = [
        pull_request for pull_request in own_linked_pull_requests
        if (
            pull_request["baseRepository"].casefold() == repository.casefold()
            and pull_request["baseRefName"] == base_branch
        )
    ]
    own_unlinked_pull_requests = [
        pull_request for pull_request in own_pull_requests
        if not matches_issue_policy(
            pull_request, issue_closure, retained_claim=assigned_to_current_user or active_claim,
        )
    ]
    other_pull_requests = [
        pull_request for pull_request in pull_requests
        if pull_request["author"] != current_user
    ]
    if other_pull_requests:
        exclusions.append(
            "has implementation PRs by other users "
            f"{[pull_request['url'] for pull_request in other_pull_requests]}",
        )
    for pull_request in own_unlinked_pull_requests:
        exclusions.append(
            (
                "current user's PR does not close the issue "
                if issue_closure == "closing-keyword"
                else "current user's PR does not link the issue "
            ) + pull_request["url"],
        )
    for pull_request in wrong_target_pull_requests:
        exclusions.append(
            "current user's PR targets "
            f"{pull_request['baseRepository']}:{pull_request['baseRefName']}, "
            f"expected {repository}:{base_branch}",
        )
    if len(pull_requests) > 1:
        errors.append(
            "multiple open implementation PRs "
            f"{[pull_request['url'] for pull_request in pull_requests]}",
        )

    action: ExecutionAction
    if active_claim:
        action = "resume-pr" if resumable_pull_requests else "resume-implementation"
    elif project_status == planning_status:
        if plan_is_usable:
            action = (
                "resume-planning-handoff" if assigned_to_current_user
                else ("resume-pr" if resumable_pull_requests else "resume-implementation")
            )
        else:
            action = "resume-planning" if assigned_to_current_user else "plan"
    else:
        action = "resume-pr" if resumable_pull_requests else "resume-implementation"
    return {
        "ticket": ticket,
        "priorityRank": common.priority_rank,
        "projectPosition": common.position,
        "assignedToCurrentUser": assigned_to_current_user,
        "activeClaim": active_claim,
        "preservedReplan": valid_autonomous_replan_report and retained_pr_matches_report,
        "resumeAction": action,
        "resolutionMode": "afk",
        "errors": errors,
        "exclusions": exclusions,
    }


def analyze_role_ticket(
    ticket: TicketPayload,
    *,
    agent_work_label: str,
    needs_triage_label: str,
    epic_label: str,
    human_work_label: str,
    priorities: tuple[str, ...],
) -> RoleAnalysis:
    common = parse_ticket(
        ticket,
        priorities,
        require_execution_pr_fields=False,
    )
    assignees = common.assignees
    labels = common.labels
    blockers = common.blockers
    open_descendants = common.open_descendants
    pull_requests = common.pull_requests

    errors = common.errors
    exclusions = common.exclusions
    blocker_reasons: list[str] = []
    if common.state != "OPEN":
        exclusions.append("not open")
    is_epic = epic_label in labels or common.scope_parent
    is_agent_work = agent_work_label in labels
    is_human_work = human_work_label in labels
    needs_triage = needs_triage_label in labels
    action_roles = [is_agent_work, is_human_work, needs_triage]
    if sum(action_roles) > 1:
        exclusions.append("conflicting Todo action labels")
    if is_epic and is_agent_work:
        exclusions.append("epic cannot be ready for agent implementation")

    role: Role | None = None
    action: RoleAction | None = None
    if not exclusions:
        if is_human_work:
            role = "human-epic" if is_epic else "human"
            action = "perform-human-work"
        elif needs_triage:
            role = "triage"
            action = "triage"
        elif is_epic:
            exclusions.append("missing next-action role label")
        else:
            exclusions.append("unclassified Todo work")

    if assignees and role not in ("human", "human-epic"):
        exclusions.append(f"assigned to {assignees}")
    if pull_requests and role not in ("human", "human-epic"):
        exclusions.append(
            "has open implementation PRs "
            f"{[pull_request['url'] for pull_request in pull_requests]}",
        )
    if blockers:
        blocker_reasons.append(f"blocked by {blockers}")
    if open_descendants:
        blocker_reasons.append(f"open descendants {open_descendants}")

    return {
        "ticket": ticket,
        "priorityRank": common.priority_rank,
        "projectPosition": common.position,
        "role": role,
        "action": action,
        "blockerReasons": blocker_reasons,
        "errors": errors,
        "exclusions": exclusions,
    }


def parse_wayfinder_parent(
    ticket: TicketPayload,
    *,
    map_label: str,
    authorized_statuses: tuple[str, ...],
    allow_closed: bool = False,
) -> int:
    number = ticket["number"]
    parent = ticket.get("parentIssue")
    if not isinstance(parent, dict):
        raise InputError(f"ticket {number}: missing Wayfinder map parent")
    parent_number = parent.get("number")
    if (
        not isinstance(parent_number, int)
        or isinstance(parent_number, bool)
        or parent_number <= 0
    ):
        raise InputError(f"ticket {number}: parent issue number must be a positive integer")
    parent_state = parent.get("state")
    parent_labels = string_values(
        parent.get("labels"),
        "parentIssue.labels",
        number,
    )
    accepted_states = {"OPEN", "CLOSED"} if allow_closed else {"OPEN"}
    if (
        str(parent_state).upper() not in accepted_states
        or map_label not in parent_labels
    ):
        raise InputError("parent is not an open Wayfinder map")
    if parent.get("projectStatus") not in authorized_statuses:
        raise InputError("Wayfinder map parent is not in an authorized Project status")
    return parent_number


def parse_wayfinder_reconciliation(
    value: Any,
    *,
    number: int,
    current_user: str,
    item_id: str,
    configuration_digest: str,
) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise InputError(
            f"ticket {number}: wayfinderReconciliation must be an object or null",
        )
    marker_version = value.get("markerVersion")
    if marker_version != 1 or isinstance(marker_version, bool):
        raise InputError(
            f"ticket {number}: wayfinderReconciliation.markerVersion must be 1",
        )
    result: dict[str, Any] = {
        field: nonempty_string(
            value.get(field),
            f"wayfinderReconciliation.{field}",
            number,
        )
        for field in (
            "commentId",
            "permalink",
            "author",
            "disposition",
            "itemId",
            "outcomePermalink",
            "configurationDigest",
            "planDigest",
        )
    }
    result["markerVersion"] = marker_version
    result["createdAt"] = timestamp(
        value.get("createdAt"),
        "wayfinderReconciliation.createdAt",
        number,
    )
    map_number = value.get("mapNumber")
    if (
        not isinstance(map_number, int)
        or isinstance(map_number, bool)
        or map_number <= 0
    ):
        raise InputError(
            f"ticket {number}: wayfinderReconciliation.mapNumber "
            "must be a positive integer",
        )
    result["mapNumber"] = map_number
    if result["disposition"] not in ("resolved", "out-of-scope"):
        raise InputError(
            f"ticket {number}: wayfinderReconciliation.disposition must be "
            "'resolved' or 'out-of-scope'",
        )
    if result["author"] != current_user:
        raise InputError(
            f"ticket {number}: Wayfinder reconciliation marker is not runner-authored",
        )
    if result["itemId"] != item_id:
        raise InputError(
            f"ticket {number}: Wayfinder reconciliation item identity changed",
        )
    if "configurationRenewal" in value:
        # The controller verifies committed equivalence and publication first;
        # this boundary only validates the normalized evidence's exact binding.
        raw_renewal = value["configurationRenewal"]
        if not isinstance(raw_renewal, dict):
            raise InputError(
                f"ticket {number}: configurationRenewal must be an object",
            )
        renewal = {
            field: nonempty_string(
                raw_renewal.get(field), f"configurationRenewal.{field}", number,
            )
            for field in (
                "commentId", "permalink", "author", "markerCommentId",
                "markerPermalink", "markerPayloadDigest",
                "originalConfigurationDigest", "configurationDigest",
            )
        }
        payload_digest = nonempty_string(
            value.get("payloadDigest"), "wayfinderReconciliation.payloadDigest", number,
        )
        expected = {
            "author": current_user,
            "markerCommentId": result["commentId"],
            "markerPermalink": result["permalink"],
            "markerPayloadDigest": payload_digest,
            "originalConfigurationDigest": result["configurationDigest"],
            "configurationDigest": configuration_digest,
        }
        for field, expected_value in expected.items():
            if renewal[field] != expected_value:
                raise InputError(
                    f"ticket {number}: configurationRenewal.{field} does not match",
                )
        result["payloadDigest"] = payload_digest
        result["configurationRenewal"] = renewal
    elif result["configurationDigest"] != configuration_digest:
        raise InputError(
            f"ticket {number}: Wayfinder reconciliation configuration changed",
        )
    return result


def analyze_wayfinder_ticket(
    ticket: TicketPayload,
    *,
    agent_work_label: str,
    current_user: str,
    planning_status: str,
    recovery_statuses: tuple[str, ...],
    priorities: tuple[str, ...],
    configuration_digest: str,
    wayfinder_map_label: str,
    wayfinder_child_labels: dict[str, str],
) -> WayfinderAnalysis:
    number = ticket["number"]
    common = parse_ticket(
        ticket,
        priorities,
        require_execution_pr_fields=False,
    )
    assignees = common.assignees
    labels = common.labels
    blockers = common.blockers
    open_descendants = common.open_descendants
    pull_requests = common.pull_requests
    errors = common.errors
    exclusions = common.exclusions

    if agent_work_label not in labels:
        exclusions.append(f"missing {agent_work_label} label")

    reconciliation = parse_wayfinder_reconciliation(
        ticket.get("wayfinderReconciliation"),
        number=number,
        current_user=current_user,
        item_id=ticket["itemId"],
        configuration_digest=configuration_digest,
    )

    types = [
        ticket_type
        for ticket_type, label in wayfinder_child_labels.items()
        if label in labels
    ]
    if len(types) != 1:
        raise InputError("expected exactly one Wayfinder type label")
    ticket_type = types[0]
    parent_number = parse_wayfinder_parent(
        ticket,
        map_label=wayfinder_map_label,
        authorized_statuses=recovery_statuses,
        allow_closed=reconciliation is not None,
    )

    assigned_to_current_user = current_user in assignees
    if reconciliation is not None:
        if common.status not in recovery_statuses:
            exclusions.append("not in an authorized Wayfinder recovery status")
        if reconciliation["mapNumber"] != parent_number:
            raise InputError(
                f"ticket {number}: Wayfinder reconciliation map does not match parent",
            )
        if not assigned_to_current_user or len(assignees) != 1:
            exclusions.append(
                "Wayfinder reconciliation is not assigned only to current user",
            )
        if common.state not in ("OPEN", "CLOSED"):
            exclusions.append("Wayfinder reconciliation issue state is unknown")
        if pull_requests:
            exclusions.append(
                "has open implementation PRs "
                f"{[pull_request['url'] for pull_request in pull_requests]}",
            )
        return {
            "ticket": ticket,
            "priorityRank": common.priority_rank,
            "projectPosition": common.position,
            "assignedToCurrentUser": assigned_to_current_user,
            "activeClaim": False,
            "preservedReplan": False,
            "resumeAction": "resume-wayfinder-reconciliation",
            "wayfinderType": ticket_type,
            "resolutionMode": "afk",
            "errors": errors,
            "exclusions": exclusions,
        }

    if common.status != planning_status:
        exclusions.append(f"not in {planning_status!r}")
    if common.state != "OPEN":
        exclusions.append("not open")
    other_assignees = [assignee for assignee in assignees if assignee != current_user]
    if other_assignees:
        exclusions.append(f"assigned to {other_assignees}")
    if blockers:
        exclusions.append(f"blocked by {blockers}")
    if open_descendants:
        exclusions.append(f"open descendants {open_descendants}")
    if pull_requests:
        exclusions.append(
            "has open implementation PRs "
            f"{[pull_request['url'] for pull_request in pull_requests]}",
        )

    resolution_mode: ResolutionMode = "afk"
    if ticket_type in ("prototype", "grilling"):
        resolution_mode = "hitl"
    elif ticket_type == "task":
        task_mode = ticket.get("wayfinderTaskMode")
        if task_mode in (None, "hitl"):
            resolution_mode = "hitl"
        elif task_mode == "afk":
            evidence = ticket.get("wayfinderAfkEvidence")
            if not isinstance(evidence, str) or not evidence:
                raise InputError(
                    f"ticket {number}: AFK Wayfinder task needs non-empty evidence",
                )
        else:
            raise InputError(
                f"ticket {number}: wayfinderTaskMode must be 'afk', 'hitl', or null",
            )
    elif ticket.get("wayfinderTaskMode") is not None:
        raise InputError(
            f"ticket {number}: wayfinderTaskMode applies only to Wayfinder tasks",
        )

    return {
        "ticket": ticket,
        "priorityRank": common.priority_rank,
        "projectPosition": common.position,
        "assignedToCurrentUser": assigned_to_current_user,
        "activeClaim": False,
        "preservedReplan": False,
        "resumeAction": "resume-wayfind" if assigned_to_current_user else "wayfind",
        "wayfinderType": ticket_type,
        "resolutionMode": resolution_mode,
        "errors": errors,
        "exclusions": exclusions,
    }


def ticket_rank(item: RankedTicket) -> tuple[int, float, int]:
    return (
        item["priorityRank"],
        item["projectPosition"],
        item["ticket"]["number"],
    )


def claim_rank(item: Contender) -> int:
    if item["resumeAction"] in IMPLEMENTATION_ACTIONS:
        return 0
    if item["preservedReplan"]:
        return 1
    if item["resumeAction"] == "resume-wayfinder-reconciliation":
        return 3
    return 2


def assert_postconditions(output: RankOutput, mode: str) -> None:
    implementation_claims = sum(entry["action"] in IMPLEMENTATION_ACTIONS for entry in output["claims"])
    assert implementation_claims + len(output["blockedClaims"]) <= output["claimLimit"]
    assert all(entry["action"] in ("resume-pr", "claim", "plan", "wayfind")
               for entry in output["candidates"])
    assert all(entry["action"] not in ("plan", "wayfind") for entry in output["claims"])
    action_numbers = [
        entry["ticket"]["number"]
        for entry in [
            *output["stoppedItems"], *output["claims"], *output["candidates"],
            *output["triageCandidates"], *output["humanActions"], *output["parkedBlocked"],
            *output.get("wayfinderHumanFrontier", []), *output.get("wayfinderClaimedHitl", []),
        ]
    ]
    assert len(action_numbers) == len(set(action_numbers))
    assert mode == "drain" or not (
        output.get("wayfinderHumanFrontier") or output.get("wayfinderClaimedHitl")
    )
    if "selectedWayfinderTicket" in output:
        assert [
            entry["ticket"]["number"] for entry in [*output["claims"], *output["candidates"]]
        ] == [output["selectedWayfinderTicket"]]


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, list):
            raise InputError("input must be a JSON array")

        claim_marker = parse_claim_marker(args.claim_marker)
        priorities = tuple(args.priorities)
        if any(not priority.strip() for priority in priorities):
            raise InputError("project priorities must be non-empty")
        if len(set(priorities)) != len(priorities):
            raise InputError("project priorities must be unique")
        wayfinder_labels = configured_wayfinder_labels(args)
        wayfinder_child_labels = (
            {
                ticket_type: label
                for ticket_type, label in wayfinder_labels.items()
                if ticket_type != "map"
            }
            if wayfinder_labels is not None
            else {}
        )
        statuses = (
            args.planning_status,
            args.in_progress_status,
            args.done_status,
        )
        if any(not status.strip() for status in statuses):
            raise InputError("project statuses must be non-empty")
        if len(set(statuses)) != len(statuses):
            raise InputError("project statuses must be unique")
        role_labels = (
            args.needs_triage_label,
            args.epic_label,
            args.human_work_label,
            args.agent_work_label,
        )
        if any(not label.strip() for label in role_labels):
            raise InputError("role labels must be non-empty")
        if len(set(role_labels)) != len(role_labels):
            raise InputError("role labels must be unique")
        if wayfinder_labels is not None and (
            set(role_labels) & set(wayfinder_labels.values())
        ):
            raise InputError("Wayfinder labels cannot overlap existing role labels")
        if claim_marker.field == "status" and claim_marker.value in (args.planning_status, args.done_status):
            raise InputError("claim marker status cannot match planning or done status")
        if claim_marker.field == "label" and claim_marker.value in (*role_labels, *(wayfinder_labels or {}).values()):
            raise InputError("claim marker label cannot match a role or Wayfinder label")
        for field in ("current_user", "repository", "configuration_digest", "base_branch"):
            if not getattr(args, field).strip():
                raise InputError(f"--{field.replace('_', '-')} must be a non-empty string")
        if args.wayfinder_ticket is not None:
            if args.wayfinder_ticket <= 0:
                raise InputError("Wayfinder ticket must be a positive integer")
            if args.mode != "next":
                raise InputError("an explicit Wayfinder ticket requires next mode")
            if wayfinder_labels is None:
                raise InputError(
                    "an explicit Wayfinder ticket requires Wayfinder configuration",
                )
        if args.max_claims < 1:
            raise InputError("max claims must be a positive integer")

        seen_numbers: set[int] = set()
        execution_analyses: list[Contender] = []
        wayfinder_analyses: list[WayfinderAnalysis] = []
        role_analyses: list[RoleAnalysis] = []
        stopped_items: list[StoppedItem] = []
        invalid_unclaimed: list[RejectedTicket] = []
        invalid_claimed: list[RejectedTicket] = []
        invalid_planning_claimed: list[RejectedTicket] = []
        for raw_ticket in payload:
            number = raw_ticket.get("number") if isinstance(raw_ticket, dict) else None
            if isinstance(number, int) and not isinstance(number, bool):
                if number in seen_numbers:
                    raise InputError(f"duplicate ticket number {number}")
                seen_numbers.add(number)
            try:
                ticket = require_ticket_shape(raw_ticket)
                labels = ticket["labels"]
                if isinstance(labels, list) and all(isinstance(label, str) for label in labels):
                    human_frontier = (
                        raw_ticket.get("projectStatus") == args.planning_status
                        and not matches_claim_marker(raw_ticket, claim_marker)
                        and args.human_work_label in labels
                    )
                    if args.agent_work_label not in labels and not human_frontier and (
                        is_active_claim(raw_ticket, claim_marker, args.current_user)
                        or has_current_user_assignment(raw_ticket, args.current_user)
                    ):
                        stopped_items.append({
                            "ticket": ticket,
                            "action": "stop-preserve",
                            "reasons": [f"missing {args.agent_work_label} label; human restoration required"],
                        })
                        continue
                has_wayfinder_map_label = (
                    wayfinder_labels is not None
                    and isinstance(labels, list)
                    and wayfinder_labels["map"] in labels
                )
                is_wayfinder = (
                    wayfinder_labels is not None
                    and isinstance(labels, list)
                    and any(
                        label in wayfinder_child_labels.values()
                        for label in labels
                        if isinstance(label, str)
                    )
                )
                if has_wayfinder_map_label:
                    invalid: RejectedTicket = {
                        "number": ticket["number"],
                        "reasons": [
                            (
                                "Wayfinder map cannot carry a child type label"
                                if is_wayfinder
                                else "Wayfinder map is not a child candidate"
                            ),
                        ],
                    }
                    if has_current_user_assignment(
                        ticket,
                        args.current_user,
                    ):
                        invalid_planning_claimed.append(invalid)
                    else:
                        invalid_unclaimed.append(invalid)
                elif is_wayfinder:
                    assert wayfinder_labels is not None
                    if ticket["assignees"] == [] and is_active_claim(
                        ticket, claim_marker, args.current_user,
                    ):
                        raise InputError("Wayfinder child has an active claim marker without an assignee")
                    if isinstance(labels, list) and any(label in labels for label in (
                        args.human_work_label, args.needs_triage_label, args.epic_label,
                    )):
                        raise InputError("conflicting Wayfinder role labels")
                    wayfinder_analyses.append(
                        analyze_wayfinder_ticket(
                            ticket,
                            agent_work_label=args.agent_work_label,
                            current_user=args.current_user,
                            planning_status=args.planning_status,
                            recovery_statuses=(
                                args.planning_status,
                                args.in_progress_status, args.done_status,
                            ),
                            priorities=priorities,
                            configuration_digest=args.configuration_digest,
                            wayfinder_map_label=wayfinder_labels["map"],
                            wayfinder_child_labels=wayfinder_child_labels,
                        ),
                    )
                elif (
                    ticket["projectStatus"] == args.planning_status
                    and not matches_claim_marker(ticket, claim_marker)
                    and isinstance(labels, list)
                    and (ticket.get("scopeParent") is True or any(label in labels for label in (
                        args.needs_triage_label, args.epic_label, args.human_work_label,
                    )))
                ):
                    role_analysis = analyze_role_ticket(
                        ticket,
                        agent_work_label=args.agent_work_label,
                        needs_triage_label=args.needs_triage_label,
                        epic_label=args.epic_label,
                        human_work_label=args.human_work_label,
                        priorities=priorities,
                    )
                    if (
                        has_current_user_assignment(ticket, args.current_user)
                        and (args.human_work_label not in labels or args.agent_work_label in labels)
                    ):
                        invalid_planning_claimed.append({
                            "number": ticket["number"],
                            "reasons": role_analysis["errors"] + role_analysis["exclusions"],
                        })
                    else:
                        role_analyses.append(role_analysis)
                else:
                    execution_analyses.append(
                        analyze_ticket(
                            ticket,
                            agent_work_label=args.agent_work_label,
                            current_user=args.current_user,
                            planning_status=args.planning_status,
                            claim_marker=claim_marker,
                            needs_triage_label=args.needs_triage_label,
                            human_work_label=args.human_work_label,
                            epic_label=args.epic_label,
                            priorities=priorities,
                            repository=args.repository,
                            base_branch=args.base_branch,
                            issue_closure=args.issue_closure,
                        ),
                    )
            except InputError as error:
                number = raw_ticket.get("number", "?") if isinstance(raw_ticket, dict) else "?"
                invalid = {
                    "number": number,
                    "reasons": [str(error)],
                }
                is_human_frontier_item = (
                    isinstance(raw_ticket, dict)
                    and raw_ticket.get("projectStatus") == args.planning_status
                    and not matches_claim_marker(raw_ticket, claim_marker)
                    and isinstance(raw_ticket.get("labels"), list)
                    and args.human_work_label in raw_ticket["labels"]
                    and args.agent_work_label not in raw_ticket["labels"]
                )
                is_wayfinder_claim = (
                    isinstance(raw_ticket, dict)
                    and isinstance(raw_ticket.get("labels"), list)
                    and any(
                        label in wayfinder_child_labels.values()
                        for label in raw_ticket["labels"]
                        if isinstance(label, str)
                    )
                    and has_current_user_assignment(raw_ticket, args.current_user)
                )
                if is_human_frontier_item:
                    invalid_unclaimed.append(invalid)
                elif is_wayfinder_claim:
                    invalid_planning_claimed.append(invalid)
                elif isinstance(raw_ticket, dict) and is_active_claim(
                    raw_ticket, claim_marker, args.current_user,
                ):
                    invalid_claimed.append(invalid)
                elif has_current_user_assignment(raw_ticket, args.current_user):
                    if (
                        isinstance(raw_ticket, dict)
                        and raw_ticket.get("projectStatus")
                        == args.planning_status
                    ):
                        invalid_planning_claimed.append(invalid)
                    else:
                        invalid_claimed.append(invalid)
                else:
                    invalid_unclaimed.append(invalid)

        blocked_claims = invalid_claimed + [
            {
                "number": item["ticket"]["number"],
                "reasons": item["errors"] + item["exclusions"],
            }
            for item in execution_analyses
            if (
                (
                    item["activeClaim"]
                    or item["assignedToCurrentUser"]
                    and item["ticket"]["projectStatus"]
                    != args.planning_status
                )
                and (item["errors"] or item["exclusions"])
            )
        ]
        blocked_planning_claims = invalid_planning_claimed + [
            {
                "number": item["ticket"]["number"],
                "reasons": item["errors"] + item["exclusions"],
            }
            for item in execution_analyses
            if (
                item["assignedToCurrentUser"]
                and not item["activeClaim"]
                and item["ticket"]["projectStatus"]
                == args.planning_status
                and (item["errors"] or item["exclusions"])
            )
        ]
        blocked_planning_claims.extend(
            {
                "number": item["ticket"]["number"],
                "reasons": item["errors"] + item["exclusions"],
            }
            for item in wayfinder_analyses
            if (
                item["assignedToCurrentUser"]
                and (item["errors"] or item["exclusions"])
            )
        )

        eligible = [
            item
            for item in execution_analyses
            if not item["errors"] and not item["exclusions"]
        ]
        eligible_wayfinder = [
            item
            for item in wayfinder_analyses
            if not item["errors"] and not item["exclusions"]
        ]

        eligible_roles = [
            item
            for item in role_analyses
            if not item["errors"] and not item["exclusions"]
        ]
        selection_pool: list[Contender] = [*eligible, *eligible_wayfinder]
        if args.wayfinder_ticket is not None:
            selected = [
                item
                for item in wayfinder_analyses
                if item["ticket"]["number"] == args.wayfinder_ticket
            ]
            if not selected:
                raise InputError(
                    f"selected Wayfinder ticket {args.wayfinder_ticket} "
                    "is not a configured child contender",
                )
            selected_item = selected[0]
            selected_reasons = selected_item["errors"] + selected_item["exclusions"]
            if selected_reasons:
                raise InputError(
                    f"selected Wayfinder ticket {args.wayfinder_ticket} is ineligible: "
                    + "; ".join(selected_reasons),
                )
            other_claims = list(
                dict.fromkeys(
                    [
                        item["ticket"]["number"]
                        for item in selection_pool
                        if (item["assignedToCurrentUser"] or item["activeClaim"])
                        and item["ticket"]["number"] != args.wayfinder_ticket
                    ]
                    + [
                        item["number"]
                        for item in [*blocked_claims, *blocked_planning_claims]
                        if item["number"] != args.wayfinder_ticket
                    ],
                ),
            )
            other_claims.sort(
                key=lambda number: (
                    (0, number)
                    if isinstance(number, int) and not isinstance(number, bool)
                    else (1, str(number))
                ),
            )
            if other_claims:
                raise InputError(
                    f"selected Wayfinder ticket {args.wayfinder_ticket} cannot bypass "
                    f"existing claims {other_claims}",
                )
            selection_pool = [selected_item]

        claimed = [
            item
            for item in selection_pool
            if (
                (item["assignedToCurrentUser"] or item["activeClaim"])
                and (
                    args.mode == "next"
                    or item["resolutionMode"] == "afk"
                )
            )
        ]
        claimed.sort(
            key=lambda item: (
                claim_rank(item),
                *ticket_rank(item),
            ),
        )
        claim_numbers = [
            item["ticket"]["number"]
            for item in claimed
            if item["resumeAction"] in IMPLEMENTATION_ACTIONS
        ] + [
            item["number"] for item in blocked_claims
        ]
        claim_numbers.sort(
            key=lambda number: (
                (0, number)
                if isinstance(number, int) and not isinstance(number, bool)
                else (1, str(number))
            ),
        )
        if len(claim_numbers) > args.max_claims:
            print(
                json.dumps(
                    {
                        "reason": "over-capacity-claims",
                        "claimLimit": args.max_claims,
                        "claimed": claim_numbers,
                    },
                    indent=2,
                    sort_keys=True,
                ),
            )
            return 2

        candidates = sorted(
            (
                item
                for item in selection_pool
                if not item["assignedToCurrentUser"] and not item["activeClaim"]
                and (
                    args.mode == "next"
                    or item["resolutionMode"] == "afk"
                )
            ),
            key=lambda item: (
                (item["projectPosition"], item["ticket"]["number"])
                if args.candidate_order == "scope-position" else (
                    CANDIDATE_ACTION_RANK[item["resumeAction"]],
                    *ticket_rank(item),
                )
            ),
        )

        excluded = invalid_unclaimed + [
            {
                "number": item["ticket"]["number"],
                "reasons": item["errors"] + item["exclusions"],
            }
            for item in execution_analyses
            if (
                not item["assignedToCurrentUser"] and not item["activeClaim"]
                and (item["errors"] or item["exclusions"])
            )
        ] + [
            {
                "number": item["ticket"]["number"],
                "reasons": item["errors"] + item["exclusions"],
            }
            for item in wayfinder_analyses
            if (
                not item["assignedToCurrentUser"]
                and (item["errors"] or item["exclusions"])
            )
        ] + [
            {
                "number": item["ticket"]["number"],
                "reasons": item["errors"] + item["exclusions"],
            }
            for item in role_analyses
            if item["errors"] or item["exclusions"]
        ]
        triage_candidates = sorted(
            (
                item for item in eligible_roles
                if item["action"] == "triage" and not item["blockerReasons"]
            ),
            key=ticket_rank,
        )
        human_actions = sorted(
            (
                item for item in eligible_roles
                if item["action"] == "perform-human-work"
                and not item["blockerReasons"]
            ),
            key=ticket_rank,
        )
        parked_blocked = sorted(
            (item for item in eligible_roles if item["blockerReasons"]),
            key=ticket_rank,
        )
        wayfinder_human_frontier = sorted(
            (
                item
                for item in eligible_wayfinder
                if args.mode == "drain"
                and item["resolutionMode"] == "hitl"
                and not item["assignedToCurrentUser"]
            ),
            key=ticket_rank,
        )
        wayfinder_claimed_hitl = sorted(
            (
                item
                for item in eligible_wayfinder
                if args.mode == "drain"
                and item["resolutionMode"] == "hitl"
                and item["assignedToCurrentUser"]
            ),
            key=ticket_rank,
        )
        output: RankOutput = {
            "claimLimit": args.max_claims,
            "stoppedItems": stopped_items,
            "blockedClaims": blocked_claims,
            "blockedPlanningClaims": blocked_planning_claims,
            "claims": [
                {
                    "ticket": item["ticket"],
                    "action": item["resumeAction"],
                }
                for item in claimed
            ],
            "candidates": [
                {
                    "ticket": item["ticket"],
                    "action": CANDIDATE_OUTPUT_ACTIONS.get(
                        item["resumeAction"],
                        item["resumeAction"],
                    ),
                }
                for item in candidates
            ],
            "triageCandidates": [
                {
                    "ticket": item["ticket"],
                    "action": "triage",
                }
                for item in triage_candidates
            ],
            "readyEpics": [],
            "humanActions": [
                {
                    "ticket": item["ticket"],
                    "action": "perform-human-work",
                }
                for item in human_actions
            ],
            "parkedBlocked": [
                {
                    "ticket": item["ticket"],
                    "role": item["role"],
                    "reasons": item["blockerReasons"],
                }
                for item in parked_blocked
            ],
            "excluded": excluded,
        }
        if wayfinder_labels is not None:
            output["wayfinderHumanFrontier"] = [
                {
                    "ticket": item["ticket"],
                    "action": "resolve-wayfinder-hitl",
                    "type": item["wayfinderType"],
                }
                for item in wayfinder_human_frontier
            ]
            output["wayfinderClaimedHitl"] = [
                {
                    "ticket": item["ticket"],
                    "action": "resume-wayfinder-hitl",
                    "type": item["wayfinderType"],
                }
                for item in wayfinder_claimed_hitl
            ]
        if args.wayfinder_ticket is not None:
            output["selectedWayfinderTicket"] = args.wayfinder_ticket
        assert_postconditions(output, args.mode)
        print(json.dumps(output, indent=2, sort_keys=True))
        return 0
    except (InputError, json.JSONDecodeError) as error:
        print(json.dumps({"reason": "invalid-input", "error": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
