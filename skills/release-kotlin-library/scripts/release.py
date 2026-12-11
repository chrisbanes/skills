#!/usr/bin/env python3
"""Prepare and verify a bounded Kotlin library release.

Adapted from Haze's ``scripts/release.py`` (Apache-2.0), commit
3eb4b565d8140ff7e3b7404864267967afc830e3. This helper keeps
the useful Gradle property, API snapshot, and changelog conventions, but
deliberately separates reversible preparation from publication.
"""

from __future__ import annotations

import argparse
import datetime as dt
import errno
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import uuid
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from functools import cached_property, partial
from pathlib import Path
from typing import BinaryIO, Iterable, Iterator, Literal, Mapping, Protocol, Sequence
from urllib.parse import unquote_to_bytes, urlsplit


VERSION = re.compile(r"^[0-9]+(?:\.[0-9]+)+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?$")
ENV_KEY = re.compile(r"(?:export[ \t]+)?([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*(.*)$")
ENV_PARAMETER = re.compile(r"\$[A-Za-z_0-9?*@#!$-]")
GIT_TIMEOUT = 60
COMMAND_TIMEOUT = 900
PUBLICATION_TIMEOUT = 3600
MAX_COMMAND_TIMEOUT = 14_400
COMMAND_TERMINATION_GRACE = 10
MAX_COMMAND_OUTPUT = 16_384
GIT_OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


class CommandRunner(Protocol):
    def __call__(self, argv: Sequence[str], *, cwd: Path, env: Mapping[str, str] | None = None) -> str: ...


class RecoveryRequired(RuntimeError):
    """A remote or publication state needs an explicit human recovery decision."""


class CommandFailure(RuntimeError):
    def __init__(self, message: str, *, verb: str | None = None, exit_code: int | None = None,
                 gradle_run: Mapping[str, object] | None = None) -> None:
        super().__init__(message)
        self.verb = verb
        self.exit_code = exit_code
        self.gradle_run = gradle_run


class GitFailure(CommandFailure, ValueError):
    """Keep Git failures distinguishable from unavailable or invalid evidence."""


@dataclass
class Progress:
    command: str | None = None
    completed_stage: str | None = None

    def start(self, command: str | None = None) -> None:
        self.command = command

    def complete(self, stage: str) -> None:
        self.completed_stage = stage
        self.command = None

    def failure(self, error: Exception) -> dict[str, object]:
        cause: BaseException | None = error
        while cause is not None and not isinstance(cause, CommandFailure):
            cause = cause.__cause__
        payload: dict[str, object] = {
            "error": str(error),
            "command": self.command,
            "completed_stage": self.completed_stage,
            "exit_code": None,
        }
        if isinstance(cause, CommandFailure):
            payload["command"] = cause.verb or self.command
            payload["exit_code"] = cause.exit_code
            if cause is not error:
                payload["error"] = f"{error} ({cause})"
            if cause.gradle_run is not None and self.command == "check":
                payload["gradle_run"] = cause.gradle_run
        return payload


@dataclass(frozen=True)
class PrepareResult:
    release_version: str
    release_sha: str
    tag: str


@dataclass(frozen=True)
class PublishResult:
    completed: bool


def require(value: object, message: str) -> object:
    if not value:
        raise ValueError(message)
    return value


def require_string(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} must be a non-empty string")
    return value


@dataclass(frozen=True)
class ChangelogConfig:
    _raw: Mapping[str, object]

    @cached_property
    def path(self) -> str:
        return relative_path(require(self._raw.get("path"), "changelog.path is required"))

    @cached_property
    def headings(self) -> tuple[str, str]:
        unreleased = require(self._raw.get("unreleased_heading"), "changelog.unreleased_heading is required")
        heading = require(self._raw.get("release_heading"), "changelog.release_heading is required")
        if not isinstance(unreleased, str) or not isinstance(heading, str):
            raise ValueError("changelog headings must be strings")
        return unreleased, heading


@dataclass(frozen=True)
class ReadbackConfig:
    artifact_check: list[str]
    credentials: list[str]


@dataclass(frozen=True)
class PublicationConfig:
    mode: Literal["local", "tag-ci"]
    command: list[str]
    readback: ReadbackConfig


