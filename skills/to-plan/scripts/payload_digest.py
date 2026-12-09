#!/usr/bin/env python3
"""Compute the tracker marker digest specified in references/github-mode.md."""

import argparse
import hashlib
import json
import sys
from pathlib import Path


PLAN_MARKER_PREFIX = "<!-- to-plan:implementation-plan:"
PLAN_HEADINGS = ("## Implementation plan", "## Fast path")


def normalized_payload(body: str) -> str:
    lines = body.replace("\r\n", "\n").split("\n")
    is_plan = any(line.startswith(PLAN_MARKER_PREFIX) for line in lines)
    for index, line in enumerate(lines):
        starts_payload = line in PLAN_HEADINGS if is_plan else line.startswith("<!-- ")
        if starts_payload:
            break
    else:
        if is_plan:
            raise ValueError("plan marker requires a ## Implementation plan or ## Fast path heading")
        raise ValueError("missing marker line in the decoded body")

    payload = lines[index:]
    if any(line.startswith("<details>") for line in lines[:index]):
        while payload[-1] == "":
            payload.pop()
        if payload.pop() != "</details>":
            raise ValueError("unclosed <details> wrapper: expected </details> as the last nonempty line")
    return "\n".join(payload)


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
        payload = normalized_payload(body)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")

    canonical = sha256(payload.rstrip("\n"))
    if args.legacy is None:
        print(json.dumps({"digest": canonical}))
        return 0

    accepted = args.legacy.removeprefix("sha256:") in {
        sha256(body), sha256(body.rstrip("\n")), sha256(payload), canonical,
    }
    print(json.dumps({"digest": canonical, "legacy_accepted": accepted}))
    return 0 if accepted else 1


if __name__ == "__main__":
    sys.exit(main())
