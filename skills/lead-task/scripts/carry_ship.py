#!/usr/bin/env python3
"""Decide whether a repair after `ship` changes only comments or docs.

Usage: carry_ship.py [--repo <path>] <ship head> <head>

Exit 0: carry `ship` (docs only). Exit 3: every other change is a whole-line,
non-directive comment; confirm each listed line's file context by hand before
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
    r"(?:(?:conftest|setup|noxfile)\.py|Package\.swift|.*\.config\.[cm]?[jt]s|\..*rc\.[cm]?js|[Gg]ulpfile\..*|Gruntfile\..*)\Z"
)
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
    r"|nolint|checkstyle|clang-|rubocop|frozen_string_literal|-\*-|\bvim?:|coding[:=]|output:|\+build"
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


def changed_lines(repo: str, ship: str, head: str, path: str) -> list[str]:
    patch = git(
        repo, "diff", "--unified=0", "--no-textconv", "--no-ext-diff", "--no-color",
        "--no-renames", f"{ship}..{head}", "--", path,
    )
    try:
        text = patch.decode("utf-8")
    except UnicodeDecodeError:
        raise Doubt(f"{path}: patch is not UTF-8")
    lines, in_hunk = [], False
    for line in text.split("\n"):
        if line.startswith("@@"):
            in_hunk = True
        elif in_hunk and line[:1] in ("+", "-"):
            lines.append(line)
        elif line.startswith("diff --git"):
            in_hunk = False
    return lines


def check_comment(token: str, line: str) -> str | None:
    """Return a rejection reason, or None for a whole-line non-directive comment."""
    body = line[1:].rstrip("\r")
    stripped = body.lstrip()
    if not stripped.startswith(token):
        return "not a whole-line comment"
    text = stripped[len(token):]
    if text.endswith("\\"):
        return "ends with a line continuation"
    if text.strip() and DIRECTIVE.match(text):
        return "directive, doc comment or tool-read comment"
    return None


def classify(repo: str, ship: str, head: str) -> tuple[int, list[str]]:
    report: list[str] = []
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
    raw = git(repo, "diff", "--no-renames", "--no-textconv", "--no-ext-diff", "--raw", "-z", f"{ship}..{head}")
    fields = raw.decode("utf-8", errors="strict").split("\0")
    paths = []
    for meta, path in zip(fields[0::2], fields[1::2]):
        old_mode, new_mode, _, _, status = meta.lstrip(":").split(" ")
        if status != "M" or old_mode != new_mode or old_mode not in FILE_MODES:
            raise Doubt(f"rule 2: {path}: status {status}, modes {old_mode}->{new_mode}")
        paths.append(path)
    numstat = git(repo, "diff", "--numstat", "--no-renames", "--no-textconv", "-z", f"{ship}..{head}")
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
        for line in lines:
            reason = check_comment(token, line)
            if reason:
                raise Doubt(f"rule 5: {path}: {reason}: {line!r}")
            context_lines.append(f"  {path} ({'<head>' if line[0] == '+' else '<ship head>'}): {line}")
        report.append(f"rule 5: {path}: {len(lines)} whole-line comment change(s)")
    if context_lines:
        report.append("confirm none of these lines sits inside a string, heredoc or block comment:")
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
    print("CARRY" if status == CARRY else "CHECK CONTEXT, then carry only if every line is outside them")
    return status


if __name__ == "__main__":
    sys.exit(main())
