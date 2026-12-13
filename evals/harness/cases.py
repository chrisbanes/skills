from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Literal, cast

from evals.harness.contracts import (
    CaseValidationError,
    read_json,
    skill_invocation,
    validate_schema,
)
from evals.harness.suites import (
    PUBLIC_SKILLS,
    ROUTER_SKILL,
    SUITES,
    SuitePolicy,
    suite_for_skills,
)


TaskMode = Literal["review", "edit"]
CaseKind = Literal["direct", "novel", "negative", "routing"]
TASK_MODES = {"review", "edit"}
CASE_KINDS = {"direct", "novel", "negative", "routing"}
MAX_SKILL_ENTRYPOINT_BYTES = 8_000
_ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_VALIDATORS_REQUIRING_EXPECTATIONS = {
    "@validators/compose_case.py",
    "@validators/pr_review_decisions.py",
    "@validators/text_case.py",
}


@dataclass(frozen=True)
class Validator:
    argv: tuple[str, ...]
    timeout_seconds: int


@dataclass(frozen=True)
class EvalCase:
    id: str
    title: str
    family: str
    target_skills: tuple[str, ...]
    expected_skills: tuple[str, ...]
    task_mode: TaskMode
    kind: CaseKind
    fixture: str
    allowed_write_paths: tuple[str, ...]
    validators: tuple[Validator, ...]
    rubric: tuple[dict[str, str], ...]
    provenance: dict[str, str]
    prompt: str
    directory: Path
    constant_skills: tuple[str, ...] = ()
    required_command_patterns: tuple[str, ...] = ()
    forbidden_command_patterns: tuple[str, ...] = ()
    allowed_skills: tuple[str, ...] | None = None
    calibration: bool = False
    automatic_no_skill_control: bool = False
    forbid_all_commands: bool = False
    allow_skill_reference_reads: bool = False
    staged_skill_files: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.task_mode not in TASK_MODES:
            raise CaseValidationError(f"unknown task_mode: {self.task_mode}")
        if self.kind not in CASE_KINDS:
            raise CaseValidationError(f"unknown kind: {self.kind}")
        if self.allowed_skills is not None and not set(self.expected_skills).issubset(self.allowed_skills):
            raise CaseValidationError("allowed_skills must include expected_skills")
        if self.kind == "routing" and not self.expected_skills:
            raise CaseValidationError("routing cases require at least one expected skill")
        if self.allow_skill_reference_reads and not self.forbid_all_commands:
            raise CaseValidationError("allow_skill_reference_reads requires forbid_all_commands")
        if self.task_mode == "review" and self.allowed_write_paths:
            raise CaseValidationError("review cases cannot declare writable paths")


@dataclass(frozen=True)
class CorpusReport:
    cases: tuple[EvalCase, ...]
    missing_coverage: tuple[str, ...]

    @property
    def case_count(self) -> int:
        return len(self.cases)


def validate_skill_entrypoint_sizes(repo_root: Path) -> None:
    """Reject public skill prompts that Codex would truncate."""
    repo_root = repo_root.resolve()
    offenders = [
        (path.relative_to(repo_root), len(path.read_bytes()))
        for path in sorted((repo_root / "skills").glob("*/SKILL.md"))
        if len(path.read_bytes()) > MAX_SKILL_ENTRYPOINT_BYTES
    ]
    if offenders:
        details = "\n".join(
            f"- {path}: {size} bytes (maximum {MAX_SKILL_ENTRYPOINT_BYTES})"
            for path, size in offenders
        )
        raise CaseValidationError(
            f"skill entrypoints exceed {MAX_SKILL_ENTRYPOINT_BYTES} UTF-8 bytes:\n{details}"
        )


