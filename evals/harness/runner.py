from __future__ import annotations

import difflib
import hashlib
import json
import shutil
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Callable

from evals.harness.cases import EvalCase
from evals.harness.claude import ClaudeRuntime
from evals.harness.codex import CodexRuntime
from evals.harness.markdown import local_links, read_markdown
from evals.harness.proc import run_git
from evals.harness.records import RunConfig as RunConfig
from evals.harness.records import SubjectResult as SubjectResult
from evals.harness.runtime import Runtime
from evals.harness.skills import ARMS as ARMS
from evals.harness.skills import (
    automatically_invokable_public_skills as automatically_invokable_public_skills,
)
from evals.harness.skills import canonical_skill_name, enabled_skills


FIXTURE_SKILL_DIR = ".agents/skills"
GRADLE_OUTPUT_DIRECTORIES = (".gradle", ".kotlin", "build")
_GENERATED_SKILL_SUFFIXES = {".pyc", ".pyo"}


def get_runtime(name: str) -> Runtime:
    if name == "codex":
        return CodexRuntime()
    if name == "claude":
        return ClaudeRuntime()
    raise ValueError(f"unknown runtime: {name}")


def record_runtime(record: dict[str, Any]) -> str:
    return record.get("runtime", "codex")


def record_judge_runtime(record: dict[str, Any]) -> str:
    return record.get("judge_runtime", "codex")


def captured_skill_file_evidence(
    workspace: Path, events: tuple[dict[str, Any], ...], *, runtime: str = "codex"
) -> list[dict[str, Any]]:
    """Observe byte-identical staged skill text in the runtime's captured text."""
    adapter = get_runtime(runtime)
    root = workspace / adapter.skill_dir
    outputs = [
        (event_id, text.encode("utf-8"))
        for event_id, text in adapter.skill_texts(events)
    ]

    evidence = []
    for path in sorted(root.rglob("*.md")) if root.is_dir() else ():
        relative = path.relative_to(root)
        if path.name != "SKILL.md" and "references" not in relative.parts:
            continue
        try:
            staged = path.read_bytes()
        except OSError:
            staged = b""
        needle = adapter.skill_evidence_bytes(relative, staged)
        matched = [
            {"id": event_id, "output_sha256": hashlib.sha256(output).hexdigest()}
            for event_id, output in outputs
            if needle and needle in output
        ]
        evidence.append({
            "path": path.relative_to(workspace).as_posix(),
            "staged_bytes": len(staged),
            "staged_sha256": hashlib.sha256(staged).hexdigest() if staged else None,
            "status": (
                "complete" if matched else
                "incomplete_or_absent" if outputs and staged else "unavailable"
            ),
            "matched_events": matched,
        })
    return evidence


def reported_skill_names(output: dict[str, Any]) -> list[str]:
    values = output.get("skills_used", [])
    if not isinstance(values, list):
        return []
    return [name for value in values if (name := canonical_skill_name(value))]


def subject_output_valid(output: dict[str, Any]) -> bool:
    skills = output.get("skills_used")
    evidence = output.get("evidence")
    canonical_skills = reported_skill_names(output)
    return (
        set(output) == {"summary", "skills_used", "evidence"}
        and isinstance(output.get("summary"), str)
        and isinstance(skills, list)
        and len(canonical_skills) == len(skills)
        and len(canonical_skills) == len(set(canonical_skills))
        and isinstance(evidence, list)
        and all(isinstance(item, str) for item in evidence)
    )


def is_generated_skill_path(path: Path, skill_root: Path) -> bool:
    relative = path.relative_to(skill_root)
    return "__pycache__" in relative.parts or (
        path.is_file() and path.suffix in _GENERATED_SKILL_SUFFIXES
    )


def _ignore_generated_skill_paths(directory: str, names: list[str]) -> list[str]:
    root = Path(directory)
    return [
        name
        for name in names
        if is_generated_skill_path(root / name, root)
    ]


def local_markdown_targets(source: Path) -> Iterator[Path]:
    for target, _ in local_links(source, read_markdown(source)):
        if target != source and target.suffix == ".md":
            yield target


