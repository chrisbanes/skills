from __future__ import annotations

import json
from functools import cache
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

import yaml
from jsonschema import Draft7Validator, FormatChecker

from evals.validators._common import MissingFrontmatter, load_frontmatter


_ROOT = Path(__file__).resolve().parents[2]
_FORMATS = FormatChecker()


class CaseValidationError(ValueError):
    """Raised when a case or corpus cannot produce a trustworthy evaluation."""


@_FORMATS.checks("relative-path")
def _relative_path(value: object) -> bool:
    if not isinstance(value, str):
        return True
    path = PurePosixPath(value)
    return (
        bool(path.parts)
        and not path.is_absolute()
        and ".." not in path.parts
        and not PureWindowsPath(value).drive
        and "\\" not in value
        and "\0" not in value
    )


@_FORMATS.checks("relative-glob")
def _relative_glob(value: object) -> bool:
    return not isinstance(value, str) or (
        _relative_path(value)
        and all("**" not in part or part == "**" for part in PurePosixPath(value).parts)
    )


@cache
def _validator(schema_path: str) -> Draft7Validator:
    schema = json.loads((_ROOT / schema_path).read_text(encoding="utf-8"))
    Draft7Validator.check_schema(schema)
    return Draft7Validator(schema, format_checker=_FORMATS)


def validate_schema(value: Any, source: Path, schema_path: str) -> None:
    error = next(_validator(schema_path).iter_errors(value), None)
    if error is not None:
        raise CaseValidationError(f"{source} {error.json_path}: {error.message}")


def read_json(source: Path) -> object:
    try:
        return json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CaseValidationError(f"cannot read {source}: {error}") from error


def skill_invocation_mode(skill_dir: Path, *, validate: bool = True) -> tuple[bool, bool]:
    """Return (claude_implicit, codex_implicit) from SKILL.md and optional openai.yaml."""
    entrypoint = skill_dir / "SKILL.md"
    policy = skill_dir / "agents" / "openai.yaml"
    try:
        metadata = load_frontmatter(entrypoint.read_text(encoding="utf-8"))
    except MissingFrontmatter as error:
        raise CaseValidationError(f"{entrypoint}: {error}") from error
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise CaseValidationError(f"cannot read {entrypoint}: {error}") from error
    if validate:
        validate_schema(metadata, entrypoint, "skills.schema.json")
        if metadata["name"] != skill_dir.name:
            raise CaseValidationError(f"{entrypoint}: name must match skill directory {skill_dir.name!r}")
    config: dict[str, Any] = {}
    if policy.exists():
        try:
            loaded = yaml.safe_load(policy.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, yaml.YAMLError) as error:
            raise CaseValidationError(f"cannot read {policy}: {error}") from error
        if validate:
            validate_schema(loaded, policy, "evals/schemas/openai-agent.schema.json")
        if isinstance(loaded, dict):
            config = loaded
    policy_block = config.get("policy")
    codex_implicit = (
        policy_block.get("allow_implicit_invocation", True)
        if isinstance(policy_block, dict)
        else True
    )
    return (
        not metadata.get("disable-model-invocation", False),
        bool(codex_implicit),
    )


def skill_invocation(repo_root: Path) -> dict[str, tuple[bool, bool]]:
    """Validate installed skill metadata and return Claude Code and Codex modes."""
    return {
        directory.name: skill_invocation_mode(directory, validate=True)
        for directory in sorted(path for path in (repo_root / "skills").iterdir() if path.is_dir())
    }
