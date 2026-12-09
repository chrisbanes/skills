from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any


_FRONTMATTER = re.compile(rb"\A---\n(.*?)(\n---(?:\n|\Z))", re.DOTALL)
_CASES = Path(__file__).resolve().parents[1] / "cases"
_KOTLIN_IDENTIFIER_OR_CHAR = re.compile(r"`[^`\r\n]*`|'(?:\\(?:u[0-9a-fA-F]{4}|[^\r\n])|[^'\\\r\n])'")


class MissingFrontmatter(ValueError):
    """The document has no leading YAML frontmatter block."""


def split_frontmatter(source: bytes) -> tuple[bytes, bytes, bytes] | None:
    """Return the frontmatter, its closing delimiter, and the untouched body."""
    match = _FRONTMATTER.match(source)
    return (match[1], match[2], source[match.end():]) if match else None


def load_frontmatter(text: str) -> Any:
    import yaml

    parts = split_frontmatter(text.encode("utf-8"))
    if parts is None:
        raise MissingFrontmatter("missing YAML frontmatter")
    return yaml.safe_load(parts[0])


class InvalidExpectations(ValueError):
    """An evaluator-owned rule is malformed."""


def report_validation(case_id: str, failures: list[str]) -> int:
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print(f"validated {case_id}")
    return 0


def run_case_validator(
    argv: list[str],
    name: str,
    validate: Callable[[dict[str, Any], Path], list[str]],
) -> int:
    if len(argv) != 2:
        print(f"usage: {name} <case-id>", file=sys.stderr)
        return 2
    case_id = argv[1]
    expectation_path = _CASES / case_id / "expectations.json"
    try:
        expectations = json.loads(expectation_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"cannot read expectations for {case_id}: {error}", file=sys.stderr)
        return 2
    try:
        failures = validate(expectations, expectation_path)
    except InvalidExpectations as error:
        print(error, file=sys.stderr)
        return 2
    return report_validation(case_id, failures)


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate key: {key}")
        value[key] = item
    return value


def mask_kotlin_comments(subject: str, *, compact: bool = False) -> str:
    """Mask Kotlin comments, preserving offsets unless compact mode is requested."""
    chars = list(subject)
    index = 0
    while index < len(subject):
        if subject.startswith('"""', index):
            end = subject.find('"""', index + 3)
            index = len(subject) if end < 0 else end + 3
            continue
        if token := _KOTLIN_IDENTIFIER_OR_CHAR.match(subject, index):
            index = token.end()
            continue
        if subject[index] == '"':
            index += 1
            while index < len(subject):
                if subject[index] == "\\":
                    index += 2
                elif subject[index] == '"':
                    index += 1
                    break
                else:
                    index += 1
            continue
        start = index
        if subject.startswith("//", index):
            end = subject.find("\n", index)
            index = len(subject) if end < 0 else end
        elif subject.startswith("/*", index):
            depth = 1
            index += 2
            while index < len(subject) and depth:
                if subject.startswith("/*", index):
                    depth += 1
                    index += 2
                elif subject.startswith("*/", index):
                    depth -= 1
                    index += 2
                else:
                    index += 1
        else:
            index += 1
            continue
        for offset in range(start, index):
            if chars[offset] != "\n":
                if compact:
                    chars[offset] = ""
                elif chars[offset] != "\r":
                    chars[offset] = " "
    return "".join(chars)
