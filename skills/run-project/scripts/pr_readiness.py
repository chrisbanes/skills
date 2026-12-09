#!/usr/bin/env python3
"""Read-only GitHub PR readiness readback for the run-project controller.

`pre` reports the facts the merge gate checks; `post` reports merge, closure,
Project Status and push-CI readback. Each prints one compact JSON line. Only
read-only `gh api` calls run here; nothing is mutated, and it never reads a
token. The output is evidence for the controller, never merge authority.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from enum import Enum
from functools import partial
from pathlib import Path
from typing import Any, Callable, TypedDict
from urllib.parse import quote


if __name__ == "__main__":
    # Isolated and safe-path invocations omit the script's directory.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from _github import (
    CommandRunner,
    GitHubError,
    gh_api,
    graphql,
    parse_check_context,
    parse_check_rollup,
)


CODEX_AUTHOR = {"__typename": "Bot", "login": "chatgpt-codex-connector"}
PASSING = ("SUCCESS", "NEUTRAL", "SKIPPED")
PENDING = ("EXPECTED", "IN_PROGRESS", "PENDING", "QUEUED", "REQUESTED", "WAITING")
NON_FAILURE = (*PASSING, *PENDING)
CODEX_MARKER = re.compile(r"<!--\s*codex-review-state:v1\s+(.*?)\s*-->", re.S)
COMMENT_PAGE_LIMIT = 10
# The compare API lists at most 300 files; a full page may be truncated.
COMPARE_FILE_LIMIT = 300



def contexts(required: bool) -> str:
    flag = "isRequired(pullRequestNumber: $pr)" if required else ""
    return f"""
  contexts(first: 100) {{
    pageInfo {{ hasNextPage }}
    nodes {{
      __typename
      ... on CheckRun {{ name status conclusion {flag} }}
      ... on StatusContext {{ context state {flag} }}
    }}
  }}
"""


COMMENT_FIELDS = """
        pageInfo { hasPreviousPage startCursor }
        nodes { author { __typename login } body }
