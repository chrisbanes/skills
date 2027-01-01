#!/usr/bin/env python3
"""Run Gradle commands with bounded diagnostics and wrapper-owned logs."""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import errno
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from ctypes import wintypes
from dataclasses import dataclass
from heapq import merge
from pathlib import Path
from typing import Any, Literal, Mapping, TypedDict, Union, cast


MAX_SUMMARY_BYTES = 16_384
MAX_DIAGNOSTICS = 8
MAX_STORED_FINGERPRINTS = 256
MAX_LEDGER_RUNS = 64
MAX_FAILED_TASKS = 16
MAX_FAILED_TASK_BYTES = 512
MAX_EXCERPT_LINES = 12
MAX_EXCERPT_LINE_BYTES = 512
MAX_FAILURE_BLOCK_LINES = 64
MAX_RECOVERY_REASON_BYTES = 1024
RUN_IDENTITY_FIELDS = (
    "sequence", "wrapper_pid", "child_pid", "started_at", "cwd", "scope", "question", "command", "log",
)
STATUS_OWNER_FIELDS = (
    "owner_lock_held", "recovery_marker_present", "wrapper_pid_presence", "child_pid_presence",
)
HEARTBEAT_DELAYS = (30.0, 60.0, 120.0, 300.0)
WORKFLOW_ID = re.compile(r"[a-z0-9]{32}\Z")
ANSI_ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")
FAILED_TASK = re.compile(r"^> Task (:[^\s]+) FAILED$", re.MULTILINE)
WARNING = re.compile(r"(?:\bwarning\b|\bdeprecat(?:ed|ion)\b|^w:)", re.IGNORECASE)
SOURCE_FAILURE = re.compile(
    r"(?:^e:|\berror:|^\S+\s+>\s+.+\s+FAILED$|\bOperation not permitted\b|\bPermission denied\b|\bAccessDeniedException\b)",
    re.IGNORECASE,
)
FAILURE = re.compile(r"^FAILURE:|^\* What went wrong:", re.IGNORECASE)
AUTHORIZATION_VALUE = re.compile(
    r"(\bauthorization\s*:\s*)(?:bearer\s+)?[^\r\n]+", re.IGNORECASE
)
AUTHORIZATION_KEY_VALUE = re.compile(
    r"(\bauthorization(?:\\?[\"'])?\s*[:=]\s*)(?:bearer\s+)?[^\r\n]+", re.IGNORECASE
)
BEARER_VALUE = re.compile(r"(\bbearer[ \t]+)[A-Za-z0-9._~+/-]+=*", re.IGNORECASE)
SECRET_KEY_VOCABULARY = r"(?:password|passwd|token|secret|credential|api[{separator}]?key)"
PLAIN_SECRET_KEY = SECRET_KEY_VOCABULARY.format(separator="-_.")
SPACED_SECRET_KEY = SECRET_KEY_VOCABULARY.format(separator="-_. ")
SECRET_VALUE = r"(?P<value>(?:[^\r\n]*[:=][^\S\r\n]*[\r\n]\s*)*[^\r\n]+)"
# Check the vocabulary separately so overlapping key runs cannot cause backtracking on untrusted logs.
SECRET_ASSIGNMENT = re.compile(
    rf"""((?:(?P<quote>["'])(?=[\w.-]*?{PLAIN_SECRET_KEY})[\w.-]+(?P=quote)"""
    rf"|(?<![\w.-])(?=[\w.-]*?{PLAIN_SECRET_KEY})[\w.-]+)\s*[:=]\s*){SECRET_VALUE}",
    re.IGNORECASE,
)
SPACED_SECRET_ASSIGNMENT = re.compile(
    rf"""((?:(?P<quote>\\["'])(?=[\w .-]*?{SPACED_SECRET_KEY})[\w.-]+(?:[ ][\w.-]+)*(?P=quote)"""
    rf"""|(?P<plain_quote>["'])(?=[\w .-]*?{SPACED_SECRET_KEY})[\w.-]+(?:[ ][\w.-]+)+(?P=plain_quote)"""
    rf"|(?<![\w.-])(?=[\w.-]*?{SPACED_SECRET_KEY})[\w.-]+[ ]key(?:[.-][\w.-]*)?)\s*[:=]\s*){SECRET_VALUE}",
    re.IGNORECASE,
)
STRICT_URL_PASSWORD = re.compile(r"(://[^:/@?#\s]*:)([^@/?#\s]+)(@)")
URL_USER = re.compile(r"://[^:/@\s]*:")
URL_PASSWORD_STOP = re.compile(r"[@\s]")
LINE_END = re.compile(r"[\r\n]")
# Well-known credential shapes that are masked even without a key name beside them.
TOKEN_SHAPE = re.compile(
    r"\b(?:gh[opsur]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,}|glpat-[A-Za-z0-9_-]{20,}"
    r"|(?:AKIA|ASIA)[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{35}|xox[abeoprs]-[A-Za-z0-9-]{10,}"
    r"|npm_[A-Za-z0-9]{36}|sk-(?:ant-|proj-)?[A-Za-z0-9_-]{32,}"
    r"|eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})"
)
PRIVATE_KEY_BEGIN = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
PRIVATE_KEY_END = re.compile(r"-----END [A-Z0-9 ]*PRIVATE KEY-----")
PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)", re.DOTALL
)
ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
SECRET_ENV_NAME = re.compile(SECRET_KEY_VOCABULARY.format(separator="_"), re.IGNORECASE)
# shortcut: shorter values are left unmasked to avoid masking common words; raise if a short secret leaks.
MIN_EXACT_SECRET_LENGTH = 8
# Exact secret values for this process, longest first; set once per run before any output.
exact_secrets: tuple[str, ...] = ()


def default_root() -> Path:
    return Path(tempfile.gettempdir()) / "gradle-run"


def normalize(text: str) -> str:
    return " ".join(ANSI_ESCAPE.sub("", text).split())


def redact_strict_url_passwords(text: str) -> str:
    parts = []
    end = 0
    overlaps = merge(
        AUTHORIZATION_VALUE.finditer(text), SECRET_ASSIGNMENT.finditer(text),
        key=lambda match: match.start(),
    )
    overlap = None
    for match in STRICT_URL_PASSWORD.finditer(text):
        if match.start() < end:
            continue
        parts.extend((text[end:match.start(2)], "[REDACTED]"))
        end = match.start(3)
        password_and_at = match[2] + match[3]
        assignment = AUTHORIZATION_VALUE.search(password_and_at) or SECRET_ASSIGNMENT.search(password_and_at)
        if assignment is not None:
            line_break = LINE_END.search(text, end)
            line_end = line_break.start() if line_break else len(text)
            end = line_end
            if overlap is None:
                overlap = next(overlaps, None)
            # Keep a forward-only scan because an assignment may continue on the next line.
            while overlap is not None and overlap.start() < end:
                end = max(end, overlap.end())
                overlap = next(overlaps, None)
            if end > line_end:
                parts.extend(("".join(LINE_END.findall(text[line_end:end])), "[REDACTED]"))
    parts.append(text[end:])
    return "".join(parts)


