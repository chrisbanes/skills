#!/usr/bin/env python3
"""Read-only Maven artifact and GitHub Actions verifiers for release.py."""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import time
from pathlib import Path
from typing import Sequence
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from release import GIT_OID, run_git


HTTP_TIMEOUT = 10
MAX_CI_BODY = 1_048_576
MAX_CI_ATTEMPTS = 30
CI_POLL_INTERVAL = 5


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Keep readback tied to the configured repository and host.
        return None


def http_read(request: Request, *, read_body: bool, opener) -> tuple[int | None, bytes]:
    try:
        with opener(request, timeout=HTTP_TIMEOUT) as response:
            return response.status, response.read(MAX_CI_BODY + 1) if read_body and response.status == 200 else b""
    except HTTPError as error:
        error.close()
        return error.code, b""
    except (OSError, ValueError, http.client.HTTPException):
        return None, b""


def artifact_check(urls: Sequence[str], *, opener=None) -> str:
    """Probe the exact files of a public Maven release."""
    if not urls:
        return "unknown"
    if opener is None:
        opener = build_opener(NoRedirect()).open
    statuses = set()
    for url in urls:
        try:
            parts = urlsplit(url)
            if (parts.scheme != "https" or not parts.hostname or parts.username is not None
                    or parts.password is not None or parts.query or parts.fragment or not parts.path.strip("/")):
                return "unknown"
            request = Request(url, method="GET")
        except ValueError:
            return "unknown"
        code, _ = http_read(request, read_body=False, opener=opener)
        statuses.add(code)
        if code not in (200, 404) or len(statuses) > 1:
            return "unknown"
    return "published" if statuses == {200} else "absent"


def ci_check(repository: str, workflow: str, sha: str, tag: str, *, token: str | None = None, opener=None) -> str:
    """Inspect the latest matching tag-push run of one GitHub Actions workflow."""
    if (not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository)
            or repository.split("/")[1] in (".", "..")
            or not re.fullmatch(r"(?:[1-9][0-9]*|[A-Za-z0-9_.-]+\.ya?ml)", workflow)
            or not GIT_OID.fullmatch(sha) or not tag):
        return "unknown"
    if opener is None:
        opener = build_opener(NoRedirect()).open
    query = urlencode({"head_sha": sha, "event": "push", "per_page": 100})
    url = f"https://api.github.com/repos/{repository}/actions/workflows/{workflow}/runs?{query}"
    request = Request(url, headers={"Accept": "application/vnd.github+json"})
    if token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    status, body = http_read(request, read_body=True, opener=opener)
    if status != 200 or len(body) > MAX_CI_BODY:
        return "unknown"
    try:
        response = json.loads(body)
        runs = response["workflow_runs"]
        total = response["total_count"]
    except (ValueError, KeyError, TypeError, RecursionError):
        return "unknown"
    if not isinstance(runs, list) or type(total) is not int or total != len(runs) or len(runs) > 100:
        return "unknown"
    matches = []
    for run in runs:
        if not isinstance(run, dict) or any(key not in run for key in ("head_sha", "head_branch", "event", "workflow_id")):
            return "unknown"
        if run["head_sha"] != sha or run["head_branch"] != tag or run["event"] != "push":
            continue
        if workflow.isdigit() and str(run["workflow_id"]) != workflow:
            return "unknown"
        number = run.get("run_number")
        if type(number) is not int or number < 1:
            return "unknown"
        matches.append(run)
    if not matches:
        return "pending"
    latest = max(matches, key=lambda run: run["run_number"])
    if sum(run["run_number"] == latest["run_number"] for run in matches) != 1:
        return "unknown"
    if latest.get("status") in ("queued", "requested", "waiting", "pending", "in_progress"):
        return "pending"
    if latest.get("status") != "completed":
        return "unknown"
    conclusion = latest.get("conclusion")
    if conclusion == "success":
        return "passed"
    if conclusion in ("action_required", "cancelled", "failure", "neutral", "skipped", "stale", "startup_failure", "timed_out"):
        return "failed"
    return "unknown"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="check", required=True)
    artifact = subcommands.add_parser("artifact-check")
    artifact.add_argument("urls", nargs="+")
    ci = subcommands.add_parser("ci-check")
    ci.add_argument("--repository", required=True)
    ci.add_argument("--workflow", required=True)
    ci.add_argument("--tag", required=True)
    ci.add_argument("--token-env")
    ci.add_argument("--attempts", type=int, choices=range(1, MAX_CI_ATTEMPTS + 1), default=1)
    args = parser.parse_args(argv)
    if args.check == "artifact-check":
        state = artifact_check(args.urls)
    else:
        token = os.environ.get(args.token_env) if args.token_env else None
        state = "unknown"
        try:
            sha = run_git(Path.cwd(), ["rev-parse", "--verify", f"refs/tags/{args.tag}^{{commit}}"])
        except ValueError:
            sha = ""
        if sha and (not args.token_env or token):
            for attempt in range(args.attempts):
                if attempt:
                    time.sleep(CI_POLL_INTERVAL)
                state = ci_check(args.repository, args.workflow, sha, args.tag, token=token)
                if state != "pending":
                    break
    print(json.dumps({"state": state}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