@dataclass(frozen=True)
class ReleaseConfig:
    """Validate each input when its phase needs it, and reuse validated values."""

    _raw: Mapping[str, object]

    @classmethod
    def parse(cls, raw: object) -> ReleaseConfig:
        if isinstance(raw, cls):
            return raw
        if not isinstance(raw, Mapping):
            raise ValueError("release config must be a JSON object")
        return cls(raw)

    @cached_property
    def release_version(self) -> str:
        release = require(self._raw.get("release_version"), "release_version is required")
        if not isinstance(release, str) or not VERSION.fullmatch(release) or release.endswith("-SNAPSHOT"):
            raise ValueError("release_version must be an explicit non-SNAPSHOT Maven version")
        return release

    @cached_property
    def versions(self) -> tuple[str, str]:
        release = self.release_version
        next_version = require(self._raw.get("next_version"), "next_version is required")
        if not isinstance(next_version, str) or not VERSION.fullmatch(next_version) or not next_version.endswith("-SNAPSHOT"):
            raise ValueError("next_version must be an explicit Maven -SNAPSHOT version")
        return release, next_version

    @cached_property
    def tag(self) -> str:
        return require_string(self._raw.get("tag", self.release_version), "tag")

    @cached_property
    def branch(self) -> str:
        return require_string(self._raw.get("branch"), "branch")

    @cached_property
    def release_remote(self) -> str:
        remote = require(self._raw.get("remote"), "remote is required")
        if not isinstance(remote, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", remote):
            raise ValueError("remote must be a simple Git remote name")
        return remote

    @cached_property
    def recovery_remote(self) -> str:
        return require_string(self._raw.get("remote"), "remote")

    @cached_property
    def version_file(self) -> str:
        return relative_path(require(self._raw.get("version_file"), "version_file is required"))

    @cached_property
    def version_key(self) -> str:
        return require_string(require(self._raw.get("version_key"), "version_key is required"), "version_key")

    @cached_property
    def changelog(self) -> ChangelogConfig | None:
        raw = self._raw.get("changelog")
        if raw is None:
            return None
        if not isinstance(raw, Mapping):
            raise ValueError("changelog must be an object or null")
        return ChangelogConfig(raw)

    @cached_property
    def api_snapshots(self) -> Literal["haze-published", "disabled"]:
        mode = self._raw.get("api_snapshots", "haze-published")
        if not isinstance(mode, str) or mode not in ("haze-published", "disabled"):
            raise ValueError("api_snapshots must be haze-published or disabled")
        return mode

    @cached_property
    def release_date(self) -> str:
        date = self._raw.get("release_date", dt.date.today().isoformat())
        if not isinstance(date, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", date):
            raise ValueError("release_date must use YYYY-MM-DD")
        try:
            dt.date.fromisoformat(date)
        except ValueError as error:
            raise ValueError("release_date must use YYYY-MM-DD") from error
        return date

    @cached_property
    def env_file(self) -> Path:
        path = self._raw.get("env_file", "~/.env")
        if not isinstance(path, str):
            raise ValueError("env_file must be a path string")
        return Path(path).expanduser()

    @cached_property
    def _publication(self) -> Mapping[str, object]:
        publication = require(self._raw.get("publication"), "publication configuration is required")
        if not isinstance(publication, Mapping):
            raise ValueError("publication must be an object")
        return publication

    @cached_property
    def readback(self) -> ReadbackConfig:
        artifact_check = command_argv(self._publication.get("artifact_check"), self)
        credentials = self._publication.get("required_credentials", [])
        if not isinstance(credentials, list) or not all(
            isinstance(key, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key)
            for key in credentials
        ):
            raise ValueError("publication.required_credentials must be environment variable names")
        return ReadbackConfig(artifact_check, credentials)

    @cached_property
    def publication(self) -> PublicationConfig:
        self.versions  # Recovery can use readback without validating the next version.
        self.command_timeout_seconds
        self.publication_timeout_seconds
        readback = self.readback
        mode = self._publication.get("mode")
        if not isinstance(mode, str) or mode not in ("local", "tag-ci"):
            raise ValueError("publication.mode must be local or tag-ci")
        command = command_argv(self._publication.get("command" if mode == "local" else "ci_check"), self)
        return PublicationConfig(mode, command, readback)

    def timeout_seconds(self, field: str, default: int) -> int:
        value = self._raw.get(field, default)
        if type(value) is not int or not 1 <= value <= MAX_COMMAND_TIMEOUT:
            raise ValueError(f"{field} must be an integer from 1 to {MAX_COMMAND_TIMEOUT} seconds")
        return value

    @cached_property
    def command_timeout_seconds(self) -> int:
        return self.timeout_seconds("command_timeout_seconds", COMMAND_TIMEOUT)

    @cached_property
    def publication_timeout_seconds(self) -> int:
        return self.timeout_seconds("publication_timeout_seconds", PUBLICATION_TIMEOUT)

    def check_commands(self) -> Iterator[list[str]]:
        checks = self._raw.get("checks", [])
        if not isinstance(checks, list):
            raise ValueError("checks must be a list of command arrays")
        for check in checks:
            yield command_argv(check, self)

    @cached_property
    def digest(self) -> str:
        return hashlib.sha256(
            json.dumps(self._raw, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()


def relative_path(path: object) -> str:
    if not isinstance(path, str) or not path or Path(path).is_absolute():
        raise ValueError("configured paths must be non-empty paths relative to the repository root")
    return path


def root_path(root: Path, configured_path: str, *, must_exist: bool = False) -> Path:
    candidate = (root / configured_path).resolve(strict=False)
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise ValueError(f"configured path escapes repository root: {configured_path}") from error
    if must_exist and not candidate.exists():
        raise ValueError(f"required path does not exist: {configured_path}")
    return candidate


def property_lines(path: Path) -> list[str]:
    # Java .properties breaks lines only on \n, \r and \r\n; str.splitlines splits on more.
    return re.findall(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+", path.read_bytes().decode("utf-8"))


def get_property(key: str, path: Path) -> str:
    require_string(key, "version_key")
    values = [line.split("=", 1)[1].strip() for line in property_lines(path) if line.startswith(f"{key}=")]
    if len(values) != 1:
        raise ValueError(f"expected exactly one {key} property in {path}")
    return values[0]


def updated_property(key: str, value: str, path: Path) -> str:
    require_string(key, "version_key")
    lines = property_lines(path)
    prefix = f"{key}="
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one {key} property in {path}")
    index = matches[0]
    old_line = lines[index]
    lines[index] = f"{prefix}{value}" + old_line[len(old_line.rstrip("\r\n")):]
    return "".join(lines)


def atomic_write(path: Path, content: bytes, *, create: bool = False) -> None:
    handle = tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=f".{path.name}.", delete=False)
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if create:
            # Publish the snapshot without overwriting a path created concurrently.
            os.link(temporary, path)
        else:
            shutil.copymode(path, temporary)
            temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def find_published_api_files(root: Path) -> list[Path]:
    """Return Haze-style API files belonging to modules with POM_ARTIFACT_ID."""
    result = []
    for api_file in root.rglob("api/api.txt"):
        try:
            api_file.resolve().relative_to(root.resolve())
        except ValueError as error:
            raise ValueError(f"API file escapes repository root: {api_file}") from error
        module = api_file.parent.parent
        properties = module / "gradle.properties"
        if properties.is_file() and re.search(
            r"^[ \t]*POM_ARTIFACT_ID(?:[ \t]*[:=][ \t]*|[ \t]+)[^ \t\r\n:=]",
            properties.read_text(encoding="utf-8"), re.MULTILINE,
        ):
            result.append(api_file)
            continue
        build_file = module / "build.gradle.kts"
        if build_file.is_file():
            build = build_file.read_text(encoding="utf-8")
            if re.search(r"(?m)^[ \t]*mavenPublishing[ \t]*\{", build) and re.search(r"\bcoordinates\s*\(", build):
                raise ValueError(f"API module {module.relative_to(root)} configures Kotlin Maven coordinates "
                                 "but has no POM_ARTIFACT_ID for haze-published snapshots")
    return sorted(result)


def updated_changelog(content: str, changelog: ChangelogConfig, release: str, date: str) -> str:
    unreleased, heading_template = changelog.headings
    matches = list(re.finditer(rf"^{re.escape(unreleased)}[ \t]*(?=\r?$)", content, re.MULTILINE))
    if len(matches) != 1:
        raise ValueError(f"changelog must contain exactly one {unreleased!r} section")
    heading = heading_template.replace("{version}", release).replace("{date}", date)
    if re.search(r"\{[A-Za-z_][A-Za-z0-9_]*\}", heading):
        raise ValueError("changelog.release_heading only supports {version} and {date}")
    if re.search(rf"^{re.escape(heading)}[ \t]*\r?$", content, re.MULTILINE):
        raise ValueError(f"changelog already contains release heading {release}")
    match = matches[0]
    after = content[match.end():]
    newline = "\r\n" if after.startswith("\r\n") else "\n"
    if not after.startswith(newline):
        raise ValueError("changelog Unreleased heading must occupy a complete line")
    return content[:match.end()] + newline + newline + heading + after


def parse_dotenv(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for number, original in enumerate(text.splitlines(), start=1):
        line = original.strip()
        if not line or line.startswith("#"):
            continue
        match = ENV_KEY.fullmatch(line)
        if not match:
            raise ValueError(f"unsupported .env syntax on line {number}")
        key, value = match.groups()
        quote = value[:1]
        if quote in ("'", '"'):
            if len(value) < 2 or not value.endswith(quote):
                raise ValueError(f"unterminated quoted value on line {number}")
            value = value[1:-1]
            if quote in value:
                raise ValueError(f"unsupported .env syntax on line {number}")
        elif any(character.isspace() or character in "'\"" for character in value) or value.startswith("#"):
            raise ValueError(f"unsupported .env syntax on line {number}")
        if "$(" in value or "`" in value or "${" in value or (quote != "'" and ENV_PARAMETER.search(value)):
            raise ValueError(f"unsupported .env syntax on line {number}")
        values[key] = value
    return values


def load_release_env(env_file: Path, process_env: Mapping[str, str] | None = None) -> dict[str, str]:
    """Parse an optional dotenv file as data; process environment wins."""
    file_values = parse_dotenv(env_file.read_text(encoding="utf-8")) if env_file.exists() else {}
    ambient = dict(os.environ if process_env is None else process_env)
    # Preserve a normal child process environment (notably PATH), while giving
    # explicitly supplied process values precedence over ~/.env.
    return file_values | ambient


def invokes_gradle_run(argv: Sequence[str]) -> bool:
    executable = Path(argv[0]).name
    script_index = 0
    if re.fullmatch(r"python(?:3(?:\.[0-9]+)?)?(?:\.exe)?", executable):
        script_index = 1
        while script_index < len(argv) and argv[script_index] in ("-B", "-I", "-S", "-s", "-u"):
            script_index += 1
    if script_index >= len(argv) or Path(argv[script_index]).name != "gradle_run.py":
        return False
    arguments = argv[script_index + 1:]
    if arguments and arguments[0] == "--root":
        arguments = arguments[2:]
    elif arguments and arguments[0].startswith("--root="):
        arguments = arguments[1:]
    return bool(arguments) and arguments[0] == "run"


def gradle_run_diagnostics(output: bytes) -> dict[str, object] | None:
    try:
        summary = json.loads(output)
    except (ValueError, RecursionError):
        return None
    if not isinstance(summary, dict):
        return None
    status = summary.get("exit_status")
    if type(status) is not int or not -(2**31) <= status < 2**31:
        return None
    # Free text, including a task name or excerpt, may carry a credential
    # even after the wrapper's pattern-based masking.
    evidence: dict[str, object] = {"exit_status": status}
    for key in ("interrupted_signal", "failed_tasks_truncated", "failure_fingerprints_truncated",
                "warning_fingerprints_truncated", "repeated_command", "repeated_primary_failure",
                "summary_truncated"):
        value = summary.get(key)
        if isinstance(value, int) and 0 <= value <= 2**31 - 1:
            evidence[key] = value
    elapsed = summary.get("elapsed_seconds")
    if isinstance(elapsed, (float, int)) and 0 <= elapsed <= MAX_COMMAND_TIMEOUT + COMMAND_TERMINATION_GRACE:
        evidence["elapsed_seconds"] = elapsed
    for key in ("failed_tasks", "failure_fingerprints", "warning_fingerprints"):
        values = summary.get(key)
        if isinstance(values, list):
            evidence[f"{key}_count"] = len(values)
    return evidence


def stop_configured_command(process: subprocess.Popen[bytes], isolated_group: bool) -> int:
    if isolated_group:
        # macOS can report EPERM for a group containing only zombies.
        with suppress(ProcessLookupError, PermissionError):
            os.killpg(process.pid, signal.SIGTERM)
    else:
        process.terminate()
    try:
        process.wait(timeout=COMMAND_TERMINATION_GRACE)
    except subprocess.TimeoutExpired:
        if not isolated_group:
            process.kill()
    if isolated_group:
        # The leader can exit while other processes in the group remain.
        with suppress(ProcessLookupError, PermissionError):
            os.killpg(process.pid, signal.SIGKILL)
    return process.wait()


def run_configured_process(argv: Sequence[str], cwd: Path, env: Mapping[str, str] | None, stdout: BinaryIO,
                           timeout: float) -> tuple[int, bool]:
    isolated_group = os.name == "posix" and threading.current_thread() is threading.main_thread()
    pending_signal: int | None = None
    waiting = False

    def interrupt(signum: int, _frame: object) -> None:
        nonlocal pending_signal
        pending_signal = pending_signal or signum
        if waiting:
            raise SystemExit(128 + pending_signal)

    handlers = {}
    timed_out = False
    try:
        if isolated_group:
            for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
                if signal.getsignal(signum) is not signal.SIG_IGN:
                    handlers[signum] = signal.signal(signum, interrupt)
        with subprocess.Popen(list(argv), cwd=cwd, env=env, stdout=stdout, stderr=subprocess.DEVNULL,
                              start_new_session=isolated_group) as process:
            try:
                try:
                    waiting = True
                    if pending_signal is not None:
                        raise SystemExit(128 + pending_signal)
                    exit_code = process.wait(timeout=timeout)
                finally:
                    waiting = False
            except subprocess.TimeoutExpired:
                # A Gradle wrapper handles termination by cleaning up its child
                # process tree and persisting the interrupted result.
                exit_code = stop_configured_command(process, isolated_group)
                timed_out = True
            except BaseException:
                stop_configured_command(process, isolated_group)
                raise
            if pending_signal is not None and not timed_out:
                stop_configured_command(process, isolated_group)
    finally:
        for signum, handler in handlers.items():
            signal.signal(signum, handler)
    if pending_signal is not None:
        raise SystemExit(128 + pending_signal)
    return exit_code, timed_out


def subprocess_command(argv: Sequence[str], *, cwd: Path, env: Mapping[str, str] | None = None,
                       timeout: float | None = None) -> str:
    wrapper = invokes_gradle_run(argv)
    verb = "gradle-run run" if wrapper else None
    with tempfile.TemporaryFile() as stdout:
        try:
            exit_code, timed_out = run_configured_process(argv, cwd, env, stdout,
                                                         COMMAND_TIMEOUT if timeout is None else timeout)
        except OSError as error:
            raise CommandFailure("command could not be executed", verb=verb) from error
        stdout.seek(0)
        output = stdout.read(MAX_COMMAND_OUTPUT + 3)
    if timed_out or exit_code:
        payload = output.removesuffix(b"\n").removesuffix(b"\r")
        gradle_run = (gradle_run_diagnostics(payload)
                      if wrapper and len(output) < MAX_COMMAND_OUTPUT + 3 and len(payload) <= MAX_COMMAND_OUTPUT else None)
        raise CommandFailure("command timed out" if timed_out else "command failed", verb=verb,
                             exit_code=None if timed_out else exit_code, gradle_run=gradle_run)
    return output.decode("utf-8", errors="replace")


def run_git(root: Path, args: Sequence[str], *, allow_failure: bool = False,
            env: Mapping[str, str] | None = None) -> str:
    verb = "git " + next(arg for arg in args if not arg.startswith("--config-env="))
    nul_terminated = "-z" in args
    try:
        result = subprocess.run(
            ["git", *args], cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            check=False, timeout=GIT_TIMEOUT,
        )
    except subprocess.TimeoutExpired as error:
        raise GitFailure("git command timed out", verb=verb) from error
    except OSError as error:
        raise GitFailure("git command could not be executed", verb=verb) from error
    if result.returncode and not allow_failure:
        raise GitFailure("git command failed", verb=verb, exit_code=result.returncode)
    output = os.fsdecode(result.stdout)
    return output if nul_terminated else output.strip()


def git_common_dir(root: Path) -> Path:
    return (root / run_git(root, ["rev-parse", "--git-common-dir"])).resolve()


@contextmanager
def repository_lock(root: Path) -> Iterator[Path]:
    git_dir = git_common_dir(root)
    try:
        lock = (git_dir / "kotlin-release.lock").open("a+b")
    except OSError as error:
        raise RecoveryRequired("release repository lock is unavailable") from error
    with lock:
        try:
            if sys.platform == "win32":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            elif os.name == "posix":
                import fcntl

                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            else:
                raise RecoveryRequired("release repository locking is unsupported on this platform")
        except OSError as error:
            if error.errno in (errno.EACCES, errno.EAGAIN):
                raise RecoveryRequired("release repository lock is held") from error
            raise RecoveryRequired("release repository lock is unavailable") from error
        # Close releases the OS lock. Keep its file so contenders share one inode.
        yield git_dir


def git_status(root: Path, *, check_submodules: bool = False) -> list[str]:
    args = ["status", "--porcelain", "-z", "--no-renames", "--untracked-files=all"]
    if check_submodules:
        args.append("--ignore-submodules=none")
    status = run_git(root, args)
    return status.split("\0")[:-1]


def command_argv(template: object, config: ReleaseConfig) -> list[str]:
    if not isinstance(template, list) or not template or not all(isinstance(item, str) and item for item in template):
        raise ValueError("commands must be non-empty JSON arrays of strings")
    values = {"release_version": config.release_version, "tag": config.tag}
    if any("{next_version}" in item for item in template):
        values["next_version"] = config.versions[1]
    try:
        return [item.format(**values) for item in template]
    except (KeyError, ValueError) as error:
        raise ValueError("command arguments only support {release_version}, {next_version}, and {tag}") from error


def release_paths(root: Path, config: ReleaseConfig) -> tuple[Path, Path | None, list[Path]]:
    version_file = root_path(root, config.version_file, must_exist=True)
    changelog = config.changelog
    changelog_path = root_path(root, changelog.path, must_exist=True) if changelog is not None else None
    api_files = find_published_api_files(root) if config.api_snapshots == "haze-published" else []
    return version_file, changelog_path, api_files


def push_destination(root: Path, remote: str) -> str:
    urls = run_git(root, ["remote", "get-url", "--push", "--all", "--", remote]).splitlines()
    if len(urls) != 1 or not urls[0]:
        raise ValueError("release requires exactly one Git push destination")
    url = urls[0]
    if url.startswith("file://"):
        parts = urlsplit(url)
        if parts.netloc not in ("", "localhost") or not parts.path.startswith("/") or parts.query or parts.fragment:
            raise ValueError("cannot bind a non-local or ambiguous file URL")
        local_path = Path(os.fsdecode(unquote_to_bytes(parts.path)))
    elif ":" not in url.split("/", 1)[0]:
        try:
            local_path = Path(url).expanduser()
        except RuntimeError as error:
            raise ValueError("cannot resolve home directory for Git push destination") from error
    else:
        return url
    local_path = (root / local_path).resolve()
    if (local_path / ".git").exists():
        local_path = local_path / ".git"
    git_dir = run_git(root, ["rev-parse", "--resolve-git-dir", str(local_path)])
    return str((root / git_dir).resolve())


def git_at_destination(root: Path, destination: str, operation: str, *args: str, atomic: bool = False) -> str:
    # Git rewrites literal URLs again, including pushInsteadOf after resolving an explicit pushurl.
    alias = f"release-{uuid.uuid4().hex}:"
    options = ["--no-follow-tags"] if operation == "push" else []
    if atomic:
        options.append("--atomic")
    return run_git(root, [
        f"--config-env=url.{destination}.insteadOf=RELEASE_GIT_ALIAS",
        f"--config-env=url.{destination}.pushInsteadOf=RELEASE_GIT_ALIAS",
        operation, *options, "--", alias, *args,
    ], env={**os.environ, "RELEASE_GIT_ALIAS": alias})


def destination_trailer(destination: str) -> str:
    digest = hashlib.sha256(destination.encode("utf-8")).hexdigest()
    return f"Release-Destination-SHA256: {digest}"


def config_trailer(config: ReleaseConfig) -> str:
    return f"Release-Config-SHA256: {config.digest}"


def trailer_match(message: Sequence[str], expected: str) -> bool | None:
    prefix = expected.split(":", 1)[0] + ":"
    trailers = [line for line in message if line.startswith(prefix)]
    return trailers == [expected] if trailers else None


def common_preflight(root: Path, config: ReleaseConfig, *, require_prepared: bool) -> str:
    release, _ = config.versions
    tag = config.tag
    branch = config.branch
    remote = config.release_remote
    run_git(root, ["check-ref-format", "--branch", branch])
    run_git(root, ["check-ref-format", f"refs/tags/{tag}"])
    if git_status(root):
        raise ValueError("repository and index must be clean before release work")
    if run_git(root, ["branch", "--show-current"]) != branch:
        raise ValueError(f"release must run on configured branch {branch}")
    destination = push_destination(root, remote)
    version_file, _changelog, _api_files = release_paths(root, config)
    version = get_property(config.version_key, version_file)
    local_tag = run_git(root, ["rev-parse", "--verify", f"refs/tags/{tag}"], allow_failure=True)
    if require_prepared:
        if local_tag != run_git(root, ["rev-parse", "HEAD"]):
            raise RecoveryRequired("prepared release tag must point at HEAD")
        if destination_trailer(destination) not in run_git(root, ["log", "-1", "--format=%B"]).splitlines():
            raise RecoveryRequired("prepared release has a different or unverified Git push destination")
        if version != release:
            raise RecoveryRequired("prepared release commit does not contain the release version")
    else:
        if local_tag:
            raise ValueError(f"release tag {tag} already exists locally")
        if not version.endswith("-SNAPSHOT"):
            raise ValueError("current version property must be a -SNAPSHOT version")
    remote_tag = git_at_destination(root, destination, "ls-remote", f"refs/tags/{tag}")
    if remote_tag:
        raise RecoveryRequired(f"release tag {tag} already exists remotely; inspect before retrying")
    remote_branch = git_at_destination(root, destination, "ls-remote", f"refs/heads/{branch}")
    if not remote_branch:
        raise ValueError("configured remote branch is absent; resolve the release destination first")
    remote_sha = remote_branch.split()[0]
    try:
        run_git(root, ["merge-base", "--is-ancestor", remote_sha, "HEAD"])
    except ValueError as error:
        raise ValueError("remote branch is not a known ancestor; refresh and reconcile before release") from error
    if require_prepared and remote_sha == run_git(root, ["rev-parse", "HEAD"]):
        raise RecoveryRequired("prepared release commit already exists on remote branch; inspect before retrying")
    return destination


def require_config_binding(root: Path, config: ReleaseConfig) -> None:
    message = run_git(root, ["log", "-1", "--format=%B"])
    if trailer_match(message.splitlines(), config_trailer(config)) is not True:
        raise RecoveryRequired("current prepared release commit was made with different release configuration")


def require_prepared_intact(root: Path, config: ReleaseConfig, prepared_sha: str, *, check_submodules: bool = False) -> None:
    if git_status(root, check_submodules=check_submodules) or run_git(root, ["rev-parse", "HEAD"]) != prepared_sha:
        raise RecoveryRequired("prepared release state changed; inspect before continuing")
    if run_git(root, ["rev-parse", "--verify", f"refs/tags/{config.tag}"], allow_failure=True) != prepared_sha:
        raise RecoveryRequired("prepared release tag changed; inspect before continuing")
    require_config_binding(root, config)


def non_publication_env(readback: ReadbackConfig, process_env: Mapping[str, str] | None = None) -> dict[str, str]:
    environment = dict(os.environ if process_env is None else process_env)
    for key in readback.credentials:
        environment.pop(key, None)
    return environment


def run_checks(root: Path, checks: Iterable[list[str]], readback: ReadbackConfig, command_runner: CommandRunner,
               process_env: Mapping[str, str] | None = None) -> None:
    for check in checks:
        command_runner(check, cwd=root, env=non_publication_env(readback, process_env))


def expected_worktree_changes(root: Path, files: Mapping[Path, str]) -> None:
    expected = {path.relative_to(root).as_posix() for path in files}
    for entry in git_status(root):
        if len(entry) < 4 or entry[3:] not in expected or entry[:2] not in {" M", "??"}:
            raise ValueError(f"release check changed or staged files outside the prepared release scope: {entry!r}")
    for path, expected_content in files.items():
        if path.read_bytes().decode("utf-8") != expected_content:
            raise ValueError("release check modified a prepared release file")


def prepare(root: Path, config: ReleaseConfig | Mapping[str, object], *,
            command_runner: CommandRunner | None = None, progress: Progress | None = None) -> PrepareResult:
    root = root.resolve()
    config = ReleaseConfig.parse(config)
    runner = command_runner or partial(subprocess_command, timeout=config.command_timeout_seconds)
    with repository_lock(root):
        return prepare_locked(root, config, runner, progress or Progress())


def prepare_locked(root: Path, config: ReleaseConfig, command_runner: CommandRunner, progress: Progress) -> PrepareResult:
    publication = config.publication
    checks = list(config.check_commands())
    destination = common_preflight(root, config, require_prepared=False)
    progress.complete("preflight")
    release = config.release_version
    version_file, changelog_path, api_files = release_paths(root, config)
    version_content = updated_property(config.version_key, release, version_file)
    date = config.release_date
    changelog_content = None
    if changelog_path is not None:
        changelog = config.changelog
        assert changelog is not None
        changelog_content = updated_changelog(changelog_path.read_bytes().decode("utf-8"), changelog, release, date)
    snapshots = [(api_file.parent / f"{release}.txt", api_file.read_bytes().decode("utf-8")) for api_file in api_files]
    for snapshot, _content in snapshots:
        if snapshot.is_symlink() or snapshot.exists():
            raise ValueError(f"API snapshot already exists: {snapshot.relative_to(root)}")
    initial_sha = run_git(root, ["rev-parse", "HEAD"])
    originals: dict[Path, bytes | None] = {version_file: version_file.read_bytes()}
    if changelog_path is not None and changelog_content is not None:
        originals[changelog_path] = changelog_path.read_bytes()
    originals.update({path: None for path, _ in snapshots})
    planned_files = {version_file: version_content}
    if changelog_path is not None and changelog_content is not None:
        planned_files[changelog_path] = changelog_content
    planned_files.update(snapshots)
    written = []
    staging_started = False
    tag = config.tag
    # Bind validation evidence to the exact prepared release content. Checks
    # never receive release credentials.
    try:
        for path, content in planned_files.items():
            atomic_write(path, content.encode("utf-8"), create=originals[path] is None)
            written.append(path)
        progress.complete("release_files_written")
        progress.start("check")
        run_checks(root, checks, publication.readback, command_runner)
        if run_git(root, ["rev-parse", "HEAD"]) != initial_sha:
            raise ValueError("release check changed HEAD")
        expected_worktree_changes(root, planned_files)
        progress.complete("checks_passed")
        staging_started = True
        run_git(root, ["add", "--", *(f":(literal){path.relative_to(root).as_posix()}" for path in planned_files)])
        run_git(
            root,
            [
                "commit", "-m", f"Prepare for release {release}\n\n"
                f"{config_trailer(config)}\n{destination_trailer(destination)}",
            ],
        )
    except Exception as error:
        try:
            head = run_git(root, ["rev-parse", "HEAD"])
            if head == initial_sha:
                owned = {
                    path.relative_to(root).as_posix(): path for path in written
                    if not path.is_symlink() and path.is_file() and path.read_bytes() == planned_files[path].encode("utf-8")
                }
                staged = set(run_git(root, ["diff", "--cached", "--name-only", "--no-renames", "-z"]).split("\0"))
                if staging_started:
                    # A hook may have changed what is staged. Unstage only files
                    # whose staged version still matches the helper's worktree.
                    unstaged = set(run_git(root, ["diff", "--name-only", "--no-renames", "-z"]).split("\0"))
                    own_staged = sorted((owned.keys() & staged) - unstaged)
                    if own_staged:
                        run_git(root, ["restore", "--staged", "--", *(f":(literal){name}" for name in own_staged)])
                        staged.difference_update(own_staged)
                for name in owned.keys() - staged:
                    path = owned[name]
                    original = originals[path]
                    if original is None:
                        path.unlink()
                    else:
                        atomic_write(path, original)
            elif staging_started:
                raise RecoveryRequired("HEAD changed during Git preparation; inspect the commit and tag state before retrying")
        except (OSError, ValueError) as rollback_error:
            raise RecoveryRequired("preparation rollback could not finish; inspect the worktree and index before retrying") from rollback_error
        message = ("preparation failed; unchanged helper-owned files restored where safe; "
                   "inspect remaining worktree/index changes before retrying")
        if isinstance(error, ValueError):
            raise ValueError(message) from error
        raise RuntimeError(message) from error
    progress.complete("release_commit_created")
    try:
        release_sha = run_git(root, ["rev-parse", "HEAD"])
        run_git(root, ["tag", "--", tag, release_sha])
    except ValueError as error:
        raise RecoveryRequired("could not complete the local tag; inspect the prepared release commit and tag before retrying") from error
    return PrepareResult(release_version=release, release_sha=release_sha, tag=tag)


def artifact_state(root: Path, readback: ReadbackConfig, command_runner: CommandRunner,
                   process_env: Mapping[str, str] | None = None) -> str:
    output = command_runner(
        list(readback.artifact_check), cwd=root, env=non_publication_env(readback, process_env)
    )
    try:
        state = json.loads(output)["state"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise RecoveryRequired("artifact verifier returned an unreadable state") from error
    if state not in ("absent", "published", "unknown"):
        raise RecoveryRequired("artifact verifier returned an unsupported state")
    return state


def credential_environment(config: ReleaseConfig, process_env: Mapping[str, str]) -> dict[str, str]:
    loaded = load_release_env(config.env_file, process_env)
    credentials = config.publication.readback.credentials
    missing = [key for key in credentials if not loaded.get(key) and not process_env.get(key)]
    if missing:
        raise ValueError("required release credentials are unavailable: " + ", ".join(missing))
    child = dict(process_env)
    child.update({key: loaded[key] for key in credentials})
    return child


def verify_remote_git(root: Path, config: ReleaseConfig, destination: str) -> None:
    sha = run_git(root, ["rev-parse", "HEAD"])
    remote_branch = git_at_destination(root, destination, "ls-remote", f"refs/heads/{config.branch}")
    remote_tag = git_at_destination(root, destination, "ls-remote", f"refs/tags/{config.tag}")
    if not remote_branch.startswith(sha) or not remote_tag.startswith(sha):
        raise RecoveryRequired("remote branch or tag does not verify the prepared release commit")


def publish(root: Path, config: ReleaseConfig | Mapping[str, object], *, command_runner: CommandRunner | None = None,
            process_env: Mapping[str, str] | None = None, progress: Progress | None = None) -> PublishResult:
    root = root.resolve()
    with repository_lock(root) as git_dir:
        return publish_locked(root, git_dir, ReleaseConfig.parse(config), command_runner, process_env, progress or Progress())


def publication_attempt(git_dir: Path, sha: str) -> Path:
    return git_dir / "kotlin-release-attempts" / sha


def record_publication_attempt(git_dir: Path, sha: str) -> None:
    path = publication_attempt(git_dir, sha)
    path.parent.mkdir(exist_ok=True)
    path.touch()


def ci_state(output: str) -> str:
    try:
        state = json.loads(output)["state"]
    except (ValueError, KeyError, TypeError) as error:
        raise RecoveryRequired("CI verifier returned an unreadable state") from error
    if state not in ("passed", "failed", "pending", "unknown"):
        raise RecoveryRequired("CI verifier returned an unsupported state")
    return state


def publish_locked(root: Path, git_dir: Path, config: ReleaseConfig, command_runner: CommandRunner | None,
                   process_env: Mapping[str, str] | None, progress: Progress) -> PublishResult:
    publication = config.publication
    runner = command_runner or partial(subprocess_command, timeout=config.command_timeout_seconds)
    destination = common_preflight(root, config, require_prepared=True)
    require_config_binding(root, config)
    prepared_sha = run_git(root, ["rev-parse", "HEAD"])
    progress.complete("prepared_release_verified")
    branch_ref = f"refs/heads/{config.branch}"
    tag_ref = f"refs/tags/{config.tag}"

    def push_prepared_refs() -> None:
        git_at_destination(root, destination, "push", f"{prepared_sha}:{branch_ref}",
                           f"{prepared_sha}:{tag_ref}", atomic=True)

    try:
        progress.start("check")
        run_checks(root, config.check_commands(), publication.readback, runner, process_env)
    except Exception as error:
        raise RecoveryRequired("prepared release validation failed; inspect before publishing") from error
    require_prepared_intact(root, config, prepared_sha)
    progress.complete("checks_passed")
    try:
        progress.start("artifact-check")
        state = artifact_state(root, publication.readback, runner, process_env)
    except Exception as error:
        raise RecoveryRequired("artifact inspection failed; inspect recovery state before publishing") from error
    if state != "absent":
        raise RecoveryRequired(f"artifact state is {state}; inspect recovery state before retrying publication")
    require_prepared_intact(root, config, prepared_sha)
    progress.complete("artifact_absence_verified")
    if publication.mode == "local":
        environment = credential_environment(config, dict(os.environ if process_env is None else process_env))
    try:
        record_publication_attempt(git_dir, prepared_sha)
        if publication.mode == "local":
            progress.start("publish")
            publisher = command_runner or partial(subprocess_command, timeout=config.publication_timeout_seconds)
            publisher(list(publication.command), cwd=root, env=environment)
            progress.complete("publication_command_completed")
        else:
            push_prepared_refs()
            progress.complete("release_refs_pushed")
            progress.start("ci-check")
            ci = runner(
                list(publication.command), cwd=root, env=non_publication_env(publication.readback, process_env)
            )
            if ci_state(ci) != "passed":
                raise RecoveryRequired("CI verification did not pass; inspect before retrying")
            progress.complete("ci_passed")
    except RecoveryRequired:
        raise
    except Exception as error:
        raise RecoveryRequired("publication command failed; inspect remote and artifact state before retrying") from error
    try:
        progress.start("artifact-check")
        final_state = artifact_state(root, publication.readback, runner, process_env)
    except Exception as error:
        raise RecoveryRequired("artifact verification failed; inspect recovery state before retrying") from error
    if final_state != "published":
        raise RecoveryRequired("artifact did not verify as published; do not retry automatically")
    require_prepared_intact(root, config, prepared_sha)
    progress.complete("artifacts_verified")
    if publication.mode == "local":
        try:
            push_prepared_refs()
            progress.complete("release_refs_pushed")
        except Exception as error:
            raise RecoveryRequired("artifact published but Git push failed; inspect before retrying") from error
    verify_remote_git(root, config, destination)
    progress.complete("release_refs_verified")
    try:
        version_file, _changelog, _api_files = release_paths(root, config)
        _release, next_version = config.versions
        atomic_write(version_file, updated_property(config.version_key, next_version, version_file).encode("utf-8"))
        run_git(root, ["add", "--", f":(literal){version_file.relative_to(root).as_posix()}"])
        run_git(root, ["commit", "-m", "Prepare next development version"])
        next_sha = run_git(root, ["rev-parse", "HEAD"])
        progress.complete("next_development_commit_created")
        git_at_destination(root, destination, "push", f"{next_sha}:{branch_ref}")
        progress.complete("next_development_commit_pushed")
        remote_branch = git_at_destination(root, destination, "ls-remote", branch_ref)
        if not remote_branch.startswith(next_sha):
            raise RecoveryRequired("next development branch did not verify after push")
    except Exception as error:
        raise RecoveryRequired("release verified but next development version could not be completed; inspect before retrying") from error
    return PublishResult(completed=True)


def commit_is_ancestor(root: Path, ancestor: str, tip: str) -> bool:
    try:
        run_git(root, ["merge-base", "--is-ancestor", ancestor, tip],
                env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1"})
    except GitFailure as error:
        if error.exit_code == 1:
            return False
        raise RecoveryRequired("remote or recorded Git history is unverified; retain the prepared release. "
                               "If remote tips are unfetched and the fetch URL matches the bound destination, "
                               "run git fetch <remote> --tags before retrying") from error
    return True


def require_unpushed_refs(root: Path, config: ReleaseConfig, destination: str, prepared_sha: str) -> None:
    if run_git(root, ["rev-parse", "--is-shallow-repository"]) != "false":
        raise RecoveryRequired("shallow Git history cannot verify that the release is unpushed")
    recorded = run_git(root, ["reflog", "show", "--all", "--grep-reflog=^update by push$", "--format=%H"])
    try:
        output = git_at_destination(root, destination, "ls-remote", "refs/heads/*", "refs/tags/*")
    except GitFailure as error:
        raise RecoveryRequired("remote refs are unknown; retain the prepared release") from error
    refs: dict[str, str] = {}
    for line in output.splitlines():
        sha, _, ref = line.partition("\t")
        if not GIT_OID.fullmatch(sha) or not ref.startswith(("refs/heads/", "refs/tags/")) or ref in refs:
            raise RecoveryRequired("remote refs are unverified; retain the prepared release")
        refs[ref] = sha
    if f"refs/tags/{config.tag}" in refs:
        raise RecoveryRequired("release tag exists remotely; retain the prepared release")
    if f"refs/heads/{config.branch}" not in refs:
        raise RecoveryRequired("configured remote branch is absent; retain the prepared release")
    if any(commit_is_ancestor(root, prepared_sha, sha) for sha in set(recorded.splitlines())):
        raise RecoveryRequired("a locally recorded push contains the prepared release commit")
    # Check peeled tag values when available. An unresolvable remote tip keeps
    # reachability unknown and blocks rollback.
    tips = {sha for ref, sha in refs.items() if ref + "^{}" not in refs}
    if any(commit_is_ancestor(root, prepared_sha, tip) for tip in tips):
        raise RecoveryRequired("a remote branch or tag contains the prepared release commit")


def unprepare(root: Path, config: ReleaseConfig | Mapping[str, object], *,
              command_runner: CommandRunner | None = None, progress: Progress | None = None) -> dict[str, str]:
    root = root.resolve()
    config = ReleaseConfig.parse(config)
    runner = command_runner or partial(subprocess_command, timeout=config.command_timeout_seconds)
    with repository_lock(root) as git_dir:
        return unprepare_locked(root, git_dir, config, runner, progress or Progress())


def unprepare_locked(root: Path, git_dir: Path, config: ReleaseConfig, command_runner: CommandRunner,
                     progress: Progress) -> dict[str, str]:
    prepared_sha = run_git(root, ["rev-parse", "HEAD"])
    branch = f"refs/heads/{config.branch}"
    tag = f"refs/tags/{config.tag}"
    run_git(root, ["check-ref-format", tag])
    if not GIT_OID.fullmatch(prepared_sha) or run_git(root, ["symbolic-ref", "-q", "HEAD"], allow_failure=True) != branch:
        raise RecoveryRequired("HEAD is not on the prepared release branch")
    require_prepared_intact(root, config, prepared_sha, check_submodules=True)
    if any(entry.startswith("S ") or entry[0].islower()
           for entry in run_git(root, ["ls-files", "-v"]).splitlines() if entry):
        raise RecoveryRequired("Git index flags hide workspace changes; retain the prepared release")
    message = run_git(root, ["log", "-1", "--format=%B", prepared_sha]).splitlines()
    try:
        destination = push_destination(root, config.release_remote)
    except ValueError as error:
        raise RecoveryRequired("Git push destination is unverified; retain the prepared release") from error
    if trailer_match(message, destination_trailer(destination)) is not True:
        raise RecoveryRequired("prepared release has a different or unverified Git push destination")
    parents = run_git(root, ["rev-list", "--parents", "-n", "1", prepared_sha],
                      env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1"}).split()
    if len(parents) != 2 or parents[0] != prepared_sha or not GIT_OID.fullmatch(parents[1]):
        raise RecoveryRequired("prepared release must have one verifiable parent commit")
    parent = parents[1]
    try:
        publication_attempt(git_dir, prepared_sha).lstat()
    except FileNotFoundError:
        pass
    else:
        raise RecoveryRequired("the helper recorded a publication attempt for this release")
    progress.complete("prepared_release_verified")
    progress.start("artifact-check")
    try:
        artifact = artifact_state(root, config.readback, command_runner)
    except Exception as error:
        raise RecoveryRequired("artifact state is unknown; retain the prepared release") from error
    if artifact != "absent":
        raise RecoveryRequired(f"artifact state is {artifact}; retain the prepared release")
    progress.complete("artifact_absence_verified")
    require_unpushed_refs(root, config, destination, prepared_sha)
    progress.complete("remote_absence_verified")
    if (run_git(root, ["symbolic-ref", "-q", "HEAD"], allow_failure=True) != branch
            or push_destination(root, config.release_remote) != destination):
        raise RecoveryRequired("release branch or push destination changed during verification")
    require_prepared_intact(root, config, prepared_sha, check_submodules=True)
    try:
        run_git(root, ["reset", "--keep", "--no-recurse-submodules", parent])
        progress.complete("prepared_commit_removed_from_branch")
        run_git(root, ["update-ref", "--no-deref", "-d", tag, prepared_sha])
    except GitFailure as error:
        raise RecoveryRequired("unprepare could not finish; inspect HEAD, workspace and local tag before retrying") from error
    if (run_git(root, ["rev-parse", "HEAD"]) != parent or git_status(root, check_submodules=True)
            or run_git(root, ["rev-parse", "--verify", tag], allow_failure=True)):
        raise RecoveryRequired("unprepare result did not verify; inspect HEAD, workspace and local tag")
    return {"head_sha": parent, "removed_release_sha": prepared_sha, "removed_tag": config.tag}


def recover(root: Path, config: ReleaseConfig | Mapping[str, object], *,
            command_runner: CommandRunner | None = None) -> dict[str, str | bool | None]:
    """Read live recovery evidence without publishing, pushing, or changing files."""
    root = root.resolve()
    config = ReleaseConfig.parse(config)
    runner = command_runner or partial(subprocess_command, timeout=config.command_timeout_seconds)
    readback = config.readback
    tag = config.tag
    remote = config.recovery_remote
    branch = config.branch
    local_tag = run_git(root, ["rev-parse", "--verify", f"refs/tags/{tag}"], allow_failure=True)
    head = run_git(root, ["rev-parse", "--verify", "HEAD"], allow_failure=True)
    tag_sha = (run_git(root, ["rev-parse", "--verify", f"{local_tag}^{{commit}}"], allow_failure=True)
               if GIT_OID.fullmatch(local_tag) else "")
    candidate = tag_sha or (head if not local_tag else "")
    message = run_git(root, ["log", "-1", "--format=%B", candidate]).splitlines() if candidate else []
    config_match = trailer_match(message, config_trailer(config))
    destination: str | None
    destination_match = None
    try:
        destination = push_destination(root, remote)
        destination_match = trailer_match(message, destination_trailer(destination))
        if destination_match is False or (destination_match is None and (local_tag or config_match is not None)):
            destination = None
    except ValueError:
        destination = None

    def remote_state(ref: str) -> str:
        if destination is None:
            return "unknown"
        try:
            return git_at_destination(root, destination, "ls-remote", ref) or "absent"
        except ValueError:
            return "unknown"

    try:
        artifact = artifact_state(root, readback, runner)
    except Exception:
        artifact = "unknown"
    result: dict[str, str | bool | None] = {
        "artifact": artifact,
        "local_tag": local_tag or "absent",
        "remote_tag": remote_state(f"refs/tags/{tag}"),
        "remote_branch": remote_state(f"refs/heads/{branch}"),
        "head_sha": head or None,
        "local_tag_sha": tag_sha or None,
        "config_match": config_match,
        "destination_match": destination_match,
    }
    ci = config._publication.get("ci_check")
    if ci is not None:
        try:
            output = runner(command_argv(ci, config), cwd=root, env=non_publication_env(readback))
            result["ci"] = ci_state(output)
        except Exception:
            result["ci"] = "unknown"
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--config", type=Path, required=True, help="Repository-specific release JSON")
    parser.add_argument("command", choices=("preflight", "prepare", "publish", "recover", "unprepare"))
    args = parser.parse_args(argv)
    progress = Progress()
    try:
        config = ReleaseConfig.parse(json.loads(args.config.read_text(encoding="utf-8")))
        if args.command == "preflight":
            publication = config.publication
            root = args.root.resolve()
            with repository_lock(root):
                common_preflight(root, config, require_prepared=False)
                progress.complete("preflight")
                progress.start("check")
                run_checks(root, config.check_commands(), publication.readback,
                           partial(subprocess_command, timeout=config.command_timeout_seconds))
        elif args.command == "prepare":
            print(json.dumps(prepare(args.root, config, progress=progress).__dict__, sort_keys=True))
        elif args.command == "publish":
            published = publish(args.root, config, progress=progress)
            print(json.dumps({
                "completed": published.completed,
                "output": "publication and verification completed",
            }, sort_keys=True))
        elif args.command == "recover":
            print(json.dumps(recover(args.root, config), sort_keys=True))
        else:
            print(json.dumps(unprepare(args.root, config, progress=progress), sort_keys=True))
    except (OSError, UnicodeError):
        print(json.dumps(progress.failure(RecoveryRequired("release input or filesystem operation failed")), sort_keys=True))
        return 1
    except (ValueError, RuntimeError) as error:
        print(json.dumps(progress.failure(error), sort_keys=True))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
