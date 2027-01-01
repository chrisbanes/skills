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
PLANNED_AGAINST = re.compile(
    r"^\*\*Planned against:\*\*\s+.+\bat\s+`?([0-9a-f]{40}|[0-9a-f]{64})`?\s*$"
)
FIELD = re.compile(r"^\*\*([^*]+):\*\*\s*(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
SLICE_HEADING = re.compile(r"^(#{3,4})\s+\d+\.\s+(.+)$")
SLICES_SECTION = re.compile(r"^(#{2,3})\s+Implementation slices\s*$", re.IGNORECASE)
ACCEPTANCE_SECTION = re.compile(r"^(#{2,3})\s+Acceptance coverage\s*$", re.IGNORECASE)
SEP_CELL = re.compile(r"^\s*:?-{1,}:?\s*$")
LIST_MARKER = re.compile(r"([-+*]|[0-9]{1,9}[.)])( +|$)")
THEMATIC_BREAK = re.compile(r"^([-*_])(?:\s*\1){2,}\s*$")
FenceState = Tuple[Optional[Tuple[str, int, Optional[int]]], Tuple[int, ...]]
EMPTY_FENCE: FenceState = (None, ())


def _strip_ticks(value: str) -> str:
    return value.strip().strip("`").strip()


def _parse_depends(raw: str) -> List[str]:
    cleaned = _strip_ticks(raw)
    if cleaned.lower() == "none":
        return []
    return [_strip_ticks(part) for part in raw.split(",") if _strip_ticks(part)]


def _is_table_separator(row: str) -> bool:
    stripped = row.strip()
    if not stripped.startswith("|"):
        return False
    inner = stripped.strip("|")
    cells = inner.split("|")
    return bool(cells) and all(SEP_CELL.match(cell) for cell in cells)


def _heading_depth(line: str) -> Optional[int]:
    m = HEADING_RE.match(line)
    return len(m.group(1)) if m else None


def _parse_fence_opener(text: str) -> Optional[Tuple[str, int]]:
    if text and text[0] in ("`", "~"):
        ch = text[0]
        count = len(text) - len(text.lstrip(ch))
        if count >= 3 and (ch == "~" or "`" not in text[count:]):
            return ch, count
    return None


def _update_fence(raw: str, state: FenceState) -> Tuple[FenceState, bool]:
    """Update CommonMark fence and list state; return (next_state, is_fence_delimiter)."""
    fence, list_cols = state
    expanded = raw.expandtabs(4)
    stripped = expanded.strip()
    indent = len(expanded) - len(expanded.lstrip(" "))

    if fence is not None:
        ch, min_len, list_content_col = fence
        if list_content_col is not None and stripped and indent < list_content_col:
            fence = None
        else:
            if (
                len(stripped) >= min_len
                and set(stripped) == {ch}
                and (list_content_col is None or indent <= list_content_col + 3)
            ):
                return (None, list_cols), True
            return (fence, list_cols), False

    if not stripped:
        return (None, list_cols), False

    active_cols = list(list_cols)
    while active_cols and indent < active_cols[-1]:
        active_cols.pop()

    opener = _parse_fence_opener(stripped)
    if opener is not None:
        list_content_col = active_cols[-1] if active_cols else None
        return ((opener[0], opener[1], list_content_col), tuple(active_cols)), True

    col = indent
    can_open_fence = False
    while not THEMATIC_BREAK.match(expanded[col:]):
        m = LIST_MARKER.match(expanded, col)
        if not m:
            break
        marker, spaces = m.group(1), m.group(2)
        if m.end() == len(expanded) or len(spaces) >= 5:
            active_cols.append(col + len(marker) + 1)
            can_open_fence = False
            break
        col = m.end()
        active_cols.append(col)
        can_open_fence = True

    if can_open_fence:
        opener = _parse_fence_opener(expanded[col:].rstrip())
        if opener is not None:
            return ((opener[0], opener[1], active_cols[-1]), tuple(active_cols)), True

    return (None, tuple(active_cols)), False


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


def validate_plan(text: str, required_format: Optional[str] = None) -> Dict[str, object]:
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
    fence_state: FenceState = EMPTY_FENCE
    slices_start: Optional[int] = None
    slices_depth: Optional[int] = None
    acceptance_start: Optional[int] = None
    acceptance_depth: Optional[int] = None
    stray_task_ids = False

    for idx, raw in enumerate(lines):
        stripped = raw.strip()
        fence_state, is_fence = _update_fence(raw, fence_state)
        if is_fence or fence_state[0] is not None:
            continue
        m_slices = SLICES_SECTION.match(stripped)
        if slices_start is None and m_slices:
            slices_start = idx
            slices_depth = len(m_slices.group(1))
        m_acc = ACCEPTANCE_SECTION.match(stripped)
        if acceptance_start is None and m_acc:
            acceptance_start = idx
            acceptance_depth = len(m_acc.group(1))
        if slices_start is None:
            m_sha = PLANNED_AGAINST.match(stripped)
            if m_sha:
                planned_sha = m_sha.group(1)
            m_field = FIELD.match(stripped)
            if m_field:
                key = m_field.group(1).strip()
                header_fields[key] = m_field.group(2).strip()
                if key == "Task ID":
                    stray_task_ids = True

    if not planned_sha:
        errors.append("missing or invalid `**Planned against:** <branch> at <40- or 64-char SHA>`")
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
        if required_format == "full":
            errors.append("full plan requires an `Implementation slices` section")
        if stray_task_ids:
            errors.append(
                "found `**Task ID:**` declarations without an `Implementation slices` section"
            )
        return {
            "ok": not errors,
            "mode": mode,
            "format": "compact",
            "tasks": [],
            "ready": [],
            "order": [],
            **({"errors": errors} if errors else {}),
        }

    if required_format == "compact":
        errors.append("compact plan must not contain an `Implementation slices` section")

    # Parse slices until a heading at or above the enclosing slices section depth.
    assert slices_depth is not None
    slice_blocks: List[Tuple[str, Dict[str, str]]] = []
    current_title: Optional[str] = None
    current_fields: Dict[str, str] = {}
    last_field: Optional[str] = None
    fence_state = EMPTY_FENCE
    for raw in lines[slices_start + 1 :]:
        stripped = raw.strip()
        fence_state, is_fence = _update_fence(raw, fence_state)
        if is_fence or fence_state[0] is not None:
            continue
        m_slice = SLICE_HEADING.match(stripped)
        if m_slice and len(m_slice.group(1)) > slices_depth:
            if current_title is not None:
                slice_blocks.append((current_title, current_fields))
            current_title = m_slice.group(2).strip()
            current_fields = {}
            last_field = None
            continue
        depth = _heading_depth(stripped)
        if depth is not None:
            if depth <= slices_depth:
                break
            # Unnumbered subheading inside slices section: stop field continuation
            # without terminating slice parsing for later numbered slices.
            last_field = None
            continue
        if current_title is not None:
            if not stripped:
                last_field = None
                continue
            m_field = FIELD.match(stripped)
            if m_field:
                field_key = m_field.group(1).strip()
                last_field = field_key
                current_fields[field_key] = m_field.group(2).strip()
            elif last_field == "Depends on":
                sep = " " if current_fields[last_field] else ""
                current_fields[last_field] = f"{current_fields[last_field]}{sep}{stripped}"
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
        assert acceptance_depth is not None
        data_rows = 0
        fence_state = EMPTY_FENCE
        for raw in lines[acceptance_start + 1 :]:
            stripped = raw.strip()
            fence_state, is_fence = _update_fence(raw, fence_state)
            if is_fence or fence_state[0] is not None:
                continue
            depth = _heading_depth(stripped)
            if depth is not None and depth <= acceptance_depth:
                break
            if stripped.startswith("|") and not _is_table_separator(stripped):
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
    parser.add_argument(
        "--format",
        choices=("full", "compact"),
        default=None,
        help="require a specific plan format",
    )
    args = parser.parse_args()

    try:
        text = sys.stdin.read() if args.plan == "-" else Path(args.plan).read_text(encoding="utf-8")
    except OSError as error:
        parser.exit(1, f"{parser.prog}: {error}\n")

    result = validate_plan(text, required_format=args.format)
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
