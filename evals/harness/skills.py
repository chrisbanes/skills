from __future__ import annotations

import hashlib
from pathlib import Path

from evals.harness.cases import EvalCase
from evals.harness.contracts import skill_invocation_mode
from evals.harness.suites import PUBLIC_SKILLS


ARMS = ("none", "forced", "automatic")


def canonical_skill_name(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    name = value.removeprefix("chrisbanes-skills:")
    return name if name in PUBLIC_SKILLS else None


def automatically_invokable_public_skills(repo_root: Path) -> tuple[str, ...]:
    """Return public skills whose frontmatter and metadata permit invocation."""
    return tuple(
        skill
        for skill in PUBLIC_SKILLS
        if all(skill_invocation_mode(repo_root / "skills" / skill, validate=False))
    )


def enabled_skills(
    case: EvalCase, arm: str, repo_root: Path
) -> tuple[str, ...]:
    if arm == "none":
        return ()
    if arm == "forced":
        return case.target_skills
    if arm == "automatic":
        return automatically_invokable_public_skills(repo_root)
    raise ValueError(f"unknown arm: {arm}")


def file_sha256(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
