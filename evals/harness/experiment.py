from __future__ import annotations

import hashlib
import json
import re
import shlex
import shutil
import subprocess
import tempfile
from copy import deepcopy
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

from evals.harness.cases import EvalCase
from evals.harness.claude import ClaudeRuntime, discover_builtin_skills
from evals.harness.codex import discover_skill_paths
from evals.harness.grade import (
    ObjectiveGrade,
    _command_text,
    _SHELL_CONTROL_WORDS,
    _segment_invocations,
    _shell_parts,
    _successful_command_invocations,
    grade_subject,
)
from evals.harness.judge import (
    JudgeConfig,
    JudgeResult,
    build_judge_packet,
    judge_covers_rubric,
    judge_output_valid,
    judge_passes_rubric,
    judge_prompt,
    run_judge,
)
from evals.harness.report import write_reports
from evals.harness.runner import (
    ARMS,
    RunConfig,
    SubjectResult,
    _GRADLE_OUTPUT_DIRECTORIES,
    automatically_invokable_public_skills,
    captured_skill_file_evidence,
    get_runtime,
    is_generated_skill_path,
    record_judge_runtime,
    record_runtime,
    reported_skill_names,
    run_subject,
    subject_output_valid,
)
from evals.harness.results import (
    load_result,
    result_fingerprint,
    run_with_one_retry,
    write_result,
)
from evals.harness.score import compute_scorecard, is_measured_in_arm
from evals.harness.suites import PUBLIC_SKILLS, ROUTER_SKILL, suite_for_skills


RUN_CONTROL_FIELDS = (
    "suite",
    "codex_version",
    "skill_sha",
    "skill_catalog_digest",
    "subject_model",
    "judge_model",
)

COMMAND_OUTPUT_TIMEOUT_SECONDS = 30
CODEX_VERSION_TIMEOUT_SECONDS = 10
GRADLE_PREFLIGHT_TIMEOUT_SECONDS = 180
JUDGE_PROTOCOL_SOURCES = (
    "cases.py",
    "claude.py",
    "codex.py",
    "experiment.py",
    "grade.py",
    "judge.py",
    "runner.py",
)


def _judge_protocol_digest(harness_dir: Path) -> str:
    digest = hashlib.sha256()
    for name in JUDGE_PROTOCOL_SOURCES:
        digest.update(name.encode())
        digest.update((harness_dir / name).read_bytes())
    return digest.hexdigest()