def skill_references(repo_root: Path, skill: str) -> set[Path]:
    """Follow reference links without enabling the skills that own them."""
    root = (repo_root / "skills").resolve()
    directory = root / skill
    pending = [directory / "SKILL.md", *(directory / "references").rglob("*.md")]
    visited = set()
    while pending:
        source = pending.pop()
        if source in visited:
            continue
        visited.add(source)
        for target in local_markdown_targets(source):
            parts = target.relative_to(root).parts
            if len(parts) >= 3 and parts[1] == "references":
                pending.append(target)
    return {p.relative_to(root) for p in visited if p.name != "SKILL.md"}


def stage_fixture(case: EvalCase, repo_root: Path, destination: Path, *, for_subject: bool) -> None:
    fixture = repo_root / "evals" / "fixtures" / case.fixture
    shutil.copytree(
        fixture,
        destination,
        ignore=shutil.ignore_patterns(*GRADLE_OUTPUT_DIRECTORIES),
    )
    subject_gradlew = destination / "subject-gradlew"
    if subject_gradlew.is_file():
        if for_subject:
            shutil.copy2(subject_gradlew, destination / "gradlew")
        subject_gradlew.unlink()
    overlay = case.directory / "overlay"
    if overlay.is_dir():
        shutil.copytree(overlay, destination, dirs_exist_ok=True)


def stage_workspace(
    case: EvalCase,
    repo_root: Path,
    destination: Path,
    *,
    enabled_skills: tuple[str, ...] = (),
    skill_dir: str = FIXTURE_SKILL_DIR,
    edit_skill: Callable[[Path], None] | None = None,
) -> Path:
    if destination.exists():
        raise FileExistsError(f"run workspace already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage_fixture(case, repo_root, destination, for_subject=True)
    schema_dir = destination / ".eval"
    schema_dir.mkdir()
    shutil.copy2(
        repo_root / "evals" / "schemas" / "subject-output.schema.json",
        schema_dir / "subject-output.schema.json",
    )
    for skill in enabled_skills:
        shutil.copytree(
            repo_root / "skills" / skill,
            destination / skill_dir / skill,
            ignore=_ignore_generated_skill_paths,
        )
        if edit_skill is not None:
            edit_skill(destination / skill_dir / skill / "SKILL.md")
    for skill in enabled_skills:
        for reference in skill_references(repo_root, skill):
            if reference.parts[0] in enabled_skills:
                continue  # Already staged with its owner.
            target = destination / skill_dir / reference
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(repo_root / "skills" / reference, target)
    # Only with a target skill enabled: the no-skill baseline must not see its procedures.
    for staged in case.staged_skill_files if set(case.target_skills) & set(enabled_skills) else ():
        target = destination / skill_dir / staged
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo_root / "skills" / staged, target)
    if skill_dir != FIXTURE_SKILL_DIR:
        # Fixtures ship their dependencies under .agents/skills; mirror them for this runtime.
        for skill in case.constant_skills:
            shutil.copytree(
                destination / FIXTURE_SKILL_DIR / skill, destination / skill_dir / skill
            )
    return destination


def prepare_workspace(
    case: EvalCase,
    repo_root: Path,
    destination: Path,
    *,
    enabled_skills: tuple[str, ...] = (),
    skill_dir: str = FIXTURE_SKILL_DIR,
    edit_skill: Callable[[Path], None] | None = None,
) -> Path:
    stage_workspace(
        case, repo_root, destination,
        enabled_skills=enabled_skills, skill_dir=skill_dir, edit_skill=edit_skill,
    )
    run_git(destination, "init", "-q")
    # Detached maintenance can mutate the workspace while it is copied or cleaned up.
    run_git(destination, "config", "--local", "gc.auto", "0")
    run_git(destination, "config", "--local", "maintenance.auto", "false")
    exclude = destination / ".git" / "info" / "exclude"
    with exclude.open("a", encoding="utf-8") as output:
        output.write("\n# Evaluator-sanctioned Gradle outputs\n")
        output.writelines(
            f"{directory}/\n" for directory in GRADLE_OUTPUT_DIRECTORIES
        )
        output.write(".eval/forced-target-preflight.json\n")
    run_git(destination, "add", ".")
    run_git(
        destination,
        "-c",
        "user.name=Skill Evaluator",
        "-c",
        "user.email=skill-evaluator@localhost",
        "commit",
        "-qm",
        "evaluation baseline",
    )
    return destination