def redact_url_passwords(text: str) -> str:
    # Keep this forward-only to stay linear: never rescan to the next "@" or whitespace from each "://".
    parts: list[str] = []
    end = pos = 0
    stop = -1
    while (match := URL_USER.search(text, pos)) is not None:
        start = match.end()
        if stop < start:  # the next "@" or whitespace only moves forward, so cache it
            found = URL_PASSWORD_STOP.search(text, start)
            stop = found.start() if found else len(text)
        if start < stop < len(text) and text[stop] == "@":
            parts.extend((text[end:start], "[REDACTED]"))
            end = stop
            pos = stop + 1
        else:
            pos = match.start() + 1
    parts.append(text[end:])
    return "".join(parts)


def redact(text: str) -> str:
    def redact_assignment(match: re.Match[str]) -> str:
        return match[1] + "".join(LINE_END.findall(match["value"])) + "[REDACTED]"

    for value in exact_secrets:
        text = text.replace(value, "[REDACTED]")
    text = PRIVATE_KEY_BLOCK.sub("[REDACTED]", text)
    text = TOKEN_SHAPE.sub("[REDACTED]", text)
    # Mask standard userinfo before assignment matching and handle legacy URL forms afterward.
    text = redact_strict_url_passwords(text)
    text = AUTHORIZATION_VALUE.sub(r"\1[REDACTED]", text)
    text = SECRET_ASSIGNMENT.sub(redact_assignment, text)
    text = BEARER_VALUE.sub(r"\1[REDACTED]", text)
    text = redact_url_passwords(text)
    # The second assignment pass runs after all baseline masking and only adds masks.
    text = SPACED_SECRET_ASSIGNMENT.sub(redact_assignment, text)
    # Runs on main's output and only replaces text with a mask, so it cannot unmask anything.
    return AUTHORIZATION_KEY_VALUE.sub(r"\1[REDACTED]", text)


def fingerprint(text: str) -> str:
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


def shortened(text: str, max_bytes: int) -> str:
    encoded = text.encode("utf-8", errors="replace")
    if len(encoded) <= max_bytes:
        return encoded.decode("utf-8")
    return encoded[: max_bytes - 3].decode("utf-8", errors="ignore") + "..."


def managed_root(root: Path) -> Path:
    resolved_root = root.resolve(strict=False)
    temporary_root = Path(tempfile.gettempdir()).resolve()
    try:
        resolved_root.relative_to(temporary_root)
    except ValueError as error:
        raise ValueError("managed root must be inside the OS temporary directory") from error
    return resolved_root


def workflow_path(root: Path, workflow: str) -> Path:
    if not WORKFLOW_ID.fullmatch(workflow):
        raise ValueError("invalid workflow identifier")
    root = managed_root(root)
    candidate = root / workflow
    if candidate.resolve(strict=False).parent != root:
        raise ValueError("invalid workflow path")
    return candidate


def finished_path(root: Path, workflow: str) -> Path:
    directory = workflow_path(root, workflow)
    return directory.with_name(f"{workflow}.finished")


def lock_path(root: Path, workflow: str) -> Path:
    directory = workflow_path(root, workflow)
    return directory.with_name(f"{workflow}.lock")


class WorkflowBusy(ValueError):
    pass


class Overlapped(ctypes.Structure):
    _fields_ = [
        ("Internal", ctypes.c_size_t), ("InternalHigh", ctypes.c_size_t),
        ("Offset", wintypes.DWORD), ("OffsetHigh", wintypes.DWORD),
        ("hEvent", wintypes.HANDLE),
    ]


def windows_file_lock(fd: int, *, read_only: bool, unlock: bool = False) -> None:
    import msvcrt

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = msvcrt.get_osfhandle(fd)
    offset = ctypes.byref(Overlapped())
    arguments = (wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(Overlapped))
    if unlock:
        call = kernel.UnlockFileEx
        call.argtypes = arguments
        flags = ()
    else:
        call = kernel.LockFileEx
        call.argtypes = (wintypes.HANDLE, wintypes.DWORD, *arguments[1:])
        flags = (0x1 if read_only else 0x1 | 0x2,)  # Fail immediately, exclusive for writers.
    call.restype = wintypes.BOOL
    if not call(handle, *flags, 0, 1, 0, offset):
        error = ctypes.get_last_error()
        if not unlock and error == 33:  # ERROR_LOCK_VIOLATION
            raise WorkflowBusy("workflow is busy")
        raise ctypes.WinError(error)


class WorkflowLock:
    def __init__(self, path: Path, *, read_only: bool = False) -> None:
        self.path = path
        self.read_only = read_only
        self.file: Any | None = None

    def __enter__(self) -> None:
        try:
            mode = "rb" if self.read_only else "a+b"
            self.file = self.path.open(mode)
        except OSError as error:
            if self.file is not None:
                self.file.close()
            raise ValueError("workflow lock is unavailable") from error

        try:
            if sys.platform == "win32":
                windows_file_lock(self.file.fileno(), read_only=self.read_only)
            elif os.name == "posix":
                import fcntl

                mode = fcntl.LOCK_SH if self.read_only else fcntl.LOCK_EX
                fcntl.flock(self.file.fileno(), mode | fcntl.LOCK_NB)
            else:
                raise ValueError("workflow locking is unsupported on this platform")
        except ValueError:
            self.file.close()
            self.file = None
            raise
        except OSError as error:
            self.file.close()
            self.file = None
            if os.name == "posix" and error.errno in (errno.EACCES, errno.EAGAIN):
                raise WorkflowBusy("workflow is busy") from error
            raise ValueError("workflow lock is unavailable") from error

    def __exit__(self, _exc_type: object, _exc: object, _traceback: object) -> None:
        if self.file is None:
            return
        try:
            if sys.platform == "win32":
                windows_file_lock(self.file.fileno(), read_only=self.read_only, unlock=True)
            elif os.name == "posix":
                import fcntl

                fcntl.flock(self.file.fileno(), fcntl.LOCK_UN)
        finally:
            self.file.close()
            self.file = None


def read_finished(path: Path, workflow: str) -> bool:
    if path.is_symlink():
        raise ValueError("managed workflow tombstone is invalid")
    try:
        value = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return False
    except OSError as error:
        raise ValueError("managed workflow tombstone is unavailable") from error
    if value != f"{workflow}\n":
        raise ValueError("managed workflow tombstone is invalid")
    return True


def atomic_write_text(path: Path, value: str) -> None:
    handle = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False,
    )
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(value)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_finished(path: Path, workflow: str) -> None:
    atomic_write_text(path, f"{workflow}\n")