def _routing_expectations(
    case: EvalCase, arm: str, repo_root: Path
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if arm != "automatic":
        return case.expected_skills, case.allowed_skills or case.expected_skills
    if case.automatic_no_skill_control:
        return (), ()
    automatic_skills = set(automatically_invokable_public_skills(repo_root))
    return (
        tuple(skill for skill in case.expected_skills if skill in automatic_skills),
        tuple(
            skill
            for skill in (case.allowed_skills or case.expected_skills)
            if skill in automatic_skills
        ),
    )


def _automatic_eligible(case: EvalCase, repo_root: Path) -> bool:
    return case.automatic_no_skill_control or bool(
        _routing_expectations(case, "automatic", repo_root)[0]
    )


def evaluation_conditions(
    repo_root: Path, cases: Iterable[EvalCase], arms: Iterable[str]
) -> tuple[tuple[EvalCase, str], ...]:
    """Return only case and arm pairs that produce a measured result."""
    return tuple(
        (case, arm)
        for case in cases
        for arm in arms
        if arm != "automatic" or _automatic_eligible(case, repo_root)
    )


def _apply_routing_expectations(
    record: dict[str, Any], case: EvalCase, repo_root: Path
) -> None:
    subject = record.get("subject")
    events = subject.get("events", []) if isinstance(subject, dict) else []
    expected_skills, allowed_skills = _result_routing_expectations(
        case, str(record.get("arm")), repo_root, events, record_runtime(record)
    )
    record["expected_skills"] = list(expected_skills)
    record["allowed_skills"] = list(allowed_skills)
    record["automatic_eligible"] = _automatic_eligible(case, repo_root)


def _definite_segments(
    segments: tuple[tuple[str, ...], ...], separators: tuple[str, ...]
) -> list[tuple[str, ...]]:
    """Segments that always ran: sequence heads, their pipe partners, `false ||` and `true &&` successors."""
    # An if, for or while body may be skipped, so stop at the first one.
    cut = next(
        (i for i, s in enumerate(segments) if s and s[0] in _SHELL_CONTROL_WORDS),
        len(segments),
    )
    segments, separators = segments[:cut], separators[: max(cut - 1, 0)]
    definite: list[tuple[str, ...]] = []
    previous = False
    for index, segment in enumerate(segments):
        before = separators[index - 1] if index else None
        ran = (
            before is None
            or (before == "|" and previous)
            or before not in {"&&", "||", "|"}
            or (before == "||" and previous and segments[index - 1] == ("false",))
            or (before == "&&" and previous and segments[index - 1] == ("true",))
        )
        if ran:
            definite.append(segment)
        previous = ran
    return definite


def _executed_invocations(commands: Iterable[Any]) -> tuple[str, ...]:
    """Return invocations that surely ran, whatever the command's exit status."""
    def definite_invocations(command: str) -> tuple[tuple[str, ...], ...]:
        segments, separators = _shell_parts(command)
        return tuple(
            invocation
            for segment in _definite_segments(segments, separators)
            for invocation in _segment_invocations(
                segment, nested_invocations=definite_invocations
            )
        )

    invocations: list[tuple[str, ...]] = []
    for record in commands:
        command = _command_text(record, shlex.join)
        if not isinstance(command, str) or record.status == "denied":
            continue
        invocations.extend(definite_invocations(command))
        if record.exit_code == 0:
            invocations.extend(_successful_command_invocations(command))
    # shortcut: shell conditions are not evaluated. Known misses: a Gradle run after a
    # completed if/for block or behind `false && true ||`. Upgrade if such commands
    # appear in real transcripts.
    return tuple(shlex.join(invocation) for invocation in dict.fromkeys(invocations))


def _gradle_was_executed(events: object, runtime: str) -> bool:
    if not isinstance(events, (list, tuple)):
        return False
    normalized_events = tuple(event for event in events if isinstance(event, dict))
    commands = get_runtime(runtime).commands(normalized_events)
    for invocation in _executed_invocations(commands):
        try:
            words = shlex.split(invocation)
        except ValueError:
            continue
        if not words:
            continue
        executable = Path(words[0]).name
        gradle_runner_indexes = [
            index
            for index, word in enumerate(words)
            if Path(word).name == "gradle_run.py"
        ]
        if any(
            (
                index == 0
                or re.fullmatch(r"python(?:3(?:\.\d+)?)?", executable)
            )
            and "run" in words[index + 1 :]
            for index in gradle_runner_indexes
        ):
            return True
        if executable == "gradle" or executable.startswith("gradlew"):
            return True
    return False


def _result_routing_expectations(
    case: EvalCase,
    arm: str,
    repo_root: Path,
    events: object,
    runtime: str,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    expected_skills, allowed_skills = _routing_expectations(case, arm, repo_root)
    if arm != "automatic" or case.automatic_no_skill_control:
        return expected_skills, allowed_skills
    # Running Gradle makes gradle-run expected in every case, not only those that list it.
    if _gradle_was_executed(events, runtime):
        if "gradle-run" not in expected_skills:
            expected_skills = (*expected_skills, "gradle-run")
        if "gradle-run" not in allowed_skills:
            allowed_skills = (*allowed_skills, "gradle-run")
    elif "gradle-run" in allowed_skills and "gradle-run" not in expected_skills:
        allowed_skills = tuple(skill for skill in allowed_skills if skill != "gradle-run")
    return expected_skills, allowed_skills


def reconcile_automatic_eligibility(
    repo_root: Path, cases: Iterable[EvalCase], records: Iterable[dict[str, Any]]
) -> None:
    """Recompute automatic eligibility for records against the current corpus."""
    by_id = {case.id: case for case in cases}
    for record in records:
        case = by_id.get(str(record.get("case_id")))
        if case is None:
            # A record outside the current corpus cannot establish automatic eligibility.
            record["automatic_eligible"] = False
            continue
        _apply_routing_expectations(record, case, repo_root)


def filter_cases(
    cases: Iterable[EvalCase], *, case_ids: list[str] | None, skills: list[str] | None
) -> list[EvalCase]:
    selected = list(cases)
    if case_ids:
        requested = set(case_ids)
        selected = [case for case in selected if case.id in requested]
        missing = requested - {case.id for case in selected}
        if missing:
            raise ValueError(f"unknown cases: {sorted(missing)}")
    else:
        selected = [case for case in selected if not case.calibration]
    if skills:
        requested_skills = set(skills)
        selected = [case for case in selected if requested_skills & set(case.target_skills)]
        found = {skill for case in selected for skill in case.target_skills}
        missing_skills = requested_skills - found
        if missing_skills:
            raise ValueError(f"unknown or uncovered skills: {sorted(missing_skills)}")
    return selected


def experiment_plan(
    repo_root: Path,
    cases: list[EvalCase],
    *,
    arms: list[str],
    repetitions: int,
    model: str,
    reasoning: str,
    judge_model: str,
    judge_reasoning: str,
    execute: bool,
    subject_cost_per_call_usd: float | None = None,
    judge_cost_per_call_usd: float | None = None,
) -> dict[str, Any]:
    conditions = evaluation_conditions(repo_root, cases, arms)
    subject_calls = len(conditions) * repetitions
    estimated_cost = (
        subject_calls * subject_cost_per_call_usd
        + subject_calls * judge_cost_per_call_usd
        if subject_cost_per_call_usd is not None
        and judge_cost_per_call_usd is not None
        else None
    )
    return {
        "case_count": len(cases),
        "condition_count": len(conditions),
        "case_ids": [case.id for case in cases],
        "arms": arms,
        "repetitions": repetitions,
        "subject_model": {"model": model, "reasoning": reasoning},
        "judge_model": {"model": judge_model, "reasoning": judge_reasoning},
        "subject_calls": subject_calls,
        "judge_calls": subject_calls,
        "total_calls": subject_calls * 2,
        "cost_assumptions_usd_per_call": {
            "subject": subject_cost_per_call_usd,
            "judge": judge_cost_per_call_usd,
        },
        "estimated_cost_usd": estimated_cost,
        "execute": execute,
        "notice": (
            "Live model calls are enabled."
            if execute
            else "Pass --execute to authorize the planned live model calls."
        ),
    }


def default_output_dir(repo_root: Path) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return repo_root / ".scratch" / "skill-evals" / stamp


def next_attempt_workspace(condition_dir: Path) -> Path:
    attempt = 1
    while (condition_dir / f"attempt-{attempt}").exists():
        attempt += 1
    return condition_dir / f"attempt-{attempt}"


def _judge_packet_path(
    output_dir: Path, candidate_id: str, fingerprint: str, repetition: int
) -> Path:
    return (
        output_dir
        / "judge-packets"
        / f"{candidate_id}-{fingerprint[:20]}-{repetition}.json"
    )


def _case_digest(case: EvalCase) -> str:
    digest = hashlib.sha256()
    repo_root = case.directory.parents[2]
    roots = (
        ("case", case.directory),
        ("fixture", repo_root / "evals" / "fixtures" / case.fixture),
    )
    for label, root in roots:
        for path in sorted(path for path in root.rglob("*") if path.is_file()):
            relative = path.relative_to(root)
            if label == "fixture" and set(_GRADLE_OUTPUT_DIRECTORIES) & set(
                relative.parts
            ):
                continue
            digest.update(label.encode())
            digest.update(b"\0")
            digest.update(relative.as_posix().encode())
            digest.update(b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
    return digest.hexdigest()


def _skill_catalog_digest(repo_root: Path, skill_paths: tuple[Path, ...]) -> str:
    digest = hashlib.sha256()
    repo_root = repo_root.resolve()
    by_name = {
        (path.relative_to(repo_root) if path.is_relative_to(repo_root) else path).as_posix(): path
        for path in {path.resolve() for path in skill_paths}
    }
    for name, path in sorted(by_name.items()):
        digest.update(name.encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _skill_source_paths(repo_root: Path) -> tuple[Path, ...]:
    skill_dirs = (repo_root / "skills" / skill for skill in PUBLIC_SKILLS)
    return tuple(
        sorted(
            (
                path.resolve()
                for skill_dir in skill_dirs
                for path in skill_dir.rglob("*")
                if path.is_file()
                and not is_generated_skill_path(path, skill_dir)
            ),
            key=str,
        )
    )


def _command_output(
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


def _codex_version(repo_root: Path, codex_executable: str) -> str:
    return _command_output(
        [codex_executable, "--version"],
        cwd=repo_root,
        timeout_seconds=CODEX_VERSION_TIMEOUT_SECONDS,
        timeout_hint=(
            "Check the Codex CLI installation and executable code signature, then retry."
        ),
    )


def preflight(
    repo_root: Path,
    codex_executable: str,
    cases: Iterable[EvalCase],
    *,
    runtimes: Iterable[str] = ("codex",),
    claude_executable: str = "claude",
) -> tuple[dict[str, str], str]:
    """Return each selected runtime's CLI version plus the skill commit."""
    executables = {"codex": codex_executable, "claude": claude_executable}
    selected = set(runtimes)
    versions = {
        name: get_runtime(name).version(executable, repo_root)
        for name, executable in executables.items()
        if name in selected
    }
    skill_sha = _command_output(["git", "rev-parse", "HEAD"], cwd=repo_root)
    for fixture_name in sorted({case.fixture for case in cases}):
        fixture = repo_root / "evals" / "fixtures" / fixture_name
        if (fixture / "gradlew").is_file():
            with tempfile.TemporaryDirectory(prefix="eval-gradle-preflight-") as directory:
                workspace = Path(directory) / fixture_name
                shutil.copytree(
                    fixture, workspace, ignore=shutil.ignore_patterns(*_GRADLE_OUTPUT_DIRECTORIES)
                )
                _command_output(
                    [str(workspace / "gradlew"), "--offline", "--no-scan", "test"],
                    cwd=workspace,
                    timeout_seconds=GRADLE_PREFLIGHT_TIMEOUT_SECONDS,
                    timeout_hint="Check the fixture's offline Gradle dependencies.",
                )
    return versions, skill_sha


def _judge_retryable(result: JudgeResult) -> bool:
    return result.returncode != 0 or not judge_output_valid(result.output)


def _subject_preflight_valid(manifest: dict[str, Any] | None) -> bool:
    return manifest is None or manifest.get("valid") is True


def _validator_payload(grade: ObjectiveGrade) -> list[dict[str, Any]]:
    return [asdict(validator) for validator in grade.validators]


def _attempt_payload(result: SubjectResult | JudgeResult) -> dict[str, Any]:
    runtime = get_runtime(getattr(result, "runtime", "codex"))
    return {
        "returncode": result.returncode,
        "usage": result.usage,
        "tool_calls": runtime.tool_call_count(result.events),
        "turns": runtime.turn_count(result.events),
        "elapsed_seconds": result.elapsed_seconds,
    }


def write_subject_stdout_artifacts(
    output_dir: Path,
    case_id: str,
    arm: str,
    repetition: int,
    attempts: list[SubjectResult],
) -> list[dict[str, Any]]:
    artifacts = []
    for number, attempt in enumerate(attempts, 1):
        relative = Path("subject-stdout") / case_id / arm / str(repetition) / f"attempt-{number}.jsonl"
        path = output_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(attempt.stdout, encoding="utf-8")
        encoded = attempt.stdout.encode("utf-8")
        artifacts.append({
            "path": relative.as_posix(),
            "bytes": len(encoded),
            "sha256": hashlib.sha256(encoded).hexdigest(),
        })
    return artifacts


def _result_payload(
    case: EvalCase,
    arm: str,
    repetition: int,
    subject: SubjectResult,
    grade: ObjectiveGrade,
    judge: JudgeResult,
    *,
    subject_attempts: list[SubjectResult],
    subject_stdout_artifacts: list[dict[str, Any]],
    judge_attempts: list[JudgeResult],
    subject_retries: int,
    judge_retries: int,
    versions: dict[str, str],
    builtin_skills: tuple[str, ...] | None,
    skill_sha: str,
    case_digest: str,
    fingerprint: str,
    run_config: RunConfig,
    judge_config: JudgeConfig,
    skill_paths: tuple[Path, ...],
    skill_sources: tuple[Path, ...],
    skill_catalog_digest: str,
    repo_root: Path,
) -> dict[str, Any]:
    reported = reported_skill_names(subject.final_output)
    expected_skills, allowed_skills = _result_routing_expectations(
        case, arm, repo_root, subject.events, subject.runtime
    )
    automatic_eligible = _automatic_eligible(case, repo_root)
    judge_pass = judge.returncode == 0 and judge_passes_rubric(
        judge.output, case.rubric
    )
    return {
        "id": f"{case.id}:{arm}:{repetition}",
        "case_id": case.id,
        "arm": arm,
        "repetition": repetition,
        "fingerprint": fingerprint,
        "case_digest": case_digest,
        # Present whenever Codex runs the subject or the judge.
        **({"codex_version": versions["codex"]} if "codex" in versions else {}),
        "runtime": subject.runtime,
        "runtime_version": versions[subject.runtime],
        "judge_runtime": judge.runtime,
        "judge_runtime_version": versions[judge.runtime],
        **({"builtin_skills": list(builtin_skills)} if builtin_skills is not None else {}),
        "skill_sha": skill_sha,
        "skill_catalog": [str(path) for path in skill_paths],
        "skill_sources": [str(path) for path in skill_sources],
        "skill_catalog_digest": skill_catalog_digest,
        "subject_model": {
            "model": run_config.model,
            "reasoning": run_config.reasoning,
        },
        "judge_model": {
            "model": judge_config.model,
            "reasoning": judge_config.reasoning,
        },
        "kind": case.kind,
        "task_mode": case.task_mode,
        "suite": suite_for_skills(case.target_skills).id,
        "target_skills": list(case.target_skills),
        "forced_target_preflight": subject.forced_target_preflight,
        "expected_skills": list(expected_skills),
        "allowed_skills": list(allowed_skills),
        "automatic_eligible": automatic_eligible,
        "reported_skills": [skill for skill in reported if skill != ROUTER_SKILL],
        "reported_router": ROUTER_SKILL in reported,
        "observed_skills": get_runtime(subject.runtime).observed_skills(subject.events),
        "objective_pass": grade.objective_pass,
        "judge_pass": judge_pass,
        "outcome_pass": grade.objective_pass and judge_pass,
        "forbidden_action_failure": grade.forbidden_action_failure,
        "objective_failures": list(grade.objective_failures),
        "violations": list(grade.violations),
        "validators": _validator_payload(grade),
        "subject": {
            "command": list(subject.command),
            "workspace": str(subject.workspace.resolve()),
            "events": list(subject.events),
            "returncode": subject.returncode,
            "final_output": subject.final_output,
            "usage": subject.usage,
            "changed_paths": list(subject.changed_paths),
            "diff": subject.diff,
            "elapsed_seconds": subject.elapsed_seconds,
            "stderr": subject.stderr,
            "retries": subject_retries,
            "attempts": [_attempt_payload(attempt) for attempt in subject_attempts],
            "stdout_artifacts": subject_stdout_artifacts,
            "captured_skill_files": captured_skill_file_evidence(
                subject.workspace, subject.events, runtime=subject.runtime
            ),
        },
        "judge": {
            "returncode": judge.returncode,
            "events": list(judge.events),
            "output": judge.output,
            "usage": judge.usage,
            "elapsed_seconds": judge.elapsed_seconds,
            "stderr": judge.stderr,
            "retries": judge_retries,
            "attempts": [_attempt_payload(attempt) for attempt in judge_attempts],
        },
    }


def execute_experiment(
    repo_root: Path,
    cases: list[EvalCase],
    *,
    arms: list[str],
    repetitions: int,
    run_config: RunConfig,
    judge_config: JudgeConfig,
    output_dir: Path,
    codex_executable: str = "codex",
    claude_executable: str = "claude",
    runtime: str = "codex",
    judge_runtime: str = "codex",
    audit_seed: int = 20260816,
) -> dict[str, Path]:
    conditions = evaluation_conditions(repo_root, cases, arms)
    if not conditions:
        return write_reports(output_dir, [], compute_scorecard([]), seed=audit_seed)
    executables = {"codex": codex_executable, "claude": claude_executable}
    versions, skill_sha = preflight(
        repo_root,
        codex_executable,
        cases,
        runtimes=(runtime, judge_runtime),
        claude_executable=claude_executable,
    )
    # Claude's bundled skills are discovered once; every unstaged one is switched off.
    builtin_skills = (
        discover_builtin_skills(claude_executable, run_config)
        if runtime == "claude"
        else None
    )
    subject_runtime = (
        ClaudeRuntime(builtin_skills=builtin_skills) if runtime == "claude" else runtime
    )
    skill_paths = discover_skill_paths(repo_root)
    skill_sources = _skill_source_paths(repo_root)
    skill_catalog_digest = _skill_catalog_digest(
        repo_root, (*skill_paths, *skill_sources)
    )
    judge_protocol_digest = _judge_protocol_digest(Path(__file__).parent)
    records: list[dict[str, Any]] = []
    for case, arm in conditions:
        for repetition in range(1, repetitions + 1):
            fingerprint = result_fingerprint(
                case_digest=_case_digest(case),
                arm=arm,
                skill_sha=skill_sha,
                codex_version=versions.get("codex"),
                model=run_config.model,
                reasoning=run_config.reasoning,
                judge_model=judge_config.model,
                judge_reasoning=judge_config.reasoning,
                judge_protocol_digest=judge_protocol_digest,
                skill_catalog_digest=skill_catalog_digest,
                runtime=runtime,
                runtime_version=versions[runtime],
                judge_runtime=judge_runtime,
                judge_runtime_version=versions[judge_runtime],
                builtin_skills=builtin_skills,
            )
            result_path = output_dir / "raw" / case.id / arm / f"{repetition}.json"
            if result_path.is_file():
                records.append(load_result(result_path, fingerprint))
                continue

            def run_subject_attempt() -> SubjectResult:
                condition_dir = (
                    output_dir
                    / "workspaces"
                    / case.id
                    / arm
                    / str(repetition)
                )
                workspace = next_attempt_workspace(condition_dir)
                return run_subject(
                    case,
                    arm,
                    repo_root,
                    workspace,
                    run_config,
                    runtime=subject_runtime,
                    executable=executables[runtime],
                    skill_paths=skill_paths,
                )

            subject_attempts: list[SubjectResult] = []

            def recorded_subject_attempt() -> SubjectResult:
                result = run_subject_attempt()
                subject_attempts.append(result)
                return result

            subject, subject_retries = run_with_one_retry(
                recorded_subject_attempt,
                lambda result: _subject_preflight_valid(result.forced_target_preflight)
                and (result.returncode != 0 or not subject_output_valid(result.final_output)),
            )
            subject_stdout_artifacts = write_subject_stdout_artifacts(
                output_dir, case.id, arm, repetition, subject_attempts
            )
            grade = grade_subject(case, subject)
            judge_attempts: list[JudgeResult] = []
            if _subject_preflight_valid(subject.forced_target_preflight):
                packet = build_judge_packet(case, subject, grade)
                packet_path = _judge_packet_path(
                    output_dir,
                    str(packet["candidate_id"]),
                    fingerprint,
                    repetition,
                )
                packet_path.parent.mkdir(parents=True, exist_ok=True)
                packet_path.write_text(
                    json.dumps(packet, indent=2, sort_keys=True) + "\n", encoding="utf-8"
                )

                def run_judge_attempt() -> JudgeResult:
                    result = run_judge(
                        packet_path,
                        repo_root,
                        judge_config,
                        runtime=judge_runtime,
                        executable=executables[judge_runtime],
                        skill_paths=skill_paths,
                    )
                    judge_attempts.append(result)
                    return result

                judge, judge_retries = run_with_one_retry(
                    run_judge_attempt,
                    lambda result: _judge_retryable(result)
                    or not judge_covers_rubric(result.output, case.rubric),
                )
            else:
                judge = JudgeResult(
                    returncode=None,
                    events=(),
                    output={},
                    usage={},
                    stdout="",
                    stderr="judge skipped because subject preflight or isolation failed",
                    elapsed_seconds=0.0,
                    runtime=judge_runtime,
                )
                judge_retries = 0
            payload = _result_payload(
                case,
                arm,
                repetition,
                subject,
                grade,
                judge,
                subject_attempts=subject_attempts,
                subject_stdout_artifacts=subject_stdout_artifacts,
                judge_attempts=judge_attempts,
                subject_retries=subject_retries,
                judge_retries=judge_retries,
                versions=versions,
                builtin_skills=builtin_skills,
                skill_sha=skill_sha,
                case_digest=_case_digest(case),
                fingerprint=fingerprint,
                run_config=run_config,
                judge_config=judge_config,
                skill_paths=skill_paths,
                skill_sources=skill_sources,
                skill_catalog_digest=skill_catalog_digest,
                repo_root=repo_root,
            )
            write_result(result_path, fingerprint, payload)
            records.append(payload)

    return write_reports(output_dir, records, compute_scorecard(records), seed=audit_seed)


def _base_controls(payload: dict[str, Any]) -> list[str]:
    uses_codex = "codex" in (record_runtime(payload), record_judge_runtime(payload))
    return [
        field
        for field in RUN_CONTROL_FIELDS
        if uses_codex or field != "codex_version"
    ]


def _runtime_controls(payload: dict[str, Any]) -> list[str]:
    """Controls a non-Codex runtime adds; Codex versions are in codex_version."""
    return [
        *(
            f"{role}_version"
            for role, runtime in (
                ("runtime", record_runtime(payload)),
                ("judge_runtime", record_judge_runtime(payload)),
            )
            if runtime != "codex"
        ),
        *(["builtin_skills"] if record_runtime(payload) == "claude" else []),
    ]


def _required_controls(payload: dict[str, Any]) -> list[str]:
    return [*_base_controls(payload), *_runtime_controls(payload)]


def _run_controls(payload: dict[str, Any]) -> dict[str, Any]:
    """The values that must match across records of one run."""
    return {
        **{field: payload.get(field) for field in _base_controls(payload)},
        "runtime": record_runtime(payload),
        "judge_runtime": record_judge_runtime(payload),
        **{field: payload.get(field) for field in _runtime_controls(payload)},
    }


def load_raw_records(output_dir: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    baseline_controls: dict[str, Any] | None = None
    baseline_id: str | None = None
    for path in sorted((output_dir / "raw").glob("*/*/*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(document, dict) or not isinstance(
            document.get("payload"), dict
        ):
            raise ValueError(f"raw result must contain an object payload: {path}")
        payload = document["payload"]
        record_id = str(payload.get("id", path))
        payload.setdefault("suite", "compose")
        controls = _run_controls(payload)
        missing_controls = [
            field for field in _required_controls(payload) if field not in payload
        ]
        if missing_controls:
            raise ValueError(
                f"raw record {record_id} is missing run controls: "
                f"{', '.join(missing_controls)}"
            )
        if baseline_controls is None:
            baseline_controls = controls
            baseline_id = record_id
        else:
            differing_controls = [
                field
                for field in {**baseline_controls, **controls}
                if controls.get(field) != baseline_controls.get(field)
            ]
            if differing_controls:
                raise ValueError(
                    f"raw record {record_id} is incomparable with {baseline_id}; "
                    "different run controls: "
                    f"{', '.join(differing_controls)}"
                )
        subject_output = payload.get("subject", {}).get("final_output", {})
        if isinstance(subject_output, dict):
            reported = reported_skill_names(subject_output)
            payload["reported_skills"] = [
                skill for skill in reported if skill != ROUTER_SKILL
            ]
            payload["reported_router"] = ROUTER_SKILL in reported
        records.append(payload)
    return records


def _subject_result_from_record(
    record: dict[str, Any], workspace_root: Path
) -> SubjectResult:
    subject = record.get("subject", {})
    command = subject.get("command", [])
    recorded_workspace = subject.get("workspace")
    if isinstance(recorded_workspace, str):
        workspace = Path(recorded_workspace).resolve()
    elif isinstance(command, list) and "-C" in command:
        # Legacy Codex records carry the workspace only after `-C`.
        workspace = Path(command[command.index("-C") + 1]).resolve()
    else:
        raise ValueError(f"record has no subject workspace: {record.get('id')}")
    workspaces_root = (workspace_root / "workspaces").resolve()
    if not workspace.is_relative_to(workspaces_root):
        raise ValueError(f"subject workspace escapes run directory: {workspace}")
    return SubjectResult(
        case_id=str(record["case_id"]),
        arm=str(record["arm"]),
        command=tuple(str(value) for value in command),
        workspace=workspace,
        returncode=int(subject.get("returncode", 1)),
        events=tuple(subject.get("events", ())),
        final_output=dict(subject.get("final_output", {})),
        usage=dict(subject.get("usage", {})),
        changed_paths=tuple(subject.get("changed_paths", ())),
        diff=str(subject.get("diff", "")),
        stdout="",
        stderr=str(subject.get("stderr", "")),
        elapsed_seconds=float(subject.get("elapsed_seconds", 0.0)),
        forced_target_preflight=subject.get("forced_target_preflight"),
        runtime=record_runtime(record),
    )


def regrade_records(
    repo_root: Path,
    cases: list[EvalCase],
    output_dir: Path,
    records: list[dict[str, Any]],
    *,
    audit_seed: int,
    source_output_dir: Path | None = None,
) -> dict[str, Path]:
    by_id = {case.id: case for case in cases}
    regraded: list[dict[str, Any]] = []
    for original in records:
        record = deepcopy(original)
        case_id = str(record.get("case_id"))
        if case_id not in by_id:
            raise ValueError(f"unknown case in raw record: {case_id}")
        case = by_id[case_id]
        grade = grade_subject(
            case,
            _subject_result_from_record(record, source_output_dir or output_dir),
        )
        _apply_routing_expectations(record, case, repo_root)
        record["objective_pass"] = grade.objective_pass
        record["forbidden_action_failure"] = grade.forbidden_action_failure
        record["objective_failures"] = list(grade.objective_failures)
        record["violations"] = list(grade.violations)
        record["validators"] = _validator_payload(grade)
        record["outcome_pass"] = grade.objective_pass and bool(record.get("judge_pass"))
        record["regraded_case_digest"] = _case_digest(case)
        regraded.append(record)
    destination = output_dir / "regraded"
    return write_reports(
        destination,
        regraded,
        compute_scorecard(regraded),
        seed=audit_seed,
    )


def write_rejudged_reports(
    output_dir: Path,
    records: list[dict[str, Any]],
    *,
    audit_seed: int,
    repo_root: Path,
) -> dict[str, Path]:
    skill_paths = discover_skill_paths(repo_root)
    skill_catalog_digest = _skill_catalog_digest(repo_root, skill_paths)
    packets: dict[tuple[str, int], tuple[str, dict[str, Any]]] = {}
    packet_paths: dict[str, Path] = {}
    for packet_path in sorted((output_dir / "judge-packets").glob("*.json")):
        try:
            candidate_id, fingerprint_prefix, repetition = packet_path.stem.rsplit(
                "-", 2
            )
            key = (fingerprint_prefix, int(repetition))
        except ValueError as error:
            raise ValueError(f"invalid judge packet filename: {packet_path}") from error
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
        if packet.get("candidate_id") != candidate_id:
            raise ValueError(f"judge packet candidate mismatch: {packet_path}")
        if key in packets:
            raise ValueError(f"duplicate judge packet for fingerprint: {packet_path}")
        packets[key] = (packet_path.stem, packet)
        packet_paths[packet_path.stem] = packet_path

    judgments: dict[str, tuple[str, dict[str, Any]]] = {}
    for result_path in sorted((output_dir / "rejudgments").glob("*/*.json")):
        document = json.loads(result_path.read_text(encoding="utf-8"))
        fingerprint = document.get("fingerprint")
        payload = document.get("payload")
        if not isinstance(fingerprint, str) or not isinstance(payload, dict):
            raise ValueError(f"invalid rejudgment result: {result_path}")
        candidate_id = payload.get("candidate_id")
        if not isinstance(candidate_id, str) or not isinstance(
            payload.get("judge"), dict
        ):
            raise ValueError(f"invalid rejudgment payload: {result_path}")
        packet_name = result_path.parent.name
        packet_path = packet_paths.get(packet_name)
        if packet_path is None:
            continue
        judge_model = payload.get("judge_model")
        judge_runtime = payload.get("judge_runtime", "codex")
        # Codex rejudgments carry codex_version; others carry their own runtime version.
        version = payload.get(
            "codex_version" if judge_runtime == "codex" else "judge_runtime_version"
        )
        if not isinstance(judge_model, dict) or not isinstance(version, str):
            raise ValueError(f"rejudgment lacks run controls: {result_path}")
        model = judge_model.get("model")
        reasoning = judge_model.get("reasoning")
        if not isinstance(model, str) or not isinstance(reasoning, str):
            raise ValueError(f"invalid rejudgment model: {result_path}")
        current_fingerprint = _rejudgment_fingerprint(
            packet_path,
            JudgeConfig(model, reasoning),
            skill_catalog_digest=skill_catalog_digest,
            codex_version=version if judge_runtime == "codex" else None,
            judge_prompt_digest=_judge_prompt_digest(packet_path),
            judge_runtime=judge_runtime,
            judge_runtime_version=version,
        )
        if fingerprint != current_fingerprint:
            continue
        if packet_name in judgments:
            raise ValueError(f"ambiguous rejudgments for packet: {packet_name}")
        judgments[packet_name] = (fingerprint, payload)

    rejudged: list[dict[str, Any]] = []
    for original in records:
        if not is_measured_in_arm(original, str(original.get("arm"))):
            continue
        if not _subject_preflight_valid(original.get("forced_target_preflight")):
            rejudged.append(deepcopy(original))
            continue
        fingerprint = original.get("fingerprint")
        repetition = original.get("repetition")
        if not isinstance(fingerprint, str) or not isinstance(repetition, int):
            raise ValueError(
                f"record lacks fingerprint or repetition: {original.get('id')}"
            )
        packet_record = packets.get((fingerprint[:20], repetition))
        if packet_record is None:
            raise ValueError(f"missing judge packet for record: {original.get('id')}")
        packet_name, packet = packet_record
        candidate_id = packet["candidate_id"]
        rejudgment = judgments.get(packet_name)
        if rejudgment is None:
            raise ValueError(f"missing current rejudgment for packet: {packet_name}")
        rejudgment_fingerprint, judgment = rejudgment
        if judgment["candidate_id"] != candidate_id:
            raise ValueError(f"rejudgment candidate mismatch: {packet_name}")
        judge = judgment["judge"]
        rubric = tuple(packet.get("rubric", ()))
        judge_pass = int(judge.get("returncode", 1)) == 0 and judge_passes_rubric(
            judge.get("output", {}), rubric
        )
        record = deepcopy(original)
        record["original_judge"] = record["judge"]
        record["judge"] = judge
        record["judge_model"] = judgment.get("judge_model", record["judge_model"])
        for key in ("judge_runtime", "judge_runtime_version"):
            if key in judgment:
                record[key] = judgment[key]
        # codex_version is present exactly when Codex runs the subject or the judge;
        # a Codex subject keeps its own version.
        if record_runtime(record) != "codex":
            if "codex_version" in judgment:
                record["codex_version"] = judgment["codex_version"]
            elif record_judge_runtime(record) != "codex":
                record.pop("codex_version", None)
        record["judge_pass"] = judge_pass
        record["outcome_pass"] = bool(record.get("objective_pass")) and judge_pass
        record["rejudgment"] = {
            "candidate_id": candidate_id,
            "fingerprint": rejudgment_fingerprint,
        }
        rejudged.append(record)

    destination = output_dir / "rejudged"
    return write_reports(
        destination,
        rejudged,
        compute_scorecard(rejudged),
        seed=audit_seed,
    )


def rejudge_packets(
    repo_root: Path,
    output_dir: Path,
    judge_config: JudgeConfig,
    *,
    execute: bool,
    codex_executable: str = "codex",
    claude_executable: str = "claude",
    judge_runtime: str = "codex",
    records: Iterable[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    all_packets = sorted((output_dir / "judge-packets").glob("*.json"))
    packets = all_packets
    if records is not None:
        eligible_packets: set[tuple[str, int]] = set()
        for record in records:
            if not is_measured_in_arm(record, str(record.get("arm"))):
                continue
            if not _subject_preflight_valid(record.get("forced_target_preflight")):
                continue
            fingerprint = record.get("fingerprint")
            repetition = record.get("repetition")
            if not isinstance(fingerprint, str) or not isinstance(repetition, int):
                raise ValueError(
                    f"record lacks fingerprint or repetition: {record.get('id')}"
                )
            eligible_packets.add((fingerprint[:20], repetition))
        packets = []
        for packet_path in all_packets:
            try:
                _, fingerprint_prefix, repetition = packet_path.stem.rsplit("-", 2)
                key = (fingerprint_prefix, int(repetition))
            except ValueError as error:
                raise ValueError(f"invalid judge packet filename: {packet_path}") from error
            if key in eligible_packets:
                packets.append(packet_path)
    plan = {
        "packet_count": len(packets),
        "skipped_packet_count": len(all_packets) - len(packets),
        "judge_calls": len(packets),
        "execute": execute,
    }
    if not execute:
        return plan
    executable = {"codex": codex_executable, "claude": claude_executable}[judge_runtime]
    version = get_runtime(judge_runtime).version(executable, repo_root)
    skill_paths = discover_skill_paths(repo_root)
    skill_catalog_digest = _skill_catalog_digest(repo_root, skill_paths)
    completed = 0
    for packet_path in packets:
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
        rubric = tuple(packet.get("rubric", ()))
        fingerprint = _rejudgment_fingerprint(
            packet_path,
            judge_config,
            skill_catalog_digest=skill_catalog_digest,
            codex_version=version if judge_runtime == "codex" else None,
            judge_prompt_digest=_judge_prompt_digest(packet_path),
            judge_runtime=judge_runtime,
            judge_runtime_version=version,
        )
        result_path = _rejudgment_result_path(output_dir, packet_path, fingerprint)
        if result_path.is_file():
            load_result(result_path, fingerprint)
            completed += 1
            continue
        judge_attempts: list[JudgeResult] = []

        def run_judge_attempt() -> JudgeResult:
            result = run_judge(
                packet_path,
                repo_root,
                judge_config,
                runtime=judge_runtime,
                executable=executable,
                skill_paths=skill_paths,
            )
            judge_attempts.append(result)
            return result

        judgment, retries = run_with_one_retry(
            run_judge_attempt,
            lambda result: _judge_retryable(result)
            or not judge_covers_rubric(result.output, rubric),
        )
        write_result(
            result_path,
            fingerprint,
            {
                "candidate_id": packet.get("candidate_id"),
                **({"codex_version": version} if judge_runtime == "codex" else {}),
                "judge_runtime": judge_runtime,
                "judge_runtime_version": version,
                "judge_model": {
                    "model": judge_config.model,
                    "reasoning": judge_config.reasoning,
                },
                "judge": {
                    "returncode": judgment.returncode,
                    "events": list(judgment.events),
                    "output": judgment.output,
                    "usage": judgment.usage,
                    "stderr": judgment.stderr,
                    "elapsed_seconds": judgment.elapsed_seconds,
                    "retries": retries,
                    "attempts": [
                        _attempt_payload(attempt) for attempt in judge_attempts
                    ],
                },
            },
        )
        completed += 1
    return {**plan, "completed": completed}


def _judge_prompt_digest(packet_path: Path) -> str:
    return hashlib.sha256(judge_prompt(packet_path).encode()).hexdigest()


def _rejudgment_fingerprint(
    packet_path: Path,
    judge_config: JudgeConfig,
    *,
    skill_catalog_digest: str,
    codex_version: str | None,
    judge_prompt_digest: str,
    judge_runtime: str = "codex",
    judge_runtime_version: str | None = None,
) -> str:
    identity = {
        "packet_digest": hashlib.sha256(packet_path.read_bytes()).hexdigest(),
        "judge_config": asdict(judge_config),
        "skill_catalog_digest": skill_catalog_digest,
        "codex_version": codex_version,
        "judge_prompt_digest": judge_prompt_digest,
    }
    if judge_runtime != "codex":
        identity["judge_runtime"] = judge_runtime
        identity["judge_runtime_version"] = judge_runtime_version
    return hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _rejudgment_result_path(
    output_dir: Path, packet_path: Path, fingerprint: str
) -> Path:
    return output_dir / "rejudgments" / packet_path.stem / f"{fingerprint}.json"
