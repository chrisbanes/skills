from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

import yaml
from jsonschema import Draft7Validator, FormatChecker


_ROOT = Path(__file__).resolve().parents[2]
_FORMATS = FormatChecker()
_FRONTMATTER = re.compile(r"\A---\n(.*?)\n---(?:\n|\Z)", re.DOTALL)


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


def skill_invocation(repo_root: Path) -> dict[str, tuple[bool, bool]]:
    """Validate installed skill metadata and return Claude Code and Codex modes."""
    modes = {}
    for directory in sorted(path for path in (repo_root / "skills").iterdir() if path.is_dir()):
        entrypoint = directory / "SKILL.md"
        policy = directory / "agents" / "openai.yaml"
        try:
            match = _FRONTMATTER.match(entrypoint.read_text(encoding="utf-8"))
            if match is None:
                raise CaseValidationError(f"{entrypoint}: missing YAML frontmatter")
            metadata = yaml.safe_load(match[1])
        except (OSError, UnicodeError, yaml.YAMLError) as error:
            raise CaseValidationError(f"cannot read {entrypoint}: {error}") from error
        validate_schema(metadata, entrypoint, "skills.schema.json")
        if metadata["name"] != directory.name:
            raise CaseValidationError(f"{entrypoint}: name must match skill directory {directory.name!r}")
        config = {}
        if policy.exists():
            try:
                config = yaml.safe_load(policy.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, yaml.YAMLError) as error:
                raise CaseValidationError(f"cannot read {policy}: {error}") from error
            validate_schema(config, policy, "evals/schemas/openai-agent.schema.json")
        modes[directory.name] = (
            not metadata.get("disable-model-invocation", False),
            config.get("policy", {}).get("allow_implicit_invocation", True),
        )
    return modes