def finite_json_number(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite JSON number")
    return number


class RunIdentity(TypedDict):
    sequence: int
    wrapper_pid: int
    child_pid: int | None
    started_at: float
    cwd: str
    scope: Literal["targeted", "broad"]
    question: str
    command: str
    log: str


class _RunResultOptions(TypedDict, total=False):
    interrupted_signal: int
    cleanup_error: str


class RunResult(_RunResultOptions):
    exit_status: int


class _ExecutionMetadata(TypedDict, total=False):
    elapsed_seconds: float
    warning_fingerprints: list[str]
    failure_fingerprints: list[str]


class ExecutionRun(RunIdentity, _ExecutionMetadata):
    exit_status: int
    result: RunResult


class CompletedRun(ExecutionRun):
    state: Literal["completed"]


class InterruptedRun(ExecutionRun):
    state: Literal["interrupted"]
    interrupted_signal: int


class AbandonedResult(TypedDict):
    outcome: Literal["unknown"]


class AbandonedRun(RunIdentity):
    state: Literal["abandoned"]
    result: AbandonedResult
    recovery_reason: str


TerminalRun = Union[CompletedRun, InterruptedRun, AbandonedRun]


class StoredFingerprint(TypedDict):
    occurrences: int
    excerpt: str


class _LedgerOptions(TypedDict, total=False):
    active_run: RunIdentity | None
    runs_truncated: int
    command_fingerprints: dict[str, int]
    command_fingerprints_truncated: int
    failure_fingerprints: dict[str, StoredFingerprint]
    failure_fingerprints_truncated_occurrences: int
    warning_fingerprints: dict[str, StoredFingerprint]
    warning_fingerprints_truncated_occurrences: int


class Ledger(_LedgerOptions):
    version: Literal[1]
    workflow: str
    runs: list[TerminalRun]
    run_count: int


@dataclass(frozen=True)
class SettledLedger:
    ledger: Ledger


@dataclass(frozen=True)
class ActiveLedger:
    ledger: Ledger
    active: RunIdentity


@dataclass(frozen=True)
class UncertainLedger:
    observed_run: object
    has_active: bool
    latest: TerminalRun | None = None


def read_ledger(directory: Path) -> SettledLedger | ActiveLedger | UncertainLedger:
    path = directory / "ledger.json"
    try:
        ledger: object = json.loads(
            path.read_text(encoding="utf-8"),
            parse_float=finite_json_number, parse_constant=finite_json_number,
        )
    except (OSError, ValueError) as error:
        raise ValueError("managed workflow ledger is unavailable") from error
    if (
        not isinstance(ledger, dict)
        or ledger.get("workflow") != directory.name
        or not isinstance(ledger.get("runs"), list)
    ):
        raise ValueError("managed workflow ledger is invalid")
    runs = ledger["runs"]
    active = ledger.get("active_run")
    has_active = active is not None
    observed_run = active if has_active else runs[-1] if runs else None
    count = ledger.get("run_count")
    truncated = ledger.get("runs_truncated", 0)
    if not (
        type(ledger.get("version")) is int and ledger["version"] == 1
        and type(count) is int and type(truncated) is int and truncated >= 0
        and len(runs) == min(count, MAX_LEDGER_RUNS) and count == truncated + len(runs)
    ):
        return UncertainLedger(observed_run, has_active)
    latest = None
    for sequence, entry in enumerate(runs, start=truncated + 1):
        latest = parse_terminal_run(entry, sequence)
        if latest is None:
            return UncertainLedger(observed_run, has_active)

    # Keep the on-disk representation, including fields older readers ignored.
    validated = cast(Ledger, ledger)
    if not has_active:
        return SettledLedger(validated)
    identity = parse_run_identity(active)
    if identity is None or identity.keys() != set(RUN_IDENTITY_FIELDS) or identity["sequence"] != count + 1:
        return UncertainLedger(observed_run, has_active, latest)
    return ActiveLedger(validated, identity)


def write_ledger(directory: Path, ledger: Ledger) -> None:
    atomic_write_text(directory / "ledger.json", json.dumps(ledger, indent=2, sort_keys=True) + "\n")


def create_workflow(root: Path) -> int:
    workflow, directory = new_workflow(root)
    print(json.dumps({"workflow": workflow, "directory": str(directory)}, sort_keys=True))
    return 0


def new_workflow(root: Path) -> tuple[str, Path]:
    root = managed_root(root)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    for _ in range(10):
        workflow = secrets.token_hex(16)
        directory = root / workflow
        if finished_path(root, workflow).exists():
            continue
        try:
            directory.mkdir(mode=0o700)
        except FileExistsError:
            continue
        with WorkflowLock(lock_path(root, workflow)):
            write_ledger(
                directory,
                {
                    "version": 1,
                    "workflow": workflow,
                    "runs": [],
                    "run_count": 0,
                    "command_fingerprints": {},
                    "failure_fingerprints": {},
                    "warning_fingerprints": {},
                },
            )
        return workflow, directory
    raise ValueError("could not create a unique workflow")


@dataclass
class Diagnostics:
    failed_tasks: list[str]
    failed_tasks_truncated: bool
    warning_fingerprints: dict[str, dict[str, Any]]
    warning_fingerprints_truncated: int
    failure_fingerprints: dict[str, dict[str, Any]]
    failure_fingerprints_truncated: int
    excerpt: list[str]


class ProcessInterrupted(Exception):
    def __init__(self, signum: int) -> None:
        super().__init__(f"received signal {signum}")
        self.signum = signum


def add_fingerprint(items: dict[str, dict[str, Any]], text: str) -> int:
    value = fingerprint(text)
    if value in items:
        items[value]["count"] += 1
        return 0
    if len(items) >= MAX_STORED_FINGERPRINTS:
        return 1
    items[value] = {"count": 1, "excerpt": shortened(normalize(text), 256)}
    return 0


def extract_diagnostics(log: Path) -> Diagnostics:
    failed_tasks: list[str] = []
    failed_task_values: set[str] = set()
    failed_tasks_truncated = False
    warnings: dict[str, dict[str, Any]] = {}
    warning_overflow = 0
    source_failures: dict[str, dict[str, Any]] = {}
    source_failure_overflow = 0
    standalone_failures: dict[str, dict[str, Any]] = {}
    standalone_failure_overflow = 0
    failure_blocks: dict[str, dict[str, Any]] = {}
    failure_block_overflow = 0
    saw_failure_block = False
    failure_block: list[str] | None = None
    failure_block_truncated = False
    warning_excerpts: list[tuple[int, str]] = []
    failure_excerpts: list[tuple[int, str]] = []
    tail: deque[str] = deque(maxlen=MAX_EXCERPT_LINES)

    def finish_failure_block() -> None:
        nonlocal failure_block, failure_block_overflow, failure_block_truncated
        if failure_block is None:
            return
        if failure_block_truncated:
            failure_block.append("... diagnostic block truncated ...")
        failure_block_overflow += add_fingerprint(failure_blocks, "\n".join(failure_block))
        failure_block = None
        failure_block_truncated = False

    in_private_key = False
    with log.open(encoding="utf-8", errors="replace") as lines:
        for line_number, raw_line in enumerate(lines):
            if in_private_key or PRIVATE_KEY_BEGIN.search(raw_line):
                # Lines are redacted one at a time, so mask every line of a key block.
                in_private_key = not PRIVATE_KEY_END.search(raw_line)
                raw_line = "[REDACTED]"
            line = redact(normalize(raw_line))
            if not line:
                continue
            bounded_line = shortened(line, MAX_EXCERPT_LINE_BYTES)
            tail.append(bounded_line)

            task = FAILED_TASK.fullmatch(line)
            if task and task.group(1) not in failed_task_values:
                if len(failed_tasks) < MAX_FAILED_TASKS:
                    value = task.group(1)
                    failed_task_values.add(value)
                    shortened_value = shortened(value, MAX_FAILED_TASK_BYTES)
                    failed_tasks.append(shortened_value)
                    failed_tasks_truncated |= shortened_value != value
                else:
                    failed_tasks_truncated = True

            is_warning = bool(WARNING.search(line))
            is_source_failure = bool(SOURCE_FAILURE.search(line))
            is_failure = bool(is_source_failure or FAILURE.search(line) or " FAILED" in line)
            if is_warning:
                warning_overflow += add_fingerprint(warnings, line)
            if is_failure and len(failure_excerpts) < MAX_EXCERPT_LINES:
                failure_excerpts.append((line_number, bounded_line))
            elif is_warning and not is_failure and len(warning_excerpts) < MAX_EXCERPT_LINES:
                warning_excerpts.append((line_number, bounded_line))

            if line.startswith("* What went wrong:"):
                finish_failure_block()
                saw_failure_block = True
                failure_block = [line]
                continue
            if failure_block is not None:
                if line.startswith("* "):
                    finish_failure_block()
                else:
                    if len(failure_block) < MAX_FAILURE_BLOCK_LINES:
                        failure_block.append(bounded_line)
                    else:
                        failure_block_truncated = True
                    continue
            if is_source_failure:
                source_failure_overflow += add_fingerprint(source_failures, line)
            elif FAILURE.search(line):
                standalone_failure_overflow += add_fingerprint(standalone_failures, line)

    finish_failure_block()
    secondary_failures = failure_blocks if saw_failure_block else standalone_failures
    failure_overflow = source_failure_overflow + (
        failure_block_overflow if saw_failure_block else standalone_failure_overflow
    )
    failures = dict(source_failures)
    for value, item in secondary_failures.items():
        if len(failures) < MAX_STORED_FINGERPRINTS:
            failures[value] = item
        else:
            failure_overflow += item["count"]
    warning_slots = min(len(warning_excerpts), MAX_EXCERPT_LINES // 2)
    failures_for_excerpt = failure_excerpts[:MAX_EXCERPT_LINES - warning_slots]
    excerpts = sorted(failures_for_excerpt + warning_excerpts[:MAX_EXCERPT_LINES - len(failures_for_excerpt)])
    return Diagnostics(
        failed_tasks=failed_tasks,
        failed_tasks_truncated=failed_tasks_truncated,
        warning_fingerprints=warnings,
        warning_fingerprints_truncated=warning_overflow,
        failure_fingerprints=failures,
        failure_fingerprints_truncated=failure_overflow,
        excerpt=[line for _, line in excerpts] or list(tail),
    )


def summary_fingerprints(items: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {"fingerprint": value, "count": item["count"], "excerpt": item["excerpt"]}
        for value, item in list(items.items())[:MAX_DIAGNOSTICS]
    ]


def merge_fingerprints(
    history: dict[str, StoredFingerprint],
    current: dict[str, dict[str, Any]],
    truncated_occurrences: int,
) -> int:
    for value, item in current.items():
        if value in history:
            history[value]["occurrences"] += item["count"]
        elif len(history) < MAX_STORED_FINGERPRINTS:
            history[value] = {"occurrences": item["count"], "excerpt": item["excerpt"]}
        else:
            truncated_occurrences += item["count"]
    return truncated_occurrences


def record_command(ledger: Ledger, command: list[str]) -> bool:
    value = hashlib.sha256(
        json.dumps(command, ensure_ascii=False, separators=(",", ":")).encode("utf-8", errors="surrogatepass")
    ).hexdigest()
    history = ledger.setdefault("command_fingerprints", {})
    if value in history:
        history[value] += 1
        return True
    if len(history) < MAX_STORED_FINGERPRINTS:
        history[value] = 1
    else:
        ledger["command_fingerprints_truncated"] = (
            ledger.get("command_fingerprints_truncated", 0) + 1
        )
    return False


def append_run(ledger: Ledger, entry: TerminalRun) -> None:
    ledger["run_count"] = entry["sequence"]
    ledger["runs"].append(entry)
    overflow = len(ledger["runs"]) - MAX_LEDGER_RUNS
    if overflow > 0:
        del ledger["runs"][:overflow]
        ledger["runs_truncated"] = ledger.get("runs_truncated", 0) + overflow


def prune_logs(directory: Path, ledger: Ledger) -> None:
    retained = {run["log"] for run in ledger["runs"]}
    for log in directory.glob("*.log"):
        if log.is_file() and log.name not in retained:
            log.unlink(missing_ok=True)
    retained_locks = {
        f"{run['sequence']:04d}.{suffix}"
        for run in ledger["runs"]
        for suffix in ("run.lock", "recovery.run.lock")
    }
    for run_lock in directory.glob("*.run.lock"):
        if run_lock.name not in retained_locks:
            run_lock.unlink(missing_ok=True)


def display_command(command: list[str]) -> str:
    return shortened(" ".join(redact(argument) for argument in command), 1024)


def is_gradle_launcher(command: str) -> bool:
    name = Path(command).name
    return name == "gradle" or name.startswith("gradlew")


def effective_command(command: list[str]) -> list[str]:
    """Add safe Gradle defaults without overriding an explicit scan choice."""
    if not is_gradle_launcher(command[0]):
        raise ValueError("command must start with a Gradle launcher")
    effective = list(command)
    try:
        separator = effective.index("--", 1)
    except ValueError:
        separator = len(effective)
    gradle_arguments = effective[:separator]
    defaults: list[str] = []
    if "--console" not in gradle_arguments and not any(
        item.startswith("--console=") for item in gradle_arguments
    ):
        defaults.append("--console=plain")
    if "--scan" not in gradle_arguments and "--no-scan" not in gradle_arguments:
        defaults.append("--no-scan")
    effective[separator:separator] = defaults
    return effective


def bounded_summary(payload: Mapping[str, Any], max_bytes: int = MAX_SUMMARY_BYTES) -> dict[str, Any]:
    summary = dict(payload)
    encoded = json.dumps(summary, sort_keys=True, separators=(",", ":")).encode("utf-8")
    payload_limit = max_bytes - 1
    if "workflow" in summary:
        if len(encoded) > payload_limit:
            summary = {
                key: summary[key]
                for key in ("workflow", "state", "run", "result", "result_sequence",
                            "reason", "recovery_reason", "cleanup_error", *STATUS_OWNER_FIELDS)
                if key in summary
            }
            for key in ("reason", "recovery_reason", "cleanup_error"):
                if key in summary:
                    summary[key] = shortened(summary[key], 128)
            summary["summary_truncated"] = True
        return summary
    if len(encoded) > payload_limit:
        summary["excerpt"] = []
        summary["warning_fingerprints"] = summary.get("warning_fingerprints", [])[:2]
        summary["failure_fingerprints"] = summary.get("failure_fingerprints", [])[:2]
        encoded = json.dumps(summary, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(encoded) > payload_limit:
        summary["command"] = shortened(str(summary.get("command", "")), 256)
        encoded = json.dumps(summary, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(encoded) > payload_limit:
        fallback = {
            "command": shortened(str(summary.get("command", "")), 128),
            "exit_status": summary.get("exit_status"),
            "failed_tasks": list(summary.get("failed_tasks", []))[:2],
            "log": shortened(str(summary.get("log", "")), 256),
            "summary_truncated": True,
        }
        for key in ("interrupted_signal", "launch_error", "cleanup_error"):
            if key in summary:
                fallback[key] = summary[key]
        summary = fallback
    return summary


def emit_summary(summary: Mapping[str, Any]) -> None:
    print(json.dumps(bounded_summary(summary), sort_keys=True, separators=(",", ":")))


def without_log_path(message: str, log: Path) -> str:
    return message.replace(repr(str(log)), repr(log.name)).replace(str(log), log.name)


def cleanup_diagnostic(error: OSError) -> str:
    message = str(error)
    for filename in (error.filename, error.filename2):
        if filename:
            message = without_log_path(message, Path(os.fsdecode(filename)))
    return shortened(redact(message), 1024)


def emit_heartbeat(
    child: subprocess.Popen[bytes], sequence: int, delay: float, workflow: str = ""
) -> None:
    if child.poll() is None:
        location = f" in workflow {workflow}" if workflow else ""
        print(
            f"gradle-run: still running {sequence:04d}{location} ({delay:.0f}s); output is in managed log",
            file=sys.stderr,
            flush=True,
        )


class _WaitInterruptGate:
    def __init__(self) -> None:
        self.pending_signal: int | None = None
        self.waiting = False

    def __enter__(self) -> None:
        self.waiting = True
        if self.pending_signal is not None:
            self.waiting = False
            raise ProcessInterrupted(self.pending_signal)

    def __exit__(self, _exc_type: object, _exc: object, _traceback: object) -> None:
        self.waiting = False


_active_wait_gate: _WaitInterruptGate | None = None


HEARTBEAT_JOIN_TIMEOUT_SECONDS = 0.2


def wait_for_child(child: subprocess.Popen[bytes], sequence: int, workflow: str = "") -> int:
    gate = _active_wait_gate
    if gate is not None:
        gate.waiting = False
    timers = [
        threading.Timer(delay, emit_heartbeat, args=(child, sequence, delay, workflow))
        for delay in HEARTBEAT_DELAYS
    ]
    for timer in timers:
        timer.daemon = True
        timer.start()
    interrupted = False
    try:
        with gate if gate is not None else contextlib.nullcontext():
            return child.wait()
    except BaseException:
        interrupted = True
        raise
    finally:
        for timer in timers:
            timer.cancel()
        if interrupted:
            deadline = time.monotonic() + HEARTBEAT_JOIN_TIMEOUT_SECONDS
            for timer in timers:
                timer.join(max(0.0, deadline - time.monotonic()))
        else:
            for timer in timers:
                timer.join()


class ProcessLaunchOptions(TypedDict, total=False):
    start_new_session: bool
    creationflags: int


def process_launch_options(platform: str) -> ProcessLaunchOptions:
    if platform == "posix":
        return {"start_new_session": True}
    if platform == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    raise ValueError("isolated process groups are unsupported on this platform")


POSIX_TERMINATION_GRACE_SECONDS = 5


def terminate_child(
    child: subprocess.Popen[bytes], *, isolated_process_group: bool = False
) -> None:
    def terminate_direct_child() -> None:
        if child.poll() is not None:
            return
        child.terminate()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()

    def terminate_windows_tree() -> None:
        if child.poll() is not None:
            return
        try:
            child.send_signal(signal.CTRL_BREAK_EVENT)
        except OSError:
            pass
        try:
            subprocess.run(
                ["taskkill", "/PID", str(child.pid), "/T", "/F"],
                check=False,
                stderr=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                timeout=5,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()

    if not isolated_process_group:
        terminate_direct_child()
        return
    if sys.platform == "win32":
        terminate_windows_tree()
        return
    if os.name != "posix":
        terminate_direct_child()
        return

    process_group = child.pid

    def group_exists() -> bool:
        try:
            os.killpg(process_group, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

    try:
        os.killpg(process_group, signal.SIGTERM)
    except ProcessLookupError:
        child.wait()
        return

    deadline = time.monotonic() + POSIX_TERMINATION_GRACE_SECONDS
    while group_exists() and time.monotonic() < deadline:
        child.poll()
        time.sleep(0.05)
    if group_exists():
        try:
            os.killpg(process_group, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if child.poll() is None:
        child.wait()


def read_env_file(path: Path) -> dict[str, str]:
    """Read literal NAME=VALUE lines; errors name a line or variable, never a value."""
    try:
        text = path.expanduser().read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ValueError(f"cannot read --env-file: {type(error).__name__}") from None
    values: dict[str, str] = {}
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith(("export ", "export\t")):
            line = line[len("export"):].lstrip(" \t")
        name, separator, value = line.partition("=")
        if not separator or not ENV_NAME.match(name):
            raise ValueError(f"--env-file line {number} is not NAME=VALUE")
        quote = value[:1]
        if quote in ("'", '"'):
            if len(value) < 2 or not value.endswith(quote):
                if quote in value[1:]:
                    raise ValueError(f"--env-file {name} has unexpected text after quoted value")
                raise ValueError(f"--env-file {name} has an unterminated quoted value")
            inner = value[1:-1]
            if quote in inner:
                raise ValueError(f"--env-file {name} has unexpected text after quoted value")
            if quote == '"' and ("$" in inner or "`" in inner):
                raise ValueError(f"--env-file {name} uses shell expansion; give a literal value")
            value = inner
        else:
            if "'" in value or '"' in value:
                raise ValueError(f"--env-file {name} has unexpected quotes in unquoted value")
            if re.search(r"[ \t]#", value):
                raise ValueError(f"--env-file {name} has an inline comment")
            if "$" in value or "`" in value:
                raise ValueError(f"--env-file {name} uses shell expansion; give a literal value")
        values[name] = value
    return values


def secret_values(loaded: Mapping[str, str]) -> tuple[str, ...]:
    """Every env-file value, plus process variables whose names mark them as secrets."""
    values = set(loaded.values()) | {
        value for name, value in os.environ.items() if SECRET_ENV_NAME.search(name)
    }
    # Log lines are whitespace-normalized before masking, so mask that form too.
    candidates = values | {normalize(value) for value in values}
    return tuple(sorted(
        (value for value in candidates if len(value) >= MIN_EXACT_SECRET_LENGTH),
        key=len, reverse=True,
    ))


def prepared_command(arguments: argparse.Namespace) -> list[str]:
    command = list(arguments.command)
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        raise ValueError("missing command; refusing direct Gradle fallback")
    if not arguments.question.strip():
        raise ValueError("verification question must be non-empty")
    return effective_command(command)


def run_command(root: Path, arguments: argparse.Namespace) -> int:
    global exact_secrets
    command = prepared_command(arguments)
    loaded = read_env_file(arguments.env_file) if arguments.env_file else {}
    exact_secrets = secret_values(loaded)
    environment = {**os.environ, **loaded} if loaded else None
    one_call = arguments.workflow is None
    if one_call:
        arguments.workflow, _ = new_workflow(root)
        # Report the ID before Gradle starts so a lost call can still be recovered.
        print(f"gradle-run: workflow {arguments.workflow}", file=sys.stderr, flush=True)
    directory = workflow_path(root, arguments.workflow)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("unknown or invalid workflow identifier")
    with WorkflowLock(lock_path(root, arguments.workflow)):
        exit_status, summary = run_locked(root, arguments, command, environment)
        if one_call:
            # Report the ID so a failed run can continue in the same workflow.
            summary = {**summary, "workflow": arguments.workflow}
            if exit_status == 0:
                try:
                    remove_workflow(root, arguments.workflow)
                except OSError as error:
                    summary["cleanup_error"] = cleanup_diagnostic(error)
                else:
                    summary["finished"] = True
    print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
    return exit_status


def run_locked(
    root: Path,
    arguments: argparse.Namespace,
    command: list[str],
    environment: dict[str, str] | None = None,
) -> tuple[int, dict[str, Any]]:
    global _active_wait_gate
    directory = workflow_path(root, arguments.workflow)
    ledger = require_settled_ledger(directory)
    prior_failures = set(ledger.get("failure_fingerprints", {}))
    repeated_command = record_command(ledger, command)
    sequence = ledger["run_count"] + 1
    with WorkflowLock(directory / f"{sequence:04d}.run.lock"):
        log = directory / f"{sequence:04d}.log"
        started = time.monotonic()
        output: Any | None = None

        child: subprocess.Popen[bytes] | None = None
        interruption: ProcessInterrupted | None = None
        launch_error: OSError | None = None
        exit_status = 125
        cleanup_started = False
        gate = _WaitInterruptGate()
        active_run: RunIdentity | None = None
        handled_signals = (signal.SIGINT, signal.SIGTERM)
        previous_handlers = {
            handled_signal: signal.getsignal(handled_signal)
            for handled_signal in handled_signals
        }

        def interrupt_child(signum: int, _frame: Any) -> None:
            if cleanup_started or (child is not None and child.returncode is not None):
                return
            if gate.pending_signal is None:
                gate.pending_signal = signum
            if gate.waiting:
                gate.waiting = False
                raise ProcessInterrupted(gate.pending_signal)

        for handled_signal in handled_signals:
            signal.signal(handled_signal, interrupt_child)
        previous_gate = _active_wait_gate
        _active_wait_gate = gate
        try:
            try:
                active_run = {
                    "sequence": sequence,
                    "wrapper_pid": os.getpid(),
                    "child_pid": None,
                    "started_at": time.time(),
                    "cwd": shortened(os.getcwd(), 1024),
                    "scope": arguments.scope,
                    "question": shortened(redact(arguments.question), 1024),
                    "command": display_command(command),
                    "log": log.name,
                }
                ledger["active_run"] = active_run
                write_ledger(directory, ledger)
                try:
                    output = log.open("wb")
                except OSError as error:
                    launch_error = error
                else:
                    with output:
                        try:
                            child = subprocess.Popen(
                                command,
                                env=environment,
                                stdout=output,
                                stderr=subprocess.STDOUT,
                                **process_launch_options(os.name),
                            )
                        except OSError as error:
                            launch_error = error
                        else:
                            active_run["child_pid"] = child.pid
                            write_ledger(directory, ledger)
                            with gate:
                                exit_status = wait_for_child(child, sequence, arguments.workflow)
                if gate.pending_signal is not None:
                    raise ProcessInterrupted(gate.pending_signal)
                cleanup_started = True
            except ProcessInterrupted as error:
                cleanup_started = True
                interruption = error
                if child is not None:
                    terminate_child(child, isolated_process_group=True)
            except BaseException:
                cleanup_started = True
                if child is not None:
                    terminate_child(child, isolated_process_group=True)
                raise

            elapsed = time.monotonic() - started
            diagnostics = (
                extract_diagnostics(log) if launch_error is None
                else Diagnostics([], False, {}, 0, {}, 0, [])
            )
            warning_items = diagnostics.warning_fingerprints
            failure_items = diagnostics.failure_fingerprints
            repeated_primary_failure = bool(
                failure_items and next(iter(failure_items)) in prior_failures
            )
            ledger["warning_fingerprints_truncated_occurrences"] = ledger.get(
                "warning_fingerprints_truncated_occurrences", 0
            ) + merge_fingerprints(
                ledger.setdefault("warning_fingerprints", {}),
                warning_items,
                diagnostics.warning_fingerprints_truncated,
            )
            ledger["failure_fingerprints_truncated_occurrences"] = ledger.get(
                "failure_fingerprints_truncated_occurrences", 0
            ) + merge_fingerprints(
                ledger.setdefault("failure_fingerprints", {}),
                failure_items,
                diagnostics.failure_fingerprints_truncated,
            )
            interrupted_signal = interruption.signum if interruption is not None else (
                -exit_status if exit_status < 0 else None
            )
            if interruption is not None:
                exit_status = 128 + interruption.signum
            summary = {
                "command": display_command(command),
                "elapsed_seconds": round(elapsed, 3),
                "exit_status": exit_status,
                "excerpt": diagnostics.excerpt,
                "failed_tasks": diagnostics.failed_tasks,
                "failed_tasks_truncated": diagnostics.failed_tasks_truncated,
                "failure_fingerprints": summary_fingerprints(failure_items),
                "failure_fingerprints_truncated": diagnostics.failure_fingerprints_truncated,
                "log": log.name,
                "repeated_command": repeated_command,
                "repeated_primary_failure": repeated_primary_failure,
                "scope": arguments.scope,
                "warning_fingerprints": summary_fingerprints(warning_items),
                "warning_fingerprints_truncated": diagnostics.warning_fingerprints_truncated,
            }
            if interrupted_signal is not None:
                summary["interrupted_signal"] = interrupted_signal
            if launch_error is not None:
                summary["launch_error"] = shortened(redact(without_log_path(str(launch_error), log)), 1024)
                if output is not None:
                    try:
                        log.unlink(missing_ok=True)
                    except OSError as error:
                        summary["cleanup_error"] = cleanup_diagnostic(error)
            # Leave room for status identity within the same output bound.
            summary = bounded_summary(summary, MAX_SUMMARY_BYTES // 2)
            assert active_run is not None
            execution: ExecutionRun = {
                **active_run,
                "elapsed_seconds": round(elapsed, 3),
                "exit_status": exit_status,
                "failure_fingerprints": list(failure_items)[:MAX_DIAGNOSTICS],
                "warning_fingerprints": list(warning_items)[:MAX_DIAGNOSTICS],
                # Bounding always retains the exit status.
                "result": cast(RunResult, summary),
            }
            terminal: CompletedRun | InterruptedRun
            if interrupted_signal is None:
                terminal = {**execution, "state": "completed"}
            else:
                terminal = {
                    **execution, "state": "interrupted", "interrupted_signal": interrupted_signal,
                }
            append_run(ledger, terminal)
            ledger.pop("active_run", None)
            write_ledger(directory, ledger)
            try:
                prune_logs(directory, ledger)
            except OSError as error:
                summary["cleanup_error"] = cleanup_diagnostic(error)
                summary = bounded_summary(summary, MAX_SUMMARY_BYTES // 2)
                terminal["result"] = cast(RunResult, summary)
                write_ledger(directory, ledger)
            return exit_status, summary
        finally:
            _active_wait_gate = previous_gate
            for handled_signal, previous_handler in previous_handlers.items():
                signal.signal(handled_signal, previous_handler)


def finish_workflow(root: Path, workflow: str) -> int:
    directory = workflow_path(root, workflow)
    if directory.is_symlink() or (not directory.is_dir() and not read_finished(finished_path(root, workflow), workflow)):
        raise ValueError("unknown workflow identifier")
    with WorkflowLock(lock_path(root, workflow)):
        return finish_locked(root, workflow)


def valid_stored_result(result: object) -> bool:
    if not isinstance(result, dict) or type(result.get("exit_status")) is not int:
        return False
    for key in ("excerpt", "failed_tasks", "warning_fingerprints", "failure_fingerprints"):
        values = result.get(key, [])
        if not isinstance(values, list):
            return False
        if key in ("excerpt", "failed_tasks"):
            if not all(isinstance(value, str) for value in values):
                return False
        elif not all(
            isinstance(value, dict)
            and isinstance(value.get("fingerprint"), str)
            and type(value.get("count")) is int
            and value["count"] > 0
            and isinstance(value.get("excerpt"), str)
            for value in values
        ):
            return False
    # A stored result was already bounded before its atomic write.
    return len(json.dumps(result, sort_keys=True, separators=(",", ":")).encode("utf-8")) < MAX_SUMMARY_BYTES // 2


def parse_terminal_run(entry: object, sequence: int) -> TerminalRun | None:
    if not isinstance(entry, dict):
        return None
    identity = parse_run_identity(entry)
    if identity is None or identity["sequence"] != sequence:
        return None
    state = entry.get("state")
    result = entry.get("result")
    if state == "abandoned":
        reason = entry.get("recovery_reason")
        if (
            entry.keys() == {*RUN_IDENTITY_FIELDS, "state", "result", "recovery_reason"}
            and valid_bounded_text(reason, MAX_RECOVERY_REASON_BYTES)
            and result == {"outcome": "unknown"}
        ):
            return cast(AbandonedRun, entry)
        return None
    exit_status = entry.get("exit_status")
    if not (
        state in ("completed", "interrupted") and isinstance(result, dict)
        and valid_stored_result(result) and type(exit_status) is int and result["exit_status"] == exit_status
    ):
        return None
    if state == "completed":
        if exit_status >= 0 and "interrupted_signal" not in entry and "interrupted_signal" not in result:
            return cast(CompletedRun, entry)
        return None
    interrupted_signal = entry.get("interrupted_signal")
    if (
        type(interrupted_signal) is int and type(result.get("interrupted_signal")) is int
        and interrupted_signal == result["interrupted_signal"] > 0
        and interrupted_signal in signal.valid_signals()
        and exit_status in (-interrupted_signal, 128 + interrupted_signal)
    ):
        return cast(InterruptedRun, entry)
    return None


def require_settled_ledger(directory: Path) -> Ledger:
    state = read_ledger(directory)
    if not isinstance(state, SettledLedger):
        raise ValueError("workflow has an uncertain run; inspect status before recovery")
    return state.ledger


def valid_pid(pid: object) -> bool:
    maximum = 0xFFFFFFFF if sys.platform == "win32" else 0x7FFFFFFF
    return type(pid) is int and 0 < pid <= maximum


def valid_bounded_text(value: object, max_bytes: int) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        return len(value.encode("utf-8")) <= max_bytes
    except UnicodeEncodeError:
        return False


def parse_run_identity(run: object) -> RunIdentity | None:
    if not isinstance(run, dict):
        return None
    sequence = run.get("sequence")
    started = run.get("started_at")
    child = run.get("child_pid")
    if (
        type(sequence) is int and sequence > 0
        and valid_pid(run.get("wrapper_pid"))
        and "child_pid" in run
        and (child is None or (valid_pid(child) and child != run["wrapper_pid"]))
        and (type(started) is int or type(started) is float) and 0 < started <= sys.float_info.max
        and run.get("scope") in ("targeted", "broad")
        and all(valid_bounded_text(run.get(key), 1024) for key in ("cwd", "question", "command"))
        and run.get("log") == f"{sequence:04d}.log"
    ):
        return cast(RunIdentity, run)
    return None


def windows_process_presence(pid: int) -> str:
    query_limited_information = 0x1000
    invalid_parameter = 87
    still_active = 259
    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel.GetExitCodeProcess.restype = wintypes.BOOL
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle.restype = wintypes.BOOL
        handle = kernel.OpenProcess(query_limited_information, False, pid)
        if not handle:
            return "absent" if ctypes.get_last_error() == invalid_parameter else "unverifiable"
        exit_code = wintypes.DWORD()
        try:
            if kernel.GetExitCodeProcess(handle, ctypes.byref(exit_code)) and exit_code.value == still_active:
                return "live"
            # An exited handle can still refer to a process object for this PID.
            return "unverifiable"
        finally:
            kernel.CloseHandle(handle)
    except (AttributeError, OSError):
        return "unverifiable"


def process_presence(pid: int) -> str:
    if not valid_pid(pid):
        return "unverifiable"
    if sys.platform == "win32":
        return windows_process_presence(pid)
    if os.name != "posix":
        return "unverifiable"
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return "absent"
    except OSError:
        return "unverifiable"
    return "live"


def recovery_marker(directory: Path, sequence: int) -> Path:
    return directory / f"{sequence:04d}.recovery.run.lock"


def recover_workflow(root: Path, arguments: argparse.Namespace) -> int:
    workflow = arguments.workflow
    sequence = arguments.sequence
    reason = arguments.reason.strip()
    if sequence <= 0 or not reason or not arguments.no_live_descendants:
        raise ValueError("recovery requires a positive sequence, a reason and confirmation of no live descendants")
    try:
        reason.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("recovery reason must be valid UTF-8") from error
    recovery_reason = shortened(redact(reason), MAX_RECOVERY_REASON_BYTES)
    directory = workflow_path(root, workflow)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("unknown or invalid workflow identifier")
    workflow_lock = lock_path(root, workflow)
    if workflow_lock.is_symlink():
        raise ValueError("workflow lock is invalid")
    with WorkflowLock(workflow_lock):
        state = read_ledger(directory)
        if not isinstance(state, ActiveLedger) or state.active["sequence"] != sequence:
            raise ValueError("workflow does not have the expected recoverable active run")
        ledger, active = state.ledger, state.active
        owner_lock = directory / f"{sequence:04d}.run.lock"
        if owner_lock.is_symlink():
            raise ValueError("run-owner lock is invalid")
        # Retain the marker through refusal and settlement so a status reader
        # can distinguish recovery even after the owner lock is released.
        try:
            with recovery_marker(directory, sequence).open("xb"):
                pass
        except FileExistsError:
            pass
        except OSError as error:
            raise ValueError("could not mark recovery ownership") from error
        with WorkflowLock(owner_lock):
            for owner in ("wrapper_pid", "child_pid"):
                pid = active[owner]
                if pid is not None:
                    presence = process_presence(pid)
                    if presence != "absent":
                        raise ValueError(f"recovery refused: {owner} {pid} is {presence}")
            result: AbandonedResult = {"outcome": "unknown"}
            append_run(ledger, {
                **active, "state": "abandoned", "result": result, "recovery_reason": recovery_reason,
            })
            del ledger["active_run"]
            write_ledger(directory, ledger)
            summary = {
                "workflow": workflow, "state": "abandoned", "result_sequence": sequence, "result": result,
            }
            try:
                prune_logs(directory, ledger)
            except OSError as error:
                summary["cleanup_error"] = cleanup_diagnostic(error)
            emit_summary(summary)
            if "cleanup_error" in summary:
                return 1
    return 0


def status_identity_value(value: object) -> str | int | float | None:
    if isinstance(value, str):
        if valid_bounded_text(value, 1024):
            return shortened(redact(value), 128)
    elif (type(value) is int or type(value) is float) and -sys.float_info.max <= value <= sys.float_info.max:
        return value
    return None


def owner_lock_held(path: Path) -> bool | None:
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            return None
        with WorkflowLock(path, read_only=True):
            return False
    except WorkflowBusy:
        return True
    except (OSError, ValueError):
        return None


def recovery_marker_present(path: Path) -> bool | None:
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return None


def still_active(directory: Path, active: RunIdentity) -> bool:
    # A marker can disappear after retention or finish. Verify the observed
    # identity is still active before classifying the held lock.
    try:
        current = read_ledger(directory)
        if isinstance(current, ActiveLedger):
            return current.active == active
        return isinstance(current, UncertainLedger) and current.has_active and current.observed_run == active
    except ValueError:
        return False


def status_snapshot(directory: Path, workflow: str, *, busy: bool) -> dict[str, Any]:
    snapshot: dict[str, Any] = {
        "workflow": workflow, "state": "uncertain", "run": None, "result": None,
        **dict.fromkeys(STATUS_OWNER_FIELDS),
    }
    try:
        state = read_ledger(directory)
    except ValueError as error:
        snapshot["reason"] = str(error)
        return snapshot
    if isinstance(state, UncertainLedger):
        latest = state.latest
        run = state.observed_run
        has_active = state.has_active
    else:
        runs = state.ledger["runs"]
        latest = runs[-1] if runs else None
        has_active = isinstance(state, ActiveLedger)
        run = state.active if isinstance(state, ActiveLedger) else latest
    if latest is not None:
        snapshot["result_sequence"] = latest["sequence"]
        if latest["state"] == "abandoned":
            snapshot["result"] = latest["result"]
            snapshot["recovery_reason"] = redact(latest["recovery_reason"])
        else:
            log = directory / latest["log"]
            result = {**latest["result"], "log": log.name}
            launch_error = result.get("launch_error")
            if isinstance(launch_error, str):
                stored_log = latest["result"].get("log")
                if isinstance(stored_log, str) and Path(stored_log).name == log.name:
                    launch_error = without_log_path(launch_error, Path(stored_log))
                result["launch_error"] = without_log_path(launch_error, log)
            snapshot["result"] = bounded_summary(result, MAX_SUMMARY_BYTES // 2)
    if isinstance(run, dict):
        identity = {
            key: status_identity_value(run.get(key)) for key in RUN_IDENTITY_FIELDS
        }
        sequence = identity["sequence"]
        if type(sequence) is not int or sequence < 1 or identity["log"] != f"{sequence:04d}.log":
            identity["log"] = None
        snapshot["run"] = identity
    if has_active:
        snapshot["reason"] = "active run ownership is unverified"
        if isinstance(state, ActiveLedger):
            active = state.active
            sequence = active["sequence"]
            held = owner_lock_held(directory / f"{sequence:04d}.run.lock")
            marker = recovery_marker_present(recovery_marker(directory, sequence))
            child_pid = active["child_pid"]
            snapshot.update(
                owner_lock_held=held,
                recovery_marker_present=marker,
                wrapper_pid_presence=process_presence(active["wrapper_pid"]),
                child_pid_presence=process_presence(child_pid) if child_pid is not None else None,
            )
            if busy and held is True and marker is False and still_active(directory, active):
                snapshot["state"] = "running"
                snapshot.pop("reason")
        else:
            snapshot["reason"] = "active run identity is incomplete or invalid"
    elif isinstance(state, SettledLedger):
        snapshot["state"] = latest["state"] if latest is not None else "idle"
    else:
        snapshot["reason"] = "latest run has no recorded terminal result"
    return snapshot


def status_workflow(root: Path, workflow: str) -> int:
    directory = workflow_path(root, workflow)
    if not directory.exists():
        if not read_finished(finished_path(root, workflow), workflow):
            raise ValueError("unknown workflow identifier")
        emit_summary({"workflow": workflow, "state": "finished", "run": None, "result": None,
                      **dict.fromkeys(STATUS_OWNER_FIELDS)})
        return 0
    try:
        with WorkflowLock(lock_path(root, workflow), read_only=True):
            snapshot = status_snapshot(directory, workflow, busy=False)
    except WorkflowBusy:
        # Writers atomically replace the ledger; never wait on a running build.
        snapshot = status_snapshot(directory, workflow, busy=True)
    except ValueError:
        snapshot = {
            "workflow": workflow, "state": "uncertain", "reason": "workflow lock is unavailable",
            "run": None, "result": None, **dict.fromkeys(STATUS_OWNER_FIELDS),
        }
    emit_summary(snapshot)
    return 0


def finish_locked(root: Path, workflow: str) -> int:
    directory = workflow_path(root, workflow)
    tombstone = finished_path(root, workflow)
    if not directory.exists():
        if not read_finished(tombstone, workflow):
            raise ValueError("unknown workflow identifier")
        print(json.dumps({"already_finished": True, "finished": workflow}, sort_keys=True))
        return 0
    remove_workflow(root, workflow)
    print(json.dumps({"finished": workflow}, sort_keys=True))
    return 0


def remove_workflow(root: Path, workflow: str) -> None:
    """Delete a settled workflow behind a tombstone; the caller holds its lock."""
    directory = workflow_path(root, workflow)
    tombstone = finished_path(root, workflow)
    require_settled_ledger(directory)
    write_finished(tombstone, workflow)
    try:
        shutil.rmtree(directory)
    except BaseException:
        tombstone.unlink(missing_ok=True)
        raise


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--root", type=Path, default=default_root())
    commands = result.add_subparsers(dest="operation", required=True)
    commands.add_parser("create")
    run = commands.add_parser("run")
    run.add_argument("--workflow")
    run.add_argument("--env-file", type=Path)
    run.add_argument("--scope", choices=("broad", "targeted"), required=True)
    run.add_argument("--question", required=True)
    run.add_argument("command", nargs=argparse.REMAINDER)
    finish = commands.add_parser("finish")
    finish.add_argument("--workflow", required=True)
    status = commands.add_parser("status")
    status.add_argument("--workflow", required=True)
    recover = commands.add_parser("recover")
    recover.add_argument("--workflow", required=True)
    recover.add_argument("--sequence", type=int, required=True)
    recover.add_argument("--reason", required=True)
    recover.add_argument("--no-live-descendants", action="store_true", required=True)
    return result


def main(argv: list[str] | None = None) -> int:
    arguments = parser().parse_args(argv)
    try:
        if arguments.operation == "create":
            return create_workflow(arguments.root)
        if arguments.operation == "run":
            return run_command(arguments.root, arguments)
        if arguments.operation == "status":
            return status_workflow(arguments.root, arguments.workflow)
        if arguments.operation == "recover":
            return recover_workflow(arguments.root, arguments)
        return finish_workflow(arguments.root, arguments.workflow)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
