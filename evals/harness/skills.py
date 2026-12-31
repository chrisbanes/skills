from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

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
        codex_implicit = True
        if metadata.is_file():
            loaded = yaml.safe_load(metadata.read_text(encoding="utf-8"))
            policy = loaded.get("policy") if isinstance(loaded, dict) else None
            if isinstance(policy, dict):
                codex_implicit = policy.get("allow_implicit_invocation", True) is not False
        if frontmatter.get("disable-model-invocation") is not True and codex_implicit:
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
