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
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Iterable, Iterator, Literal, Mapping, Protocol, Sequence
from urllib.parse import unquote_to_bytes, urlsplit


VERSION = re.compile(r"^[0-9]+(?:\.[0-9]+)+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?$")
ENV_KEY = re.compile(r"(?:export[ \t]+)?([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*(.*)$")
ENV_PARAMETER = re.compile(r"\$[A-Za-z_0-9?*@#!$-]")


class CommandRunner(Protocol):
    def __call__(self, argv: Sequence[str], *, cwd: Path, env: Mapping[str, str] | None = None) -> str: ...


class RecoveryRequired(RuntimeError):
    """A remote or publication state needs an explicit human recovery decision."""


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
        readback = self.readback
        mode = self._publication.get("mode")
        if not isinstance(mode, str) or mode not in ("local", "tag-ci"):
            raise ValueError("publication.mode must be local or tag-ci")
        command = command_argv(self._publication.get("command" if mode == "local" else "ci_check"), self)
        return PublicationConfig(mode, command, readback)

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


def get_property(key: str, path: Path) -> str:
    require_string(key, "version_key")
    values = [line.split("=", 1)[1].strip() for line in path.read_text(encoding="utf-8").splitlines()
              if line.startswith(f"{key}=")]
    if len(values) != 1:
        raise ValueError(f"expected exactly one {key} property in {path}")
    return values[0]


def updated_property(key: str, value: str, path: Path) -> str:
    require_string(key, "version_key")
    lines = path.read_bytes().decode("utf-8").splitlines(keepends=True)
    prefix = f"{key}="
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one {key} property in {path}")
    index = matches[0]
    old_line = lines[index]
    lines[index] = f"{prefix}{value}" + old_line[len(old_line.splitlines()[0]):]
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
        properties = api_file.parent.parent / "gradle.properties"
        if properties.exists() and re.search(
            r"^POM_ARTIFACT_ID=", properties.read_text(encoding="utf-8"), re.MULTILINE
        ):
            result.append(api_file)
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


def subprocess_command(argv: Sequence[str], *, cwd: Path, env: Mapping[str, str] | None = None) -> str:
    result = subprocess.run(
        list(argv), cwd=cwd, env=None if env is None else dict(env), text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
    )
    if result.returncode:
        raise RuntimeError("command failed")
    return result.stdout


def run_git(root: Path, args: Sequence[str], *, allow_failure: bool = False,
            env: Mapping[str, str] | None = None) -> str:
    nul_terminated = "-z" in args
    result = subprocess.run(
        ["git", *args], cwd=root, env=env, text=not nul_terminated, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=False,
    )
    if result.returncode and not allow_failure:
        raise ValueError("git command failed")
    return os.fsdecode(result.stdout) if nul_terminated else result.stdout.strip()


def git_status(root: Path) -> list[str]:
    status = run_git(root, ["status", "--porcelain", "-z", "--no-renames", "--untracked-files=all"])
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
    expected = f"Release-Config-SHA256: {config.digest}"
    message = run_git(root, ["log", "-1", "--format=%B"])
    if expected not in message.splitlines():
        raise RecoveryRequired("current prepared release commit was made with different release configuration")


