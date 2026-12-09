"""Read-only GitHub transport and check rollup parsing for sibling commands."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Any, Callable, Literal, TypedDict


CommandRunner = Callable[..., subprocess.CompletedProcess[str]]


class GitHubError(RuntimeError):
    pass


def gh_api(run_command: CommandRunner, timeout: float, *args: str) -> Any:
    try:
        result = run_command(
            ["gh", "api", *args], capture_output=True, text=True, timeout=timeout,
        )
    except OSError as error:
        raise GitHubError(f"cannot run gh: {error}") from error
    if result.returncode != 0:
        raise GitHubError(f"gh exited {result.returncode}: {result.stderr.strip()}")
    try:
        response = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise GitHubError(f"gh returned invalid JSON: {error}") from error
    if isinstance(response, dict) and response.get("errors"):
        raise GitHubError(f"GraphQL error: {json.dumps(response['errors'])}")
    return response


def graphql(
    run_command: CommandRunner, timeout: float, query: str, **variables: str | int,
) -> Any:
    args = ["graphql", "-f", f"query={query}"]
    for key, value in variables.items():
        args.extend(("-F" if isinstance(value, int) else "-f", f"{key}={value}"))
    return gh_api(run_command, timeout, *args)


class CheckPageInfo(TypedDict):
    hasNextPage: bool


class CheckPage(CheckPageInfo, total=False):
    endCursor: str | None


class CheckConnection(TypedDict):
    nodes: list[dict[str, Any]]
    pageInfo: CheckPage


class CheckConnectionWithCount(CheckConnection, total=False):
    totalCount: int


@dataclass(frozen=True)
class CheckRollup:
    state: str
    contexts: CheckConnectionWithCount


def parse_check_rollup(value: dict[str, Any] | None) -> CheckRollup | None:
    if value is None:
        return None
    return CheckRollup(value["state"], value["contexts"])


@dataclass(frozen=True)
class CheckContext:
    kind: Literal["CheckRun", "StatusContext"]
    name: str
    state: str
    conclusion: str | None
    required: bool


def parse_check_context(node: dict[str, Any], *, strict: bool = False) -> CheckContext:
    kind = node["__typename"]
    if kind == "CheckRun":
        name = node["name"]
        conclusion = node["conclusion"]
        state = node["status"] if strict or not conclusion else conclusion
    else:
        if strict and kind != "StatusContext":
            raise ValueError("unknown check context type")
        kind = "StatusContext"
        name, state = node["context"], node["state"]
        conclusion = None
    if strict:
        if any(not isinstance(value, str) or not value for value in (name, state)):
            raise ValueError("incomplete check context")
        if conclusion is not None and (not isinstance(conclusion, str) or not conclusion):
            raise ValueError("invalid check run conclusion")
    return CheckContext(kind, name, state, conclusion, node.get("isRequired", False))
