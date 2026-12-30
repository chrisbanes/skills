#!/usr/bin/env python3
"""Validate a to-plan Markdown draft's marker, metadata, and task DAG."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import deque
from pathlib import Path
from typing import Dict, List, Optional, Tuple


CONVERSATION_MARKER = re.compile(
    r"^<!-- to-plan:conversation-plan:v1 id=([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}) -->$"
)
TRACKER_MARKER = "<!-- to-plan:implementation-plan:v2 -->"
PLANNED_AGAINST = re.compile(r"^\*\*Planned against:\*\*\s+.+\bat\s+`?([0-9a-f]{40})`?\s*$")
LOCAL_STATE = re.compile(r"^\*\*Local state:\*\*\s+(\S.*)$")
FIELD = re.compile(r"^\*\*([^*]+):\*\*\s*(.*)$")
SLICE_HEADING = re.compile(r"^#{3,4}\s+\d+\.\s+(.+)$")
SLICES_SECTION = re.compile(r"^#{2,3}\s+Implementation slices\s*$")
ACCEPTANCE_SECTION = re.compile(r"^#{2,3}\s+Acceptance coverage\s*$")
SECTION_HEADING = re.compile(r"^#{2,3}\s+")


def _strip_ticks(value: str) -> str:
    return value.strip().strip("`").strip()


def _parse_depends(raw: str) -> List[str]:
    cleaned = _strip_ticks(raw)
    if cleaned.lower() == "none":
        return []
    return [_strip_ticks(part) for part in raw.split(",") if _strip_ticks(part)]


def _toposort(deps: Dict[str, List[str]]) -> Tuple[List[str], List[str]]:
    """Return (topological_order, cycle_nodes) using Kahn's algorithm."""
    in_degree = {node: len(prereqs) for node, prereqs in deps.items()}
    dependents: Dict[str, List[str]] = {node: [] for node in deps}
    for node, prereqs in deps.items():
        for prereq in prereqs:
            if prereq in dependents:
                dependents[prereq].append(node)

    queue = deque(node for node, deg in in_degree.items() if deg == 0)
    order: List[str] = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for nxt in dependents[current]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    cycle = [node for node, deg in in_degree.items() if deg > 0]
    return order, cycle