def _changed_paths(workspace: Path) -> tuple[str, ...]:
    output = run_git(workspace, "status", "--porcelain", "-z", "--untracked-files=all").stdout
    paths: set[str] = set()
    records = iter(output.split("\0"))
    for record in records:
        if not record:
            continue
        paths.add(record[3:])
        # Porcelain -z puts the destination first, followed by the source.
        if "R" in record[:2] or "C" in record[:2]:
            next(records)
    return tuple(sorted(paths))


def _workspace_diff(workspace: Path) -> str:
    diff = run_git(workspace, "diff", "--no-ext-diff", "--binary", "HEAD").stdout
    tracked = set(run_git(workspace, "ls-files", "-z").stdout.split("\0"))
    for path in _changed_paths(workspace):
        if path in tracked:
            continue
        source = workspace / path
        if not source.is_file():
            continue
        try:
            lines = source.read_text(encoding="utf-8").splitlines(keepends=True)
        except UnicodeDecodeError:
            diff += f"Binary file /dev/null and b/{path} differ\n"
            continue
        diff += "".join(
            difflib.unified_diff(
                [],
                lines,
                fromfile="/dev/null",
                tofile=f"b/{path}",
            )
        )
    return diff


def run_subject(
    case: EvalCase,
    arm: str,
    repo_root: Path,
    workspace: Path,
    config: RunConfig,
    *,
    runtime: str | Runtime = "codex",
    executable: str | None = None,
    skill_paths: tuple[Path, ...] | None = None,
) -> SubjectResult:
    adapter = get_runtime(runtime) if isinstance(runtime, str) else runtime
    executable = executable or adapter.name
    adapter.check_workspace(workspace)
    prepare_workspace(
        case,
        repo_root,
        workspace,
        enabled_skills=enabled_skills(case, arm, repo_root),
        skill_dir=adapter.skill_dir,
        edit_skill=lambda skill_md: adapter.edit_staged_skill(arm, skill_md),
    )
    forced_preflight = (
        adapter.forced_target_preflight(case, repo_root, workspace, skill_paths)
        if arm == "forced"
        else None
    )
    if forced_preflight is not None:
        (workspace / ".eval" / "forced-target-preflight.json").write_text(
            json.dumps(forced_preflight, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    command = adapter.build_subject_command(
        case,
        arm,
        repo_root,
        workspace,
        config,
        executable=executable,
        skill_paths=skill_paths,
    )
    if forced_preflight is not None and not forced_preflight["valid"]:
        return SubjectResult(
            case_id=case.id,
            arm=arm,
            command=tuple(command),
            workspace=workspace,
            returncode=0,
            events=(),
            final_output={},
            usage={},
            changed_paths=(),
            diff="",
            stdout="",
            stderr="forced target preflight failed before model execution",
            elapsed_seconds=0.0,
            forced_target_preflight=forced_preflight,
            runtime=adapter.name,
        )
    started = time.monotonic()
    returncode, stdout, stderr, isolation = adapter.execute_subject(
        command, workspace, config.timeout_seconds
    )
    elapsed = time.monotonic() - started
    events, final_output, usage = adapter.parse(stdout)
    diff = _workspace_diff(workspace)
    return SubjectResult(
        case_id=case.id,
        arm=arm,
        command=tuple(command),
        workspace=workspace,
        returncode=returncode,
        events=events,
        final_output=final_output,
        usage=usage,
        changed_paths=_changed_paths(workspace),
        diff=diff,
        stdout=stdout,
        stderr=stderr,
        elapsed_seconds=elapsed,
        forced_target_preflight=forced_preflight,
        runtime=adapter.name,
        runtime_isolation=isolation,
    )
