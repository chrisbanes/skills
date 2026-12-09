from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypedDict, cast


class ForcedTargetPreflight(TypedDict):
    valid: bool
    targets: list[dict[str, Any]]


class RuntimeIsolation(TypedDict):
    valid: bool
    expected_skills: list[str]
    init_skills: list[str]
    problems: dict[str, Any]


Events = list[dict[str, Any]] | tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class RunConfig:
    model: str
    reasoning: str
    timeout_seconds: int = 900


@dataclass(frozen=True)
class SubjectResult:
    case_id: str
    arm: str
    command: tuple[str, ...]
    workspace: Path
    returncode: int
    events: tuple[dict[str, Any], ...]
    final_output: dict[str, Any]
    usage: dict[str, int]
    changed_paths: tuple[str, ...]
    diff: str
    stdout: str
    stderr: str
    elapsed_seconds: float
    forced_target_preflight: ForcedTargetPreflight | None = None
    runtime: str = "codex"
    runtime_isolation: RuntimeIsolation | None = None

    @property
    def preflight_valid(self) -> bool:
        return (
            (self.forced_target_preflight is None or self.forced_target_preflight["valid"])
            and (self.runtime_isolation is None or self.runtime_isolation["valid"])
        )

    @property
    def recorded_preflight(self) -> dict[str, Any] | None:
        """Keep the existing result format, which nests failed isolation under preflight."""
        preflight = self.forced_target_preflight
        isolation = self.runtime_isolation
        if isolation is not None and not isolation["valid"]:
            return {
                "valid": False,
                "targets": preflight["targets"] if preflight is not None else [],
                "isolation": isolation,
            }
        return dict(preflight) if preflight is not None else None


def restore_preflight(
    recorded: object, *, forced: bool,
) -> tuple[ForcedTargetPreflight | None, RuntimeIsolation | None]:
    if not isinstance(recorded, dict):
        return None, None
    if "isolation" not in recorded:
        return cast(ForcedTargetPreflight, recorded), None
    # A forced run could only reach runtime isolation after passing target preflight.
    preflight = (
        ForcedTargetPreflight(valid=True, targets=recorded.get("targets", []))
        if forced else None
    )
    return preflight, cast(RuntimeIsolation, recorded["isolation"])


@dataclass(frozen=True)
class ShellCommandEvent:
    """One attempted shell command, normalized across runtimes.

    `command` is the raw command string, or its argv as a tuple. `status` is
    `completed` for a finished command, `in_progress` for a start notice, and
    `denied` for a command the runtime refused. `sequence` is the 1-based
    position of the source event, so callers can keep event order.
    """

    id: object
    command: str | tuple[str, ...] | None
    exit_code: int | None
    output: str | None
    status: str
    sequence: int


@dataclass(frozen=True)
class FileToolEvent:
    """One attempted non-shell file action, including runtime permission denials."""

    id: object
    tool: str
    path: str
    is_error: bool | None
    output: str | None
    status: str
    sequence: int