def validate_plan(text: str) -> Dict[str, object]:
    lines = text.replace("\r\n", "\n").split("\n")
    errors: List[str] = []

    nonempty = [(idx, line.strip()) for idx, line in enumerate(lines, 1) if line.strip()]
    if not nonempty:
        return {"ok": False, "errors": ["plan is empty"]}

    first_line = nonempty[0][1]
    mode: Optional[str] = None
    if first_line == TRACKER_MARKER:
        mode = "tracker"
    elif CONVERSATION_MARKER.match(first_line):
        mode = "conversation"
    else:
        errors.append(
            "first non-empty line must be a valid v1 conversation-plan (with lowercase UUIDv4 id) "
            "or v2 implementation-plan marker"
        )

    header_fields: Dict[str, str] = {}
    planned_sha: Optional[str] = None
    in_code_fence = False
    slices_start: Optional[int] = None
    acceptance_start: Optional[int] = None

    for idx, raw in enumerate(lines):
        stripped = raw.strip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue
        if slices_start is None and SLICES_SECTION.match(stripped):
            slices_start = idx
        if acceptance_start is None and ACCEPTANCE_SECTION.match(stripped):
            acceptance_start = idx
        if slices_start is None:
            m_sha = PLANNED_AGAINST.match(stripped)
            if m_sha:
                planned_sha = m_sha.group(1)
            m_field = FIELD.match(stripped)
            if m_field:
                header_fields[m_field.group(1).strip()] = m_field.group(2).strip()

    if not planned_sha:
        errors.append("missing or invalid `**Planned against:** <branch> at <40-char SHA>`")
    if "Local state" not in header_fields or not header_fields["Local state"]:
        errors.append("missing `**Local state:**` header")

    if mode == "tracker":
        rev = header_fields.get("Revision", "")
        if not rev.isdigit() or int(rev) < 1:
            errors.append("tracker plan requires positive integer `**Revision:**`")
        for req in ("Supersedes", "Issue", "Publication mode"):
            if not header_fields.get(req):
                errors.append(f"tracker plan requires `**{req}:**`")

    if slices_start is None:
        if mode == "tracker":
            errors.append("tracker plan requires an `Implementation slices` section")
        return {
            "ok": not errors,
            "mode": mode,
            "format": "compact",
            "tasks": [],
            "ready": [],
            "order": [],
            **({"errors": errors} if errors else {}),
        }

    # Parse slices until the next top-level (## / ###) non-slice section.
    slice_blocks: List[Tuple[str, Dict[str, str]]] = []
    current_title: Optional[str] = None
    current_fields: Dict[str, str] = {}
    in_code_fence = False
    for raw in lines[slices_start + 1 :]:
        stripped = raw.strip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue
        m_slice = SLICE_HEADING.match(stripped)
        if m_slice:
            if current_title is not None:
                slice_blocks.append((current_title, current_fields))
            current_title = m_slice.group(1).strip()
            current_fields = {}
            continue
        if SECTION_HEADING.match(stripped):
            break
        if current_title is not None:
            m_field = FIELD.match(stripped)
            if m_field:
                current_fields[m_field.group(1).strip()] = m_field.group(2).strip()
    if current_title is not None:
        slice_blocks.append((current_title, current_fields))

    if not slice_blocks:
        errors.append("`Implementation slices` section contains no numbered slices")

    deps: Dict[str, List[str]] = {}
    seen_ids: Dict[str, str] = {}
    for title, fields in slice_blocks:
        raw_id = fields.get("Task ID", "")
        task_id = _strip_ticks(raw_id)
        if not task_id:
            errors.append(f"slice `{title}` is missing `**Task ID:**`")
            continue
        if task_id.lower() == "none":
            errors.append(f"slice `{title}` uses reserved Task ID `none`")
            continue
        if task_id in seen_ids:
            errors.append(f"duplicate Task ID `{task_id}` (in `{seen_ids[task_id]}` and `{title}`)")
            continue
        seen_ids[task_id] = title

        if "Depends on" not in fields or not fields["Depends on"].strip():
            errors.append(f"slice `{task_id}` is missing `**Depends on:**`")
            deps[task_id] = []
        else:
            deps[task_id] = _parse_depends(fields["Depends on"])

        for req_field in ("Files and symbols", "Validate"):
            if not fields.get(req_field, "").strip():
                errors.append(f"slice `{task_id}` is missing `**{req_field}:**`")

    for task_id, prereqs in deps.items():
        for prereq in prereqs:
            if prereq == task_id:
                errors.append(f"slice `{task_id}` cannot depend on itself")
            elif prereq not in deps:
                errors.append(f"slice `{task_id}` depends on undeclared Task ID `{prereq}`")

    order, cycle = _toposort({k: [p for p in v if p in deps] for k, v in deps.items()})
    if cycle:
        errors.append(f"dependency cycle involving: {', '.join(cycle)}")

    if acceptance_start is None:
        errors.append("full plan requires an `Acceptance coverage` section")
    else:
        data_rows = 0
        for raw in lines[acceptance_start + 1 :]:
            stripped = raw.strip()
            if SECTION_HEADING.match(stripped):
                break
            if stripped.startswith("|") and not re.match(r"^\|\s*[-:]+", stripped):
                data_rows += 1
        if data_rows < 2:  # header row + at least 1 coverage row
            errors.append("`Acceptance coverage` table requires at least one criterion row")

    ready = [task_id for task_id, prereqs in deps.items() if not prereqs]
    result: Dict[str, object] = {
        "ok": not errors,
        "mode": mode,
        "format": "full",
        "tasks": list(deps.keys()),
        "ready": ready,
        "order": order if not cycle else [],
    }
    if errors:
        result["errors"] = errors
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", nargs="?", default="-", help="plan Markdown file, or - for stdin")
    args = parser.parse_args()

    try:
        text = sys.stdin.read() if args.plan == "-" else Path(args.plan).read_text(encoding="utf-8")
    except OSError as error:
        parser.exit(1, f"{parser.prog}: {error}\n")

    result = validate_plan(text)
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