def _require_string(data: dict[str, Any], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise CaseValidationError(f"{field} must be a non-empty string")
    return value


def _require_string_list(data: dict[str, Any], field: str) -> tuple[str, ...]:
    value = data.get(field)
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise CaseValidationError(f"{field} must be a string array")
    if len(value) != len(set(value)):
        raise CaseValidationError(f"{field} contains duplicates")
    return tuple(value)


def _safe_relative(value: str) -> bool:
    path = PurePosixPath(value)
    return bool(value) and not path.is_absolute() and ".." not in path.parts


def _validate_provenance(value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or value.get("kind") not in {"synthetic", "historical"}:
        raise CaseValidationError("provenance.kind must be synthetic or historical")
    if value["kind"] == "historical":
        for field in ("source_url", "revision", "license", "normalization_note"):
            if not isinstance(value.get(field), str) or not value[field].strip():
                raise CaseValidationError(f"historical provenance requires {field}")
        if not value["source_url"].startswith("https://"):
            raise CaseValidationError("historical provenance source_url must use https")
        if not re.fullmatch(r"[0-9a-f]{40}", value["revision"]):
            raise CaseValidationError(
                "historical provenance revision must be a full lowercase Git SHA"
            )
    return {str(key): str(item) for key, item in value.items()}


def load_case(manifest_path: Path, repo_root: Path) -> EvalCase:
    manifest_path = manifest_path.resolve()
    repo_root = repo_root.resolve()
    data = read_json(manifest_path)
    if not isinstance(data, dict):
        raise CaseValidationError("case manifest must be a JSON object")

    case_id = _require_string(data, "id")
    if not _ID_PATTERN.fullmatch(case_id):
        raise CaseValidationError("id must be lowercase kebab-case")
    if manifest_path.parent.name != case_id:
        raise CaseValidationError("case id must match its directory name")

    target_skills = _require_string_list(data, "target_skills")
    expected_skills = _require_string_list(data, "expected_skills")
    allowed_skills = (
        _require_string_list(data, "allowed_skills")
        if "allowed_skills" in data
        else expected_skills
    )
    known_skills = set(PUBLIC_SKILLS) - {ROUTER_SKILL}
    for field, values in (
        ("target_skills", target_skills),
        ("expected_skills", expected_skills),
        ("allowed_skills", allowed_skills),
    ):
        unknown = set(values) - known_skills
        if unknown:
            raise CaseValidationError(f"{field} contains unknown skills: {sorted(unknown)}")
    for skill in set(target_skills) | set(expected_skills) | set(allowed_skills):
        if not (repo_root / "skills" / skill / "SKILL.md").is_file():
            raise CaseValidationError(f"missing skill path: skills/{skill}/SKILL.md")

    task_mode = cast(TaskMode, _require_string(data, "task_mode"))
    kind = cast(CaseKind, _require_string(data, "kind"))

    automatic_no_skill_control = data.get("automatic_no_skill_control", False)
    if not isinstance(automatic_no_skill_control, bool):
        raise CaseValidationError("automatic_no_skill_control must be a boolean")

    forbid_all_commands = data.get("forbid_all_commands", False)
    if not isinstance(forbid_all_commands, bool):
        raise CaseValidationError("forbid_all_commands must be a boolean")

    allow_skill_reference_reads = data.get("allow_skill_reference_reads", False)
    if not isinstance(allow_skill_reference_reads, bool):
        raise CaseValidationError("allow_skill_reference_reads must be a boolean")

    fixture = _require_string(data, "fixture")
    if not _safe_relative(fixture):
        raise CaseValidationError("fixture must be a safe relative path")
    fixture_root = repo_root / "evals" / "fixtures" / fixture
    if not fixture_root.is_dir():
        raise CaseValidationError(f"missing fixture: evals/fixtures/{fixture}")

    constant_skills = (
        _require_string_list(data, "constant_skills")
        if "constant_skills" in data
        else ()
    )
    if any(not _ID_PATTERN.fullmatch(skill) for skill in constant_skills):
        raise CaseValidationError("constant_skills must use lowercase kebab-case")
    public_constants = set(constant_skills) & set(PUBLIC_SKILLS)
    if public_constants:
        raise CaseValidationError(
            "constant_skills cannot be measured public skills: "
            f"{sorted(public_constants)}"
        )
    fixture_constants = tuple(
        sorted(
            path.parent.name
            for path in (fixture_root / ".agents" / "skills").glob("*/SKILL.md")
        )
    )
    if fixture_constants != tuple(sorted(constant_skills)):
        raise CaseValidationError(
            "constant_skills must exactly declare fixture .agents/skills dependencies"
        )

    # Extra case resources, such as a sibling skill's helper script.
    staged_skill_files = (
        _require_string_list(data, "staged_skill_files") if "staged_skill_files" in data else ()
    )
    for staged in staged_skill_files:
        if (
            not _safe_relative(staged)
            or staged.count("/") < 2
            or staged.endswith("SKILL.md")
            or not (repo_root / "skills" / staged).is_file()
        ):
            raise CaseValidationError(f"invalid staged_skill_files entry: {staged}")

    allowed_write_paths = _require_string_list(data, "allowed_write_paths")
    for path in allowed_write_paths:
        if not _safe_relative(path):
            raise CaseValidationError(f"unsafe allowed_write_path: {path}")

    raw_validators = data.get("validators")
    if not isinstance(raw_validators, list) or not raw_validators:
        raise CaseValidationError("validators must be a non-empty array")
    validators: list[Validator] = []
    validators_root = repo_root / "evals" / "validators"
    for raw in raw_validators:
        if not isinstance(raw, dict):
            raise CaseValidationError("validator must be an object")
        argv = raw.get("argv")
        timeout = raw.get("timeout_seconds")
        if (
            not isinstance(argv, list)
            or not argv
            or any(not isinstance(arg, str) or not arg for arg in argv)
            or any(not _safe_relative(arg) for arg in argv if "/" in arg)
        ):
            raise CaseValidationError("validator argv must contain safe argument strings")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
            raise CaseValidationError("validator timeout_seconds must be a positive integer")
        for arg in argv:
            if arg.startswith("@validators/"):
                target = (validators_root / arg.removeprefix("@validators/")).resolve()
                if not target.is_relative_to(validators_root) or not target.is_file():
                    raise CaseValidationError(f"{manifest_path}: missing validator file: {arg}")
        validators.append(Validator(tuple(argv), timeout))

    raw_rubric = data.get("rubric")
    if not isinstance(raw_rubric, list) or not raw_rubric:
        raise CaseValidationError("rubric must be a non-empty array")
    rubric: list[dict[str, str]] = []
    rubric_ids: set[str] = set()
    for item in raw_rubric:
        if not isinstance(item, dict):
            raise CaseValidationError("rubric items must be objects")
        rubric_id = item.get("id")
        text = item.get("text")
        if not isinstance(rubric_id, str) or not _ID_PATTERN.fullmatch(rubric_id):
            raise CaseValidationError("rubric id must be lowercase kebab-case")
        if rubric_id in rubric_ids or not isinstance(text, str) or not text.strip():
            raise CaseValidationError("rubric items require unique ids and non-empty text")
        rubric_ids.add(rubric_id)
        rubric.append({"id": rubric_id, "text": text})

    prompt_path = manifest_path.parent / "prompt.md"
    if not prompt_path.is_file():
        raise CaseValidationError("case requires prompt.md")
    prompt = prompt_path.read_text(encoding="utf-8")
    if not prompt.strip():
        raise CaseValidationError("prompt.md cannot be empty")

    calibration = data.get("calibration", False)
    if not isinstance(calibration, bool):
        raise CaseValidationError("calibration must be a boolean")

    command_patterns: dict[str, tuple[str, ...]] = {}
    for field in ("required_command_patterns", "forbidden_command_patterns"):
        patterns = _require_string_list(data, field) if field in data else ()
        for pattern in patterns:
            try:
                re.compile(pattern)
            except re.error as error:
                raise CaseValidationError(f"invalid {field} regex: {pattern}") from error
        command_patterns[field] = patterns

    case = EvalCase(
        id=case_id,
        title=_require_string(data, "title"),
        family=_require_string(data, "family"),
        target_skills=target_skills,
        expected_skills=expected_skills,
        task_mode=task_mode,
        kind=kind,
        fixture=fixture,
        allowed_write_paths=allowed_write_paths,
        validators=tuple(validators),
        rubric=tuple(rubric),
        provenance=_validate_provenance(data.get("provenance")),
        calibration=calibration,
        staged_skill_files=staged_skill_files,
        prompt=prompt,
        directory=manifest_path.parent,
        constant_skills=constant_skills,
        required_command_patterns=command_patterns["required_command_patterns"],
        forbidden_command_patterns=command_patterns["forbidden_command_patterns"],
        allowed_skills=allowed_skills,
        automatic_no_skill_control=automatic_no_skill_control,
        forbid_all_commands=forbid_all_commands,
        allow_skill_reference_reads=allow_skill_reference_reads,
    )
    validate_schema(data, manifest_path, "evals/schemas/case.schema.json")
    return case


def _coverage_gaps(policy: SuitePolicy, cases: list[EvalCase]) -> list[str]:
    gaps: list[str] = []
    benchmark_cases = [case for case in cases if not case.calibration]
    by_id = {case.id: case for case in benchmark_cases}
    expected_conditions = (
        ("direct", "edit"),
        ("novel", "review"),
        ("negative", "edit"),
    )
    for topic, skill in policy.topic_triads:
        topic_cases: list[EvalCase] = []
        for kind, task_mode in expected_conditions:
            case_id = f"{topic}-{kind}"
            case = by_id.get(case_id)
            if case is None:
                gaps.append(f"{topic}: missing {task_mode} {kind} case")
                continue
            topic_cases.append(case)
            if case.kind != kind or case.task_mode != task_mode:
                gaps.append(f"{case_id}: expected {task_mode} {kind}")
            if case.target_skills != (skill,) or skill not in case.expected_skills:
                gaps.append(f"{case_id}: expected primary routing to {skill}")
        historical = [case for case in topic_cases if case.provenance["kind"] == "historical"]
        if len(historical) != 1:
            gaps.append(f"{topic}: expected 1 historical case, found {len(historical)}")
    if policy.require_skill_triads:
        for skill in policy.skills:
            skill_cases = [case for case in benchmark_cases if skill in case.target_skills]
            for kind in ("direct", "novel", "negative"):
                if not any(case.kind == kind for case in skill_cases):
                    gaps.append(f"{skill}: missing {kind} case")
    historical_count = sum(
        case.provenance["kind"] == "historical" for case in benchmark_cases
    )
    if historical_count < policy.historical_minimum:
        gaps.append(
            f"provenance: expected at least {policy.historical_minimum} historical cases, "
            f"found {historical_count}"
        )
    routing_count = sum(case.kind == "routing" for case in benchmark_cases)
    if routing_count != policy.routing_cases:
        gaps.append(
            f"{policy.id} router: expected {policy.routing_cases} cases, found {routing_count}"
        )
    if len(benchmark_cases) != policy.benchmark_cases:
        gaps.append(
            f"{policy.id} corpus: expected {policy.benchmark_cases} benchmark cases, "
            f"found {len(benchmark_cases)}"
        )
    calibration_count = sum(case.calibration for case in cases)
    if calibration_count != policy.calibration_cases:
        gaps.append(
            f"{policy.id} calibration: expected {policy.calibration_cases} cases, "
            f"found {calibration_count}"
        )
    return gaps


def validate_corpus(
    repo_root: Path,
    *,
    allow_incomplete: bool = False,
    family: str | None = None,
    suite: str | None = None,
) -> CorpusReport:
    repo_root = repo_root.resolve()
    validate_skill_entrypoint_sizes(repo_root)
    if not (repo_root / "skills" / ROUTER_SKILL / "SKILL.md").is_file():
        raise CaseValidationError(f"missing router path: skills/{ROUTER_SKILL}/SKILL.md")
    skill_invocation(repo_root)
    cases_root = repo_root / "evals" / "cases"
    for source in sorted(cases_root.glob("*/expectations.json")):
        expectations = read_json(source)
        validate_schema(expectations, source, "evals/schemas/expectations.schema.json")
        if isinstance(expectations, dict) and "effective_contract" in expectations:
            case_root = source.parent.resolve()
            trusted = (case_root / expectations["effective_contract"]["trusted"]).resolve()
            if not trusted.is_relative_to(case_root) or not trusted.is_file():
                raise CaseValidationError(f"{source}: missing trusted expectation file: {trusted}")
        prompt_path = source.parent / "prompt.md"
        if isinstance(expectations, dict) and "decisions" in expectations and prompt_path.is_file():
            prompt = prompt_path.read_text(encoding="utf-8")
            fields = {name for decision in expectations["decisions"].values() for name in decision}
            missing = sorted(
                name for name in fields
                if not re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", prompt)
            )
            if missing:
                raise CaseValidationError(f"{source}: prompt.md does not name decision fields: {', '.join(missing)}")
    manifest_paths = sorted(cases_root.glob("*/case.json"))
    cases = [load_case(path, repo_root) for path in manifest_paths]
    ids = [case.id for case in cases]
    if len(ids) != len(set(ids)):
        raise CaseValidationError("case ids must be unique")
    by_suite: dict[str, list[EvalCase]] = {suite_id: [] for suite_id in SUITES}
    for case in cases:
        expectations_path = case.directory / "expectations.json"
        if not expectations_path.is_file():
            arguments = (arg for validator in case.validators for arg in validator.argv)
            for arg in arguments:
                if (
                    arg.startswith("@validators/")
                    and PurePosixPath(arg).as_posix() in _VALIDATORS_REQUIRING_EXPECTATIONS
                ):
                    raise CaseValidationError(f"missing {expectations_path}: required by {arg}")
        try:
            policy = suite_for_skills(case.target_skills)
        except ValueError as error:
            raise CaseValidationError(str(error)) from error
        by_suite[policy.id].append(case)
    gaps = [
        gap
        for suite_id, policy in SUITES.items()
        for gap in _coverage_gaps(policy, by_suite[suite_id])
    ]
    if suite is not None and suite not in SUITES:
        raise CaseValidationError(f"unknown evaluation suite: {suite}")
    selected = cases if suite is None else by_suite[suite]
    if family is not None:
        selected = [case for case in selected if case.family == family]
    if family is not None and not selected:
        raise CaseValidationError(f"unknown or empty skill family: {family}")
    if gaps and not allow_incomplete:
        raise CaseValidationError("corpus coverage is incomplete:\n- " + "\n- ".join(gaps))
    return CorpusReport(tuple(selected), tuple(gaps))
