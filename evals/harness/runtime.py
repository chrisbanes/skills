from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from evals.harness.cases import EvalCase
from evals.harness.records import (
    Events,
    FileToolEvent,
    ForcedTargetPreflight,
    RunConfig,
    RuntimeIsolation,
    ShellCommandEvent,
)


class Runtime(Protocol):
    """Adapter that hides one agent CLI's command line and event format."""

    name: str
    skill_dir: str
    answer_instruction: str

    def boundary_instruction(self, case: EvalCase) -> str: ...

    def version(self, executable: str, cwd: Path) -> str: ...

    def validate_reasoning(self, value: str) -> None: ...

    def check_workspace(self, workspace: Path) -> None:
        """Raise ValueError before staging when the workspace location is unsafe."""
        ...

    def edit_staged_skill(self, arm: str, skill_md: Path) -> None:
        """Adjust a freshly staged SKILL.md before the workspace baseline commit."""
        ...

    def forced_target_preflight(
        self,
        case: EvalCase,
        repo_root: Path,
        workspace: Path,
        skill_paths: tuple[Path, ...] | None,
    ) -> ForcedTargetPreflight: ...

    def build_subject_command(
        self,
        case: EvalCase,
        arm: str,
        repo_root: Path,
        workspace: Path,
        config: RunConfig,
        *,
        executable: str,
        skill_paths: tuple[Path, ...] | None,
    ) -> list[str]: ...

    def execute_subject(
        self, command: list[str], workspace: Path, timeout: int
    ) -> tuple[int, str, str, RuntimeIsolation | None]: ...

    def parse(
        self, stdout: str
    ) -> tuple[tuple[dict[str, Any], ...], dict[str, Any], dict[str, int]]: ...

    def commands(self, events: Events) -> tuple[ShellCommandEvent, ...]: ...

    def file_tool_actions(self, events: Events) -> tuple[FileToolEvent, ...]:
        """Return non-shell file tool calls."""
        ...

    def tool_call_count(self, events: Events) -> int: ...

    def turn_count(self, events: Events) -> int: ...

    def observed_skills(self, events: Events) -> list[str] | None: ...

    def skill_texts(self, events: Events) -> list[tuple[object, str]]: ...

    def skill_evidence_bytes(self, relative: Path, staged: bytes) -> bytes:
        """Return the part of a staged skill file that `skill_texts` can show."""
        ...

    def external_tool_attempts(self, events: Events) -> tuple[int, ...]:
        """Return the event sequence numbers of MCP or web tool attempts."""
        ...

    def permission_escalations(self, events: Events) -> tuple[int, ...]:
        """Return the event sequence numbers of permission escalation attempts."""
        ...

    def forced_instruction(self, case: EvalCase) -> str: ...

    def forced_target_observed(
        self, record: dict[str, Any], targets: list[dict[str, Any]]
    ) -> bool: ...

    def judge_process_options(self) -> dict[str, Any]:
        """Extra `subprocess.run` keyword arguments for the judge process."""
        ...

    def build_judge_command(
        self,
        packet_path: Path,
        repo_root: Path,
        config: Any,
        *,
        executable: str,
        skill_paths: tuple[Path, ...] | None,
    ) -> list[str]: ...