"""

PRE_QUERY = """
query($owner: String!, $name: String!, $pr: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $pr) {
      state isDraft headRefName headRefOid baseRefName
      mergeable mergeStateStatus reviewDecision
      closingIssuesReferences(first: 10) {
        pageInfo { hasNextPage }
        nodes {
          number state repository { nameWithOwner }
          labels(first: 20) { pageInfo { hasNextPage } nodes { name } }
        }
      }
      reviewThreads(first: 100) {
        pageInfo { hasNextPage }
        nodes { isResolved }
      }
      files(first: 100) {
        pageInfo { hasNextPage }
        nodes { path changeType }
      }
      comments(last: 100) { %s }
      commits(last: 1) {
        nodes { commit { oid statusCheckRollup { state %s } } }
      }
    }
  }
}
""" % (COMMENT_FIELDS, contexts(required=True))

OLDER_COMMENTS_QUERY = """
query($owner: String!, $name: String!, $pr: Int!, $before: String!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $pr) {
      headRefOid
      comments(last: 100, before: $before) { %s }
    }
  }
}
""" % COMMENT_FIELDS

POST_QUERY = """
query($owner: String!, $name: String!, $pr: Int!, $status: String!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $pr) {
      state
      mergeCommit { oid statusCheckRollup { state %s } }
      closingIssuesReferences(first: 10) {
        pageInfo { hasNextPage }
        nodes {
          number state stateReason repository { nameWithOwner }
          projectItems(first: 5) {
            pageInfo { hasNextPage }
            nodes {
              project { number }
              fieldValueByName(name: $status) {
                ... on ProjectV2ItemFieldSingleSelectValue { name }
              }
            }
          }
        }
      }
    }
  }
}
""" % contexts(required=False)


class ReadinessError(Exception):
    pass


class CheckReadiness(TypedDict):
    rollup: str
    required: dict[str, str]
    otherNotPassing: dict[str, str]


class CodexReview(TypedDict):
    status: str | None
    commit: str | None
    currentHead: bool
    unresolvedFindings: bool | None


class CommentHistory(Enum):
    UNKNOWN = "unknown"


class BaseDrift(TypedDict):
    behindBy: int
    overlap: list[str] | None


class ClosingIssue(TypedDict):
    repository: str
    number: int
    state: str


class PreClosingIssue(ClosingIssue):
    labels: list[str] | None


class ProjectStatus(TypedDict):
    project: int
    status: str | None


class PostClosingIssue(ClosingIssue):
    stateReason: str | None
    projectStatus: list[ProjectStatus] | None


class PreReadiness(TypedDict):
    state: str
    head: str
    headRef: str
    baseRef: str
    draft: bool
    mergeable: str
    mergeStateStatus: str
    reviewDecision: str | None
    closingIssues: list[PreClosingIssue] | None
    unresolvedThreads: int | None
    checks: CheckReadiness | None
    codexReview: CodexReview | None
    baseDrift: BaseDrift | None


class PostReadiness(TypedDict):
    state: str
    mergeCommit: str | None
    mergeCommitChecks: CheckReadiness | None
    closingIssues: list[PostClosingIssue] | None


def pull_request(
    request: Callable[..., Any], query: str, owner: str, name: str, number: int, **extra: str,
) -> dict[str, Any]:
    response = request(query, owner=owner, name=name, pr=number, **extra)
    pr = ((response.get("data") or {}).get("repository") or {}).get("pullRequest")
    if not pr:
        raise ReadinessError(f"pull request #{number} not found")
    return pr


def checks(value: dict[str, Any] | None) -> CheckReadiness | None:
    """Summarize a statusCheckRollup; None when the commit has no checks."""
    rollup = parse_check_rollup(value)
    if rollup is None:
        return None
    contexts = rollup.contexts
    if contexts["pageInfo"]["hasNextPage"]:
        raise ReadinessError("more than 100 check contexts; read them directly")
    required: dict[str, str] = {}
    not_passing: dict[str, str] = {}
    for node in contexts["nodes"]:
        context = parse_check_context(node)
        name, state = context.name, context.state
        if context.required:
            previous = required.get(name)
            if (
                previous is None or previous in PASSING
                or (previous in PENDING and state not in NON_FAILURE)
            ):
                required[name] = state
        elif state not in PASSING:
            not_passing[name] = state
    return {"rollup": rollup.state, "required": required, "otherNotPassing": not_passing}


def codex_review_marker(comments: list[dict[str, Any]], head: str) -> CodexReview | None:
    for comment in reversed(comments):
        # Only the app's bot account; a user login can imitate the name.
        if comment.get("author") != CODEX_AUTHOR:
            continue
        match = CODEX_MARKER.search(comment.get("body") or "")
        if not match:
            continue
        try:
            payload = json.loads(match.group(1))
        except json.JSONDecodeError as error:
            raise ReadinessError(f"invalid Codex review marker JSON: {error}") from error
        if not isinstance(payload, dict):
            raise ReadinessError("Codex review marker must be a JSON object")
        review = payload.get("code_review") or {}
        if not isinstance(review, dict):
            raise ReadinessError("Codex review marker must contain a code_review object")
        return {
            "status": review.get("status"),
            "commit": review.get("commit_sha"),
            "currentHead": review.get("commit_sha") == head,
            "unresolvedFindings": review.get("has_unresolved_findings"),
        }
    return None


def codex_review(
    request: Callable[..., Any], owner: str, name: str, number: int,
    comments: dict[str, Any] | None, head: str,
) -> CodexReview | CommentHistory | None:
    """Return the latest marker, confirmed absence, or unknown comment history."""
    seen_cursors = set()
    for page in range(COMMENT_PAGE_LIMIT):
        if not isinstance(comments, dict):
            return CommentHistory.UNKNOWN
        nodes = comments.get("nodes")
        if not isinstance(nodes, list) or any(not isinstance(node, dict) for node in nodes):
            return CommentHistory.UNKNOWN
        review = codex_review_marker(nodes, head)
        if review is not None:
            return review
        info = comments.get("pageInfo")
        if isinstance(info, dict) and info.get("hasPreviousPage") is False:
            return None
        if not isinstance(info, dict) or info.get("hasPreviousPage") is not True:
            return CommentHistory.UNKNOWN
        cursor = info.get("startCursor")
        if not isinstance(cursor, str) or not cursor or cursor in seen_cursors:
            return CommentHistory.UNKNOWN
        if page + 1 == COMMENT_PAGE_LIMIT:
            return CommentHistory.UNKNOWN
        seen_cursors.add(cursor)
        try:
            older_pr = pull_request(request, OLDER_COMMENTS_QUERY, owner, name, number, before=cursor)
        except (ReadinessError, AttributeError):
            return CommentHistory.UNKNOWN
        if not isinstance(older_pr, dict) or older_pr.get("headRefOid") != head:
            return CommentHistory.UNKNOWN
        comments = older_pr.get("comments")
    return CommentHistory.UNKNOWN


def base_drift(request: Callable[..., Any], owner: str, name: str, pr: dict[str, Any]) -> BaseDrift:
    """Files the base changed since the PR's merge base that the PR also changes.

    shortcut: uses the merge base, a conservative superset of the base the PR's
    CI ran against; switch to the CI run's base if updates become too frequent.
    """
    compare = request(
        f"repos/{owner}/{name}/compare/"
        f"{pr['headRefOid']}...{quote(pr['baseRefName'], safe='')}"
    )
    behind = compare["ahead_by"]
    files = compare.get("files")
    if files is None:
        return {"behindBy": behind, "overlap": None if behind else []}
    changed = {f["filename"] for f in files} | {
        f["previous_filename"] for f in files if f.get("previous_filename")
    }
    pr_files = pr["files"]["nodes"]
    # A PR-side rename hides its old path, which the base may have changed.
    complete = not changed or (
        len(files) < COMPARE_FILE_LIMIT
        and not pr["files"]["pageInfo"]["hasNextPage"]
        and all(f["changeType"] != "RENAMED" for f in pr_files)
    )
    overlap = sorted(changed & {f["path"] for f in pr_files})
    return {
        "behindBy": behind,
        # null means unknown: treat it as overlapping.
        "overlap": overlap if complete or overlap else None,
    }


def names(labels: dict[str, Any]) -> list[str] | None:
    """Label names, or None when more labels exist than were read."""
    if labels["pageInfo"]["hasNextPage"]:
        return None
    return [label["name"] for label in labels["nodes"]]


def pre(
    request: Callable[..., Any], compare: Callable[..., Any], owner: str, name: str, number: int,
) -> PreReadiness:
    pr = pull_request(request, PRE_QUERY, owner, name, number)
    commits = pr["commits"]["nodes"]
    if not commits:
        raise ReadinessError("PR returned no head commit; rerun")
    commit = commits[0]["commit"]
    if commit["oid"] != pr["headRefOid"]:
        raise ReadinessError("head changed during the read; rerun")
    closing = pr["closingIssuesReferences"]
    threads = pr["reviewThreads"]
    result: PreReadiness = {
        "state": pr["state"],
        "head": pr["headRefOid"],
        "headRef": pr["headRefName"],
        "baseRef": pr["baseRefName"],
        "draft": pr["isDraft"],
        "mergeable": pr["mergeable"],
        "mergeStateStatus": pr["mergeStateStatus"],
        "reviewDecision": pr["reviewDecision"],
        "closingIssues": None if closing["pageInfo"]["hasNextPage"] else [
            {"repository": i["repository"]["nameWithOwner"], "number": i["number"],
             "state": i["state"], "labels": names(i["labels"])}
            for i in closing["nodes"]
        ],
        "unresolvedThreads": None if threads["pageInfo"]["hasNextPage"] else sum(
            not t["isResolved"] for t in threads["nodes"]
        ),
        "checks": checks(commit["statusCheckRollup"]),
        "codexReview": None,
        "baseDrift": None,
    }
    review = codex_review(request, owner, name, number, pr["comments"], result["head"])
    # Both absent and unknown reviews retain the CLI's null readback.
    if isinstance(review, dict):
        result["codexReview"] = review
    if result["state"] == "OPEN":
        result["baseDrift"] = base_drift(compare, owner, name, pr)
    return result


def post(
    request: Callable[..., Any], owner: str, name: str, number: int, status_field: str,
) -> PostReadiness:
    pr = pull_request(request, POST_QUERY, owner, name, number, status=status_field)
    closing = pr["closingIssuesReferences"]
    merge_commit = pr["mergeCommit"]
    return {
        "state": pr["state"],
        "mergeCommit": merge_commit and merge_commit["oid"],
        "mergeCommitChecks": merge_commit and checks(merge_commit["statusCheckRollup"]),
        "closingIssues": None if closing["pageInfo"]["hasNextPage"] else [
            {"repository": i["repository"]["nameWithOwner"], "number": i["number"],
             "state": i["state"], "stateReason": i["stateReason"],
             "projectStatus": None if i["projectItems"]["pageInfo"]["hasNextPage"] else [
                 {"project": item["project"]["number"],
                  "status": (item["fieldValueByName"] or {}).get("name")}
                 for item in i["projectItems"]["nodes"]
             ]}
            for i in closing["nodes"]
        ],
    }


def main(
    argv: list[str] | None = None, *,
    run_command: CommandRunner = subprocess.run,
) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("pre", "post"))
    parser.add_argument("--repository", required=True, help="owner/name")
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--status-field", default="Status",
                        help="Project Status field name (post mode)")
    args = parser.parse_args(argv)
    owner, _, name = args.repository.partition("/")
    if not owner.strip() or not name.strip() or "/" in name:
        parser.error("--repository must be owner/name")
    def invoke(api: Callable[..., Any], *positional: str, **variables: str | int) -> Any:
        try:
            return api(run_command, 60, *positional, **variables)
        except GitHubError as error:
            raise ReadinessError(str(error)) from error
        except subprocess.TimeoutExpired as error:
            raise ReadinessError(f"cannot run gh: {error}") from error

    request = partial(invoke, graphql)
    try:
        if args.mode == "pre":
            result = pre(request, partial(invoke, gh_api), owner, name, args.pr)
        else:
            result = post(request, owner, name, args.pr, args.status_field)
    except (ReadinessError, KeyError, TypeError, IndexError, ValueError) as error:
        print(f"pr_readiness: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
