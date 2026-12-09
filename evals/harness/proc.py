from __future__ import annotations

import shlex
import subprocess
from pathlib import Path


COMMAND_OUTPUT_TIMEOUT_SECONDS = 30


def command_output(
    command: list[str],
    *,
    cwd: Path,
    timeout_seconds: int = COMMAND_OUTPUT_TIMEOUT_SECONDS,
    timeout_hint: str | None = None,
) -> str:
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            capture_output=True,
            check=True,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as error:
        message = (
            f"Command {shlex.join(command)} timed out after {timeout_seconds}s "
            f"in {cwd}."
        )
        if timeout_hint:
            message += f" {timeout_hint}"
        raise RuntimeError(message) from error
    return completed.stdout.strip()


def run_git(workspace: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=workspace,
        text=True,
        capture_output=True,
        check=True,
    )