def require_prepared_intact(root: Path, config: ReleaseConfig, prepared_sha: str) -> None:
    if git_status(root) or run_git(root, ["rev-parse", "HEAD"]) != prepared_sha:
        raise RecoveryRequired("prepared release state changed; inspect before publishing")
    if run_git(root, ["rev-parse", "--verify", f"refs/tags/{config.tag}"], allow_failure=True) != prepared_sha:
        raise RecoveryRequired("prepared release tag changed; inspect before publishing")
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
            command_runner: CommandRunner = subprocess_command) -> PrepareResult:
    root = root.resolve()
    config = ReleaseConfig.parse(config)
    publication = config.publication
    checks = list(config.check_commands())
    destination = common_preflight(root, config, require_prepared=False)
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
        run_checks(root, checks, publication.readback, command_runner)
        if run_git(root, ["rev-parse", "HEAD"]) != initial_sha:
            raise ValueError("release check changed HEAD")
        expected_worktree_changes(root, planned_files)
        staging_started = True
        run_git(root, ["add", "--", *(f":(literal){path.relative_to(root).as_posix()}" for path in planned_files)])
        run_git(
            root,
            [
                "commit", "-m", f"Prepare for release {release}\n\n"
                f"Release-Config-SHA256: {config.digest}\n{destination_trailer(destination)}",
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
            raise ValueError(message) from None
        raise RuntimeError(message) from None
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
    if state not in {"absent", "published", "unknown"}:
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


def publish(root: Path, config: ReleaseConfig | Mapping[str, object], *, command_runner: CommandRunner = subprocess_command,
            process_env: Mapping[str, str] | None = None) -> PublishResult:
    root = root.resolve()
    config = ReleaseConfig.parse(config)
    publication = config.publication
    destination = common_preflight(root, config, require_prepared=True)
    require_config_binding(root, config)
    prepared_sha = run_git(root, ["rev-parse", "HEAD"])
    branch_ref = f"refs/heads/{config.branch}"
    tag_ref = f"refs/tags/{config.tag}"

    def push_prepared_refs() -> None:
        git_at_destination(root, destination, "push", f"{prepared_sha}:{branch_ref}",
                           f"{prepared_sha}:{tag_ref}", atomic=True)

    try:
        run_checks(root, config.check_commands(), publication.readback, command_runner, process_env)
    except Exception as error:
        raise RecoveryRequired("prepared release validation failed; inspect before publishing") from error
    require_prepared_intact(root, config, prepared_sha)
    try:
        state = artifact_state(root, publication.readback, command_runner, process_env)
    except Exception as error:
        raise RecoveryRequired("artifact inspection failed; inspect recovery state before publishing") from error
    if state != "absent":
        raise RecoveryRequired(f"artifact state is {state}; inspect recovery state before retrying publication")
    require_prepared_intact(root, config, prepared_sha)
    if publication.mode == "local":
        environment = credential_environment(config, dict(os.environ if process_env is None else process_env))
    try:
        if publication.mode == "local":
            command_runner(list(publication.command), cwd=root, env=environment)
        else:
            push_prepared_refs()
            ci = command_runner(
                list(publication.command), cwd=root, env=non_publication_env(publication.readback, process_env)
            )
            try:
                ci_state = json.loads(ci)["state"]
            except (json.JSONDecodeError, KeyError, TypeError) as error:
                raise RecoveryRequired("CI verifier returned an unreadable state") from error
            if ci_state != "passed":
                raise RecoveryRequired("CI verification did not pass; inspect before retrying")
    except RecoveryRequired:
        raise
    except Exception as error:
        raise RecoveryRequired("publication command failed; inspect remote and artifact state before retrying") from error
    try:
        final_state = artifact_state(root, publication.readback, command_runner, process_env)
    except Exception as error:
        raise RecoveryRequired("artifact verification failed; inspect recovery state before retrying") from error
    if final_state != "published":
        raise RecoveryRequired("artifact did not verify as published; do not retry automatically")
    require_prepared_intact(root, config, prepared_sha)
    if publication.mode == "local":
        try:
            push_prepared_refs()
        except Exception as error:
            raise RecoveryRequired("artifact published but Git push failed; inspect before retrying") from error
    verify_remote_git(root, config, destination)
    try:
        version_file, _changelog, _api_files = release_paths(root, config)
        _release, next_version = config.versions
        atomic_write(version_file, updated_property(config.version_key, next_version, version_file).encode("utf-8"))
        run_git(root, ["add", "--", f":(literal){version_file.relative_to(root).as_posix()}"])
        run_git(root, ["commit", "-m", "Prepare next development version"])
        next_sha = run_git(root, ["rev-parse", "HEAD"])
        git_at_destination(root, destination, "push", f"{next_sha}:{branch_ref}")
        remote_branch = git_at_destination(root, destination, "ls-remote", branch_ref)
        if not remote_branch.startswith(next_sha):
            raise RecoveryRequired("next development branch did not verify after push")
    except Exception as error:
        raise RecoveryRequired("release verified but next development version could not be completed; inspect before retrying") from error
    return PublishResult(completed=True)


def recover(root: Path, config: ReleaseConfig | Mapping[str, object], *,
            command_runner: CommandRunner = subprocess_command) -> dict[str, str]:
    """Read live recovery evidence without publishing, pushing, or changing files."""
    root = root.resolve()
    config = ReleaseConfig.parse(config)
    readback = config.readback
    tag = config.tag
    remote = config.recovery_remote
    branch = config.branch
    local_tag = run_git(root, ["rev-parse", "--verify", f"refs/tags/{tag}"], allow_failure=True)
    destination: str | None
    try:
        destination = push_destination(root, remote)
        if local_tag:
            message = run_git(root, ["log", "-1", "--format=%B", local_tag])
            if destination_trailer(destination) not in message.splitlines():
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
        artifact = artifact_state(root, readback, command_runner)
    except Exception:
        artifact = "unknown"
    return {
        "artifact": artifact,
        "local_tag": local_tag or "absent",
        "remote_tag": remote_state(f"refs/tags/{tag}"),
        "remote_branch": remote_state(f"refs/heads/{branch}"),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--config", type=Path, required=True, help="Repository-specific release JSON")
    parser.add_argument("command", choices=("preflight", "prepare", "publish", "recover"))
    args = parser.parse_args(argv)
    try:
        config = ReleaseConfig.parse(json.loads(args.config.read_text(encoding="utf-8")))
        if args.command == "preflight":
            publication = config.publication
            root = args.root.resolve()
            common_preflight(root, config, require_prepared=False)
            run_checks(root, config.check_commands(), publication.readback, subprocess_command)
        elif args.command == "prepare":
            print(json.dumps(prepare(args.root, config).__dict__, sort_keys=True))
        elif args.command == "publish":
            published = publish(args.root, config)
            print(json.dumps({
                "completed": published.completed,
                "output": "publication and verification completed",
            }, sort_keys=True))
        else:
            print(json.dumps(recover(args.root, config), sort_keys=True))
    except (ValueError, RecoveryRequired, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
