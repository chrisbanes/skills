from __future__ import annotations

import hashlib
from pathlib import Path

from evals.harness.cases import EvalCase
from evals.harness.suites import PUBLIC_SKILLS
from evals.validators._common import load_frontmatter


ARMS = ("none", "forced", "automatic")


def canonical_skill_name(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    name = value.removeprefix("chrisbanes-skills:")
    return name if name in PUBLIC_SKILLS else None


def automatically_invokable_public_skills(repo_root: Path) -> tuple[str, ...]:
    """Return public skills whose frontmatter and metadata permit invocation."""
    implicitly_invokable = []
    for skill in PUBLIC_SKILLS:
        skill_dir = repo_root / "skills" / skill
        metadata = skill_dir / "agents" / "openai.yaml"
        frontmatter = load_frontmatter((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
        is_explicit_only = frontmatter.get("disable-model-invocation") is True or (
            metadata.is_file()
            and "allow_implicit_invocation: false"
            in metadata.read_text(encoding="utf-8")
        )
        if not is_explicit_only:
            implicitly_invokable.append(skill)
    return tuple(implicitly_invokable)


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
