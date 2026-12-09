#!/usr/bin/env python3
"""Compute the tracker marker digest specified in references/github-mode.md."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


PLAN_MARKER_PREFIX = "<!-- to-plan:implementation-plan:"
PLAN_HEADINGS = ("## Implementation plan", "## Fast path")
DETAILS_OPENER = re.compile(r"\s*<details[\s>]")


def normalized_payload(body: str) -> tuple[str, int]:
    """Return the extracted payload and LF count after any wrapper closer."""
    lines = body.replace("\r\n", "\n").split("\n")
    start = next((index for index, line in enumerate(lines) if line.startswith("<!-- ")), None)
    if start is None:
        raise ValueError("missing marker line in the decoded body")
    if lines[start].startswith(PLAN_MARKER_PREFIX):
        start = next((index for index, line in enumerate(lines) if line in PLAN_HEADINGS), None)
        if start is None:
            raise ValueError("plan marker requires a ## Implementation plan or ## Fast path heading")

    if not any(DETAILS_OPENER.match(line) for line in lines[:start]):
        return "\n".join(lines[start:]), 0

    closer = len(lines) - 1
    while lines[closer] == "":
        closer -= 1
    if lines[closer] != "</details>":
        raise ValueError("unclosed <details> wrapper: expected </details> as the last nonempty line")
    return "\n".join(lines[start:closer]), len(lines) - closer - 1


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("body", nargs="?", default="-", help="decoded UTF-8 body file, or - for stdin")
    parser.add_argument("--legacy", metavar="STORED", help="verify a stored legacy digest")
    args = parser.parse_args()

    try:
        body_bytes = sys.stdin.buffer.read() if args.body == "-" else Path(args.body).read_bytes()
        body = body_bytes.decode("utf-8")
        payload, trailing_wrapper_lfs = normalized_payload(body)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")

    canonical = sha256(payload.rstrip("\n"))
    if args.legacy is None:
        print(json.dumps({"digest": canonical}))
        return 0

    accepted = args.legacy.removeprefix("sha256:") in {
        sha256(body),
        sha256(body.rstrip("\n")),
        sha256(payload),
        sha256(payload + "\n" * trailing_wrapper_lfs),
        canonical,
    }
    print(json.dumps({"digest": canonical, "legacy_accepted": accepted}))
    return 0 if accepted else 1


if __name__ == "__main__":
    sys.exit(main())
