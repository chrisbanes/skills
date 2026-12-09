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
from functools import partial
from typing import Any, Callable
from urllib.parse import quote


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


def gh(*args: str, run_command: Callable[..., subprocess.CompletedProcess[str]]) -> Any:
    try:
        result = run_command(
            ["gh", "api", *args], capture_output=True, text=True, timeout=60
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReadinessError(f"cannot run gh: {error}") from error
    if result.returncode != 0:
        raise ReadinessError(f"gh exited {result.returncode}: {result.stderr.strip()}")
    try:
        response = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise ReadinessError(f"gh returned invalid JSON: {error}") from error
    if isinstance(response, dict) and response.get("errors"):
        raise ReadinessError(f"GraphQL error: {json.dumps(response['errors'])}")
    return response


def pull_request(request: Callable[..., Any], query: str, owner: str, name: str, number: int, **extra: str) -> dict:
    args = ["graphql", "-f", f"query={query}", "-f", f"owner={owner}",
            "-f", f"name={name}", "-F", f"pr={number}"]
    for key, value in extra.items():
        args += ["-f", f"{key}={value}"]
    pr = ((request(*args).get("data") or {}).get("repository") or {}).get("pullRequest")
    if not pr:
        raise ReadinessError(f"pull request #{number} not found")
    return pr


def checks(rollup: dict | None) -> dict | None:
    """Summarize a statusCheckRollup; None when the commit has no checks."""
    if rollup is None:
        return None
    contexts = rollup["contexts"]
    if contexts["pageInfo"]["hasNextPage"]:
        raise ReadinessError("more than 100 check contexts; read them directly")
    required: dict[str, str] = {}
    not_passing: dict[str, str] = {}
    for node in contexts["nodes"]:
        if node["__typename"] == "CheckRun":
            name = node["name"]
            state = node["conclusion"] or node["status"]
        else:
            name, state = node["context"], node["state"]
        if node.get("isRequired"):
            previous = required.get(name)
            if (
                previous is None or previous in PASSING
                or (previous in PENDING and state not in NON_FAILURE)
            ):
                required[name] = state
        elif state not in PASSING:
            not_passing[name] = state
    return {"rollup": rollup["state"], "required": required, "otherNotPassing": not_passing}


def codex_review_marker(comments: list[dict], head: str) -> dict | None:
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


def codex_review(request: Callable[..., Any], owner: str, name: str, number: int, comments: dict | None, head: str) -> dict | None:
    """Find the newest marker, or return None if absent or pagination is incomplete."""
    seen_cursors = set()
    for page in range(COMMENT_PAGE_LIMIT):
        if not isinstance(comments, dict):
            return None
        nodes = comments.get("nodes")
        if not isinstance(nodes, list) or any(not isinstance(node, dict) for node in nodes):
            return None
        review = codex_review_marker(nodes, head)
        if review is not None:
            return review
        info = comments.get("pageInfo")
        if not isinstance(info, dict) or info.get("hasPreviousPage") is not True:
            return None
        cursor = info.get("startCursor")
        if not isinstance(cursor, str) or not cursor or cursor in seen_cursors:
            return None
        if page + 1 == COMMENT_PAGE_LIMIT:
            return None
        seen_cursors.add(cursor)
        try:
            older_pr = pull_request(request, OLDER_COMMENTS_QUERY, owner, name, number, before=cursor)
        except (ReadinessError, AttributeError):
            return None
        if not isinstance(older_pr, dict) or older_pr.get("headRefOid") != head:
            return None
        comments = older_pr.get("comments")
    return None


def base_drift(request: Callable[..., Any], owner: str, name: str, pr: dict) -> dict:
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


def names(labels: dict) -> list[str] | None:
    """Label names, or None when more labels exist than were read."""
    if labels["pageInfo"]["hasNextPage"]:
        return None
    return [label["name"] for label in labels["nodes"]]


def pre(request: Callable[..., Any], owner: str, name: str, number: int) -> dict:
    pr = pull_request(request, PRE_QUERY, owner, name, number)
    commits = pr["commits"]["nodes"]
    if not commits:
        raise ReadinessError("PR returned no head commit; rerun")
    commit = commits[0]["commit"]
    if commit["oid"] != pr["headRefOid"]:
        raise ReadinessError("head changed during the read; rerun")
    closing = pr["closingIssuesReferences"]
    threads = pr["reviewThreads"]
    return {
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
        "codexReview": codex_review(request, owner, name, number, pr["comments"], pr["headRefOid"]),
        "baseDrift": base_drift(request, owner, name, pr) if pr["state"] == "OPEN" else None,
    }


def post(request: Callable[..., Any], owner: str, name: str, number: int, status_field: str) -> dict:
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
    run_command: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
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
    request = partial(gh, run_command=run_command)
    try:
        if args.mode == "pre":
            result = pre(request, owner, name, args.pr)
        else:
            result = post(request, owner, name, args.pr, args.status_field)
    except (ReadinessError, KeyError, TypeError, IndexError, ValueError) as error:
        print(f"pr_readiness: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
