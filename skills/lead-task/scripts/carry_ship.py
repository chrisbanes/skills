#!/usr/bin/env python3
"""Decide whether a repair after `ship` changes only comments or docs.

Usage: carry_ship.py [--repo <path>] <ship head> <head>

Exit 0: carry `ship` (docs only). Exit 3: every other change is a whole-line
comment with no known directive; confirm each listed line in its file before
carrying. Any other exit: run a normal review round.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import PurePosixPath


CARRY, REJECT, CHECK_CONTEXT = 0, 1, 3
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
FILE_MODES = {"100644", "100755"}
DOC_FILES = {"README.md", "CHANGELOG.md", "CONTRIBUTING.md"}
AGENT_FILES = {"AGENTS.md", "CLAUDE.md", "GEMINI.md"}
AGENT_DIRS = ("skills/", "evals/", "docs/agents/")
# Build, test and tool configuration written in a source language.
CONFIG_NAME = re.compile(
    r"(?:(?:conftest|setup|noxfile)\.py|package\.swift|.*(?:config|conf\.|settings).*|gulpfile\..*|gruntfile\..*)\Z",
    re.IGNORECASE,
)
# Every diff ignores user config that could hide changes.
DIFF = ("diff", "--no-relative", "--ignore-submodules=none", "--no-renames", "--no-textconv", "--no-ext-diff",
        "--no-color")
# Characters some languages treat as line breaks inside one Git line.
LINE_BREAKS = re.compile("[\r\x0b\x0c\x1c-\x1e\x85\u2028\u2029]")
LINE_COMMENT = {
    **dict.fromkeys(
        "c h cc cpp hpp cs dart go java js jsx kt m mm mjs cjs rs scala swift ts tsx".split(), "//"
    ),
    **dict.fromkeys("py sh bash zsh rb".split(), "#"),
}
# Comments a tool reads: compiler, lint, type, format and coverage directives,
# encoding cookies, doc comments and executable examples.
DIRECTIVE = re.compile(
    r"\S|.*(\bnoqa\b|\btype:|pyright|mypy|pylint|\bfmt:|isort|pragma|shellcheck|eslint"
    r"|prettier|@ts-|tslint|jshint|istanbul|\bc8\b|swiftlint|ktlint|detekt|noinspection|nosonar"
    r"|nolint|checkstyle|clang-|rubocop|frozen_string_literal|shareable_constant_value|warn_indent|typed:|-\*-|\bvim?:|coding[:=]|output:|\+build"
    r"|language=|@formatter|@generated|tools-version|@dart|\$flow|@flow|@jsx|>>>|```|\bregion\b|suppress)",
    re.IGNORECASE,
)


class Doubt(Exception):
    pass


def git(repo: str, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "--literal-pathspecs", "-C", repo, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False
    )
    if result.returncode != 0:
        raise Doubt(f"git {args[0]} failed: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def path_rule(path: str) -> str | None:
    """Return 'doc', 'source' or None (rejected) for a changed path."""
    parts = PurePosixPath(path).parts
    name = parts[-1]
    if (
        path.startswith(AGENT_DIRS)
        or name in AGENT_FILES
        or any(part.startswith(".") for part in parts)
        or "plugin" in name.lower()
        or "manifest" in name.lower()
        or "agent" in path.lower()
    ):
        return None
    if path in DOC_FILES or (path.startswith("docs/") and path.endswith(".md")):
        return "doc"
    suffix = PurePosixPath(name).suffix[1:]
    if suffix in LINE_COMMENT and not CONFIG_NAME.match(name):
        return "source"
    return None


def changed_lines(repo: str, ship: str, head: str, path: str) -> list[tuple[str, int]]:
    """Return each added or removed patch line with its line number in its revision."""
    text = git(repo, *DIFF, "--unified=0", f"{ship}..{head}", "--", path).decode("utf-8")
    lines, numbers = [], None
    for line in text.split("\n"):
        hunk = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if hunk:
            numbers = {"-": int(hunk.group(1)), "+": int(hunk.group(2))}
        elif numbers is not None and line[:1] in numbers:
            lines.append((line, numbers[line[0]]))
            numbers[line[0]] += 1
        elif numbers is not None and line[:1] == " ":
            # Context lines appear when diff.interHunkContext joins hunks.
            numbers["-"] += 1
            numbers["+"] += 1
    return lines


def continued(repo: str, sha: str, path: str, number: int) -> bool:
    """Whether the line before `number` in `path` at `sha` ends with a continuation."""
    previous = git(repo, "show", f"{sha}:{path}").decode("utf-8").split("\n")[number - 2 : number - 1]
    return number > 1 and bool(previous) and previous[0].rstrip().endswith("\\")


def check_comment(token: str, line: str) -> str | None:
    """Return a rejection reason, or None for a whole-line non-directive comment."""
    body = line[1:-1] if line.endswith("\r") else line[1:]  # strip one CRLF ending only
    stripped = body.lstrip()
    if not stripped.startswith(token):
        return "not a whole-line comment"
    text = stripped[len(token):]
    if LINE_BREAKS.search(text):
        return "contains a line break character"
    if text.rstrip().endswith("\\"):
        return "ends with a line continuation"
    if text.strip() and DIRECTIVE.match(text):
        return "directive, doc comment or tool-read comment"
    return None


def classify(repo: str, ship: str, head: str) -> tuple[int, list[str]]:
    report: list[str] = []
    # Diff from the root so no subdirectory narrows the comparison.
    repo = git(repo, "rev-parse", "--show-toplevel").decode().rstrip("\n")
    for sha in (ship, head):
        if not OID.match(sha):
            raise Doubt(f"{sha!r} is not a full commit SHA")
        if git(repo, "rev-parse", "--verify", f"{sha}^{{commit}}").decode().strip() != sha:
            raise Doubt(f"{sha} does not resolve to that commit")
    # Rule 1: the repair extends the reviewed head.
    ancestry = subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", ship, head], capture_output=True)
    if ancestry.returncode != 0:
        raise Doubt("<ship head> is not an ancestor of <head>")
    report.append("rule 1: <ship head> is an ancestor of <head>")

    # Rule 2: only in-place edits of regular text files.
    raw = git(repo, *DIFF, "--raw", "-z", f"{ship}..{head}")
    fields = raw.decode("utf-8", errors="strict").split("\0")
    paths = []
    for meta, path in zip(fields[0::2], fields[1::2]):
        old_mode, new_mode, _, _, status = meta.lstrip(":").split(" ")
        if status != "M" or old_mode != new_mode or old_mode not in FILE_MODES:
            raise Doubt(f"rule 2: {path}: status {status}, modes {old_mode}->{new_mode}")
        paths.append(path)
    numstat = git(repo, *DIFF, "--numstat", "-z", f"{ship}..{head}")
    for entry in filter(None, numstat.decode("utf-8").split("\0")):
        if entry.startswith("-\t"):
            raise Doubt(f"rule 2: binary change: {entry.split(chr(9))[-1]}")
    report.append(f"rule 2: {len(paths)} modified regular text file(s)")

    # Rules 3 and 4: agent, config and non-doc Markdown paths.
    context_lines = []
    for path in paths:
        kind = path_rule(path)
        if kind is None:
            raise Doubt(f"rules 3-4: {path} is agent, config, Markdown outside docs or unsupported")
        if kind == "doc":
            report.append(f"rule 4: {path}: docs")
            continue
        # Rule 5: every added and removed line is a plain whole-line comment.
        token = LINE_COMMENT[PurePosixPath(path).suffix[1:]]
        lines = changed_lines(repo, ship, head, path)
        if not lines:
            raise Doubt(f"rule 5: {path}: no line changes found")
        for line, number in lines:
            sha, side = (head, "<head>") if line[0] == "+" else (ship, "<ship head>")
            reason = check_comment(token, line)
            if not reason and continued(repo, sha, path, number):
                reason = "the line before it ends with a line continuation"
            if reason:
                raise Doubt(f"rule 5: {path}:{number} at {side}: {reason}: {line!r}")
            context_lines.append(f"  {path}:{number} at {side}: {line}")
        report.append(f"rule 5: {path}: {len(lines)} whole-line comment change(s)")
    if context_lines:
        report.append(
            "confirm no listed file is configuration, and no listed line sits inside a string, heredoc or"
            " block comment or is a directive or comment a tool reads:"
        )
        return CHECK_CONTEXT, report + context_lines
    return CARRY, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=".")
    parser.add_argument("ship_head")
    parser.add_argument("head")
    args = parser.parse_args(argv)
    try:
        status, report = classify(args.repo, args.ship_head, args.head)
    except (Doubt, ValueError, UnicodeDecodeError) as error:
        print(f"REJECT: {error}\nRun a normal review round.")
        return REJECT
    print("\n".join(report))
    print("CARRY" if status == CARRY else "CHECK CONTEXT before carrying")
    return status


if __name__ == "__main__":
    sys.exit(main())
